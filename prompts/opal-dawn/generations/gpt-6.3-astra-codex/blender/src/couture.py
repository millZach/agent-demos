"""Moon-Pearl • an asymmetric closed playsuit and bias-cut overskirt."""
from atelier import *
from anatomy import base,bodyweight,bust,spine,TORSO
from jewelry import *
from math import asin
from mathutils.bvhtree import BVHTree
SILK='03   /   Moon Pearl'
SHELL='b39ad5'
GATHER=1.12
def wrap(a): return (a+pi)%TAU-pi
def radial(a): return V((sin(a),-cos(a),0.))
def top(a):
    u=abs(wrap(a))
    return table([(0,1292),(.16,1296),(.4,1319),(.77,1355),(.91,1377),(.96,1370),
                  (1.22,1312),(1.52,1274),(1.83,1282),(2.32,1303),(2.45,1311),(2.62,1286),(2.88,1256),(pi,1243)],u)[0]
def skirt(a):
    g=gauss(max(0.,abs(wrap(a-.5*pi))-(.5*pi-GATHER)),.37)
    heave=25*sin(a-.48)+10*sin(4*a+.05)-9*cos(2*a-.84)
    flute=8*sin(9*a+.36)+4.5*cos(13*a)
    down=914+heave+flute+23*gauss(wrap(a+.62),.39)-13*gauss(wrap(a-.1),.36)-100*max(0,-cos(a))**2.4
    return down+(990-down)*g
def wrapshape(a,t):
    a=wrap(a)
    s,c=sin(a),cos(a)
    h=top(a);low=skirt(a)
    z=mix(low,h,t)
    u=h-z
    front=max(c,0);back=max(0,-c)
    # The high fold ends exactly at each strap, then relaxes through the waist.
    vtop=(1-abs(c))*.55+.45
    h1=u+(.12*u)*(1-abs(c))-.32*smooth(0,76,u)*(h-(1290 if c>0 else 1243))+6*sin(3*a)*smooth(0,40,u)
    tension=smooth(.98,.06,(1-abs(c))**.8)
    topdrop=.65+.35*abs(c)
    fst=gauss(h1-9,6.0)*5.7+gauss(h1-31,9.)*7.3+gauss(h1-67,13)*5.1
    fst*=smooth(120,61,h1)*topdrop
    valley=gauss(h1-18,6)*.45+gauss(h1-44,9)*.67+gauss(h1-84,14)*.36
    # Lower swags converge into one point on the left hip.
    delta=max(0.,abs(wrap(a-.5*pi))-(.5*pi-GATHER))
    knot=gauss(delta,.67)
    seam=gauss(delta,.29)
    fall=912+31*sin(a-.59)-34*c*c-28*back**3
    gdist=998-(998-fall)*(1-knot)
    height=z-gdist
    scale=1-.81*gauss(delta,.52)
    F=(height/(scale+.22)-12)*(1+.16*sin(a-.62))
    lowband=smooth(1160,1050,z)*smooth(-60,-15,F)
    bunch=lowband*(.57+.43*scale)*(4*gauss(F-15,11)+9.5*gauss(F-47,14)+10*gauss(F-90,16)+5.8*gauss(F-149,25))
    valley+=lowband*(.35*gauss(F-28,8)+.43*gauss(F-62,11)+.28*gauss(F-111,17))
    central=z-1102-44*sin(a+.68)+25*cos(2*a+.53)
    cross=7.5*gauss(central,17)+8.3*gauss(central-58,19)+4*gauss(central-114,22)
    cross*=smooth(977,1070,z)*smooth(1288,1186,z)*(.82+.18*c)
    valley+=.37*gauss(central-19,13)+.29*gauss(central-78,16)
    pleat=gauss(u-37,52)*gauss(abs(a)-.85,.37)
    fan=pleat*(2.8+2.4*sin((abs(a)-.91)*(28+48*gauss(u,49.))-.054*u))
    flutter=(5.+3.3*sin(a*9+.9)+2*sin(13*a-.55))*smooth(91,0,z-low)*(1-seam)
    hem_lift=2.5*smooth(45,0,z-low)
    pad=4.15+fst+bunch+cross+fan+flutter+hem_lift
    # Do not bridge the two breasts with a concave neckline. The silk spans
    # between them and curves off the body again toward the low cowl.
    p=base(a,z)
    swag=0.;shadefold=0.
    if c>0:
        x=p.x
        bridge=88*exp(-abs((z-1320)/85)**2.32)*smooth(.24,.81,c)*(1-.40*gauss(x,41)*smooth(68,0,u))
        fall_away=16*gauss(z-1254,56)*smooth(.21,.95,c)
        y=bridge-bust(x,z)*smooth(0,.65,c)
        p.y-=.5*(y+sqrt(y*y+49))+fall_away
        p.y-=5.9*gauss(abs(a)-.81,.36)*gauss(u,36.)
        p.y-=9*gauss(z-1275,66)*gauss(x,90)
        p.y-=9*gauss(x-74,67)*gauss(z-1288,49)*smooth(.15,.5,c)
        diag=z-(1232+.195*x+.0039*x*x)
        swag=gauss(diag,15.2)*smooth(.24,.65,c)*smooth(0,21,u)
        shadefold=gauss(diag+17,8.5)*smooth(.24,.65,c)
        p.y-=19*swag+8.4*gauss(u-27,11)*gauss(x,87)
        p.x+=.045*x*swag
    p+=radial(a)*pad
    p+=radial(a)*(3.4*gauss(h1-41,11)*front+6.6*gauss(h1-77,14)*back+6.*gauss(z-low,18))
    if c<0: p.y+=(12.4*gauss(z-1212,54)*back**3+5*gauss(z-916,77)*back**2)
    if z<1010:
        # Enough fullness around the two thigh crowns, also in the dance.
        p+=radial(a)*(5.8*gauss(z-903,67)+5.2*gauss(abs(s)-.58,.32))*smooth(1010,941,z)
        p.y+=(11*gauss(z-886,64)+10*gauss(z-low,32))*back**1.1*smooth(1010,941,z)
    shade=.39+.11*abs(c)+.34*smooth(0,11,max(fst,cross,bunch))+.28*pleat*gauss(fan-4.2,1.4)-.46*valley
    shade+=.084*sin(a*3+.011*z)+.08*sin(.046*z-5*a)
    shade+=.21*swag-.32*shadefold
    color=ramp([(0,'644179'),(.24,'865da0'),(.49,'af87c4'),(.70,'cfa9e1'),(.87,'e2c3f0'),(1.,'f5e1ff')],clamp(shade))
    return p,color
