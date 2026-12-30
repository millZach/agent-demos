"""Artwork for the courier. Paths live in pattern-piece coordinates, skins laid out at the end."""
import cairo as ca, random, math, json, re, os
from math import *
from palette import *
random.seed(111)
tiles={}
def col(s):
    s=pal.get(s,s)
    return tuple(x/255 for x in bytes.fromhex(s if len(s)==8 else s+"ff"))
def setc(s):
    if isinstance(s,str): c.set_source_rgba(*col(s))
    else:c.set_source(s)
def grad(x,y,u,v,*colors):
    g=ca.LinearGradient(x,y,u,v)
    for i,s in enumerate(colors):g.add_color_stop_rgba(i/(len(colors)-1),*col(s))
    return g
def tile(name,bounds,mult,color):
    global c,W,H
    x,y,w,h=bounds
    # Reserve more texels per cm for expression and hand details.
    if name not in pal:
        mult*=dict(eye=1.,portrait=1.,forearm=.82,ear=.88,throat=.86,nape=.58,strap=.65,line=.76,shirtpaint=.65,canvas=.58,suede=.58,leather=.68,padding=.67,roll=.81,collar=.78,elastic=.65,outsole=.75,cargo1=.74,**{'cargo-1':.74}).get(name,.76 if name.startswith('lock') else .78)
    W,H=ceil(w*mult),ceil(h*mult)
    im=ca.ImageSurface(ca.FORMAT_RGB24,W,H)
    c=ca.Context(im);c.scale(W/w,H/h);c.translate(-x,-y)
    c.set_line_join(ca.LINE_JOIN_ROUND);c.set_line_cap(ca.LINE_CAP_ROUND)
    tiles[name]=(im,bounds)
    setc(color);c.paint()
def fill(s,edge=None,width=1):
    if s:
        setc(s);c.fill_preserve()
    if edge:
        setc(edge);c.set_line_width(width);c.stroke()
    c.new_path()
def rect(x,y,w,h,s,edge=None,width=1):
    c.rectangle(x,y,w,h);fill(s,edge,width)
def dot(x,y,r,s,edge=None,width=1):
    c.arc(x,y,r,0,2*pi);fill(s,edge,width)
def p(s,path,e=None,w=1):
    if type(path)!=str:
        c.move_to(*path[:2])
        for i in range(2,len(path),2):c.line_to(*path[i:i+2])
    else:
        it=iter(re.findall(r'[MLQCZ]|-?\d*\.?\d+',path))
        op='M'
        for v in it:
            if v=='Z':c.close_path();continue
            if v in ('M','L','C','Q'):op=v;v=next(it)
            a=float(v);b=float(next(it))
            if op=='M':c.move_to(a,b);op='L'
            elif op=='L':c.line_to(a,b)
            elif op=='C':c.curve_to(a,b,*[float(next(it)) for i in range(4)])
            else:
                x,y=c.get_current_point();u=float(next(it));z=float(next(it));c.curve_to((x+2*a)/3,(y+2*b)/3,(u+2*a)/3,(z+2*b)/3,u,z)
    fill(s,e,w)
def line(s,w,path):p(None,path,s,w)
def mirror(fn):
    fn(); c.save();c.scale(-1,1);fn();c.restore()
for k in pal:tile(k,(0,0,1,1),12,k)
# HEAD. Cylindrical UV around sides; center in units of the large portrait.
tile('portrait',(-180,100,360,320),2,'skin')
rect(-180,100,360,320,grad(0,155,0,399,'fea97f','ffc39b','ffc59d','fec39b','fabc93'))
def cheeks():
    p('dd8f6a','95 118 L180 110 180 343 136 328 Q98 326 80 350 L87 330 Q97 269 95 118')
    p('ed9b76','87 184 Q65 212 87 272 L106 293 118 167')
    p('f5b289','58 137 L57 193 69 225 85 253 80 183')
    p('cb7953','1 238 L8 223 33 230 51 228 84 236 80 251 37 247 35 254 16 251')
    p('e29a72','15 254 L31 259 12 255')
    p('ba7356','17 243 Q36 232 73 241 Q45 236 17 243')
    p('c07652','7 252 L12 246 29 246')
    # strong taper to the ends of the brows
    p('241b24','9 240 L14 231 Q32 229 57 222 Q73 218 86 235 Q73 226 62 229 L32 237 14 241 Z','180f16',1.25)
    p('42313a','13 236 L22 232 44 229')
    p('a96349','11 243 L25 241 14 246')
    p('c67b57','31 254 Q52 255 61 253 L55 256')
    p('e7a077','33 256 L23 261 38 256')
    p('b97450','18 230 L10 236 5 228 14 233')
    p('c17855','16 349 Q8 359 0 358 L0 351')
