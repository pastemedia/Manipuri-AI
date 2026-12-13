"""Fictional medical language exercises. No patient records."""

import os
from pathlib import Path

DATA = Path(__file__).parent / "medical"
OUT = Path(os.environ.get("MAYEK_MEDICAL_DIR", ".work/medical"))


# The checkpoint at which each group was first scored, before learning it.
ADDITIONS = {"education": 768, "handover": 1376, "mobility": 1675}


def groups_to_score(step):
    yield "lessons", list(lessons())
    yield "cases", body("cases")
    for name, pretest in ADDITIONS.items():
        if step >= pretest:
            yield name, list(lessons(name))


def lessons(name="lessons"):
    for line in (DATA / (name + ".txt")).read_text(encoding="utf8").splitlines():
        if line:
            x, y = line.split("|")
            yield x, y


def drills():
    for part, word in [
        ("knee", "ꯈꯨꯛꯎ"),
        ("hand", "ꯈꯨꯠ"),
        ("foot", "ꯈꯣꯡ"),
        ("eye", "ꯃꯤꯠ"),
        ("ear", "ꯅꯥ"),
        ("arm", "ꯄꯥꯝꯕꯣꯝ"),
    ]:
        for side, loc in [("left", "ꯑꯣꯏꯔꯣꯝ"), ("right", "ꯌꯦꯠꯂꯣꯝ")]:
            yield f"My {side} {part} hurts.", f"ꯑꯩꯒꯤ {loc}ꯒꯤ {word} ꯅꯥꯔꯤ꯫"
            yield f"My {side} {part} does not hurt.", f"ꯑꯩꯒꯤ {loc}ꯒꯤ {word} ꯅꯥꯗꯦ꯫"
            yield f"Does your {side} {part} hurt?", f"ꯑꯗꯣꯝꯒꯤ {loc}ꯒꯤ {word} ꯅꯥꯔꯤꯕ꯭ꯔꯥ?"
    for subject, person in [
        ("The patient", "ꯑꯅꯥꯕ ꯑꯗꯨ"),
        ("The child", "ꯑꯉꯥꯡ ꯑꯗꯨ"),
        ("My mother", "ꯑꯩꯒꯤ ꯏꯃꯥ"),
        ("My father", "ꯑꯩꯒꯤ ꯏꯄꯥ"),
    ]:
        yield subject + " has a fever.", person + " ꯂꯥꯏꯍꯧꯔꯤ꯫"
        yield subject + " does not have a fever.", person + " ꯂꯥꯏꯍꯧꯗꯦ꯫"
        yield subject + " has a headache.", person + "ꯒꯤ ꯀꯣꯛ ꯆꯤꯛꯂꯤ꯫"
        yield subject + " has difficulty breathing.", person + " ꯁꯣꯔ ꯍꯣꯟꯕꯗ ꯋꯥꯔꯤ꯫"


def documents(split):
    for block in (
        (DATA / (split + ".txt")).read_text(encoding="utf8").strip().split("\n\n")
    ):
        lines = []
        for line in block.splitlines():
            columns = line.split("|")
            if len(columns) == 3:
                lines.append((*columns, True))
            else:
                x, y = columns
                lines.append(("", x, y, False))
        yield lines


def body(split):
    return [(x, y) for doc in documents(split) for prefix, x, y, lang in doc if lang]


def document(split, column=1):
    return (
        "\n\n".join(
            "\n".join(row[0] + row[column] for row in doc) for doc in documents(split)
        )
        + "\n"
    )
