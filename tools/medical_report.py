"""Render the recorded results locally. The font and all comparisons are embedded."""

import argparse
import base64
import json
from html import escape
from pathlib import Path

from academic_report import PAGE_HEAD, card, details

TOPICS = [
    "Patient interview",
    "Nursing note",
    "Test results",
    "Referral letter",
    "Follow-up",
]
CASES = [
    "Outpatient note",
    "Laboratory report",
    "Discharge summary",
    "Medicine safety",
    "Wound care",
]
NOTES = {
    "The patient has pain in the right knee.": "Compare with the next line. Right and left refer to different knees and the symptoms differ.",
    "The first test result was negative.": "A negative first result and a pending second result have different meanings.",
    "Please bring the child back tomorrow.": "The first draft used the verb for coming back. In this request a caregiver must bring someone else. The reader now checks the action before choosing a draft.",
    "The child vomited twice yesterday.": "Check the number of episodes and the day. Feeling nauseated is a different symptom.",
    "3. Do not stop taking your medicine without talking to your doctor.": "Check which action is prohibited. The instruction concerns stopping the medicine without consultation.",
    "4. If you have severe chest pain, call an ambulance immediately.": "Check the condition, severity and urgency together.",
    "The patient was discharged today.": "An intermediate draft lost the discharge action. The final line should identify the patient as leaving hospital.",
}


def line(item, before=None):
    same = item["ref"] == item["medical"]
    kind = "Sentence" if item["general"] is not None else "Heading or field"
    result = f'<section><h2><small>{kind} · {"Exact" if same else "Review wording"}</small>{escape(item["en"])}</h2><div class="row">'
    if item["general"] is not None:
        result += (
            card("Before teaching", before)
            if before is not None
            else card("General", item["general"])
        )
    result += (
        card("Medical", item["medical"], "draft")
        + card("My reference", item["ref"])
        + "</div>"
    )
    if item["en"] in NOTES:
        result += "<aside>" + escape(NOTES[item["en"]]) + "</aside>"
    if item["warning"]:
        result += (
            '<aside class="issue">Review · ' + escape(item["warning"]) + "</aside>"
        )
    return result + "<aside>" + escape(item["method"]) + "</aside></section>"


