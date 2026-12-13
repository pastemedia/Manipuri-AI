"""Original exercises for English to Meitei Mayek school assessment translation."""

from pathlib import Path

DATA = Path(__file__).parent / "academic"
OUT = Path(".work/academic")


def rows(split):
    return [
        tuple(line.split("|"))
        for line in (DATA / (split + ".txt")).read_text(encoding="utf8").splitlines()
        if line.strip()
    ]


def drills():
    for en, mm in [
        ("water", "ꯏꯁꯤꯡ"),
        ("air", "ꯅꯨꯡꯁꯤꯠ"),
        ("soil", "ꯂꯩꯕꯥꯛ"),
        ("sunlight", "ꯅꯨꯃꯤꯠꯀꯤ ꯃꯉꯥꯜ"),
        ("electricity", "ꯀꯔꯦꯟꯇ"),
        ("forests", "ꯎꯃꯪꯁꯤꯡ"),
        ("rivers", "ꯇꯨꯔꯦꯜꯁꯤꯡ"),
        ("plants", "ꯄꯥꯝꯕꯤꯁꯤꯡ"),
        ("trees", "ꯎꯁꯤꯡ"),
        ("rainwater", "ꯅꯣꯡꯒꯤ ꯏꯁꯤꯡ"),
        ("clean water", "ꯏꯁꯤꯡ ꯑꯁꯦꯡꯕ"),
        ("education", "ꯃꯍꯩ ꯃꯁꯤꯡ"),
    ]:
        plural = en.endswith("s")
        gen = "ꯀꯤ" if mm.endswith(("ꯛ", "ꯇ")) else "ꯒꯤ"
        yield (
            f"Why {'are' if plural else 'is'} {en} important?",
            f"{mm} ꯀꯔꯤꯒꯤ ꯃꯔꯨꯑꯣꯏꯕꯅꯣ?",
        )
        yield f"Explain the importance of {en}.", f"{mm}{gen} ꯃꯔꯨꯑꯣꯏꯕ ꯁꯟꯗꯣꯛꯅ ꯇꯥꯛꯎ꯫"
        yield f"Write a short note on {en}.", f"{mm}{gen} ꯃꯔꯃꯗ ꯋꯥꯔꯦꯡ ꯑꯇꯦꯟꯕ ꯑꯃ ꯏꯌꯨ꯫"
        yield f"List two uses of {en}.", f"{mm} ꯁꯤꯖꯤꯟꯅꯕꯒꯤ ꯃꯑꯣꯡ ꯑꯅꯤ ꯏꯌꯨ꯫"
        if en in {"electricity", "sunlight", "education", "rainwater"}:
            continue
        yield f"How can we protect {en}?", f"ꯑꯩꯈꯣꯏꯅ {mm} ꯀꯔꯝꯅ ꯉꯥꯛꯊꯣꯛꯄ ꯉꯝꯕꯒꯦ?"
    for en, mm in [
        ("evaporation", "ꯏꯁꯤꯡ ꯂꯪꯂ ꯑꯣꯟꯕ"),
        ("pollution", "ꯑꯀꯣꯏꯕ ꯐꯤꯚꯝ ꯑꯃꯡꯕ"),
        ("soil erosion", "ꯂꯩꯕꯥꯛ ꯆꯩꯊꯣꯛꯄ"),
        ("democracy", "ꯃꯤꯌꯥꯝꯒꯤ ꯂꯩꯉꯥꯛ"),
        ("a fraction", "ꯐ꯭ꯔꯦꯛꯁꯟ"),
        ("a triangle", "ꯃꯥꯏꯀꯩ ꯑꯍꯨꯝ ꯄꯥꯟꯕ ꯁꯛꯇꯝ"),
        ("a noun", "ꯅꯥꯎꯟ"),
        ("a verb", "ꯊꯧꯔꯣꯟ"),
        ("a habitat", "ꯍꯤꯡꯂꯤꯕ ꯃꯐꯝ"),
        ("a community", "ꯃꯤꯌꯥꯝ ꯀꯥꯡꯂꯨꯞ"),
        ("a map", "ꯂꯃꯒꯤ ꯂꯥꯏ"),
        ("a natural resource", "ꯃꯍꯧꯁꯥꯗꯒꯤ ꯐꯪꯕ ꯃꯥꯜ"),
        ("a food chain", "ꯐꯨꯗ ꯆꯦꯟ"),
        ("a right", "ꯍꯛ"),
    ]:
        yield f"What is {en}?", f"{mm} ꯍꯥꯏꯕꯁꯤ ꯀꯔꯤꯅꯣ?"
        yield f"What do you mean by {en}?", f"{mm} ꯍꯥꯏꯕꯁꯤ ꯀꯔꯤ ꯈꯡꯕꯒꯦ?"
        yield f"Give an example of {en}.", f"{mm} ꯑꯗꯨꯒꯤ ꯈꯨꯗꯝ ꯑꯃ ꯄꯤꯌꯨ꯫"
        yield f"Explain {en} with an example.", f"{mm} ꯈꯨꯗꯝ ꯑꯃ ꯄꯤꯗꯨꯅ ꯁꯟꯗꯣꯛꯅ ꯇꯥꯛꯎ꯫"
    for en, mm in [
        ("a bird", "ꯎꯆꯦꯛ"),
        ("a mammal", "ꯃꯃꯥꯒꯤ ꯈꯣꯝꯖꯤꯟ ꯊꯛꯄ ꯁꯥ"),
        ("a living thing", "ꯑꯍꯤꯡꯕ ꯄꯣꯠ"),
        ("a prime number", "ꯄ꯭ꯔꯥꯏꯝ ꯅꯝꯕꯔ"),
        ("an even number", "ꯑꯅꯤꯅ ꯌꯦꯟꯊꯣꯛꯄ ꯌꯥꯕ ꯃꯁꯤꯡ"),
        ("a source of water", "ꯏꯁꯤꯡ ꯐꯪꯐꯝ"),
        ("a metal", "ꯗꯥꯇꯨ"),
        ("a fruit", "ꯎꯍꯩ"),
        ("a vegetable", "ꯃꯅꯥ ꯃꯁꯤꯡ"),
        ("a root", "ꯄꯥꯃꯕꯤꯒꯤ ꯃꯔꯤ"),
        ("a noun", "ꯅꯥꯎꯟ"),
        ("a verb", "ꯊꯧꯔꯣꯟ"),
        ("a state", "ꯔꯥꯖ꯭ꯌ"),
    ]:
        yield f"Which of the following is {en}?", f"ꯃꯈꯥꯒꯤ ꯃꯅꯨꯡꯗ ꯀꯔꯝꯕꯅ {mm} ꯑꯃꯅꯣ?"
        yield f"Which of the following is NOT {en}?", f"ꯃꯈꯥꯒꯤ ꯃꯅꯨꯡꯗ ꯀꯔꯝꯕꯅ {mm} ꯅꯠꯇꯕꯅꯣ?"
        yield f"Name {en}.", f"{mm} ꯑꯃꯒꯤ ꯃꯤꯡ ꯏꯌꯨ꯫"
    for en, mm in [
        ("the passage", "ꯋꯥꯔꯦꯡ"),
        ("the poem", "ꯁꯩꯔꯦꯡ"),
        ("the story", "ꯋꯥꯔꯤ"),
        ("the letter", "ꯆꯤꯊꯤ"),
        ("the paragraph", "ꯄꯦꯔꯥꯒ꯭ꯔꯥꯐ"),
        ("the sentence", "ꯋꯥꯍꯩ ꯄꯔꯦꯡ"),
        ("the question", "ꯋꯥꯍꯪ"),
    ]:
        yield f"Read {en} carefully.", f"{mm} ꯑꯗꯨ ꯆꯦꯛꯁꯤꯟꯅ ꯄꯥꯔꯣ꯫"
        yield f"Read {en} twice.", f"{mm} ꯑꯗꯨ ꯑꯅꯤꯔꯛ ꯄꯥꯔꯣ꯫"
        yield f"Who wrote {en}?", f"{mm} ꯑꯗꯨ ꯀꯅꯥꯅ ꯏꯈꯤꯕꯅꯣ?"
        yield f"Explain {en} in your own words.", f"{mm} ꯑꯗꯨ ꯃꯁꯥꯒꯤ ꯋꯥꯍꯩꯗ ꯁꯟꯗꯣꯛꯅ ꯇꯥꯛꯎ꯫"
        yield f"Copy {en} into your notebook.", f"{mm} ꯑꯗꯨ ꯅꯣꯠꯕꯨꯛꯇ ꯁꯤꯟꯅꯗꯨꯅ ꯏꯌꯨ꯫"


