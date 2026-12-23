import urllib.request,urllib.parse,json,sys,time
UA={'User-Agent':'Mozilla/5.0 reference-viewer'}
Q={'walnut':'longcase clock 1700','longdial':'longcase clock dial','regulator':'Viennese regulator clock','lantern':'lantern clock','bracket':'bracket clock ebony','oak':'longcase clock painted dial','skeleton':'skeleton clock','movement':'clock mechanism brass gears'}
def g(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=12).read()
k=sys.argv[1]
u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',format='json',generator='search',gsrsearch=Q[k],gsrnamespace=6,gsrlimit=5,prop='imageinfo',iiprop='url|mime',iiurlwidth=500))
for t in range(3):
    try: d=json.loads(g(u));break
    except Exception as e: d={};time.sleep(4)
for i,p in enumerate(d.get('query',{}).get('pages',{}).values()):
    ii=p['imageinfo'][0]
    if not ii['mime'].startswith('image/'): continue
    try: open(f'ref/clocks/{k}_{i}.jpg','wb').write(g(ii['thumburl'])); print(k,i,p['title'])
    except Exception as e: print(k,i,e)
