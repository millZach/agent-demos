"""A dry lake, weathered sandstone and open sky, grown from the ground up."""
sunvec=norm((1,.316,.258))
m=world
t=coords(m,'Generated')
elev=parts(m,t)[2]
sky=color(m,elev,[(0,(1.85,1.11,.58)),(.084,(1.41,1.02,.69)),(.24,(.246,.465,.69)),(.57,(.059,.194,.344)),(1.,(.035,.103,.26))])
curls=noisy(m,vec(m,'MULTIPLY',t,(2.1,2.1,10.)),3.1,7,.58,.35)
air=color(m,curls,[(.4,(0,0,0)),(.53,(.012,.012,.012)),(.7,(.67,.67,.67))])
sky=blend(m,air,sky,(1.75,1.44,1.21))
dot=vec(m,'DOT_PRODUCT',t,sunvec)
for n,c in [(11,(.48,.234,.074)),(62,(1.96,.833,.217)),(880,(4.2,1.9,.43)),(68000,(160,114,51))]:
    x=mathnode(m,'POWER',mathnode(m,'MAXIMUM',dot,0),n)
    sky=blend(m,x,sky,c,'ADD')
lp=node(m,'LightPath')
rays=mathnode(m,'MAXIMUM',lp.outputs['Is Camera Ray'],lp.outputs['Is Glossy Ray'])
bg=node(m,'Background');put(m,bg,'Color',blend(m,rays,(.231,.315,.403),sky))
put(m,m.node_tree.nodes.get('World Output'),'Surface',bg.outputs[0])
sun=light('Low amber sun','SUN',sunvec,(0,0,0),(1.,.637,.342),8.3,.033)
# Multi-scale eroded soil. The middle is a flat patch of playa below the fruit.
m=mat('Sun-cracked alluvium',rough=.91)
p=coords(m)
base_co=vec(m,'MULTIPLY',p,(1.8,.52,1))
sl=blend(m,.48,noisy(m,p,.89,7,.66,.2),noisy(m,base_co,5.8,4,.6,1.2))
sand=color(m,sl,[(.17,(.155,.067,.022)),(.398,(.248,.115,.041)),(.555,(.489,.266,.095)),(.83,(.663,.445,.245))])
gr=noisy(m,p,128,3,.72)
sand=blend(m,.37,sand,color(m,gr,[(.32,(.18,.13,.14)),(.7,(1.43,1.32,1.23))]),'MULTIPLY')
setbs(m,'Base Color',sand)
bump(m,blend(m,.38,noisy(m,p,28,4),gr),.013,.71)
haze(m,.012)
groundmat=m
def relief(x,y):
    z=.41*sin(.37*x+.135*y)+.26*sin(.557*y+.22*x)+.3*cos(.7*y-.21*x)
    z+=.062*sin(1.15*x-.85*y)+.05*cos(.82*y+1.7*x)+.021*cos(4.1*x-1.3*y)
    z+=.065*cos(1.33*x+.69*y)*sin(.3*x-.62*y)
    z=.036+z*ss(1.3,13,abs(y))
    z+=.046*sin(.31*x)+.023*cos(.51*x+.46*y)
    z+=ss(5,21,abs(y))*(1.6+1.37*sin(.15*y+.137*x)+.76*sin(.37*x-.22*y))
    z*=ss(3.8,7,max(abs(x),abs(y))) * ss(.4,1.85,max(abs(x+35.6)*.75,abs(y)))
    # A scalloped earth bank well behind the fruit.
    z+=exp(-((x-7.25-.41*sin(y*1.61))*.53)**2)*(1.435+.17*sin(.8*y)+.142*cos(2.6*y))
    return z
