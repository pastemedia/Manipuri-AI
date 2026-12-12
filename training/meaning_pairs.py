"""AI-authored contrastive exercises used only for parameter updates."""

from document_train import rows


def movement():
    people = [
        ("We", "ꯑꯩꯈꯣꯏ"),
        ("They", "ꯃꯈꯣꯏ"),
        ("I", "ꯑꯩ"),
        ("She", "ꯃꯍꯥꯛ"),
        ("The children", "ꯑꯉꯥꯡꯁꯤꯡ"),
        ("The students", "ꯃꯍꯩꯔꯣꯏꯁꯤꯡ"),
    ]
    for en, sub in people:
        for noun, vehicle in [("bus", "ꯕꯁꯇ"), ("train", "ꯇ꯭ꯔꯦꯟꯗ")]:
            for verb, ending in [
                ("took", "ꯇꯣꯡꯈꯤ"),
                ("did not take", "ꯇꯣꯡꯈꯤꯗꯦ"),
                ("will take", "ꯇꯣꯡꯒꯅꯤ"),
                ("will not take", "ꯇꯣꯡꯂꯣꯏ"),
            ]:
                yield f"{en} {verb} the {noun}.", f"{sub} {vehicle} {ending}꯫"
        for place, loc in [
            ("the market", "ꯀꯩꯊꯦꯜꯗ"),
            ("school", "ꯃꯍꯩꯁꯡꯗ"),
            ("the river", "ꯇꯨꯔꯦꯜꯗ"),
            ("the village", "ꯈꯨꯡꯒꯪꯗ"),
        ]:
            yield f"{en} walked to {place}.", f"{sub} ꯈꯣꯡꯅ {loc} ꯆꯠꯈꯤ꯫"
            yield f"{en} did not walk to {place}.", f"{sub} ꯈꯣꯡꯅ {loc} ꯆꯠꯈꯤꯗꯦ꯫"
            yield f"{en} went to {place} by bus.", f"{sub} ꯕꯁꯇ ꯇꯣꯡꯗꯨꯅ {loc} ꯆꯠꯈꯤ꯫"
        yield f"{en} walked home.", f"{sub} ꯈꯣꯡꯅ ꯌꯨꯝꯗ ꯍꯜꯂꯛꯈꯤ꯫"
        if en not in ("I", "She"):
            yield f"{en} walked home together.", f"{sub} ꯄꯨꯟꯅ ꯈꯣꯡꯅ ꯌꯨꯝꯗ ꯍꯜꯂꯛꯈꯤ꯫"
            yield f"{en} went home together.", f"{sub} ꯄꯨꯟꯅ ꯌꯨꯝꯗ ꯍꯜꯂꯛꯈꯤ꯫"
            yield f"{en} walked to the market together.", f"{sub} ꯄꯨꯟꯅ ꯈꯣꯡꯅ ꯀꯩꯊꯦꯜꯗ ꯆꯠꯈꯤ꯫"


def contrast():
    people = [
        ("We", "ꯑꯩꯈꯣꯏꯅ"),
        ("They", "ꯃꯈꯣꯏꯅ"),
        ("I", "ꯑꯩꯅ"),
        ("My mother", "ꯑꯩꯒꯤ ꯏꯃꯥꯅ"),
    ]
    for en, sub in people:
        for obj, noun in [("fish", "ꯉꯥ"), ("vegetables", "ꯃꯅꯥ ꯃꯁꯤꯡ"), ("rice", "ꯆꯦꯡ")]:
            for verb, pred in [
                ("bought", "ꯂꯩꯈꯤ"),
                ("sold", "ꯌꯣꯟꯈꯤ"),
                ("did not buy", "ꯂꯩꯈꯤꯗꯦ"),
                ("did not sell", "ꯌꯣꯟꯈꯤꯗꯦ"),
            ]:
                yield (
                    f"{en} {verb} {obj} at the market.",
                    f"{sub} ꯀꯩꯊꯦꯜꯗ {noun} {pred}꯫",
                )
    for en, sub in [
        ("The school", "ꯃꯍꯩꯁꯡ"),
        ("The library", "ꯂꯥꯏꯕ꯭ꯔꯦꯔꯤ"),
        ("The office", "ꯑꯣꯐꯤꯁ"),
    ]:
        for day, when in [("today", "ꯉꯁꯤ"), ("tomorrow", "ꯍꯌꯦꯡ")]:
            yield f"{en} will open {day}.", f"{when} {sub} ꯍꯥꯡꯒꯅꯤ꯫"
            yield f"{en} will not open {day}.", f"{when} {sub} ꯍꯥꯡꯂꯣꯏ꯫"
        for hour in (7, 9, 10):
            yield (
                f"{en} will open at {hour} in the morning.",
                f"ꯑꯌꯨꯛ ꯄꯨꯡ {hour} ꯇꯥꯕꯗ {sub} ꯍꯥꯡꯒꯅꯤ꯫",
            )


