cat='Oilskins'
def line(d,w=.65):return G(d/w)
def seam(d,len):
    return -37*line(d,1.1)+30*line(d-1.6,1.15)+20*line(d+1.3,1.2)+26*line(d,.72)*smooth((sin(1.42*len)+.45)*2)
def abrasion(u,v,part):
    h,w=u.shape
    img=Image.new('L',(w,h))
    d=ImageDraw.Draw(img)
    for i in range(870 if part else 2510):
        x=random.uniform(0,w); y=random.uniform(0,h)
        f=1 if part else ((y/h)**3+.45)
        angle=random.choice([.6,2.3,1.5])+random.uniform(-.43,.43)
        dx=cos(angle);dy=sin(angle)
        amp=random.uniform(12,69)*f
        for j in range(random.choice([1,1,1,2,2,4])):
            step=random.uniform(3,18)
            xx=x+step*dx+random.uniform(-5,5);yy=y+step*dy+random.uniform(-5,5)
            d.line([x,y,xx,yy],fill=int(amp*random.uniform(.43,1)),width=random.choice([1,1,2,3]))
            x=xx;y=yy
    return gaussian_filter(a(img).astype('f'),.8)*1.52
def canvas(u,v,side=1,part=False):
    # Expand the back and side cloth swatches into continuous worn yardage.
    if not part:
        t=147+np.minimum(v,.979)*456
        w=interp(t,[(147,57),(199,54),(277,46),(313,58),(421,84),(595,119)])
        x=(1-u)*2.4
        xb=910+side*(w*sat(x)*.96+2)
        p=sample(xb,t)
        q=sample(520+160*u+3*sin(v*4),330+252*v+7*sin(11*u))
        z=sample(555+side*(u-.19)*182,369+220*v+6*cos(12*u-9*v))
        p=rgbmix(p,rgbmix(q,z,.58),smooth((x-.78)/.19))
        p=p-soften(p,22)*.76+[88,60,21]
        edge=(u*(188+v*114))
        bottom=(1-v)*481
        s=seam(edge-4,v*481)+seam(bottom-5,edge)+seam((1-u)*281,481*v)*.76
        s+=20*G(edge/2)+16*G(bottom/2)-10*G((edge-20)/14)
    else:
        p=sample(912+(u*.83+.05)*interp(v,[(0,50),(.34,49),(1,112)]),158+436*v)
        p=p-soften(p,22)*.88+[106,73,26]
        s=0
    c=noise(u,8,12)*7+noise(u,32,46)*6+noise(u,102,147)*4.5+grain(u,3)
    scratches=np.maximum(0,noise(u,143,128)-1.4)*23
    return p+ch(c+scratches+s+abrasion(u,v,part))
for s in (-1,1):
    tile('coat'+str(s),(488,850),lambda u,v:canvas(u,v,s),.65,0,.48)
tile('oilskin',(288,540),lambda u,v:canvas(u,v,1,True),.62,0,.58)
tile('hem',(82,322),lambda u,v:canvas(u,v,1,True)+ch(13*cos(2*pi*u)+7+7*sin(8*v)),.61,0,.56)
def lapels(u,v):
    x=1283+u*40
    y=610+v*157+15*(1-u)
    p=sample(x,y)
    base=canvas(u,v,1,True)+[11,8,5]
    return base-[7,6,3]+ch(seam(u*61-4,v*100)+seam((1-u)*61-4,v*100)+seam(v*100-5,u*61)+seam((1-v)*100-4,u*61)+9*G((u-.5)/.3))
tile('lapel',(176,258),lapels,.7,0,.39)
flat('welt',[177,125,63],.57)
flat('seam',[77,46,20],.73)
flat('thread',[201,160,104],.63)
def weft(u,v,sx,sy):
    line=u*sx
    column=np.floor(line)
    off=line-column-.5
    y=v*sy+.5*column+.2*sin(line*1.6)
    strand=cos(2*pi*(y+.92*abs(off)))
    return 11*strand-12*G((abs(off)-.49)/.12)+5*sin(4*pi*(y-.54*abs(off)))
def cable(u,v):
    # Vertical wool cable with a seed stitch gutter
    q=(u*9+.36)%1
    x=1429+29*q
    y=717+83*sin(v*5*pi+.47)
    y=639+167*abs(((v*2.8+.38)%2)-1)
    p=sample(x,y)
    return grade(p,[203,180,151],1.1)+ch(4*sin(380*u+sin(192*v))+weft(u,v,52,63)*.65+grain(u,3))
tile('wool',(520,580),cable,.88,0,1.15)
def rib(u,v):
    return a([202,180,153])+ch(weft(u,v,76,13)*.53+18*cos(2*pi*41*u)+11*cos(2*pi*82*u)+9*cos(2*pi*97*u+sin(v*84))+
                  8*sin(2*pi*19*v+1.9*sin(41*2*pi*u))+grain(u,6))
tile('rib',(548,122),rib,.9,0,.88)
def scarftex(u,v):
    p=sample(1553+61*u,540+177*v)
    return grade(p,[32,40,32],1.36)+ch(weft(u,v,16,41)*.68+4*sin(65*u+sin(38*v))+grain(u,2.35))
