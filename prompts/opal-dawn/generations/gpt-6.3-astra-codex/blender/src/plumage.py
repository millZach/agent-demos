"""Layered, articulated primary feathers, secondaries and paired coverts."""
from atelier import *
WINGS='07   /   Daybreak'
def scaffold(x,z):
    return 71.+214*smooth(107,244,x)+.21*(x-100)+29*sin((x-104)*.007)+38*smooth(1420,1330,z)
def leading(u):
    p=(V((113,66,1412)),V((178,169,1440)),V((224,260,1512)),V((250,305,1606)),
       V((289,326,1676)),V((347,337,1742)),V((390,345,1811)),V((429,351,1904)))
    return spline(p,u)
def rootpoint(q):
    x,z=q
    return V((x,scaffold(x,z),z))
def underwing(side,v):
    x=abs(v.x);z=v.z
    t=(x-115)*.58+(z-1412)*.42
    if t<175:
        return weights('Wing.'+side,'Wing.Arc.'+side,smooth(55.,175.,t))
    return weights('Wing.Arc.'+side,'Wing.Tip.'+side,smooth(184.,395.,t))
def bind(side,v):
    return weights(underwing(side,v),'Quill.Secondary.'+side,.92*smooth(1490,1210,v.z))
def plume(m,sg,side,a,b,width,arc,index,face=0,tier=0):
    """Each vane has two sculpted surfaces, a raised central shaft and a bevel at its edge."""
    p0=V(a);p1=V(b)
    vec=p1-p0
    sideaxis=unit((vec.z,0,-vec.x))
    roll=(.08*sin(index*4.3)+.19*sin(index*2.19+tier))*(1 if face>=0 else -1)
    lift=V((0,1,0))*face
    bend=sideaxis*arc
    bow=Y*(12*sin(index*1.884)+6*face)
    def axis(t):
        return p0.lerp(p1,t)+bend*(sin(pi*t)*(.68+.74*t))+bow*sin(pi*t)
    n=17 if tier==0 else 14 if tier==1 else 11 if tier==2 else 9
    ribs=12 if tier in (0,1) else 10 if tier==2 else 8
    last=None;rows=[]
    for i in range(n+1):
        t=i/n
        p=axis(t)
        d=unit(axis(min(1,t+.01))-axis(max(0,t-.01)))
        ey=perp(d,Y)
        ey=Quaternion(d,roll+sin(t*pi*.78)*.13)@ey
        ex=unit(ey.cross(d))
        scale=max(.007,(.46+.73*sin(t*pi)**.66)*(1-t**1.44)**.52)
        if t>.90: scale*=.26+.74*smooth(1,.9,t)
        span=width*scale*(1.+(.064 if tier<2 else .035)*cos(2.8*i+index)*smooth(.3,.9,t))
        depth=max(.06,scale*(2.5+.088*width))
        row=[];rows.append((p,ex,ey,span,depth))
        for j in range(ribs):
            k=TAU*j/ribs
            u,v=cos(k),sin(k)
            lat=u*span*(1-.14*u)
            q=p+ex*lat+ey*(depth*v*(.76+.63*gauss(u,.31))+.12*lat*abs(u))
            q.x*=sg
            value=clamp(.083+.38*t+.18*abs(v)+.095*sin(index*7.5)-.067*tier)
            color=ramp([(0,'692710'),(.16,'883a14'),(.35,'b25319'),(.50,'d78225'),(.71,'fcb741'),(.92,'ffda7d'),(1,'fff6b0')],value)
            color=tint(color,'fff59f',.49*gauss(u-.41,.23))
            color=tint(color,'7d2613',.59*gauss(u+.44,.31))
            color=tint(color,'fff1a4',.94*smooth(.70,.957,abs(u))*(.94 if u>0 else .67))
            color=tint(color,'fff9dd',smooth(.77,1,t)**1.35)
            color=tint(color,'ffe2a0',.47*gauss(u,.153))
            color=tint(color,'ab581a',.49*smooth(.26,0.,t))
            row.append(m.add(q,color,bind(side,q)))
        if last: m.join(last,row,flip=sg<0)
        else: m.seal(row,flip=sg>0)
        last=row
    m.seal(last,flip=sg<0)
    # A raised rachis catches the light on each exposed face. The barbs themselves
    # are flush tapered inlays in the vane, pointing out and along the shaft.
    def surface(i,u,f):
        p,ex,ey,span,depth=rows[i]
        x=u*span*(1-.14*u)
        dy=depth*sqrt(max(.0,1-u*u))*(.76+.63*gauss(u,.31))
        q=p+ex*x+ey*((dy+.13)*f+.12*x*abs(u));q.x*=sg
        return q
    for f in ([-1,1] if face==0 else [face]):
        stem=[surface(k,0,f) for k in range(1,n)]
        ww=lambda t:bind(side,stem[round(t*(n-2))])
        radius=1.43 if tier==0 else 1.08 if tier==1 else .74
        tube(m,stem,lambda t:radius*(1.04-t*.9),lambda t:tint('df9d47','fff4bd',t),ww,'Gold',4 if tier<3 else 3)
        if tier in (0,1,2):
            for di in (-1,1):
                if di<0 and tier>1: continue
                ed=[surface(k,di*.83,f) for k in range(2,n)]
                tube(m,ed,lambda t:(1.45 if tier<=1 else .85)*max(.03,sin(pi*t)**.51),
                     lambda t:tint('c36d22','fff4bc',.42+.57*sin(pi*.72*t)),lambda t:bind(side,ed[round(t*(n-3))]),'Gold',4)
        if tier in (0,1,2):
            for k in range(2,n-3,2 if tier==0 else 3):
                for h in (-1,1):
                    bias=.87-.08*cos(index*k)
                    pt=[surface(k,.08*h,f),surface(k+1,.48*h,f),surface(k+2,bias*h,f)]
                    c1='ffe391' if h==1 else 'f9ae47'
                    c2='fff4cf' if k>n*.53 else 'f2b751'
                    row=[m.add(pt[0],c1,bind(side,pt[0])),m.add(pt[1],c1,bind(side,pt[1])),
                         m.add(pt[2],c2,bind(side,pt[2])),m.add(pt[1]+unit(vec)*(.076*width),c2,bind(side,pt[1]))]
                    m.face(row,'Plume')
                    if tier<2 or k%2:
                        vane=[point+Y*(.28*f) for point in pt]
                        tube(m,vane,lambda t:(.7+.018*width)*max(.05,sin(t*pi)**.68),lambda t:tint('e59331','fff4a6',.3+.7*t),lambda t:bind(side,vane[round(t*2)]),'Gold',3)