def corrections():
    for name in ("market", "lessons", "revision", "test", "fresh", "final", "article"):
        yield from rows(name)
    yield from movement()
    yield from contrast()


def followup():
    """Practice kinship terms and prohibitions with affirmative counterparts."""
    family = [
        ("grandmother", "ꯏꯕꯣꯛ"),
        ("grandfather", "ꯏꯄꯨꯕꯣꯛ"),
        ("elder sister", "ꯏꯆꯦ"),
    ]
    for rel, name in family:
        for who, owner, sub, target in [
            ("I", "my", "ꯑꯩ", "ꯑꯩꯒꯤ"),
            ("We", "our", "ꯑꯩꯈꯣꯏ", "ꯑꯩꯈꯣꯏꯒꯤ"),
        ]:
            for when, adv in [
                ("Yesterday", "ꯉꯔꯥꯡ"),
                ("In the morning", "ꯑꯌꯨꯛꯇ"),
                ("In the evening", "ꯅꯨꯃꯤꯗꯥꯡꯋꯥꯏꯔꯝꯗ"),
            ]:
                case = "ꯕꯨ" if name == "ꯏꯆꯦ" else "ꯄꯨ"
                yield (
                    f"{when} {who.lower() if who == 'We' else who} visited {owner} {rel}.",
                    f"{adv} {sub} {target} {name}{case} ꯎꯕ ꯆꯠꯈꯤ꯫",
                )
            for place, loc in [
                ("the market", "ꯀꯩꯊꯦꯜꯗ"),
                ("the village", "ꯈꯨꯡꯒꯪꯗ"),
                ("the shop", "ꯗꯨꯀꯥꯟꯗ"),
            ]:
                yield (
                    f"{who} went to {place} with {owner} {rel}.",
                    f"{sub} {target} {name}{'ꯒ' if name == 'ꯏꯆꯦ' else 'ꯀ'} ꯂꯣꯏꯅꯅ {loc} ꯆꯠꯈꯤ꯫",
                )
                yield (
                    f"{owner.capitalize()} {rel} walked to {place}.",
                    f"{target} {name} ꯈꯣꯡꯅ {loc} ꯆꯠꯈꯤ꯫",
                )
                yield (
                    f"{owner.capitalize()} {rel} and I walked to {place}.",
                    f"{target} {name}{'ꯒ' if name == 'ꯏꯆꯦ' else 'ꯀ'} ꯑꯩꯒ ꯈꯣꯡꯅ {loc} ꯆꯠꯈꯤ꯫",
                )
            for obj, noun in [
                ("fish", "ꯉꯥ"),
                ("vegetables", "ꯃꯅꯥ ꯃꯁꯤꯡ"),
                ("rice", "ꯆꯦꯡ"),
            ]:
                yield (
                    f"{owner.capitalize()} {rel} bought {obj}.",
                    f"{target} {name}ꯅ {noun} ꯂꯩꯈꯤ꯫",
                )
                yield (
                    f"{owner.capitalize()} {rel} did not buy {obj}.",
                    f"{target} {name}ꯅ {noun} ꯂꯩꯈꯤꯗꯦ꯫",
                )
    for en, sub in [
        ("Students", "ꯃꯍꯩꯔꯣꯏꯁꯤꯡꯅ"),
        ("Children", "ꯑꯉꯥꯡꯁꯤꯡꯅ"),
        ("Readers", "ꯑꯄꯥꯕꯁꯤꯡꯅ"),
        ("You", "ꯑꯗꯣꯝꯅ"),
    ]:
        for obj, noun in [
            ("books", "ꯂꯥꯏꯔꯤꯛꯁꯤꯡ"),
            ("bags", "ꯈꯥꯎꯁꯤꯡ"),
            ("newspapers", "ꯄꯥꯎꯆꯦꯁꯤꯡ"),
        ]:
            for place, loc in [
                ("library", "ꯂꯥꯏꯕ꯭ꯔꯦꯔꯤ"),
                ("classroom", "ꯀ꯭ꯂꯥꯁ ꯀꯥ"),
                ("hall", "ꯍꯣꯜ"),
            ]:
                for neg, suffix in [("must not", "ꯄ ꯌꯥꯗꯦ"), ("must", "ꯀꯗꯕꯅꯤ")]:
                    yield (
                        f"{en} {neg} take {obj} out of the {place}.",
                        f"{sub} {noun} {loc}ꯗꯒꯤ ꯃꯄꯥꯟꯗ ꯄꯨꯊꯣꯛ{suffix}꯫",
                    )
            yield (
                f"{en} must not leave {obj} here.",
                f"{sub} {noun} ꯃꯐꯝ ꯑꯁꯤꯗ ꯊꯝꯂꯝꯕ ꯌꯥꯗꯦ꯫",
            )
        for obj, noun in [("the door", "ꯊꯣꯡ ꯑꯗꯨ"), ("the window", "ꯊꯣꯡꯅꯥꯎ ꯑꯗꯨ")]:
            yield f"{en} must not open {obj}.", f"{sub} {noun} ꯍꯥꯡꯕ ꯌꯥꯗꯦ꯫"
            yield f"{en} must open {obj}.", f"{sub} {noun} ꯍꯥꯡꯒꯗꯕꯅꯤ꯫"
    for who, sub in [
        ("You", "ꯑꯗꯣꯝꯅ"),
        ("We", "ꯑꯩꯈꯣꯏꯅ"),
        ("They", "ꯃꯈꯣꯏꯅ"),
        ("I", "ꯑꯩꯅ"),
    ]:
        yield f"{who} do not have to pay.", f"{sub} ꯁꯦꯜ ꯄꯤꯕ ꯃꯊꯧ ꯇꯥꯗꯦ꯫"
        yield f"{who} must pay.", f"{sub} ꯁꯦꯜ ꯄꯤꯒꯗꯕꯅꯤ꯫"


