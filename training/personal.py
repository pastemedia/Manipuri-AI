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
from phrasing import display_target, grammar_draft, memory_index, phrase_key, warning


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
    def __init__(self, base, data, home):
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
        self.seed = 129
        saved = torch.load(self.path, weights_only=True, map_location='cpu') if self.path.exists() else None
        if saved and saved['base'] == self.version:
            self.model.load_state_dict(saved['weights'])
            self.last_id = saved['last_id']
            self.trained = saved['trained']
        else:
            self.model.load_state_dict(torch.load(base/"float.pt", weights_only=True, map_location='cpu'))
        self.model.eval()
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
        self.history[match(en)] = sample
        self.adapt(sample, steps)
        self.trained += 1
        self.last_id = row["id"]
        payload = dict(weights=self.model.state_dict(), base=self.version,
                       last_id=self.last_id, trained=self.trained)
        temp = self.path.with_suffix(".tmp")
        torch.save(payload, temp)
        temp.replace(self.path)
        return "Trained on your correction · " + str(self.trained) + " personal updates"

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
                    self.history[match(a)] = pair
        for event in events[offset:]:
            self.teach(event)

    def adapt(self, sample, steps):
        # Replay recent corrections and random base examples to limit forgetting.
        rng = random.Random(self.seed + self.trained)
        torch.manual_seed(self.seed + self.trained)
        previous = list(self.history.values())[-50:]
        optimizer = torch.optim.AdamW(self.model.parameters(), lr=0.00035, betas=(0.9,0.98))
        self.model.train()
        try:
            for _ in range(steps):
                batch = [sample]*3 + [rng.choice(previous)]
                for _ in range(min(3, len(self.pool))):
                    en,mni = rng.choice(self.pool)
                    if match(en) not in self.history:
                        other = self.pair(en,mni)
                        if other is not None:
                            batch.append(other)
                x,y = [torch.nn.utils.rnn.pad_sequence(seq, batch_first=True) for seq in zip(*batch)]
                optimizer.zero_grad(set_to_none=True)
                logits = self.model(x,y[:,:-1])
                loss = F.cross_entropy(logits.flatten(0,1),y[:,1:].flatten(),ignore_index=0)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(),1.,error_if_nonfinite=True)
                optimizer.step()
        finally:
            self.model.eval()