vs=[];fs=[]
nx=386;ny=228
for i in range(nx+1):
    for j in range(ny+1):
        x=(i/nx-.5);x=x*(86+abs(x)*143)-14
        y=(j/ny-.5);y=y*(30+abs(y)*206)
        x+=rnd(-.065,.065);y+=rnd(-.046,.046)
        z=relief(x,y)+rnd(-1,1)*(.0014+ss(.7,3,abs(y))*.047+ss(4,9,x)*.096)
        vs.append((x,y,z-.002))
        if i<nx and j<ny:
            a=i*(ny+1)+j
            fs.append((a,a+ny+1,a+ny+2,a+1))
terrain=mesh('Dry lake basin',vs,fs,groundmat,smoothly=True)
# Ragged spires rising from talus, with the occasional detached pillar.
m=mat('Iron-rich wind cut strata',rough=.82)
p=coords(m)
s=noisy(m,vec(m,'MULTIPLY',p,(.046,.046,1.2)),1.1,6,.57,.44)
sl=noisy(m,p,.46,6,.66,.29)
cl=color(m,blend(m,.49,sl,s),[(.19,(.058,.021,.016)),(.42,(.128,.045,.016)),(.62,(.395,.137,.047)),(.76,(.655,.373,.146))])
setbs(m,'Base Color',cl)
bump(m,blend(m,.66,s,sl),.34,.86)
haze(m,.0065,(1.034,.645,.4))
cliff=m
vs=[];fs=[]
def mesa(x,y,rx,ry,h,ecc):
    n=68
    seed=rnd(0,tau)
    span=rnd(.38,.72)
    b=len(vs)
    lumps=[rnd(-1,1) for _ in range(n)]
    for k,(z,breadth) in enumerate([(-.22,1.46),(.13,1.15),(.33,.82),(.5,span),(.559,span*.93),(.65,span*.91),(.748,span*.91),(.89,span*.83),(.95,span*.77),(.99,span*.72),(1.,span*.22),(1.,.001)]):
        for j in range(n):
            a=tau*j/n
            radial=1+ecc*(.091*cos(a*3+seed)+.077*sin(a*7+seed)+.034*cos(a*14-seed)+.037*lumps[j]+rnd(-.042,.042))
            rr=breadth*radial
            dx=cos(a);dy=sin(a)
            dx=math.copysign(abs(dx)**.69,dx);dy=math.copysign(abs(dy)**.69,dy)
            dz=(.026*sin(a*3+seed)+.017*cos(9*a+seed)+.021*lumps[j]+rnd(-.018,.018)) if k<10 else .003
            vs.append((x+rx*rr*dx,y+ry*rr*dy,h*(z+dz)))
            if k:
                i=b+(k-1)*n+j;l=b+(k-1)*n+(j+1)%n
                fs.append((i,l,l+n,i+n))
for j in range(69):
    a=tau*j/69
    b=rnd(69,119) if cos(a)<-.15 else rnd(62,115)
    mesa(-10+b*cos(a),b*sin(a),rnd(6,26),rnd(6,24),rnd(4,16)*(.49 if 0<a<.64 else 1),rnd(.66,1.6))
for x,y,rx,ry,h in [(42,14,11,14,6.73),(46,-13,15,10,13),(35,-8,4,3.2,11.3),(38,24,4.1,6.3,10.6),(49,28,2.88,3.1,16),(12,26,13,5,7),(-5,36,8,6,10),(-26,38,4.4,4.8,13),(-30,38,1.6,3.2,12),(29,3,3.6,2.3,5.5),(-52,13,7,13,8),(-64,-16,8,6,12)]:
    mesa(x,y,rx,ry,h,.94)
ranges=mesh('Ancient volcanic plugs and escarpments',vs,fs,cliff)
ranges.visible_shadow=False
# Hand-scattered angular gravel and scattered larger igneous boulders.
stones=[]
for name,c0,c1 in [('flint',(.061,.027,.015),(.239,.156,.086)),('ochre',(.182,.065,.018),(.462,.245,.114)),('shale',(.108,.061,.044),(.312,.184,.083)),('chalk',(.241,.147,.072),(.604,.422,.256))]:
    m=noise_mat(name,c0,c1,17,156,.005,.86)
    haze(m,.01)
    stones.append(m)
