"""A sculpted drawn face. Millimetres are read off the levelled pupil pair."""
from atelier import *
from anatomy import SKIN,ROSE,N,PART,PEACH
FACE='02   /   Expression'
LASH='281327'
BROW='674964'
SOFT='bf6b67'
# Radius, front and back depths and nose profile at each plane through the skull.
PLANES=[
    (1549,71,69.4,63,0),(1551,71,73.3,65,0),(1555,71,76.2,67,0),(1567,71,80.3,71,0),
    (1575,71,82.2,76,0),(1581,71,83.4,80,0),(1587,71,84.7,82,0),
    (1593,71.5,85.6,84,0),(1598,72,86.1,87,0),(1602,72.5,86.4,89,.1),
    (1608,73,86.6,90,.5),(1613,73.6,86.5,92,3.8),(1616,74,86.3,93,10.6),
    (1619,74.4,86,94,15.8),(1621,74.6,85.8,94.6,16.3),(1625,75,85.4,95,14.2),
    (1632,75.6,84.2,96,9.8),(1640,76,82.6,96,6.7),(1649,76.4,82.3,97,3.5),
    (1658,77.1,83.2,97,1.7),(1668,77.8,84.4,97,.6),(1685,78.4,85,95,.0),
    (1703,77.4,82,90,.0),(1716,73,76,84,.0),(1728,66,66,77,0),
    (1740,54,53,64,0),(1750,36,35,47,0),(1756,19,17,27,0),(1759,4,4,6,0)]
def face_y(x,z):
    rx,front,back,nose=table(PLANES,z)
    sn=clamp(x/rx,-1,1)
    cs=sqrt(max(0,1-sn*sn))
    edge=smooth(.0,.38,cs)
    # Broad cheek planes, gently recessed orbits, compact triangular anime nose.
    y=-front*cs*(1+.215*sn*sn)
    y+=edge*(3.35*gauss(abs(x)-34,22)*gauss(z-1647,13)-3.15*gauss(abs(x)-42,19)*gauss(z-1624,18))
    y-=nose*gauss(x,7.7+4.8*gauss(z-1647,12))
    y-=1.65*gauss(abs(x)-6,4.8)*gauss(z-1616,3.)
    y-=4.35*gauss(x,17)*gauss(z-1595,10)
    return y
def face(x,z,push=0):
    return V((x,face_y(x,z)-push,z))
def jaw_z(a):
    s,c=abs(sin(a)),cos(a)
    return 1549+34*s**1.61+12*s**7+12*(1-c) if c>0 else 1607-8*abs(c)
def cheek(x,z):
    x=abs(x)
    c=tint('fac9bb','ffe3d3',.17*gauss(x,28))
    c=tint(c,'f08e8c',.44*gauss(x-44,22)*gauss(z-1626,13))
    c=tint(c,'c86d71',.59*gauss(x-37,22)*gauss(z-1655,7.8))
    c=tint(c,'f7a392',.45*gauss(x-39,20)*gauss(z-1643,8))
    c=tint(c,'e78a7a',.32*gauss(x,5)*gauss(z-1617,4))
    c=tint(c,'b57172',.30*gauss(x,13)*gauss(z-1582,2.1))
    c=tint(c,'f59186',.12*gauss(x,25)*gauss(z-1596,8))
    return c
def jaw_open(p):
    x,y,z=p
    dz=smooth(1616,1577,z)*smooth(7,-71,y)
    return p+V((0,1.6*dz,-6.6*dz))
