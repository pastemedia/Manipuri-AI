"""Create source-grouped splits from attributable human translations."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata as ud

BPCC = 'https://huggingface.co/datasets/ai4bharat/BPCC'
SOURCES = {
    'daily': 'b1aadade359e780ad5903a782ddee8fffe255a03f6b1fe95c6a40676bd89257c',
    'wiki': '70d2c8e848bfa9bc344609335c0604372e0d5deb721f467238c2d2f5bc8518e7',
}
DIGITS = str.maketrans('꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹', '0123456789')
NUMBER = re.compile(r'[0-9]+(?:[.,:/-][0-9]+)*')


def clean(s):
    return ' '.join(ud.normalize('NFC', s).split())


def key(s):
    return ' '.join(re.findall(r'[a-z]+|\d+', clean(s).casefold()))


def bpcc(folder):
    for subset, digest in SOURCES.items():
        path = folder / (subset + '.tsv')
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Unexpected {subset} content. Verify the revision and provenance.')
        with path.open(encoding='utf8', newline='') as f:
            for i, pair in enumerate(csv.DictReader(f, delimiter='\t')):
                if (pair['src_lang'], pair['tgt_lang']) != ('eng_Latn', 'mni_Mtei'):
                    raise ValueError('Wrong language direction')
                # No original document IDs in the TSV. Keep adjacent lines together.
                yield dict(source=BPCC + '/blob/main/' + subset + '/mni_Mtei.tsv',
                           group=str(i // 32), line=i + 2, license='CC-BY-4.0',
                           review='human', review_evidence=BPCC + '#training',
                           reuse_allowed=True, en=pair['src'], mni=pair['tgt'],
                           subject=subset)


def prepare(rows, dest, reserved=()):
    counts = Counter()
    accepted, ambiguous = {}, set()
    def template(k):
        return re.sub(r'\d+', '#', k)
    blocked = {template(key(s)) for s in reserved}
    templates = set()
    for row in rows:
        counts['input'] += 1
        required = ('source', 'group', 'license', 'review', 'en', 'mni', 'subject')
        if any(not isinstance(row.get(k), str) or not row[k].strip() for k in required):
            counts['missing_metadata'] += 1
            continue
        if (row['review'] not in {'human', 'human_corrected'} or
                          not row.get('review_evidence') or row.get('reuse_allowed') is not True):
            counts['unverified'] += 1
            continue
        a, b = clean(row['en']), clean(row['mni'])
        if (not re.search('[a-zA-Z]', a) or not re.search('[ꯀ-ꯣ]', b) or
                any(ud.category(c)[0] in 'LM' and not ('ꯀ' <= c <= '꯭') for c in b)):
            counts['wrong_script'] += 1
            continue
        if '\ufffd' in a+b or any(ud.category(c) == 'Cc' for c in a+b):
            counts['damaged'] += 1
            continue
        k = key(a)
        if NUMBER.findall(a) != NUMBER.findall(b.translate(DIGITS)):
            counts['number_mismatch'] += 1
            continue
        if template(k) in blocked:
            counts['reserved'] += 1
            continue
        if k in accepted:
            if key(accepted[k]['en']) == k and accepted[k]['mni'].rstrip('꯫.?!:') != b.rstrip('꯫.?!:'):
                ambiguous.add(k)
            counts['duplicate'] += 1
            continue
        if template(k) in templates:
            counts['numeric_variant'] += 1
            continue
        templates.add(template(k))
        accepted[k] = {**row, 'en': a, 'mni': b}
    dest.mkdir(parents=True, exist_ok=True)
    groups = {}
    for k, row in accepted.items():
        if k in ambiguous:
            continue
        group = (row['source'], row['group'])
        groups.setdefault(group, []).append(row)
    counts['conflicting_sources_removed'] = len(ambiguous)
    # Hash whole groups to avoid sentence-level leakage across passages.
    splits = {'train': [], 'dev': [], 'test': []}
    for group, samples in sorted(groups.items()):
        bucket = int(sha256(json.dumps(group).encode()).hexdigest(), 16) % 100
        part = 'train' if bucket < 90 else 'dev' if bucket < 95 else 'test'
        splits[part].extend(samples)
    inventory = {}
    for part, samples in splits.items():
        payload = ''.join(json.dumps(s, ensure_ascii=False)+'\n' for s in samples).encode()
        (dest / (part+'.jsonl')).write_bytes(payload)
        inventory[part] = {'count': len(samples), 'sha256': sha256(payload).hexdigest(),
                           'subjects': dict(Counter(s['subject'] for s in samples))}
    report = dict(counts=dict(counts), splits=inventory, reserved_templates=len(blocked))
    (dest/'audit.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(json.dumps(report, indent=2))
    if any(not samples for samples in splits.values()):
        raise ValueError('Empty split: gather more independent source groups.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument('--bpcc', type=Path, help='directory with pinned daily.tsv and wiki.tsv')
    src.add_argument('--input', type=Path, help='reviewed JSONL')
    ap.add_argument('--reserved', type=Path, help='one excluded English sentence per line')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    data = bpcc(args.bpcc) if args.bpcc else map(json.loads, args.input.open(encoding='utf8'))
    prepare(data, args.out,
            args.reserved.read_text(encoding='utf8').splitlines() if args.reserved else [])
