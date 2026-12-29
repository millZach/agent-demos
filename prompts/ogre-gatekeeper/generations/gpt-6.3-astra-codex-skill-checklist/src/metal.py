M.cat='pauldron'
armor='Mantle'
def pauldron(a,t,ext=0):
    # ridged, dished patch with recurved lip and brass fasteners
    phi=(a-.5)*pi*(1.04+.041*cos(pi*t))
    c=cos(phi);b=abs(sin(phi))
    rim=max(g(t,.034,.06),g(t,.961,.05),g(a,.022,.031),g(a,.978,.031))
    x=88+103*t+23*sin(pi*t)+b**3.4*(-15-43*t)
    y=23+sin(phi)*(86+10*sin(pi*t)-1*t**3)
    h=44+108*t-26*sin(t*pi)+((70-52*t)*(1-c)) +7*b**6*g(t,.64,.26)
    h+=-3*sin(t*3*pi)*b**4
    N=unit(A([.36+.82*t,sin(phi)*1.24,-c]))
    return A([x,y,h])+N*(rim*4.9+ext)
samp=[0,.015,.036,.064,.09,.135,.19,.25,.31,.38,.44,.5,.56,.62,.69,.75,.81,.865,.91,.936,.964,.985,1]
cross=[0,.027,.061,.10,.17,.27,.38,.5,.63,.74,.83,.9,.94,.975,1]
def plate(e):return A([[pauldron(a,t,e) for a in samp] for t in cross])
surface(plate(1),plate(-6),'plate',armor,d=1.35,rim='oldiron')
for a,t,r in [(a,.048,4 if a in [.027,.973] else 2.6) for a in [.027,.13,.245,.36,.5,.64,.755,.87,.973]]+[(a,.956,3.1) for a in [.033,.175,.32,.5,.68,.825,.967]]+[(a,t,2.8) for a in [.024,.976] for t in [.29,.56,.76]]:
    p=pauldron(a,t,1);n=unit(pauldron(a,t,3)-p)
    tack(p,n,r,armor,'brass')
# fluted knee boss
M.cat='buckles'
def boss(p,n,r,aspect,tag,mat='boss',nstud=8):
    x,y,z=orient(n)
    disc(p,z,[(-.15*r,0),(-.15*r,.91*r),(-.075*r,r),(.025*r,r),(.064*r,.97*r),(.069*r,.81*r),(.025*r,.787*r),(.08*r,.747*r),(.215*r,.59*r),(.291*r,.33*r),(.32*r,0)],mat,tag,24,d=1.5,aspect=aspect)
    for a in tau*seq(nstud)[:-1]+.06:
        tack(p+z*r*.066+(x*sin(a)+aspect*y*cos(a))*r*.89,z,r*.073,tag,'brass')
boss(A([-113,-61,527]),[-.1,-1,.01],42,.89,'Guard')
boss(A([10,-124,365]),[.02,-1,.24],33,.925,'belt','clasp',6)
# chest buckle frame and prong
def frame(center,X,Y,w,h,r,th,tag,mat='oldiron'):
    points=[]
    for i in range(4):
        a=pi*.5*i+pi/4
        for t in np.linspace(a-pi/4,a+pi/4,4):
            points.append(center+X*(np.sign(cos(a))*(w-r)+r*cos(t))+Y*(np.sign(sin(a))*(h-r)+r*sin(t)))
    tube(points,th,mat,tag,7,1.16,closed=True)
bc=front_sash(190,sashx(190,True),True,12)
X=unit(A([.74,-.07,.69]));Y=unit(A([-.69,-.13,.74]));N=unit(np.cross(X,Y))
frame(bc,X,Y,19.7,15.9,4.1,3.45,'sash')
tube([bc+Y*-18+N*3,bc-Y*6+N,bc-Y*3],1.95,'oldiron','sash',7)
tack(bc+Y*6,N,2.35,'sash')
for i in range(16):
    a=tau*i/16
    if i in [0,2,6,10,14]:continue
    p=girth(a,0,3.5);n=unit(girth(a,0,5.5)-p)
    disc(p,n,[(-2,0),(-2,5.7),(.8,5.7),(2.2,4.54),(2.6,0)],'oldiron','belt',10,d=1.24)
for s in [-1,1]:
    a=s*.842
    p=girth(a,0,4);n=unit(girth(a,0,9)-p);x=unit(A([cos(a)*s,sin(a)*s,0]));z=A([0,0,1])
    # keeper straps looped around hardware
    G=[]
    for u,e in [(-10,0),(-10,2.4),(-8,4.6),(0,4.6),(8,4.6),(10,2.4),(10,0),(0,0),(-10,0)]:
        G.append([p+n*(v+e)+z*h+x*u for h,v in [(-18,-10),(-24,-5),(-23,5),(-18,8),(10,9),(18,11),(25,10),(28,4),(24,0),(18,-2),(16,-5),(-18,-10)]])
    add(G,'keeper','belt',d=1.4)
    tack(p+n*13-z*11,n,2.3,'belt')
    ring=p+n*12.1+z*31
    if s>0:
        ring[0]-=2
        anchor=ring.copy()
        chain(ring,n,22.2,3.1,'Keys',aspect=1.075)
    else:
        ring[2]-=6;hook=ring.copy()
        chain(ring,n,16.5,2.9,'Lantern',aspect=1.03)
