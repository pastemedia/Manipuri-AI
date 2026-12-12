"""Generate an offline side-by-side comparison from the measured translations."""

import base64
import json
from html import escape as esc
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

d = Path(".work/document")
dest = Path.cwd().parent
labels = {
    "market": "Market day",
    "test": "School notice",
    "fresh": "Loktak Lake",
    "final": "The river",
    "article": "Village library",
    "lessons": "First lessons",
    "revision": "Corrections",
}
notes = {
    "market": "Blind check after the final update. All 11 outputs came from the larger engine. Some phrasing is equivalent. Both the time and number of minutes survive, but the mode of travel is less clear.",
    "test": "New combinations within a familiar domain. Eight sentences use Mayek and four use the general model. Only the English patterns were available to the router.",
    "fresh": "Reviewed during development. Related training examples and place-name rules were added after the first run. The exact source sentences were excluded from the training batches.",
    "final": "Reviewed during development. The original draft confused drawing with pulling and lost the wet/dry contrast. The last update used different subjects and objects. I also revised the reference for wet clothes.",
    "article": "Used for training after the initial evaluation. The neural network reproduces these 27 sentences. This measures recall on an edited text.",
    "lessons": "The original five teaching passages. Inspect the first sentence for the change from tomorrow to yesterday.",
    "revision": "Follow-up practice on time, requests and returning home. These are training examples.",
}
comments = {
    (
        "market",
        1,
    ): "The adjective appears in a different position. The location and size of the market are preserved.",
    (
        "market",
        6,
    ): "The draft uses loanwords for basket and bag. The reference offers a local wording.",
    (
        "market",
        7,
    ): "The draft preserves negation but uses a literal verb for take. The reference makes riding the bus explicit.",
    (
        "market",
        8,
    ): "The duration is correct. Use ꯀꯩꯊꯦꯜ consistently for market in this passage.",
    (
        "market",
        11,
    ): "Walking is missing. The reference restores ꯈꯣꯡꯅ and the sense of returning home.",
    (
        "test",
        9,
    ): "The small network confuses the library with a meeting or loses the number. Document mode retains the opening time.",
    (
        "test",
        10,
    ): "Check both objects, notebooks and pens. The reference uses respectful address.",
    (
        "fresh",
        4,
    ): "The earlier general draft implied afternoon. The new training examples preserve the darkness.",
    (
        "fresh",
        6,
    ): "The recent mention of a lake lets the reader correct an unintended reference to the sea.",
    (
        "fresh",
        10,
    ): "The draft originally described two groups taking photographs. The correction distinguishes drawing from photography.",
    ("final", 7): "The intended sense of drew is making a picture.",
    (
        "final",
        11,
    ): "The clothes were wet and the drawings were dry. The earlier general draft described both as dry.",
    ("lessons", 4): "The initial translation substituted coffee for the library.",
}
results = json.loads((d / "results.json").read_text())
font = base64.b64encode(Path(".work/mayek.ttf").read_bytes()).decode()
page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mayek | Document translation review</title><style>
@font-face{font-family:Mayek;src:url(data:font/ttf;base64,FONTDATA)}
*{box-sizing:border-box}body{background:#f4f5f0;color:#142f32;margin:0;font:16px/1.58 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:32px 4%}header{color:#edf8f5;background:#12393b}header main{padding:42px 4%}
h1{font-size:clamp(32px,5vw,55px);line-height:1.1;margin:.28em 0}h2{font-size:28px;margin:12px 0}h3{margin:0 0 16px;font-size:18px}
p{max-width:84ch}small,b,label{font-weight:650}small{letter-spacing:1.6px;color:#89d9bf}
nav{display:flex;flex-wrap:wrap;align-items:center;gap:16px;margin:26px 0}select,button{padding:11px;font:inherit;border-radius:6px;border:1px solid #b1c9c3;background:white;color:#154f49}
button{cursor:pointer}article{background:white;border:1px solid #d4dfda;padding:20px;margin:14px 0;border-radius:10px;break-inside:avoid}
.row{display:grid;grid-template-columns:1fr 1fr;gap:16px}.row>div{padding:12px;background:#f3f7f6;border-radius:6px}.row>div+div{background:#ecf7ed}
.m{font:21px/1.7 Mayek, sans-serif;overflow-wrap:anywhere;margin:6px 0}summary{cursor:pointer;color:#216056}details{margin:10px 0}
.caption{font-size:14px;color:#466064}.note{border-left:3px solid #bf773f;padding-left:10px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{padding:9px 7px;border-bottom:1px solid #cad5d1;text-align:right}th:first-child,td:first-child{text-align:left}.scroll{overflow-x:auto}
[hidden]{display:none!important}@media(max-width:690px){.row{grid-template-columns:1fr}article{padding:13px}}
@media print{nav,button{display:none}section[hidden]{display:block!important}}
</style><header><main><small>MAYEK &nbsp; / &nbsp; ENGLISH TO MEITEI MAYEK</small><h1>Document translation review</h1>
<p>106 sentences across seven sets. Read each draft beside my proposed translation and expand the model history to see what changed.</p></main></header>
<main><h2>What the scores measure</h2><p>chrF++ measures character and word overlap on a 0–100 scale. It cannot certify meaning. A valid alternative may score below 100. The references are AI-written working translations and still need fluent editorial review.</p>
<div class="scroll"><table><thead><tr><th>Passage</th><th>Starting Mayek</th><th>Trained Mayek</th><th>Document mode</th><th>Exact in document</th></tr></thead><tbody>""".replace(
    "FONTDATA", font
)
for k, label in labels.items():
    r = results[k]
    page += (
        f"<tr><td>{label}</td>"
        + "".join(
            f"<td>{r[model]['chrf_pp']:.2f}</td>"
            for model in ("before", "after", "document")
        )
        + f"<td>{r['document']['exact']} / {r['sentences']}</td></tr>"
    )
page += (
    """</tbody></table></div><p>The first two columns use raw Mayek predictions from the three-round starting checkpoint and the specialist after 2,400 additional steps. Both bypass stored answers. Document mode chooses the small specialist for familiar forms and a compressed IndicTrans2 Rotary engine for other prose. The scores include any empty predictions.</p>
<p><b>Market day</b> was written after training and kept blind for the comparison. School, lake and river sentences were excluded from the batches but used to diagnose weaknesses. The library and both lesson sets were used for training. Their perfect scores show recall.</p>
<details><summary>Five-chapter stress test and scope</summary><p>Lewis Carroll, <i>Alice’s Adventures in Wonderland</i>, chapters I–V, <a href="https://www.gutenberg.org/ebooks/11">Project Gutenberg 11</a>. Hard-wrapped lines were joined within paragraphs. The 10,789-word run preserved 228 paragraph breaks. All 607 source units were accounted for, including five chapter labels and nine decorative separators. All 593 prose units used IndicTrans2. No unresolved section markers remained. There were 22 warnings about negative meaning, two split sentences, one interrupted dialogue and one wet/dry contrast. This measures coverage. I did not score the meaning of every sentence in the book.</p></details>
<nav><label>Passage &nbsp;<select id="passage">"""
    + "".join(f'<option value="{k}">{v}</option>' for k, v in labels.items())
    + """</select></label><label><input type="checkbox" id="dif"> Only differences</label><button id="show">Show model history</button></nav>"""
)
with ZipFile(dest / "Mayek-review-data.zip", "w", compression=ZIP_DEFLATED) as z:
    for k, label in labels.items():
        comp = json.loads((d / (k + "-comparison.json")).read_bytes())
        page += f'<section id="{k}"><h2>{label}</h2><p>{notes[k]}</p><p class="caption">{results[k]["words"]} English words · {len(comp)} sentences</p>'
        blocks = (
            (Path("training/passages") / (k + ".txt"))
            .read_text(encoding="utf8")
            .strip()
            .split("\n\n")
        )
        z.writestr(
            k + "/reference.txt",
            "\n\n".join(
                " ".join(line.split("|")[1] for line in p.splitlines()) for p in blocks
            ),
        )
        for ext in (".txt", ".mayek.txt", "-comparison.json"):
            z.write(d / (k + ext), k + "/" + k + ext)
        for i, x in enumerate(comp, 1):
            same = x["reference"] == x["document"]
            page += f'<article class="{"same" if same else "different"}"><h3>{i:02} &nbsp; {esc(x["source"])}</h3><div class="row">'
            for title, key in [
                (x["engine"] + " · draft", "document"),
                ("My proposed translation", "reference"),
            ]:
                page += f'<div><b class="caption">{esc(title)}</b><div class="m" lang="mni-Mtei">{esc(x[key])}</div></div>'
            page += "</div>"
            if (k, i) in comments:
                page += '<p class="note">' + comments[(k, i)] + "</p>"
            page += '<details class="history"><summary>Model history</summary>'
            for title, key in [
                ("Starting Mayek", "before"),
                ("Trained Mayek alone", "specialist"),
            ]:
                page += f'<b class="caption">{title}</b><div class="m" lang="mni-Mtei">{esc(x[key]) or "［No output］"}</div>'
            page += "</details></article>"
        page += '<p class="empty" hidden>All drafts in this set match the proposed text.</p></section>'
    for name in (
        "log",
        "refine",
        "story",
        "travel",
        "art",
        "results",
        "first-results",
        "independent",
        "first-fresh-comparison",
        "blind-final",
    ):
        z.write(d / (name + ".json"), "measurements/" + name + ".json")
    z.write(".work/OFL.txt", "OFL.txt")
page += (
    """<details><summary>Font licence</summary><pre style="white-space:pre-wrap">"""
    + esc(Path(".work/OFL.txt").read_text())
    + """</pre></details></main><script>
const choice=document.querySelector('#passage'), dif=document.querySelector('#dif'), show=document.querySelector('#show');
function update(){document.querySelectorAll('section').forEach(s=>{s.hidden=s.id!==choice.value;s.querySelectorAll('.same').forEach(a=>a.hidden=dif.checked);s.querySelector('.empty').hidden=!dif.checked||!!s.querySelector('.different')})}
choice.onchange=dif.onchange=update;update();let expanded=false;show.onclick=()=>{expanded=!expanded;document.querySelectorAll('.history').forEach(d=>d.open=expanded);show.textContent=(expanded?'Hide':'Show')+' model history'}
</script></html>"""
)
(dest / "Mayek-comparison.html").write_text(page, encoding="utf8")
