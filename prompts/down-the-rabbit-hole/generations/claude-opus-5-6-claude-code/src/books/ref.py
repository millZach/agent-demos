import urllib.request,urllib.parse,json,sys
UA={'User-Agent':'Mozilla/5.0 reference-viewer'}
Q={'spines':'old leather book spines shelf library','longroom':'Long Room Trinity College Library books shelf close','calf':'calf binding spine 18th century raised bands label','vellum':'vellum bindings spines shelf','marbled':'half leather marbled boards binding','cloth':'Victorian cloth binding spines','oldlib':'antiquarian books shelf worn spines','mapwall':'antique wall map wooden rollers linen','engrave':'copperplate map cartouche 18th century world','openbook':'old open book pages 19th century','silh':'silhouette portrait 18th century framed','hare':'hare engraving Bewick'}
import time
for k,q in Q.items():
    time.sleep(1.5)
    if len(sys.argv)>1 and k not in sys.argv[1:]: continue
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',format='json',generator='search',gsrsearch=q+' filetype:bitmap',gsrnamespace=6,gsrlimit=4,prop='imageinfo',iiprop='url',iiurlwidth=960))
    try: d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read())
    except Exception as e: print(k,e);continue
    for i,p in enumerate(d.get('query',{}).get('pages',{}).values()):
        t=p['imageinfo'][0]['thumburl']
        try:
            open(f'ref/books/{k}_{i}.jpg','wb').write(urllib.request.urlopen(urllib.request.Request(t,headers=UA),timeout=30).read()); print(k,i,p['title'])
        except Exception as e: print(k,i,e)