tile('scarf',(172,386),scarftex,.93,0,1.22)
flat('fringe',[33,41,34],.85)
flat('fringelit',[49,59,49],.9)
# Cable sweater under the coat. Bunched hem, full shoulder and fitted neck.
rows=[(121,0,-8,24,20),(135,0,-6,42,28),(151,0,-4,62,36),(169,0,-4,68,41),(190,0,-6,68,45),(214,0,-7,65,49),(232,0,-6,63,50),(253,0,-5,61,48),(266,0,-5,62,49),(276,0,-4,63,49),(283,0,-4,60,45),(290,0,-4,56,42),(303,0,-3,55,43),(313,0,-3,60,46),(334,0,-3,66,48),(345,0,-3,67,48),(348,0,-3,66,47),(362,0,-3,65,47),(366,0,-3,64,46),(367,0,-3,61,43)]
S=loft(rows,40,pi,.86)
phi=2*pi*np.arange(40)/40
S[:,:,2]+=1.3*sin(phi*9)+ch(1.5*sin(seq(len(S))*22))*sin(phi*4)
S[:,:,0]*=1-ch(.2*smooth((180-a(rows)[:,0])/39))
S[:,:,1]-=5*smooth((S[:,:,1]-12)/29)
S[:,:,1]+=ch(sin(seq(len(S))*18))*cos(phi*6)*1.6
knit_uv=uvgrid(.5+.48*np.clip(np.r_[np.linspace(-1,-.99,10),np.linspace(-.97,.97,21),np.linspace(.99,1,10)],-1,1),ch((a(rows)[:17,0]-121)/227))
patch(S[:17],'wool',body,True,uv=knit_uv)
patch(S[16:],'rib',body,True,caps=[-1],capmat='skin')
def knitneck():
    rows=[(135,22,23),(109,19,21),(107,22,24),(108.5,24,26.5),(112,26.3,28),(118,25.8,27.5),(126,25,26),(139,28,29),(148,30,31)]
    n=56;t=2*pi*np.arange(n)/n
    P=[]
    for i,(z,w,d) in enumerate(rows):
        bump=.83*cos(24*t)+.49*sin(t*15)+.42*sin(t*19)
        P.append(np.stack([(w+bump)*sin(t),-11-(d+bump)*cos(t),z+cos(t)*10.5+.79*sin(4*t)],-1))
    patch(P,'rib',lambda p,i,j:blend('Neck','Chest',smooth((i-2)/5)),True)
knitneck()
def scarfLoop(d):
    angle=2*pi*np.arange(36)/36
    z=125+d*8+cos(angle)*14+4.2*sin(angle*2+2.6*d)*smooth((cos(angle)+1)*.5)+4*cos(angle*2)
    p=np.stack([(28+1*d)*sin(angle),-11-(33+2*d)*cos(angle)-4*smooth(-cos(angle)),z],-1)
    q=tube(p,(7.35,6.35),'scarf','Chest',8,loop=True,vec=[0,0,1])
scarfLoop(0);scarfLoop(1)
for s in (-1,1):
    l=control(s)
    flap=bone('Scarf'+l,(s*23,-47,177),(s*28,-61,257),'Chest')
    def hang(p,i,j):return blend(body(p),flap,smooth((p[2]-186)/61))
    n=10;t=2*pi*np.arange(n)/n
    P=[]
    for k,(z,x,y,w,r) in enumerate([(127,22,-22,8,4),(143,22,-32,11,6),(160,23,-43,11,6),(180,24,-50,11.2,5),(200,25,-55,12,5),(221,26,-58,12.6,5),(238-4*s,27,-57,13,4.5)]):
        P.append(np.stack([s*x+w*np.sign(sin(t))*abs(sin(t))**.66,y-r*np.sign(cos(t))*abs(cos(t))**.74+.09*w*s*sin(t),z+2.4*sin(t)*s],-1))
    patch(P,'scarf',hang,True,caps=True,capmat='fringe')
    for j in range(8):
        x=27*s+(j-3.5)*3.14
        z=236-4*s+(j-4)*.53*s
        phase=j*2-s*.7
        length=23+3*sin(j*4.6)-s*1.7
        q=seq(4)
        p=np.stack([x+q*(.9*s+1.75*sin(phase+q*3)),-58.3+.16*(x*s-27)+q*1.5+sin(phase+q*3),z+length*q],-1)
        tube(p,[1.32,1.22,1.08,.68],'fringe' if j%3 else 'fringelit',hang,5)