def drape(a,z):
    w=spine(z)
    if z<1025:
        sg='L' if sin(a)>=0 else 'R'
        along=abs(sin(a))
        parts='Skirt.'+sg if along>.58 else ('Skirt.Front' if cos(a)>0 else 'Skirt.Back')
        n=weights('Skirt.Front' if cos(a)>0 else 'Skirt.Back','Skirt.'+sg,smooth(.27,.82,along))
        w=weights(w,n,.75*smooth(1018,897,z))
    return w
def wrapdress():
    m=Mesh('Draped wrap   /   pearl bias silk',SILK,'Silk','Chest')
    edge=Mesh('Hand-turned gold edges',SILK,'Gold','Chest')
    old=None;n=180
    for t in sample(126):
        row=[]
        for q in sample(n,True):
            a=q*TAU
            p,c=wrapshape(a,t)
            row.append(m.add(p,c,drape(a,p.z)))
        if old: m.join(old,row)
        if t==0:
            # Return the turned edge under the hem to keep the flutter dimensional.
            under=[]
            for j,k in enumerate(row):
                a=j*TAU/n
                under.append(m.add(m.points[k]-radial(a)*3.8+Z*2.,'9f76bd',m.weights[k]))
            m.join(under,row)
            under2=[m.add(m.points[v]-radial(j*TAU/n)*2.+Z*5,'9264ab',m.weights[v]) for j,v in enumerate(under)]
            m.join(under2,under)
        if t in (0.,1.):
            pp=[m.points[k] for k in row]
            ww=[m.weights[k] for k in row]
            tube(edge,pp,1.96 if t==0 else 1.58,lambda t:tint('d6863e',PALE,.62+.33*cos(t*TAU*8)),lambda t:ww[round(t*n)%n],'Gold',8,loop=True)
        old=row
    m.create()
    edge.create(True)
