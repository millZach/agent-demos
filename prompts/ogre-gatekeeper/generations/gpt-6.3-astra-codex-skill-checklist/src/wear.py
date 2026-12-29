M.cat='hide'
# flanged strip profile ordered around an oval
def strap(fun,w,tag,mat='leather',n=32,d=1.1,**meta):
    profile=[(-.9,-.8),(-1,.32),(-.94,.86),(-.72,1),(0,1.1),(.72,1),(.94,.86),(1,.32),(.9,-.8),(-.9,-.8)]
    add([[fun(t,u*w*.5,3.3*v) for t in tau*seq(n)] for u,v in profile],mat,tag,d=d,width=w,**meta)
def girth(a,z=0,e=0):
    # follows the sloping belly
    h=332+33*max(0,cos(a))**3-10*max(-cos(a),0)+z
    rx=142+e+.11*z;ry=(122 if cos(a)>0 else 119)+e-.08*z
    y=4-cos(a)*ry+min(0,z)*.16*max(0,cos(a))
    return A([rx*sin(a)+2,y,h+4*sin(a)])
strap(girth,40,'belt','belt',48,d=1.17)
# baldric closely fitted along the front and rear of chest
def sashx(h,front):
    return np.interp(h,[35,59,97,132,170,209,257,302,346],[78,94,101,81,52,10,-47,-88,-113] if front else [79,92,95,74,35,-3,-44,-80,-110])
def front_sash(h,x,front=True,b=3):
    y=surf_y(x,h,front)
    if front:
        y=min(y,-52-6*g(h,140,50)-28*g(h,305,60))
    return A([x,y+(-1 if front else 1)*b,h])
for front in [True,False]:
    rows=[]
    for u,v in [(-1,-.65),(-1,.32),(-.95,.98),(-.74,1),(-.32,.95),(0,1),(.32,.95),(.74,1),(.95,.98),(1,.32),(1,-.65),(0,-.65),(-1,-.65)]:
        pts=[]
        for h in np.linspace(76,340 if front else 328,33):
            x=sashx(h,front)
            dh=np.clip((sashx(h+5,front)-sashx(h-5,front))/10,-1,1)
            dx=18.4*u/sqrt(1+dh*dh)
            pts.append(front_sash(h-dh*dx,x+dx,front,3.4+3.25*v))
        rows.append(pts)
    P=A(rows)
    # cap both ends
    add(np.concatenate([np.tile(np.mean(P[:,0],axis=0),(13,1,1)),P,np.tile(np.mean(P[:,-1],axis=0),(13,1,1))],axis=1),'sash','sash',d=1.5,front=front)
for s in [-1,1]:
    def wrap(a,z,e):
        spec=[np.interp(h+z+sin(a+phase)*tilt,armspec[:,2],p) for p in armspec.T]
        spec[2]=h+z+sin(a+phase)*tilt
        return armring(s,spec,a,e+1.5)
    for h,tilt,phase,w in [(293,5,.2,17.7),(309,3,2.6,15.8),(329,3,.5,16.2),(345,3.9,3.8,15.7),(361,3,.9,16.2)]:
        strap(wrap,w,'arm'+side(s),n=22)
    if s<0:
        for h in (510,545):
            def knee(a,z,e):
                return legpt(s,h+z-8*sin(a),a,e+1.5)
            strap(knee,16,'leg'+side(s),n=22)
M.cat='cloth'
# torn overlapping panels around the waist. Sharp tears, multiple depths, folded ridges.
def hem(a,layer):
    a=abs((a+pi)%(tau)-pi)
    if layer==0:return 453+132*g(a,0,.26)+91*g(a,pi,.28)+51*g(a,pi/2,.41)+10*cos(10*a)
    return 478+76*g(a,0,.25)+72*g(a,pi,.28)+29*g(a,pi/2,.34)+20*sin(9*a+1)
def kiltpoint(a,h,layer,add=0):
    t=sat((h-344)/139)
    # rounded hips taper toward central tabard
    wave=(5.5*cos(18*a+sin(a*7)-.011*h)+3.4*cos(29*a+.016*h)+1.6*sin(39*a-.021*h))
    r=131+27*t+layer*6+add+wave*(.23+t*.77)
    b=114+9*t+layer*6+add+wave*(.18+t*.78)
    z=max(h-477,0)
    depth=(b-z*.27*g(a%pi,0,.55)-z*.27*g(a%pi,pi,.55))
    recess=1-smooth((h-girth(a)[2]-10)/30)
    r=mix(r,min(135,r-4),recess);depth=mix(depth,min(113,depth-7),recess)
    return A([r*sin(a),4-depth*cos(a),h])
