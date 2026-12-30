from model import *
def leg(s):
    q=orient(s)
    def w(p):return cuts([(352,'Pelvis'),(407,'Thigh.'+s),(504,'Thigh.'+s),(585,'Shin.'+s),(701,'Shin.'+s),(749,'Foot.'+s)],p[2])
    obj('Dungarees | work twill')
    # seat, thigh, knee, calf and stacked breaks at the top of the boots
    legs=[(361,32,599,31.5,34),(400,37,596,37.,40),(431,41,594,37.5,42),(470,47,592,37,42),
    (497,51,593,37.,42),(513,54,593,36,43),(529,56,595,35.5,44),(543,57,596,34.5,44),
    (554,59,598,32.8,42),(565,61,599,34,42),(573,62,601,32,41),(582,64,603,33.1,40),
    (592,65,605,32,39),(602,67,609,32.4,37),(612,68.5,611,33,36),(623,69,614,32,35.5),
    (632,70,615,31,34),(643,72,616,32.2,34),(652,73,617,30,33.5),(662,74,615,29.,33),
    (669,75,614,28.,32),(675,75,613,27.5,31),(681,75.5,612,27.6,30),(686,76,611.5,26,28),
    (691,76,612,25,27),(694,76,612,21,25),(698,76,613,17,22),(708,76,614,15,16)]
    P=[]
    # Each turn of cloth is one sequence of backing, fold crown, lip, tuck and backing.
    # Tip adjacent folds in opposite directions, thinning them at alternate sides.
    profile=PchipInterpolator(a(legs)[:,0],a(legs)[:,1:])
    data=[(h,0,0,0,0) for h in (361,399,438,470,496,514,531,543)]
    for j,(h,bend,amp,width) in enumerate([(557,-13,2,6),(579,10,3.2,6.6),(608,-15,3.6,6.8),(629,11,3.7,6.3),(654,-10,3.6,5.1),(673,6,3.7,4),(688,-3,2.56,2.92)]):
        for k,rad in [(-1.4,.08),(-.58,1.08),(-.07,.89),(.34,-.75),(1.,-.30)]:
            data.append((h+k*width,j,bend,amp,rad))
    data+=[(h,0,0,0,0) for h in (694,699,708)]
    for h,j,bend,amp,rad in data:
        row=[]
        for i in range(20):
            t=i*tau/20
            side=sin(t*q)
            f=ramp(482,565,h)*ramp(699,686,h)
            top=max(0,cos(t))**2*ramp(582,538,h)
            W1=.65*sin(2*t*q+.24*j+.4*q)+.35*cos(3*t*q+.78*j+.3*q)
            W2=.50*cos(3*t*q+j*2.12+q*.79)+.5*sin(2*t*q+j*3.5)
            # Diagonal folds follow a single continuous cloth grain instead of independent rings.
            bh=(5.85*W1+2.64*W2+bend*.51*side+3.1*sin(t*q+h*.072+.8*q))*f*(1-.52*top)
            bh*=ramp(701,664,h)
            bh+=q*2.28*f*sin(j*.95+t*2.36+.73*q)
            x,y,r,d=profile(np.clip(h+bh,361,708))
            k=(h-550)/31+q*.87
            long=sin(t*6+h*.037+q)+.67*cos(t*4-h*.026+q*.7)+.53*sin(t*9+h*.068)
            wrinkle=(amp*rad*(1-.44*side**4)*(1-top*.56)*(.87+.47*W2+.31*cos(t*3+j*2.6))+(1.05+f*.52)*long)*ramp(703,678,h)
            wrinkle+=2.65*exp(-((h-686)/12.)**2)*(.77+.35*sin(t*5.-q))
            row.append([x*q+(r+wrinkle)*sin(t),y-(d+wrinkle)*cos(t),h+bh])
        P.append(row)
    P=a(P)
    P[1:]=P[1:]*.72+.14*(np.roll(P[1:],1,axis=1)+np.roll(P[1:],-1,axis=1))
    P[1:-1]=.52*P[1:-1]+.24*(P[2:]+P[:-2])
    # Enforce positive row spacing on both sides of every break, keeping the mean height.
    ref=a([k[0] for k in data])
    spacing=np.maximum(.86,.40*np.diff(ref))
    for _ in range(12):
        for parity in (0,1):
            j=np.arange(parity,len(P)-1,2)
            d=np.maximum(0,spacing[j,None]-(P[j+1,:,2]-P[j,:,2]))*.5
            P[j+1,:,2]+=d;P[j,:,2]-=d
    assert np.diff(P[:,:,2],axis=0).min()>.39
    P[2:-1,:,:2]=.7*P[2:-1,:,:2]+.15*(P[1:-2,:,:2]+P[3:,:,:2])
    P[2:-1,:,2]=.79*P[2:-1,:,2]+.105*(np.roll(P[2:-1,:,2],1,1)+np.roll(P[2:-1,:,2],-1,1))
    grid(P,'denim' ,w,True,uv=lambda u,v,p:(u,sat((p[2]-360)/349)))
