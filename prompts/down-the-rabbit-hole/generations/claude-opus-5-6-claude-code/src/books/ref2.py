import urllib.request,urllib.parse,json,sys
from concurrent.futures import ThreadPoolExecutor
UA={'User-Agent':'Mozilla/5.0 reference-viewer'}
Q={'spines':'antique leather books shelf','oldlib':'old library book spines','calf':'leather bound books spines','marbled':'marbled boards antique book','map':'antique wall map','silh':'silhouette portrait antique','openbook':'antique open book pages','sampler':'antique sampler embroidery'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20).read()
def one(kq):
    k,q=kq
    try: d=json.loads(get('https://api.openverse.org/v1/images/?'+urllib.parse.urlencode(dict(q=q,page_size=5))))
    except Exception as e: return k,str(e)
    r=[]
    for i,p in enumerate(d['results']):
        try: open(f'ref/books/{k}_{i}.jpg','wb').write(get(p['url'])); r.append((i,p['title'][:40]))
        except Exception as e: r.append((i,str(e)[:40]))
    return k,r
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one,Q.items()): print(r)
