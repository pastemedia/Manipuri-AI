"""Personal correction learner. The source checkpoint always remains unmodified."""
import hashlib
import json
from pathlib import Path
import random
import struct

import torch
from torch.nn import functional as F
from train import Translator, Vocabulary, LIMIT
from feedback import Feedback, eligible, template, match
from evaluate import predict
from lexical import desk_terms
from phrasing import display_target, grammar_draft, memory_index, phrase_key, practice_samples, warning


def prompt_hash(en):
    return hashlib.sha256(template(en).encode("utf8")).hexdigest()


def held_out(data):
    """The beta kit includes only fingerprints of the protected prompts."""
    paths = [data/(part+".jsonl") for part in ("dev", "test")]
    index = data/"held-out.sha256"
    if index.is_file() and not any(path.exists() for path in paths):
        fingerprints = set(index.read_text(encoding="ascii").splitlines())
        if not fingerprints or any(len(s) != 64 or set(s) - set("0123456789abcdef")
                                   for s in fingerprints):
            raise ValueError("Invalid held-out prompt index")
    else:
        fingerprints = set()
        for path in paths:
            with path.open(encoding="utf8") as f:
                fingerprints.update(prompt_hash(json.loads(s)["en"]) for s in f)
    reserved = data/"reserved.txt"
    if reserved.exists():
        fingerprints.update(prompt_hash(s) for s in reserved.read_text(encoding="utf8").splitlines())
    return fingerprints