def wings():
    for sg,side in SIDES:
        q=lambda t:V((leading(t).x*sg,leading(t).y,leading(t).z))
        a=bone('Wing.'+side,q(0),q(.31),'Chest',-Y)
        b=bone('Wing.Arc.'+side,q(.31),q(.62),a,-Y)
        c=bone('Wing.Tip.'+side,q(.62),q(1),b,-Y)
        bone('Quill.Secondary.'+side,q(0),q(0)+V((sg*162,113,-193)),a,-Y)
        m=Mesh('Remiges   /   '+side,WINGS,'Plume',a)
        tips=[(491,2100),(554,2062),(634,2034),(727,1987),(813,1918),(906,1871),(998,1820),
              (1053,1742),(1080,1653),(1061,1564),(1034,1473),(989,1396),(923,1314),
              (877,1248),(817,1189),(744,1146),(675,1116),(619,1090),(543,1081)]
        for i,t in enumerate(tips):
            u=i/(len(tips)-1)
            p=leading(.92-.60*u)
            p.x+=31+math_curve(u)*88
            p.z+=13*sin(2.6*i)
            p.y+=12*math_curve(u)
            tip=rootpoint(t)
            tip.x+=17*sin(i*2.64)
            tip.z+=34*sin(i*2.91)
            tip.y+=50+sin(i*.66)*31
            plume(m,sg,side,p,tip,47+38*math_curve(u),-28-.12*(t[0]-p.x),i)
        secondary=[(534,1060),(487,1033),(438,1056),(391,1063),(346,1077),(303,1114),(264,1104),(226,1134),(192,1171),(166,1208),(146,1246)]
        for i,t in enumerate(secondary):
            u=i/(len(secondary)-1)
            p=leading(.51-.44*u)
            p.x+=62*(1-u)+12
            p.y+=33
            tip=rootpoint(t)
            tip.y=max(311,tip.y)
            tip.z+=16.+31.*sin(i*1.87+.65)
            tip.x+=11.0*sin(i*2.92)
            plume(m,sg,side,p,tip,49-18*u,-39+21*u,30+i)
        m.create()
        for layer,(name,count) in enumerate((('Greater coverts',17),('Median coverts',16),('Lesser coverts',17),('Alula',14))):
            m=Mesh(name+'   /   '+side,WINGS,'Plume',a)
            for f in (-1,1):
                for i in range(count):
                    u=(i+.22*(f>0))/(count-.75)
                    v=clamp(.022+u*.949)
                    p=leading(v)
                    baseoff=[(16,29),(2,18),(-5,8),(-13,2)][layer]
                    p.x+=mix(*baseoff,u)
                    p.y+=f*(15+layer*10)*smooth(0,.16,v)
                    # Sequence from the inner downward sweep, round the shoulder, up to the tip.
                    ang=math_angle(u,layer)
                    projected=sin(pi*u)**.67 if u<=1 else 0.
                    ln=[194+171*projected,139+102*projected,86+58*projected,58+42*projected][layer]
                    ln*=.93+.205*sin(i*2.38+layer)+.078*cos(f*i)
                    tip=p+V((cos(ang)*ln,0.,sin(ang)*ln))
                    tip.y=scaffold(tip.x,tip.z)+f*(23+13*layer)
                    if tip.z<1376: tip.y=max(tip.y,271+f*(25+11*layer))
                    if layer==3: tip.y=p.y+f*6+24
                    width=[38,31,22,16][layer]*(.89+.2*projected)
                    plume(m,sg,side,p,tip,width,-ln*(.11 if layer<2 else .05),56+i+layer*14,f,layer+1)
            m.create()
        # Shoulder-to-carpal transition. A compact, curved crest ties the roots together.
        m=Mesh('Leading crest   /   '+side,WINGS,'Plume',a)
        for j in range(21):
            t=j/22
            p=leading(t);p.x+=8
            tip=leading(min(1,t+.171));tip.x-=18+11*sin(8*t);tip.z+=24+8*sin(t*12)
            plume(m,sg,side,p,tip,16.+4*sin(7*t),8.7,87+j,0,3)
        m.create()
        m=Mesh('Scapulars   /   '+side,WINGS,'Plume',a)
        for j in range(10):
            t=j/9
            p=V((123.+22*t,94.+35*t,1411+21*t))
            tip=p+V((23+58*t,60-6*t,-68+80*t))
            plume(m,sg,side,p,tip,14.5+4.5*sin(t*pi),7.+5.*sin(t*8),123+j,1,3)
        # Overlapping small feathers soften the exposed hinge.
        for j in range(12):
            t=j/11
            p=V((105.+28*t,81.+47*t,1415.+29*t))
            angle=-1.89+.92*t+.25*cos(2.7*j)
            ln=50+21*sin(pi*t)+12*cos(2.83*j)
            tip=p+V((ln*cos(angle),48+37*t,ln*sin(angle)))
            plume(m,sg,side,p,tip,16.+3.*sin(pi*t),6.*cos(6*t),167+j,1,4)
        m.create()
def math_angle(u,layer):
    return table([(0.,-1.41),(.2,-1.14),(.46,-.60),(.71,.076),(.85,.47),(1.,1.20)],u)[0]+layer*.058
def math_curve(t): return sin(pi*t)**.8
