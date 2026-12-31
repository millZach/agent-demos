"""Chased gold, engraved wings and distinct faceted gemstone cuts."""
from atelier import *
GOLD='efab50'
PALE='ffe19b'
TRACE='ffebbb'
BURNISH='9d532b'
DEEP='772f2b'
PURPLE='9e167b'
JEWEL='04   /   Ametrine'
def goldbead(m,p,r,w,color=GOLD,n=8,k=4):
    bead(m,p,r,lambda t:tint('ba6124',color,.21+.79*t),w,'Gold',n,k)
def setting(normal,tilt=0):
    out=unit(normal);up=perp(out,Z)
    ex=unit(up.cross(out))
    ex,up=ex*cos(tilt)+up*sin(tilt),up*cos(tilt)-ex*sin(tilt)
    return ex,out,up
def pendant(m,center,out,scale,w,tilt=0):
    ex,oy,ez=setting(out,tilt)
    def loc(x,y,z): return V(center)+(ex*x+oy*y+ez*z)*scale
    profile=[(-17,.18),(-12.8,4.9),(-8.5,7.5),(-3,8.4),(1.3,8.2),(10.6,4.7),(15.2,2.6),(17,.7)]
    cuts=['501744','991574','52113b','760e4b','b01a72','7f1750','aa137d','47104b','911684','491240','fac6fb','81124e']
    last=None
    n=12
    for i,(z,r) in enumerate(profile):
        row=[]
        for j in range(n):
            a=(j+.4*(i%2))*TAU/n
            color=tint(cuts[j],'3b0b3e',.35+sin(i*2.5+j)*.28)
            color=tint(color,'db4289',gauss(z+10.2,4.1)*.51)
            row.append(m.add(loc(r*cos(a),r*.64*sin(a),z),color,w))
        if last: m.join(last,row,'Gem',sm=False)
        else: m.seal(row,'Gem')
        last=row
    m.seal(last,'Gem')
    for sg in [-1,1]:
        arc=[loc(sg*(r+.7),.05,z) for z,r in profile]
        tube(m,path(arc,20),.96*scale,GOLD,w,'Gold',7)
        strand(m,[loc(sg*(r-.5),r*.37,z) for z,r in profile[:5]],.41*scale,'ffe4a2',w,'Gold',14,4)
    strand(m,[loc(-2.3,5,5),loc(-4.9,4.6,.0),loc(-4.5,4.7,-6)],.71*scale,'ffabdd',w,'Light',8,5)
    bead(m,loc(-2.1,5,4.4),scale*.95,'fff1d8',w,'Light',6,4)
    goldbead(m,loc(0,0,17.1),2.2*scale,w,PALE)
    tube(m,[loc(2.8*cos(t*TAU),0,20+3.9*sin(t*TAU)) for t in sample(16,True)],.91*scale,PALE,w,'Gold',6,loop=True)
def butterfly(m,center,normal,scale,w,amethyst=True,tilt=0):
    ex,oy,ez=setting(normal,tilt)
    c=V(center)
    def loc(x,y,z): return c+(x*ex+y*oy+z*ez)*scale
    upper=[(1,1),(3,10),(10,19),(22,27),(34,32),(31,19),(25,6),(14,1),(1,1)]
    lower=[(2,1),(13,2),(19,-2),(20,-9),(24,-18),(14,-16),(7,-10),(2,-4),(2,1)]
    for sg in (-1,1):
        for k,control in enumerate([upper,lower]):
            cc=V((15,-.4,11)) if k==0 else V((11,-.3,-6))
            outer=path([(x,0,z) for x,z in control],26)[:-1]
            ring=None
            def shape(v,f,h):
                x,z=mix(cc.x,v.x,f),mix(cc.z,v.z,f)
                return loc(sg*x,h+x*.23-abs(z)*.031,z)
            for f,h in [(1,-2.2),(1,.2),(.88,1.05),(.63,2.7),(.17,3.9),(.025,4.)]:
                row=[]
                for i,q in enumerate(outer):
                    color=ramp([(0,DEEP),(.13,PALE),(.31,'a86536'),(.67,'ffe6a4'),(.91,'c47138'),(1,'f7b549')],i/26)
                    if f<.75 and amethyst:
                        color=tint(color,'b12578',.6+.24*sin(i*2.3))
                    row.append(m.add(shape(q,f,h),color,w))
                if ring: m.join(ring,row,'Gold')
                else: m.seal(row,'Gold')
                ring=row
            m.seal(ring,'Gold')
            outline=[shape(q,1,1) for q in outer]
            tube(m,outline,.98*scale,PALE,w,'Gold',5,loop=True)
            tube(m,[shape(q,.78,2.5) for q in outer],.61*scale,GOLD,w,'Gold',4,loop=True)
            details=[[(2,2),(11,6),(17,13),(20,21),(18,23)],[(9,5),(17,5),(24,10),(20,12),(15,10)],[(14,10),(24,15),(30,27)]] if not k else [[(4,0),(10,-4),(17,-11)],[(5,0),(14,-1),(18,-6)]]
            for line in details:
                strand(m,[loc(sg*x,4.5+.23*x,z) for x,z in line],.87*scale,PALE,w,'Gold',n=12,sides=4)
            for x,z,r in ([(26,23,1.8),(13,12,1.21),(23,7,1.14)] if not k else [(14,-8,1.3)]):
                bead(m,loc(sg*x,4.3+.23*x,z),r*scale,('ff90c1' if amethyst else PALE),w,'Gem' if amethyst else 'Gold',6,4)
        strand(m,[loc(sg*x,5,z) for x,z in [(0,1),(1,7),(2,12),(4,15)]],.72*scale,GOLD,w,'Gold',n=10)
    bead(m,loc(0,4,.8),(3.45*scale,3.5*scale,10.2*scale),lambda t:tint('a54928','ffde84',t),w,'Gold',12,7,(ex,oy,ez))
    goldbead(m,loc(0,4.7,9.7),2.6*scale,w,PALE)
    strand(m,[loc(-.4,7.3,z) for z in (1,5,7)],.68*scale,'fff2c6',w,'Light',n=8)
def chain(m,path_,weight,width=.96,spacing=5.1,loop=False):
    pts=list(map(V,path_))
    tube(m,pts,width*.87,PALE,weight,'Gold',6,loop=loop)
    total=0;last=0
    for i in range(1,len(pts)):
        a,b=pts[i-1],pts[i]
        total+=(a-b).length
        if total-last>=spacing:
            f=i/(len(pts)-1);w=on(weight,f)
            d=unit(b-a);N=perp(d,Z);T=d.cross(N)
            bead(m,b,(width*1.32,width*1.45,spacing*.45),lambda t:tint('bf6a2f','ffe089',t),w,'Gold',6,4,(T,N,d))
            last+=spacing
