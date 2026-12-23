import json,urllib.request,urllib.parse
UA={'User-Agent':'Mozilla/5.0 (reference viewer)'}
g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
for q in ["child's dress cotton","pinafore","girl's dress","child's boots","petticoat child"]:
    try: d=json.loads(g('https://api.vam.ac.uk/v2/objects/search?images_exist=1&page_size=6&year_made_from=1845&year_made_to=1890&q='+urllib.parse.quote(q)))
    except Exception as e: print(q,e); continue
    for r in d['records']:
        b=r.get('_images',{}).get('_iiif_image_base_url')
        if not b: continue
        n='ref/dress/vam_%s_%s.jpg'%(q.replace(' ','_').replace("'",''),r['systemNumber'])
        try: open(n,'wb').write(g(b+'full/!700,700/0/default.jpg'))
        except Exception as e: print(e); continue
        print(r['systemNumber'],r['_primaryTitle'],r['objectType'],r['_primaryDate'])
