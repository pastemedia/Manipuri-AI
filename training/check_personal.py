"""Exercise a real optimizer update in a disposable profile, without user data."""
from tempfile import TemporaryDirectory
import argparse
from pathlib import Path
import torch
from personal import Personal

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument('base',type=Path)
    ap.add_argument('data',type=Path)
    args = ap.parse_args()
    with TemporaryDirectory() as directory:
        home = Path(directory)
        p = Personal(args.base, args.data, home)
        src, ref = next((a,b) for a,b in p.pool if 10 < len(a) < 30 and a.isascii())
        before = p.model.target.weight.detach().clone()
        draft, _ = p.translate(src,raw=True)
        row = p.db.submit(src,ref,draft=draft,model=p.version)
        p.teach(row)
        assert p.trained == 1 and p.translate(src)[0] == ref
        assert not torch.equal(before,p.model.target.weight)
        assert torch.isfinite(p.model.target.weight).all()
        prediction = p.translate(src,raw=True)
        p.db.close()
        restored = Personal(args.base, args.data, home)
        restored.recover()
        assert restored.trained==1 and restored.translate(src)[0]==ref
        assert torch.equal(p.model.target.weight,restored.model.target.weight)
        assert restored.translate(src,raw=True)==prediction
        restored.db.close()
        print('PASS - weights changed, personal lookup, reload, replay and raw prediction')
