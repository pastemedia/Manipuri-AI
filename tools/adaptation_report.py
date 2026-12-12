"""Build a standalone bilingual comparison. Only the authored passages are exported."""

import base64
import csv
import json
from html import escape
from pathlib import Path

ROOT = Path(".work/roundB")
NAMES = {
    "outreach": ("Books for another school", "New passage"),
    "book": ("Alice’s Adventures in Wonderland", "Selected book lines"),
    "journey": ("Market journey", "Guided revision"),
    "community": ("Reading room", "Guided revision"),
    "letter": ("A letter about a visit", "Guided revision"),
    "visit": ("Family visit", "Guided revision"),
    "museum": ("Museum notice", "Guided revision"),
    "style_dev": ("Actions and polite requests", "Development"),
    "reader_dev": ("Travel, purchases and times", "Development"),
    "market": ("Village market", "Practice"),
    "article": ("Village library", "Practice"),
}

NOTES = {
    (
        "outreach",
        3,
    ): "The two boxes are present. The reference makes it clearer that they contain books.",
    (
        "outreach",
        4,
    ): "The new draft uses the verb for getting off the bus. The final display also joins a separated Mayek sign in the borrowed word for post.",
    (
        "outreach",
        7,
    ): "The earlier draft lost the family relationship. The updated draft identifies an elder sister and makes reading aloud explicit.",
    (
        "outreach",
        10,
    ): "The draft uses a pronoun. Repeating the word for answer helps the reader follow the reference across sentences.",
    (
        "outreach",
        13,
    ): "The prohibition is preserved. Read it alongside the next sentence, which requires an action.",
    (
        "outreach",
        14,
    ): "The seven-day deadline and the obligation to return the books survive in both drafts.",
    (
        "outreach",
        15,
    ): "The verb for drinking now appears with tea. The reference avoids repeating the subject.",
    ("journey", 7): "Check both halves. She bought vegetables and did not buy fish.",
    (
        "journey",
        9,
    ): "The new draft identifies a grandmother. The earlier wording described the wrong relative.",
    (
        "journey",
        12,
    ): "The earlier draft lost the fact that they walked. The updated draft states the mode of travel.",
    (
        "community",
        6,
    ): "The earlier instruction reversed the intended meaning. The new ending prohibits removal.",
    ("community", 8): "The revised wording expresses that payment is unnecessary.",
    (
        "letter",
        4,
    ): "The wording for this bridge still needs editing. The English points to that bridge and asks if it is the same one.",
    (
        "letter",
        5,
    ): "The time and location survive, but the reference uses a shorter expression for duration.",
    (
        "visit",
        5,
    ): "The new version describes getting off a bus rather than falling from it.",
    ("visit", 9): "Check the change of verb with tea.",
    (
        "museum",
        3,
    ): "The audience should include all visitors. The draft can suggest tourists specifically.",
    ("museum", 6): "The updated address is more consistent with the formal notice.",
    (
        "museum",
        7,
    ): "The prohibition is clear. The word used for building can suggest a house. The reference keeps the public-building context.",
    (
        "style_dev",
        1,
    ): "The intended action is stepping off a bus. The draft can be read as falling. Use the proposed wording instead.",
    (
        "market",
        11,
    ): "This was a training example. The update preserves walking together.",
}


def load(key):
    return json.loads((ROOT / (key + ".json")).read_bytes())