mirror(cheeks)
p('e79670','-84 149 L-74 231 -64 177 -54 179 -51 180 -48 158 -5 159 13 179 39 180 77 230 89 128')
# nose rim and nostrils
p('c67a57','-13 310 Q-10 303 -4 307 L-1 308 2 306 Q10 301 13 309 L2 319 -1 320Z')
p('914f3b','-8 310 L-2 313 0 320')
p('a4563a','-1 259 Q2 295 1 317 L3 300')
p('4e241e','-10 311 Q-6 307 -4 311 L-4 312')
p('4e241e','4 312 Q5 307 9 310 L7 310')
p('fff1d9','-4 294 L-2 301 -6 300')
p('945443','-16 351 Q-3 352 16 351 Q6 355 -16 351')
# ear in the half-turned plane
tile('ear',(-10,-13,20,26),12,'skin')
p('d0825e','-9 -8 Q-4 -15 5 -11 Q12 -5 5 6 L-3 12 -8 5')
p('ffc89b','-9 0 Q-3 -15 4 -10 Q11 -6 4 5 Q11 -10 2 -8 Q-2 -7 -7 3')
p('874533','-7 5 Q-2 -6 3 -6 Q7 -6 5 3 Q3 -6 0 -1 L1 2 Q-1 6 -4 6 L-4 8')
p('482627','-7 6 Q-3 4 -4 1 L-2 -3 0 -3 Q-2 2 0 3')
p('faaf84','-4 6 Q1 4 -2 1 L0 -1 3 1 1 6 -4 8')
line('592e26',.44,'-7 -2 Q2 -17 6 -6 M-4 8 Q2 6 2 3')
# uv patches compress with the upper lids
tile('eye',(-1,-2,68,27),6,'skin')
p('9a5d47','0 19 Q2 10 14 7 Q50 0 65 9 L54 19 25 21')
p('fcf5e4','2 19 L7 12 Q46 1 62 10 Q52 22 46 19 L24 20Z')
p('bba48e','3 18 Q7 8 38 7 L62 9 57 13 Q32 9 3 18')
c.save()
p0=[(4,17),(11,10),(33,5),(57,9),(50,18.5),(35,19.8),(11,20)]
for v in p0:c.line_to(*v)
c.clip()
dot(27,12,11.1,'1c1011')
dot(27,12.5,8.95,grad(0,7,0,21,'431910','af490c','f98c1e'))
dot(26.8,11.6,5.25,'120d12')
dot(32,10,1.92,'fffef2');dot(22,16,1,'ffd373');c.restore()
p('130e14','0 19 Q4 10 13 7 Q39 0 66 8 L59 11 Q52 17 47 18 Q52 14 54 10 Q38 8 17 10 Q6 12 0 19')
p('281412','9 19 L23 19 44 19 30 20.5 14 20')
# custom strand textures, U wraps full circumference (zero at upper edge)
for k in range(7):
    dark=['261622','251520','2c1824','2e1928','21131f','291722','271623'][k]
    top=['744254','633a4c','704152','593548','472a38','593444','693c4c'][k]
    mid=['593544','573343','563343','542f40','392031','452837','5c3547'][k]
    tile('lock'+str(k),(0,0,100,200),2,dark)
    rect(0,0,100,200,grad(0,0,0,195,dark,top,mid,mid,dark))
    p(dark,'0 0 L5 0 Q3 78 7 140 L5 198 0 200')
    p(dark,'12 1 Q21 15 24 50 L22 22 Q40 49 38 116 L31 84 Q35 134 14 196 L48 202 48 7')
    p('190f19','22 0 C49 0 41 97 49 130 L52 201 47 201 Q45 175 41 143 L37 146 Q43 19 22 0')
    p('1a0e19','1 0 L1.6 120 2 180 0 200 -1 200')
    if k!=4:
        c.save();c.translate(0,[-4,28,18,52,25,42,15][k])
        p(['925465','7b4659','844b60','6f4457','482939','683b4b','844c60'][k],
          '5 0 Q6 20 16 31 L13 20 Q20 28 28 66 L20 50 22 69 Q17 48 12 47 L13 60 Q5 41 5 0')
        p('e29aaf58','6 10 Q9 30 13 35 L9 33')
        c.restore()
    if k%2:p('2b1725','12 88 Q26 126 11 180 Q20 125 12 88')
    else:p('3d2232','11 120 Q11 170 23 199 L17 198')
    p('170f18','50 0 L53 0 51 200 48 200')
    rect(52,0,47,200,grad(54,0,100,0,'25131f',dark,mid))
    p('170e17','100 0 L100 200 97 200 98 40')
tile('nape',(-100,0,200,125),2,'hair')
rect(-100,0,200,125,grad(0,27,0,103,'492a39','331e2b','21121d'))
for n in range(-90,93,9):
    p('1e111d',[n,111,n+5,73+random.randint(-9,6),n+5,96,n+11,86,n+5,111])
tile('throat',(-64,65,128,80),3,'skin')
rect(-64,65,128,80,grad(0,96,0,117,'fdc198','ffc59f','ffc59f'))
def clavicle():
    p('bb7152','0 118 Q5 119 18 92 L25 80 0 89')
    p('7e4434','0 110 L6 109 22 90 0 93')
    p('b76a49','1 134 L12 110 6 129 19 129 7 130')
    p('ae6647','19 134 Q11 126 16 118 Q15 125 21 127')
    p('ae6448','10 93 L16 116 14 103')
    line('7e4937',.24,'2 133 Q7 128 14 129 L23 128')
    p('df885f','21 75 L56 92 64 93 64 69')
mirror(clavicle)
p('bb7152','-1.1 108 L0 117.9 1.1 108')
p('7e4434','-4 101 L-3 108 0 110 3 108 4 101')
# PIECES
exec(open('shoe.art').read())
exec(open('lower.art').read())
exec(open('top.art').read())
def finish():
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
