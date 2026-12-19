"""Compare the float checkpoint and deployed binary on held-out development pairs."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess
import numpy as np
import sacrebleu
import torch
from train import Translator, Vocabulary, NUMBER, LIMIT


@torch.inference_mode()
def predict(model, source, target, line, guard=False):
    ids = source.encode(line) + [2]
    if 3 in ids or len(ids) > LIMIT:
        return ''
    dev = next(model.parameters()).device
    x = torch.tensor([ids], device=dev)
    y = [1]
    number_id = target.index("▣")
    available = len(NUMBER.findall(line))
    for _ in range(LIMIT):
        logits = model(x, torch.tensor([y], device=dev))[0, -1]
        logits[[0, 1, 3]] = -torch.inf
        if guard:
            if y.count(number_id) >= available:
                logits[number_id] = -torch.inf
            # An experimental no-repeat constraint for the training desk.
            for i in range(1, len(y)-3):
                if y[i:i+3] == y[-3:]:
                    logits[y[i+3]] = -torch.inf
        best = int(logits.argmax())
        if best == 2:
            text = ''.join(target[i] for i in y[1:]).replace('▁', ' ').strip()
            nums = NUMBER.findall(line)
            if text.count('▣') != len(nums):
                return ''
            for n in nums:
                text = text.replace('▣', n, 1)
            return text
        y.append(best)
    return ''


def metrics(pred, ref):
    return dict(chrf_pp=round(sacrebleu.corpus_chrf(pred, [ref], word_order=2).score, 2),
                exact=sum(a == b for a, b in zip(pred, ref)), empty=pred.count(''))


def evaluate(args):
    torch.set_num_threads(1)
    package = args.model/'mayek.bin'
    data = package.read_bytes()
    n = struct.unpack_from('<I', data, 4)[0]
    h = json.loads(data[8:8+n])
    raw = (args.data/'dev.jsonl').read_bytes()
    audit = json.loads((args.data/'audit.json').read_bytes())
    assert h['train_sha256'] == audit['splits']['train']['sha256']
    assert hashlib.sha256(raw).hexdigest() == audit['splits']['dev']['sha256']
    dev = [json.loads(row) for row in raw.splitlines()]
    rng = random.Random(807)
    rng.shuffle(dev)
    selected = []
    for name in sorted({r['subject'] for r in dev}):
        selected.extend([r for r in dev if r['subject'] == name][:args.per_subject])
    assert not any(r['en'].lower() in h['memory'] for r in selected)
    model = Translator(h['d'], h['enc'], h['dec'], len(h['src']), len(h['tgt'])).eval()
    model.load_state_dict(torch.load(args.model/'float.pt', map_location='cpu', weights_only=True))
    src = Vocabulary(h['src'])
    lines = ''.join(r['en']+'\n' for r in selected)
    result = subprocess.run([str(args.infer), str(package), '--neural'], input=lines.encode(),
                            stdout=subprocess.PIPE, check=True)
    outputs = [json.loads(l) for l in result.stdout.splitlines()]
    assert len(outputs) == len(selected)
    assert all(o.get('method') != 'memory' for o in outputs)
    floating = [predict(model, src, h['tgt'], row['en']) for row in selected]
    guarded = [predict(model, src, h['tgt'], row['en'], guard=True) for row in selected]
    quantized = [o.get('text', '') for o in outputs]
    references = [r['mni'] for r in selected]
    # Check tensor order and row scaling independently of the Rust implementation.
    offset = n + 8
    for p in model.parameters():
        scales = np.frombuffer(data, '<f4', len(p), offset)
        offset += 4*len(p)
        values = np.frombuffer(data, 'i1', p.numel(), offset).reshape(tuple(p.shape))
        offset += p.numel()
        restored = torch.tensor(values * scales[:, None])
        if not torch.all((restored - p).abs() <= torch.tensor(scales[:, None].copy()) * 0.501):
            raise ValueError("Float checkpoint and binary do not match")
        p.data.copy_(restored)
    assert offset == len(data)
    parity = [i for i, o in enumerate(outputs) if o.get('method') == 'model'][:12]
    equal = sum(predict(model, src, h['tgt'], selected[i]['en']) == quantized[i] for i in parity)
    report = dict(model=hashlib.sha256(data).hexdigest(), bytes=len(data), steps=h['steps'],
                  training_pairs=h['count'], dev_by_subject=dict(collections.Counter(
                      r['subject'] for r in selected)), float=metrics(floating, references),
                  deployed=metrics(quantized, references), guarded_float=metrics(guarded, references),
                  identical=sum(a == b for a, b in zip(floating, quantized)),
                  deployed_errors=dict(collections.Counter(o['error'] for o in outputs if 'error' in o)),
                  pytorch_int8_match=[equal, len(parity)])
    (args.model/'evaluation.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    with (args.model/'review.jsonl').open('w', encoding='utf8') as f:
        for r, a, b in zip(selected, floating, outputs):
            print(json.dumps(dict(source=r['en'], reference=r['mni'], raw_float=a,
                                  deployed=b, subject=r['subject']), ensure_ascii=False), file=f)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('data', type=Path)
    ap.add_argument('model', type=Path)
    ap.add_argument('--infer', type=Path, default=Path('target/release/infer.exe'))
    ap.add_argument('--per-subject', type=int, default=32)
    evaluate(ap.parse_args())
