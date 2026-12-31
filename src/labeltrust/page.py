"""The demo page: the whole answer sheet, who to trust, and what each vote weighs."""
import html
import json
import pathlib

from . import judge

H = html.escape
COLOR = ["#ffc21a", "#2f6bff", "#ff6a4d"]
CSS = """
:root{--ink:#15161a;--soft:#5b5f6b;--line:#dfe1e7;--a:#ffc21a;--b:#2f6bff;--c:#ff6a4d}
*{box-sizing:border-box}body{margin:0;background:#fff;color:var(--ink);font:16px/1.5 "Trebuchet MS","Segoe UI",sans-serif}main{max-width:1180px;margin:0 auto;padding:36px 24px 60px}
h1{font-size:clamp(30px,4.6vw,50px);line-height:1.06;letter-spacing:-.03em;margin:0 0 12px;max-width:17em;text-wrap:balance}h2{font-size:23px;margin:0 0 6px;letter-spacing:-.01em}p{margin:0 0 12px;max-width:66ch}.soft{color:var(--soft);font-size:14.5px}
.key{display:flex;gap:18px;flex-wrap:wrap;font-size:14.5px;margin:18px 0 12px}.key i{display:inline-block;width:14px;height:14px;border-radius:3px;margin-right:7px;vertical-align:-2px}
.sheet{overflow-x:auto;padding-bottom:6px}.sheet table{border-collapse:separate;border-spacing:2px;width:100%;min-width:1080px}.sheet th{font-weight:400;text-align:left;white-space:nowrap;padding-right:10px;font-size:14.5px;position:sticky;left:0;background:#fff;z-index:1}
.sheet td{padding:0;height:21px;min-width:12px;background:#f1f2f5;border-radius:2px}.sheet .v{text-align:right;font-variant-numeric:tabular-nums;padding-left:8px;background:none;white-space:nowrap;font-size:14px}.low th,.low .v{color:var(--soft)}.low td:not(.v){opacity:.4}
.sheet button{display:block;width:100%;height:30px;border:0;border-radius:2px;padding:0;cursor:pointer;position:relative}.sheet button:focus-visible{outline:3px solid var(--ink);outline-offset:1px}.sheet button[aria-pressed=true]{box-shadow:0 0 0 2px #fff,0 0 0 4px var(--ink);z-index:1}.sheet button.d::after{content:'';position:absolute;left:50%;top:50%;width:6px;height:6px;margin:-3px;border-radius:50%;background:var(--ink)}
.sum th{font-weight:700}.two{display:grid;grid-template-columns:1.1fr 1fr;gap:44px;margin-top:34px}.pick{border-top:3px solid var(--ink);padding-top:14px}.pick .n{display:flex;gap:10px;margin:14px 0;flex-wrap:wrap;align-items:center}.pick .n button{font:inherit;border:2px solid var(--ink);background:#fff;border-radius:999px;padding:8px 16px;min-height:44px;cursor:pointer}.pick .n button:hover{background:#f1f2f5}
.vote{display:grid;grid-template-columns:5.6em 1fr 4.4em;gap:10px;align-items:center;font-size:15px;margin:5px 0}.vote b{height:16px;border-radius:0 3px 3px 0;min-width:2px}.vote span:last-child{text-align:right;color:var(--soft);font-size:14px}.ans{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0 4px}.ans div{padding:10px 14px;border-left:8px solid;background:#f6f7f9}.ans small{display:block;color:var(--soft)}.ans strong{font-size:19px}
table.r{border-collapse:collapse;width:100%;font-size:15px;margin:14px 0}table.r th{font-weight:400;text-align:left}table.r td,table.r th{padding:8px 6px 8px 0;border-bottom:1px solid var(--line)}table.r td{text-align:right;font-variant-numeric:tabular-nums}table.r thead th:not(:first-child){text-align:right;color:var(--soft)}table.r .me *{font-weight:700}.me th{font-weight:700!important}
@media(max-width:800px){main{padding:24px 14px 40px}.two{grid-template-columns:minmax(0,1fr);gap:34px}.sheet td{min-width:22px}.sheet table{min-width:1560px}.sheet .v{display:none}.sheet button{height:44px}}
"""
JS = """
const D=JSON.parse(document.getElementById('d').textContent),$=i=>document.getElementById(i),e=t=>{const s=document.createElement('span');s.textContent=t;return s.innerHTML};let at=0;
function show(i){at=i;const x=D.items[i];document.querySelectorAll('.sum button').forEach((b,j)=>b.setAttribute('aria-pressed',+b.dataset.i===i));const m=Math.max(...x.votes.map(v=>v[2]),.1);
$('who').innerHTML=`<h2>${e(x.name)}</h2><div class=ans><div style="border-color:${D.color[x.plain]||'#999'}"><small>Majority vote</small><strong>${e(x.plain||'a tie')}</strong></div><div style="border-color:${D.color[x.answer]}"><small>labeltrust, ${x.sure}% sure</small><strong>${e(x.answer)}</strong></div></div><p class=soft>The right answer in this example is ${e(x.truth)}.</p>`+x.votes.map(v=>`<div class=vote><span>${e(v[0])}</span><b style="width:${Math.max(1,100*v[2]/m)}%;background:${D.color[v[1]]}"></b><span>${e(v[1])}</span></div>`).join('')+'<p class=soft style="margin-top:10px">A longer bar means the vote counts more.</p>'}
document.querySelectorAll('.sum button').forEach(b=>b.onclick=()=>show(+b.dataset.i));const next=(l)=>()=>{const n=l.find(i=>i>at);show(n===undefined?l[0]:n)};$('c').onclick=next(D.changed);$('a').onclick=next(D.again);show(D.changed[0]??0)
"""


