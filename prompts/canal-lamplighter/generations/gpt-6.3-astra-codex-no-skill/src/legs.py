group('07   Charcoal • breeches')
a=mark()
def legW(p):
    return weigh([(318,'Hips'),(392,'Thigh.L'),(508,'Thigh.L'),(577,'Shin.L')],p.z)
pants=[(331,31,1,26,32),(371,36,1,31,39),(417,40,1,32,42),(471,47,0,34,41),(510,53,-2,34,42),(541,57,-4,35,42),(565,60,0,36,41),
(587,62,6,34,38),(605,66,10,31,35),(614,68,11,34,37),(627,70,11,39,40),(635,70,10,36,37),(643,71,10,30,32),(649,72,10,26,30),(653,72,10,26,29),(658,72,10,22,25),(668,72,10,18,20)]
def creases(p,u,t,r):
    h=p.z
    if h>550:
        p.z+=(6*sin(t+1.1)+3.2*sin(3*t+1)+3*cos(2*t+u*19))*sin((h-545)*.026)
        p.z+=5*sin(t*2-.34)*exp(-((h-637)/12)**2)
        p.x+=sin(t*4+u*16)*1.3
    return p
def cloth(u,t,p):
    h=p.z;f=(1-.4*exp(-((h-645+8*sin(t)-2*sin(2*t))/5)**2)-.26*exp(-((h-604-9*sin(t+.1))/6)**2))
    return mul(trouser,f*(.82+.19*sstep((h-534)/55)))
stack(pants,cloth,legW,18,fun=creases,style=lambda u,t,p:uv(848.5+162.5*sin(t),1822+1.37*max(0,p.z-530)),shade=.29)
stack([(652,72,10,23,27),(657,72,10,23.4,27),(664,72,10,22,25),(665,72,10,20,22)],'322a34','Shin.L',16)
mirror(a)
group('08   Walnut • laced boots')
a=mark();s='Shin.L';ft='Foot.L'
def shoeW(p):return weigh([(723,s),(739,s),(760,ft)],p.z)
shaft=[(658,72,9,22.2,26.2),(660,72,9,23.4,27.8),(665,72.5,9,22.8,27.2),(683,74,9,20.7,24.6),(704,75.5,8.5,17.8,22.5),(721,76,7.5,16.4,21.9),
(729,76,7,17.3,22.1),(734,76,6,16.3,21),(740,76,5,18,23),(744,76,6,17.1,21.7),(751,76.6,5,18.5,25.8),(757,77,1,19,30),(766,78,-6,19.2,35.5),(771,78,-8,18.4,37)]
def bootco(u,t,p):return mul(boot,.94+.095*sin(t*3-.66)+.075*cos(t*4)-.31*exp(-((p.z-735+cos(t)*4)/2.75)**2))
def worn(p,u,t,r):
    p.z+=2.9*sin(2*t+.5)*exp(-((p.z-736)/9)**2)
    return p
def seamless(p,u,t,r):
    h=p.z
    f=sstep((h-742)/20)
    q=worn(p.copy(),u,t,r)
    r2=V((r[1]+r[3]*math.copysign(abs(sin(t))**.64,sin(t)),r[2]-r[4]*math.copysign(abs(cos(t))**.64,cos(t)),h))
    return q.lerp(shoe(r2,u,t,r),f)
def bootColor(u,t,p):
    return mix(bootco(u,t,p),mix('80503c','704131',sstep((p.z-767)/15)),sstep((p.z-747)/16))
stack([(657,72,9,21,26),(658.3,72,9,24.1,28.95),(661,72,9,24.05,28.85),(662,72,9,23.8,28.1)],hide,s,18)
def lacept(h,x=0,d=.8):
    _,cx,cy,rx,ry=findrow(shaft,h)
    return V((cx+x,cy-ry*sqrt(1-(x/rx)**2)-d,h))
sheet([[lacept(q[0],x,1.35) for x in [-8,-4,0,4,8]] for q in shaft],lambda u,t,p:mix(hide,'64392c',sin(t*pi)),shoeW)
for d in [-1,1]:
    tube([(*lacept(q[0],d*8,1.55),1) for q in shaft],hide,shoeW,4,axis='auto')
tube([(q[1],q[2]+q[4]-.22,q[0],.9) for q in shaft[:10]]+[(76,28.5,748,.85),(75,29.75,753,.65),(74.65,30.8,757,.19)],hide,shoeW,4,axis='auto')
levels=[671,687,700,713,726,738,749,761]
for i,h in enumerate(levels):
    for d in [-1,1]:
        v=lacept(h,d*8,2.36)
        ball(v,(1.85,.96,1.86),brass,shoeW,5,3)
        if i==0:continue
        prev=lacept(levels[i-1],-d*8,2.43)
        mid=lacept((h+levels[i-1])/2,0,3.55+d*.73)
        stroke([v,mid,prev],.95,'be8763' if d<0 else 'c99771',shoeW,4)
for d in [1,-1]:
    stroke([lacept(h,d*x,y) for h,x,y in [(672,0,5),(668,10,4),(673,16,4),(682,17,4),(686,13,4),(683,8,5),(672,2,6)]  ],1.26,'b78060',s,4,2)
    stroke([lacept(h,d*x,y) for h,x,y in [(672,.4,6),(678,3,6),(689,5,5),(696 if d>0 else 691,3,5)]],1.1,'c88f6f',s,5,2)
ball(lacept(672,0,6),(3.4,2.6,3.1),'a36d52',s,7,4)
# shoe forepart, welt and sole
def shoe(p,u,t,r):
    f=cos(t)
    p.x+=-p.y*.081
    p.z-=4*sstep((p.y+25)/38)
    p.x=r[1]+(p.x-r[1])*(1+.084*f-.095*exp(-((p.y+7)/13)**2))
    return p
upper=[(743,76,3,14,19),(751,76,1.25,17.8,28.1),(759,76,-10,19,41.5),(764,76,-16,20.5,49),
(767,76,-19,22,51),(773,76,-19,23,54),(780,76,-19,23.8,54.4),(784,76,-19,23.2,54.4)]
stack(shaft[:10]+upper[1:],bootColor,shoeW,18,fun=seamless)
stack([(781.2,76,-19,23.5,54),(783.4,76,-19,24.8,55.1),(786,76,-19,25,55.2),(790,76,-19,25,55.2),(792.8,76,-19,24,54.1)],
    lambda u,t,p:mix('3a201a','603b2d',.89*sin(pi*u)),ft,18,powr=.64,fun=shoe,shade=.34)
stack([(782,74,17,18,18),(784,74,17,18.2,18.3),(792.4,74,17,17.4,17.7),(793,74,17,16.8,17.2)],hide,ft,14,powr=.48)
# Rounded toe seam and warm highlight
def upoint(h,t,delta=.0):
    row=findrow(upper,h);_,cx,cy,a,b=row
    p=V((cx+(a+delta)*math.copysign(abs(sin(t))**.64,sin(t)),cy-(b+delta)*math.copysign(abs(cos(t))**.64,cos(t)),h))
    return shoe(p,0,t,row)
stroke([upoint(762+20*(abs(t)**3),t*1.28,.36) for t in [i/8 for i in range(-8,9)]],.79,'4b2a21',ft,4)
sheet([[upoint(h,t,.53) for t in [lo,(lo+hi)*.5,hi]] for h,lo,hi in [(767,-.2,-.19),(768,-.37,-.08),(769,-.39,.02),(770,-.28,-.08),(770.5,-.15,-.13)]],'a4674b',ft)
mirror(a)
