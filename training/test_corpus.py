import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from corpus import bpcc, prepare


class CorpusTest(unittest.TestCase):
    def test_groups_exclusions_and_review(self):
        base = dict(group='base', subject='test', source='fixture', license='test',
                    review='human', reuse_allowed=True, review_evidence='test',
                    en='sample', mni='ꯃꯤ')
        rows = []
        for i in range(200):
            for suffix in [' one', ' two']:
                rows.append(dict(base, en='sample ' + chr(97+i//26)+chr(97+i%26)+suffix,
                                 group=str(i)))
        rows.extend([dict(base, review='raw_mt'), dict(base, reuse_allowed=False),
                     dict(base, review_evidence=''), dict(base, mni='ꯃꯤ abc'),
                     dict(base, mni='ꯃꯤ ক'), dict(base, en='number 9'),
                     dict(base, en='hello 24', mni='ꯃꯤ 24'),
                     dict(base, en='duplicate'), dict(base, en='Duplicate.', mni='ꯀ')])
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            p = Path(d)
            prepare(rows, p, reserved=['HELLO 12!'])
            report = json.loads((p/'audit.json').read_bytes())
            c = report['counts']
            self.assertEqual((c['unverified'], c['wrong_script'], c['reserved'],
                              c['number_mismatch'], c['conflicting_sources_removed']),
                             (3, 2, 1, 1, 1))
            seen = set()
            for part in report['splits']:
                data = [json.loads(row) for row in (p/(part+'.jsonl')).read_bytes().splitlines()]
                groups = {r['group'] for r in data}
                self.assertFalse(groups & seen)
                seen |= groups
            self.assertEqual(len(seen), 200)

    def test_bpcc_revision_guard(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'daily.tsv').write_bytes(b'unknown')
            with self.assertRaises(ValueError):
                list(bpcc(Path(d)))
