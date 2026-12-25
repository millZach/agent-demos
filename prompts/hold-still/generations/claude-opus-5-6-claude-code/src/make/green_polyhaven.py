"""list or fetch CC0 things from Poly Haven. list: names only.  get <asset> <res> <map,map> <outdir>"""
import urllib.request, json, sys, os
H = {"User-Agent": "asset-fetch"}
J = lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40))
if sys.argv[1] == 'list':
    r = J("https://api.polyhaven.com/assets?t=models")
    for k, v in r.items():
        s = k + ' ' + ' '.join(v.get('tags', [])) + ' ' + ' '.join(v['categories'])
        if any(x in s for x in ("fir", "pine", "fern", "grass", "shrub", "sapling", "stump", "lupin", "twig", "debris", "tree", "conifer")): print(k, v.get('polycount'), [round(d / 1000, 1) for d in v.get('dimensions', [])], v['categories'])
    r = J("https://api.polyhaven.com/assets?t=textures"); print([k for k, v in r.items() if 'bark' in k or 'bark' in v.get('tags', [])])
else:
    a, res, maps, out = sys.argv[2:6]; r = J(f"https://api.polyhaven.com/files/{a}"); os.makedirs(out, exist_ok=True)
    for m in maps.split(','):
        q = r[m][res]; f = q.get('jpg') or q.get('png'); p = f"{out}/{a}_{m.lower()}_{res}." + f['url'].rsplit('.', 1)[1]
        if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f['url'], headers=H), timeout=90).read())
        print(p, os.path.getsize(p) // 1024, 'kB')