def report(out, step):
    def load(k):
        return json.loads((out / (str(k) + ".json")).read_bytes())

    fresh = load(f"{step}-fresh")
    cases = load(f"{step}-cases")
    check = load(f"{step}-check")
    final = check["scores"]["medical"]
    raw_check = load(f"{step}-neural-check")
    first_check = raw_check["first"]
    original = check["scores"]["general"]
    practice = load(f"{step}-practice")
    assert cases["step"] == fresh["step"] == check["step"] == step
    base = load("step-0")
    initial = load("step-336")
    added = load("step-768")
    last = load("step-1376")
    gen, m, layout = (fresh["scores"][k] for k in ("general", "medical", "layout"))
    t = cases["scores"]["medical"]
    p = practice["scores"]
    raw = [
        load(f"{step}-neural-{split}")
        for split in ("lessons", "cases", "education", "handover", "mobility")
    ]
    first = sum(r["first"]["exact"] for r in raw)
    formatted = sum(r["formatted"]["exact"] for r in raw)
    full = p["n"] + t["n"]
    top = load(f"{step}-neural-fresh")["first"]
    font = base64.b64encode(Path(".work/mayek.ttf").read_bytes()).decode("ascii")
    page = PAGE_HEAD.replace("TITLE", "Medical translation review").replace(
        "FONTDATA", font
    )
    page += f"""<header>MAYEK &nbsp; / &nbsp; MEDICAL &nbsp; / &nbsp; STEP {step:,}</header>
<h1>Medical translation review</h1>
<p>English to Manipuri · Meitei Mayek</p>
<p class="issue">Fictional examples for translation review. The references are AI-written and have no independent clinical validation. Do not use these examples to guide treatment.</p>
<div class="stats"><div><b>{m["exact"]} / {m["n"]}</b>Development sentences matched</div>
<div><b>{gen["chrf"]:.1f} → {m["chrf"]:.1f}</b>General → Medical · chrF++</div>
<div><b>{layout["exact"]} / {layout["n"]}</b>Development fields and headings</div>
<div><b>{p["exact"] + t["exact"]} / {full}</b>Taught sentences matched</div></div>
<p>Five documents stayed out of training. Earlier drafts guided new lessons on related phrases, so these scores describe a development set. On their sentences, General matched {gen["exact"]} exactly. The medical model’s first choice matched {top["exact"]} before checks. Headings, copied values and numbering are excluded from the sentence scores.</p>
<p>chrF++ measures shared character and word sequences. A high score can hide a missing negative or a wrong dose. Have a clinician fluent in Manipuri compare every line with the English before use.</p>"""
    page += (
        "<nav>"
        + "".join(f'<a href="#new{i}">{title}</a>' for i, title in enumerate(TOPICS, 1))
        + '<a href="#final">Final check</a><a href="#practice">Teaching results</a></nav>'
    )
    page += details(
        "whole",
        "Read all five new documents",
        '<div class="row">'
        + card("English", fresh["source"], lang="en")
        + card("Medical", fresh["output"], "draft")
        + card("My reference", fresh["reference"])
        + "</div>",
    )
    for name, data, titles in [("new", fresh, TOPICS), ("taught", cases, CASES)]:
        if name == "taught":
            page += f"""<h2 id="final">Final check on new sentences</h2>
<p>On two additional passages, General matched {original["exact"]} of {original["n"]} sentences. The medical model’s first choice matched {first_check["exact"]} of {first_check["n"]} and scored {first_check["chrf"]:.3f} chrF++. I used the error to add a check for instructions to bring a person or an item. With that check the reader matched {final["exact"]} of {final["n"]}. This last score includes the correction. The weights stayed fixed.</p>"""
            for extra, draft in zip(check["items"], raw_check["drafts"], strict=True):
                page += line(extra)
                if draft != extra["ref"]:
                    page += (
                        '<aside>First medical draft<pre lang="mni-Mtei">'
                        + escape(draft)
                        + "</pre></aside>"
                    )
            page += f"""<h2 id="practice">Teaching results</h2><p>The first neural choice matched {first} of {full} written references. The existing Meitei Mayek typography cleanup brought that count to {formatted}. These examples were part of training. The comparisons below show what changed.</p>"""
            prior = iter(initial["cases"]["items"])
        current = 0
        for r in data["items"]:
            if current != r["doc"]:
                current = r["doc"]
                page += f'<header id="{name}{current}">{name.upper()} &nbsp; / &nbsp; {current:02d} &nbsp; / &nbsp; {titles[current - 1].upper()}</header>'
            old = None
            if name == "taught" and r["general"] is not None:
                x, y, old = next(prior)
                assert r["en"].endswith(x) and r["ref"].endswith(y)
                old = r["en"][: -len(x)] + old
            page += line(r, old)
    lessons = ""
    for (x, y, z), (en, ref, old) in zip(
        practice["items"],
        base["lessons"]["items"]
        + added["education"]["items"]
        + last["handover"]["items"]
        + load("step-1675")["mobility"]["items"],
        strict=True,
    ):
        assert (x, y) == (en, ref)
        lessons += (
            "<section><h2>"
            + escape(x)
            + '</h2><div class="row">'
            + card("Before teaching", old)
            + card("Medical", z, "draft")
            + card("My reference", y)
            + "</div></section>"
        )
    page += details(
        "lessons",
        "Consultations, health education, consent, handover and mobility · 125 taught sentences",
        lessons,
    )
    page += details(
        "font",
        "Font license · Noto Sans Meetei Mayek",
        '<pre lang="en">'
        + escape(Path(".work/OFL.txt").read_text(encoding="utf8"))
        + "</pre>",
    )
    return (
        page
        + '<footer><a href="#top">Back to the top</a></footer></main></body></html>'
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", type=Path)
    ap.add_argument("--step", type=int, required=True)
    ap.add_argument("--out", type=Path, default=Path(".work/medical"))
    a = ap.parse_args()
    a.file.write_text(report(a.out, a.step), encoding="utf8")
