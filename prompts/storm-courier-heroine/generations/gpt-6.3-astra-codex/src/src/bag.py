from jacket import *
from portrait import giltrod
leatherbag='20  /  Dispatch case'
strap='21  /  Shoulder strap'
brass='22  /  Brass fittings'
sat='Satchel'
p=fabric(0,100,('965f40','865336','724732','583725'),res=(446,194))
def grain(p):
    for i in range(850):
        u=random.uniform(-180,180);v=random.uniform(0,100)
        p.line([(u,v),(u+1,v-.3)],'ffe6be0a' if i%2 else '26122313',random.uniform(.32,1.25))
grain(p)
def casepaint(p):
    p.draw('M31 1 L89 36 L32 34 L14 55 L-30 57 L-30 1','4a271a80')
    p.draw('M35 22 Q70 46 128 40 L116 43 L140 48 L99 45 L87 52 L94 45 L42 43 Z','48271992')
    p.rect(0,87,180,14,'381b1588')
    p.line('M0 82 Q30 82 37 78 C46 73 45 18 47 9 M128 10 L135 69 Q136 79 148 80 L180 80','3e231d',1.7)
    p.line('M0 85 Q28 85 40 79 C49 72 48 18 50 8 M132 10 L139 69 Q140 76 152 76 L180 76','ad744e',1)
    p.draw('M61 -1 L115 -1 L115 26 Q110 33 93 33 Q65 32 61 23 Z','855338','44271c',2)
    p.line('M64 22 Q90 36 112 21','49271d',1.1)
    p.ell(90,16,8.5,4.55,'50291c');p.ell(90,15.2,6,3.7,'ce9658')
    p.ell(88.4,14.7,2.7,1.9,'ffe7aa')
sym(p,casepaint)
def bagpoint(u,v,t):
    # u runs along the bag, v measures outward from the hip
    return A([-81-.8*v-.448*u-.178*(t-400), 5+.89*u-.44*v+.025*(t-401), t-.175*v+.034*u])
def bagshape(name,profiles,tex,n=20,w=sat,ink=.76,cap='55301f'):
    rows=[]
    for t,x,y,r,d,k in profiles:
        rows.append([bagpoint(x+r*sp(sin(a),k),y+d*sp(cos(a),k),t) for a in np.arange(n)*2*pi/n+pi])
    grid(name,rows,w,lambda i,j,v:tex(j*360/n-180,(profiles[i][0]-profiles[0][0])/(profiles[-1][0]-profiles[0][0])*100),ink,cap)
bagshape(leatherbag,[(358,0,0,30,16,.65),(361,0,0,36,20,.54),(370,0,0,38,21,.49),(424,0,0,39.8,21.7,.48),(434,0,0,38,21,.5),(440,0,0,34,18,.54),(441,0,0,28,15,.64)],p)
p=fabric(0,100,('986348','89573d','71452f','573020'),res=(380,120))
grain(p)
p.rect(-180,85,360,11,'42241844')
p.line('M-180 89 L180 89','43261e',2)
for x in range(-180,181,6):p.line([(x,85),(x+2.5,85)],'d6996b',1.23)
p.rect(-180,97,360,5,'371d16')
bagshape(leatherbag,[(356,0,6,29,6,.68),(359,0,10,34,12,.6),(363,0,17,35,9,.57),(380,0,23,34,4,.52),(391,0,24,31,4,.54),(395,0,24,25,3.4,.66),(397,0,24,19,3,.71)],p,ink=.8)
p=fabric(0,100,('74422a','754932','5c3927','3e2319'),res=(132,140))
p.rect(-180,5,360,7,'ac754a')
for y in [12,26,74]:p.ell(0,y,7,3,'341c16')
bagshape(leatherbag,[(377,0,28,3,1,.7),(380,0,28,6,2,.53),(398,0,28,6.3,2,.54),(406,0,25,6,2,.53),(414,0,23,5.3,1.7,.54),(418,0,22,2.2,1,.69)],p,12,ink=.55)
def rectwire(fn,dx,dy,r,w,name=brass,rad=1.):
    pts=[]
    for x,y,start in [(dx-r,-dy+r,-90),(dx-r,dy-r,0),(-dx+r,dy-r,90),(-dx+r,-dy+r,180)]:
        for a in [start,start+45,start+90]:
            u=radians(a)
            pts.append((*fn(x+r*cos(u),y+r*sin(u)),rad))
    pts.append(pts[0])
    g=Paint(44,30,0,0,100,100,grad(0,0,100,0,[(0,'e1ac61'),(.22,'7a4a21'),(.55,'85532a'),(.82,'e3b364'),(1,'fce1a2')]))
    path(name,pts,w,wrap(g,4,len(pts)),0,4,axis=(.8,.6,0))
