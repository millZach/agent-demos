"""tex_get.py: fetches the public CC0 surface pictures of Poly Haven again under the names we used (tex_list.txt from the pack). name.jpg = 1k, name_2k.jpg = 2k. RES=2k makes the short names 2k."""
import json, os, sys, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
D = '/work/atease/tex/'; os.makedirs(D, exist_ok=True); H = {'User-Agent': 'texture-fetch/1.0'}; L = open('/work/atease/tex_list.txt').read().split(); RES = os.environ.get('RES', '1k')
get = lambda q: u.urlopen(u.Request(q, headers=H), timeout=90).read()
A = sorted({n.split('_diff')[0].split('_disp')[0] for n in L}); J = dict(zip(A, ThreadPoolExecutor(8).map(lambda a: json.loads(get('https://api.polyhaven.com/files/' + a)), A)))
def one(n):
    a = n.split('_diff')[0].split('_disp')[0]; r = '2k' if n.endswith('_2k.jpg') else RES; k = 'Diffuse' if '_diff' in n else 'Displacement'
    q = J[a][k][r]['jpg']; b = get(q['url']); assert len(b) == q['size'], n; open(D + n, 'wb').write(b); return n, len(b), q['url'].rsplit('/', 1)[-1]
for r in ThreadPoolExecutor(10).map(one, L): print(*r)
