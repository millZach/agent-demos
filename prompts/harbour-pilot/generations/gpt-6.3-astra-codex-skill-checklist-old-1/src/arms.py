# Shells cut on the bias, bell-shaped rolled cuffs, articulated hands.
cat='Oilskins'
def sleeveTex(u,v):
    p=canvas(u,v,1,True)
    q=sample(563+u*37+18*v+3*cos(11*v),167+152*v)
    p=rgbmix(p,grade(q,[123,83,32],1.07),smooth((u-.19)/.08)*smooth((.8-u)/.1)*.38)
    return p+ch(seam(u*145-9,v*191)-12*G((v-.91)/.05))
tile('sleeve',(334,416),sleeveTex,.64,0,.56)
def cufftex(u,v):
    return canvas(u,v,1,True)+ch(9+seam(v*36-6,u*186)+seam((1-v)*36-6,u*186)+seam(u*186-6,v*36))
tile('cuffs',(322,94),cufftex,.63,0,.42)
for s in [-1,1]:
    l=control(s)
    def sleeveW(p,i,j):
        W=arm(s)(p)
        bias=smooth((79-abs(p[0]))/22)*smooth((202-p[2])/52)
        return blend(W,blend('Chest','Clavicle'+l,.65),bias)
    ang=2*pi*np.arange(16)/16+3.65
    def sleeve(rows,cuff=False):
        P=[]
        for i,(x,y,t,w,d) in enumerate(rows):
            r=.5*sin(5*ang+i*.78+s)+.65*cos(3*ang-i*.41)+.36*sin(8*ang+i*1.1)
            f=1 if not cuff else .22
            amp=(sin((t-229)*.35+sin(ang*2+s)*2.9)+.56*sin(.64*t+ang*3))*G((t-266)/43)
            b=(r+amp*1.29)*f
            tilt=.42 if cuff else .14+.27*smooth((t-154)/60)
            z=t-tilt*(w+b)*sin(ang)+f*(1.2*sin(4*ang+i*.63)+1.2*amp)
            X=x+sqrt(1-tilt**2)*(w+b)*sin(ang)
            Y=y-(d+b)*cos(ang)
            P.append(np.stack([s*X,Y,z],-1))
        return a(P)
    sleeveRows=[(65,0,146,4,8),(68,0,149,10,17),(70,1,155,16,22),(72,1,166,21,26),(76,1,178,22,27),(81,2,193,23,27),
     (87,2,210,23,26),(95,3,224,23,27),(101,3,239,22,27),(104,3,247,23,28),
     (108,3,253,23,26),(111,3,260,24,28),(114,2,266,24,28),(117,1,272,24,26),
     (120,-1,280,24,27),(123,-2,289,23,27),(127,-3,298,23,26),(132,-5,309,23,25),
     (137,-6,319,22,25),(142,-7,330,22,23),(146,-8,339,21,23)]
    P=sleeve(sleeveRows)
    patch(P,'sleeve',sleeveW,True,caps=[0],uv=linearuv(17,(a(sleeveRows)[:,2]-146)/193),flip=s<0)
    tube(P[1:,0],.72,'seam',sleeveW,4)
    # Broad turn back around the wrist, with a rolled edge and dark hollow.
    C=sleeve([(134,-6,316,23,25),(135,-6,316,26,28),(136,-6,318,28,29),(139,-6.8,324,28,29),(145,-7.5,337,28,29),(148,-8,344,27,28),(149,-8,345,25,26),(149,-8,344,22.6,23.5),(144,-7,331,20.5,21.5),(141,-7,327,16,16)],True)
    patch(C,'cuffs','Forearm'+l,True,flip=s<0,caps=[-1],capmat='seam')
    tube(C[2],.89,'welt','Forearm'+l,5,True,vec=[s*.42,0,.91])
    tube(C[5],1.0,'hem','Forearm'+l,5,True,vec=[s*.42,0,.91])
cat='Details'
# Anatomical hand patch, joined by shared boundary loops below.
def palmtex(u,v):
    x=(u-.5)*31;z=5+37*v
    X=382+.37*z+.929*x
    T=349+.929*z-.37*x
    p=sample(X,T)
    return grade(p,[183,122,91],.73)+ch(grain(u,2))
tile('palm',(136,152),palmtex,.69,0,.39)
def handback(u,v):
    x=(u-.5)*25;z=7+34*v
    p=sample(1063+.37*z+.929*x,349+.929*z-.37*x)
    p=rgbmix(p,[177,121,88],smooth((p[:,:,2]-145)/20))
    vein=G((x-6*sin(z*.09)+4)/.72)*G((z-16)/13)
    return grade(p,[174,117,84],1.03)+ch(grain(u,3)-12*vein+5*sin(38*u+sin(v*5)))
tile('dorsum',(145,172),handback,.69,0,.52)
def digittex(u,v):
    p=leatherskin(u,v)+[9,7,6]
    return p+ch((-21*G((v-.45)/.019)-16*G((v-.72)/.019)-7*G((v-.395)/.023)+8*G((v-.49)/.021))*cos(2*pi*u)**2)
