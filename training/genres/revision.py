"""Extra contrastive exercises after the first development reading."""


def news():
    for en, loc in [
        ("Imphal", "ꯏꯝꯐꯥꯜꯗ"),
        ("Thoubal", "ꯊꯧꯕꯥꯜꯗ"),
        ("the village", "ꯈꯨꯡꯒꯪ ꯑꯗꯨꯗ"),
        ("the town", "ꯁꯍꯔ ꯑꯗꯨꯗ"),
    ]:
        for obj, noun, n in [
            ("houses", "ꯌꯨꯝ", 25),
            ("schools", "ꯃꯍꯩꯁꯡ", 4),
            ("bridges", "ꯊꯣꯡ", 2),
        ]:
            yield (
                f"Floods damaged {n} {obj} in {en}.",
                f"{loc} ꯏꯁꯤꯡ ꯆꯥꯎꯕꯅ {noun} {n} ꯀꯥꯏꯊꯣꯛꯈꯤ꯫",
            )
            yield (
                f"Heavy rain damaged {n} {obj} in {en} yesterday.",
                f"ꯉꯔꯥꯡ {loc} ꯅꯣꯡ ꯀꯟꯅ ꯆꯨꯕꯅ {noun} {n} ꯀꯥꯏꯊꯣꯛꯈꯤ꯫",
            )
        for event, noun in [
            ("science fair", "ꯁꯥꯏꯟꯁ ꯃꯦꯂꯥ"),
            ("film festival", "ꯐꯤꯜꯝ ꯐꯦꯁꯇꯤꯚꯦꯜ"),
            ("art exhibition", "ꯂꯥꯏꯌꯦꯛ ꯑꯦꯛꯖꯤꯕꯤꯁꯟ"),
        ]:
            yield f"A {event} will be held in {en}.", f"{loc} {noun} ꯑꯃ ꯄꯥꯡꯊꯣꯛꯀꯅꯤ꯫"
            yield (
                f"Officials said the {event} would be held in {en}.",
                f"{loc} {noun} ꯑꯗꯨ ꯄꯥꯡꯊꯣꯛꯀꯅꯤ ꯍꯥꯏꯅ ꯑꯣꯐꯤꯁꯔꯁꯤꯡꯅ ꯍꯥꯏꯈꯤ꯫",
            )
            yield f"The {event} began in {en} yesterday.", f"ꯉꯔꯥꯡ {loc} {noun} ꯑꯗꯨ ꯍꯧꯈꯤ꯫"
    for term, sub in [
        ("the police", "ꯄꯨꯂꯤꯁꯅ"),
        ("the organisers", "ꯁꯤꯟꯗꯣꯛꯄꯁꯤꯡꯅ"),
        ("the officials", "ꯑꯣꯐꯤꯁꯔꯁꯤꯡꯅ"),
    ]:
        for claim, phrase in [
            ("the road was closed", "ꯂꯝꯕꯤ ꯑꯗꯨ ꯂꯣꯟꯈꯤ"),
            ("the road was not closed", "ꯂꯝꯕꯤ ꯑꯗꯨ ꯂꯣꯟꯈꯤꯗꯦ"),
            ("2 people were injured", "ꯃꯤ 2 ꯑꯁꯣꯛ ꯑꯄꯟ ꯅꯪꯈꯤ"),
            ("no one was hurt", "ꯃꯤ ꯑꯃꯠꯇꯥ ꯑꯁꯣꯛ ꯑꯄꯟ ꯅꯪꯈꯤꯗꯦ"),
        ]:
            yield f"{term.capitalize()} said {claim}.", f"{phrase} ꯍꯥꯏꯅ {sub} ꯍꯥꯏꯈꯤ꯫"
            yield f"According to {term}, {claim}.", f"{sub} ꯍꯥꯏꯔꯤꯕ ꯃꯇꯨꯡ ꯏꯟꯅ {phrase}꯫"


