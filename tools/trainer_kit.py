"""Build the optional Round 4 correction desk from explicitly listed public files."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

from package import BETA_MODEL, VERSION

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"training"))
from feedback import template

WEIGHTS = "10d4109bcf2980a26e33f1317abe12958368a762e79d43431defadfb3bb66372"
HOLDOUTS = {
    "dev": "91a2761e1f29a8d5401cd18cc0cd2de0279da46b0db8267245a93d5d7457ca3c",
    "test": "f278323e4cdd8940798a318a0db2bf8f1737f1ec52275ac98114612a271f9a3a",
}
FILES = (
    "Teach Mayek.cmd", "TRAINING-KIT.md", "THIRD-PARTY-NOTICES.txt",
    "training/corpus.py", "training/desk.py", "training/evaluate.py",
    "training/feedback.py", "training/grammar_replay.py", "training/lexical.py",
    "training/personal.py", "training/phrasing.py", "training/requirements.txt",
    "training/train.py", "training/check_personal.py", ".work/OFL.txt", ".work/mayek.ttf",
)


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected contents of {path}")
    return data


def build():
    folder = Path(".work/round4")
    model = verified(folder/"mayek.bin", BETA_MODEL)
    weights = verified(folder/"float.pt", WEIGHTS)
    reserved = set()
    for name, digest in HOLDOUTS.items():
        rows = verified(Path(".work/bpcc")/(name+".jsonl"), digest)
        reserved.update(sha256(template(json.loads(s)["en"]).encode()).hexdigest()
                        for s in rows.splitlines())
    out = Path("dist")/("v"+VERSION)/"Mayek-Training-Kit.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as kit:
        for name in FILES:
            kit.write(name, "Teach-Mayek/"+name)
        base = "Teach-Mayek/.work/round4/"
        kit.writestr(base+"mayek.bin", model)
        kit.writestr(base+"float.pt", weights)
        kit.writestr(base+"complete", "finished\n")
        kit.writestr(base+"use-in-desk.json", json.dumps(dict(model=BETA_MODEL, weights=WEIGHTS)))
        kit.writestr("Teach-Mayek/.work/bpcc/held-out.sha256", "\n".join(sorted(reserved))+"\n")
    print(out, len(reserved), "protected prompt fingerprints")


if __name__ == "__main__":
    build()
