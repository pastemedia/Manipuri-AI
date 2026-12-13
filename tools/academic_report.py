"""Make a printable, offline comparison from recorded school assessment translations."""

import base64
import json
import sys
from html import escape
from pathlib import Path

OUT = Path(".work/academic")
PAGE_HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mayek · TITLE</title>
<style>
@font-face{font-family:Mayek;src:url(data:font/ttf;base64,FONTDATA)}
*{box-sizing:border-box}
body{background:#f7f5ef;color:#183341;margin:0;font:16px/1.55 system-ui,sans-serif}
main{max-width:1220px;margin:auto;padding:40px 4vw 70px}
h1,h2,p,pre{margin:0 0 12px}
h1{font:clamp(33px,5.6vw,72px)/1.14 Georgia,serif;letter-spacing:-.04em}
h2{font:25px/1.34 Georgia,serif}
p{max-width:80ch}
header,small,summary,nav{font-size:13px;font-weight:650}
header{color:#046654;letter-spacing:.15em;margin-bottom:14px}
nav{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0}
a{color:#005d51;text-underline-offset:4px}
nav a{padding:7px 12px;border:1px solid #a5b9b0;border-radius:20px;text-decoration:none}
nav a:hover,nav a:focus{background:#dceae5}
.stats{display:flex;gap:10px 36px;flex-wrap:wrap;border-radius:7px;background:#163744;color:white;
padding:18px 24px;margin:22px 0 16px;font-variant-numeric:tabular-nums}
.stats b{display:block;font-size:25px;font-weight:550}
.stats div{font-size:14px}
section,details{border-top:1px solid #b7c6c6;padding:22px 0}
article{background:white;padding:15px 17px;border-radius:6px;overflow-wrap:anywhere}
article.draft{background:#dfeee7}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:10px}
pre{font:19px/1.82 Mayek,system-ui,sans-serif;white-space:pre-wrap;overflow-wrap:anywhere;margin-top:8px}
pre[lang=en]{font:16px/1.65 system-ui,sans-serif}
aside{margin-top:9px;color:#4c585e;font-size:15px}
.issue{color:#8e3d19;font-weight:600}
summary{cursor:pointer;font-size:16px}
h2 small{display:block;color:#006353;margin-bottom:6px}
@media print{main{padding:0}body{background:white}nav,footer{display:none}section{break-inside:avoid}
h2{font-size:17px}pre{font-size:14px}.row{grid-template-columns:repeat(3,minmax(0,1fr))}
details[open] .row{display:block}details[open] article{break-before:page}}
</style></head><body><main id="top">
"""
PAGE = (
    PAGE_HEAD.replace("TITLE", "A school test in Meitei Mayek")
    + """<header>MAYEK &nbsp; / &nbsp; ENGLISH TO MANIPURI &nbsp; / &nbsp; CLASS 7</header>
<h1>A school test in Meitei Mayek</h1>
<p>22 questions · 40 marks · Reading comprehension, science, mathematics and social science</p>
"""
)


def card(title, text, cls="", lang="mni-Mtei"):
    return f'<article class="{cls}"><small>{escape(title)}</small><pre lang="{lang}">{escape(text)}</pre></article>'


def details(name, title, content):
    attr = f' id="{name}"' if name else ""
    return f"<details{attr}><summary>{title}</summary>{content}</details>"


def load(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


NOTES = {
    "The children crossed the river by boat.": "The draft mentions the boat and river but does not clearly say they crossed to the other bank. Keep the crossing explicit because the next question asks how they crossed.",
    "Write a short note on recycling.": "Check the distinction between reusing an object and processing it so the material can be used again.",
    "What is the difference between a hill and a mountain?": "The first draft used the same word for both landforms. Check that the two terms are distinct in the final question.",
    "Now the library opens every afternoon.": "The first attempt moved opening time to evening. The corrected time must agree with the answer to question 4.",
    "11. Draw a leaf and label its parts. [2]": "The earlier version asked the student to write. The revised instruction asks for a drawing and labels.",
    "    She shares them equally among 9 students.": "Keep the plural reference to the exercise books clear. All nine students must receive equal shares.",
    "9. What happens to ice when it is heated? [2]": "Heating does not specify a flame. The earlier draft introduced one.",
}


def comparison(item, step, earlier=None, previous_step=None):
    same = item["academic"] == item["ref"]
    label = "Exact match" if same else "Different wording"
    section = (
        f'<section><h2><small>{label}</small>{escape(item["en"])}</h2><div class="row">'
    )
    if item["general"] is not None:
        section += card("General", item["general"])
    section += card(f"Academic · step {step:,}", item["academic"], "draft")
    section += card("My reference", item["ref"]) + "</div>"
    if note := NOTES.get(item["en"]):
        section += "<aside>" + escape(note) + "</aside>"
    if item["method"] == "exam glossary":
        section += (
            "<aside>Source · School glossary after the decoder repeated a term.</aside>"
        )
    if item["warning"]:
        section += (
            '<aside class="issue">Reader warning · '
            + escape(item["warning"])
            + "</aside>"
        )
    if earlier:
        assert earlier["en"] == item["en"] and earlier["ref"] == item["ref"]
        if earlier["academic"] != item["academic"]:
            section += details(
                "",
                f"Compare with step {previous_step:,}",
                card("Earlier academic draft", earlier["academic"]),
            )
    return section + "</section>"


def report():
    first = load("816-paper")
    final = load("paper")
    practice = load("practice")
    fresh = load("fresh")
    unseen = load("unseen")
    final_test = unseen["scores"]["academic"]
    original = unseen["scores"]["general"]
    assert unseen["step"] == fresh["step"] == final["step"]
    blind = load("1248-fresh")
    b = blind["scores"]["academic"]
    f = fresh["scores"]["academic"]
    baseline = fresh["scores"]["general"]
    middle = load("1008-paper")
    assert (
        first["source"] == final["source"] and first["reference"] == final["reference"]
    )
    assert final["step"] > first["step"]
    scores = final["scores"]
    gen, acad, fmt = (scores[k] for k in ("general", "academic", "format"))
    lessons = practice["scores"]
    decoder = load(f"scores-{final['step']}")
    direct = sum(split["exact"] for split in decoder.values())
    font = base64.b64encode(Path(".work/mayek.ttf").read_bytes()).decode()
    page = PAGE.replace("FONTDATA", font)
    page += f"""<div class="stats">
    <div><b>{gen["chrf"]:.1f} → {acad["chrf"]:.1f}</b>General to Academic · chrF++</div>
    <div><b>{acad["exact"]} / {acad["n"]}</b>Paper lines matched exactly</div>
    <div><b>{fmt["exact"]} / {fmt["n"]}</b>Layout and notation checks</div>
    <div><b>{lessons["exact"]} / {lessons["n"]}</b>Taught lines matched exactly</div></div>
    <p>I wrote the reference first. No sentence from this paper went into the academic training set.
    On the first reading at step 816, Academic scored {first["scores"]["academic"]["chrf"]:.1f} chrF++.
    After 46 related exercises it scored {middle["scores"]["academic"]["chrf"]:.1f} at step 1,008.
    I used both readings to plan 30 related lessons and one revised science reference.
    I then used the first results on a second set of 16 lines to plan a vocabulary round. The last column gives my proposed wording for each item.</p>
    <p>The decoder alone matched {direct} of the {lessons["n"]} taught lines. The Academic reader also
    uses checks on vocabulary and phrasing. The last round revisited missed lessons. The practice total
    excludes drills and older replay pairs.</p>
    <p>chrF++ measures shared wording on a 0–100 scale. Different wording may be valid, and a high score
    can hide a change in meaning. The paper and references are AI-written. Ask a fluent subject teacher
    to review the entire paper before classroom use.</p>
    <nav><a href="#language">Language</a><a href="#format">Layout and notation</a>
    <a href="#unseen">Unseen items</a><a href="#fresh">Second set</a><a href="#paper">Full papers</a><a href="#lessons">Taught examples</a></nav>"""
    checks = []
    page += '<h2 id="language">Language comparison</h2>'
    for old, item in zip(first["items"], final["items"], strict=True):
        section = comparison(item, final["step"], old, first["step"])
        if item["general"] is None:
            checks.append(section)
        else:
            page += section
    page += (
        '<h2 id="format">Layout and notation</h2><p>These items use fixed rules. They are excluded from the language scores.</p>'
        + "".join(checks)
    )
    page += details(
        "paper",
        "Full papers · English, Academic and reference",
        '<div class="row">'
        + card("English", final["source"], lang="en")
        + card("Academic", final["output"], "draft")
        + card("My reference", final["reference"])
        + "</div>",
    )
    page += f"""<h2 id="fresh">Second set</h2>
    <p>General scored {baseline["chrf"]:.1f} chrF++.
    Before review, Academic scored {b["chrf"]:.1f} with {b["exact"]} exact matches.
    After 16 related exercises and a correction round, Academic scored {f["chrf"]:.1f}, with {f["exact"]} exact matches across {f["n"]} lines.
    Some questions use familiar constructions with new subject terms.</p>"""
    for prior, item in zip(blind["items"], fresh["items"], strict=True):
        page += comparison(item, final["step"], prior, blind["step"])
    page += f"""<h2 id="unseen">Unseen items</h2>
    <p>I set these items aside after choosing the final training material. They did not guide any corrections.
    General scored {original["chrf"]:.1f} chrF++ and Academic scored {final_test["chrf"]:.1f}.
    Academic matched {final_test["exact"]} of {final_test["n"]} lines exactly.</p>"""
    for item in unseen["items"]:
        page += comparison(item, final["step"])
    pairs = ""
    for en, ref, draft in practice["items"]:
        pairs += (
            "<section><h2>"
            + escape(en)
            + '</h2><div class="row">'
            + card("Academic", draft, "draft")
            + card("My reference", ref)
            + "</div></section>"
        )
    page += details("lessons", "Taught examples · recall after training", pairs)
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