def style_exercises():
    """Actions, register and time of day. Generated examples for a further trial."""
    for who, sub in [
        ("I", "ꯑꯩ"),
        ("We", "ꯑꯩꯈꯣꯏ"),
        ("They", "ꯃꯈꯣꯏ"),
        ("He", "ꯃꯍꯥꯛ"),
        ("The students", "ꯃꯍꯩꯔꯣꯏꯁꯤꯡ"),
    ]:
        for place, loc in [
            ("market", "ꯀꯩꯊꯦꯜ"),
            ("river", "ꯇꯨꯔꯦꯜ"),
            ("hospital", "ꯍꯣꯁꯄꯤꯇꯥꯜ"),
            ("library", "ꯂꯥꯏꯕ꯭ꯔꯦꯔꯤ"),
        ]:
            yield (
                f"{who} got off the bus near the {place}.",
                f"{sub} {loc} ꯑꯗꯨꯒꯤ ꯃꯅꯥꯛꯇ ꯕꯁꯇꯒꯤ ꯀꯨꯝꯊꯈꯤ꯫",
            )
            yield (
                f"{who} got on the bus near the {place}.",
                f"{sub} {loc} ꯑꯗꯨꯒꯤ ꯃꯅꯥꯛꯇ ꯕꯁꯇ ꯇꯣꯡꯈꯤ꯫",
            )
        for when, adv in [
            ("in the evening", "ꯅꯨꯃꯤꯗꯥꯡꯋꯥꯏꯔꯝꯗ"),
            ("in the morning", "ꯑꯌꯨꯛꯇ"),
            ("at night", "ꯅꯨꯃꯤꯗꯥꯡꯗ"),
        ]:
            for obj, noun in [("tea", "ꯆꯥ"), ("coffee", "ꯀꯣꯐꯤ")]:
                yield f"{who} had {obj} {when}.", f"{adv} {sub} {noun} ꯊꯛꯈꯤ꯫"
            yield f"{who} walked home {when}.", f"{adv} {sub} ꯈꯣꯡꯅ ꯌꯨꯝꯗ ꯍꯜꯂꯛꯈꯤ꯫"
        for obj, noun in [("story", "ꯋꯥꯔꯤ"), ("letter", "ꯆꯤꯊꯤ"), ("poem", "ꯁꯩꯔꯦꯡ")]:
            yield f"{who} read the {obj} aloud.", f"{sub}ꯅ {noun} ꯑꯗꯨ ꯈꯣꯜ ꯊꯣꯛꯅ ꯄꯥꯈꯤ꯫"
            yield (
                f"{who} will read the {obj} aloud.",
                f"{sub}ꯅ {noun} ꯑꯗꯨ ꯈꯣꯜ ꯊꯣꯛꯅ ꯄꯥꯒꯅꯤ꯫",
            )
    for obj, noun in [
        ("books", "ꯂꯥꯏꯔꯤꯛꯁꯤꯡ"),
        ("letters", "ꯆꯤꯊꯤꯁꯤꯡ"),
        ("stories", "ꯋꯥꯔꯤꯁꯤꯡ"),
        ("newspapers", "ꯄꯥꯎꯆꯦꯁꯤꯡ"),
    ]:
        for place, loc in [
            ("here", "ꯃꯐꯝ ꯑꯁꯤꯗ"),
            ("in the library", "ꯂꯥꯏꯕ꯭ꯔꯦꯔꯤꯗ"),
            ("at home", "ꯌꯨꯝꯗ"),
        ]:
            yield f"You can read the {obj} {place}.", f"ꯑꯗꯣꯝꯅ {loc} {noun} ꯑꯗꯨ ꯄꯥꯕ ꯌꯥꯏ꯫"
            yield f"Please leave your {obj} {place}.", f"ꯑꯗꯣꯝꯒꯤ {noun} {loc} ꯊꯝꯂꯝꯕꯤꯌꯨ꯫"
    for obj, noun in [
        ("book", "ꯂꯥꯏꯔꯤꯛ"),
        ("pen", "ꯄꯦꯟ"),
        ("bag", "ꯈꯥꯎ"),
        ("map", "ꯃꯦꯞ"),
        ("notebook", "ꯅꯣꯠꯕꯨꯛ"),
    ]:
        yield (
            f"Please return the {obj} before you go.",
            f"ꯑꯗꯣꯝ ꯆꯠꯇ꯭ꯔꯤꯉꯩ {noun} ꯑꯗꯨ ꯍꯟꯗꯣꯛꯄꯤꯌꯨ꯫",
        )
        yield f"Please bring your {obj} tomorrow.", f"ꯍꯌꯦꯡ ꯑꯗꯣꯝꯒꯤ {noun} ꯄꯨꯔꯛꯄꯤꯌꯨ꯫"
        yield (
            f"You must not leave your {obj} here.",
            f"ꯑꯗꯣꯝꯅ ꯑꯗꯣꯝꯒꯤ {noun} ꯃꯐꯝ ꯑꯁꯤꯗ ꯊꯝꯂꯝꯕ ꯌꯥꯗꯦ꯫",
        )