tile('digit',(64,138),digittex,.68,0,.34)
def weld(start):
    me=meshes[cat];lookup={};idx={};keys=[];new=[]
    for j in range(start,len(me['pts'])):
        co=tuple(np.round(me['pts'][j],5))
        if co not in lookup:
            lookup[co]=start+len(new)
            new.append(me['pts'][j]);keys.append(me['w'][j])
        idx[j]=lookup[co]
    me['pts'][start:]=new;me['w'][start:]=keys
    me['faces']=[tuple(idx.get(v,v) for v in f) for f in me['faces']]
for s in [1,-1]:
    start=len(meshes[cat]['pts'])
    l=control(s);hand='Hand'+l
    def hp(x,y,z):
        return np.stack(np.broadcast_arrays(s*(150+x*.932+.362*z),-8+y-.066*z,349-.362*x+.932*z),axis=-1)
    def handWeight(p,i,j):return blend('Forearm'+l,hand,smooth(i/2))
    # Palm front, back and edge panels are linked to the finger and thumb webs.
    PALM=[]
    for i,(z,w,r,shift) in enumerate([(-17,14,11,0),(-6,13.4,10,0),(3,13.2,9.8,0),(11,15.5,10,-.1),(19,18,10,0),(28,19.6,8.9,-.2),(36,20.2,7,-.4),(43,20.3,5.8,-.3)]):
        front=np.linspace(-1,1,9);u=np.r_[front,front[::-1]]
        d=r*(1-.43*abs(u)**3)*np.r_[-np.ones(9),np.ones(9)]
        d-=3.1*G((u-.57)/.45)*G((z-19)/11)*(d<0)
        bend=-4.3*u*u*smooth((z-27)/16)+1.3*u*smooth((z-23)/18)
        PALM.append(hp(u*w+shift,d,z+bend))
    PALM=a(PALM)
    # Thumb exits the radial side below index.
    uv=uvgrid(np.r_[.02+.96*seq(9),.96*seq(9)[::-1],.02],ch(seq(8)))
    patch(PALM,lambda i,j:'palm' if j<8 else 'dorsum',handWeight,True,flip=s<0,uv=uv,skip=lambda i,j:2<=i<4 and 7<=j<10,caps=[0],capmat='skin')
    def finger(name,base,root,tip,radius,thumb=False):
        ts=a([0,.115,.31,.415,.49,.635,.72,.79,.92,.973,1.0])
        finger=[]
        def path(t):
            x,y,z=mix(root,tip,t)
            return hp(x,y+1.3*sin(t*pi)-3.6*t*t,z)
        b=[]
        for i,(lo,hi) in enumerate(zip([0,.445,.73],[.445,.73,1])):
            b.append(bone(name+'.'+str(i+1).zfill(2)+l,path(lo),path(hi),hand if i==0 else b[-1]))
        def digitW(p,i,j):return chain(ts[i],hand,(0,.23,b[0]),(.335,.545,b[1]),(.626,.813,b[2]))
        v=unit(path(.21)-path(0))
        d=unit(np.cross([0,1,0],v))*s
        e=unit(np.cross(v,d))*s
        if not thumb:angle=np.arange(6)*pi/3-pi*5/6
        else:
            angle=np.arange(10)*pi/5
            local=(base-path(0))@np.stack([d,e],-1)
            raw=np.unwrap(arctan2(local[:,1],local[:,0]))
            angle=np.sign(raw[-1]-raw[0])*angle+raw[0]
        for i,t in enumerate(ts):
            r=radius*[1.04,1.01,.9,.98,.92,.83,.89,.824,.774,.6,.28][i]
            arc=ch(cos(angle))*d+ch(sin(angle))*e
            if thumb and i<=2:
                r*=1.18 if i==1 else 1.07
            finger.append(path(t)+r*arc if i else base)
        FLIP=(s<0) if not thumb else ((s<0)!=(angle[0]>angle[1]))
        patch(finger,'digit',digitW,True,flip=FLIP,uv=linearuv(len(angle)+1,ts),caps=[-1],capmat='skin')
        q=unit(path(.95)-path(.79));n=unit(np.cross(q,d))*s
        oval(path(.873)+n*radius*.765,[radius*.567,radius*.125,norm(path(1)-path(.8))[0]*.49],'nail',b[-1],7,4,R=np.stack([d*s,n,q],axis=-1))
    for k,(name,L,X,r) in enumerate([('Little',69,-30,4.13),('Ring',81,-10.3,4.49),('Middle',86,8.6,4.65),('Index',77.7,27.3,4.54)]):
        j=k*2
        base=PALM[-1,[j,j+1,j+2,15-j,16-j,17-j]]
        finger(name,base,[-15.2+10.05*k,0,43-4.3*((k-1.5)/2)**2],[X,-.98,L],r)
    thumbBase=a([PALM[i,j] for i,j in [(2,7),(2,8),(2,9),(2,10),(3,10),(4,10),(4,9),(4,8),(4,7),(3,7)]])
    # match all ten vertices in the thenar opening
    finger('Thumb',thumbBase,[14,-2,12],[43,-9,24],6.52,True)
    weld(start)
