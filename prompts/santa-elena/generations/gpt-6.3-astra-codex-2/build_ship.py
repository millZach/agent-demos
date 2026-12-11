"""Santa Elena. In Blender, run with ROOT set to the project containing assets/, sky.hdr.
Geometry is laid out in metres. The ship faces +X with Three.js Y up.
The small binary contains indexed Blender meshes grouped by material and pivot.
"""
import bpy,bmesh,glob,gzip,struct,json,random
from math import *
from pathlib import Path
from mathutils import Vector
import numpy as np
root=Path(globals().get('ROOT',bpy.path.abspath('//')))
rnd=random.Random(108)
R=rnd.random
V=Vector
def mix(a,b,f):return a+(b-a)*f
def sat(x):return min(1,max(0,x))
def ease(x):
    f=sat(x)
    return f*f*(3-2*f)
# Work in an isolated scene, leaving other open scenes alone.
name='Santa Elena'
if name not in bpy.data.scenes: bpy.data.scenes.new(name)
scene=bpy.context.window.scene=bpy.data.scenes[name]
for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
palette=dict(walnut='784129',tar='281b14',rail='482615',teak='bd8a56',planks='ab774e',mahogany='922e20',blue='152934',gold='cd863a',gilt='efd084',coal='110e0b',glass='ffaf56',iron='262429',cord='93714a',oak='ad652f',copper='78503d',bone='c4a885',skin='b97350',lip='904836',hair='2a1b15',brow='33221a',eye='b7a695',cloth='d5c4a6',belt='42271c',cuff='c5b693',hose='343338',sash='8d211b',boot='2f2018',coat='203a4b',lace='d7b892')
parts={}; offsets={};tag='stern'
def part(name,off=(0,0,0)):
    global tag
    tag=name;offsets[tag]=off
def bucket(m):
    return parts.setdefault((tag,m),[[],[],[],[]])
def patch(m,n,k,fn,flip=False):
    verts,uv,sh,faces=bucket(m);a=len(verts)
    for j in range(k+1):
        for i in range(n+1):
            p=fn(i/n,j/k)
            verts.append(p[:3]);uv.append(p[3:5] if len(p)>4 else (i/n,j/k));sh.append(p[5] if len(p)>5 else 1.)
            if i and j:
                q=a+j*(n+1)+i;f=(q-n-2,q-n-1,q,q-1)
                faces.append(f[::-1] if flip else f)
