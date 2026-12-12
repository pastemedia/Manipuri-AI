"""Magazine profiles, process descriptions, captions and interview questions."""


def drills():
    crafts = [
        ("weave", "ꯐꯤ ꯁꯥꯕ"),
        ("make baskets", "ꯊꯨꯝꯒꯣꯛ ꯁꯥꯕ"),
        ("make pots", "ꯆꯐꯨ ꯁꯥꯕ"),
        ("draw", "ꯂꯥꯏ ꯌꯦꯛꯄ"),
        ("sing", "ꯏꯁꯩ ꯁꯛꯄ"),
        ("dance", "ꯖꯒꯣꯏ ꯁꯥꯕ"),
    ]
    for i, (skill, noun) in enumerate(crafts):
        yield f"Where did you learn to {skill}?", f"ꯑꯗꯣꯝꯅ {noun} ꯀꯗꯥꯏꯗꯒꯤ ꯇꯝꯈꯤꯕꯅꯣ?"
        yield f"Who taught you to {skill}?", f"ꯑꯗꯣꯝꯗ {noun} ꯀꯅꯥꯅ ꯇꯝꯕꯤꯈꯤꯕꯅꯣ?"
        yield f"Why did you decide to {skill}?", f"ꯑꯗꯣꯝꯅ {noun} ꯀꯔꯤꯒꯤ ꯋꯥꯔꯦꯞ ꯂꯧꯈꯤꯕꯅꯣ?"
        for j, (relative, own, third) in enumerate(
            [
                ("mother", "ꯏꯃꯥ", "ꯃꯃꯥ"),
                ("father", "ꯏꯄꯥ", "ꯃꯄꯥ"),
                ("elder sister", "ꯏꯆꯦ", "ꯃꯆꯦ"),
                ("grandmother", "ꯏꯕꯣꯛ", "ꯃꯕꯣꯛ"),
            ]
        ):
            case = "ꯇꯒꯤ" if j == 3 else "ꯗꯒꯤ"
            yield (
                f"I learnt to {skill} from my {relative}.",
                f"ꯑꯩꯅ ꯑꯩꯒꯤ {own}{case} {noun} ꯇꯝꯈꯤꯕꯅꯤ꯫",
            )
            yield (
                f"She learned to {skill} from her {relative}.",
                f"ꯃꯍꯥꯛꯅ {third}{case} {noun} ꯇꯝꯈꯤꯕꯅꯤ꯫",
            )
            yield (
                f"His {relative} taught him to {skill}.",
                f"ꯃꯍꯥꯛꯀꯤ {third}ꯅ ꯃꯍꯥꯛꯇ {noun} ꯇꯝꯕꯤꯈꯤꯕꯅꯤ꯫",
            )
        n = 8 + i
        yield (
            f"She began to {skill} at the age of {n}.",
            f"ꯃꯍꯥꯛ ꯆꯍꯤ {n} ꯁꯨꯕꯗ {noun} ꯍꯧꯈꯤꯕꯅꯤ꯫",
        )
        yield (
            f"Now she teaches children to {skill}.",
            f"ꯍꯧꯖꯤꯛ ꯃꯍꯥꯛꯅ ꯑꯉꯥꯡꯁꯤꯡꯗ {noun} ꯇꯝꯕꯤ꯫",
        )
    for i, (obj, noun) in enumerate(
        [
            ("basket", "ꯊꯨꯝꯒꯣꯛ"),
            ("mat", "ꯐꯥꯛ"),
            ("pot", "ꯆꯐꯨ"),
            ("boat", "ꯍꯤ"),
            ("toy", "ꯁꯥꯟꯅꯄꯣꯠ"),
        ]
    ):
        yield f"How long does it take to make a {obj}?", f"{noun} ꯑꯃ ꯁꯥꯕꯗ ꯃꯇꯝ ꯀꯌꯥ ꯆꯪꯕꯒꯦ?"
        yield f"Each {obj} is made by hand.", f"{noun} ꯈꯨꯗꯤꯡꯃꯛ ꯈꯨꯠꯅ ꯁꯥꯕꯅꯤ꯫"
        yield (
            f"It takes {i + 2} days to make a {obj}.",
            f"{noun} ꯑꯃ ꯁꯥꯕꯗ ꯅꯨꯃꯤꯠ {i + 2} ꯆꯪꯏ꯫",
        )
        yield f"Every {obj} tells a story.", f"{noun} ꯈꯨꯗꯤꯡꯃꯛꯅ ꯋꯥꯔꯤ ꯑꯃꯃꯝ ꯍꯥꯏꯔꯤ꯫"
    for en, loc in [
        ("the lake", "ꯄꯥꯠ"),
        ("the river", "ꯇꯨꯔꯦꯜ"),
        ("the market", "ꯀꯩꯊꯦꯜ"),
        ("the village", "ꯈꯨꯡꯒꯪ"),
    ]:
        for obj, noun in [
            ("life", "ꯄꯨꯟꯁꯤ"),
            ("a morning", "ꯑꯌꯨꯛ ꯑꯃ"),
            ("a day", "ꯅꯨꯃꯤꯠ ꯑꯃ"),
            ("an evening", "ꯅꯨꯃꯤꯗꯥꯡꯋꯥꯏꯔꯝ ꯑꯃ"),
        ]:
            prep = "by" if en in ("the lake", "the river") else "in"
            place = loc + " ꯃꯄꯥꯟꯗ" if prep == "by" else loc + "ꯗ"
            yield f"{obj.capitalize()} {prep} {en}", f"{place} {noun}"
