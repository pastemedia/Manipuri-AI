"""Create an offline, blinded native-speaker evaluation form. Never import its test prompts."""

import argparse
import html
import json
from pathlib import Path

HEADER = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mayek · Blind translation review</title>
<style>
body{margin:0;background:#f4f3ec;color:#192e35;font:16px/1.6 system-ui}
main,header{max-width:850px;margin:auto;padding:20px}
article{border-radius:12px;padding:24px;margin:20px 0;background:white}
small{color:#326e70;font-weight:bold}h1{letter-spacing:-1px}
pre{white-space:pre-wrap;font:inherit}pre[lang]{font-size:1.4rem;line-height:1.9}
input,button,select,textarea{padding:8px;background:white;border:1px solid #70848a;border-radius:5px;font:inherit}
textarea{width:96%}button{background:#135959;color:white}label{display:inline-block;margin:6px}
footer{padding:14px;position:sticky;bottom:0;text-align:center;background:#e5ebe5}
</style><header><small>MAYEKGRAPH · ENGLISH TO MANIPURI</small><h1>Blind translation review</h1>
Review each draft independently. Rate meaning and naturalness from 1 (unusable) to 5 (fully accurate or idiomatic).
Check names, roles, polarity, question intent, omitted details, script and continuity. Mark a critical error if a reader
could take away a materially different fact or instruction. Leave uncertain items blank. To save, export before closing.
Nothing is sent online. Keep this test set separate from training.
<br><label>Reviewer code <input id="person"></label></header><main>"""
FOOTER = """</main><footer><span id="done"></span> <button id="save">Export ratings</button></footer>
<script>
const rows = [...document.querySelectorAll('article')];
function collect(){
return rows.map(e=>({id:Number(e.id),reviewer:document.querySelector('#person').value,
meaning:Number(e.querySelector('.meaning').value)||null,
naturalness:Number(e.querySelector('.naturalness').value)||null,
critical:e.querySelector('.critical').checked,notes:e.querySelector('textarea').value}))}
function progress(){document.querySelector('#done').textContent=collect().filter(a=>a.meaning&&a.naturalness).length+' / '+rows.length+' rated  '}
document.onchange=progress;progress();
document.querySelector('#save').onclick=()=>{
const a=document.createElement('a');
a.href=URL.createObjectURL(new Blob([JSON.stringify(collect(),null,2)],{type:'application/json'}));
a.download='mayek-ratings.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};
</script></html>"""


def build(review, output):
    with output.open("x", encoding="utf8") as out:
        out.write(HEADER)
        for line in review.read_text(encoding="utf8").splitlines():
            row = json.loads(line)
            i = int(row["id"])
            out.write(
                f'<article id="{i}"><small>ITEM {i + 1}</small><pre>{html.escape(row["source"])}</pre><pre lang="mni-Mtei">{html.escape(row["draft"])}</pre>'
            )
            for name in ["meaning", "naturalness"]:
                out.write(
                    f'<label>{name.title()} <select class="{name}"><option value="">—</option>'
                )
                for n in range(1, 6):
                    out.write(f"<option>{n}</option>")
                out.write("</select></label>")
            out.write(
                '<label><input type="checkbox" class="critical"> Critical error</label><br><textarea placeholder="Error, explanation or suggested wording"></textarea></article>'
            )
        out.write(FOOTER)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("review", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    build(args.review, args.output)
