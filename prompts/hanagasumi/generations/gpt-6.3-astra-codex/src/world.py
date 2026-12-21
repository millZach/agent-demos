"""Geometry for Hanagasumi. Metres, Z up, harbour facing south."""
import numpy as np, random as R, math, sys, time
from math import sin,cos,pi,sqrt,atan2,exp,hypot
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
R.seed(37)
rn=R.random; U=R.uniform; pick=R.choice; T=2*pi
meshes={}; groups=defaultdict(list)
@lru_cache(None)
def rgb(c):
    return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))
def tint(c,s):
    if type(c)==str:c=rgb(c)
    return tuple(a*s for a in c)
def unit(v):
    l=sqrt(sum(a*a for a in v)) or 1
    return tuple(a/l for a in v)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,f):return tuple(x*f for x in a)
class Geo:
    def __init__(self):self.v=[]
    def tri(self,a,b,c,s=1):
        n=unit(cross(sub(b,a),sub(c,a)))
        for p in (a,b,c):self.v.append((*p,*n,s))
    def quad(self,a,b,c,d,s=1):
        self.tri(a,b,c,s);self.tri(c,d,a,s)
    def grid(self,n,m,f,shade=lambda i,j:1):
        rows=[[f(i/n,j/m) for i in range(n+1)] for j in range(m+1)]
        for j in range(m):
            a,b=rows[j:j+2]
            for i in range(n):self.quad(a[i],a[i+1],b[i+1],b[i],shade(i,j))
    def save(self,k):meshes[k]=np.asarray(self.v,dtype='f4');return k
