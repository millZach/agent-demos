import urllib.request,urllib.parse,json,io
from concurrent.futures import ThreadPoolExecutor as T
from PIL import Image,ImageDraw
UA={'User-Agent':'Mozilla/5.0 reference-viewer'}
g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=12).read()
B='https://collectionapi.metmuseum.org/public/collection/v1/'
def ids(q):
    try: return (json.loads(g(B+'search?hasImages=true&q='+urllib.parse.quote(q))).get('objectIDs') or [])[:9]
    except Exception as e: print(q,e); return []
def one(i):
    try:
        d=json.loads(g(B+f'objects/{i}')); u=d.get('primaryImageSmall')
        if not u or 'lock' not in d['title']+d['objectName']: return
        return d['title'],d['objectDate'],Image.open(io.BytesIO(g(u))).convert('RGB')
    except Exception as e: return
with T(6) as p:
    L=sorted({i for r in p.map(ids,['longcase clock walnut','longcase clock Tompion','wall regulator clock','pocket watch silver','lantern clock']) for i in r}); R=[r for r in p.map(one,L) if r]
s=Image.new('RGB',(2000,1500))
for k,(t,d,m) in enumerate(R[:15]):
    m.thumbnail((395,480)); x,y=k%5*400,k//5*500; s.paste(m,(x,y)); ImageDraw.Draw(s).text((x+3,y+484),(t+' '+d)[:60],fill=(255,200,0))
s.save('ref/clocks/met.png'); print(len(R),[r[0] for r in R])