def ragged(a0,a1,tip,layer,div,seed,tag='cloth'):
    rng=np.random.default_rng(seed);rows=[]
    for i in range(div+1):
        t=i/div;a=mix(a0,a1,t);z0=girth(a)[2]-11
        dip=(1-abs(2*t-1)**1.43)
        h=tip-(1-dip)*(26+seed%29)+rng.uniform(-11,9)
        if i%3==1:h-=rng.uniform(7,20)
        if i%5==3:h+=rng.uniform(6,18)
        if i==div//2:h=tip
        aa=rng.uniform(-.016,.016)
        pts=[]
        for k,q in enumerate([0,.25,.51,.75,.9,.97,1]):
            z=mix(z0,h,q)-g(q,.9,.07)*2
            u=a+aa*q+.014*sin(a*7.8+q*4.54)*q
            if k>=5:u+=rng.uniform(-.011,.011)
            pts.append(kiltpoint(u,z,layer,2.55*sin(pi*t)+g(q,1,.16)*(2.25*sin(9*i)+1.9)))
        rows.append(pts)
    # two-sided fabric in game
    add(A(rows).transpose(1,0,2),'cloth',tag,d=1,layer=layer,seed=seed)
# under-layer closes around hips
P=[]
for t in [0,.25,.48,.72,.88,1]:
    P.append([kiltpoint(a,mix(girth(a)[2],hem(a,0)-16+6*sin(a*24.0),t),-.48) for a in seq(88)*tau])
add(P,'cloth','cloth',d=.82,seed=12,layer=0)
for i,tip in enumerate([601,497,493,487,520,516,493,502,557,590,520,494,515,525,530,480,482,501]):
    a=tau*i/18
    ragged(a-.193,a+.193,tip,.05,13,101+i)
for i,tip in enumerate([550,455,473,492,508,487,455,467,483,524,455,470,479,494,493,487,475,447]):
    a=tau*i/18+.035
    ragged(a-.21,a+.21,tip,.95 if i%2==0 else .66,18 if i in [0,9] else 12,24+i)
# raised nodes on shoulders and forearms
M.cat='skin detail'
def wart(p,N,r,c='wart',tag='trunk'):
    x,y,z=orient(N)
    egg(p,(r,r*.84,r*.74),c,tag,8 if r>4 else 6,5 if r>4 else 4,1.38,axes=[x,y,z])
def armwart(s,h,a,r):
    spec=[np.interp(h,armspec[:,2],q) for q in armspec.T]
    P=armring(s,spec,a,-.4)
    N=unit(P-xyz(s,*spec[:3]))
    wart(P,N,r,tag='arm'+side(s))
for h,t,r in [(118,.38,3.95),(130,.48,3.4),(142,.31,2.6),(129,.65,3.2),(125,1.25,9.3),(128,.95,7.3),(137,.69,10.3),(148,.71,4.3),(144,.39,3.2),(137,1.01,4.2),(153,1.06,5.7),(159,.94,4.8),(161,.61,3.1),(122,1.94,5.2),(134,1.85,6.3),(145,2.1,10.4),(154,2.19,4.5),(149,1.92,4.6),(164,1.42,7.6)]:
    armwart(-1,h,t,r)
for s in [-1,1]:
    for h,t,r in [(257,1.34,7.7),(268,1.25,5.8),(256,1.09,3.2),(245,1.21,2.7),(253,1.56,3),(220,1.84,6.6),(207,1.53,2.8),(198,1.24,2.3)]:
        armwart(s,h,t,r)
    # chest
    x=s*79+1;h=203+s*2
    N=unit(A([.5*s,-1,.45]))
    disc([x,surf_y(x,h),h],N,[(-2,0),(-2,10),(.6,8),(2,6),(1.6,4.6),(2,3.6),(3.1,1.8),(3.2,0)],'chest','trunk',12,1.35)
for x,h,r in [(-61,182,4.5),(-54,169,1.6),(57,227,2.4),(65,238,2.6),(62,254,3.1)]:
    wart(A([x,surf_y(x,h),h]),[x*.006,-1,-.08],r,'spot')
for h,a,r in [(61,-2.4,6),(69,-2.2,8.6),(78,-2.31,4.1),(93,-2.34,3.1),(72,-2.13,4),(53,-2.8,4)]:
    wart(torso(h,a),[sin(a),-cos(a),-.77],r)