sine=sin
# Cross sections of creased boottop, instep, toe cap, welt
height=a([[693.,20.5,587.,638.,2.25],[695,21.5,586,639,2.2],[700,21.4,586,639,2.18],
[703,20.3,587,637.5,2.18],[712,19.1,587.7,636.7,2.12],[720,19.5,586.,635.4,2.12],[725,19.3,583,636.3,2.16],
[731,20.7,578,635,2.2],[736,21.1,573,637,2.45],[741,21.5,567,638,2.45],
[746,21.9,561,639,2.52],[750,22.,556,639.5,2.51],[752.5,22.2,550,640,2.48],
[754.,22.6,538.,640,2.54],[755,22.8,531.,640,2.56],[758.,23.6,526,639.7,2.64],[761.,23.7,523.5,639.7,2.74],[766.,23.,522,639.,2.75],[771.,22.3,522,639.,2.72],[773,22.,522.6,639,2.62]])
prof=PchipInterpolator(height[:,0],height[:,1:])
def shoe(s):
    sg=orient(s);ax=radians(14.25)
    def coord(x,y,h):return a([sg*(76+x*cos(ax)-(y-615)*sin(ax)),615+(y-615)*cos(ax)+x*sin(ax),h])
    def weight(p):
        x,y,h=p
        w=blend('Shin.'+s,'Foot.'+s,ramp(707,752,h))
        return blend(w,'Toe.'+s,ramp(583,535,y))
    def outside(z,t,add=0):
        w,f,b,k=prof(z);cs=cos(t);sn=sin(t)
        k-=.59*ramp(751,764,z)*ramp(.12,.68,cs)
        norm=(abs(cs)**k+abs(sn)**k)**(-1/k)
        q=(f+b)*.5;d=(b-f)*.5
        y=q-cs*norm*(d+add)
        g=ramp(727,756,z)
        shape=.951+.053*cos((y-552.)*.06)-.108*exp(-((y-595)/14)**2)
        fz=1-.07*max(-cs,0.)*(1-ramp(740,762,z))
        crease=ramp(701,716,z)*ramp(751,735,z)
        pw=1.09*sin(.568*z+3.5*cos(t)+1.1*sin(3*t))+.7*sin(2*t-z*.28+sg)
        x=(w*fz*(1+(shape-1)*g)+add+crease*pw)*sn*norm
        h=z-max(0,cs)**2*ramp(720,695,z)*1.9-ramp(755,771,z)*max(-cs,0)**1.1*4+crease*(1.4*sin(2*t+.22*z)+.55*cos(4*t-.15*z))
        return coord(x,y,h)
    obj('Boots | oiled leather')
    ang=np.arange(24)*tau/24
    G=[[outside(h,t) for t in ang] for h in height[:,0]]
    grid(G,'boot',weight,True,flip=sg<0,uv=[[(i/24,(h-693)/80) for i in range(25)] for h in height[:,0]])
    # boot top facing
    grid([[outside(693,t,r)+[0,0,k] for t in ang] for r,k in [(-3.5,12),(-3.2,1),(-2.25,0),(0,0)]],'boot',weight,True,flip=sg<0,uv=lambda u,v,p:(u,.08*(1-v)))
    # Folded leather lip and heel stay
    grid([[outside(h,t,1.13 if j in (1,2) else .25) for t in ang] for j,h in enumerate([693,694,699.3,701])],'welt',weight,True,flip=sg<0,uv=lambda u,v,p:(u,v*.44))
    grid([[outside(h,t+pi,1.36 if abs(t)<.214 else -.17) for t in [-.26,-.201,0,.201,.26]] for h in (700,710,720,725,731,736,741,746,754,767)],'frog',weight,flip=sg<0)
    # reinforced heel counter
    A=np.r_[-1.428,np.linspace(-1.309,1.309,11),1.428]
    G=[]
    for f in (0,.1,.49,.94,1):
        row=[]
        for t in A:
            h=733+28*(abs(t/1.45))**2.66
            row.append(outside(h+(770-h)*f,t+pi,(.85 if abs(t)<1.39 else -1.48) if f>0 else -.29))
        G.append(row)
    grid(G,'quarters',weight,flip=sg<0)
    # sole edge
    obj('Boots | stacked soles')
    def bottom(t,r,h):
        p=outside(770,t,r)
        toe=ramp(552,519,p[1]);heel=ramp(597,630,p[1])
        up=5.34*toe+3.8*ramp(568,607,p[1])
        arch=1.94*exp(-((p[1]-599)/15)**2)
        p[2]=h-up-arch-1.72*ramp(778,784,h)
        return p
    G=[]
    for h,r in [(771,-.1),(771.15,1.81),(772,2.72),(774.,3.1),(776,2.6),(777,2.82),(781.7,2.87),(783.4,2.19),(784,1.12)]:
        G.append([bottom(t,r,h) for t in ang])
    grid(G,'welt',weight,True,flip=sg<0)
    # Continuous outsole. Bridge opposite points, with a single close row across the ball.
    fore=G[-1][:13];aft=[G[-1][-i%24] for i in range(13)]
    grid(np.stack((fore,aft),axis=1)[1:-1],'tread',weight,flip=sg<0)
    for k,j in ((0,1),(-1,-2)):
        o=obj('Boots | stacked soles')
        o.face([o.add(p,weight) for p in (fore[k],aft[j],fore[j])],[(.5,0),(0,.2),(1,.2)],'tread',flip=(sg<0)^(k==0))
    # heel block and rubber outsole
    n=16
    for y0,d,halfw,h0 in [(619,20.8,20.19,776.2)]:
        rows=[]
        for k,sz in [(0,1.),(.7,1.),(1.,.976)]:
            row=[]
            for t in np.arange(n)*tau/n:
                s0,c0=sin(t),cos(t);r=(abs(s0)**3.25+abs(c0)**3.25)**(-1/3.25)
                x=halfw*sz*s0*r;y=y0-d*sz*c0*r
                if y0<600:x*=.78+.22*ramp(595,559,y)
                up=5.*ramp(555,519,y) if y0<600 else 0.
                row.append(coord(x,y,h0+(784-h0)*k-up))
            rows.append(row)
        grid(rows,'tread',weight,True,flip=sg<0,cap=True)
    # Low transverse lugs under the forefoot
    for y0,span in [(534,14.72),(544,18.62),(554,20.3),(564,21.57),(574,21.54),(584,19.63)]:
        V=[]
        for z,b in [(781.,1.),(784.,.96)]:
            row=[]
            for x,y in [(span-1.5,-4.2),(span,-2.7),(span,2.7),(span-1.5,4.2),(-span+1.5,4.2),(-span,2.7),(-span,-2.7),(-span+1.5,-4.2)]:
                Y=y0+y*b
                row.append(coord(x*b,Y,z-6.18*ramp(552,519,Y)-3.8*ramp(568,607,Y)-2.68*exp(-((Y-599)/15)**2)))
            V.append(row)
        grid(V,'dark',weight,closed=True,cap=True,flip=sg<0)
    # Coarse blocks are inset into the sole. Brisk bevel along the toe rand.
    obj('Boots | oiled leather')
    G=[]
    for h in [753.52,754.64,756.,758.5,761,765,768,771]:
        row=[]
        for t in np.linspace(-1,1,13):
            row.append(outside(h,t*(.55+.54*ramp(753,764,h)),.21+1.12*ramp(753,757,h)-1.57*abs(t)**9))
        G.append(row)
    # A stitched edge sinks into the vamp all the way around the toe.
    G=a(G)
    for k in [0,-1]:
        G[:,k]=.18*G[:,k]+.82*G[:,1 if k==0 else -2]
        G[:,k,0]-=.76*sg*(1 if k==-1 else -1)
        G[:,k,1]+=1.23
    grid(G,'cap',weight,flip=sg<0)
    # Lacing flaps and tongue
    obj('Boots | quarters')
    zs=[695,701,708,715,722,729,736,742,748,751]
    anchor={}
    for q in (-1,1):
        G=[]
        for h in zs:
            row=[]
            theta=.402-.10*ramp(694,713,h)+.082*ramp(728,749,h)
            for t in [theta,theta+.064,theta+.25,theta+.6,theta+.84,1.49]:
                p=outside(h,t*q,1.12)
                if t>1.4:p=outside(h,t*q,-.84)
                row.append(p)
            G.append(row)
            if h in zs[1:-1]:anchor[(q,h)]=outside(h,(theta+.116)*q,1.1)
        grid(G,'quarters',weight,flip=q*sg<0)
        grid([G[-1],a(G[-1])+a([-.88*q*sg,.84,1.43])],'edge',weight,flip=q*sg<0,uv=lambda u,v,p:(.2+.1*v,u))
        grid([a(G)[:,0],a(G)[:,0]+a([-sg*q*.82,1.31,.5])],'edge',weight,flip=q*sg<0)
    P=[]
    for h in [688,690,695,704,715,728,737,746,752]:
        P.append([outside(max(h,693),t,.91+1.2*ramp(707,693,h))+[0,0,min(h-693,0)+2.25*(t/.47)**2] for t in np.linspace(-.467,.467,7)])
    grid(P,'quarters',weight,flip=sg<0)
    obj('Boots | eyelets and rawhide')
    for (q,h),p in anchor.items():
        axis=unit([sg*q*.37,-1.,-.16-ramp(716,753,h)])
        tube([p-axis*.48,p+axis*.68,p+axis*1.01],[2.27,2.32,1.71],'brass',weight(p),6,cap=True,capmat='dark')
    def lace(start,end,off=0):
        pts=[]
        for f in np.linspace(0,1,5):
            p=lerp(start,end,f)
            p[1]-=1.35+(1.75+off)*sin(pi*f)**.75
            p[2]-=1.+sin(pi*f)*(1.39+off*.4+.76*sin(end[2]*.31+sg*1.15))
            pts.append(p)
        tube(pts,.83,'lace',weight,n=4)
    for h,k in zip(zs[1:-2],zs[2:-1]):
        lace(anchor[-1,h],anchor[1,k]);lace(anchor[1,h],anchor[-1,k],1.45)
    lace(anchor[-1,748],anchor[1,748],1.25)
    knot=coord(0,583.8,698)
    for q in (-1,1):
        p=anchor[q,701]
        tube([p,knot],1.2,'lace',weight,n=4)
        pp=[knot,coord(q*7,579,697+q*1),coord(q*14,581,696+q*5),coord(q*15,582.3,702+q*5),coord(q*9,582.2,703+q*1.5),knot]
        tube(pp,.81,'lace',weight,n=5,steps=14)
        tail=[knot,coord(5*q,574,704),coord(q*11,576,715),coord(15*q,580,721+q*2)]
        tube(tail,.91,'lace',weight,n=5,steps=7,cap=True)
    tube([knot+[-2,0,0],knot+[2,0,0]],2.6,'lace',weight,n=7,cap=True)
def build():
    for s in 'LR':leg(s);shoe(s)
