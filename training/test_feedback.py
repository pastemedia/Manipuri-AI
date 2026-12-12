from pathlib import Path
import json
import tempfile
import unittest
from feedback import Feedback, make_split, eligible


class FeedbackTest(unittest.TestCase):
    def test_every_event_persists_latest_valid_correction_wins(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'feedback.sqlite'
            db = Feedback(path)
            db.submit('test', 'ꯀ', draft='ꯃ')
            db.submit('test', rating='negative')
            db.submit('test', comment='wrong register')
            db.submit('test', 'ꯃ')
            db.submit('test', 'mixed ꯀ')
            db.close()
            db = Feedback(path)
            self.assertEqual(len(list(db.all())), 5)
            self.assertEqual(db.lookup('  Test '), 'ꯃ')
            self.assertEqual(eligible('number 1','ꯃ 2'),'different_numbers')
            self.assertEqual(eligible('number 1','ꯃ ꯱'),'correction')
            db.close()

    def test_idempotent_import(self):
        with tempfile.TemporaryDirectory() as d:
            db = Feedback(Path(d)/'feedback.sqlite')
            path = Path(d)/'fixture.jsonl'
            path.write_text('{"id":"a","rating":"down"}\n',encoding='utf8')
            db.ingest(path)
            db.ingest(path)
            self.assertEqual(len(list(db.all())), 1)
            db.close()

    def test_snapshot_does_not_change_holdouts(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            db = Feedback(p/'fixture.sqlite')
            audit = {"splits":{}}
            for part in ['train','test','dev']:
                raw = json.dumps(dict(en=part,mni="ꯀ",subject="test")).encode()
                (p/(part+'.jsonl')).write_bytes(raw)
                audit["splits"][part] = {"sha256":hashlib.sha256(raw).hexdigest()}
                db.submit(part,'ꯃ')
            (p/'audit.json').write_text(json.dumps(audit))
            report = make_split(p, db.all(), p/'snapshot')
            self.assertEqual(report["accepted"],3)
            self.assertEqual(report["active"],1)
            self.assertEqual(report["counts"]["holdout"],2)
            self.assertEqual(json.loads((p/'snapshot/train.jsonl').read_bytes())['mni'],'ꯃ')
            for part in ('dev.jsonl','test.jsonl'):
                self.assertEqual((p/part).read_bytes(),(p/'snapshot'/part).read_bytes())
            db.close()


if __name__ == "__main__":
    unittest.main()