def make_report(dest):
    docs = load("passage-result")
    public = load("in22-result")
    book = load("coverage")
    font = base64.b64encode(Path(".work/mayek.ttf").read_bytes()).decode("ascii")
    html = [
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mayek • English to Manipuri review</title>
<style>
@font-face{font-family:Mayek;src:url(data:font/ttf;base64,"""
        + font
        + """) format("truetype")}
*{box-sizing:border-box}body{background:#f5f4ed;color:#192f32;margin:auto;padding:32px 5vw 60px;max-width:1300px;font:16px/1.55 system-ui,sans-serif}
header{border-top:5px solid #10564f;padding-top:1.2em}
h1{font:clamp(36px,5vw,58px)/1.1 Georgia,serif;margin:.4em 0}h2{font-size:25px;margin:1.4em 0 .4em}h3{margin:.2rem 0 1rem;font-size:18px}
small,th{font-size:12px;letter-spacing:.075em;text-transform:uppercase;font-weight:700;color:#446062}
p{max-width:88ch;margin:.75em 0}.box{background:#fff;padding:1.2rem;border-radius:6px;border:1px solid #d3d9d1;margin-bottom:1em}
.mayek{font:21px/1.8 Mayek,sans-serif;overflow-wrap:anywhere}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:1.3rem}.cols>div{min-width:0}
.good,.good small{color:#056753}aside{padding:10px 14px;background:#fcf3d7;margin-top:16px;color:#573f0b}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{padding:.5em .7em;text-align:right;border-bottom:1px solid #c9d1c8}th:first-child,td:first-child{text-align:left}
.wrap{overflow:auto}select,button{padding:.7em;font:inherit;border:1px solid #6b8581;background:white;border-radius:5px;color:inherit;max-width:100%}
nav{margin:1.4em 0;padding:1em 0;border-block:1px solid #b7c7bf;display:flex;gap:.8em;align-items:center;flex-wrap:wrap}
a{color:#005954}pre{white-space:pre-wrap;overflow-wrap:anywhere}.muted{color:#496264}.score{font-weight:650}
@media(max-width:750px){.cols{grid-template-columns:1fr;gap:.8em}.mayek{font-size:19px}body{padding:1em}}
@media print{nav{display:none}.box{break-inside:avoid}body{padding:0;background:white}.mayek{font-size:15px}.cols{grid-template-columns:repeat(3,1fr)}}
</style>
<header><small>Mayek &nbsp; / &nbsp; Document reader &nbsp; / &nbsp; 360 training steps</small>
<h1>What changed in the translation?</h1>
<p>Compare the same English sentences before and after three rounds of training. I wrote the suggested Manipuri versions separately. They are AI drafts for editorial review. A fluent speaker should check important text.</p></header>"""
    ]
    q = docs["outreach"]
    html.append(f"""<h2>Books for another school</h2>
<p>On this fresh 15-sentence passage, overlap with my reference rose from <b>{q["previous"]:.2f} to {q["current"]:.2f} chrF++</b>. Look at lines 7, 13 and 14 for the family relationship, the prohibition and the deadline. No sentences from this passage went into training. A spacing fix followed the first reading.</p>
<p class="muted">chrF++ measures overlap in character and word sequences. Higher scores mean closer wording. A score cannot certify meaning, fluency or the percentage of correct translations.</p>
<h2>Independent benchmark</h2>
<p>AI4Bharat IN22 supplied separate professional reference translations. This check uses the general and adapted engines without personal corrections, lookup tables or the small specialist. The second pair of columns counts withheld lines as empty.</p>
<div class="wrap"><table><thead><tr><th>Set</th><th>Sentences</th><th>Before</th><th>Now</th><th>With checks, before</th><th>With checks, now</th><th>Withheld</th></tr></thead><tbody>""")
    for k, n in (("Gen", "General"), ("Conv", "Conversation")):
        a, b = public[k]["before"], public[k]["after"]
        html.append(
            f"""<tr><td>{n}</td><td>{a["n"]:,}</td><td>{a["raw_chrf_pp"]:.2f}</td><td>{b["raw_chrf_pp"]:.2f}</td><td>{a["guarded_chrf_pp"]:.2f}</td><td>{b["guarded_chrf_pp"]:.2f}</td><td>{a["gaps"]} → {b["gaps"]}</td></tr>"""
        )
    html.append(f"""</tbody></table></div>
<p>The broader results are close. Some of the change after checks comes from recognizing year-first dates. The general and conversational sets had 96 additional examples each reserved for development. This run excluded all IN22 source prompts from its training pool. The original model’s pretraining history cannot be verified here.</p>
<h2>Long document check</h2><p>Chapters I–V of <i>Alice’s Adventures in Wonderland</i> contained {book["words"]:,} words and {book["paragraph_breaks"]} paragraph breaks. All {book["records"]} logged units were matched to the source in order. The log flagged {sum(book["flags"].values())} units and left {book["bracketed"]} bracketed gaps. This verifies file handling. A full bilingual review of the book remains outstanding.</p>
<h2>Read the translations</h2>
<p>The first passage was written after the final weights were selected. The book excerpts are credited to Lewis Carroll. The guided passages helped identify errors during training. The development examples helped choose checkpoints. The practice passages contain previously taught sentences.</p>""")
    html.append(
        '<nav><label for="pick">Passage</label><select id="pick">'
        + "".join(
            f'<option value="{key}">{name}</option>'
            for key, (name, kind) in NAMES.items()
        )
        + '</select><label><input type="checkbox" id="only"> Only annotated lines</label><span id="count"></span></nav>'
    )
    with (ROOT / "comparison.csv").open("w", newline="", encoding="utf-8-sig") as fp:
        writer = csv.writer(fp)
        writer.writerow(
            [
                "Passage",
                "Role",
                "Line",
                "English",
                "Before",
                "Updated",
                "Suggested AI reference",
                "Engine",
                "Automated warning",
                "Editorial note",
            ]
        )
        for key, (name, kind) in NAMES.items():
            if key == "book":
                html.append(
                    f'<section id="{key}"><small>{kind}</small><h2>{name}</h2><p>Six excerpts chosen for close reading, including errors that the checks missed. These are separate editorial suggestions. They have no effect on the model scores.</p>'
                )
            else:
                row = docs[key]
                html.append(
                    f"""<section id="{key}"><small>{kind} &nbsp; / &nbsp; {row["sentences"]} sentences</small><h2>{name}</h2><p class="score">chrF++ &nbsp; {row["previous"]:.2f} → {row["current"]:.2f}</p>"""
                )
            for ix, r in enumerate(load(key + "-review"), 1):
                note = r.get("note", NOTES.get((key, ix), ""))
                writer.writerow(
                    [
                        name,
                        kind,
                        ix,
                        r["en"],
                        r["before"],
                        r["draft"],
                        r["reference"],
                        r["engine"],
                        r["issue"],
                        note,
                    ]
                )
                note = " ".join(
                    v
                    for v in (
                        note,
                        ("Reader warning — " + r["issue"]) if r["issue"] else "",
                    )
                    if v
                )
                html.append(
                    f"""<article class="box" data-note="{int(bool(note))}"><small>{ix:02} &nbsp; / &nbsp; {escape(r["engine"])}</small><h3>{escape(r["en"])}</h3><div class="cols">"""
                )
                for field, label in [
                    ("before", "Previous draft"),
                    ("draft", "Updated draft"),
                    ("reference", "My suggested wording"),
                ]:
                    html.append(
                        f"""<div class="{"good" if field == "draft" else ""}"><small>{label}</small><div lang="mni-Mtei" class="mayek">{escape(r[field])}</div></div>"""
                    )
                html.append(
                    "</div>"
                    + ("<aside>" + escape(note) + "</aside>" if note else "")
                    + "</article>"
                )
            html.append("</section>")
    html.append(
        """<details><summary>Sources and font license</summary><p>AI4Bharat IndicTrans2 Rotary, BPCC and IN22. Benchmark files via <a href="https://huggingface.co/datasets/mteb/IN22-Gen">IN22-Gen</a> and <a href="https://huggingface.co/datasets/mteb/IN22-Conv">IN22-Conv</a>. The English file for the coverage test comes from <a href="https://www.gutenberg.org/ebooks/11">Project Gutenberg</a>.</p><pre>"""
        + escape(Path(".work/OFL.txt").read_text(encoding="utf8"))
        + """</pre></details>
<script>
const pick=document.getElementById('pick'),only=document.getElementById('only');
function update(){let n=0;for(const s of document.querySelectorAll('section')){s.hidden=s.id!==pick.value;
for(const row of s.querySelectorAll('article')){row.hidden=only.checked&&row.dataset.note==='0';if(!s.hidden&&!row.hidden)n++}}
document.getElementById('count').textContent=n+' shown'}
pick.onchange=only.onchange=update;update()
</script></html>"""
    )
    dest.write_text("".join(html), encoding="utf8")


if __name__ == "__main__":
    make_report(Path("../Mayek-Review.html"))