def lining():
    m=Mesh('One-piece   /   fully lined',SILK,'Lining','Pelvis')
    # One opaque return runs continuously from front waist to rear waist.
    # The openings are cut on the bias and bound in gold.
    edge1=[];edge2=[]
    old=None
    for t in sample(110):
        d=cos(pi*t)
        frac=abs(d)**1.7
        z=801+208*frac
        w=8.4+184*abs(d)**1.63
        limit=table(TORSO,z)[0]+6
        w=min(w,limit)
        row=[]
        for q in sample(72):
            a=2*q-1
            x=w*a
            x0=abs(x)
            r,b,k,cy=table(TORSO,z)
            # The lower return bridges the moving thighs smoothly, then follows
            # the pelvis above. Tension keeps a clean bias edge in the hero pose.
            sign=-1 if d>0 else 1
            shoulder=smooth(846,918,z)
            high=(b if d>0 else k)+6.2
            low=118. if d>0 else 130.
            depth=mix(low,high,shoulder)*sqrt(max(.003,1-(x0/(r+12))**2))
            depth*=sqrt(max(0.,1.-exp(-(z-801)/8.8)))
            y=cy+sign*depth
            angle=atan2(x,(cy-y)*1.62)
            snug=1-.132*smooth(6,30,z-skirt(angle)+28*smooth(67,118,x0))
            v=V((x*snug,y*snug,z+3.4*a*a*smooth(855,801,z)))
            color=ramp([(0,'44265e'),(.21,'583373'),(.47,'75468f'),(.88,'c09bdc')],.26+.36*gauss(x,31)+.23*gauss(z-838-abs(x)*.71,12))
            row.append(m.add(v,color,weights('Pelvis','Thigh.'+('L' if x>=0 else 'R'),.36*smooth(978,825,z)*smooth(0,89,x0))))
        if old: m.join(old,row,loop=False,flip=True)
        old=row
        edge1.append(row[0]);edge2.append(row[-1])
    for edge in (edge1,edge2):
        tube(m,[m.points[i] for i in edge],1.48,GOLD,lambda t:m.weights[edge[round(t*(len(edge)-1))]],'Gold',6)
    m.create()
def point_on(x,z,back=False,offset=0):
    w=table(TORSO,z)[0]
    a=asin(clamp(x/w,-1,1))
    if back: a=pi-a
    return base(a,z)+radial(a)*offset
def finework():
    skin=next(o for o in objects if o.name.startswith('Opal   /'))
    hull=BVHTree.FromPolygons([v.co*1000 for v in skin.data.vertices],[p.vertices[:] for p in skin.data.polygons])
    m=Mesh('Gold cords • sweep • constellation embroidery',SILK,'Gold','Chest')
    for sg,side in SIDES:
        a=.91*sg;b=2.45*sg
        p,_=wrapshape(a,1);q,_=wrapshape(b,1)
        x=sg*105
        # Both straps turn over the shoulder in a continuous fine line.
        points=[p]
        for t in list(sample(23))[1:]:
            z=mix(p.z,1475,t);xx=mix(p.x,x,smooth(0,1,t))
            points.append(point_on(xx,z,offset=1.85+4*smooth(.19,0,t)))
        points+=path([points[-1],(x,-23,1481),(x,3,1483),(x,30,1480),point_on(x,1475,True,1.9)],12)[1:]
        for t in list(sample(27))[1:-1]:
            z=mix(1475,q.z,t)
            points.append(point_on(mix(x,q.x,t),z,True,offset=1.9+3*smooth(.82,1,t)))
        points.append(q)
        for i in range(1,len(points)-1):
            v,n,_,_=hull.find_nearest(points[i])
            if n is not None:
                points[i]=v+n*1.97
        for _ in range(2):
            points=[points[0]]+[points[i]*.6+.2*(points[i-1]+points[i+1]) for i in range(1,len(points)-1)]+[points[-1]]
        ws=[bodyweight(v) for v in points]
        tube(m,points,1.83,GOLD,lambda t:ws[round(t*(len(ws)-1))],'Gold',8)
        for k,v in ((0,p),(-1,q)):
            goldbead(m,v,3.8,ws[k],PALE,10,5)
            goldbead(m,v+Z*4.3,2.1,ws[k],GOLD)
    def decor(x):
        a=-.93-.24*cos(5.3*x)-.189*sin(x*9.67)
        t=.15+x*.74
        return a,t
    def stitch(a,t):
        p,c=wrapshape(a,t)
        return p+radial(a)*2.2
    curve=[stitch(*decor(t)) for t in sample(76)]
    weights_at=lambda t:drape(decor(t)[0],curve[round(76*t)].z)
    tube(m,curve,lambda t:.83*(.12+sin(pi*t)**.52),PALE,weights_at,'Gold',4)
    for j in range(19):
        t=.056+j*.048
        a,u=decor(t)
        s=1 if j%2 else -1
        delta=(.038+.037*(.5+.5*sin(j*14)))*s
        stem=[stitch(a+delta*q,u+(.021+.013*sin(j*3))*q) for q in sample(7)]
        w=weights_at(t)
        tube(m,stem,lambda t:.67*max(.08,1-t*t),PALE,w,'Gold',4)
        p=stem[-1]
        d=unit(stem[-1]-stem[-2])
        ext=perp(d,radial(a));lat=d.cross(ext)
        bead(m,p,(1.3,2.2,4.2 if j%3 else 5.9),PALE,w,'Gold',6,4,(ext,lat,d),True)
        goldbead(m,stitch(a+1.64*delta,u-.006),1.04,w,TRACE,6,3)
        if j%3==1: goldbead(m,stitch(a+1.12*delta,u+.044),1.7,w,PALE,6,4)
    def backline(t):
        a=-2.33+.47*cos(t*4.7+1.3)
        return a,.069+t*.394
    curve=[stitch(*backline(t)) for t in sample(54)]
    thread=lambda t:drape(backline(t)[0],curve[round(54*t)].z)
    tube(m,curve,lambda t:.8*(.08+sin(pi*t)**.54),GOLD,thread,'Gold',5)
    for j in range(13):
        t=.071+j*.072
        a,u=backline(t)
        delta=(.054+.014*sin(j*7.8))*(1 if j%2 else -1)
        stem=[stitch(a+delta*q,u+.022*q) for q in sample(5)]
        w=thread(t)
        tube(m,stem,lambda t:.66*(1-t*.9),PALE,w,'Gold',4)
        d=unit(stem[-1]-stem[-2])
        ext=perp(d,radial(a))
        bead(m,stem[-1],(1.1,2.,3.9),PALE,w,'Gold',6,4,(ext,d.cross(ext),d),True)
        if j%2: goldbead(m,stitch(a+1.7*delta,u-.006),1.35,w,GOLD,6,3)
    m.create(True)