def paper():
    """Four columns mark language items. Two columns mark format controls."""
    for line in (DATA / "paper.txt").read_text(encoding="utf8").splitlines():
        if not line:
            yield ("", "", "", "", False)
        else:
            cols = line.split("|")
            if len(cols) == 4:
                yield (*cols, True)
            elif len(cols) == 2:
                yield ("", *cols, "", False)
            else:
                raise ValueError(line)


def document(side=0):
    return (
        "\n".join(a + (ref if side else en) + b for a, en, ref, b, _ in paper()) + "\n"
    )


def contrast():
    """Vary the time, requested action, noun, agent and direction of a question."""
    for place, noun in [("shop", "ꯗꯨꯀꯥꯟ"), ("office", "ꯑꯣꯐꯤꯁ"), ("market", "ꯀꯩꯊꯦꯜ")]:
        for time, when in [
            ("morning", "ꯑꯌꯨꯛ"),
            ("afternoon", "ꯅꯨꯡꯊꯤꯜ"),
            ("evening", "ꯅꯨꯃꯤꯗꯥꯡ"),
        ]:
            yield (
                f"Now the {place} opens every {time}.",
                f"ꯍꯧꯖꯤꯛ {when} ꯈꯨꯗꯤꯡꯃꯛ {noun} ꯑꯗꯨ ꯍꯥꯡꯏ꯫",
            )
        yield f"When does the {place} open?", f"{noun} ꯑꯗꯨ ꯀꯔꯝꯕ ꯃꯇꯝꯗ ꯍꯥꯡꯕꯒꯦ?"
    for item, noun in [
        ("a plant", "ꯄꯥꯝꯕꯤ"),
        ("a bird", "ꯎꯆꯦꯛ"),
        ("a fish", "ꯉꯥ"),
        ("a tree", "ꯎ"),
        ("an eye", "ꯃꯤꯠ"),
    ]:
        yield (
            f"Draw {item} and label its parts.",
            f"{noun} ꯑꯃꯒꯤ ꯂꯥꯏ ꯌꯦꯛꯂꯒ ꯃꯒꯤ ꯁꯔꯨꯛꯁꯤꯡꯒꯤ ꯃꯤꯡ ꯏꯌꯨ꯫",
        )
        yield f"Draw {item}.", f"{noun} ꯑꯃꯒꯤ ꯂꯥꯏ ꯌꯦꯛꯎ꯫"
        yield f"Write the name of {item}.", f"{noun} ꯑꯃꯒꯤ ꯃꯤꯡ ꯏꯌꯨ꯫"
    for person, noun, num in [
        ("student", "ꯃꯍꯩꯔꯣꯏ", 15),
        ("girl", "ꯅꯨꯄꯤꯃꯆꯥ", 12),
        ("boy", "ꯅꯨꯄꯥꯃꯆꯥ", 18),
        ("shopkeeper", "ꯗꯨꯀꯥꯟꯗꯥꯔ", 36),
    ]:
        yield f"A {person} has {num} exercise books.", f"{noun} ꯑꯃꯒꯤ ꯅꯣꯠꯕꯨꯛ {num} ꯂꯩ꯫"
        yield (
            f"The {person} bought {num} exercise books.",
            f"{noun} ꯑꯗꯨꯅ ꯅꯣꯠꯕꯨꯛ {num} ꯂꯩꯈꯤ꯫",
        )
        yield (
            f"Where did the {person} get the money?",
            f"{noun} ꯑꯗꯨꯅ ꯁꯦꯟꯐꯝ ꯑꯗꯨ ꯀꯗꯥꯏꯗꯒꯤ ꯐꯪꯈꯤꯕꯅꯣ?",
        )
    for who, noun in [
        ("students", "ꯃꯍꯩꯔꯣꯏꯁꯤꯡ"),
        ("children", "ꯑꯉꯥꯡꯁꯤꯡ"),
        ("teachers", "ꯑꯣꯖꯥꯁꯤꯡ"),
    ]:
        yield (
            f"Last winter the {who} planted trees.",
            f"ꯍꯧꯈꯤꯕ ꯅꯨꯡꯁꯤꯠ ꯏꯪꯕ ꯊꯥꯗ {noun}ꯅ ꯎ ꯊꯥꯈꯤ꯫",
        )
        yield (
            f"The {who} cleaned an empty classroom.",
            f"{noun}ꯅ ꯀ꯭ꯂꯥꯁ ꯀꯥ ꯑꯍꯥꯡꯕ ꯑꯃ ꯁꯦꯡꯗꯣꯛꯈꯤ꯫",
        )
    yield "Read every question in this paper.", "ꯋꯥꯍꯪ ꯆꯦ ꯑꯁꯤꯗ ꯌꯥꯎꯔꯤꯕ ꯋꯥꯍꯪ ꯈꯨꯗꯤꯡꯃꯛ ꯄꯥꯔꯣ꯫"


def references(split, step):
    """Keep the historical references reproducible when a lesson is amended."""
    for x, y in rows(split):
        if step > 1008 and x == "What happens when water is heated?":
            y = "ꯏꯁꯤꯡ ꯑꯁꯥ ꯄꯤꯕꯗ ꯀꯔꯤ ꯊꯣꯛꯄꯒꯦ?"
        if step > 1248 and x == "The parents brought chairs from their homes.":
            # Match the spelling of chairs in the earlier article and community lessons.
            y = y.replace("ꯐꯝꯐꯥꯜ", "ꯐꯝꯕꯥꯜ")
        yield x, y


def splits(step):
    groups = ["lessons", "revision", "subjects", "trial"]
    if step > 1008:
        groups.append("extension")
    if step > 1248:
        groups.append("vocabulary")
    return groups
