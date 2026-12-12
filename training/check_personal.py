"""Exercise a real optimizer update in a disposable profile, without user data."""
from tempfile import TemporaryDirectory
import argparse
from pathlib import Path
import torch
from personal import Personal
from phrasing import LOCATION_PROMPTS, grammar_draft, phrase_key


def check_locations(trainer):
    """Compare the two paths before adapting the temporary profile."""
    drafts = set()
    for prompt in (*LOCATION_PROMPTS, "Where do you live?", "Where are you now?"):
        answer, source = trainer.translate(prompt)
        neural, status = trainer.translate(prompt, raw=True)
        print(prompt, "|", source, answer, "|", status, neural)
        # Exact BPCC matches take priority over composition (e.g. "Where do you live?").
        assert source.startswith(("Grammar draft", "BPCC training example"))
        assert answer == grammar_draft(phrase_key(prompt))
        assert answer and answer not in drafts
        drafts.add(answer)
    assert trainer.trained == 0 and not list(trainer.db.all())
    print("PASS - separate location drafts with no feedback saved. Review neural meanings manually.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument('base',type=Path)
    ap.add_argument('data',type=Path)
    ap.add_argument('--previous', type=Path,
                    help='Also verify replay and rollback from the earlier base')
    ap.add_argument('--locations', action='store_true',
                    help='Compare grammar and neural results in a separate clean profile')
    args = ap.parse_args()
    with TemporaryDirectory() as directory:
        home = Path(directory)
        if args.locations:
            clean = Personal(args.base, args.data, home/"locations")
            try:
                check_locations(clean)
            finally:
                clean.db.close()
        if args.previous:
            previous = Personal(args.previous, args.data, home)
            old_src, old_ref = next((a,b) for a,b in previous.pool if 10 < len(a) < 30 and a.isascii())
            previous.teach(previous.db.submit(old_src, old_ref, model=previous.version))
            previous.db.close()
            original = previous.path.read_bytes()
        p = Personal(args.base, args.data, home)
        if args.previous:
            assert p.path != previous.path and p.trained == 0
            p.recover()
            assert p.trained == 1 and p.translate(old_src)[0] == old_ref
            assert previous.path.read_bytes() == original
        prior_updates = p.trained
        src, ref = next((a,b) for a,b in p.pool
                        if 10 < len(a) < 30 and a.isascii() and not p.db.lookup(a))
        before = p.model.target.weight.detach().clone()
        draft, _ = p.translate(src,raw=True)
        row = p.db.submit(src,ref,draft=draft,model=p.version)
        p.teach(row)
        assert p.trained == prior_updates+1 and p.translate(src)[0] == ref
        assert not torch.equal(before,p.model.target.weight)
        assert torch.isfinite(p.model.target.weight).all()
        prediction = p.translate(src,raw=True)
        p.db.close()
        restored = Personal(args.base, args.data, home)
        restored.recover()
        assert restored.trained==prior_updates+1 and restored.translate(src)[0]==ref
        assert torch.equal(p.model.target.weight,restored.model.target.weight)
        assert restored.translate(src,raw=True)==prediction
        # Simulate a worse candidate on the personal check only.
        original_loss = restored.losses
        def regress(model, pairs):
            loss = original_loss(model, pairs)
            if model is not restored.model and len(pairs) == 1:
                return loss + 100
            return loss
        restored.losses = regress
        result, metrics = restored.practice()
        assert result == "Rejected" and metrics[1][1] > metrics[1][0]
        restored.db.close()
        checked = Personal(args.base, args.data, home)
        checked.recover()
        assert checked.rounds == 1 and checked.trained == prior_updates + 1
        assert checked.translate(src)[0] == ref
        assert all(torch.equal(a,b) for a,b in zip(p.model.parameters(), checked.model.parameters()))
        checked.db.close()
        print("PASS - rejected practice preserved weights and correction after restart")
        if args.previous:
            assert previous.path.read_bytes() == original
            rollback = Personal(args.previous, args.data, home)
            assert rollback.trained == 1
            rollback.recover()
            assert rollback.trained == 2 and rollback.translate(src)[0] == ref
            rollback.db.close()
            print('PASS - the previous private checkpoint survived and recovered the new lesson')
        print('PASS - weights changed, personal lookup, reload, replay and raw prediction')
