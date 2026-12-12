"""Additional exercises on common meaning errors. No final comparison prompts."""


def news():
    for group, noun in [
        ("children", "ꯑꯉꯥꯡ"),
        ("students", "ꯃꯍꯩꯔꯣꯏ"),
        ("villagers", "ꯈꯨꯡꯒꯪꯒꯤ ꯃꯤ"),
        ("players", "ꯁꯥꯟꯅꯔꯣꯏ"),
    ]:
        yield (
            f"Officials said 5 {group} were still missing.",
            f"{noun} 5 ꯍꯧꯖꯤꯛ ꯐꯥꯎꯕ ꯊꯤꯕ ꯐꯪꯗ꯭ꯔꯤ ꯍꯥꯏꯅ ꯑꯣꯐꯤꯁꯔꯁꯤꯡꯅ ꯍꯥꯏꯈꯤ꯫",
        )
        yield f"The {group} have been found.", f"{noun}ꯁꯤꯡ ꯑꯗꯨ ꯊꯤꯕ ꯐꯪꯂꯦ꯫"
        yield f"3 {group} are still missing.", f"{noun} 3 ꯍꯧꯖꯤꯛ ꯐꯥꯎꯕ ꯊꯤꯕ ꯐꯪꯗ꯭ꯔꯤ꯫"
        yield (
            f"The {group} left after midnight.",
            f"ꯑꯍꯤꯡ ꯅꯣꯡꯌꯥꯏ ꯍꯦꯜꯂꯕ ꯃꯇꯨꯡꯗ {noun}ꯁꯤꯡ ꯑꯗꯨ ꯆꯠꯈꯤ꯫",
        )


def magazine():
    for relative, name in [
        ("elder brother", "ꯏꯆꯤꯟ"),
        ("elder sister", "ꯏꯆꯦ"),
        ("mother", "ꯏꯃꯥ"),
        ("father", "ꯏꯄꯥ"),
    ]:
        yield f"I watched my {relative} at work.", f"ꯑꯩꯅ {name}ꯅ ꯊꯕꯛ ꯇꯧꯕ ꯌꯦꯡꯈꯤ꯫"
        yield (
            f"My {relative} taught me to repair clocks.",
            f"{name}ꯅ ꯑꯩꯗ ꯘꯔꯤ ꯁꯦꯝꯗꯣꯛꯄ ꯇꯝꯕꯤꯈꯤꯕꯅꯤ꯫",
        )
        yield (
            f"I learnt to draw by watching my {relative}.",
            f"ꯑꯩꯅ {name}ꯕꯨ ꯌꯦꯡꯗꯨꯅ ꯂꯥꯏ ꯌꯦꯛꯄ ꯇꯝꯈꯤꯕꯅꯤ꯫",
        )
        yield f"This clock belonged to my {relative}.", f"ꯘꯔꯤ ꯑꯁꯤ {name}ꯒꯤꯅꯤ꯫"
    for obj, noun in [
        ("clocks", "ꯘꯔꯤ"),
        ("watches", "ꯈꯨꯠꯀꯤ ꯘꯔꯤ"),
        ("bicycles", "ꯁꯥꯏꯀꯜ"),
        ("cars", "ꯒꯥꯔꯤ"),
    ]:
        yield (
            f"He has been repairing {obj} for 7 years.",
            f"ꯃꯍꯥꯛꯅ {noun} ꯁꯦꯝꯗꯣꯛꯂꯛꯄ ꯆꯍꯤ 7 ꯁꯨꯔꯦ꯫",
        )
        yield f"Do you still repair {obj}?", f"ꯑꯗꯣꯝꯅ ꯍꯧꯖꯤꯛꯁꯨ {noun} ꯁꯦꯝꯗꯣꯛꯂꯤꯕ꯭ꯔꯥ?"


def prose():
    for obj, noun in [
        ("a book", "ꯂꯥꯏꯔꯤꯛ ꯑꯃ"),
        ("a letter", "ꯆꯤꯊꯤ ꯑꯃ"),
        ("a pencil", "ꯄꯦꯟꯁꯤꯜ ꯑꯃ"),
        ("a cup", "ꯀꯞ ꯑꯃ"),
    ]:
        yield f"He gave me {obj}.", f"ꯃꯍꯥꯛꯅ ꯑꯩꯗ {noun} ꯄꯤꯈꯤ꯫"
        yield f"She gave {obj} to me.", f"ꯃꯍꯥꯛꯅ ꯑꯩꯗ {noun} ꯄꯤꯈꯤ꯫"
        yield f"I held up {obj}.", f"ꯑꯩꯅ {noun} ꯄꯥꯏꯈꯠꯈꯤ꯫"
    for en, verb in [
        ("walked", "ꯈꯣꯡꯆꯠꯈꯤ"),
        ("sat", "ꯐꯝꯈꯤ"),
        ("waited", "ꯉꯥꯏꯈꯤ"),
        ("ate", "ꯆꯥꯈꯤ"),
    ]:
        yield f"We {en} in silence.", f"ꯑꯩꯈꯣꯏ ꯋꯥ ꯉꯥꯡꯗꯅ {verb}꯫"
        yield f"They {en} in silence.", f"ꯃꯈꯣꯏ ꯋꯥ ꯉꯥꯡꯗꯅ {verb}꯫"


def poetry():
    for subject, name in [
        ("the river", "ꯇꯨꯔꯦꯜ"),
        ("the moon", "ꯊꯥ"),
        ("a bird", "ꯎꯆꯦꯛ ꯑꯃ"),
        ("the wind", "ꯅꯨꯡꯁꯤꯠ"),
    ]:
        for thing, noun in [
            ("your voice", "ꯅꯪꯒꯤ ꯈꯣꯟꯖꯦꯜ"),
            ("your song", "ꯅꯪꯒꯤ ꯏꯁꯩ"),
            ("your name", "ꯅꯪꯒꯤ ꯃꯤꯡ"),
        ]:
            yield f"{subject.capitalize()} hears {thing}", f"{name}ꯅ {noun} ꯇꯥꯏ"
        yield f"Where has {subject} gone?", f"{name} ꯀꯗꯥꯏꯗ ꯆꯠꯈ꯭ꯔꯤꯕꯅꯣ?"