M.cat='keys'
for k in [-1,0,1]:
    origin=anchor+A([k*12,-9,21-2*abs(k)])
    chain(origin,[.92,-.32,0],8.7,2.66,'Keys',n=12,m=5)
    axis=unit(A([k*.21,-.035,1]))
    disc(origin,axis,[(6,0),(6,5),(10,5),(12,3.55),(55-6*abs(k),4),(60-6*abs(k),5.3),(64-6*abs(k),4.4),(65-6*abs(k),0)],'oldiron','Keys',9,d=1.24)
    X=unit(A([-1,.1,k*.21]));Y=unit(np.cross(X,axis))
    base=origin+axis*(50-6*abs(k))
    for depth,width,z in [(6,6.8,3.4),(11,8.3,-4)]:
        p=base+X*depth+axis*z
        box=A([[p+X*u*width+Y*j*2.45+axis*i*2.9 for i in [-1,1]] for j in [-1,1] for u in [1]])
        surface(box,box-2*X*width,'oldiron','Keys')
M.cat='lantern'
L=hook+A([-4,-18,10])
# suspended from a pivot pin
tube([hook+[0,2,11],L],3.7,'oldiron','Lantern',8)
def lathe(c,profile,mat,n=12,d=1.3):
    add([circle(c+[0,0,h],[r,0,0],[0,r,0],n) for h,r in profile],mat,'Lantern',d=d)
lathe(L,[(-8,0),(-6,7),(0,8),(6,7),(7,12),(11,12),(12,9),(23,29),(24,33),(29,33),(31,29),(31,0)],'hood',16)
lathe(L,[(28,0),(28,26.2),(78,26.2),(78,0)],'glass',8,1.7)
for t in seq(8)[:-1]*tau:
    of=A([sin(t),cos(t),0])*27.7
    tube([L+of+[0,0,29],L+of+[0,0,75]],2.56,'oldiron','Lantern',6)
lathe(L,[(71,0),(71,29),(72,32),(78,32),(80,28),(81,20),(81,0)],'oldiron',16)
chain(L+[0,0,51],[0,0,1],27.8,1.57,'Lantern',n=8,m=5)
for t in seq(8)[:-1]*tau:
    n=A([sin(t),cos(t),0])
    p=L+28.2*n+[0,0,52]
    tack(p,n,1.75,'Lantern')
print('hook/anchor',hook,anchor)

# A leather pad between hard metal and a flexing joint
M.cat='lining'
disc([-113,-57,528],[-.1,-1,.01],[(-15,0),(-15,33),(-11,39),(-6,41),(0,41.8),(3.4,39),(4.4,0)],'lining','Guard',16,d=.85,aspect=.86)
def pauldronlining():
    inner=[];outer=[]
    for t in [.07,.37,.66,.93]:
        inner.append([pauldron(a,t,-20) for a in np.linspace(.049,.951,11)])
        outer.append([pauldron(a,t,-5) for a in np.linspace(.049,.951,11)])
    surface(A(outer),A(inner),'lining','Mantle',d=.76)
pauldronlining()
for s in [-1,1]:
    for i,(h0,tilt,phase,a) in enumerate([(293,5,.2,.62),(309,3,2.6,1.9),(329,3,.5,.35),(345,3.9,3.8,1.88),(361,3,.9,1.02)]):
        h=h0+sin(a+phase)*tilt
        spec=[np.interp(h,armspec[:,2],p) for p in armspec.T]
        p=armring(s,spec,a,4.45)
        tack(p,unit(p-xyz(s,*spec[:3])),1.81,'arm'+side(s),'brass')

# Narrow rear belt keepers to hold the long end against the belt
M.cat='buckles'
for s in [-1,1]:
    a=pi-s*.81
    def keeperpt(t,r,e):return girth(a+t/142,r,e)
    kp=[]
    for u in [-8,-5.5,5.5,8]:
        kp.append([keeperpt(u,z,r) for z,r in [(18,-4),(22,2),(18,7),(-15,7),(-21,3),(-17,-4),(18,-4)]])
    K=A(kp)
    add(np.vstack([np.tile(K[0].mean(0),(1,7,1)),K,np.tile(K[-1].mean(0),(1,7,1))]),'keeper','belt',d=1.3)
    tack(keeperpt(0,-10,7),[sin(a),-cos(a),0],2.2,'belt','brass')
