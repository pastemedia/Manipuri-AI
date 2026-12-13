"""Render the saved comparison without running the model or contacting a service."""

import base64
import json
import sys
from html import escape
from pathlib import Path

from academic_report import PAGE_HEAD, card, details

OUT = Path(".work/admin")
TITLES = {
    "fresh": [
        "Examination notice",
        "Office closure",
        "Meeting minutes",
        "Leave request",
        "Records order",
    ],
    "taught": [
        "Identity cards",
        "Transfer order",
        "Staff meeting",
        "Refund reply",
        "Purchase memorandum",
    ],
}


NOTES = {
    "The written examination has been postponed.": "Check that examination terminology stays consistent with the next sentence. Postponing an examination leaves open a later date.",
    "The examination will be held on Monday.": "Moving the weekday to the start changes the emphasis. Check that Monday remains the examination day.",
    "The Director presided over the meeting.": "The Director chaired the session. Check the term for a presiding officer against local usage.",
    "The committee approved the budget.": "The minutes record a past action. Check the tense of the approval against the surrounding entries.",
    "We have received your request for leave.": "Check the case ending after the polite form of ‘you’. The office received the request and the applicant submitted it.",
    "Please submit the original certificate within 3 working days.": "Check all three details together. The office needs the original, the deadline is three days, and only working days count.",
    "1. Only officers may inspect the files.": "The restriction applies to who may inspect files. It does not require officers to inspect them.",
    "3. Do not make copies of confidential records.": "Compare the direct negative instruction with the wording of a formal prohibition.",
}


def load(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def compare(data, name, before=None):
    result = ""
    previous = before["items"] if before else [None] * len(data["items"])
    doc = 0
    for r, b in zip(data["items"], previous, strict=True):
        if b:
            assert (r["en"], r["ref"]) == (b["en"], b["ref"])
        if doc != r["doc"]:
            doc = r["doc"]
            result += f'<header id="{name}{doc}">{name.upper()} &nbsp; / &nbsp; 0{doc} &nbsp; / &nbsp; {TITLES[name][doc - 1].upper()}</header>'
        exact = "Exact" if r["admin"] == r["ref"] else "Different wording"
        method = r["method"] if r["general"] is None else "Sentence"
        result += f'<section><h2><small>{escape(method)} · {exact}</small>{escape(r["en"])}</h2><div class="row">'
        if r["general"] is not None:
            result += (
                card("Before correction · step 912", b["admin"])
                if b
                else card("General reader", r["general"])
            )
        result += (
            card("Administrative reader", r["admin"], "draft")
            + card("My reference", r["ref"])
            + "</div>"
        )
        if r["en"] in NOTES:
            result += "<aside>" + escape(NOTES[r["en"]]) + "</aside>"
        if r["warning"]:
            result += (
                '<aside class="issue">Review · ' + escape(r["warning"]) + "</aside>"
            )
        if r["general"] is not None:
            result += "<aside>" + escape(r["method"]) + "</aside>"
        result += "</section>"
    return result


def report():
    first = load("912-comparison")
    taught = load("comparison")
    fresh = load("fresh-comparison")
    practice = load("practice")
    earlier = load("1584-fresh-comparison")["scores"]["admin"]
    top = load("fresh-neural")["documents"]["scores"]
    assert taught["step"] == fresh["step"]
    g, a, c = (fresh["scores"][key] for key in ("general", "admin", "layout"))
    t = taught["scores"]["admin"]
    p = practice["scores"]
    letters = load("letters")
    extra = letters["scores"]
    font = base64.b64encode(Path(".work/mayek.ttf").read_bytes()).decode("ascii")
    page = PAGE_HEAD.replace("TITLE", "Administrative translation").replace(
        "FONTDATA", font
    )
    page += f"""<header>MAYEK &nbsp; / &nbsp; ENGLISH TO MANIPURI &nbsp; / &nbsp; STEP {fresh["step"]:,}</header>
<h1>Administrative translation</h1>
<p>Five new documents in Meitei Mayek, followed by the five corrected documents, 100 original lessons and three correspondence exercises. All examples are fictional.</p>
<div class="stats"><div><b>{a["exact"]} / {a["count"]}</b>New sentences matched</div>
<div><b>{g["chrf"]:.1f} → {a["chrf"]:.1f}</b>General → Administrative · chrF++</div>
<div><b>{c["exact"]} / {c["count"]}</b>New headings and fields matched</div>
<div><b>{t["exact"] + p["exact"] + extra["exact"]} / {t["count"] + p["count"] + extra["count"]}</b>Taught sentences matched</div></div>
<p>On the new sentences, General matched {g["exact"]} exactly. The administrative model’s first choice matched {top["exact"]} before reader checks. Headings, fields and list numbers are excluded from both sentence scores.</p>
<p>At step 1,584, the reader matched {earlier["exact"]} new sentences and scored {earlier["chrf"]:.1f} chrF++. I selected the later update for its agreement with the teaching references. The final drafts use the same term for examination twice. Compare the first two entries below.</p>
<p>chrF++ measures overlap in characters and words on a scale up to 100. It cannot certify meaning. An alternative phrasing may be valid, and an unflagged draft can still change an instruction. I wrote the references. A fluent editor should review any real document before use.</p>"""
    page += (
        "<nav>"
        + "".join(
            f'<a href="#fresh{i}">{title}</a>'
            for i, title in enumerate(TITLES["fresh"], 1)
        )
        + '<a href="#corrections">Corrections</a><a href="#lessons">Lessons</a></nav>'
    )
    page += details(
        "full",
        "Read the five new documents in full",
        '<div class="row">'
        + card("English", fresh["source"], lang="en")
        + card("Administrative", fresh["output"], "draft")
        + card("Reference", fresh["reference"])
        + "</div>",
    )
    page += compare(fresh, "fresh")
    page += f"""<h2 id="corrections">Five documents used for correction</h2>
    <p>Before teaching these documents, the reader matched {first["scores"]["admin"]["exact"]} of {t["count"]} sentences exactly. After correction it matched {t["exact"]}. These results measure recall. The five documents above were kept separate.</p>
    <p>In the refund reply, check how the revised sentence specifies that money is to be returned. The next change to look for is the formal form of address in the written decision.</p>"""
    page += compare(taught, "taught", first)
    prior = [
        draft
        for key, step in [("lessons", 0), ("revision", 288), ("office", 528)]
        for draft in load(f"scores-{step}")[key]["drafts"]
    ]
    lessons = ""
    for (en, y, z), old in zip(practice["items"], prior, strict=True):
        lessons += (
            "<section><h2>"
            + escape(en)
            + '</h2><div class="row">'
            + card("Before this lesson · generic selection", old)
            + card("Administrative", z, "draft")
            + card("My reference", y)
            + "</div></section>"
        )
    page += details(
        "lessons", "100 original lessons · before and after teaching", lessons
    )
    more = ""
    for en, y, z in letters["items"]:
        more += (
            "<section><h2>"
            + escape(en)
            + '</h2><div class="row">'
            + card("Administrative", z, "draft")
            + card("My reference", y)
            + "</div></section>"
        )
    page += details("letters", "Three exercises on written notification", more)
    page += details(
        "license",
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
    Path(sys.argv[1]).write_text(report(), encoding="utf8")