def basic():
    g=Geo()
    for i in range(3):
        for s in (-1,1):
            pts=[(x*.5,y*.5*s,.5*s) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
            g.quad(*[v[i:]+v[:i] for v in pts])
    g.save('box')
    for n,r,k in [(6,1,'pole'),(10,1,'round'),(18,1,'smooth'),(7,.47,'taper'),(8,0,'cone'),(20,0,'hat')]:
        g=Geo()
        for i in range(n):
            a,b=T*i/n,T*(i+1)/n
            p,q=(cos(a),sin(a),-.5),(cos(b),sin(b),-.5)
            x,y=(cos(a)*r,sin(a)*r,.5),(cos(b)*r,sin(b)*r,.5)
            g.quad(p,q,y,x);g.tri(q,p,(0,0,-.5));g.tri(x,y,(0,0,.5))
        g.save(k)
    for n,m,k in [(6,4,'bud'),(10,7,'ball'),(16,10,'silk')]:
        g=Geo()
        def sphere(u,v):
            a,b=u*T,(v-.5)*pi
            return (cos(a)*cos(b),sin(a)*cos(b),sin(b))
        g.grid(n,m,sphere)
        if k!='bud':g.v=[(*v[:3],*v[:3],1.) for v in g.v]
        g.save(k)
    for i in range(10):
        g=Geo();n=R.randint(6,10);a=U(0,.6);lean=U(-.25,.25)
        ring=[(cos(T*j/n+a)*U(.83,1.2),sin(T*j/n+a)*U(.88,1.15)) for j in range(n)]
        old=None
        for r,z in ((.26,-1),(.8,-.58),(1,.23),(.8,.76),(.44,.97),(0,1.03)):
            new=[(x*r*U(.85,1.15)+z*lean,y*r*U(.9,1.13),z+r*U(-.16,.16)) for x,y in ring]
            if old:
                for j in range(n):g.quad(old[j-1],old[j],new[j],new[j-1],U(.86,1.05))
            old=new
        g.save('stone'+str(i))
    for k in ['spray','sprig','petal','leaf']:
        g=Geo();g.quad((-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0));g.save(k)
basic()
# Instance rows store three basis vectors, translation, material and motion.
motion=0
def put(k,p,x,y,z,c,m=0,anim=None):
    if type(c)==str:c=rgb(c)
    groups[k].append((*x,*y,*z,*p,*c,m,motion if anim is None else anim))
def obj(k,p,size,c,a=0,m=0,anim=None):
    w,d,h=size;co,si=cos(a),sin(a)
    put(k,p,(co*w,si*w,0),(-si*d,co*d,0),(0,0,h),c,m,anim)
def box(p,size,c,a=0,m=0):obj('box',p,size,c,a,m)
def ball(p,size,c,m=0,k='ball',a=0):obj(k,p,size,c,a,m)
def rock(p,w,d,h,c):obj('stone'+str(R.randrange(10)),p,(w,d,h),tint(c,U(.76,1.11)),U(0,T),2)
def line(p,q,r,c,r2=0,m=0,k='pole'):
    z=sub(q,p);n=unit(z);x=unit((z[1],-z[0],0)) if abs(n[2])<.9999 else (1,0,0);y=cross(n,x)
    put(k,mul(add(p,q),.5),mul(x,r),mul(y,r2 or r),z,c,m)
def path(pts,r,c,m=0,k='pole'):
    for p,q in zip(pts,pts[1:]):line(p,q,r,c,m=m,k=k)
def cyl(p,r,h,c,k='round',m=0):obj(k,p,(r,r,h),c,0,m)
def loc(x,y,z,a=0,sc=1):
    co,si=cos(a)*sc,sin(a)*sc
    return lambda u=0,v=0,h=0:(x+u*co-v*si,y+u*si+v*co,z+sc*h)
def mesh(k,col,m=0):obj(k,(0,0,0),(1,1,1),col,0,m)
ink='252334';tile='314454';rim='597078';red='c63821';rust='8c2819';cream='fff0c5';gold='fbbb51';cedar='663931';bark='432835';pine='1d594d'
def lamp(p,s=.3,c='ff5426'):
    x,y,z=p
    ball(p,(s*.8,s*.8,s),c,3,'silk')
    for t in [-1,1]:cyl((x,y,z+t*s*.94),s*.48,s*.17,ink)
    cyl((x,y,z-s*1.38),s*.07,s*.7,gold,m=4)
def railing(P,w,z,h=1,c=red,n=None,lit=False):
    n=n or max(2,int(w/1.8))
    for i in range(n+1):
        x=w*(i/n-.5)
        line(P(x,0,z),P(x,0,z+h*1.2),h*.115,c,k='box')
        ball(P(x,0,z+1.25*h),(.13*h,)*3,gold,4,'bud')
        if lit and i%3==0:lamp(P(x,0,z+1.57*h),.24*h)
    for dz,r,col in [(.34,.068,c),(.63,.045,c),(.97,.082,ink)]:
        line(P(-w*.5,0,z+dz*h),P(w*.5,0,z+dz*h),h*r,col,k='box')
# Swept tile roofs with ridge, raised hip caps, gold finials and exposed rafters.
def surface(u,v,d,hip):
    s=1-v
    return (u*(1-v*(1-hip)),s*d, v**1.68 + .19*(abs(u)**3)*(1-v*.85))
@lru_cache(None)
def roof_geo(hip,fine):
    k='roof'+str(hip)+str(fine);g=Geo()
    for s in (-1,1):
        def f(u,v):
            x,y,z=surface(u*2-1,v,1,hip);return (x,s*y,z)
        g.grid(16 if fine else 8,7 if fine else 4,f)
        if hip<.98:
            def e(u,v):return (s*(1-v*(1-hip)),(u*2-1)*(1-v),v**1.68+.19*(abs(u*2-1)**3)*(1-v*.85))
            g.grid(10 if fine else 6,6 if fine else 4,e)
        else:
            g.tri((s,-1,.19),(s,1,.19),(s,0,1.03),.75)
    return g.save(k)
def roof(x,y,z,w,d,h,a=0,hip=.42,fine=False,col=tile,regal=False):
    P=loc(x,y,z,a);W=w/2;D=d/2;key=roof_geo(hip,fine)
    obj(key,(x,y,z),(W,D,h),col,a,1)
    obj(key,(x,y,z-.12),(W*.994,D*.994,h),rust if regal else cedar,a,0)
    for side in (-1,1):
        for end in (0,1):
            if end and hip>.95:continue
            def F(u,v=0,off=0):
                X,Y,Z=surface(u,v,1,hip)
                if end:X,Y=side*Y,X*(1-v)/(1-v*(1-hip)+1e-6)
                else:Y*=side
                return P(X*W,Y*D,Z*h+off)
            n=10 if fine else 6
            path([F(i*2/n-1) for i in range(n+1)],.118 if regal else .085,rim)
            if fine:
                path([F(i*2/n-1,0,-.16) for i in range(n+1)],.079,gold if regal else rust)
                count=int((d if end else w)/.31)
                for j in range(count+1):
                    u=j*2/count-1
                    path([F(u,v,.038) for v in (0,.2,.43,.67,1)],.041,rim if j%2 else '495f69')
                    ball(F(u,0,.03),(.063,)*3,gold if regal and j%4==0 else rim,0,'bud')
                    if j%2==0:line(F(u,0,-.23),F(u,.44,-.05),.07,red if regal else cedar,k='box')
        if hip<.98:
            for t in (-1,1):
                def H(v):return P(side*W*(1-v*(1-hip)),t*D*(1-v),h*(v**1.68+.19*(1-v*.85))+.055)
                path([H(j/6) for j in range(7)],.14 if regal else .09,rim)
                if regal:
                    ball(H(0),(.19,)*3,gold,4)
                    q=H(0);line(q,add(q,(side*.23,t*.23,.48)),.12,gold,m=4,k='taper')
    line(P(-hip*W-.18,0,h+.08),P(hip*W+.18,0,h+.08),.17 if regal else .124,rim)
    if regal and hip:
        for s in (-1,1):cyl(P(s*hip*W,0,h+.29),.175,.54,gold,'taper',4)
def pagoda(x,y,z,w,floors,a=0,fine=True):
    P=loc(x,y,z,a)
    for i in range(3):box(P(0,0,.25+i*.49),(w*(.99-i*.047),)*2+(.53,),'90877a',a,2)
    base=z+1.45
    for j in range(floors):
        D=w*(1-j*.086);B=D*.55;h=(.31 if j==0 else .208)*w
        C=loc(x,y,base,a)
        box(C(0,0,h*.48),(B,B,h),'8a2920',a)
        box(C(0,0,.04),(D*.75,D*.75,.3),cedar,a)
        for k in range(4):
            u=a+k*pi/2
            F=loc(*C(sin(k*pi/2)*B*.51,-cos(k*pi/2)*B*.51,0),u)
            for i in range(-2,3):
                X=i*B/5
                box(F(X,0,h*.48),(B*.174,.09,h*.67),cream if abs(i)>0 else 'ffb351',u,5 if j<2 or i==0 else 0)
                for l in (-1,0,1):box(F(X+l*B*.045,-.058,h*.48),(.07,.076,h*.72),cedar,u)
            for i in range(6):
                X=B*(i/5-.5)
                cyl(F(X,-.07,h*.45),D*.009,h,red)
                box(F(X,-.18,h*.79),(.44,.72,.22),gold,u)
                box(F(X,-.28,h*.9),(.8,.99,.24),red,u)
            for i in (.125,.48,.8):box(F(0,-.09,i*h),(B*1.1,.15,.115),rust,u)
            if j:railing(loc(*F(0,-D*.092,0),u),D*.74,.1,min(w*.06,.95),n=7)
            if fine:
                for s in (-1,1):lamp(F(s*B*.48,-.45,h*.64),min(.46,.024*w),'ff7435')
        for i in range(3):box(C(0,0,h*(.91+i*.055)),(D*(.69+i*.07),)*2+(.19,),[red,cream,rust][i],a)
        rise=D*(.235 if j==floors-1 else .163)
        roof(x,y,base+h*1.04,D,D,rise,a,.0,fine,'223e50',True)
        base+=h*1.04+(rise if j==floors-1 else .54)
    H=w*.53
    cyl((x,y,base+H*.42),.13,H*1.14,gold,'taper',4)
    for i in range(10):
        r=w*(.05-i*.0038)
        cyl((x,y,base+H*(.09+i*.07)),r,w*.022,gold,'cone',4)
    for i in (.04,.81,1.):ball((x,y,base+H*i),(w*.022,)*3,gold,4)
def house(x,y,z,w,d,stories,a=0,fine=False,temple=False):
    h=3.08 if not temple else 4.45;P=loc(x,y,z,a)
    color=pick(('f9deac','edc492','ffe8b8','eac3a3','e7c59d','af6651'))
    frame=cedar if not temple else red
    box(P(0,0,.18),(w+.35,d+.35,.58),'776866',a,2)
    box(P(0,0,.31+h*stories*.5),(w,d,h*stories),color,a)
    for i in range(stories):
        b=i*h+.25
        box(P(0,0,b+h-.1),(w+.23,d+.23,.25),frame,a)
        for s in (-1,1):
            for t in (-1,1):box(P(s*w*.49,t*d*.49,b+h*.5),(.23,.23,h),frame,a)
            N=max(2,round(w/2.6))
            for j in range(N):
                X=w*((j+.5)/N-.5);Y=s*(d/2+.056);D=w/N*.8
                window=rn()<.71 or temple
                box(P(X,Y,b+h*.5),(D,.13,h*.63),'ffb85a' if window else '4b3740',a,5 if window else 0)
                for l in ((-2,-1,0,1,2) if fine else (0,)):
                    box(P(X+D*l/5,Y+s*.08,b+.5*h),(.058,.08,h*.64),frame,a)
                for l in ((.29,.49,.71) if fine else (.52,)):box(P(X,Y+s*.08,b+l*h),(D,.08,.07),frame,a)
            for j in range(N+1):box(P(w*(j/N-.5),s*(d*.5+.1),b+h*.5),(.14,.21,h),frame,a)
            if fine:
                for X in (-1,1):
                    for Y in (-.29,0,.29):
                        box(P(X*(.5*w+.05),Y*d,b+h*.53),(.13,d*.23,h*.49),'ffa651',a,5)
                        for k in (-1,0,1): box(P(X*(.5*w+.13),Y*d+k*d*.062,b+h*.53),(.1,.063,h*.56),frame,a)
        if i>0 and fine:
            box(P(0,-d*.5-.37,b),(w+.2,1.16,.2),cedar,a)
            railing(loc(*P(0,-d*.5-.9,b),a),w,.1,.87,frame,6)
    if fine:
        aw=pick(['b53c28','234c5b','32695e','a23b35','28465d'])
        for i in range(8):
            X=w*.82*((i+.5)/8-.5)
            box(P(X,-d*.5-.61,2.51),(w*.098,.058,.68),aw,a)
            if i%3==0:ball(P(X,-d*.5-.65,2.54),(.136,.05,.136),cream,0,'ball',a)
        for s in (-1,1):
            lamp(P(s*w*.45,-d*.5-.88,2.39),.38)
            line(P(s*w*.47,-d*.5-1,.24),P(s*w*.47,-d*.5-1,3.14),.1,frame)
        box(P(0,-d*.5-.59,.39),(w+.13,1.64,.24),cedar,a)
        if stories>1:roof(*P(0,-d*.5,3.04),w+.65,3.25,.66,a,.97,True)
    roof(x,y,z+.35+h*stories,w+1.72,d+1.85,d*(.38 if temple else .28),a,.43 if temple else pick([.64,.98,.76]),fine,pick([tile,'344556','3f5261','2f4856','474451']),temple)


# Island bathymetry, weathered volcanic ridges and cliff faces
def radius(t):return 1+.052*sin(5*t)+.041*cos(7*t+.7)+.024*sin(12*t+1)+.015*cos(19*t)
def coord(t,r=1):return (107*cos(t)*radius(t)*r,72*sin(t)*radius(t)*r)
def radial(x,y):return hypot(x/107,y/72)/radius(atan2(y/72,x/107))
def shore(x,y):
    return max(abs(x)/42,abs(y+29)/26,(abs(x)/42)**2+(abs(y+29)/26)**2-.48)
def outlet(x,y):return min(abs(x+18+.06*(y+54))-6,abs(x-21-.13*(y+54))-3.2)
def land(x,y):
    v=1.05+max(0,y-3)*.312+max(0,abs(x)-58)*.088
    return v
def top(x,y):
    d=shore(x,y)
    z=land(x,y)
    if y<-33:d=min(d,1+outlet(x,y)*.19)
    if d<1.07:return min(z,(d-1)*23)
    a=sin(.35*x+.13*y)+.44*cos(.71*y-.4*x)+.31*cos(1.3*x+y)
    return z+min(1,max(0,(d-1.06)*2))*(.42*a+.19*sin(y*.13))
def cliff(x,y,z,w,d,H,main=False):
    g=Geo();n=324 if main else 53
    def ring(i,r,drop):
        t=T*i/n;u,v=coord(t,r)
        X,Y=x+w*u/107,y+d*v/72
        f=(sin(13*t)+.6*cos(29*t)+.35*sin(47*t))
        if drop==0:return (X,Y,top(X,Y) if main else z+.17*sin(11*t))
        return (X+w*(drop*.07+.036*f),Y+d*(drop*.16+.024*f),z-H*drop*(1+.12*f))
    levels=[(1,0),(.98,.135),(.88,.31),(.73,.48),(.54,.62),(.38,.78),(.23,.86),(.125,.95),(0,1.02)]
    for r,e in levels:
        row=[ring(i,r,e) for i in range(n)]
        if not e:
            if not main:
                for i in range(n):g.tri((x,y,z),row[i-1],row[i],1.5)
        else:
            for i in range(n):g.quad(prev[i-1],row[i-1],row[i],prev[i],U(.73,1.16))
        prev=row
    key='cliff'+str(len(meshes));mesh(g.save(key),'54515c',2)
    for i in range(720 if main else 56):
        t=U(0,T);v=rn()**1.6*.81;r=1-v**1.43
        u,b=coord(t,r);X=x+w*(u/107+v*.07);Y=y+d*(b/72+v*.16)
        Z=z-H*v
        if main and Y<-44 and outlet(X,Y)<2.6:continue
        s=w*U(.023,.098);h=H*U(.09,.32)
        rock((X,Y,Z-h*.54),s,s*.87,h,pick(['60505a','524556','615355','504356','6b5d5d','655358']))
        if v<.14:rock((X,Y,Z+h*.2),s,s*.96,h*.46,pick(['396453','6d7848','515644']))
    for i in range(130 if main else 10):
        t=U(0,T);u,b=coord(t,U(.6,1.22));s=w*U(.003,.024)
        rock((x+w*u/107,y+d*b/72,z-H*U(.38,1.14)),s,s*.82,s*U(.92,2.3),'55475b')
def terrain():
    g=Geo();nx=320;ny=108
    def point(u,v):
        x,y=coord(T*u,v)
        return x,y,top(x,y)
    g.grid(nx,ny,point,lambda i,j:U(.9,1.06))
    mesh(g.save('meadow'),'8d9a56',6)
    cliff(0,0,0,107,72,76,True)
    for i in range(820):
        t=U(0,T);x,y=coord(t,U(.94,1.015));z=top(x,y)
        if y<-43 and outlet(x,y)<2:continue
        s=U(.7,4.6)
        rock((x,y,z-s*.7),s*1.4,s,s*1.43,pick(['7a715a','5b6352','58734c']))
    for X,Y,h,w,d in [(-16,24,28,22,17),(47,19,18,15,13),(-67,6,14,15,15),(7,49,30,13,10)]:
        for i in range(65):
            t=i*T/65;v=U(.8,1.07);s=U(2,5)
            rock((X+cos(t)*v*w,Y+sin(t)*v*d,h*.54),s*1.42,s,h*U(.38,.57),'635963')
        for j in range(3):
            box((X,Y,h*(4+j*2)/10),(w*(1.74-.15*j),d*(1.8-.15*j),h*.41),'6a6059',.08,7)
            box((X,Y,h*(6+j*2)/10),(w*(1.77-.15*j),d*(1.83-.15*j),.56),'7b884e',.08,6)
    for y in [-4.2]:
        box((0,y,.15),(61,3,2.25),'787373',0,7)
        box((0,y-1.12,1.27),(61,.98,.2),'b49a7a')
    # Surface of the lake with two spillways cut through the rim.
    g=Geo()
    for j in range(-85,0):
        for i in range(-46,46):
            if shore(i+.5,j+.5)>1.13 and (j>-41 or outlet(i+.5,j+.5)>1.4):continue
            if radial(i+.5,j+.5)<1.004:g.quad((i,j,0),(i+1,j,0),(i+1,j+1,0),(i,j+1,0))
    mesh(g.save('water'),'488889',8)
    for pos,width in ((-17,12.9),(23,6.75)):
        def edge(x):
            lo,hi=-88,-40
            for k in range(16):
                y=(lo+hi)*.5
                if radial(x,y)>1:lo=y
                else:hi=y
            return hi
        def falls(u,v):
            x=pos+width*(u-.5)
            return (x+v*v*4,edge(x)+1.35-10*v-5*v*v+sin(u*51+v*2)*.19,-114*v*v+.075)
        g=Geo();g.grid(88,45,falls)
        mesh(g.save('falls'+str(pos)),'b5ebe3',9)
        for i in range(80):
            u=rn()
            P=[falls(u,j/21) for j in range(22)]
            path([(x,y-U(.1,.38),z+.065) for x,y,z in P],U(.018,.082),'efffff',9)
# Sakura trees carrying branching sprays of florets. Clusters have a perforated contour in the shader.
def cloud(p,s,c,style=10):
    obj('spray',p,(s,s*.91,s),c,U(0,T),style)
def shrub(x,y,z,s,green=None):
    green=green or pick(['587639','97a240','3d6d45','32644c','9f9345','597941'])
    for j in range(7):
        p=(x+U(-.63,.63)*s,y+U(-.62,.62)*s,z+U(.13,.68)*s)
        cloud(p,s*U(.44,.86),tint(green,U(.7,1.08)),11)
def cherry(x,y,z,s=1,detail=False):
    a=U(0,T);P=loc(x,y,z,a,s)
    C=pick(['ffa4b5','ffaeae','ffcbce','ff97ad','ffc0c1','f58aab','ffb9c2','ffcecf'])
    p=P(0,0,-.63);q=P(.21,0,1.6);v=P(-.29,.04,2.89)
    for i in range(5):
        r=i*T/5;line(P(.94*cos(r),.94*sin(r),.05),P(0,0,.95),.185*s,bark,k='taper')
    line(p,q,.41*s,bark,k='taper');line(q,v,.29*s,bark)
    for i in range(8):
        t=i*2.40;d=U(2,3.72) if i<6 else U(.3,2);h=U(3.7,5.28) if i<6 else U(5.5,6.67)
        A=q if i<2 else v;B=P(d*.48*cos(t),d*.48*sin(t),h-.94);D=P(d*cos(t),d*sin(t),h)
        line(A,B,.19*s,bark,k='taper');line(B,D,.115*s,bark,k='taper')
        for j in range(4 if detail else 2):
            f=t+U(-1.53,1.53);dr=U(.46,1.61);b=U(.28,1.09)
            Q=add(D,(s*dr*cos(f),s*dr*sin(f),s*b))
            line(D,Q,.065*s,bark,k='taper')
            for l in range(9 if detail else 5):
                u=U(0,T);r=s*rn()**.5*1.25
                pp=add(Q,(cos(u)*r,sin(u)*r,U(-.64,.75)*s))
                size=U(.47,.93) if detail else U(.84,1.33)
                cloud(pp,size*s,tint(C,U(.85,1.08)))
                if detail and l%2==0:
                    line(Q,pp,.026*s,bark,k='taper')
                    for m in range(6):
                        e=add(pp,(U(-.76,.76)*s,U(-.76,.76)*s,U(-.67,.59)*s))
                        cloud(e,U(.115,.33)*s,tint(C,U(.88,1.18)),12)
def fir(x,y,z,s):
    cyl((x,y,z+s*.393),s*.038,s*.877,bark,'taper')
    c=pick(['294f45','134440','2a604b','275442','355936'])
    for i in range(6):
        h=z+s*(.28+.117*i);r=s*(.198-.026*i)
        cyl((x,y,h),r*.88,s*.334,c,'cone')
        for j in range(5):
            t=j*T/5+i*2
            cloud((x+.66*r*cos(t),y+.66*r*sin(t),h-.09*s),r*.59,tint(c,U(.8,1.22)),11)
def torii(x,y,z,s,a=0):
    P=loc(x,y,z,a,s)
    for sign in (-1,1):
        def B(h):return P(sign*(3.7-.046*h),0,h)
        line(B(-.76),B(9.6),.47*s,red,k='smooth')
        line(B(-.34),B(1.86),.53*s,ink,k='smooth')
        for h in (1.9,7.61,8.67):cyl(B(h),.56*s,.14*s,gold,'smooth',4)
        for t in (-1,1):
            line(P(sign*3.7,2*t,-.5),P(sign*3.7,2*t,3.1),.22*s,red)
            line(P(sign*3.7,2*t,-.5),P(sign*3.7,2*t,.98),.24*s,ink)
        box(B(2.45),(.34*s,5.2*s,.41*s),red,a)
    box(P(0,0,7),(10.7*s,.49*s,.48*s),red,a)
    for h,r,c in [(8.89,.56,red),(9.34,.21,gold),(9.61,.47,ink)]:
        for i in range(-7,7):
            def H(k):return P(k,0,h+.79*(k/7)**4)
            line(H(i),H(i+1),s*.95,c,r*s,k='box')
    box(P(0,-.17,8.06),(1.26*s,.38*s,1.95*s),gold,a,4)
    box(P(0,-.39,8.06),(1.07*s,.12*s,1.77*s),ink,a)
    path([P(t/4,0,5.52+(t/13)**2) for t in range(-13,14)],.074*s,'edbd6e')
    for i in range(-3,4):
        h=5.49+(i/4)**2
        for k in range(3):box(P(i+(.09 if k%2 else 0),0,h-k*.208),(.16*s,.058*s,.26*s),cream,a)
def bridge(x,y,z,L,w,rise,a=0,street=False):
    P=loc(x,y,z,a)
    def F(t,v=0,h=0):return P(L*t,v,rise*(1-4*t*t)+h)
    n=int(L/.235)
    for i in range(n):
        t=(i+.5)/n-.5
        box(F(t,0,-.1),(.25,w,.21),tint('ae6944',U(.78,1.05)),a)
    for s in (-1,1):
        v=s*(w*.5-.1)
        for e,d,r,c in [(-.49,.54,.36,rust),(-.22,.56,.15,red),(.4,.13,.095,red),(.84,.14,.09,red),(1.12,.17,.12,ink)]:
            for i in range(32):line(F(i/32-.5,v,e),F((i+1)/32-.5,v,e),d,c,r,k='box')
        for i in range(57):
            t=i/56-.5
            cyl(F(t,v,.58),.058,1.15,red,'pole')
            if i%4==0:
                cyl(F(t,v,.64),.141,1.58,red)
                ball(F(t,v,1.44),(.165,.165,.21),gold,4)
                if i%12==0:
                    cyl(F(t,v,1.68),.07,.74,ink)
                    lamp(F(t,v,2.06),.38,'ff6a25')
        if street:
            for j in (-.39,-.32,.32,.39):
                line(F(j,v,-.21),P(j*L,v,-z-.75),.33,red)
    if street:
        for i,t in enumerate((-.42,-.35,-.21,-.16,.025,.15,.19,.37)):
            person(*F(t,(-.69 if i%3 else .69),.05),a+(-pi/2 if i%3 else pi/2),i,parasol=i in (0,2,4,7),walk=True)


def person(x,y,z,a,id,parasol=False,walk=False,fish=False):
    global motion
    before=motion
    if walk:motion=10+id
    sc=U(.93,1.09);P=loc(x,y,z,a,sc)
    coat=pick(['e88449','b33536','306664','354c76','b34b55','ae6a94','2e627d','686187','dc4c31']) if not fish else '23526a'
    sash=pick(['efb348','ffd38d','8c2d26','eac890']);skin='db905f'
    for sign in (-1,1):
        p=P(sign*.102,0,.65);q=P(sign*.111,.09*sign,.08)
        if walk:motion=30+id+(0 if sign<0 else 10)
        line(q,p,.097,ink)
        ball(q,(.095,.168,.081),cedar,0,'ball',a)
    if walk:motion=10+id
    cyl(P(0,0,.618),.276*sc,.85*sc,coat if not fish else '2c344e','taper')
    line(P(0,0,1.33),P(0,0,.82),.26*sc,coat,k='taper')
    cyl(P(0,0,.93),.221*sc,.15*sc,sash)
    for t in (-1,1):
        line(P(t*.165,-.14,1.386),P(-t*.04,-.219,1.07),.034,cream)
        A=P(t*.211,0,1.32);B=P(t*.337,-.14,1.063);C=P(t*.16,-.303,1.034)
        if parasol and t>0:C=P(.315,-.174,1.38)
        if fish:
            B=P(t*.29,-.19,1.145);C=P(t*.067,-.506,1.25-t*.092)
        line(A,B,.135,coat,k='round');line(B,C,.122,coat,k='round')
        if not fish:ball(add(B,(0,0,-.111)),(.12,.13,.214),coat)
        ball(C,(.073,.083,.084),skin)
    if not fish:
        box(P(0,.196,.936),(.338,.186,.181),sash,a)
        for i in range(5):
            u=i*T/5;ball(P(.046*cos(u),.296,.936+.046*sin(u)),(.038,.027,.038),cream,0,'bud')
    cyl(P(0,0,1.422),.085,.175,skin)
    ball(P(0,-.026,1.596),(.155,.15,.19),skin)
    ball(P(0,.016,1.67),(.17,.16,.166),'211b2a')
    ball(P(0,.129,1.79),(.104,.1,.103),'211b2a')
    for t in (-1,1):ball(P(t*.071,-.169,1.603),(.017,.014,.014),ink,0,'bud')
    if fish or (not parasol and id%3==1):
        cyl(P(0,0,1.852),.413,.276,'db9e4d','hat')
        for i in range(19):
            t=i*T/19;line(P(.406*cos(t),.406*sin(t),1.724),P(0,0,1.99),.008,'925d36')
        for s in (-1,1):line(P(.191*s,0,1.738),P(0,-.128,1.46),.012,'563025')
    if parasol:
        line(P(.315,-.174,1.19),P(.315,-.174,2.53),.022,cedar)
        g=pick(['cb352b','ffb554','ed6d65','dd3824'])
        cyl(P(.315,-.174,2.268),.881,.386,g,'hat')
        cyl(P(.315,-.174,2.445),.225,.125,ink,'hat')
        for i in range(22):
            t=i*T/22
            line(P(.315+.88*cos(t),-.174+.88*sin(t),2.075),P(.315,-.174,2.463),.009,cream)
    if fish:
        motion=51+before
        def rod(k):return P(.06-.152*k,-.44-4.71*k,1.18+4.4*k-2.56*k*k)
        for j in range(22):
            line(rod(j/22),rod((j+1)/22),.027-j*.00085,'49262a' if j%4 else gold)
        F=rod(1);E=(F[0]+.35,F[1]-.26,.053)
        line(F,E,.008,'f1d8bc')
        motion=71+before
        ball(E,(.062,.062,.094),'ff2516',4)
        for r in (.23,.46,.83):
            path([(E[0]+r*cos(T*i/24),E[1]+r*sin(T*i/24),.033) for i in range(25)],.009,'ffe6ba',4)
    motion=before
def boat(x,y,a,idx,sail=False):
    global motion
    motion=idx;P=loc(x,y,0,a);s=1.32 if sail else 1
    def B(u,v,t):
        return P(3.67*s*u,s*v*(.99-.76*abs(u)**2.8)*(.62+t*.453),-.17+t*(.78+.49*u**4))
    g=Geo()
    for side in (-1,1):
        g.grid(22,4,lambda u,v:B(u*2-1,side,v),lambda i,j:.69+j*.135)
        for h,c in [(.34,'351f28'),(.78,gold),(1,'4c2a28')]:
            path([B(j/12-1,side,h) for j in range(25)],.062 if h==1 else .033,c)
        for j in range(15):
            u=j/7-.999;line(B(u,side,.42),B(u,side,.99),.036,cedar)
        line(B(side,-1,1),B(side,1,1),.061,cedar)
        g.quad(B(side,-1,0),B(side,1,0),B(side,1,1),B(side,-1,1))
        path([P(side*j*.37,s*(1.02+j*.196),.033) for j in range(12)],.016,'f2e3bc',4)
    mesh(g.save('skiff'+str(idx)),'ac5931')
    for k in range(25):
        u=k/12.5-.96
        box(B(u,0,.49),(.307*s,1.68*s*(.94-.7*abs(u)**2.8),.087),tint('b27544',U(.7,1.07)),a)
    for j in [-.59,.46]:
        line(B(j,-1,.96),B(j,1,.96),.35,cedar,.084,k='box')
    for i in range(2):
        u=i*.58-.69;cyl(P(u,.28,.55),.26,.6,'9b6037')
        for h in (.37,.69):cyl(P(u,.28,h),.275,.042,ink)
    if sail:
        line(P(0,0,.24),P(0,0,7.27),.096,cedar)
        def S(u,v):return P((u-.5)*(4.44-v*1.61)+.31,-.12-.97*sin(u*pi)-.41*sin(v*pi),1.55+v*5.27+.22*u)
        g=Geo();g.grid(24,16,S,lambda i,j:.96 if j%2 else 1.05);mesh(g.save('sail'+str(idx)),'ffdfa0')
        for j in range(9):path([S(i/12,j/8) for i in range(13)],.033,cedar)
        for u in (.02,.34,.67,.98):path([S(u,j/8) for j in range(9)],.017,'bf8156')
        for v in (-1,1):line(P(0,0,7.26),B(v,0,.99),.021,cedar)
        person(*P(-2.6,-.1,.31),a,idx)
    else:
        person(*P(1.39,-.188,.322),a+.32,idx,fish=True)
        person(*P(-1.66,.18,.33),a-.56,idx)
        motion=61+idx
        line(P(-1.76,-.024,1.582),P(-3.3,-1.93,-.11),.046,cedar)
        line(P(-3.3,-1.93,-.11),P(-2.91,-1.421,.38),.126,cedar,.054)
    motion=idx
    cyl(P(-3.09*s,0,1.13),.048,1.54,cedar)
    lamp(P(-3.09*s,0,1.92),.276,'ff7a34')
    motion=0
def quay(x,y,L,w):
    for i in range(int(L/.32)+1):
        t=y-i*.32
        box((x,t,1.01),(w,.304,.24),tint('975e3e',U(.7,1.17)))
        if i%8==0:
            for s in [-1,1]:
                cyl((x+s*(w*.5-.12),t,.45),.157,2.13,cedar)
                for j in range(3):cyl((x+s*(w*.5-.12),t,1.17+.093*j),.177,.064,'b48a5a')
    for j in range(3):
        xx=x+U(-.7,.7);yy=y-U(1,L-2)
        cyl((xx,yy,1.59),.368,.875,'ad6d42')
        for h in (1.28,1.82):cyl((xx,yy,h),.38,.074,ink)
def populate():
    terrain()
    pagoda(-16,24,28.24,21,5,.08)
    pagoda(47,19,18.28,14,3,-.16)
    pagoda(-67,6,14.28,13,3,.09)
    house(7,49,30.35,14,9,2,.08,True,True)
    # Temple city. Vary the grid by district to preserve winding lanes.
    for j in range(13):
        y=-46+j*9.15
        for i in range(21):
            x=(i-10)*9.69+U(-.82,.82)
            if radial(x,y)>.9 or shore(x,y)<1.29 or (y<0 and abs(x)<50) or (y<6 and abs(x)<43):continue
            if any((abs(x-u)<w and abs(y-v)<d) for u,v,w,d in [(-16,24,25,20),(47,19,18,16),(-67,6,17,17),(7,49,16,12)]):continue
            if rn()<.255 or abs(x)>82 or y>53:
                if rn()<.58:cherry(x,y,land(x,y),U(.8,1.57))
                else:fir(x,y,land(x,y),U(7,18))
                continue
            house(x,y,land(x,y)-.46,U(6.25,8.58),U(5.2,7.32),pick([1,2,2,2,3]),U(-.21,.21))
    for j in range(9):
        x=(j-4)*8.6
        if j in (2,6):continue
        house(x,1.34,1.12,7.77,6.19,pick([1,1,2,2]),0,True,j==4)
    for s in (-1,1):
        for j in range(5):
            y=-10.1-j*8.42;x=s*(46 if j<4 else 42.6)
            if j==2:cherry(x,y,1,1.54,True);continue
            house(x,y,.85,7.39,5.8,1+j%2,-s*pi/2,True)
    for j in range(26):
        x=U(-32,32);person(x,U(-5.38,-3.2),1.34,U(-1.2,1.2),j,parasol=rn()<.2)
    for x,y,z,w,h in [(-16,24,28,20,15),(47,19,18,13,12),(-67,6,14,13,13),(7,49,30,11,9)]:
        for j in range(22):
            t=j*2.4;X=x+w*cos(t);Y=y+h*sin(t)
            if j%4:cherry(X,Y,z-U(1.6,5),U(.65,1.17))
            else:fir(X,Y,z-4,U(8,16))
    for i in range(460):
        x,y=coord(U(0,T),U(.79,1))
        if shore(x,y)<1.16 or (y<-40 and outlet(x,y)<3):continue
        z=top(x,y)
        if i%4==0:cherry(x,y,z,U(.64,1.41))
        elif i%4==1:shrub(x,y,z,U(1.6,4))
        else:fir(x,y,z,U(5,16))
    for i in range(920):
        x,y=coord(U(0,T),rn()**.5)
        if shore(x,y)<1.02 or (y<-38 and outlet(x,y)<.6):continue
        shrub(x,y,top(x,y)-.14,U(.45,2.17))
    for x,y,s in [(-17,-.7,1.26),(17,.7,1.41),(-32,-7,1.63),(35,-6,1.57),(-26,-17,1.62),(23,-17,1.47),(-33,-34,1.95),(37,-32,1.54),(-7,-54,1.75),(5,-56,1.75),(-30,-46,1.32),(30,-46,1.43)]:
        for i in range(14):
            r=U(1.2,3.7);rock((x+U(-3,3),y+U(-3,3),-.36),r,r,r*.61,'55575b')
        cherry(x,y,1,s,True)
        for i in range(9):shrub(x+U(-3,3),y+U(-3,3),1.04,U(.75,1.76))
    for side in (-1,1):
        for i in range(185):
            x=side*U(17,40);y=-18+U(-1,1)*((abs(x)-16)*.29+1.27)
            r=U(.5,2.35);rock((x,y,-.11),r,r,r*U(.63,1.14),'6a6457')
            if i%3==0:shrub(x,y,1.12,r*.82)
        box((side*29,-18,.5),(24,4,1.56),'7e7564',0,7)
        for i in range(5):
            j=side*(18.67+3.22*i)
            cyl((j,-19.6,2.42),.13,2.54,red);lamp((j,-19.6,3.93),.4)
    bridge(0,-18,1.31,34,4,3.11,0,True)
    torii(23.7,-32,0,1.31,.19)
    quay(-24,-4,9,3.2);quay(14,-4.5,7,2.8)
    person(-23.47,-12,1.14,-.26,0,fish=True)
    boat(-5.4,-34,-.22,1);boat(-22,-26,.44,2,True);boat(11.5,-10.7,.42,3);boat(17.1,-43,.44,4,True)
    for x,y,z,w,d,h,f in [(-139,-5,7,17,14,34,1),(126,9,-7,12,11,25,2),(141,40,23,9,8,19,0),(-96,66,22,13,11,33,2),(70,-91,-26,9,8,21,0),(-72,-82,-19,7,6,17,0),(177,130,32,21,18,45,1),(-191,147,-8,26,23,63,1)]:
        cliff(x,y,z,w,d,h)
        if f==1:pagoda(x,y,z+.14,12,3,.2,False)
        elif f:torii(x,y,z,1,.18)
        for i in range(12):
            t=U(0,T);X=x+cos(t)*w*.69;Y=y+sin(t)*d*.68
            if i%3==0:fir(X,Y,z,U(6,14))
            else:cherry(X,Y,z,U(.6,1.04))
    bridge(-114.5,-4,7.67,25,2.94,2.48,0)
    # Blossoms on the current and airborne. Motion wraps independently of the camera.
    for i in range(2900):
        x=U(-41,41);y=U(-54,-5)
        if shore(x,y)<1:obj('petal',(x,y,.035),(U(.034,.086),U(.023,.052),.05),pick(['ffc6ca','ff8ca3']),U(0,T),14)
    for i in range(4900):
        x=U(-47,47);y=U(-58,9);z=U(0,30);s=U(.017,.057)
        obj('petal',(x,y,z),(s,s*.66,s),pick(['ffb6c3','ff92ad','ffe2d5']),U(0,T),13)
    for i in range(20):
        x=U(-108,60);y=U(-39,31);z=U(26,46)
        for j in range(R.randint(3,6)):
            obj('leaf',(x+j*2.65,y+U(-3,3),z+U(-1.45,1.45)),(U(.51,.92),.32,.71),ink,j,15)
    # Cliffside temple quarter on corbelled decks.
    for x,y,z,w in [(-23,4.4,13.8,11),(-10.5,3.8,14.5,10.4),(-34,9,11,9),(2,8,10,9),(34,8,8.3,8.1)]:
        box((x,y,z-.26),(w+2.1,7.2,.47),cedar)
        for i in range(5):
            u=x+(i-2)*w/4
            line((u,y-2.8,.3),(u,y-2.8,z),.33,red)
            line((u,y-2.8,z-3.5),(u,y,z),.22,cedar)
        railing(loc(x,y-3.41,z),w+2,0,1,red,8,True)
        house(x,y+.7,z,w,4.25,1,0,True,True)
    # Steps, landing, gardens above the lower village.
    for i in range(32):
        box((-16,2.1+i*.32,9+i*.61),(3.2,.52,.73),'8d8175',0,7)
    for j in range(56):
        x=U(-40,26);y=U(4.1,8.2);h=U(5,14)
        if j%4==0:cherry(x,y,h,U(.64,.94))
        else:shrub(x,y,h,U(1.16,3.15))
    for j in range(720):
        a=U(-3.49,.36);x,y=coord(a,U(.964,1.026))
        if y<-43 and outlet(x,y)<1.6:continue
        z=top(x,y)
        s=U(.66,2.74)
        shrub(x,y,z-.1,s)
        if j%8==0:cherry(x,y,z-.48,U(.45,1.19))
    # Hanging gardens, roots and blooms on the lower rims.
    for j in range(486):
        a=U(-3.43,.28);x,y=coord(a,U(1.008,1.066))
        if y<-43 and outlet(x,y)<.86:continue
        z=top(x,y)-.39
        L=U(2.8,21.);v=U(.21,.87)
        c=pick(['34604d','667237','406648','99a33e','2a5545','618549'])
        last=x,y,z
        for i in range(10):
            u=i/9;t=u*L
            p=(x+sin(a*20+t*.5)*.48,y+.25*cos(t*.51),z-t)
            if i:line(last,p,.067,c)
            last=p
            r=(1-u*.78)*v*1.53
            for k in range(3):
                cloud(add(p,(U(-r,r)*.68,U(-r,r)*.65,U(-r,r))),r,tint(c,U(.88,1.21)),11)
            if j%6==0:cloud((p[0],p[1]-.37,p[2]),r*.68,'db709b',10)
    for j in range(290):
        a=U(-3.24,.2);x,y=coord(a,U(.95,1.027))
        if y<-43 and outlet(x,y)<1.81:continue
        z=U(-27,-4);s=U(1.51,4.24)
        rock((x,y,z),s*1.4,s,s*1.31,'4b4b54')
        shrub(x,y,z+s*.85,s*.84)
    # A walkway and a low balustrade at the foot of the main pagoda
    P=loc(-16,24,29.95,.08)
    for k in range(4):
        a=.08+k*pi/2
        F=loc(*P(8.53*sin(k*pi/2),-8.53*cos(k*pi/2)),a)
        for sign in (-1,1):
            railing(loc(*F(sign*5.2),a),6.65,0,.97,red,5,True)
        for i in range(6):
            box(F(0,-.42-i*.355,-.113-i*.263),(3.63,.46,.31),'bba489',a,7)
        for j in range(6):
            u=(j-2.5)*4.16
            shrub(*F(u,-2.71,-1.66),U(.61,1.32))
    for i in range(180):
        x=U(-36,9);y=U(5,10);z=U(9,21)
        if abs(x+17)<3 or (x>2 and z>15):continue
        shrub(x,max(y,8.6),z,U(.91,2.46))
    # Masses of tiny needles break up the silhouette of the cedars.
    state=R.getstate()
    for v in groups['cone'][:]:
        if v[8]<1.41 or v[12]>.26:continue
        for j in range(14):
            t=j*2.4;h=rn()*.85;r=v[0]*(.45+.39*rn())*(1.-h)
            cloud((v[9]+r*cos(t),v[10]+r*sin(t),v[11]+v[8]*(h-.43)),v[0]*(1-h)*.48,tint(v[12:15],U(.94,1.4)),11)
    R.setstate(state)
    # A handful of small festival banners detail the lit neighbourhood.
    for j in range(15):
        x=-29+j*4.1
        cyl((x,-5.25,3.27),.048,4.16,cedar)
        line((x,-5.25,5.24),(x+.84,-5.25,5.24),.036,gold)
        box((x+.445,-5.25,4.43),(.72,.054,1.54),pick(['ad3423','2c4759','cf6933']))
        for z in [3.79,4.96]:box((x+.445,-5.29,z),(.65,.04,.049),cream)
        for u in range(5):
            b=u*T/5
            ball((x+.445+.13*cos(b),-5.31,4.42+.13*sin(b)),(.089,.042,.09),cream,0,'bud')
    # A pendant bough of double cherries over the water.
    def bloom(p,r):
        x,y,z=p
        a=U(0,T)
        for i in range(5):
            u=a+T*i/5;X=x+r*.54*cos(u);Z=z+r*.54*sin(u)
            put('ball',(X,y,Z),(r*.55*cos(u),0,r*.55*sin(u)),(0,r*.164,0),(-r*.42*sin(u),0,r*.42*cos(u)),pick(['ffb6ba','ffcccb','ffe1d5','ffb3c2']),16)
        ball((x,y-.16*r,z),(r*.211,)*3,'e95674',16,'bud')
        for j in range(5):
            a=j*T/5;ball((x+r*.29*cos(a),y-.27*r,z+r*.29*sin(a)),(r*.069,)*3,'ffbc52',4,'bud')
    def bough(p,q,r,depth):
        line(p,q,r,bark,k='taper')
        if depth:
            for i in range(3):
                d=sub(q,p);t=U(-1.4,1.4);u=U(.54,.81)
                v=(d[0]*cos(t)-d[2]*sin(t),d[1]+U(-.52,.52),d[2]*cos(t)+d[0]*sin(t))
                bough(q,add(q,mul(v,u)),r*.58,depth-1)
        else:
            for i in range(9):
                w=add(q,(U(-.38,.38),U(-.34,.34),U(-.4,.33)))
                line(q,w,.011,'9e4550')
                bloom(w,U(.072,.14))
    bough((-25,-19,8.7),(-20,-20.8,10.2),.255,3)
if __name__=='__main__':
    start=time.time();populate()
    data={}
    for k,v in groups.items():
        data['v_'+k]=meshes[k];data['i_'+k]=np.asarray(v,dtype='f4')
    print('Instances',sum(map(len,groups.values())),'triangles',sum(len(v)*len(meshes[k])//3 for k,v in groups.items()),'time',time.time()-start)
    np.savez('city.npz',**data)