def magazine():
    for i, (craft, verb, product) in enumerate(
        [
            ("weaving", "ꯐꯤ ꯁꯥꯔꯛꯄ", "ꯐꯤ"),
            ("making pots", "ꯆꯐꯨ ꯁꯥꯔꯛꯄ", "ꯆꯐꯨ"),
            ("making mats", "ꯐꯥꯛ ꯁꯥꯔꯛꯄ", "ꯐꯥꯛ"),
            ("making baskets", "ꯊꯨꯝꯒꯣꯛ ꯁꯥꯔꯛꯄ", "ꯊꯨꯝꯒꯣꯛ"),
            ("making boats", "ꯍꯤ ꯁꯥꯔꯛꯄ", "ꯍꯤ"),
        ]
    ):
        for j, (who, sub) in enumerate(
            [
                ("She has", "ꯃꯍꯥꯛꯅ"),
                ("My mother has", "ꯏꯃꯥꯅ"),
                ("They have", "ꯃꯈꯣꯏꯅ"),
                ("I have", "ꯑꯩꯅ"),
            ]
        ):
            n = 5 * (i + j + 1)
            yield f"{who} been {craft} for {n} years.", f"{sub} {verb} ꯆꯍꯤ {n} ꯁꯨꯔꯦ꯫"
            yield (
                f"{who} been {craft} for more than {n} years.",
                f"{sub} {verb} ꯆꯍꯤ {n} ꯍꯦꯜꯂꯦ꯫",
            )
        yield f"How long have you been {craft}?", f"ꯑꯗꯣꯝꯅ {verb} ꯃꯇꯝ ꯀꯌꯥ ꯁꯨꯔꯕꯒꯦ?"
        if i > 0:
            obj = craft.split()[1]
            yield (
                f"How many {obj} do you make each week?",
                f"ꯑꯗꯣꯝꯅ ꯆꯌꯣꯜ ꯈꯨꯗꯤꯡꯃꯛ {product} ꯀꯌꯥ ꯁꯥꯕꯒꯦ?",
            )
    for relative, noun in [("mother", "ꯃꯃꯥ"), ("father", "ꯃꯄꯥ"), ("elder sister", "ꯃꯆꯦ")]:
        yield (
            f"She learnt the craft from her {relative}.",
            f"ꯃꯍꯥꯛꯅ {noun}ꯗꯒꯤ ꯈꯨꯠꯍꯩ ꯑꯁꯤ ꯇꯝꯈꯤꯕꯅꯤ꯫",
        )
        yield (
            f"His {relative} taught him the craft.",
            f"ꯃꯍꯥꯛꯀꯤ {noun}ꯅ ꯃꯍꯥꯛꯇ ꯈꯨꯠꯍꯩ ꯑꯁꯤ ꯇꯝꯕꯤꯈꯤꯕꯅꯤ꯫",
        )
    for x, y in [
        ("tea", "ꯆꯥ"),
        ("wood", "ꯎ"),
        ("flowers", "ꯂꯩ"),
        ("rain", "ꯅꯣꯡ"),
        ("coffee", "ꯀꯣꯐꯤ"),
    ]:
        yield (
            f"The first thing you notice is the smell of {x}.",
            f"ꯑꯍꯥꯟꯕꯗ ꯈꯪꯂꯛꯄꯗꯨ {y}ꯒꯤ ꯃꯅꯝꯅꯤ꯫",
        )


def poetry():
    for i, (place, loc) in enumerate(
        [
            ("the wind", "ꯅꯨꯡꯁꯤꯠꯇ"),
            ("the night", "ꯑꯍꯤꯡꯗ"),
            ("the river", "ꯇꯨꯔꯦꯜꯗ"),
            ("the sky", "ꯅꯣꯡꯃꯗꯣꯟꯗ"),
            ("my dreams", "ꯑꯩꯒꯤ ꯃꯪꯂꯥꯟꯗ"),
        ]
    ):
        for thing, noun in [
            ("voice", "ꯈꯣꯟꯖꯦꯜ"),
            ("song", "ꯏꯁꯩ"),
            ("name", "ꯃꯤꯡ"),
            ("laughter", "ꯅꯣꯛꯄꯒꯤ ꯃꯈꯣꯜ"),
        ]:
            yield f"I hear your {thing} in {place}", f"{loc} ꯑꯩꯅ ꯅꯪꯒꯤ {noun} ꯇꯥꯏ"
        for thing, noun in [("face", "ꯃꯥꯏꯊꯣꯡ"), ("eyes", "ꯃꯤꯠ"), ("shadow", "ꯃꯃꯤ")]:
            yield f"I see your {thing} in {place}", f"{loc} ꯑꯩꯅ ꯅꯪꯒꯤ {noun} ꯎꯏ"
    for place, loc in [
        ("bridge", "ꯊꯣꯡ"),
        ("tree", "ꯎ"),
        ("house", "ꯌꯨꯝ"),
        ("gate", "ꯒꯦꯠ"),
        ("road", "ꯂꯝꯕꯤ"),
    ]:
        for who, sub in [("You", "ꯅꯪ"), ("We", "ꯑꯩꯈꯣꯏ"), ("The stars", "ꯊꯋꯥꯟꯃꯤꯆꯛꯁꯤꯡ")]:
            yield f"{who} wait by the old {place}", f"{sub} {loc} ꯑꯔꯤꯕ ꯑꯗꯨꯒꯤ ꯅꯥꯛꯇ ꯉꯥꯏꯔꯤ"
        yield f"I wait for you by the {place}", f"ꯑꯩ {loc} ꯑꯗꯨꯒꯤ ꯅꯥꯛꯇ ꯅꯪꯕꯨ ꯉꯥꯏꯔꯤ"
    for what, noun in [
        ("moon", "ꯊꯥ"),
        ("rain", "ꯅꯣꯡ"),
        ("wind", "ꯅꯨꯡꯁꯤꯠ"),
        ("river", "ꯇꯨꯔꯦꯜ"),
        ("stars", "ꯊꯋꯥꯟꯃꯤꯆꯛꯁꯤꯡ"),
    ]:
        for thing, obj in [("name", "ꯃꯤꯡ"), ("voice", "ꯈꯣꯟꯖꯦꯜ"), ("face", "ꯃꯥꯏꯊꯣꯡ")]:
            yield (
                f"The {what} remember{'s' if what != 'stars' else ''} your {thing}",
                f"{noun}ꯅ ꯅꯪꯒꯤ {obj} ꯅꯤꯡꯁꯤꯡꯏ",
            )


