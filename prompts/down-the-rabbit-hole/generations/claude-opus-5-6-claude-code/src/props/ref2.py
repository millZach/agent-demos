import urllib.request,urllib.parse,json,sys,time
UA={'User-Agent':'Mozilla/5.0 reference-viewer'}
def g(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=15).read()
todo=[a.split('=',1) for a in sys.argv[1:]]
end=time.time()+900
while todo and time.time()<end:
    k,q=todo.pop(0)
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',format='json',generator='search',gsrsearch=q,gsrnamespace=6,gsrlimit=4,prop='imageinfo',iiprop='url|mime',iiurlwidth=500))
    try: d=json.loads(g(u))
    except Exception as e: d={'error':str(e)}
    if 'error' in d: todo.append([k,q]); time.sleep(4); continue
    for i,p in enumerate(d.get('query',{}).get('pages',{}).values()):
        ii=p['imageinfo'][0]
        if not ii['mime'].startswith('image/'): continue
        try: open(f'ref/props/{k}_{i}.jpg','wb').write(g(ii['thumburl'])); print(k,i,p['title'][:90],flush=True)
        except Exception as e: print(k,i,e,flush=True)
        time.sleep(1)
    time.sleep(2)
print('left',todo)