def cranium(mesh,neck):
    # Biased spacing preserves the 80 column loops at the neck and gives fine
    # sampling over the bridge of the nose and the lip bow.
    angles=[t*TAU-.53*sin(t*TAU) for t in sample(N,True)]
    old=neck
    edge=[]
    for j,a in enumerate(angles):
        z=jaw_z(a);x=71*sin(a)
        y=face_y(x,z) if cos(a)>0 else -cos(a)*75
        edge.append(V((x,y,z)))
    for u in (.15,.34,.58,.77,.91,1.):
        row=[]
        for i,a in enumerate(angles):
            p=mesh.points[neck[i]];q=edge[i]
            k=(.25+.75*max(0,cos(a)))
            v=p.lerp(q,u)+Z*(4.1*k*sin(u*pi)*(1-u)**1.28)
            v.y-=1.8*sin(pi*u)*max(0,cos(a))
            c=tint('cd8073','eaa590',u)
            c=tint(c,'aa584c',.52*gauss(u-1,.09))
            w=weights(mesh.weights[neck[i]],'Head',smooth(0,.72,u))
            j=mesh.add(v,c,w)
            mesh.morph(j,'Part lips',jaw_open(v))
            row.append(j)
        mesh.join(old,row);old=row
    # Ease rows into the jaw contour so the jaw climbs to the ear in profile.
    zlist=[1552,1553.2,1555,1557.5,1560.5,1564,1567,1571,1575,1579,1582,1585,1588,1591,1594,1597,1600,1603,1606,1609,1611,1613,1614.5,1616,1617.5,1619,1620.5,1622,1624,1626,1629,1632,1635,1638,1641,1644,1647,1650,1653,1656,1659,1662,1665,1669,1674,1679,1684,1690,1697,1704,1711,1718,1725,1732,1739,1745,1750,1754,1757,1759]
    zlist=[1549.7,1550.6]+zlist
    for h in zlist:
        row=[]
        for i,a in enumerate(angles):
            z=h+(jaw_z(a)-1549)*max(0,1-(h-1549)/90)**1.2
            r,front,back,nose=table(PLANES,z)
            x=(71+(r-71)*smooth(1551,1589,h))*sin(a)
            y=face_y(x,z) if cos(a)>0 else -cos(a)*back
            v=V((x,y,z))
            if h<1562: v=v.lerp(edge[i],.16*smooth(1562,1549,h))
            c=cheek(x,z) if cos(a)>0 else SKIN
            c=tint('ab665b',c,smooth(1549,1551,h))
            j=mesh.add(v,c)
            if z<1616 and y<4: mesh.morph(j,'Part lips',jaw_open(v))
            row.append(j)
        mesh.join(old,row,'Face');old=row
    mesh.seal(old)
def line2d(mesh,coords,c,r=1.,sg=1,push=1.,w=None,m='Line',n=18,sides=5):
    pts=path([(sg*x,0,z) for x,z in coords],n)
    tube(mesh,[face(p.x,p.z,push) for p in pts],lambda u:r*max(.022,sin(pi*u)**.65),c,w,m,sides)
def ear(sg,side):
    e=Mesh('Ear and pearl   '+side,FACE)
    center=V((sg*76,-2,1605))
    out=unit((sg*.78,-.63,.09))
    sidevec=unit((sg*.62,.78,.20));up=unit(Z-out*Z.dot(out))
    def point(a,r,h):
        return center+sidevec*(12.7*r*sin(a)*(1+.14*cos(a)))+up*(22*r*cos(a))+out*h
    old=None
    for r,h,color in [(.06,-3,'cb7a69'),(.32,-3,'b7665b'),(.46,-2,'e3997e'),(.62,.5,'edad9b'),(.74,3,'febfa8'),(.86,3.3,'fbc8ad'),(1,0,'ed9c89'),(.94,-5,'e9a28e'),(.65,-10,'e4a28e')]:
        row=[e.add(point(a*TAU,r,h),color) for a in sample(24,True)]
        if old: e.join(old,row)
        else: e.seal(row)
        old=row
    e.seal(old)
    strand(e,[point(a,r,1.4) for a,r in [(-.72,.53),(.08,.54),(.94,.47),(1.86,.51),(2.9,.41)]],1.9,'f4ab97')
    bead(e,point(pi,.74,1.2),(7.2,6,7.5),SKIN,n=11,k=6)
    jewel=point(pi,.74,7.0)
    bead(e,jewel,5.6,'e6a750',m='Gold',n=12,k=7)
    bead(e,jewel+out*1.8,4.9,lambda t:tint('d8b7d7','fff8eb',t),m='Silk',n=12,k=7)
    bead(e,jewel+out*5.8+Z*1.5,1.5,'fffaff',m='Light',n=8,k=4)
    bead(e,jewel-Z*7.9,1.45,'fbb2e9',m='Gem',n=7,k=4)
    e.create(True)
def makeup(sg,side):
    e=Mesh('Brow, rouge and liner   '+side,FACE,'Line')
    # Brows taper into fine pointed tails at the temples.
    old=None
    for t in sample(27):
        x=14+48*t;z=1667+4.8*sin(t*pi)-.6*t
        r=1.83*sin(pi*t)**.55*(1.5-1.12*t)
        row=[e.add(face(sg*x,z+v*r,1.18),tint('583852','ae8192',.4*(v+1))) for v in (-1,0,1)]
        if old: e.join(old,row,loop=False,flip=sg<0)
        old=row
    line2d(e,[(14,1666.7),(24,1670),(47,1671),(61,1666)],'5b3448',.41,sg,1.4)
    line2d(e,[(18,1654),(24,1658),(34,1659.6),(44,1658.5),(51,1656)],'8c4848',.52,sg,1.1)
    line2d(e,[(21,1654.5),(28,1657.6),(37,1658.5),(43,1657.6)],'ffe2b5',.75,sg,1.28,m='Light')
    for j in range(3):
        x=49+j*2.5
        line2d(e,[(x,1634.0+j*.4),(x+1.8,1631.1+j*.3)],'ef9e90',.25,sg,.5,n=5,sides=4)
    e.create()
