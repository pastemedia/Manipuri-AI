"""Train a new English to Meitei Mayek Transformer and export portable weights."""
import argparse
import hashlib
import json
import math
import random
import struct
import time
from pathlib import Path

import sentencepiece as sp
import torch
from torch import nn
from torch.nn import functional as F
from corpus import DIGITS, NUMBER, clean
from grammar_replay import contrast_indices, replay_indices
from lexical import load_terms

LIMIT = 128
PROFILES = {
    # width, encoder depth, decoder depth, source/target vocab sizes
    'pilot': (96, 3, 2, 2048, 1536),
    'small': (256, 6, 4, 8192, 6144),
    'wide': (384, 6, 4, 8192, 6144),
}


def normalized(text):
    return NUMBER.sub('▣', clean(text).lower().translate(DIGITS))


class Vocabulary:
    """Learn BPE pieces on the train split, then use the same greedy parse as Rust."""
    def __init__(self, pieces):
        self.pieces = pieces
        self.ids = {p: i for i, p in enumerate(pieces) if i >= 4}
        self.longest = max(map(len, self.ids))

    @classmethod
    def fit(cls, texts, path, size):
        sp.SentencePieceTrainer.train(
            sentence_iterator=iter(texts), model_prefix=str(path), vocab_size=size,
            pad_id=0, bos_id=1, eos_id=2, unk_id=3, normalization_rule_name='identity',
            character_coverage=1.0, model_type='bpe', user_defined_symbols=['▣'],
            shuffle_input_sentence=False, hard_vocab_limit=False, num_threads=1, minloglevel=2)
        proc = sp.SentencePieceProcessor(model_file=str(path) + '.model')
        return cls([proc.id_to_piece(i) for i in range(len(proc))])

    def encode(self, text):
        out = []
        for word in normalized(text).split():
            word = '▁' + word
            while word:
                n = min(len(word), self.longest)
                while n > 1 and word[:n] not in self.ids:
                    n -= 1
                out.append(self.ids.get(word[:n], 3))
                word = word[n:]
        return out


def norm(x):
    return F.layer_norm(x, (x.size(-1),))


