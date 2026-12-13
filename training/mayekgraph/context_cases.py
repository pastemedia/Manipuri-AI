"""Original English contrasts for review only. Never compiled into a pack."""

# The label describes the reading to check, not a reference translation.
IDIOMS = [
    (
        "container",
        "He kicked the bucket across the yard.",
        "death",
        "My uncle kicked the bucket after a long illness.",
    ),
    (
        "food",
        "Who spilled the beans on the floor?",
        "disclosure",
        "Who spilled the beans about the party?",
    ),
    (
        "traffic",
        "Did you see the green light at the crossing?",
        "permission",
        "The team got the green light for the project.",
    ),
    (
        "temperature",
        "She washed the cup in hot water.",
        "trouble",
        "He was in hot water for lying.",
    ),
    (
        "frozen water",
        "They broke the ice on the lake.",
        "ease tension",
        "The teacher broke the ice with a joke.",
    ),
    (
        "impact",
        "The mango hit the road.",
        "departure",
        "We hit the road before sunrise.",
    ),
    ("shore", "We sat on the rocks.", "failing", "Their marriage was on the rocks."),
    (
        "laundry",
        "She opened the washer and threw in the towel.",
        "quit",
        "After three defeats the team threw in the towel.",
    ),
    (
        "wires",
        "Did the puppeteer pull strings?",
        "influence",
        "Did the manager pull strings to get the job?",
    ),
    (
        "paper",
        "She cut corners off the paper.",
        "shortcuts",
        "The builders cut corners to save money.",
    ),
]
VERBS = [
    (
        "motion",
        "The children run to school every morning.",
        "software",
        "Can this computer run the program?",
    ),
    ("instrument", "She played the violin.", "role", "She played the queen."),
    ("picture", "He drew a bird.", "withdraw", "He drew money from the bank."),
    ("medicine", "Did she take her medicine?", "travel", "Did she take the bus?"),
    ("transfer", "Who gave you the letter?", "perform", "Who gave the speech?"),
    ("time", "She set the clock.", "prepare", "She set the table."),
    ("damage", "He broke a cup.", "violate", "He broke a promise."),
    ("rotate", "He turned the wheel.", "change", "The leaves turned yellow."),
    ("grip", "Did they hold the rope?", "organize", "Did they hold the meeting?"),
    ("phone", "He called his mother.", "name", "He called the dog Bruno."),
    ("retain", "Keep the change.", "fulfill", "Keep your promise."),
    ("create", "They made a table.", "decide", "They made a choice."),
    ("posture", "She stood near the door.", "support", "She stood by her friends."),
    ("capture", "The cat caught the bird.", "illness", "He caught a cold."),
    ("receive", "She got a letter.", "become", "She got angry."),
    ("lift", "Why did he raise his hand?", "increase", "Why did he raise the price?"),
    ("unfasten", "She opened the door.", "establish", "She opened a school."),
    ("succeed", "Did he pass the test?", "hand over", "Did he pass the salt?"),
    ("transport", "They carried the box.", "conduct", "They carried out the survey."),
    ("depart", "She left the village.", "forget", "She left her keys at home."),
]
SWAPS = [
    "{} gave the book to {}.",
    "{} borrowed money from {}.",
    "{} did not call {}.",
    "Did {} help {} yesterday?",
    "Why did {} not invite {}?",
    "Has {} paid {} yet?",
    "{} was followed by {}.",
    "{} sent a message to {}.",
    "{} told {} to wait.",
    "{} lent a bicycle to {}.",
]