rectwire(lambda u,v:bagpoint(u,31,396+v),7.1,9,3.6,sat,rad=1.55)
giltrod(brass,[(*bagpoint(0,32,t),1.2) for t in [386,397]],sat,ink=.3)
def strapweight(x,y,t):
    if t<302:return torso(x,y,t)
    if t<=353:
        f=smooth((t-311)/52)
        b=smooth((t-291)/71)
        return {'Hips':(1-f)*b,'Spine':(1-f)*(1-b),sat:f}
    return sat
web=Paint(96,404,-8,0,8,100,grad(-8,0,8,0,[(0,'2c1717'),(.043,'9f6749'),(.16,'85553b'),(.75,'74472f'),(.92,'7d4f37'),(1,'331a13')]))
for sign in [-1,1]:
    web.line([(sign*7.6,0),(sign*7.6,100)],'3f251c',.74)
    for y in np.arange(0,100,1.49):
        web.line([(sign*6.15,y),(sign*6.15,y+.73)],'bc8556',.38)
route=[
 (-53,-32,356),(-47,-33,340),(-41,-34.5,320),(-34,-39.5,302),(-30,-40,290),(-24,-42.6,276),(-15,-47.7,260),(-6,-50,245),(4,-50.5,227),(17,-45,207),(27,-41.5,193),(34,-35,186),(38,-27,182),(46,-14,176),(47,0,176),(47,15,177),(42,29,180),(34,41,186),(23,52.5,202),(13,54,219),(3,58.8,237),(-8,58,256),(-21,53,277),(-35,50.2,297),(-40,49,307),(-53,46,328),(-68,42,356)]
# Construct a flattish leather belt with a thin dark welt
rows=[]
for i,pt in enumerate(route):
    v=A(pt,float)
    tan=norm(A(route[min(i+1,len(route)-1)])-A(route[max(0,i-1)]))
    hint=A([1,0,.54 if 1<i<10 or 18<i<24 else .35])
    u=norm(hint-tan*hint.dot(tan));d=norm(np.cross(tan,u))
    # d points inward on the front and back
    if i<9 or i>18:
        turn=clamp(-pt[0]/73,-.65,.68)*(1 if i<10 else -.73)
        u,d=norm(u+d*turn),norm(d-u*turn)
    rows.append([v+u*x+d*y for x,y in [(-7.8,-.74),(7.8,-.74),(7.8,1.9),(-7.8,1.9)]])
grid(strap,rows,strapweight,lambda i,j,v:web([-8,8,8,-8][j%4],i/(len(rows)-1)*100),.66,'553322')
for idx in [3,23]:
    x,y,t=route[idx];s=-1 if y<0 else 1
    def adjust(u,v):return A([x+.91*u-.43*v,y+s*(3.4-.23*u),t+.43*u+.91*v])
    rectwire(adjust,9,5,2,strapweight,rad=1.12)
    adjustrows=[[adjust(u,v)+A([0,s*2,0]) for u in [-7.8,7.8]] for v in [-3,3]]
    grid(strap,adjustrows,strapweight,'744a34',0,False,False)
for s in [-1,1]:
    a=bagpoint(0,0,357);a[1]+=s*36.5;a[0]+=12.5-7.5*s
    def hook(u,v):return a+A([u,s*1.3,v+.32*u])
    rectwire(hook,9,5.7,2.4,sat,rad=1.4)
    loop=[[hook(u,t)+A([x,y*s,0]) for u,y in [(-6.8,-1),(6.8,-1),(6.8,2.5),(-6.8,2.5)]] for t,x in [(2,0),(9,-7),(17,-13)]]
    grid(leatherbag,loop,sat,'76452e',.6,'4a2818')
