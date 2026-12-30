group('04   Midnight • tunic')
def torsoW(p):return weigh([(180,'Chest'),(220,'Chest'),(259,'Spine'),(275,'Spine'),(309,'Hips')],p.z)
body=[(150,0,0,18,19),(155,0,.5,23,24),(161,0,1,37,25.5),(166,0,2,55,29),(172,0,1,62,31),(183,0,1,62,34),
 (198,0,-2,57,40.5),(207,0,-5,54.3,46.7),(216,0,-7.7,52.6,51.4),(223,0,-8.6,51.4,51.6),
 (231,0,-8,48.9,49),(240,0,-6.5,45,44),(246,0,-5,43,41),(260,0,-2,40.3,39),(270,0,-1,39,38),
 (277,0,-1,42,39.6),(282,0,-1,43,40),(288,0,-1,41.5,39),(306,0,0,42,39)]
def shape(p,u,t,r):
    h=p.z;x=p.x;f=cos(t)
    if f>0:
        p.y+=exp(-((h-220)/19)**2)*(3.4*exp(-(x/9.5)**2)-3.25*exp(-((abs(x)-24)/14)**2))*f
        p.y+=exp(-((h-247)/15)**2)*1.1*f
    p.z+=sstep((h-246)/32)*(2.5*cos(3*t+.3)+1.3*sin(4*t+1.3))
    return p
def shirt(u,t,p):
    f=cos(t);h=p.z;x=abs(p.x)
    c=mix(navy,navyl,clamp((-p.x+35)/92)*.42)
    if f>0:
        if 216<h<248:
            c=mix(c,navyd,.13*sstep((h-216-abs(x-31)*.27)/5)*sstep((245-(x-28)**2*.017-h)/4))
        if x>43:c=mul(c,.76)
    if 260<h<289:c=mul(c,1-.32*exp(-((h-277+4*sin(2*t))/3.4)**2))
    return c
def jacketUV(u,t,p):
    return uv((170+166*sin(t)) if cos(t)>-.001 else 502-166*sin(t),1607+2.43*(p.z-150))
stack(body,shirt,torsoW,32,fun=shape,style=jacketUV,shade=.25)
def onbody(x,h,d=.72,back=False):
    r=findrow(body,h);a=math.asin(clamp(x/r[3],-1,1));a=pi-a if back else a
    p=shape(V((x,r[2]-r[4]*cos(a),h)),0,a,r);p.y+=(d if back else -d)
    return p
# folded standing collar and opening
def collarpt(t,u):
    lim=(.406*(1-u)+.002*u);a=t*(2*pi-2*lim)+lim
    return V(((21.5-.8*sin(pi*u)+1.6*u)*sin(a),-(21.8+6.4*u**2)*cos(a)-.2,(136+8*cos(a))*(1-u)+(161.3+7.2*cos(a))*u))
collar=[[collarpt(j/32,i/4) for j in range(33)] for i in range(5)]
sheet(collar,lambda u,t,p:mix(navy,navyd,u*.62),torsoW)
sheet([[q+V((-.8*sin(j*pi/16),.8*cos(j*pi/16),0)) for j,q in enumerate(row)] for row in collar],navyd,torsoW,True)
stroke([collarpt(j/34,0) for j in range(35)],1.58,gold,torsoW,6)
stroke([collarpt(j/34,1) for j in range(35)],1.15,navyd,torsoW,5)
stroke([collarpt(1,i*.2) for i in range(6)],1.63,gold,torsoW,6)
# visible triangular neck inset inside the turned collar
sheet([[(-a,-b,h),(0,-b-.66,h),(a,-b,h)] for a,b,h in [(8.7,19.4,144),(7.3,21.25,149),(5.5,23.85,154),(3.52,26.7,160),(1.1,27.7,166.3)]],lambda u,t,p:mix('cc7f65',skin,sstep(u*1.5)),torsoW)
coords=[(0,167),(-8,174),(-23,185),(-35,195),(-41,202),(-43.4,212),(-43.4,223),(-41,233),(-37.4,244),(-34,256),(-31,267),(-30.5,271),(-33,277),(-32,286),(-30,294)]
cross=[collarpt(0,i*.2) for i in range(5)]+[onbody(x,h,1.04) for x,h in spline(coords,2)]
stroke([p+V((.16,.25,0)) for p in cross],2.47,navyd,torsoW,5)
stroke([p+V((0,-.82,0)) for p in cross],1.88,gold,torsoW,6)
for back in []:
    for pts in [[(-37,263,.04),(-17,268,1),(14,273,1.95),(34,271,.1)],[(22,273,.08),(2,278,.9),(-17,280,1.3),(-27,284,.08)]]:
        tube([(*onbody(x,h,1,back),r,.56) for x,h,r in spline(pts,2)],navyd,torsoW,5,axis=(0,0,1))