def build(labels, items, people, truth):
    names = sorted({a for _, _, a in labels})
    color = {a: COLOR[i % len(COLOR)] for i, a in enumerate(names)}
    who = {p.name: p for p in people}
    order = sorted(people, key=lambda p: (p.same is not None, -p.reliability, p.name))
    said = {(i, p): a for i, p, a in labels}
    k = max(2, len(names))
    weight = {p.name: judge.SMALL if p.same else max(0.0, judge.math.log(min(max(p.reliability, 1 / k), .9999) * (k - 1) / (1 - min(max(p.reliability, 1 / k), .9999)))) for p in people}
    again = {x.name for x in judge.look_again(items, 6)}
    data = []
    for x in items:
        top = max(x.votes.values())
        lead = [a for a, n in x.votes.items() if n == top]
        votes = sorted(((p.name, said[x.name, p.name], round(weight[p.name], 3)) for p in order if (x.name, p.name) in said), key=lambda v: (v[1] != x.answer, -v[2]))
        data.append({"name": x.name, "answer": x.answer, "plain": lead[0] if len(lead) == 1 else "", "sure": round(100 * x.confidence), "truth": truth[x.name], "votes": votes})
    pack = {"items": data, "color": color, "changed": [i for i, x in enumerate(data) if x["plain"] and x["plain"] != x["answer"]], "again": [i for i, x in enumerate(data) if x["name"] in again]}
    rows = "".join(f'<tr{" class=low" if p.same else ""}><th scope=row>{H(p.name)}</th>' + "".join(f'<td style="background:{color[said[x.name, p.name]]}" title="{H(p.name)}: {H(said[x.name, p.name])}"></td>' if (x.name, p.name) in said else "<td></td>" for x in items)
                   + f'<td class=v>{"always " + H(p.same) if p.same else f"{100 * p.reliability:.0f}% right"}</td></tr>' for p in order)
    foot = "<tr class=sum><th scope=row>Result</th>" + "".join(f'<td><button data-i={i} class="{"d" if x["name"] in again else ""}" style="background:{color[x["answer"]]}" aria-label="{H(x["name"])}: {H(x["answer"])}, {x["sure"]}% sure"></button></td>' for i, x in enumerate(data)) + "<td class=v></td></tr>"
    r = json.loads(pathlib.Path(__file__).with_name("results.json").read_text())
    d = json.loads(pathlib.Path(__file__).with_name("design.json").read_text())
    body = "".join(f'<tr{" class=me" if m == "labeltrust" else ""}><th scope=row>{H(t)}</th><td>{r["right"][m][0]:.1f}%</td><td>{d["right"][m][0]:.1f}%</td></tr>' for m, t in
                   (("labeltrust", "labeltrust"), ("weighing people by reliability", "The same, without the same-answer check"), ("Dawid-Skene", "Dawid-Skene, the classic method"), ("majority vote", "Majority vote")))
    blob = json.dumps(pack, ensure_ascii=False).replace("<", "\\u003c")
    lazy = [p for p in people if p.same]
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>labeltrust</title><style>{CSS}</style><main>
<h1>{len(people)} people sorted {len(items)} photos. They don't agree.</h1>
<p>Each row is a person and each column is a photo. A colour is the bin that the person chose. labeltrust works out who is reliable, then lets their votes count more. {len(lazy)} people nearly always gave the same answer, so they count little.</p>
<p class=soft>This example is made up: the people and the photos don't exist.</p>
<div class=key>{''.join(f'<span><i style="background:{color[a]}"></i>{H(a)}</span>' for a in names)}<span><i style="background:#f1f2f5"></i>not asked</span><span>&#9679; look at this one again</span></div>
<div class=sheet tabindex=0 role=region aria-label="Answer sheet"><table>{rows}{foot}</table></div><p class=soft>Choose a photo in the last row to see how its votes were weighed.</p>
<div class=two><section class=pick><div class=n><button id=c>Next change from the majority</button><button id=a>Next doubtful one</button></div><div id=who aria-live=polite></div></section>
<section class=pick><h2>Does it work on real labels?</h2><p>NetEase asked people which of three gestures is the odd one out. The right answers are known. This is the share of answers each method got right.</p>
<table class=r><thead><tr><th scope=col><th scope=col>Set-aside jobs<th scope=col>Jobs used for design</thead><tbody>{body}</tbody></table>
<p class=soft>Set aside: {r['task sets']} jobs, {r['items']:,} tasks and {r['labels']:,} answers, scored once. Design: {d['task sets']} jobs, {d['items']:,} tasks. Nearly all the set-aside tasks are of one kind, where the same-answer check changes nothing. It helped in the design jobs only.</p></section></div>
</main><script type=application/json id=d>{blob}</script><script>{JS}</script></html>"""