class Attention(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.q, self.k, self.v, self.out = (nn.Linear(d, d, bias=False) for _ in range(4))

    def forward(self, x, memory, mask):
        def heads(t):
            return t.view(t.shape[0], t.shape[1], 4, -1).transpose(1, 2)
        y = F.scaled_dot_product_attention(
            heads(self.q(x)), heads(self.k(memory)), heads(self.v(memory)),
            attn_mask=mask, is_causal=mask is None)
        return self.out(y.transpose(1, 2).reshape_as(x))


class Block(nn.Module):
    def __init__(self, d, decoder):
        super().__init__()
        self.att = Attention(d)
        self.cross = Attention(d) if decoder else None
        self.up = nn.Linear(d, 4*d, bias=False)
        self.down = nn.Linear(4*d, d, bias=False)
        self.drop = nn.Dropout(0.1)

    def forward(self, x, mask, memory=None):
        y = norm(x)
        x = x + self.drop(self.att(y, y, None if self.cross else mask))
        if self.cross:
            x = x + self.drop(self.cross(norm(x), memory, mask))
        return x + self.drop(self.down(F.relu(self.up(norm(x)))))


class Translator(nn.Module):
    def __init__(self, d, enc, dec, src, tgt):
        super().__init__()
        self.source = nn.Embedding(src, d)
        self.target = nn.Embedding(tgt, d)
        self.pos = nn.Embedding(LIMIT, d)
        self.encoder = nn.ModuleList(Block(d, False) for _ in range(enc))
        self.decoder = nn.ModuleList(Block(d, True) for _ in range(dec))
        for p in (self.source, self.target, self.pos):
            nn.init.normal_(p.weight, std=d**-0.5)

    def embed(self, weights, ids):
        return weights(ids) + self.pos.weight[:ids.size(1)]

    def forward(self, src, tgt):
        mask = (src != 0)[:, None, None, :]
        x = self.embed(self.source, src)
        for layer in self.encoder:
            x = layer(x, mask)
        memory = norm(x)
        y = self.embed(self.target, tgt)
        for layer in self.decoder:
            y = layer(y, mask, memory)
        return F.linear(norm(y), self.target.weight)


@torch.no_grad()
def export(model, meta, path):
    header = json.dumps(meta, ensure_ascii=False, separators=(',', ':')).encode()
    body = bytearray(b'MTK1' + struct.pack('<I', len(header)) + header)
    for w in model.parameters():
        w = w.cpu()
        if not w.isfinite().all():
            raise ValueError('Nonfinite weights')
        scale = w.abs().amax(dim=1, keepdim=True).clamp(min=1e-9) / 127
        body.extend(scale.numpy().astype('<f4').tobytes())
        body.extend((w / scale).round().clamp(-127, 127).to(torch.int8).numpy().tobytes())
    if len(body) > 50_000_000:
        raise ValueError('Weights, vocabularies and memory exceed 50 MB')
    temp = path.with_suffix('.tmp')
    temp.write_bytes(body)
    temp.replace(path)
    return len(body)


def resolve_device(device):
    if device is None or str(device).lower() == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dev = torch.device(device)
    if dev.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but no GPU is available in PyTorch.")
    return dev


def train(args):
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = resolve_device(args.device)
    if device.type == "cuda":
        torch.cuda.manual_seed_all(args.seed)
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
    else:
        torch.set_num_threads(args.threads)
    use_amp = bool(args.amp and device.type == "cuda")
    amp_dtype = (
        torch.bfloat16
        if use_amp and torch.cuda.is_bf16_supported()
        else torch.float16
        if use_amp
        else None
    )
    scaler = (
        torch.amp.GradScaler("cuda") if amp_dtype == torch.float16 else None
    )
    folder = args.out
    folder.mkdir(parents=True, exist_ok=True)
    raw = (args.data/'train.jsonl').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    audit = json.loads((args.data/'audit.json').read_bytes())
    if digest != audit['splits']['train']['sha256']:
        raise ValueError('Train split changed after audit')
    rows = [json.loads(s) for s in raw.splitlines()]
    d, enc, dec, esize, msize = PROFILES[args.profile]
    previous = 0
    provenance = None
    if args.continue_own:
        if args.continue_own.resolve() == folder.resolve():
            raise ValueError("Use a new folder to keep the parent recoverable")
        package = (args.continue_own/'mayek.bin').read_bytes()
        length = struct.unpack_from('<I', package, 4)[0]
        parent = json.loads(package[8:8+length])
        if (package[:4] != b'MTK1' or [parent[k] for k in ('d', 'enc', 'dec')] != [d, enc, dec]
                or parent['train_sha256'] not in (digest, audit.get('parent_train_sha256'))):
            raise ValueError("Parent is from a different corpus or architecture")
        src, tgt = Vocabulary(parent['src']), Vocabulary(parent['tgt'])
        previous = parent['steps']
        provenance = hashlib.sha256(package).hexdigest()
    else:
        src, tgt = [Vocabulary.fit((normalized(r[k]) for r in rows), folder/k, size)
                    for k, size in [('en', esize), ('mni', msize)]]
    samples, memory, feedback = [], {}, []
    practice = []
    for r in rows:
        x = src.encode(r['en']) + [2]
        y = [1] + tgt.encode(r['mni']) + [2]
        if len(x) <= LIMIT and len(y)-1 <= LIMIT and 3 not in x+y:
            sample = (torch.tensor(x), torch.tensor(y))
            samples.append(sample)
            if r.get('feedback_id'):
                feedback.append(sample)
            elif args.contrast_replay:
                practice.append((len(samples)-1, r))
            elif (args.grammar_replay and r.get('review') in ('human', 'human_corrected')
                  and r.get('reuse_allowed') is True):
                practice.append((len(samples)-1, r['en']))
            if args.memory:
                memory[r['en'].lower()] = r['mni']
    if not samples:
        raise ValueError('No usable samples')
    meta = dict(d=d, enc=enc, dec=dec, src=src.pieces, tgt=tgt.pieces, limit=LIMIT,
                memory=memory, train_sha256=digest, seed=args.seed, count=len(samples),
                parent=provenance, feedback_pairs=len(feedback))
    if args.continue_own and parent.get("local_only"):
        meta["local_only"] = True
        meta["ancestor_lexicon"] = parent.get("lexicon", parent.get("ancestor_lexicon"))
    model = Translator(d, enc, dec, len(src.pieces), len(tgt.pieces)).to(device)
    if args.continue_own:
        model.load_state_dict(torch.load(args.continue_own/'float.pt', weights_only=True,
                                         map_location=device))
        check = folder/'verify.bin'
        export(model, parent, check)
        if hashlib.sha256(check.read_bytes()).hexdigest() != provenance:
            raise ValueError("Parent checkpoint and exported model differ")
        check.unlink()
    print('Device', device, 'AMP', amp_dtype,
          'Model parameters', sum(p.numel() for p in model.parameters()),
          'pairs', len(samples), 'excluded', len(rows)-len(samples), flush=True)
    optim = torch.optim.AdamW(model.parameters(), betas=(0.9, 0.98))
    if args.grammar_replay or args.contrast_replay:
        mode, sampler = (('contrast_replay', contrast_indices) if args.contrast_replay
                         else ('grammar_replay', replay_indices))
        groups = sampler(practice, random.Random(args.seed))
        meta[mode] = {name: len(ids) for name, ids in groups.items()}
        print('Extra examples per pass', meta[mode], flush=True)
        samples.extend(samples[i] for ids in groups.values() for i in ids)
    if args.local_terms:
        terms, audit_terms = load_terms(args.data, rows, args.local_terms, args.reference_pdf)
        lexical = []
        for term in terms:
            x = src.encode(term["en"]) + [2]
            y = [1] + tgt.encode(term["mni"]) + [2]
            if 3 in x+y or max(len(x), len(y)-1) > LIMIT:
                raise ValueError("Dictionary term outside the base model vocabulary")
            lexical.append((torch.tensor(x), torch.tensor(y)))
        # Short entries are underrepresented in the token loss. Bound their
        # share to at most one quarter of examples in a complete pass.
        repeats = min(48, len(samples)//(3*len(lexical)))
        if not repeats:
            raise ValueError("Too many dictionary terms for this sentence corpus")
        samples.extend(lexical * repeats)
        meta["lexicon"] = dict(audit_terms, repeats_per_pass=repeats)
        meta["local_only"] = True
        (folder/"term-evidence.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False)+"\n" for r in terms), encoding="utf8")
        print("Local dictionary practice", meta["lexicon"], flush=True)
    # Every correction participates in training alongside the original data.
    # Additional replay is bounded so a small feedback set cannot dominate.
    if feedback:
        samples.extend(random.choices(feedback, k=min(len(samples)//5, len(feedback)*12)))
    samples.sort(key=lambda xy: max(map(len, xy)))
    start = time.monotonic()
    step = 0
    while step < args.steps:
        # Shuffle within length buckets so padding stays small on CPU.
        queue = []
        for i in range(0, len(samples), args.batch*16):
            block = samples[i:i+args.batch*16]
            random.shuffle(block)
            queue.extend(block[j:j+args.batch] for j in range(0, len(block), args.batch))
        random.shuffle(queue)
        for batch in queue:
            step += 1
            non_blocking = device.type == "cuda"
            x, y = [nn.utils.rnn.pad_sequence(seq, batch_first=True).to(device, non_blocking=non_blocking)
                    for seq in zip(*batch)]
            optim.zero_grad(set_to_none=True)
            if amp_dtype is not None:
                with torch.amp.autocast(device_type="cuda", dtype=amp_dtype):
                    logits = model(x, y[:, :-1])
                    loss = F.cross_entropy(logits.float().flatten(0, 1), y[:, 1:].flatten(),
                                           ignore_index=0, label_smoothing=0.05)
            else:
                logits = model(x, y[:, :-1])
                loss = F.cross_entropy(logits.flatten(0, 1), y[:, 1:].flatten(),
                                       ignore_index=0, label_smoothing=0.05)
            optim.param_groups[0]['lr'] = args.lr * min(step/200, math.sqrt(500/(previous+step)))
            if scaler is not None:
                scaler.scale(loss).backward()
                scaler.unscale_(optim)
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(optim)
                scaler.update()
            else:
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optim.step()
            if step % 100 == 0 or step == 1:
                print(step, round(loss.item(), 4), int(time.monotonic()-start), 's', flush=True)
            if step % args.save_every == 0 or step == args.steps:
                torch.save({k: v.cpu() for k, v in model.state_dict().items()}, folder/'float.pt')
                meta['steps'] = previous + step
                print('Export', step, export(model, meta, folder/'mayek.bin'), flush=True)
            if step == args.steps:
                break


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('data', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--profile', choices=PROFILES, default='pilot')
    ap.add_argument('--continue-own', type=Path, help='Previous local scratch run. Steps are additional.')
    ap.add_argument('--device', default='auto')
    ap.add_argument('--amp', action='store_true', help='Enable CUDA mixed precision (bf16/fp16)')
    ap.add_argument('--steps', type=int, default=6000)
    ap.add_argument('--seed', type=int, default=71)
    ap.add_argument('--lr', type=float, default=0.0025)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--batch', type=int, default=16)
    ap.add_argument('--save-every', type=int, default=1000)
    ap.add_argument('--memory', action='store_true', help='include train-only exact matches')
    replay = ap.add_mutually_exclusive_group()
    replay.add_argument('--grammar-replay', action='store_true',
                        help='Give extra practice on human pairs with English grammar cues')
    replay.add_argument('--contrast-replay', action='store_true',
                        help='Repeat BPCC human pairs with aligned location, question and pronoun cues')
    replay.add_argument('--local-terms', type=Path,
                        help='Local page-indexed dictionary TSV. Excluded from translation memory.')
    ap.add_argument('--reference-pdf', type=Path, help='Manipuri Longei edition for the page references')
    args = ap.parse_args()
    if bool(args.local_terms) != bool(args.reference_pdf):
        ap.error("Supply --local-terms and --reference-pdf together")
    if min(args.batch, args.steps, args.save_every, args.threads) < 1:
        ap.error("Steps, batch, threads and save interval must be positive")
    (args.out/"complete").unlink(missing_ok=True)
    train(args)
    (args.out/"complete").write_text("finished\n", encoding="ascii")
