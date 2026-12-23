"""Download chosen CC0 previews. usage: fetch.py webdir dldir id id ..."""
import json, sys, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
web, dl, ids = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]]
D = {}
for f in ('search_rel.json', 'search2.json'):
    for R in json.load(open(f'{web}/{f}')).values():
        if isinstance(R, list): D.update({r['id']: r for r in R})
def g(i):
    f = f'{dl}/{i}.ogg'
    if i not in D: return i, 'unknown id'
    if not os.path.exists(f):
        try: b = urllib.request.urlopen(urllib.request.Request(D[i]['url'], headers={'User-Agent': 'Mozilla/5.0'}), timeout=40).read(); open(f, 'wb').write(b)
        except Exception as e: return i, str(e)
    return i, 0
print('failed', [x for x in ThreadPoolExecutor(8).map(g, ids) if x[1]])
M = {int(f[:-4]): D[int(f[:-4])] for f in os.listdir(dl) if f.endswith('.ogg') and int(f[:-4]) in D}
json.dump(M, open(f'{dl}/meta.json', 'w')); print(len(M))