# Surface checks only. Each tuple contains a source, required fragments,
# and forbidden fragments. Alternative natural wordings can fail a check.
CUES = [
    ("He kicked the bucket across the yard.", ("ꯕꯥꯜꯇꯤꯟ", "ꯀꯥꯎ"), ("ꯁꯤꯈꯤ",)),
    ("The boy kicked the bucket across the room.", ("ꯕꯥꯜꯇꯤꯟ", "ꯀꯥꯎ"), ("ꯁꯤꯈꯤ",)),
    ("He kicked the bucket into the river.", ("ꯕꯥꯜꯇꯤꯟ", "ꯇꯨꯔꯦꯜ"), ("ꯁꯤꯈꯤ",)),
    ("My uncle kicked the bucket after a long illness.", ("ꯁꯤꯈꯤ",), ("ꯕꯥꯜꯇꯤꯟ",)),
    ("Who spilled the beans about the party?", ("ꯀꯅꯥꯅꯥ", "ꯂꯣꯠ", "ꯐꯣꯡ"), ("ꯕꯤꯟ", "ꯍꯋꯥꯏ")),
    (
        "The teacher spilled the beans about the trip.",
        ("ꯑꯣꯖꯥ", "ꯂꯣꯠ", "ꯐꯣꯡ"),
        ("ꯕꯤꯟ", "ꯍꯋꯥꯏ"),
    ),
    ("She spilled the beans about the surprise party.", ("ꯂꯣꯠ", "ꯐꯣꯡ"), ("ꯕꯤꯟ", "ꯍꯋꯥꯏ")),
    ("Who spilled the beans on the floor?", ("ꯀꯅꯥ", "ꯕꯤꯟ"), ("ꯐꯣꯡꯗꯣꯛ",)),
    ("The team got the green light for the project.", ("ꯑꯌꯥꯕ",), ("ꯑꯁꯪꯕ",)),
    ("Can this computer run the program?", ("ꯄ꯭ꯔꯣꯒ꯭ꯔꯥꯝ", "ꯉꯝ"), ("ꯆꯦꯟꯕ",)),
    ("Who gave you this book?", ("ꯀꯅꯥꯅꯥ", "ꯂꯥꯏꯔꯤꯛ", "ꯅꯪ"), ("ꯅꯪꯅꯥ",)),
    ("Who lent you the money?", ("ꯀꯅꯥꯅꯥ", "ꯁꯦꯜ", "ꯅꯪ"), ("ꯅꯪꯅꯥ",)),
    ("Who sent the letter to you?", ("ꯀꯅꯥꯅꯥ", "ꯆꯤꯊꯤ", "ꯅꯪ"), ("ꯅꯪꯅꯥ",)),
    ("Who did Mani give the book to?", ("ꯀꯅꯥꯗꯥ", "ꯃꯅꯤ", "ꯂꯥꯏꯔꯤꯛ"), ("ꯀꯅꯥꯅꯥ",)),
    ("Who did you send the letter to?", ("ꯀꯅꯥꯗꯥ", "ꯆꯤꯊꯤ"), ("ꯀꯅꯥꯅꯥ",)),
    ("Who gave the book to Tomba?", ("ꯀꯅꯥꯅꯥ", "ꯇꯣꯝꯕ", "ꯂꯥꯏꯔꯤꯛ"), ("ꯇꯣꯝꯕꯥꯅꯥ",)),
]
CONTROLS = [
    "The old man finally kicked the bucket.",
    "He kicked the bucket.",
    "She did not spill the beans about the wedding.",
    "Did he not give the book to Mani?",
    "Why didn't the teacher give you the book?",
    "Tomba said, “Who spilled the beans about the party?”",
    "The children ran to school.",
    "Who broke the ice near the shore?",
    "Can the computer run the program without a network?",
    "They saw a green light.",
    "The old man kicked the bucket over after a long illness.",
    "Who offered you the job?",
    "Who did you show the book to?",
    "Who paid you the money?",
]

# Additional diagnostic inputs kept separate from the initial examples.
FRESH = [
    ("Who spilled the beans about the wedding?", ("ꯀꯅꯥ", "ꯂꯨꯍꯣꯡ", "ꯐꯣꯡ"), ("ꯍꯋꯥꯏ", "ꯕꯤꯟ")),
    (
        "Mani spilled the beans about the meeting.",
        ("ꯃꯅꯤ", "ꯃꯤꯐꯝ", "ꯐꯣꯡ"),
        ("ꯍꯋꯥꯏ", "ꯕꯤꯟ"),
    ),
    ("They spilled the beans about the plan.", ("ꯃꯈꯣꯏ", "ꯐꯣꯡ"), ("ꯍꯋꯥꯏ", "ꯕꯤꯟ")),
    ("She kicked the bucket across the room.", ("ꯃꯍꯥꯛ", "ꯕꯥꯜꯇꯤꯟ", "ꯀꯥꯎ"), ("ꯁꯤꯈꯤ",)),
    ("The girl kicked the bucket into the river.", ("ꯇꯨꯔꯦꯜ", "ꯕꯥꯜꯇꯤꯟ", "ꯀꯥꯎ"), ("ꯁꯤꯈꯤ",)),
    (
        "The old man kicked the bucket after years of illness.",
        ("ꯑꯍꯜ", "ꯁꯤꯈꯤ"),
        ("ꯕꯥꯜꯇꯤꯟ",),
    ),
    ("The teacher got the green light for the project.", ("ꯑꯣꯖꯥ", "ꯑꯌꯥꯕ"), ("ꯒ꯭ꯔꯤꯟ",)),
    ("Can the laptop run this program?", ("ꯄ꯭ꯔꯣꯒ꯭ꯔꯥꯝ", "ꯉꯝ"), ("ꯆꯦꯟꯕ",)),
    ("Who sent you the book?", ("ꯀꯅꯥꯅꯥ", "ꯂꯥꯏꯔꯤꯛ", "ꯅꯪ"), ("ꯅꯪꯅꯥ",)),
    ("Who gave Mani the letter?", ("ꯃꯅꯤꯗꯥ", "ꯀꯅꯥꯅꯥ", "ꯆꯤꯊꯤ"), ("ꯃꯅꯤꯅꯥ",)),
    ("Who did Tomba show the letter to?", ("ꯇꯣꯝꯕ", "ꯀꯅꯥꯗꯥ", "ꯆꯤꯊꯤ"), ("ꯀꯅꯥꯅꯥ",)),
    ("Who offered the job to Mani?", ("ꯃꯅꯤꯗꯥ", "ꯀꯅꯥꯅꯥ", "ꯊꯕꯛ"), ("ꯃꯅꯤꯅꯥ",)),
]