def eye(sg,side):
    e=Mesh('Violet  /  '+side+'  ·  close eyelid',FACE,'Eye')
    blink='Blink.'+side
    eyebone='Eye.'+side
    lid='Lid.'+side
    def arcs(u):
        q=max(.001,1-u*u)
        mid=1647.7+.85*u-.64*u*u
        return mid+6.31*q**.77+.5*u*q,mid-5.92*q**1.06-.6*u*q
    def closed(u):
        return 1647.7+1.6*u-2.46*max(.0,1-u*u)
    def lens(x,z,push=0):
        u=(x-34.7)/20.75
        # The front of the sclera is a shallow curved shell embedded in the socket.
        return face(sg*x,z,1.04+3.5*max(0,1-u*u)-.082*max(0,abs(z-1648)-5)**2+push)
    def vertex(x,z,push,c,w=None,shut_offset=0):
        v=lens(x,z,push)
        j=e.add(v,c,w)
        u=(x-34.7)/20.75
        cpos=face(sg*x,closed(u)+shut_offset,.21 if w==lid else -2.5)
        e.morph(j,blink,cpos)
        return j
    def patch(a,b,n,m,color,rangefn,w,push=0,hide=True):
        old=None
        for t in sample(n):
            x=mix(a,b,t);u=(x-34.7)/20.75
            up,lo=rangefn(x,u)
            row=[]
            for q in sample(m):
                z=mix(lo,up,q)
                row.append(vertex(x,z,push,color(x,z,q),w,(q-.55)*1.45 if not hide else 0))
            if old: e.join(old,row,loop=False,flip=sg>0)
            old=row
    patch(13.95,55.45,44,7,lambda x,z,q:ramp([(0,'f2def1'),(.24,'fff4f4'),(.62,'fef2fc'),(.94,'ad819c'),(1,'845569')],q),lambda x,u:arcs(u),'Head')
    cx,cz,R=34.25,1648.3,8.95
    def irisrange(x,u):
        h=sqrt(max(.0001,R*R-(x-cx)**2))
        a,b=arcs(u)
        return min(a,cz+h),max(b,cz-h)
    def iris(x,z,q):
        dx=x-cx;dz=z-cz;r=hypot(dx,dz)/R
        a=atan2(dz,dx)
        c=ramp([(-6.4,'e1b4ff'),(-4,'ad81e1'),(-1,'8059a4'),(2,'5c3d86'),(5,'38244d'),(7,'261634')],dz)
        c=tint(c,'ffc9ff',max(0,sin(a*19.7+1.3*sin(a*8)))**6*.35*gauss(r-.70,.13))
        c=tint(c,'321739',smooth(.81,.98,r)*.90)
        c=tint(c,'170f20',smooth(.35,.245,hypot(dx*1.13,dz)/R))
        c=tint(c,'ffbbd8',.29*gauss(dz+4.7,1.1)*gauss(dx,4.7))
        return c
    patch(cx-R,cx+R,40,20,iris,irisrange,eyebone,.33)
    def spark(x,z,a,b,c):
        old=len(e)
        bead(e,lens(x,z,.62),(a,.39,b),c,eyebone,'Light',10,5)
        for i in range(old,len(e)):
            p=e.points[i].copy();p.y+=6
            e.morph(i,blink,p)
    spark(cx-1.03*sg,cz+1.81,1.62,1.22,'fff9fd')
    spark(cx+.76*sg,cz-1.66,.49,.54,'ffabff')
    spark(cx+4.5*sg,cz-3.67,.91,.52,'f0c0ff')
    # Crisp upper line and thick, individually swept lash points.
    def upper(x,u):
        z=arcs(u)[0]
        f=clamp(.5+.5*u)
        w=1+2.46*f+1.28*sin(pi*f)
        return z+w*.65,z-w*.38
    patch(13.95,55.45,44,4,lambda x,z,q:tint(LASH,'451d36',.3*q),upper,lid,.71,False)
    def stroke(xz,r,c,upper=False,k=12,profile=.78):
        old=len(e)
        p=path([(x,0,z) for x,z in xz],k)
        tube(e,[lens(v.x,v.z,.91) for v in p],lambda t:r*max(.018,(1-t)**profile),c,lid,'Line',6)
        for i in range(old,len(e)):
            v=e.points[i];u=(abs(v.x)-34.7)/20.75
            delta=closed(u)-(arcs(u)[0] if upper else arcs(u)[1])
            v2=face(v.x,v.z+delta*.89,.96)
            e.morph(i,blink,v2)
    stroke([(50,1651),(55.5,1650.3),(61.5,1651.2),(66.2,1652.5)],2.3,LASH,True)
    stroke([(49,1652.3),(54.7,1654.2),(58.1,1657.2)],1.84,LASH,True)
    stroke([(43,1654.1),(47.9,1656.1),(50.1,1658.8)],1.06,LASH,True)
    stroke([(39.2,1654.8),(42,1657.7)],.65,LASH,True,k=7)
    stroke([(54.3,1648.8),(57.8,1647.3),(61.1,1647.8)],1.17,LASH,True)
    stroke([(55,1648.7),(51,1645.9),(43,1643.7),(34,1642.1),(27,1642.4),(21,1643.5)],.96,'652c3e',False,27)
    for x,dz in [(43,-2.5),(39.3,-2.4),(32,-1.9),(48,-2.4)]:
        z=arcs((x-34.7)/20.75)[1]
        stroke([(x,z+.2),(x+1.1,z+dz)],.54,'642439',False,5)
    e.create()
