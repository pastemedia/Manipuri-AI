"""Build the selected specialist and check all document routes in an empty profile."""

import json
import shutil
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from document_art import art
from document_train import measure, paragraphs, rows, variants
from document_travel import travel
from evaluate import metrics
from personal import Personal, prompt_hash
from reader import Document, form


def prepare(work, step):
    dest = work / "specialist"
    dest.mkdir(exist_ok=True)
    shutil.copyfile(work / "document" / f"art-{step}.pt", dest / "weights.pt")
    source = (
        rows("lessons")
        + rows("revision")
        + rows("article")
        + list(variants())
        + list(travel())
        + list(art())
    )
    (dest / "forms.json").write_text(
        json.dumps(sorted({form(en) for en, _ in source})), encoding="utf8"
    )


def check(work, home):
    d = work / "document"
    trainer = Personal(work / "round4", work / "bpcc", home)
    doc = Document(work, trainer)
    trainer.model.load_state_dict(torch.load(d / "0.pt", weights_only=True))
    excluded = {
        prompt_hash(x)
        for x, y in rows("test") + rows("dev") + rows("fresh") + rows("final")
    }
    practice = [
        (x, y)
        for x, y in list(variants()) + list(travel()) + list(art())
        if prompt_hash(x) not in excluded
    ]
    used = (
        rows("lessons") + rows("revision") + rows("article") + practice + trainer.pool
    )
    blocked = {prompt_hash(x) for x, y in used}
    baseline = trainer.model
    report = {}
    for name in ("lessons", "revision", "article", "test", "fresh", "final", "market"):
        data = rows(name)
        if name in ("test", "fresh", "final", "market"):
            assert not blocked.intersection(prompt_hash(x) for x, y in data)
        text = "\n\n".join(" ".join(en for en, _ in p) for p in paragraphs(name))
        (d / (name + ".txt")).write_text(text, encoding="utf8")
        output = list(doc.stream(text))
        assert "".join(item[0] for item in output) == text
        records = [r for r in output if not r[0].isspace()]
        assert [r[0] for r in records] == [x for x, y in data]
        final = "".join(r[1] for r in output)
        (d / (name + ".mayek.txt")).write_text(final, encoding="utf8")
        trainer.model = baseline
        old, before = measure(trainer, data)
        trainer.model = doc.network
        new, after = measure(trainer, data)
        delivered = metrics([r[1] for r in records], [ref for en, ref in data])
        report[name] = {
            "words": len(text.split()),
            "sentences": len(data),
            "before": old,
            "after": new,
            "document": delivered,
            "routes": dict(Counter(r[2] for r in records)),
            "flags": sum(bool(r[3]) for r in records),
        }
        print(name, report[name], flush=True)
        comp = [
            {
                "source": en,
                "reference": ref,
                "before": a,
                "specialist": b,
                "document": out,
                "engine": m,
                "flag": why,
            }
            for (en, ref), a, b, (_, out, m, why) in zip(
                data, before, after, records, strict=True
            )
        ]
        (d / (name + "-comparison.json")).write_text(
            json.dumps(comp, ensure_ascii=False, indent=2), encoding="utf8"
        )
    trainer.db.close()
    (d / "results.json").write_text(json.dumps(report, indent=2), encoding="utf8")


if __name__ == "__main__":
    work = Path(".work")
    prepare(work, 2400)
    with TemporaryDirectory() as home:
        check(work, Path(home))