group('05   Split coat • braid')
def skirtW(p):
    # sides of the long coat follow their own thigh clearance bones
    t=sstep((p.z-327)/85)
    if t==0:return 'Hips'
    # Keep the split seam hanging vertically outside the knee envelope
    t*=1-.64*sstep((abs(p.x)-68)/36)*sstep((28-p.y)/34)
    side=sstep((p.x+86)/172);k='Apron' if p.y<4 else 'Train'
    return {'Hips':1-t,k+'.L':side*t,k+'.R':(1-side)*t}
skirtprof=[(294,40,35,0),(315,51,40,0),(332,62,48,1.5),(351,68,52,2),
(361,71,53,2),(385,76,54.2,2),(414,81,56,1),(451,88,60,.8),(487,94,63,.9),(523,101,67,0),(550,106,70,-.2),(561,108,72,0)]
# u signed fraction of front or rear width in angle
def skirtP(h,u,back=False,ofs=0):
    _,a,b,y=findrow(skirtprof,h)
    slit=max(0,(h-357)/204)**1.32*(.098 if back else .071)
    t=(pi/2-slit)*u
    # flatten the centre panel and shape folds near side openings
    v=abs(u)
    f=sin(3*pi*u+.33)*.56+sin(5*pi*u)*.36
    amp=1.+1.1*exp(-((h-342)/27)**2)
    diag=exp(-((v-.49+max(0,h-428)*.003)/.116)**2)*sstep((h-363)/62)
    x=(a+ofs)*sin(t)
    d=max(0,1-abs(sin(t))**3.6)**.37*(b+ofs+f*amp-diag*1.7)
    if h<358:x+=u*.4
    if h<358:d-=.3
    return V((x,y+(d if back else -d),h+4*(1-v**2)*sstep((h-492)/69)))
def skirtcol(u,t,p):
    x=p.x;h=p.z;v=abs(2*t-1)
    a=mix(navy,'414565',.4*sstep((h-346)/200))
    a=mul(a,(1-.32*v**2)*(1-.35*exp(-((h-317)/22)**2))*(1+.075*cos(18*t)))
    return a
hs=[r[0] for r in skirtprof]
for back in [False,True]:
    rows=[[skirtP(h,t/14,back) for t in range(-14,15)] for h in hs]
    sheet(rows,skirtcol,skirtW,back)
    # Dark lining is visible at the slit
    sheet([[skirtP(h,t/9,back,-1.05) for t in range(-9,10)] for h in hs[3:]],navyd,skirtW,not back)
    def sh(h,x,ofs=.56):
        _,a,b,y=findrow(skirtprof,h)
        slit=max(0,(h-357)/204)**1.32*(.098 if back else .071)
        return skirtP(h,math.asin(clamp(x/a,-1,1))/(pi/2-slit),back,ofs)
    # tailored inverted folds
    for d in [1,-1]:
        delta=18 if back else 0
        folds=[]
        for h,aa,bb in [(360,50,50.1),(388,39,42),(414,27,34),(438,14,25),(465,0,17),(490,0,8),(515,0,.2)]:
            folds.append([sh(h+delta,x*d,1.45) for x in [aa,(aa+bb)*.5,bb]])
        sheet(folds,lambda u,t,p:mix(navyd,'1c1b33',1-t),skirtW,back^(d<0))
    # running vertical border of the centre panel
    for d in [1,-1]:
        values=[369,385,400,414,430,451,470,487,504,523,550,561]
        braid=[[sh(h,d*(68+(x-68)*clamp((h-368)/65)),1.52) for x in [65,66,68.25,70.5,71.5]] for h in values]
        sheet(braid,lambda u,t,p:[seam,gold,goldlt,gold,seam][round(t*4)],skirtW,back^(d<0))
    # gold piping (inner and outer keyline)
    for d in [1,-1]:
        trim=[]
        for h in [357,361,375,385,400,414,430,451,470,487,504,523,550,561]:
            _,a,b,y=findrow(skirtprof,h)
            slit=max(0,(h-357)/204)**1.32*(.098 if back else .071)
            trim.append([skirtP(h,d*(1-k/((pi/2-slit)*a)),back,1.25) for k in [4.3,3.9,2.2,.9,0]])
        sheet(trim,lambda u,t,p:[seam,gold,goldlt,gold,ink][round(t*4)],skirtW,back^(d<0))
        stroke([row[-1] for row in trim],.98,seam,skirtW,5)
    sheet([[skirtP(h,t/14,back,o) for t in range(-14,15)] for h,o in [(554.3,1.32),(555.2,1.56),(557.6,1.61),(560.15,1.55),(561.4,1.38)]],
        lambda u,t,p:[seam,gold,goldlt,gold,ink][round(u*4)],skirtW,back)
    stroke([skirtP(561.3,t/14,back,.8) for t in range(-14,15)],1.1,seam,skirtW,5)
