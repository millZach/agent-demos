"""review.py <folder>: page with pairs of pictures, Blender beside browser. pairs.txt: name | text | left.jpg | right.jpg [| left label | right label]"""
import sys, os, html
d = sys.argv[1]; rows = [[c.strip() for c in l.split('|')] for l in open(os.path.join(d, 'pairs.txt'), encoding='utf-8') if l.strip()]; e = html.escape
def row(i, r):
    a, b = (r[4], r[5]) if len(r) > 5 else ('Blender', 'Live in the browser'); one = lambda f, n: f'<figure><a href="{e(f)}"><img src="{e(f)}" alt="{e(r[0])}, {e(n)}" loading="{"eager" if i < 1 else "lazy"}"></a><figcaption>{e(n)}</figcaption></figure>'
    return f'<section><h2>{i + 1}. {e(r[0])}</h2><p>{e(r[1])}</p><div class="pair">{one(r[2], a)}{one(r[3], b) if len(r) > 3 and r[3] else ""}</div></section>'
open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Inside You: first look</title><style>'
 'body{margin:0;background:#0b0908;color:#e9dfd0;font:400 max(17px,1.65vh)/1.5 "Segoe UI",system-ui,sans-serif}main{padding:3vh 3vw;max-width:2500px;margin:auto}h1{font-size:1.7em;margin:0 0 .4em}h2{font-size:1.3em;margin:0 0 .2em}p{margin:0 0 1em;max-width:70ch;color:#cbbfae}'
 'section{margin:7vh 0;scroll-margin-top:2vh}.pair{display:grid;grid-template-columns:1fr 1fr;gap:1.2vw}figure{margin:0}img{width:100%;height:auto;display:block;border-radius:.4em;background:#171310}figcaption{padding:.4em .1em;color:#a99c8a}'
 '.go{display:inline-block;background:#e9dfd0;color:#17120e;padding:.7em 1.4em;border-radius:.5em;text-decoration:none;font-weight:600}a:focus-visible{outline:3px solid #c99a62;outline-offset:3px}'
 '@media(max-width:900px){.pair{grid-template-columns:1fr}section{margin:9vh 0}main{padding:3vh 4vw}}</style><main><h1>Inside You: first look</h1><p>The Purkinje neuron at four sizes. Turn it, zoom in, cut it at any angle, and switch to the microscope view.</p><a class="go" href="live/">Open the live cell</a>'
 + ''.join(row(i, r) for i, r in enumerate(rows)) + '</main></html>')
print(len(rows), 'rows')