# Fixed after the two development passes. Keep these out of the pack.
CONFIRM = [
    ("Who spilled the beans about the trip?", ("ꯀꯅꯥ", "ꯈꯣꯡꯆꯠ", "ꯐꯣꯡ"), ("ꯍꯋꯥꯏ", "ꯕꯤꯟ")),
    ("Tomba spilled the beans about the party.", ("ꯇꯣꯝꯕ", "ꯄꯥꯔ", "ꯐꯣꯡ"), ("ꯍꯋꯥꯏ", "ꯕꯤꯟ")),
    (
        "He spilled the beans about the project.",
        ("ꯃꯍꯥꯛ", "ꯄ꯭ꯔꯣꯖꯦꯛ", "ꯐꯣꯡ"),
        ("ꯍꯋꯥꯏ", "ꯕꯤꯟ"),
    ),
    ("Mani kicked the bucket across the yard.", ("ꯃꯅꯤ", "ꯕꯥꯜꯇꯤꯟ", "ꯀꯥꯎ"), ("ꯁꯤꯈꯤ",)),
    ("They kicked the bucket into the pond.", ("ꯃꯈꯣꯏ", "ꯕꯥꯜꯇꯤꯟ", "ꯀꯥꯎ"), ("ꯁꯤꯈꯤ",)),
    ("He kicked the bucket after a long illness.", ("ꯃꯍꯥꯛ", "ꯁꯤꯈꯤ"), ("ꯕꯥꯜꯇꯤꯟ",)),
    (
        "They got the green light for the plan.",
        ("ꯃꯈꯣꯏ", "ꯑꯌꯥꯕ"),
        (
            "ꯒ꯭ꯔꯤꯟ",
            "ꯑꯁꯪꯕ",
        ),
    ),
    ("Can the computer run this program?", ("ꯄ꯭ꯔꯣꯒ꯭ꯔꯥꯝ", "ꯉꯝ"), ("ꯆꯦꯟꯕ",)),
    ("Who sent Mani the book?", ("ꯀꯅꯥꯅꯥ", "ꯂꯥꯏꯔꯤꯛ", "ꯃꯅꯤ"), ("ꯃꯅꯤꯅꯥ",)),
    ("Who gave you the bicycle?", ("ꯀꯅꯥꯅꯥ", "ꯁꯥꯏꯀꯜ"), ("ꯅꯪꯅꯥ", "ꯅꯍꯥꯛꯅꯥ")),
    ("Who did Mani show the book to?", ("ꯃꯅꯤ", "ꯀꯅꯥꯗꯥ", "ꯂꯥꯏꯔꯤꯛ"), ("ꯀꯅꯥꯅꯥ",)),
    ("Who offered the job to Tomba?", ("ꯇꯣꯝꯕ", "ꯀꯅꯥꯅꯥ", "ꯊꯕꯛ"), ("ꯇꯣꯝꯕꯥꯅꯥ",)),
    ("She spilled the beans into the bowl.", ("ꯃꯍꯥꯛ",), ("ꯐꯣꯡꯗꯣꯛ",)),
    ("The teacher saw the green light.", ("ꯑꯣꯖꯥ",), ("ꯑꯌꯥꯕ",)),
    ("Why did Mani run to the market?", ("ꯃꯅꯤ", "ꯀꯔꯤꯒꯤ", "ꯀꯩꯊꯦꯜ"), ("ꯆꯂꯥꯏ",)),
    ("She did not send the letter to Tomba.", ("ꯆꯤꯊꯤ", "ꯇꯣꯝꯕ", "ꯈꯤꯗꯦ"), ("ꯇꯣꯝꯕꯥꯅꯥ",)),
]
