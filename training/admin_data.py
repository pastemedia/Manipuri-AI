"""Original formal register examples. Dates, quantities and events are fictional."""

from pathlib import Path

DATA = Path(__file__).parent / "administrative"
OUT = Path(".work/admin")


def rows(name):
    for line in (DATA / (name + ".txt")).read_text(encoding="utf8").splitlines():
        if line:
            en, ref = line.split("|")
            yield en, ref


def drills():
    for x, y in [
        ("report", "ꯔꯤꯄꯣꯔꯠ"),
        ("application", "ꯍꯥꯏꯖꯆꯦ"),
        ("certificate", "ꯁꯔꯇꯤꯐꯤꯀꯦꯠ"),
        ("letter", "ꯆꯤꯊꯤ"),
        ("form", "ꯐꯣꯔꯝ"),
        ("receipt", "ꯔꯁꯤꯗ"),
        ("list", "ꯄꯔꯤꯡ"),
        ("file", "ꯐꯥꯏꯜ"),
        ("proposal", "ꯊꯧꯔꯥꯡ"),
        ("statement", "ꯁ꯭ꯇꯦꯠꯃꯦꯟꯠ"),
    ]:
        yield f"Please submit the {x}.", f"{y} ꯑꯗꯨ ꯄꯤꯁꯤꯟꯕꯤꯌꯨ꯫"
        yield f"Please verify the {x}.", f"{y} ꯑꯗꯨ ꯌꯦꯡꯁꯤꯟꯕꯤꯌꯨ꯫"
        yield f"Please send a copy of the {x}.", f"{y} ꯑꯗꯨꯒꯤ ꯀꯣꯄꯤ ꯑꯃ ꯊꯥꯕꯤꯌꯨ꯫"
        yield f"The {x} is enclosed.", f"{y} ꯑꯗꯨ ꯍꯥꯞꯆꯤꯜꯂꯛꯂꯤ꯫"
        yield (
            f"The {x} must be submitted within 5 days.",
            f"{y} ꯑꯗꯨ ꯅꯨꯃꯤꯠ 5ꯒꯤ ꯃꯅꯨꯡꯗ ꯄꯤꯁꯤꯟꯒꯗꯕꯅꯤ꯫",
        )
        yield f"We have not received the {x}.", f"ꯑꯩꯈꯣꯏꯅ {y} ꯑꯗꯨ ꯐꯪꯗꯦ꯫"
    for x, y in [
        ("members", "ꯃꯦꯝꯕꯔꯁꯤꯡ"),
        ("officers", "ꯑꯣꯐꯤꯁꯔꯁꯤꯡ"),
        ("applicants", "ꯍꯥꯏꯖꯔꯤꯕꯁꯤꯡ"),
        ("teachers", "ꯑꯣꯖꯥꯁꯤꯡ"),
        ("employees", "ꯊꯕꯛ ꯁꯨꯕ ꯃꯤꯁꯤꯡ"),
    ]:
        who = x.capitalize()
        yield f"{who} must attend the meeting.", f"{y}ꯅ ꯃꯤꯇꯤꯡ ꯑꯗꯨꯗ ꯁꯔꯨꯛ ꯌꯥꯒꯗꯕꯅꯤ꯫"
        yield f"{who} may attend the meeting.", f"{y}ꯅ ꯃꯤꯇꯤꯡ ꯑꯗꯨꯗ ꯁꯔꯨꯛ ꯌꯥꯕ ꯌꯥꯏ꯫"
        yield f"{who} must sign the register.", f"{y}ꯅ ꯔꯦꯖꯤꯁꯇꯔꯗ ꯈꯨꯠꯌꯦꯛ ꯄꯤꯒꯗꯕꯅꯤ꯫"
        yield f"{who} must not remove the files.", f"{y}ꯅ ꯐꯥꯏꯜꯁꯤꯡ ꯑꯗꯨ ꯄꯨꯊꯣꯛꯄ ꯌꯥꯗꯦ꯫"
        yield f"{who} are requested to arrive on time.", f"{y}ꯅ ꯃꯇꯝ ꯆꯥꯅ ꯂꯥꯛꯄꯤꯅꯕ ꯍꯥꯏꯖꯔꯤ꯫"
    for day, word in zip(
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        ["ꯅꯤꯡꯊꯧꯀꯥꯕ", "ꯂꯩꯕꯥꯛꯄꯣꯛꯄ", "ꯌꯨꯝꯁꯀꯩꯁ", "ꯁꯒꯣꯜꯁꯦꯟ", "ꯏꯔꯥꯏ", "ꯊꯥꯡꯖ", "ꯅꯣꯡꯃꯥꯏꯖꯤꯡ"],
        strict=True,
    ):
        yield f"The office will remain closed on {day}.", f"{word} ꯅꯨꯃꯤꯠꯇ ꯑꯣꯐꯤꯁ ꯊꯤꯡꯒꯅꯤ꯫"
        yield f"The meeting will be held on {day}.", f"{word} ꯅꯨꯃꯤꯠꯇ ꯃꯤꯇꯤꯡ ꯑꯗꯨ ꯄꯥꯡꯊꯣꯛꯀꯅꯤ꯫"
        yield (
            f"Please submit the form before {day}.",
            f"{word} ꯅꯨꯃꯤꯠꯀꯤ ꯃꯃꯥꯡꯗ ꯐꯣꯔꯝ ꯑꯗꯨ ꯄꯤꯁꯤꯟꯕꯤꯌꯨ꯫",
        )


def documents(name="check"):
    """Each block is one original document, with body lines scored separately."""
    raw = (DATA / (name + ".txt")).read_text(encoding="utf8").strip()
    for block in raw.split("\n\n"):
        lines = []
        for line in block.splitlines():
            cols = line.split("|")
            if len(cols) == 3:
                lines.append((*cols, True))
            else:
                en, y = cols
                lines.append(("", en, y, False))
        yield lines


def document(index=1, name="check"):
    return (
        "\n\n".join(
            "\n".join(row[0] + row[index] for row in doc) for doc in documents(name)
        )
        + "\n"
    )
