"""Short free verse. Prefer intimate address, direct images and recurring parallel lines."""


def drills():
    scenes = [
        ("At dawn", "ꯅꯨꯃꯤꯠ ꯊꯣꯛꯂꯛꯄꯗ"),
        ("At night", "ꯑꯍꯤꯡꯗ"),
        ("In the rain", "ꯅꯣꯡꯒꯤ ꯃꯔꯛꯇ"),
        ("By the river", "ꯇꯨꯔꯦꯜ ꯃꯄꯥꯟꯗ"),
        ("Under the tree", "ꯎ ꯃꯈꯥꯗ"),
        ("In the dark", "ꯑꯃꯝꯕꯗ"),
    ]
    images = [
        ("the moon", "ꯊꯥ"),
        ("the stars", "ꯊꯋꯥꯟꯃꯤꯆꯛꯁꯤꯡ"),
        ("your face", "ꯅꯪꯒꯤ ꯃꯥꯏꯊꯣꯡ"),
        ("my home", "ꯑꯩꯒꯤ ꯌꯨꯝ"),
        ("a little bird", "ꯎꯆꯦꯛꯃꯆꯥ ꯑꯃ"),
        ("a white flower", "ꯂꯩ ꯑꯉꯧꯕ ꯑꯃ"),
    ]
    sounds = [
        ("your voice", "ꯅꯪꯒꯤ ꯈꯣꯟꯖꯦꯜ"),
        ("the wind", "ꯅꯨꯡꯁꯤꯠꯀꯤ ꯃꯈꯣꯜ"),
        ("your song", "ꯅꯪꯒꯤ ꯏꯁꯩ"),
        ("the sound of water", "ꯏꯁꯤꯡꯒꯤ ꯃꯈꯣꯜ"),
        ("my mother calling me", "ꯏꯃꯥꯅ ꯑꯩꯕꯨ ꯀꯧꯕ"),
    ]
    for en, mni in scenes:
        for obj, noun in images:
            yield f"{en} I see {obj}", f"{mni} ꯑꯩꯅ {noun} ꯎꯏ"
            yield f"{en} I remember {obj}", f"{mni} ꯑꯩꯅ {noun} ꯅꯤꯡꯁꯤꯡꯏ"
        for obj, noun in sounds:
            yield f"{en} I hear {obj}", f"{mni} ꯑꯩꯅ {noun} ꯇꯥꯏ"
            yield f"{en} I hear only {obj}", f"{mni} ꯑꯩꯅ {noun} ꯈꯛꯇꯡ ꯇꯥꯏ"
        yield f"{en} I wait for you", f"{mni} ꯑꯩ ꯅꯪꯕꯨ ꯉꯥꯏꯔꯤ"
        yield f"{en} I call your name", f"{mni} ꯑꯩꯅ ꯅꯪꯒꯤ ꯃꯤꯡ ꯀꯧꯏ"
    for obj, noun in images + sounds:
        yield f"I still remember {obj}", f"ꯍꯧꯖꯤꯛꯁꯨ ꯑꯩꯅ {noun} ꯅꯤꯡꯁꯤꯡꯂꯤ"
        yield f"I will not forget {obj}", f"ꯑꯩꯅ {noun} ꯀꯥꯎꯔꯣꯏ"
        yield f"Do you remember {obj}?", f"ꯅꯪꯅ {noun} ꯅꯤꯡꯁꯤꯡꯕ꯭ꯔꯥ?"
    for obj, noun in [
        ("the river", "ꯇꯨꯔꯦꯜ"),
        ("the wind", "ꯅꯨꯡꯁꯤꯠ"),
        ("the rain", "ꯅꯣꯡ"),
        ("the moon", "ꯊꯥ"),
        ("the night", "ꯑꯍꯤꯡ"),
    ]:
        yield f"{obj.capitalize()} sings to me", f"{noun}ꯅ ꯑꯩꯗ ꯏꯁꯩ ꯁꯛꯄꯤ"
        yield f"{obj.capitalize()} calls my name", f"{noun}ꯅ ꯑꯩꯒꯤ ꯃꯤꯡ ꯀꯧꯏ"
        yield f"{obj.capitalize()} knows my name", f"{noun}ꯅ ꯑꯩꯒꯤ ꯃꯤꯡ ꯈꯪꯏ"
        yield f"{obj.capitalize()} does not answer", f"{noun}ꯅ ꯄꯥꯎꯈꯨꯝ ꯄꯤꯗꯦ"