def amethyst():
    m=Mesh('Ametrine   /   chain and pendant',JEWEL,'Gem','Chest')
    path_=[]
    for t in sample(160,True):
        a=t*TAU
        z=1501-92*max(0,cos(a))**1.84-6*max(0,-cos(a))**1.32
        radius=table(TORSO,z)[0]
        x=sin(a)*min(radius,52.)
        p=point_on(x,z,cos(a)<0,2.35)
        path_.append(p)
    weights_at=lambda t:spine(path_[round(t*160)%160].z)
    chain(m,path_,weights_at,1.24,6.,True)
    center=path_[0]
    goldbead(m,center,3.6,'Chest',PALE,n=11,k=6)
    gem=center-Z*20.6-Y*14.5
    gem.y=min(gem.y,point_on(0,gem.z,False,9).y,point_on(8,gem.z-10,False,7).y)
    name=bone('Drop.Neck',center,gem-Z*12,'Chest',-Y)
    tube(m,path([center,center-Y*6-Z*2.3,gem+Z*16+Y*4],11),1.23,PALE,'Chest','Gold',6)
    pendant(m,gem,(0,-1,.45),1.04,name)
    m.create(True)
    m=Mesh('Filigree   /   the left-hip butterfly',JEWEL,'Gold','Pelvis')
    p,c=wrapshape(GATHER,.018)
    out=unit((.62,-.78,.03))
    center=p+6.6*out+Z*2
    wing=bone('Charm.Brooch',center,center+Z*37,'Pelvis',out)
    butterfly(m,center,out,1.04,wing,True,-.10)
    drop=bone('Drop.Hip',center-Z*8,center-Z*49,wing,out)
    pendant(m,center-Z*30+out*6.,out,.88,drop)
    m.create(True)
def couture():
    for name,h,t,par in [('Skirt.L',(133,0,1020),(200,0,925),'Thigh.L'),('Skirt.R',(-133,0,1020),(-200,0,925),'Thigh.R'),
                         ('Skirt.Front',(0,-91,1020),(0,-127,900),'Pelvis'),('Skirt.Back',(0,106,1020),(0,141,900),'Pelvis')]:
        bone(name,h,t,par,X)
    lining()
    wrapdress()
    finework()
    amethyst()