def prose():
    for when, adv in [
        ("When we arrived", "ꯑꯩꯈꯣꯏ ꯌꯧꯕꯗ"),
        ("When I came back", "ꯑꯩ ꯍꯜꯂꯛꯄꯗ"),
        ("When I woke up", "ꯑꯩ ꯃꯤꯠ ꯍꯥꯡꯂꯛꯄꯗ"),
        ("When she reached home", "ꯃꯍꯥꯛ ꯌꯨꯝꯗ ꯌꯧꯕꯗ"),
    ]:
        for ob, noun in [("door", "ꯊꯣꯡ"), ("window", "ꯊꯣꯡꯅꯥꯎ"), ("box", "ꯕꯥꯛꯁ")]:
            yield f"{when}, the {ob} was open.", f"{adv} {noun} ꯑꯗꯨ ꯍꯥꯡꯂꯝꯃꯤ꯫"
            yield f"{when}, the {ob} was still open.", f"{adv} {noun} ꯑꯗꯨ ꯍꯥꯡꯗꯨꯅ ꯂꯩꯔꯝꯃꯤ꯫"
            yield f"{when}, the {ob} was closed.", f"{adv} {noun} ꯑꯗꯨ ꯂꯣꯟꯂꯝꯃꯤ꯫"
    for who, sub in [
        ("He", "ꯃꯍꯥꯛꯅ"),
        ("My mother", "ꯏꯃꯥꯅ"),
        ("The old man", "ꯅꯨꯄꯥ ꯑꯍꯜ ꯑꯗꯨꯅ"),
        ("The child", "ꯑꯉꯥꯡ ꯑꯗꯨꯅ"),
    ]:
        yield f"{who} took my hand.", f"{sub} ꯑꯩꯒꯤ ꯈꯨꯠ ꯄꯥꯏꯈꯤ꯫"
        yield f"{who} called my name.", f"{sub} ꯑꯩꯒꯤ ꯃꯤꯡ ꯀꯧꯈꯤ꯫"
        for obj, noun in [("me", "ꯑꯩꯕꯨ"), ("her", "ꯃꯍꯥꯛꯄꯨ"), ("us", "ꯑꯩꯈꯣꯏꯕꯨ")]:
            yield f"{who} did not recognise {obj}.", f"{sub} {noun} ꯁꯛ ꯈꯪꯈꯤꯗꯦ꯫"
            yield f"{who} recognised {obj}.", f"{sub} {noun} ꯁꯛ ꯈꯪꯈꯤ꯫"
    for who, sub in [
        ("I", "ꯑꯩ"),
        ("He", "ꯃꯍꯥꯛ"),
        ("She", "ꯃꯍꯥꯛ"),
        ("The child", "ꯑꯉꯥꯡ ꯑꯗꯨ"),
    ]:
        yield f"{who} was crying.", f"{sub} ꯀꯞꯂꯝꯃꯤ꯫"
        yield f"{who} was not crying.", f"{sub} ꯀꯞꯂꯝꯗꯦ꯫"
        yield f"{who} was angry.", f"{sub} ꯁꯥꯎꯔꯝꯃꯤ꯫"
