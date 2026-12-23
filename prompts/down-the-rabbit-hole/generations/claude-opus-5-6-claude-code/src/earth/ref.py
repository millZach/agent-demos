"""Reference photographs to look at on the laptop only (never on the farm, never in the film)."""
import urllib.request, urllib.parse, json, sys, time, os
UA = {'User-Agent': 'Mozilla/5.0 reference-viewer'}
CATS = {'litter': 'Leaf litter', 'soil': 'Soil profiles', 'sett': 'Badger setts', 'burrow': 'Rabbit burrows', 'roots': 'Exposed roots', 'flag': 'Flagstones',
        'undercroft': 'Undercrofts in England', 'daisy': 'Bellis perennis (flowers)', 'chain': 'Daisy chains', 'door': 'Old wooden doors in England'}
os.makedirs('ref/earth', exist_ok=True)


def g(u):
    for t in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read()
        except Exception as e:
            time.sleep(8)
    raise IOError(u[:80])


for k in (sys.argv[1:] or CATS):
    try:
        u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(action='query', format='json', generator='categorymembers', gcmtitle='Category:' + CATS[k], gcmtype='file', gcmlimit=4, prop='imageinfo', iiprop='url|mime', iiurlwidth=500))
        for i, p in enumerate(json.loads(g(u)).get('query', {}).get('pages', {}).values()):
            ii = p['imageinfo'][0]
            if ii['mime'].startswith('image/'):
                open(f'ref/earth/{k}_{i}.jpg', 'wb').write(g(ii['thumburl'])); print(k, i, p['title'].encode('ascii', 'replace').decode(), flush=True)
                time.sleep(2)
    except Exception as e:
        print(k, repr(e)[:100], flush=True)
