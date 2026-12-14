"""Temporal clauses, dialogue, perspective and contrasting actions."""


def drills():
    people = [
        ("I", "ꯑꯩ"),
        ("We", "ꯑꯩꯈꯣꯏ"),
        ("She", "ꯃꯍꯥꯛ"),
        ("The boy", "ꯅꯨꯄꯥꯃꯆꯥ ꯑꯗꯨ"),
        ("The girl", "ꯅꯨꯄꯤꯃꯆꯥ ꯑꯗꯨ"),
        ("My mother", "ꯏꯃꯥ"),
    ]
    for person, sub in people:
        for obj, noun in [
            ("door", "ꯊꯣꯡ"),
            ("window", "ꯊꯣꯡꯅꯥꯎ"),
            ("box", "ꯕꯥꯛꯁ"),
            ("book", "ꯂꯥꯏꯔꯤꯛ"),
        ]:
            yield f"{person} slowly opened the {obj}.", f"{sub}ꯅ {noun} ꯑꯗꯨ ꯇꯞꯅ ꯍꯥꯡꯈꯤ꯫"
            yield f"{person} did not open the {obj}.", f"{sub}ꯅ {noun} ꯑꯗꯨ ꯍꯥꯡꯈꯤꯗꯦ꯫"
        for obj, noun in [
            ("sing", "ꯏꯁꯩ ꯁꯛꯄ"),
            ("cry", "ꯀꯞꯄ"),
            ("laugh", "ꯅꯣꯛꯄ"),
            ("read", "ꯄꯥꯕ"),
        ]:
            yield f"{person} began to {obj}.", f"{sub} {noun} ꯍꯧꯈꯤ꯫"
            yield f"{person} wanted to {obj}.", f"{sub} {noun[:-1]}ꯅꯤꯡꯈꯤ꯫"
        for lead, adv in [
            ("When the rain stopped", "ꯅꯣꯡ ꯆꯨꯕ ꯂꯦꯞꯂꯕꯗ"),
            ("When I woke up", "ꯑꯩ ꯃꯤꯠ ꯍꯥꯡꯂꯛꯄꯗ"),
            ("When the sun rose", "ꯅꯨꯃꯤꯠ ꯊꯣꯛꯂꯛꯄꯗ"),
        ]:
            pron = person if person == "I" else person.lower()
            yield f"{lead}, {pron} went outside.", f"{adv} {sub} ꯃꯄꯥꯟꯗ ꯊꯣꯛꯈꯤ꯫"
            yield (
                f"{lead}, {pron} was still there."
                if pron != "we"
                else f"{lead}, we were still there.",
                f"{adv} {sub} ꯃꯐꯝ ꯑꯗꯨꯗ ꯂꯩꯔꯝꯃꯤ꯫",
            )
    for speaker, agent in [
        ("I", "ꯑꯩꯅ"),
        ("she", "ꯃꯍꯥꯛꯅ"),
        ("my mother", "ꯏꯃꯥꯅ"),
        ("the old man", "ꯅꯨꯄꯥ ꯑꯍꯜ ꯑꯗꯨꯅ"),
    ]:
        for words, mni in [
            ("Where are you going", "ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ"),
            ("Are you afraid", "ꯅꯪ ꯀꯤꯕ꯭ꯔꯥ"),
            ("Why are you crying", "ꯅꯪ ꯀꯔꯤꯒꯤ ꯀꯞꯂꯤꯕꯅꯣ"),
            ("Who is there", "ꯃꯐꯝ ꯑꯗꯨꯗ ꯀꯅꯥ ꯂꯩꯕꯅꯣ"),
            ("What happened", "ꯀꯔꯤ ꯊꯣꯛꯈꯤꯕꯅꯣ"),
        ]:
            yield f"“{words}?” {speaker} asked.", f"“{mni}?” ꯍꯥꯏꯅ {agent} ꯍꯪꯈꯤ꯫"
        for words, mni in [
            ("Wait here", "ꯃꯐꯝ ꯑꯁꯤꯗ ꯉꯥꯏꯔꯣ"),
            ("I will come back", "ꯑꯩ ꯍꯜꯂꯛꯀꯅꯤ"),
            ("Do not cry", "ꯀꯞꯀꯅꯨ"),
            ("Come inside", "ꯃꯅꯨꯡꯗ ꯆꯪꯂꯛꯂꯨ"),
            ("I do not know", "ꯑꯩ ꯈꯪꯗꯦ"),
        ]:
            yield f"“{words},” {speaker} said.", f"“{mni},” ꯍꯥꯏꯅ {agent} ꯍꯥꯏꯈꯤ꯫"