def box(m,x,y,z,w,h,d,yaw=0,tilt=0,tint=1.):
    # Duplicated face edges ensure crisp corners and continuous grain along each strake.
    verts,uv,sh,faces=bucket(m);c,s=cos(yaw),sin(yaw);ct,st=cos(tilt),sin(tilt)
    pts=[]
    for i in range(8):
        X=(i%2-.5)*w;Y=((i//2)%2-.5)*h;Z=(i//4-.5)*d
        X,Y=ct*X-st*Y,st*X+ct*Y
        pts.append((x+X*c+Z*s,y+Y,z+Z*c-X*s))
    for j,ids in enumerate([(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]):
        a=len(verts)
        for q in ids:
            X,Y,Z=pts[q];verts.append((X,Y,Z))
            uv.append(((Z if j>3 else X)*.315,(Z if j in (2,3) else Y)*.54))
            sh.append(tint)
        faces.append((a,a+1,a+2,a+3))
def path(m,pts,rad,n=7,tint=1.,caps=True):
    pts=[V(p) for p in pts];b=None;vs,uv,sh,fs=bucket(m);start=len(vs)
    for j,p in enumerate(pts):
        a=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
        if b is None:b=a.orthogonal().normalized()
        c=a.cross(b).normalized();b=c.cross(a).normalized()
        rr=rad[j] if isinstance(rad,(tuple,list)) else rad
        for i in range(n):
            u=i*tau/n
            vs.append(tuple(p+(b*cos(u)+c*sin(u))*rr));uv.append((j/len(pts),i/n));sh.append(tint)
            if j:
                q=start+j*n+i;l=start+j*n+(i+1)%n
                fs.append((q-n,l-n,l,q))
    if caps:
        fs.append(tuple(reversed(range(start,start+n))));fs.append(tuple(range(len(vs)-n,len(vs))))
def rod(m,a,b,r,n=7):path(m,[a,b],r,n)
def oval(m,x,y,z,w,h,d,n=10,k=7,tint=1.):
    def fn(u,v):
        a=u*tau;b=(v-.5)*3.139
        return (x+w*cos(a)*cos(b),y+h*sin(b),z+d*sin(a)*cos(b),u,v,tint)
    patch(m,n,k,fn,True)
def lathe(m,x,y,z,profile,n=16,fold=0):
    def fn(u,v):
        i=round(v*(len(profile)-1));p=profile[i];a=tau*u
        Y,r=p[:2];d=p[2] if len(p)>2 else r;cx=p[3] if len(p)>3 else 0
        w=1+fold*(.46*sin(a*11+v*3)+.34*sin(a*17-v*4)+.21*cos(a*7+3*sin(v*8)))
        light=.95
        if tag=='body' and m=='cloth':
            Y-=.047*ease((Y-.402)/.143)*abs(sin(a))**2
        if m in ('cloth','hose','sash','cuff'):
            stress=sin(v*pi)**.5
            ridge=.034*sin(a*6+v*23+2*cos(4*a))+.025*sin(v*36+4*sin(a*3-v*3))+.012*sin(v*74+3*cos(6*a))
            w+=ridge*stress
            Y+=stress*.008*sin(3*a+v*5)
            light=min(1.,.79+ridge*2.8+.54*(w-1))
        return (x+cx+w*r*cos(a),y+Y,z+w*d*sin(a),u,v,light)
    patch(m,n,len(profile)-1,fn,True)
def bead(m,x,y,z,h,r):
    lathe(m,x,y,z,[(h*a,r*b) for a,b in [(0,.94),(.08,1),(.12,.73),(.23,.91),(.32,.66),(.6,.46),(.79,.68),(.86,1),(1,1)]],8)
def spiral(p,m,r=.037):
    path(m,p,r,6)
def decorate(x,z,y,w,side):
    for t in [-1,1]:
        pts=[]
        for j in range(24):
            a=j/23*1.65*pi;b=(1-j/28)
            pts.append((x+t*w*(.58-.51*cos(a)*b),y+.32*w*sin(a)*b,z+side*.06))
        spiral(pts,'gold',.032)
    oval('gilt',x,y,z+.06*side,.071,.123,.044)
def width(x):
    return 5.43*(1-.342*max(0,-x/19)**3-.975*max(0,x/20.25)**3.52)
def sheer(x):return 1.4*max(0,-x/19)**2.4+.98*max(0,x/20)**3
def deck(x):return 4.2+sheer(x)
def beam(x,y):
    t=sat((y+4.17-.52*sheer(x))/8.35)
    return width(x)*(.047+.965*sqrt(max(.001,1-(1-t)**3.21))-.092*ease((t-.63)/.37))
def sheerline(x,h):return h+sheer(x)*(.57+.43*sat((h+3.35)/6))
def sidecurve(x,h):
    Y=sheerline(x,h)
    return x+(.25+.98*sat((h+2)/7))*max(0,x/20.3)**6-.82*sat((h+3)/9)*max(0,-x/19)**7,Y,beam(x,Y)
def hull(side):
    part('stern' if side<0 else 'bow')
    start,end=(-19.,1.5) if side<0 else (1.5,20.25)
    for s in (-1,1):
        # Planks on the curved hull. End grain converges to the rising stem.
        levels=[-4.13,-3.98,-3.79,-3.55,-3.27,-2.92,-2.6,-2.25,-1.91,-1.56,-1.23,-.87,-.51,-.14,.22,.57,.9,1.23,1.54,1.84,2.15,2.46,2.77,3.09,3.42,3.74,4.08,4.38,4.67,4.98,5.17]
        for j,(a,b) in enumerate(zip(levels,levels[1:])):
            m='copper' if a<-.85 else 'tar' if a<.22 else 'walnut' if a<1.53 else 'teak' if a<3.1 else 'blue' if a<3.74 else 'mahogany'
            val=.68+R()*.34
            def plank(u,v):
                x=mix(start,end,u);h=mix(a,b,v)
                f=(1-u if side>0 else u)**28
                x+=f*(1.24*sin(1.031*h+2*s)+.32*cos(3.26*h)+.176*cos(16.9*h))
                X,Y,Z=sidecurve(x,h);c=sin(pi*v)**.14
                return X,Y,s*(Z+.018*c),X/8+.218*j,.19+.033*v,val*(.44+.56*c)
            patch(m,47,3,plank,s<0)
        for h,rad,m in [(-.5,.092,'tar'),(.33,.145,'tar'),(.53,.044,'copper'),(1.37,.165,'rail'),(1.57,.061,'gold'),(3.09,.129,'rail'),(3.25,.072,'gold'),(3.68,.079,'gilt'),(4.1,.121,'rail'),(4.94,.069,'gold'),(5.18,.128,'oak')]:
            pts=[]
            for i in range(53):
                x=mix(start,end,i/52);X,Y,Z=sidecurve(x,h);pts.append((X,Y,s*(Z+.07)))
            path(m,pts,rad,9)
        for i in range(26):
            x=mix(start,end,(i+.32)/26);X,Y,Z=sidecurve(x,5.18)
            box('oak',X,Y-.5,s*(Z-.094),.115,1.23,.145)
            if x< -9.65:continue
            h=.4+.39*ease((x-11)/6)
            bead('rail',X,Y,s*Z,h,.072)
            if x<19.41:
                x2=x+(end-start)/26;X2,Y2,Z2=sidecurve(x2,5.18)
                rod('oak',(X,Y+h,s*Z),(X2,Y2+.4+.39*ease((x2-11)/6),s*Z2),.069)
        for i in range(9):
            x=-17.32+i*2.124 if side<0 else 2.69+i*1.91
            X,Y,Z=sidecurve(x,2.32)
            slope=(sidecurve(x+.12,2.32)[2]-sidecurve(x-.12,2.32)[2])/.24
            yaw=-atan(s*slope)
            def face(m,du,dv,off,w,h,d):
                box(m,X+du*cos(yaw)+off*s*sin(yaw),Y+dv,s*Z-du*sin(yaw)+off*s*cos(yaw),w,h,d,yaw)
            face('coal',0,0,.033,1.05,1.04,.084)
            for q in [-1,1]:
                face('rail',.534*q,0,.091,.074,1.05,.135)
                face('oak',0,.526*q,.077,1.154,.063,.112)
                face('mahogany',0,.485*q,.115,.985,.048,.062)
                face('iron',.31*q,.61,.26,.083,.07,.53)
            face('walnut',0,.57,.295,1.096,.084,.56)
            if x<15.6:decorate(X,s*(beam(x,Y+1.17)+.114),Y+1.16,.73,s)
        # Torn frames and broken strakes in clusters around the fault.
        for j in range(7):
            h0=R()*7.2-3.47
            for n in range(1+int(R()*3)):
                y=h0+n*.195
                z=beam(1.5,y)*s
                reach=.163+1.19*R()**1.6
                hy=(R()-.56)*1.17
                path('teak' if n==0 else 'walnut',[(1.5+side*.8,y,z*.96),(1.52,y+hy*.24,z*.97),(1.5-side*reach,y+hy,z*.93+R()*.34)],[.139,.087+.049*R(),.027],5)
        for j in range(3):
            x=1.5+side*(.34+j*.62)
            pts=[]
            for i in range(22):
                y=-3.95+i*.38
                if i>8 and j==0:x-=side*.094
                pts.append((x,y,s*(beam(x,y)-.27)+.28*sin(1.64*y+j)))
            path('oak',pts[:13+j*4],.18,8)
        for j in range(4):
            x=1.5+side*(.4+R()*1.1);y=4.33-.26*j;z=s*(3.88+R()*.7)
            path('cord',[(x-side*2.63*u,y-(1.74+j*1.27)*u-.4*sin(4*u),z+.34*sin(6*u+.75*j)) for u in np.linspace(0,1,15)],.038,5)
        for i in range(12):
            x=mix(start,end,(i+.23)/12)
            pts=[]
            for j in range(13):
                X,Y,Z=sidecurve(x,-4+j*.684);pts.append((X,Y,s*(Z-.16)))
            path('rail',pts,.152,6)
    for i in range(42):
        z=(i-20.5)*.251
        def board(u,v):
            x=mix(start,end,u);zz=z+(v-.5)*.249
            occl=1-.51*ease((abs(zz)-3.9)/1.2)-.42*exp(-((x+2.16)**2+zz**2)*1.72)
            rim=sat(sin(v*pi)*16)
            wear=(.88+.105*cos(i*9.8)+.076*sin(i*2.3+x*.91))*max(.15,occl)*(.42+.58*rim)
            return x,deck(x)-.007*(1-rim),min(beam(x,deck(x)),max(-beam(x,deck(x)),zz)),x/8+i*.26,(i+.041+v*.918)/16,wear
        patch('planks',42,3,board,True)
    for h in [-2.21,1.02,3.58]:
        patch('tar',28,3,lambda u,v:(mix(start,end,u),h,beam(mix(start,end,u),h)*(.94*(2*v-1)),2*u,v),True)
    for j in range(-3,4):box('oak',1.5+side*2.48,3.94,j*1.26,4.35+1.96*R(),.25,.24,0,.012*R())
    tip=start if side<0 else end
    patch('walnut',13,38,lambda u,v:(sidecurve(tip,mix(-4.139,5.17,v))[0],sheerline(tip,mix(-4.139,5.17,v)),(2*u-1)*sidecurve(tip,mix(-4.139,5.17,v))[2],u,v*3),side>0)
    path('tar',[(1.5,-4.08,0),(tip*.75,-4.08,0),(tip,-3.4,0)],.261)
def pane(x,y,z,w,h,a):
    c,s=cos(a),sin(a)
    def rect(m,u,v,d,W,H,l):
        box(m,x+c*u+s*d,y+v,z-s*u+c*d,W,H,l,a)
    rect('coal',0,0,0,w+.16,h+.17,.097);rect('glass',0,0,.061,w,h,.046)
    levels=bucket('glass')[2];levels[-24:]=[.365+.62*(.5+.5*sin(x*2.3+y*4.1+z*2.793)) if x<-10 else .43]*24
    if sin(x*1.64+z*2.08+y*3.13)>.25 and x<-10:
        for a in [-1,1]:
            w0=w*(.17+.31*(.5+.5*sin(z*2+x)))
            rect('tar',a*(w-w0)*.5,0,.089,w0,h,.04)
    for j in [-1,0,1]:
        rect('gold' if j else 'rail',w*.52*j,0,.116,.067 if j else .032,h+.13,.083)
        rect('gold' if j else 'rail',0,h*.51*j,.114,w+.11,.091 if j else .041,.074)
    for j in [-1,1]:
        rect('rail',.25*j*w,0,.105,.019,h,.055)
        rect('rail',0,.25*j*h,.102,w,.019,.055)
    rect('gilt',0,h*.5+.084,.1,w+.23,.043,.175)
def gallery():
    part('stern')
    # Gilded double quarter galleries. Rail tops sweep up toward the transom.
    def edge(x):return beam(x,7.4)+.19+.216*sat((-x-10)/7)
    for s in [-1,1]:
        def facade(u,v):
            x=mix(-19.67,-9.53,u)
            return (x,mix(deck(x)-.29,7.5,v),s*edge(x),x/5,v,.9)
        patch('mahogany',36,8,facade,s>0)
        for y,r,m in [(5.64,.16,'rail'),(5.88,.073,'gold'),(6.02,.058,'gilt'),(7.12,.1,'gold'),(7.42,.21,'rail'),(7.61,.069,'gilt'),(8.39,.071,'gold'),(8.54,.106,'oak')]:
            pts=[]
            for j in range(25):
                x=mix(-19.73,-9.53,j/24);pts.append((x,y+.66*max(0,-(x+14.6)/5.1)**2 if y>8 else y,s*(edge(x)+.086)))
            path(m,pts,r,9)
        for j in range(9):
            x=-19.05+j*.99;z=s*(edge(x)+.039)
            pane(x,6.586,z,.687,.886,(pi if s<0 else 0)-s*.174)
            for off in [-.441,.441]:bead('gold',x+off,5.99,z,1.142,.085)
        for i in range(32):
            x=-19.51+i*.318;h=.85+.66*max(0,-(x+14.6)/5.1)**2
            bead('gold' if i%3==0 else 'oak',x,7.59,s*(edge(x)+.067),h,.078)
        for j in range(9):
            x=-9.36+j*.303;y=7.245-j*.327;z=s*3.58
            box('oak',x,y,z,.364,.142,1.58)
            box('gold',x+.168,y-.02,z,.041,.066,1.6)
            for k in [-1,1]:
                bead('rail',x,y,z+k*.717,.84,.059)
                if j==0:
                    rod('oak',(x-.27,y+.98,z+k*.717),(x+2.7,y-2.047,z+k*.717),.075,10)
                    rod('rail',(x-.27,y-.17,z+k*.717),(x+2.7,y-3.12,z+k*.717),.122)
    patch('planks',25,12,lambda u,v:(mix(-19.59,-9.51,u),7.4,edge(mix(-19.59,-9.51,u))*(2*v-1),u*1.3,v*2.45),True)
    box('mahogany',-9.78,5.91,0,.42,3.02,9.11)
    for z in [-1.92,1.92]:pane(-9.49,5.94,z,1.11,1.21,pi/2)
    for z in [-2.73,-.98,.98,2.73]:bead('gold',-9.42,4.56,z,2.72,.093)
    for y in [4.78,7.19,7.38]:box('oak',-9.46,y,0,.33,.149,9.22)
    for j in range(-4,5):box('walnut',-9.463,5.74,j*.17,.184,2.45,.165)
    for y in [4.83,6.37,6.79]:box('iron',-9.344,y,0,.048,.094,1.58)
    oval('gilt',-9.25,5.62,-.49,.089,.081,.079)
    for j in range(-9,10):bead('oak',-9.503,7.452,j*.275,.973,.079)
    box('oak',-9.52,8.49,0,.226,.172,5.32)
    # Transom light wells and sunburst carving.
    box('blue',-19.64,6.91,0,.39,3.77,7.64)
    for j in range(-4,5):
        pane(-19.88,6.59,j*.817,.585,.885,-pi/2)
        if abs(j)<=3:pane(-19.88,5.08,j*.853,.565,.66,-pi/2)
    for y in [4.55,5.61,5.86,7.19,7.46,8.19,8.64]:
        path('gold',[(-19.99,y+.18*(j/16)**2,.24*j) for j in range(-16,17)],.081,8)
    for j in range(-4,5):
        for s in [-1,1]:
            pts=[]
            for i in range(29):
                a=i/28*tau;q=.39*(1-i/33);pts.append((-20.054,7.86+q*sin(a),j*.816+s*(.32-q*cos(a))))
            path('gilt',pts,.031,6)
    oval('blue',-19.836,8.73,0,.275,1.363,1.514,24,16)
    for j in range(38):
        a=tau*j/38;r=1.3 if j%2==0 else .91
        rod('gold',(-20.125,8.76+.455*sin(a),.455*cos(a)),(-20.085,8.76+r*sin(a),r*cos(a)),[.073,.006])
    oval('gilt',-20.201,8.76,0,.154,.464,.464,22,13)
    rod('rail',(-18.41,7.33,0),(-20.22,14.53,0),[.152,.061],14)
    for s in [-1,1]:
        for x in [-18.95,-10.15]:rod('gold',(x,7.38,s*beam(x,7.4)),(x,9.075,s*beam(x,7.4)),.06)
    box('oak',-11.81,7.95,0,.42,1.29,.38)
    rod('gold',(-12.,8.44,0),(-11.04,8.44,0),.165)
def fore():
    part('bow')
    path('rail',[(18.83,-3.68,0),(20.3,.1,0),(21.57,5.44,0),(23.6,7.27,0)],[.39,.32,.218,.109],14)
    rod('oak',(13,4.17,0),(30.33,10.5,0),[.27,.093],16)
    for j in range(19):
        x=18.6+j*.611;y=4.17+(x-13)*.365
        rod('tar',(x,y,0),(x+.128,y+.047,0),.242-j*.0077,12)
    for s in [-1,1]:
        for j in range(5):
            pts=[]
            for k in range(23):
                u=k/22
                pts.append((15.1+8.2*u,3.44+j*.409-.42*sin(u*pi)+u**2.8*3.1,s*(.18+2.96*(1-u)**1.7)))
            path('gold' if j%2 else 'rail',pts,.084,8)
        for i in range(11):
            x=20.9+i*.235;y=4.47+i*.245;z=s*(.24+.084*sin(i*.36))
            path('gilt',[(x,y,z),(x-.5,y+.49,z*1.25),(x-.83,y+.94,z*1.44)],[.13,.094,.013])
        path('gold',[(23.14,6.61,.14*s),(23.64,7.11,.21*s),(23.86,7.61,.19*s),(24.4,7.52,.19*s)],[.214,.161,.18,.021],11)
        rod('cord',(18.,4.7,1.48*s),(29.01,10.072,0),.047)
    rod('tar',(20.51,.48,0),(28.17,9.77,0),.074)
def furnishings():
    for x in [-4.64,4.25]:
        part('bow' if x>0 else 'stern')
        y=deck(x)+.13
        box('coal',x,y,-.24,3.91,.24,2.44)
        for i in range(-10,11):box('oak',x+i*.184,y+.126,-.24,.068,.083,2.49)
        for i in range(-7,8):box('oak',x,y+.126,-.24+i*.166,3.89,.083,.065)
        for s in [-1,1]:
            box('teak',x,y+.132,-.24+s*1.34,4.06,.139,.18)
            box('teak',x+s*1.98,y+.132,-.24,.15,.143,2.78)
    for x,z in [(-6.29,-3.75),(-5.92,-2.9),(-5.25,-3.5),(-6.5,3.87),(-14.58,-2.7),(-15.75,-2.45),(5.56,-3.83),(6.44,-3.37),(7.84,3.48),(13.,2.11)]:
        part('stern' if x<0 else 'bow')
        y=7.4 if x< -10 else deck(x)
        lathe('walnut',x,y,z,[(0,.344),(.27,.399),(.52,.421),(.76,.41),(1,.353),(1.01,.008)],24)
        for j in range(20):
            a=tau*j/20
            path('rail',[(x+sin(a)*r,y+h,z+cos(a)*r) for h,r in [(0,.344),(.27,.4),(.52,.421),(.76,.41),(1,.353)]],.008,4)
        for dy,r in [(.044,.367),(.236,.41),(.717,.428),(.914,.384)]:rod('iron',(x,y+dy,z),(x,y+dy+.054,z),r,24)
    for j in range(10):
        x=-7+j*2.3;z=(-1 if j%2 else 1)*(beam(x,deck(x))-.914)
        part('stern' if x<1.5 else 'bow')
        y=deck(x)
        path('cord',[(x+(.177+.00099*i)*cos(.14*i),y+.055+.019*sin(i*.016),z+(.177+.00099*i)*sin(.14*i)) for i in range(300)],.023,5)
    # Ship's boat, with clinker planks, internal frames and oars on chocks.
    for s in (-1,1):
        for i in range(9):
            a=i/9
            def dinghy(u,v):
                x=-1.25+4*(u-.5);k=(u-.5)*2;l=a+v*.108
                return x,4.72+1.04*l+.43*k*k,-1.63+s*(1-k**2)*(.12+.88*sqrt(l)),u,.21+v*.039,.76+v*.24
            part('stern');patch('gold' if i==8 else 'walnut',24,2,dinghy,s<0)
        path('rail',[(-1.25+2*k,5.79+.43*k*k,-1.63+s*(1-k*k)) for k in np.linspace(-1,1,27)],.068)
    for dx in [-1.18,-.54,.25,1.05]:
        box('oak',-1.25+dx,5.61,-1.63,.23,.08,1.78*(1-(dx/2)**2))
        box('tar',-1.25+dx,4.594,-1.63,.143,.39,1.52)
    for x in [-3.04,-2.83]:rod('planks',(x,5.67,-1.86),(x+3.7,6.036,-1.38),.048)

def crew():
    # Head dimensions in the original Blender Studio sheet, converted to local metres.
    with bpy.data.libraries.load(str(next(root.glob('assets/*/*.blend')))) as (a,b):
        b.objects=['GEO-head_animation_realistic']
    head=b.objects[0]
    scene.collection.objects.link(head)
    if head.modifiers: head.modifiers[0].levels=1
    bpy.context.view_layer.update()
    dep=bpy.context.evaluated_depsgraph_get()
    evaluated=head.evaluated_get(dep)
    me=evaluated.to_mesh()
    part('head',(0,1.592,0))
    skin,tex,shade,faces=bucket('skin')
    for v in me.vertices:
        x,y,z=v.co
        X=-.939*y-.031;Y=(z-.293)*.937;Z=.958*x
        if Y<-.127:X*=.87;Z*=.82
        orbit=exp(-((Y-.015)/.014)**2-((abs(Z)-.033)/.021)**2)
        jaw=exp(-((Y+.093)/.049)**2)
        brow=exp(-((Y-.037)/.012)**2-((abs(Z)-.035)/.022)**2)
        X+=.0036*brow-.004*orbit
        Z*=1+.085*jaw
        skin.append((X,Y,Z));tex.append((x+1,z+.5))
        shade.append(.99-.36*orbit-.17*jaw-.13*exp(-((Y+.036)/.011)**2)-.29*ease((Y-.046)/.045))
    for p in me.polygons:
        if min(skin[i][1] for i in p.vertices)>-.161:faces.append(tuple(p.vertices))
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(head,do_unlink=True)
    for s in [-1,1]:
        oval('eye',.079,.013,.0344*s,.0103,.0044,.012,15,10)
        oval('brow',.0894,.0131,s*.032,.0014,.004,.0045,12,8)
        path('brow',[(.103,.028,s*.014),(.103,.031,s*.03),(.095,.031,s*.047),(.087,.027,s*.06)],[.0021,.0038,.0031,.0012])
        path('lip',[(.111,-.058,0),(.109,-.059,s*.013),(.101,-.062,s*.024)],[.0038,.0032,.001])
        path('brow',[(.112,-.058,0),(.11,-.058,s*.013),(.102,-.062,s*.024)],[.0031,.0027,.0008])
        oval('brow',.113,-.031,s*.012,.0019,.0019,.0049)
    # Windblown locks behind the ear and at the nape.
    for i in range(111):
        a=mix(.97,5.31,i/110);z=.077*sin(a);x=.086*cos(a)-.026
        length=.045+.144*R()
        path('hair',[(x*.82,.095,z*.79),(x,.047,z),(x-.019,-.006,z*1.11),(x-.026+R()*.014,-length*.47,z*1.16),(x-.04-.05*R(),-length*.8,z*1.1+R()*.028-.015)],[.008,.012,.008,.006,.0007],6,tint=.41+.74*R())
    oval('hair',-.033,.081,0,.112,.068,.083,24,16)
    for j in range(80):
        z=R()*.14-.07;Y=.081+.027*R()-.028*(z/.07)**2
        path('hair',[(.083,Y,z),(.028,.156-.041*(z/.07)**2,z-.023),(-.062,.139-.037*(z/.07)**2,z),(-.112,.063,z+.012)],[.0041,.005,.006,.002],5,tint=.52+.47*R())
    def brim(u,v):
        t=u*tau;q=.5+.5*cos(3*t+.12);r=.107+(.122-.065*q)*v
        return -.014+cos(t)*r,.061+v*v*(.102*q+.012),sin(t)*r,u,v
    part('hat',(0,1.592,0))
    patch('belt',60,11,brim)
    path('gold',[brim(i/72,1)[:3] for i in range(73)],.0056)
    lathe('belt',-.014,0,0,[(.052,.115,.103),(.135,.116,.104),(.17,.097,.092),(.174,.002,.002)],36,.018)
    part('scarf',(2,1.592,0))
    lathe('sash',-.009,0,0,[(.043,.112,.087),(.051,.119,.095),(.065,.116,.097),(.072,.121,.098),(.09,.117,.096),(.116,.107,.088),(.135,.079,.067),(.145,.003,.001)],36,.039)
    for i in [-1,1]:
        path('sash',[(-.113,.066,0),(-.174,.023,.044*i),(-.23,-.012,.01*i),(-.298,-.04,.059*i)],[.034,.024,.022,.013],5)
    part('beard',(0,1.592,0))
    for s in [-1,1]:
        for j in range(46):
            a=j/45
            x=.099-.098*a**1.35;z=s*(.061*sin(a*1.571))
            y=-.085+.074*a*a
            path('hair',[(x,y,z),(x+.006,y-.023,z*1.05),(x-.01,y-.034-R()*.016,z*.94)],[.008,.006,.0007],5,tint=.56+.4*R())
    part('moustache',(0,1.592,0))
    for s in [-1,1]:
        path('hair',[(.114,-.044,0),(.111,-.05,.014*s),(.102,-.058,.028*s),(.093,-.072,.039*s)],[.003,.0051,.0041,.001])
    # Puffed linen, gathered sleeves, breeches, boots, belts and cravats.
    part('body',(0,.891,0))
    lathe('cloth',0,0,0,[(-.039,.126,.174),(0,.14,.179),(.059,.126,.157),(.109,.127,.162),(.136,.156,.183),(.172,.138,.164),(.195,.144,.155),(.259,.128,.172),(.324,.129,.192),(.405,.151,.221,.012),(.471,.127,.224),(.492,.108,.192),(.53,.099,.128),(.548,.081,.083)],42,.085)
    lathe('skin',0,0,0,[(.499,.087),(.543,.068),(.662,.067)],20)
    lathe('sash',0,0,0,[(.015,.149,.18),(.062,.143,.176),(.078,.157,.181),(.091,.138,.169),(.106,.15,.178)],32,.035)
    lathe('belt',0,0,0,[(.024,.153,.186),(.068,.151,.188)],24)
    box('gold',.159,.047,.032,.014,.061,.077)
    box('belt',.168,.047,.032,.008,.034,.052)
    oval('hose',0,-.035,0,.139,.108,.188,22,12)
    for s in [-1,1]:
        path('cuff',[(0,.54,.087*s),(.085,.528,.084*s),(.14,.458,.048*s),(.142,.382,0)],[.027,.033,.023,.002],7)
        path('sash',[(.055,.525,s*.103),(.009,.555,s*.098),(-.101,.55,.048*s),(-.124,.478,.024*s)],[.013,.021,.029,.016])
    for i in range(5):oval('bone',.149,.17+i*.046,.012,.009,.008,.008,8,5)
    part('vest',(2,.891,0))
    for s in [-1,1]:
        def vest(u,v):
            a=(.27+.23*v+u*(2.957-.23*v))*s
            w=1+.027*cos(27*u+3*v)
            return w*cos(a)*(.145+.026*cos(v*7.3)+.012*ease((v-.56)/.19)),.074+v*.422-.041*abs(sin(a))**2*v**6,sin(a)*w*(.175+.043*v+.019*cos(6*v)),u,v
        patch('coat',26,11,vest,s>0)
        path('gold',[vest(0,i*.1)[:3] for i in range(11)],.006)
        for j in range(7):oval('gold',*vest(.029,j*.117+.104)[:3],.011,.011,.011,8,5)
    for name,material,profile,origin in [
        ('upper','cloth',[(-.068,.02),(-.049,.072),(.02,.088),(.052,.081),(.14,.083),(.191,.073),(.204,.089),(.242,.081),(.253,.091),(.268,.074),(.295,.086),(.315,.075),(.369,.058),(.38,.017)],(0,1.336,.22)),
        ('lower','skin',[(-.04,.021),(0,.057),(.068,.063),(.112,.057),(.224,.04),(.286,.033),(.328,.034),(.368,.02)],(0,.986,.22)),
        ('thigh','hose',[(-.06,.06),(.012,.107),(.108,.105),(.23,.091),(.314,.074),(.328,.079),(.36,.072),(.386,.084),(.42,.068),(.466,.033)],(0,.86,.115)),
        ('calf','boot',[(-.068,.051),(.01,.066),(.028,.08),(.07,.082),(.082,.069),(.18,.066),(.25,.058),(.32,.046),(.36,.055),(.392,.052),(.43,.062)],(0,.456,.115))]:
        part(name,origin)
        if name=='lower':
            # Rotate a section of the anatomical base mesh into the elbow-wrist frame.
            with bpy.data.libraries.load(str(next(root.glob('assets/*/*.blend')))) as (a,b):
                b.objects=['GEO-body_male_realistic']
            source=b.objects[0];scene.collection.objects.link(source)
            if source.modifiers: source.modifiers[0].levels=min(2,source.modifiers[0].total_levels)
            bpy.context.view_layer.update()
            ref=source.evaluated_get(bpy.context.evaluated_depsgraph_get())
            arm=ref.to_mesh()
            vs,uv,sh,fs=bucket('skin')
            origin=V((.284,.01,1.112)); up=V((.368,-.058,.886))-origin
            length=up.length;up.normalize()
            left=up.cross(V((0,1,0))).normalized(); front=left.cross(up)
            ids={}
            for v in arm.vertices:
                offset=v.co-origin; x=offset.dot(left);z=offset.dot(front);u=offset.dot(up)/length
                if -.128<u<1.111 and x*x+z*z<.074**2:
                    ids[v.index]=len(vs)
                    vs.append((x*1.21,.325*u,z*1.21))
                    uv.append((x*5,u));sh.append(.91+.09*sin(u*pi)-.18*ease((.22-u)/.21))
            for face in arm.polygons:
                if all(i in ids for i in face.vertices):fs.append(tuple(ids[i] for i in face.vertices))
            ref.to_mesh_clear();bpy.data.objects.remove(source,do_unlink=True)
            oval('skin',0,.013,0,.048,.052,.047,20,12)
            oval('skin',0,.335,0,.035,.042,.03,20,12)
            path('belt',[(.04*cos(i*tau/30),.288+.004*sin(i*tau/30),.034*sin(i*tau/30)) for i in range(31)],.0057,6)
        else:lathe(material,0,0,0,profile,36,.13 if name=='upper' else .06)
        if name=='upper':
            lathe('cuff',0,0,0,[(.263,.091),(.289,.094),(.298,.089),(.311,.092),(.332,.087),(.339,.081)],24,.047)
        if name=='calf':
            lathe('belt',0,0,0,[(.088,.073),(.126,.071),(.132,.07)],20)
    part('foot',(0,.099,.112))
    lathe('boot',0,0,0,[(-.083,.158,.064,.068),(-.049,.161,.068,.068),(-.006,.136,.062,.06),(.018,.096,.064,.023),(.076,.063,.057,0)],26,.022)
    lathe('coal',0,0,0,[(-.098,.158,.065,.068),(-.079,.162,.069,.068)],26)
    part('grip',(.1,.633,.22))
    oval('skin',0,.034,.016,.052,.028,.039,15,8)
    for j in range(4):
        u=(j-1.5)*.021
        path('skin',[(u,.038,.034),(u,.045,-.013),(u,.019,-.041),(u,-.021,-.037),(u,-.035,-.012)],[.013,.012,.012,.011,.008],8)
    path('skin',[(-.031,.035,.022),(-.04,-.006,.046),(-.025,-.039,.026),(.008,-.041,.012)],[.018,.017,.014,.011],9)
def helm():
    # Turned spokes, a laminated wooden rim and small brass pins.
    part('wheel',(-11.38,8.44,0))
    for x in (-.142,.142):
        for rad,r,m in [(.841,.068,'walnut'),(.883,.035,'oak'),(.789,.016,'gold'),(.911,.013,'gold')]:
            path(m,[(x,rad*cos(i*tau/98),rad*sin(i*tau/98)) for i in range(99)],r,11)
        rod('oak',(x-.092,0,0),(x+.092,0,0),.201,32)
        for k in range(10):
            a=tau*k/10
            def spoke(r):
                return x,r*cos(a),r*sin(a)
            profile=[(.16,.065),(.24,.061),(.265,.044),(.28,.055),(.301,.04),(.505,.033),(.613,.061),(.697,.058),(.75,.038),(.92,.038),(.962,.035),(1.037,.049),(1.093,.039),(1.124,.015)]
            path('teak',[spoke(h) for h,r in profile],[r for h,r in profile],12,tint=.74+.21*R())
            for r in (.206,.32,.705,.752,.937):
                rod('gold',spoke(r),spoke(r+.017),.066 if r in (.206,.705) else .046,12)
            oval('gilt',x+.063*(1 if x>0 else -1),.843*cos(a),.843*sin(a),.014,.02,.02)
            if x<0:rod('walnut',(-.161,.256*cos(a),.256*sin(a)),(.161,.256*cos(a),.256*sin(a)),.048)
    rod('gold',(-.244,0,0),(.244,0,0),.125,24)
    for i in range(21):
        a=i/20
        path('cord',[(-.116+.232*a,.307*sin(j*tau/24),.307*cos(j*tau/24)) for j in range(25)],.008,5)
def rig():
    palette.update(hemp='493d2f',canvas='dbceb7',spar='af926c',twine='997455')
    for k,(x,y,H,W,yaw) in enumerate([(-13.9,7.4,16.8,10.4,-.696),(-2.16,deck(-2),26.2,17.5,-.69),(10.68,deck(10),22.,14.1,-.65)]):
        name='mast'+str(k)
        part(name,(x,y,0))
        # Banded and spliced spars with cheeks and two fighting tops.
        def timber(u,v):
            h=v*(H+1.16);r=.337-.237*v
            return r*sin(tau*u),h,r*cos(tau*u),h*.18+.216*k,u*.383,.83+.12*sin(u*62.83)**2
        patch('spar',40,24,timber)
        for j in np.arange(0,H,1.45):
            r=.36-j/H*.226
            rod('iron',(0,j,0),(0,j+.113,0),r,20)
            if j<.01:
                rod('tar',(0,j,0),(0,j+.22,0),r+.088,20)
                for i in range(12):
                    a=i*tau/12
                    rod('iron',(.394*sin(a),.19,.394*cos(a)),(.394*sin(a),.248,.394*cos(a)),.027)
        for v in (.54,.84):
            h=H*v;r=.79 if v>.8 else 1.37
            rod('tar',(0,h-.47,0),(0,h,0),[.24,r],16)
            rod('oak',(0,h,0),(0,h+.124,0),r,16)
            for j in range(12):
                a=j*tau/12
                rod('rail',(r*sin(a),h,r*cos(a)),(r*sin(a),h+.57,r*cos(a)),.029)
            path('hemp',[(r*sin(a),h+.57,r*cos(a)) for a in np.linspace(0,tau,25)],.045)
        for s in (-1,1):
            for i in range(7):
                dx=-2.62+i*.56;z=s*(width(x)*.95)
                A=V((dx,.36,z));B=V((dx*.13,H*.54,.58*s))
                rod('hemp',A,B,[.044,.029],6)
                for h in (.34,.78):
                    oval('rail',dx,h,z,.125,.155,.112)
                    for j in (-1,1):rod('twine',(dx+j*.079,h-.12,z+s*.07),(dx+j*.079,h+.12,z+s*.07),.02,5)
                if i<6:
                    for j in range(2,32):
                        p=A.lerp(B,j/32)
                        rod('hemp',p,p+V((.56*(1-.87*j/32),0,0)),.019,4)
            for i in range(4):rod('hemp',(-1.36+i*.54,H*.54,s),(0,H*.94,s*.19),.029,5)
            for i in range(3):rod('hemp',(-4.54+i,0,s*(width(x)-.51)),(0,H*(.79+i*.087),0),.035,5)
        if k==2:
            for i in range(3):rod('hemp',(0,H*(.73+.133*i),0),(14+i*2.24,4.02+i*.84,0),.043)
        else:
            for i in range(2):path('hemp',[(0,H*(.83+.15*i),0),(6,H*(.706+.11*i),0),(12,H*(.72+.1*i),0)],.034,5)
        for j in range(3):
            w=W*[1,.825,.552][j];h=H*[.344,.255,.174][j];top=H*[.526,.807,.999][j]
            angle=yaw+j*.052
            def frame(X,Y,Z):
                return .366+cos(angle)*X+sin(angle)*Z,Y+top,cos(angle)*Z-sin(angle)*X
            part(name,(x,y,0))
            rod('rail',frame(0,0,-w*.564),frame(0,0,w*.564),[.139-j*.024,.126-j*.025],10)
            for s in (-1,1):
                A=frame(0,0,w*.54*s);B=frame(.27,-h*.962,w*.435*s)
                rod('hemp',A,frame(0,min(H*.114,H-top+1.14),0),.036)
                rod('hemp',A,B,.032)
                rod('hemp',B,(-2,.85,s*(width(x)-1)),.038)
                oval('rail',*A,.094,.204,.104)
                oval('hemp',*B,.089,.157,.094)
            for i in range(-8,9):
                rod('twine',frame(-.081,.11,i*w/16),frame(.081,-.119,i*w/16),.032)
            if j==2 and k!=1:
                for a in range(36):oval('canvas',*frame(0,-.083,(a-17.5)*w/35),.162+.063*R(),.13+.12*R(),w/28)
                continue
            # Keep the quad grid and bolt UVs for deterministic wind deformation in Three.js.
            part('sail'+str(k)+str(j),(x+.366,y+top,0))
            n,m=84,40
            def panel(u,v):
                q=2*u-1
                return h*(.093*v+.239*sin(v*pi))*(1-.55*q*q),-h*v+h*.097*(1-q*q)*v**4,w*(u-.5)*(1-.146*v+.062*sin(v*pi)),u,1-v
            patch('canvas',n,m,panel)
            faces=bucket('canvas')[-1]
            holes=[(56,24,4),(63,20,1.42),(23,34,2.6),(38,32,3.3),(59,17,.75),(44,27,.97)]
            ripped=j==0 and k==2
            cuts=[int(1.67+R()**3*10+3*sin(i*.43)+max(0,10-abs(i-57))) if ripped else (int(R()**3*5) if R()<.16 else 0) for i in range(n)]
            keep=[]
            for ix,f in enumerate(faces):
                u=ix%n;v=ix//n
                if v>=m-cuts[u]:continue
                if ripped and any((u-a)**2*.69+(v-b)**2<r*r*(.66+R()*.84) for a,b,r in holes):continue
                keep.append(f)
            faces[:]=keep
def appurtenances():
    palette.update(candle='fff0b9',fin='4f6265',fish='829193',slate='69747b',belly='ddd8c3',onyx='080a0d',glassrim='ddae72')
    part('lamp',(0,6.5,9.7))
    lathe('candle',0,0,0,[(-.172,.106),(-.152,.126),(.148,.148),(.171,.122)],8)
    for s in (-1,1):
        lathe('copper',0,0,0,[(.152*s,.128),(.163*s,.171),(.188*s,.173),(.193*s,.132),(.245*s,.071),(.259*s,.026)],8)
        rod('glassrim',(0,.169*s,0),(0,.176*s,0),.174,8)
    for i in range(8):
        a=i*tau/8
        rod('iron',(.126*cos(a),-.177,.126*sin(a)),(.154*cos(a),.179,.154*sin(a)),.011,6)
    path('gold',[(.058*cos(a),.287+.066*sin(a),0) for a in np.linspace(0,tau,19)],.012,6)
    for big in (False,True):
        part('shark' if big else 'shoal',(0,-7 if big else -10,0))
        station=[(-.79,.017,.031,.028),(-.71,.037,.043,.024),(-.59,.047,.049,.02),(-.42,.065,.075,.017),(-.23,.094,.105,.009),(-.06,.116,.132,.002),(.2,.151,.168,0),(.34,.158,.176,0),(.48,.147,.169,-.003),(.61,.132,.151,-.007),(.77,.096,.114,-.017),(.856,.079,.082,-.024),(.95,.051,.041,-.032),(1,.004,.004,-.036)]
        if not big:station=[(-.76,.013,.022,0),(-.58,.022,.044,0),(-.42,.046,.081,0),(-.14,.087,.159,.017),(.19,.107,.195,.03),(.42,.095,.164,.037),(.71,.065,.111,.039),(.85,.044,.066,.013),(1,.005,.004,.0)]
        def bodyline(u,v):
            x,w,r,y=station[round(u*(len(station)-1))]
            a=-.29+tau*v
            return x,y+r*sin(a),w*cos(a),u,v,.76+.21*cos(v*4*pi)+.027*cos(73*u+12*v)
        for top in (0,1):
            def section(u,v):
                a=.573*v if top else .573+.427*v
                return bodyline(u,a)
            patch(('slate' if big else 'fish') if top else 'belly',len(station)-1,24,section,True)
        def fin(rows):
            # Leading and trailing edges in each cross-section of the fin.
            def shape(u,v):
                a,b,r=rows[round(v*(len(rows)-1))]
                t=u*tau
                p=V(a).lerp(V(b),.5+.5*cos(t))
                p[2 if a[2]==0 else 1]+=r*sin(t)
                return *p,u,v,.7+.29*(1.-v)
            patch('fin',12,len(rows)-1,shape)
        fin([((.37,.129,0),(-.075,.103,0),.021),((.308,.194,0),(.042,.186,0),.015),((.226,.29,0),(.088,.258,0),.009),((.103,.374,0),(.068,.37,0),.005),((.052,.385,0),(.045,.38,0),.001)] if big else [((.72,.113,0),(-.32,.105,0),.016),((.25,.314,0),(-.18,.18,0),.003)])
        fin([((-.55,.056,0),(-.716,.051,0),.007),((-.626,.127,0),(-.657,.124,0),.002)])
        fin([((-.986,-.203,0),(-1.01,-.21,0),.003),((-.832,-.083,0),(-.936,-.09,0),.012),((-.68,.029,0),(-.868,.003,0),.029),((-.782,.16,0),(-.954,.157,0),.017),((-.94,.308,0),(-1.018,.29,0),.009),((-1.105,.391,0),(-1.119,.384,0),.0015)] if big else [((-.958,-.221,0),(-.969,-.217,0),.001),((-.675,0,0),(-.84,0,0),.019),((-.927,.244,0),(-.966,.235,0),.001)])
        for s in [-1,1]:
            fin([((.485,-.061,s*.096),(.124,-.07,s*.091),.026),((.332,-.084,s*.25),(.086,-.079,s*.229),.017),((.108,-.101,s*.412),(-.031,-.11,s*.404),.012),((-.187,-.128,s*.592),(-.208,-.133,s*.593),.001)])
            fin([((-.166,-.051,s*.061),(-.31,-.044,s*.062),.014),((-.409,-.107,s*.207),(-.436,-.101,s*.202),.005)])
            oval('onyx',.809,.003,s*(.087 if big else .054),.016 if big else .034,.017 if big else .034,.009,16,10)
            oval('eye',.819,.009,s*(.094 if big else .063),.003,.004,.002)
            if big:
                for i in range(5):
                    x=.465+i*.033
                    path('onyx',[(x-.032*sin(a*pi),-.087+a*.13,s*(.148-.017*i/4-.018*abs(2*a-1))) for a in np.linspace(0,1,11)],.0034,5)
                path('onyx',[(.936,-.066,s*.027),(.898,-.089,s*.042),(.851,-.097,s*.056),(.755,-.093,s*.079),(.734,-.077,s*.086)],.004)
    part('crate',(0,-12,0))
    for j in range(-2,3):box('teak',0,0,j*.191,.976,.948,.184,0,0,.84+.15*R())
    for q in [-1,1]:
        for w in [-1,1]:
            box('tar',0,.42*q,.49*w,1.05,.096,.067)
            box('walnut',.474*w,0,.49*q,.09,1.01,.078)
            box('walnut',.49*w,.42*q,0,.07,.093,1.05)
        box('teak',0,0,q*.51,.094,1.24,.05,0,.78)
    part('barrel',(0,-12,2))
    lathe('oak',0,0,0,[(-.56,.001),(-.55,.342),(-.31,.388),(.01,.42),(.32,.388),(.55,.342),(.56,.001)],18)
    for y,r in [(-.45,.383),(-.19,.421),(.19,.421),(.45,.383)]:rod('iron',(0,y-.027,0),(0,y+.027,0),r,18)
def export():
    data=bytearray();meta=[]
    for (tag,m),(verts,uv,shade,faces) in parts.items():
        if not faces:continue
        geo=bpy.data.meshes.new(tag+'.'+m)
        geo.from_pydata([(x,-z,y) for x,y,z in verts],[],faces);geo.update()
        obj=bpy.data.objects.new(tag+'.'+m,geo);scene.collection.objects.link(obj)
        x,y,z=offsets[tag]
        obj.location=(x,-z,y)
        if tag.startswith('sail'):obj.rotation_euler.z=[-.696,-.69,-.65][int(tag[-2])]+int(tag[-1])*.052
        if tag in ['upper','lower','thigh','calf']:obj.rotation_euler.x=pi
        if tag in ['body','head','grip','hat','vest','upper','lower','thigh','calf','foot','scarf','beard','moustache']:obj.location.y-=11
        mat=bpy.data.materials.get('SE.'+m) or bpy.data.materials.new('SE.'+m)
        c=[(i/255)**2.2 for i in bytes.fromhex(palette[m])]
        mat.diffuse_color=(*c,1)
        geo.materials.append(mat)
        geo.shade_smooth()
        tex=geo.uv_layers.new()
        ids=np.empty(len(geo.loops),dtype=np.int32)
        geo.loops.foreach_get('vertex_index',ids)
        tex.data.foreach_set('uv',np.array(uv,dtype=np.float32)[ids].ravel())
        geo.calc_loop_triangles()
        idx=np.empty((len(geo.loop_triangles),3),dtype='<u4')
        geo.loop_triangles.foreach_get('vertices',idx.ravel())
        # Pack Blender's evaluated vertex normals and surface colour in a compact stream.
        ns=np.empty((len(verts),3),dtype=np.float32);geo.vertices.foreach_get('normal',ns.ravel())
        ns[:,1],ns[:,2]=ns[:,2].copy(),-ns[:,1].copy()
        meta.append([tag,m,palette[m],len(verts),len(idx)*3])
        data.extend(np.array(verts,dtype='<f4').tobytes())
        data.extend(np.array(uv,dtype='<f4').tobytes())
        data.extend(np.round(np.column_stack((ns,shade))*127).clip(-127,127).astype('i1').tobytes())
        data.extend(idx.tobytes())
    header=json.dumps(meta).encode()
    header+=b' '*(-len(header)%4)
    raw=struct.pack('<I',len(header))+header+data
    (root/'vessel.bin').write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
    print('Blender export',len(meta),'parts',sum(i[-1] for i in meta)//3,'triangles',len(raw),'bytes')
def dress_deck():
    """Pose the editable .blend for inspection using a sample of the film at 8.3 s."""
    import json
    from mathutils import Matrix
    pose=root/'deck_pose.json'
    if not pose.exists():return
    layout=json.loads(pose.read_text())
    names=['Workshop','Sailors','Lamps','Rigging','Hull']
    folders={}
    for n in names:
        c=bpy.data.collections.get('Santa Elena - '+n)
        if not c:c=bpy.data.collections.new('Santa Elena - '+n)
        if c.name not in scene.collection.children:scene.collection.children.link(c)
        folders[n]=c
    M=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    def place(obj,group):
        for c in tuple(obj.users_collection):c.objects.unlink(obj)
        folders[group].objects.link(obj)
    for ob in list(scene.objects):
        tag,m=ob.name.split('.')[:2]
        multiple=tag in ('body','head','grip','hat','vest','upper','lower','thigh','calf','foot','scarf','beard','moustache','lamp')
        if multiple or tag in ('barrel','crate','shoal','shark'):place(ob,'Workshop')
        elif tag.startswith(('sail','mast')):place(ob,'Rigging')
        else:place(ob,'Hull')
        if tag not in layout:continue
        slot=[material for t,material in parts if t==tag].index(m)
        for j,(items,colors) in enumerate(layout[tag]):
            obj=ob
            if multiple:
                obj=ob.copy();folders['Lamps' if tag=='lamp' else 'Sailors'].objects.link(obj)
                rgb=colors[slot]
                key='SE.'+m+'-'+rgb
                material=bpy.data.materials.get(key) or bpy.data.materials.new(key)
                material.diffuse_color=(*[(i/255)**2.2 for i in bytes.fromhex(rgb)],1.)
                obj.material_slots[0].link='OBJECT';obj.material_slots[0].material=material
            t=Matrix([items[i:i+4] for i in range(0,16,4)]).transposed()
            obj.matrix_world=M@t@M.transposed()
    folders['Workshop'].hide_viewport=True;folders['Workshop'].hide_render=True
    # The animated heaving line lives in Three.js. Draw its resting route for editing.
    curve=bpy.data.curves.new('Hauling line','CURVE')
    curve.dimensions='3D';curve.bevel_depth=.034;curve.bevel_resolution=2
    s=curve.splines.new('POLY')
    pts=[(-8.46,-2.17,5.24),(3.8,-2.17,5.519),(5.8,-1.82,8.67),(10.68,-.6,16.62)]
    s.points.add(len(pts)-1)
    for pt,co in zip(s.points,pts):pt.co=(*co,1.)
    cord=bpy.data.objects.new('Hauling line',curve)
    curve.materials.append(bpy.data.materials['SE.cord'])
    folders['Rigging'].objects.link(cord)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True;space.overlay.show_overlays=False
            v=space.region_3d
            v.view_location=(.83,0,12)
            v.view_rotation=V((-48,57,-9)).to_track_quat('-Z','Y')
            v.view_distance=58;v.view_perspective='PERSP'
def sky():
    if (root/'sky.jpg').exists():return
    img=bpy.data.images.load(str(root/'sky.hdr'))
    px=np.empty(len(img.pixels),np.float32);img.pixels.foreach_get(px)
    pixels=px.reshape(-1,4);a=pixels[:,:3];a[:]=np.minimum(1,a/max(.0001,np.quantile(a[::13],.991)))
    img.pixels.foreach_set(px);img.file_format='JPEG';img.filepath_raw=str(root/'sky.jpg');img.save()
    bpy.data.images.remove(img)
hull(-1);hull(1);gallery();fore();furnishings();crew();helm();rig();appurtenances();export();sky();dress_deck()
bpy.context.view_layer.update()
scene.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version[0]<5 else 'BLENDER_EEVEE'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Santa-Elena.blend'),compress=True)
