"""Score the training desk decoder on the whole development split, without memory."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import torch
from evaluate import metrics, predict
from grammar_replay import CUES, grammar_cue
from train import Translator, Vocabulary


def score(model_dir, data, out):
    torch.set_num_threads(1)
    package = (model_dir/'mayek.bin').read_bytes()
    size, = struct.unpack_from('<I', package, 4)
    h = json.loads(package[8:8+size])
    audit = json.loads((data/'audit.json').read_bytes())['splits']
    dev = (data/'dev.jsonl').read_bytes()
    digest = hashlib.sha256(dev).hexdigest()
    if (package[:4] != b'MTK1' or digest != audit['dev']['sha256']
            or h['train_sha256'] != audit['train']['sha256']):
        raise ValueError("Model or development split does not match the data audit")
    rows = [json.loads(line) for line in dev.splitlines()]
    if any(r['en'].lower() in h['memory'] for r in rows):
        raise ValueError('Development prompt present in translation memory')
    model = Translator(h['d'], h['enc'], h['dec'], len(h['src']), len(h['tgt'])).eval()
    weights = model_dir/'float.pt'
    model.load_state_dict(torch.load(weights, map_location='cpu', weights_only=True))
    src = Vocabulary(h['src'])
    report = dict(model=hashlib.sha256(package).hexdigest(), steps=h['steps'],
                  weights=hashlib.sha256(weights.read_bytes()).hexdigest(),
                  dev_sha256=digest, decoder='guarded_float', memory=False)
    if h.get("local_only") and h.get("lexicon"):
        report["term_evidence"] = hashlib.sha256((model_dir/"term-evidence.jsonl").read_bytes()).hexdigest()
    out.mkdir(parents=True, exist_ok=True)
    predictions = []
    cues = [grammar_cue(r['en']) for r in rows]
    with (out/'desk-review.jsonl').open('w', encoding='utf8') as f:
        for i, row in enumerate(rows):
            text = predict(model, src, h['tgt'], row['en'], guard=True)
            predictions.append(text)
            print(json.dumps(dict(index=i, cue=cues[i], prediction=text), ensure_ascii=False), file=f)
            if (i+1) % 200 == 0:
                print(f"Decoded {i+1}/{len(rows)}", flush=True)

    def stats(indices):
        return dict(count=len(indices), **metrics([predictions[i] for i in indices],
                                                  [rows[i]['mni'] for i in indices]))

    report['all'] = stats(range(len(rows)))
    report['with_cue'] = stats([i for i, c in enumerate(cues) if c])
    report['by_cue'] = {
        name or 'other': stats([i for i, c in enumerate(cues) if c == name])
        for name in [*CUES, None]
    }
    report['by_subject'] = {
        subject: stats([i for i, r in enumerate(rows) if r['subject'] == subject])
        for subject in sorted({r['subject'] for r in rows})
    }
    (out/'desk-report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(json.dumps(report))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('model', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    score(args.model, args.data, args.out)
