p='paint.py'
s=open(p).read()
s=s.replace('    x,y,w,h=bounds','''    x,y,w,h=bounds
    # Reserve more texels per cm for expression and hand details.
    if name not in pal:
        mult*=dict(eye=1.,portrait=1.,forearm=.82,ear=.88,throat=.86,nape=.58,strap=.65,line=.76,shirtpaint=.65,canvas=.58,suede=.58,leather=.68,padding=.67,roll=.81,collar=.78,elastic=.65,outsole=.75,cargo1=.74,**{'cargo-1':.74}).get(name,.76 if name.startswith('lock') else .78)''')
s=s[:s.index('def finish():')]+'''def finish():
    # Sort by longest edge and choose the free rectangle with the smallest slack.
    for name in ('twillback','oilskinback','lock6'):del tiles[name]
    pad=7;side=2048
    def pack(mode,heur):
        rects=[(nm,im.get_width()+2*pad,im.get_height()+2*pad)for nm,(im,c)in tiles.items()]
        rects.sort(key=lambda e:-[e[1]*e[2],max(e[1:]),e[1]+e[2],e[2],e[1],min(e[1:])][mode])
        free=[(0,0,side,side)];placed={}
        def contains(b,a):
            return b[0]<=a[0] and b[1]<=a[1] and b[2]>=a[2] and b[3]>=a[3]
        for name,w,h in rects:
            candidates=[]
            for l,t,r,b in free:
                dx=r-l-w;dy=b-t-h
                if dx<0 or dy<0:continue
                score=[min(dx,dy),dx+dy,(r-l)*(b-t),t,l,max(dx,dy)][heur]
                candidates.append((score,t,l))
            if not candidates:return None
            _,y,x=min(candidates)
            placed[name]=(x,y,w,h);updated=[]
            for l,t,r,b in free:
                if r<=x or b<=y or l>=x+w or t>=y+h:updated.append((l,t,r,b));continue
                if l<x:updated.append((l,t,x,b))
                if r>x+w:updated.append((x+w,t,r,b))
                if t<y:updated.append((l,t,r,y))
                if b>y+h:updated.append((l,y+h,r,b))
            updated=list(set(updated))
            free=[a for a in updated if not any(q!=a and contains(q,a) for q in updated)]
        return placed
    for i in range(36):
        layout=pack(i//6,i%6)
        if layout:break
    if not layout:raise Exception('atlas full')
    sheet=ca.ImageSurface(ca.FORMAT_RGB24,side,side);ctx=ca.Context(sheet);boxes={}
    for name,(x,y,w,h) in layout.items():
        im,coords=tiles[name]
        ctx.set_source_surface(im,x+pad,y+pad);ctx.get_source().set_extend(ca.EXTEND_PAD)
        ctx.rectangle(x,y,w,h);ctx.fill()
        boxes[name]=[coords,[(x+pad)/side,(y+pad)/side,(w-2*pad)/side,(h-2*pad)/side]]
    print('atlas',i,side,len(boxes),sum(w*h for x,y,w,h in layout.values())/side**2)
    sheet.write_to_png('tex/courier.png');json.dump(boxes,open('tex/boxes.json','w'))
finish()
'''
open(p,'w').write(s)