group('06   Madder • sash')
def sash(p,u,t,r):
    p.z+=-3.2*cos(t+.34)+1.6*sin(2*t+u*2.5)
    return p
stack([(288,0,0,44,41),(291,0,0,48,43),(296,0,0,50,44),(301,0,0,50,45),(304,0,0,52.6,46),(310,0,0,55,47),(316,0,0,56,48),(318,0,0,54.5,46)],white,'Hips',32,style=3,fun=sash,shade=.29)
def sashpt(h,t,r):
    a,b=47.8+(h-288)*.340,43.4+(h-288)*.195
    return V(((a+r)*sin(t),-(b+r)*cos(t),h-3.2*cos(t+.34)+1.6*sin(2*t+(h-288)/12)))
for k in range(3):
    fold=[]
    for j in range(33):
        t=(.745+j*math.tau/32)
        h=291+k*8.9+(4.4-1.7*k)*sin(t*2+.9*k)
        fold.append([sashpt(h+y,t,r) for y,r in [(0,.92),(2,2.1),(5,2.75),(7,1.95),(8.6,1)]])
    sheet(fold,lambda u,t,p:[wine,redlt if k==0 else red,'ca584b','ae4238',wine][round(t*4)],'Hips',True)
def tied(pts,axis=(1,0,0),w='Hips'):
    def col(u,t,p):return mix('ffdfc9',white,clamp(.6+.65*cos(t)))
    def paint(u,t,p):return panel(3,u,.5+math.asin(clamp(sin(t),-1,1))/pi)
    tube(pts,col,w,10,2,axis,paint)
def sashW(p):return weigh([(323,'Hips'),(364,'Sash.01'),(381,'Sash.01'),(411,'Sash.02')],p.z)
tied([(42,-44,312,5,4),(50,-49,332,10,4),(55,-53,367,12,4),(59,-58,398,11,3),(54,-63,426,7,2)],(.8,.44,-.45),sashW)
tied([(39,-47,309,7,4),(38,-55,336,9,4),(35,-61,366,11,4),(33,-63,385,13,3),(35,-65,401,14,2.6)],(1,.06,-.32),sashW)
tied([(40,-45,309,6,4),(47,-52,329,7,4),(54,-56,355,9,4),(61,-54,389,10,2.5)],(1,.25,-.37),sashW)
tied([(39,-47,309,5,3),(29,-57,313,9,4),(22,-59,325,10,4.4),(19,-56,333,9,3),(22,-51,332,7,2.5),(34,-46,315,6,4)],(.92,0,.4))
tied([(42,-46,308,4,4),(48,-51,306,7.6,5),(55,-51,314,7.8,3.3),(56,-48,322,6,3),(50,-44,322,5.6,3),(43,-43,314,3,2)],(.82,.2,-.65))
tied([(36,-45,297,5,4),(38,-49,300,8,7),(40,-50,308,8,7),(41,-50,315,6,5),(41,-48,317,5,4)],(.92,-.12,-.29))