def nose():
    e=Mesh('Nose • reflected light',FACE,'Line')
    line2d(e,[(.6,1633),(0,1625),(.0,1620),(1.5,1616)],'d38877',.37,push=.77)
    line2d(e,[(5.9,1629.3),(3.6,1632.2),(2,1635.7)],'ffebde',1.56,push=1.18,m='Light')
    for s,side in SIDES:
        line2d(e,[(4.7,1615.9),(6.1,1616.2),(7.4,1614.9)],'be7564',.48,s,.55)
    e.create()
def mouth():
    e=Mesh('Petal   /   smile',FACE,'Lip')
    def crease(q):
        return 1596.57+1.21*gauss(q,.55)-.61*gauss(abs(q)-.82,.25)+.83*q+1.63*abs(q)**8
    def lip(q,v,layer):
        x=q*20.8; z=crease(q);u=abs(q)
        f=max(.0001,(1-q*q))**1.4
        if layer==0:
            t=(5.72-.9*gauss(q,.11)+1.1*gauss(u-.28,.15))*f
            z+=v*t+.74*f
            y=(2.17+.84*sin(pi*v)-1.8*v)*f
            c=ramp([(0,'a43849'),(.3,'c75160'),(.85,'df666e'),(1,'ec8e86')],v)
            open_z=0
        elif layer==1:
            z-=7.33*f*v+.53*f
            y=(2.0+1.6*sin(pi*v)-1.93*v)*f
            c=ramp([(0,'b23c52'),(.24,'dc5262'),(.63,'ef7b81'),(1,'f3a19c')],v)
            open_z=6.94*f
        else:
            z+=mix(-.78,1.03,v)*f
            y=1.90*f
            c=ramp([(0,'a13a51'),(.37,'552033'),(.68,'491a32'),(.79,'713043'),(.87,'f7cdbe'),(1,'cf7777')],v)
            c=tint(c,'74243b',smooth(.22,.62,abs(q)))
            open_z=6.86*f*(1-v)
        p=face(x,z,.37+y)
        j=e.add(p,c);e.morph(j,'Part lips',p+V((0,-.45*open_z/7,-open_z)))
        return j
    for k in (2,0,1):
        old=None
        for t in sample(42):
            row=[lip(2*t-1,v,k) for v in sample(13)]
            if old: e.join(old,row,loop=False,flip=k!=1)
            old=row
    for sg,side in SIDES:
        line2d(e,[(15,1596.45+sg*.4),(18.5,1596.65+sg*.48),(21,1598.33+sg*.60)],'741e37',.65,sg,1.6,m='Line',n=10)
    for x,z,r in [(-1.7,1593.2,.43),(3,1593.5,.73),(4,1593.5,.52)]:
        first=len(e)
        bead(e,face(x,z,3.77),(r,.33,r*.65),'ffc9bf',m='Light',n=7,k=4)
        for j in range(first,len(e)): e.morph(j,'Part lips',e.points[j]-Z*6.8)
    e.create()
def face_model(mesh,neck):
    cranium(mesh,neck)
    for sg,side in SIDES:
        ear(sg,side);makeup(sg,side);eye(sg,side)
    nose();mouth()