class Personal:
    def __init__(self, base, data, home, device="auto"):
        self.device = torch.device(
            "cuda" if (device == "auto" and torch.cuda.is_available()) else ("cpu" if device == "auto" else device)
        )
        if self.device.type == "cpu":
            torch.set_num_threads(2)
        home.mkdir(exist_ok=True, parents=True)
        self.db = Feedback(home/"feedback.sqlite")
        package = (base/"mayek.bin").read_bytes()
        self.version = hashlib.sha256(package).hexdigest()
        # Preserve the legacy checkpoint. Each subsequent base can replay
        # applicable corrections independently from the same local event log.
        legacy = base.name in ("run", "round2")
        self.path = home/("personal.pt" if legacy else f"personal-{self.version}.pt")
        n = struct.unpack_from("<I", package, 4)[0]
        h = json.loads(package[8:n+8])
        self.src, self.tgt = Vocabulary(h['src']), Vocabulary(h['tgt'])
        self.model = Translator(h['d'], h['enc'], h['dec'], len(h['src']), len(h['tgt']))
        self.memory = h["memory"]
        self.dictionary = desk_terms(base, h, self.version)
        self.phrases = memory_index(self.memory)
        self.corrections = {}
        self.last_id = None
        self.trained = 0
        self.rounds = 0
        self.seed = 129
        saved = torch.load(self.path, weights_only=True, map_location='cpu') if self.path.exists() else None
        if saved and saved['base'] == self.version:
            self.model.load_state_dict(saved['weights'])
            self.last_id = saved['last_id']
            self.trained = saved['trained']
            self.rounds = saved.get('rounds', 0)
        else:
            self.model.load_state_dict(torch.load(base/"float.pt", weights_only=True, map_location='cpu'))
        self.model.to(self.device).eval()
        self.protected = held_out(data)
        self.pool = list(self.memory.items())
        self.history = {}

    def pair(self, en, mni):
        x = self.src.encode(en) + [2]
        y = [1] + self.tgt.encode(mni) + [2]
        if len(x)>LIMIT or len(y)-1>LIMIT or 3 in x+y:
            return None
        return torch.tensor(x), torch.tensor(y)

    def translate(self, en, raw=False):
        key = phrase_key(en)
        if not raw:
            fixed = self.db.lookup(en) or self.corrections.get(key)
            if fixed:
                return fixed, "Your saved correction"
            known = self.memory.get(match(en)) or self.phrases.get(key)
            if known:
                return display_target(en, known), "BPCC training example"
            if key in self.dictionary:
                word, page = self.dictionary[key]
                return display_target(en, word), f"Longei draft · PDF p. {page} · check the sense"
            if key == "what time is it" and self.phrases.get("what is the time"):
                return display_target(en, self.phrases["what is the time"]), "BPCC · equivalent time question"
            constructed = grammar_draft(key)
            if constructed:
                return constructed, "Grammar draft · check the wording"
        if len(en) > 1500:
            return "", "Try one shorter sentence or enter your own translation"
        output = predict(self.model, self.src, self.tgt.pieces, en, guard=True)
        problem = warning(key, output)
        if problem:
            if raw and output:
                return output, "Raw model · " + problem
            return "", problem + ". Please enter your translation."
        return output, "Neural draft · check the meaning"

    def teach(self, row, steps=12):
        en, mni = row["en"], row["mni"]
        if eligible(en, mni) != 'correction':
            return "Saved as feedback. A Meitei Mayek correction with matching numbers trains the model."
        self.corrections[phrase_key(en)] = ' '.join(mni.split())
        if prompt_hash(en) in self.protected:
            return "Remembered locally. This sentence stays out of neural training because it is a test item."
        if len(en) > 1500 or len(mni) > 1500:
            return "Remembered locally. Use shorter sentences for neural training."
        sample = self.pair(en, mni)
        if sample is None:
            return "Remembered locally. Outside this model’s vocabulary or section length."
        self.history.pop(match(en), None)
        self.history[match(en)] = sample
        self.adapt(en, sample, steps)
        self.trained += 1
        self.last_id = row["id"]
        self.save(self.model, self.rounds)
        return "Trained on your correction · " + str(self.trained) + " personal updates"

    def save(self, model, rounds):
        weights = {k: v.detach().cpu() for k, v in model.state_dict().items()}
        payload = dict(weights=weights, base=self.version,
                       last_id=self.last_id, trained=self.trained, rounds=rounds)
        temp = self.path.with_suffix(".tmp")
        torch.save(payload, temp)
        temp.replace(self.path)

    @staticmethod
    def losses(model, pairs):
        dev = next(model.parameters()).device
        x, y = [torch.nn.utils.rnn.pad_sequence(seq, batch_first=True).to(dev) for seq in zip(*pairs)]
        logits = model(x, y[:, :-1])
        target = y[:, 1:]
        tokens = F.cross_entropy(logits.transpose(1, 2), target, ignore_index=0, reduction='none')
        return tokens.sum(1) / target.ne(0).sum(1)

    def practice(self):
        """Try one bounded update on a private copy, using existing references only."""
        import copy
        rng = random.Random(self.seed + 100000 + self.rounds)
        pairs, seen = [], set()
        for en, mni in rng.sample(self.pool, min(512, len(self.pool))):
            fingerprint = prompt_hash(en)
            if (fingerprint in self.protected or fingerprint in seen
                    or phrase_key(en) in self.corrections or eligible(en, mni) != 'correction'):
                continue
            pair = self.pair(en, mni)
            if pair is not None:
                pairs.append(pair)
                seen.add(fingerprint)
            if len(pairs) == 96:
                break
        if len(pairs) < 96:
            return "Skipped", []
        probe, pool = pairs[:32], pairs[32:]
        # Keep the newest corrections for checking. Rehearse older ones.
        recent = list(self.history.values())[-24:]
        checks = [probe] + ([recent[-8:]] if recent else [])
        with torch.no_grad():
            scores = self.losses(self.model, pool)
            hard = [pool[i] for i in scores.topk(16).indices.tolist()]
        candidate = copy.deepcopy(self.model)
        optimizer = torch.optim.AdamW(candidate.parameters(), lr=0.00003)
        # Eval mode disables dropout while still allowing gradients.
        for start in range(0, 16, 4):
            batch = hard[start:start+4] + rng.sample(pool, 4) + recent[:-8][start:start+4]
            optimizer.zero_grad(set_to_none=True)
            self.losses(candidate, batch).mean().backward()
            norm = torch.nn.utils.clip_grad_norm_(candidate.parameters(), 1.)
            if not torch.isfinite(norm):
                return "Unstable", []
            optimizer.step()
        with torch.no_grad():
            metrics = [(self.losses(self.model, group).mean().item(),
                        self.losses(candidate, group).mean().item()) for group in checks]
        accepted = all(after <= before for before, after in metrics) and metrics[0][1] < metrics[0][0]
        chosen = candidate if accepted else self.model
        self.save(chosen, self.rounds + 1)
        self.model = chosen
        self.rounds += 1
        return ("Accepted" if accepted else "Rejected"), metrics

    def recover(self):
        events = list(self.db.all())
        offset = next((i+1 for i,e in enumerate(events) if e['id']==self.last_id), 0)
        for row in events[:offset]:
            a,b = row['en'],row['mni']
            if eligible(a,b)=='correction':
                self.corrections[phrase_key(a)] = ' '.join(b.split())
            if (eligible(a,b)=='correction' and prompt_hash(a) not in self.protected
                    and len(a)<=1500 and len(b)<=1500):
                pair = self.pair(a,b)
                if pair is not None:
                    self.history.pop(match(a), None)
                    self.history[match(a)] = pair
        for event in events[offset:]:
            self.teach(event)

    def adapt(self, source, sample, steps):
        # Replay recent corrections and random base examples to limit forgetting.
        rng = random.Random(self.seed + self.trained)
        torch.manual_seed(self.seed + self.trained)
        previous = list(self.history.values())[-50:]
        related = practice_samples(source, self.history)
        optimizer = torch.optim.AdamW(self.model.parameters(), lr=0.00035, betas=(0.9,0.98))
        self.model.train()
        try:
            for step in range(steps):
                # Alternate focused practice with general replay at the same batch size.
                replay = related if related and step % 2 == 0 else previous
                batch = [sample]*3 + [rng.choice(replay)]
                for _ in range(min(3, len(self.pool))):
                    en,mni = rng.choice(self.pool)
                    if match(en) not in self.history:
                        other = self.pair(en,mni)
                        if other is not None:
                            batch.append(other)
                x,y = [torch.nn.utils.rnn.pad_sequence(seq, batch_first=True).to(self.device) for seq in zip(*batch)]
                optimizer.zero_grad(set_to_none=True)
                logits = self.model(x,y[:,:-1])
                loss = F.cross_entropy(logits.flatten(0,1),y[:,1:].flatten(),ignore_index=0)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(),1.,error_if_nonfinite=True)
                optimizer.step()
        finally:
            self.model.eval()
