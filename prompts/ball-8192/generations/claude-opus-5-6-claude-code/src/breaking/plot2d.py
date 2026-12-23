import json,sys
from PIL import Image,ImageDraw
S=json.load(open('shapes.json'));O=json.load(open('outlines.json'));W=900
im=Image.new('RGB',(W*2,W),'white');d=ImageDraw.Draw(im)
f=lambda p,ox:(ox+W/2+p[0]*2050,W/2-p[1]*2050)
for o in O:
    ox=0 if o['name'][0]=='L' else W; d.polygon([f(p,ox) for p in o['outer']],fill=(205,225,220),outline=(20,60,60))
for p in S['pieces']:
    if p['name'][0] in 'LF':
        ox=0 if p['name'][0]=='L' else W; q=[f(a,ox) for a in p['prisms'][0]['poly']]; d.line(q+q[:1],fill=(220,60,60))
    elif p['name'][0] in 'RBCSP':
        for pr in p['prisms']:
            for ox in (0,W): q=[f(a,ox) for a in pr['poly']]; d.line(q+q[:1],fill=(60,60,220))
im.save(sys.argv[1])
