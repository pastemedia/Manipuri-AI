"""Reporting, headline fragments and attributed claims for fictitious events."""


def drills():
    places = [
        ("Imphal", "ꯏꯝꯐꯥꯜꯗ"),
        ("Thoubal", "ꯊꯧꯕꯥꯜꯗ"),
        ("Bishnupur", "ꯕꯤꯁ꯭ꯅꯨꯄꯨꯔꯗ"),
        ("Manipur", "ꯃꯅꯤꯄꯨꯔꯗ"),
    ]
    days = [
        ("Monday", "ꯅꯤꯡꯊꯧꯀꯥꯕ"),
        ("Wednesday", "ꯌꯨꯝꯁꯀꯩꯁ"),
        ("Friday", "ꯏꯔꯥꯏ"),
        ("Saturday", "ꯊꯥꯡꯖ"),
    ]
    events = [
        ("book fair", "ꯂꯥꯏꯔꯤꯛ ꯃꯦꯂꯥ"),
        ("football tournament", "ꯐꯨꯠꯕꯣꯜ ꯇꯨꯔꯅꯥꯃꯦꯟꯇ"),
        ("workshop", "ꯋꯥꯔꯛꯁꯣꯞ"),
        ("training programme", "ꯇꯃꯕꯤꯕꯒꯤ ꯊꯧꯔꯝ"),
    ]
    for i, (event, noun) in enumerate(events):
        for j, (place, loc) in enumerate(places):
            day, when = days[(i + j) % 4]
            yield f"{event.capitalize()} begins in {place}", f"{loc} {noun} ꯍꯧꯈ꯭ꯔꯦ"
            yield f"{event.capitalize()} ends in {place}", f"{loc} {noun} ꯂꯣꯏꯁꯤꯟꯈ꯭ꯔꯦ"
            yield (
                f"A {event} began in {place} on {day}.",
                f"{when} ꯅꯨꯃꯤꯠꯇ {loc} {noun} ꯑꯃ ꯍꯧꯈ꯭ꯔꯦ꯫",
            )
            yield (
                f"The {event} will begin in {place} on {day}.",
                f"{when} ꯅꯨꯃꯤꯠꯇ {loc} {noun} ꯑꯗꯨ ꯍꯧꯒꯅꯤ꯫",
            )
            yield f"The {event} ended on {day}.", f"{when} ꯅꯨꯃꯤꯠꯇ {noun} ꯑꯗꯨ ꯂꯣꯏꯁꯤꯟꯈ꯭ꯔꯦ꯫"
        for j, (role, agent) in enumerate(
            [
                ("organisers", "ꯁꯤꯟꯗꯣꯛꯄꯁꯤꯡꯅ"),
                ("officials", "ꯑꯣꯐꯤꯁꯔꯁꯤꯡꯅ"),
                ("teachers", "ꯑꯣꯖꯥꯁꯤꯡꯅ"),
            ]
        ):
            n = [40, 65, 120, 25][(i + j) % 4]
            yield (
                f"According to the {role}, {n} students took part in the {event}.",
                f"{agent} ꯍꯥꯏꯔꯤꯕ ꯃꯇꯨꯡ ꯏꯟꯅ {noun} ꯑꯗꯨꯗ ꯃꯍꯩꯔꯣꯏ {n} ꯁꯔꯨꯛ ꯌꯥꯈꯤ꯫",
            )
            yield (
                f"The {role} said the {event} would begin tomorrow.",
                f"ꯍꯌꯦꯡ {noun} ꯑꯗꯨ ꯍꯧꯒꯅꯤ ꯍꯥꯏꯅ {agent} ꯍꯥꯏꯈꯤ꯫",
            )
            yield (
                f"The {event} has not been cancelled, the {role} said.",
                f"{noun} ꯑꯗꯨ ꯀꯛꯊꯠꯈꯤꯗꯦ ꯍꯥꯏꯅ {agent} ꯍꯥꯏꯈꯤ꯫",
            )
    for i, (obj, target) in enumerate(
        [
            ("school", "ꯃꯍꯩꯁꯡ"),
            ("library", "ꯂꯥꯏꯕ꯭ꯔꯦꯔꯤ"),
            ("market", "ꯀꯩꯊꯦꯜ"),
            ("hospital", "ꯍꯣꯁꯄꯤꯇꯥꯜ"),
            ("bridge", "ꯊꯣꯡ"),
        ]
    ):
        for j, (place, loc) in enumerate(places):
            day, when = days[(i + j + 1) % 4]
            yield f"New {obj} opens in {place}", f"{loc} {target} ꯑꯅꯧꯕ ꯍꯥꯡꯗꯣꯛꯈ꯭ꯔꯦ"
            yield (
                f"A new {obj} was opened in {place} on {day}.",
                f"{when} ꯅꯨꯃꯤꯠꯇ {loc} {target} ꯑꯅꯧꯕ ꯑꯃ ꯍꯥꯡꯗꯣꯛꯈ꯭ꯔꯦ꯫",
            )
            yield (
                f"Officials said the {obj} would reopen on {day}.",
                f"{when} ꯅꯨꯃꯤꯠꯇ {target} ꯑꯗꯨ ꯑꯃꯨꯛ ꯍꯟꯅ ꯍꯥꯡꯗꯣꯛꯀꯅꯤ ꯍꯥꯏꯅ ꯑꯣꯐꯤꯁꯔꯁꯤꯡꯅ ꯍꯥꯏꯈꯤ꯫",
            )
            yield (
                f"The {obj} will remain closed on {day}.",
                f"{when} ꯅꯨꯃꯤꯠꯇ {target} ꯑꯗꯨ ꯍꯥꯡꯂꯣꯏ꯫",
            )
        yield (
            f"The {obj} has not yet reopened.",
            f"{target} ꯑꯗꯨ ꯍꯧꯖꯤꯛ ꯐꯥꯎꯕ ꯑꯃꯨꯛ ꯍꯟꯅ ꯍꯥꯡꯗꯣꯛꯇ꯭ꯔꯤ꯫",
        )
