import urllib.request,urllib.parse,json,sys,time
UA={'User-Agent':'Mozilla/5.0 reference-viewer'}
def g(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=15).read()
n=int(sys.argv[1])
for a in sys.argv[2:]:
    k,q=a.split('=',1)
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',format='json',generator='search',gsrsearch=q,gsrnamespace=6,gsrlimit=n,prop='imageinfo',iiprop='url|mime',iiurlwidth=500))
    d={}
    for t in range(3):
        try: d=json.loads(g(u));break
        except Exception as e: time.sleep(3)
    for i,p in enumerate(d.get('query',{}).get('pages',{}).values()):
        ii=p['imageinfo'][0]
        if not ii['mime'].startswith('image/'): continue
        try: open(f'ref/props/{k}_{i}.jpg','wb').write(g(ii['thumburl'])); print(k,i,p['title'][:90])
        except Exception as e: print(k,i,e)
