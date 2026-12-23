import json,urllib.request,os,sys
UA={'User-Agent':'Mozilla/5.0 (reference viewer)'}
g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
B='https://collectionapi.metmuseum.org/public/collection/v1/'
n=0
for q in ["girl's dress 1860","pinafore","child dress cotton 1865","child's boots 1860","petticoat 1860s"]:
    try: ids=json.loads(g(B+'search?hasImages=true&departmentId=8&q='+urllib.parse.quote(q)))['objectIDs'] or []
    except Exception as e: print(q,e); continue
    k=0
    for i in ids[:14]:
        try: o=json.loads(g(B+'objects/%d'%i))
        except Exception as e: continue
        u=o.get('primaryImageSmall')
        if not u or not (1845<=(o.get('objectBeginDate') or 0)<=1885): continue
        try: open('ref/dress/%s_%d.jpg'%(q.replace(' ','_').replace("'",''),i),'wb').write(g(u))
        except Exception as e: continue
        print(q,'|',o['title'],'|',o['objectDate'],'|',o['medium'],'|',o['objectURL']); k+=1
        if k>=4: break
