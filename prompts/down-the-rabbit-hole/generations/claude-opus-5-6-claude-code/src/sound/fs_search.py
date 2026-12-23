"""List CC0 sounds on freesound.org for each query (public pages, no login). usage: fs_search.py outdir"""
import re, sys, html, json, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
out = sys.argv[1]
Q = dict(skylark='skylark', grass='grass wind', jar='stoneware', jar3='mug table', scrape='ceramic slide', cup='teacup saucer', lampglass='glass clink', chimes='glass chimes', brass='brass rattle', wind='wind howl', paper='paper flutter',
  wall='pendulum clock', shop='clocks ticking', branches='sticks breaking', soil='dirt debris', chain='chain creak', lamp='lantern', steps='footsteps running tunnel', heart='heartbeat', flute='wine glass rim')
import time
UA = {'User-Agent': 'Mozilla/5.0'}
def one(kv):
    k, q = kv; time.sleep(1.2)
    u = 'https://freesound.org/search/?' + urllib.parse.urlencode({'q': q, 'f': 'license:"Creative Commons 0" duration:[0.2 TO 240]', 's': 'Rating (highest first)' if len(sys.argv) < 3 else 'Automatic by relevance'})
    try: h = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode()
    except Exception as e: return k, str(e)
    R = []
    for b in h.split('class="bw-player"')[1:]:
        g = lambda n: html.unescape((re.search(rf'data-{n}="([^"]*)"', b) or [0, ''])[1])
        R.append(dict(id=int(g('sound-id')), user=g('username'), title=g('title'), dur=float(g('duration') or 0), sr=float(g('samplerate') or 0), dl=int(g('num-downloads') or 0), url=g('ogg').replace('-lq', '-hq')))
    return k, R
res = dict(ThreadPoolExecutor(1).map(one, Q.items()))
json.dump(res, open(f'{out}/search2.json', 'w'), indent=0)
for k, R in res.items():
    print('##', k, Q[k]); 
    if isinstance(R, str): print(R); continue
    for r in R: print(f"{r['id']}|{r['title'][:60]}|{r['dur']:.1f}|{r['sr']/1000:.0f}|{r['dl']}")