vs=[];fs=[];ms=[]
def boulder(x,y,z,r,ma):
    start=len(vs)
    ry=r*rnd(.48,1.22);rz=r*rnd(.22,.76)
    n=6 if r<.074 else 10
    twist=rnd(-1,1)
    for k in range(3):
        for j in range(n):
            a=tau*j/n+twist+.18*k
            rr=rnd(.71,1.17)*[1,.94,.537][k]
            vs.append((x+cos(a)*r*rr,y+sin(a)*ry*rr,z+rz*([-.47,.29,.83][k]+rnd(-.18,.18))))
            if k:
                i=start+(k-1)*n+j;l=start+(k-1)*n+(j+1)%n
                fs.append((i,l,l+n,i+n));ms.append(ma)
    fs.append(tuple(range(start+n*2,start+n*3)));ms.append(ma)
for i in range(8450):
    if i<3400:
        x,y=rnd(-44,9),rnd(-15,15)
        size=.031+.42*rng.random()**3
        if abs(y)<2.5:size*=.23
    elif i<6480:
        x,y=rnd(-39,-32),rnd(-2,2);size=.002+.056*rng.random()**3
    else:
        x,y=rnd(-2.5,3),rnd(-2.6,3);size=.001+.042*rng.random()**4
    if x*x+y*y<.055:continue
    boulder(x,y,relief(x,y),size,rng.randrange(4))
stones_obj=mesh('Gravel and sun-baked basalt',vs,fs,stones,mids=ms)
# Dry bunch grasses and yucca rosettes.
leaf=[]
for i,c in enumerate([(.161,.125,.037),(.258,.166,.059),(.408,.279,.104),(.558,.425,.212),(.099,.114,.043)]):
    m=mat('Frayed blade %d'%i,c,.79)
    setbs(m,'Sheen Weight',.16)
    haze(m,.012)
    leaf.append(m)
vs=[];fs=[];ms=[]
def plant(x,y,h,spike):
    z=relief(x,y)-.017
    for j in range(rng.randrange(16,50)):
        a=rnd(0,tau);r=rnd(.32,1.27)*h
        A=cos(a);B=sin(a)
        u=rnd(.08,1.19);bias=rnd(-.18,.18)
        ma=rng.choice([0,1,4,4,2] if spike else [0,1,1,2,3])
        width=r*rnd(.011,.035) if spike else r*rnd(.006,.018)
        root=rnd(0,.14)*h
        for t in (0,.38,.72,1):
            d=root+r*u*t
            xx=x+A*d+t*bias*r
            yy=y+B*d
            zz=z+r*(1.1*t-.46*u*t*t*(.42 if spike else 1.56))
            w=width*(1-t*t*.99)
            i=len(vs)
            vs.extend([(xx+w*B,yy-w*A,zz),(xx-w*B,yy+w*A,zz)])
            if t:fs.append((i-2,i-1,i+1,i));ms.append(ma)
for i in range(766):
    if i<679:x,y=rnd(-47,19),rnd(-12,12)
    elif i<719:x,y=rnd(-38,-32),rnd(-2.5,2)
    else:x,y=rnd(-3,4),rnd(-2.8,2.8)
    if abs(y)<1.0 and -38<x<4:continue
    plant(x,y,.067+rng.random()**2*.64,rng.random()<.22)
for x,y,h in [(-37.2,1.15,.47),(-35.81,-.84,.34),(-34.6,1.12,.29),(-1.12,.94,.29),(.98,.46,.32),(.84,-1.12,.25),(-.89,-1.55,.18)]:
    plant(x,y,h,True)
grasses=mesh('Sun-bleached bunchgrass and yucca',vs,fs,leaf,mids=ms)

