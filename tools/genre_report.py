"""Render an offline comparison with the bundled Noto Sans Meetei Mayek font."""

import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))
from genre_data import OUT, STYLES

PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mayek · Translation notebook</title>
<style>
@font-face{font-family:Mayek;src:url(data:font/ttf;base64,FONTDATA)}
*{box-sizing:border-box}
body{margin:0;color:#152f35;background:#f7f5ef;font:16px/1.5 system-ui,sans-serif}
main{max-width:1240px;margin:auto;padding:34px 5vw 60px}
h1,h2,p{margin:0 0 12px}h1{font:clamp(32px,5.3vw,66px)/1.07 Georgia,serif;letter-spacing:-.035em}
h2{font:22px/1.3 Georgia,serif;max-width:52em}
small,label,summary{font-size:13px;font-weight:600}
.kicker{color:#086855;letter-spacing:.17em;font-size:12px;font-weight:700;margin-bottom:15px}
nav{display:flex;flex-wrap:wrap;gap:16px;margin:25px 0 17px;align-items:center}
select{font:inherit;padding:8px 10px;color:inherit;border:1px solid #a0aca8;background:#fff;border-radius:6px}input,summary,select{cursor:pointer}
.stats{background:#133f40;color:#fff;padding:16px 22px;display:flex;flex-wrap:wrap;gap:10px 32px;font-variant-numeric:tabular-nums;border-radius:7px;margin-bottom:13px}
#note{max-width:76ch;font-size:15px;color:#44565a}
section,details{padding:22px 0;border-top:1px solid #bfc9c4}
.row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
article{padding:16px;background:white;border-radius:7px}
article:nth-child(2){background:#e2efeb}
.output{font:20px/1.8 Mayek,system-ui,sans-serif;white-space:pre-wrap;margin-top:7px;overflow-wrap:anywhere}
em{display:block;color:#91411e;font-size:14px;font-style:normal;margin-top:8px}
.ref{color:#146452}aside{padding:10px 0 0;color:#3a5355;font-size:15px}
pre{white-space:pre-wrap}#units{margin-top:20px}
@media(max-width:770px){.row{grid-template-columns:1fr;gap:6px}article{padding:12px}.output{font-size:18px}}
@media print{section{break-inside:avoid}main{padding:0}.row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.output{font-size:13px}}
</style>
<main>
<div class="kicker">MAYEK &nbsp; / &nbsp; ENGLISH TO MANIPURI</div>
<h1>Translation notebook</h1>
<p>Read each draft alongside my reference translation. All pieces are original exercises. The reports and interviews are fictional.</p>
<nav>
<label>Writing <select id="style"><option value="news">News</option><option value="magazine">Magazine</option><option value="poetry">Poetry</option><option value="prose">Prose</option></select></label>
<label>Set <select id="split"><option value="fresh">Final pieces · shipped checks</option><option value="blind">Final pieces · first reading</option><option value="864-test">48 lines · first reading</option><option value="test">48 lines · after practice</option><option value="528-workshop">Workshop · before correction</option><option value="workshop">Workshop · after correction</option><option value="dev">Corrections taught</option><option value="train">Original lessons</option></select></label>
<label>View <select id="view"><option value="all">Every line</option><option value="different">Differences</option><option value="review">Reader warnings</option><option value="full">Full text</option></select></label>
</nav>
<div class="stats" id="stats" aria-live="polite"></div>
<p id="note"></p>
<small>chrF++ measures shared wording on a 0–100 scale. Scores cover the selected set before filtering. A different wording can be valid. Automatic warnings miss some errors. Have a fluent editor check these AI-written drafts and references.</small>
<div id="units"></div>
<details><summary>Font license · Noto Sans Meetei Mayek</summary><pre id="license"></pre></details>
</main>
<script>
const data=DATAJSON, notes=NOTESJSON;
const by=id=>document.getElementById(id);
by('license').textContent=OFLJSON;
function add(parent,tag,content='',cls=''){
 const el=document.createElement(tag);el.textContent=content;el.className=cls;parent.append(el);return el
}
function render(){
 const s=by('style').value,split=by('split').value,v=by('view').value;
 const doc=data[s][split],scores=doc.scores,root=by('units'),stats=by('stats');
 root.replaceChildren();stats.replaceChildren();
 for(const message of [scores.count+' lines','chrF++  '+scores.general.chrf.toFixed(1)+' → '+scores.genre.chrf.toFixed(1),scores.genre.exact+' exact matches',scores.genre.flagged+' warnings'])add(stats,'span',message);
 by('note').textContent=split==='blind'?'First reading of these 24 lines, before the additional family, vocabulary and possession checks. The weights are identical in both readings.':split==='fresh'?notes[s].fresh:split==='864-test'?'The 864-step model before the final practice round. These lines were kept out of training. Errors informed the next drills.':split==='test'?notes[s].intro:split==='528-workshop'?'The genre reader at 528 steps, before this set was used for corrections. Select Workshop · after correction to compare.':'These examples were used for training. They measure recall of the lessons.';
 function show(n,source,answers,comment){
  const sec=add(root,'section');
  add(sec,'h2',n+source).style.whiteSpace='pre-wrap';
  const row=add(sec,'div','','row');
  answers.forEach((a,i)=>{
    const box=add(row,'article');
    add(box,'small',['General reader','Genre reader','My reference'][i],i===2?'ref':'');
    add(box,'div',a.text,'output').lang='mni-Mtei';
    if(a.review)add(box,'em',a.review);
    if(a.method)add(box,'small',a.method)
  });
  if(comment)add(sec,'aside',comment)
 }
 if(v==='full')show('',doc.source,[doc.general,doc.genre,doc.reference].map(text=>({text})));
 else doc.rows.forEach((r,i)=>{
    const same=r.genre.text===r.reference;
    if((same&&v==='different')||(!r.genre.review&&v==='review'))return;
    const comment=split==='fresh'?notes[s]['f'+(i+1)]:split==='test'?notes[s][i+1]:'';
    show(String(i+1).padStart(2,'0')+'   ',r.source,[r.general,r.genre,{text:r.reference}],comment||(same?'Exact wording match.':''))
 });
 if(!root.children.length)add(root,'p','No lines for this filter.')
}
document.querySelectorAll('select').forEach(sel=>sel.addEventListener('change',render));render()
</script></html>"""


def inline(value):
    return json.dumps(value, ensure_ascii=False).replace("<", r"\u003c")


def write(dest):
    data = {
        s: {
            split: json.loads((OUT / s / f"{split}.json").read_bytes())
            for split in (
                "train",
                "dev",
                "test",
                "workshop",
                "528-workshop",
                "fresh",
                "864-test",
            )
        }
        for s in STYLES
    }
    if all((OUT / s / "blind.json").exists() for s in STYLES):
        for s in STYLES:
            data[s]["blind"] = json.loads((OUT / s / "blind.json").read_bytes())
    notes = json.loads(Path("training/genres/review.json").read_bytes())
    html = PAGE.replace(
        "FONTDATA", base64.b64encode(Path(".work/mayek.ttf").read_bytes()).decode()
    )
    html = (
        html.replace(
            "OFLJSON", inline(Path(".work/OFL.txt").read_text(encoding="utf8"))
        )
        .replace("NOTESJSON", inline(notes))
        .replace("DATAJSON", inline(data))
    )
    if "blind" not in data["news"]:
        html = html.replace(
            '<option value="blind">Final pieces · first reading</option>', ""
        )
    dest.write_text(html, encoding="utf8")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