# Open double-breasted water-resistant greatcoat. Work from lap edge to centre back.
coatData=a([
# t, leading x, y, width, side y, back
[124,22,-24,28,-5,24],[133,25,-30,39,-3,31],[144,29,-39,58,-2,36],
[154,32,-45,72,-1,40],[166,33,-52,78,0,43],[184,34,-58,78,0,46],
[204,37,-64,74,0,47],[224,41,-65,72,0,46],[243,44,-64,73,0,45],
[265,47,-60,74,0,46],[286,50,-59,77,0,47],[310,54,-62,81,1,49],
[334,58,-65,87,2,52],[360,62,-67,93,2,56],[390,65,-70,99,2,60],
[424,68,-73,105,1,65],[458,72,-76,112,1,69],[492,76,-78,119,1,73],
[526,80,-81,125,1,77],[561,85,-84,131,1,80],[585,88,-86,135,1,83],
[602,90,-87,138,1,85],[610,91,-87,139,1,86]])
def coatPt(t,u,s):
    z,x,fy,w,sy,by=[np.interp(t,coatData[:,0],f) for f in coatData.T]
    front=u<=.44
    an=np.where(front,u/.44,(u-.44)/.56)*pi/2
    vent=9*sat((z-458)/156)**.9
    X=np.where(front,x+(w-x)*sin(an),vent+(w-vent)*cos(an))
    Y=np.where(front,fy+(sy-fy)*(1-cos(an)**.86)**1.45,sy+(by-sy)*sin(an))
    bulge=(1.32*sin(6.1*pi*u+.011*t)+1.66*sin(11*pi*u-.009*t+s*.73)+1.14*sin(16*pi*u+.013*t))*smooth((z-142)/186)
    bulge+=.98*sin(15*pi*u+.033*t+s*1.96)+.59*sin(21*pi*u-.03*t+s)
    bulge*=.3+.7*smooth((u-.04)/.13)*smooth((1-u)/.05)
    X+=bulge*sin(pi*u)*.87
    Y-=bulge*cos(pi*u)*(.24+.76*smooth((u-.19)/.18))
    z=z-8*sin(pi*u)**3*smooth((z-439)/169)+6*u**5*smooth((z-449)/161)+.4*sin(8*pi*u+s*1.8)*smooth((z-450)/100)
    return np.stack([X*s,Y,z],-1)
def coatW(s,u,t):
    l=control(s)
    W=body((0,0,t))
    longW=blend('TailFront'+l,'TailBack'+l,smooth((u-.24)/.42))
    spine=smooth((u-.72)/.28)*(1-smooth((t-427)/89))
    return blend(W,blend(longW,'Hips',spine*.97),smooth((t-308)/98))
for s in (-1,1):
    U=a([0,.025,.060,.10,.145,.21,.28,.36,.44,.52,.60,.68,.75,.82,.88,.935,.98,1])
    T=coatData[:,0]
    P=coatPt(ch(T),U,s)
    uv=uvgrid(U,ch((T-116)/494))
    patch(P,'coat'+str(s),lambda p,i,j:coatW(s,U[j],T[i]),flip=s<0,uv=uv)
    def trim(points,u,ts,r=1.25,m='hem',n=6):
        us=np.broadcast_to(u,(len(points),))
        tube(points,r,m,lambda p,i,j:coatW(s,us[i],ts[i]),n)
    trim(P[:,0],0,T,1.6)
    trim(P[-1],U,T[-1]+0*U,1.45)
    trim(P[:,-1],1,T,.89 if s>0 else .81)
    # Dart at side seam
    trim(P[3:,8],.44,T[3:],.74,'hem',5)
    # Foldback lapel and upper notched collar
    L=[]
    for t,x,y,z,hx,hy in [(151,31,-48,172,68,-47),(156,31,-51,176,68,-50),
            (166,32,-56,183,65,-54),(179,34,-62,198,58,-61),
            (198,37,-68,214,52,-66),(215,39,-69,225,48,-67),
            (225,42,-67,232,46,-65)]:
        q=seq(5)
        L.append(np.stack([s*mix(x,hx,q),mix(y,hy,q)-2*sin(pi*q),mix(t,z,q)],-1))
    L=a(L)
    patch(L,'lapel',body,flip=s<0)
    tube(L[:,0],1.31,'hem',body,5)
    tube(L[:,-1],1.46,'hem',body,5)
    tube(L[0],1.5,'hem',body,5)
    tube([L[2,2]+[0,-.32,1],L[2,3]+[0,-.35,1]],.67,'seam',body,5)
    C=[]
    for x,y,t,X,Y,z in [(0,22,122,0,40,135),(15,21,120,30,35,135),(27,12,117,52,28,136),
            (33,-2,114,62,13,139),(33,-14,116,64,-8,144),(33,-26,123,67,-28,154),
            (32,-35,136,68,-41,160),(32,-43,148,67,-49,160),(34,-48,151,64,-51,160)]:
        q=seq(5)
        C.append(np.stack([s*mix(x,X,q),mix(y,Y,q)+1.6*sin(q*pi)*np.sign(y),mix(t,z,q)-2.75*sin(pi*q)],-1))
    C=a(C);C[:,:,2]+=1.6*smooth((C[:,:,1]+18)/18);patch(C,'lapel','Chest',flip=s>0)
    tube(C[:,0],1.78,'hem','Chest',6)
    tube(C[:,-1],1.49,'hem','Chest',6)
    tube(C[-1],1.49,'hem','Chest',6)
