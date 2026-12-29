from garb import *
# z, inside edge x, outer x, front y, rear y, side y, centre gusset
cut=np.array([
 [120,30,34,547,592,565,0],
 [126,31,41,542,598,565,0],
 [134,32,53,537,602,566,0],
 [141,33,65,532,605,566,0],
 [149,34,75.5,527.6,608,567,0],
 [156,34,77,524,610,568,0],
 [166,35,78,521,612,568,0],
 [186,37,77,515,616,567,0],
 [207,39,75,510,618,566,0],
 [225,41.3,74.7,508,617,564,0],
 [243,43,74.6,508,615,563,0],
 [262,46,75.9,509,614.7,562.5,0],
 [281,49,79,509,615,562,0],
 [296,51.1,81,507.3,617,562.5,0],
 [311,53,83,506,619,562,0],
 [327,55.5,87.3,506,621.6,564,0],
 [346,58.5,91.4,507,625,565,0],
 [364,61.5,95,508.2,628.5,567,0],
 [390,65.7,99.7,510,632,570,0],
 [413,69,104,511.6,635,572,0],
 [439,72,108,512.2,639,574,0],
 [455,74,110.7,512.3,641,575,0],
 [466,75.4,112.4,512,642.3,575,1.2],
 [489,78,116.4,511.3,645,576,2.9],
 [524,82,122.5,510.2,650,578,4.9],
 [558,86.3,129.2,509,654,579,6.5],
 [590,90,135,507.5,657,580,8.1],
 [606,92,137.8,506.7,658,580,8.5],
 [610,92.25,138.1,506.5,658,580,8.6]])
def panel(s):
    # front turning at the side seam and narrow folds on either side of the rear vent
    z,inner,w,front,back,mid,slit=cut.T[:,:,None]
    alpha=np.array([0,.07,.225,.416,.605,.795,.98,1.155,1.369,pi/2])
    beta=np.array([.144,.288,.412,.527,.66,.77,.888,1,1.122,1.25,1.39,1.51,pi/2])
    x0=inner+(w-inner)*np.sin(alpha)
    # front edges are nearly planar from chest to the hem
    y0=front+(mid-front)*(1-np.cos(alpha)+.14*np.sin(2*alpha))
    x1=slit+(w-slit)*np.cos(beta)
    y1=mid+(back-mid)*np.sin(beta)
    x=np.hstack([x0,x1]);y=np.hstack([y0,y1])
    t=np.r_[alpha,pi/2+beta][None,:]
    ease=S(z,162,248)
    skirt=S(z,272,543)
    folds=(2.7*np.sin(t*13+z*.013+s)+1.65*np.sin(t*19-z*.012+1.56*s))*S(t,.1,.52)*S(pi-t,0,.39)
    folds*=.34+skirt*.76
    folds-=g(t-2.3,.097)*3.18*S(z,204,365)
    folds-=1.14*g(t-1.57,.064)
    folds+=1.35*g(z-284+6*np.sin(t*3),11)*np.sin(t*9)
    x+=folds*np.sin(t)
    y-=folds*np.cos(t)
    z=z+S(z,517,610)*(-13.7*np.sin(t)**2+6*S(t,2.05,3.15)+1.25*np.sin(5*t)) -3.4*S(t,2,3.1)*S(z,223,137)
    return cols(s*x,y,z)
def textile(C,x,y,z,u,v):
    grain=.032*noise(x+y,z,.48)+.028*noise(x-y*.5,z,1.4)
    wax=noise(x+y*.3+.97*z,z,3.35)
    grain+=.029*wax
    # Fresh bruises and worn wax. Bright filaments follow diagonal folds in the oilskin.
    C=C*np.array([.997,.953,.838],dtype='f')
    high=C-gaussian_filter(C,(2.32,2.32,0))
    p=x+.87*y
    w1=noise(p*.55+z*.72,p*1.21-z*.61,6.8)
    w2=noise(p-z*.8,p*.29+z,8.34)
    peal=(.15*g(w1,.085)+.093*g(w2,.092))*S(wax,-.3,.79)
    scrapes=clamp(noise(p+z*.6,z*.55,.96)-1.2)*.17
    worn=(peal+scrapes)*(.61+.69*S(z,412,602))
    C=tint(C+high*.89,1.01+grain)
    C=mix(C,[238,195,141],worn)
    return dict(col=C,bump=.91,rough=.66+.052*wax-.26*worn)
def stitch(C,d,q):
    C=tint(C,1-.37*g(d-3.5,.54)+.22*g(d-4.38,.6)+.15*g(d-.8,.7)-.06*g(d-5.,.9))
    return mix(C,[227,189,127],.72*g(d-3.23,.41)*S(np.sin(q*1.51),-.55,.12))
def oiled(x,y,z,u,v):
    # Back paint from the turnaround, eased across the underarm
    w=np.interp(z,cut[:,0],cut[:,2])
    px=910-x*(1-.05*S(z,180,225)*S(z,420,330))
    rad=ip(z,(120,36),(139,54),(152,68),(203,62),(265,62),(310,70),(416,96),(600,130))
    px=910+np.clip(px-910,-rad,rad)
    back=sample(px,np.clip(z-S(z,552,610)*13.1,144,604))
    a=abs(x)
    # wear concentrated at placket, pocket region, and lower hem
    ay=np.clip(y,511,642)
    sidecloth=sample(ay,np.clip(z,451,596))
    vert=sample(924+tri((u*247+z*.077)/82)*np.clip(w*.53,25,72),np.clip(180+(z-130)*.89,177,578))
    vert2=sample(884-tri((u*211+z*.065)/51)*36,156+tri((z-143)/429)*433)
    front=mix(vert,vert2,.5+.45*np.sin(a*.14+z*.023))
    # lower front panel including worn spots at the edge
    f=np.interp(z,cut[:,0],cut[:,1])
    ex=clamp((a-f)/np.maximum(w-f,2))
    fx=232.4+np.sign(x)*(f+2.35+(w-f-5)*ex)
    lower=sample(fx,np.clip(z-S(z,541,608)*10,419,599))
    front=mix(front,lower,S(z,411,434)*S(ex,.98,.78))
    d=(u*22)*(w-f)*.17
    d=np.where(u*22<1,(u*22)*.07*(w-f),np.where(u*22<2,((u*22-1)*.155+.07)*(w-f),d))
    front=stitch(front,d,z)
    front=tint(front,1-.12*S(u,.17,.37)-.16*g(z-186,56)*g(u-.15,.16)+.12*g(d-1.88,1.3))
    # contact shadow below brass button disks
    for X,Z in [(57,244),(68,312),(81,391)]:
        front=tint(front,1-.5*g(a-X,9)*g(z-Z-5,10))
    # pigment continues around the armpit
    spice=sample(947+tri(u*4.1+z*.0018)*21,np.clip(z,163,594))
    wear=sample(834+tri(u*3.45-z*.00044)*65,np.clip(z,336,586))
    sidepaint=mix(spice,wear,S(z,316,374))
    C=mix(front,back,S(u,.44,.61))
    C=mix(C,sidepaint,.7*g(u-.418,.125))
    C=mix(C,sidecloth,.68*S(z,430,480)*g(u-.395,.112))
    C=tint(C,1-.17*g(u-.41,.009))
    # stitched hem and reinforced rear seam
    dist=ip(v,(0,510),(26/28,20),(27/28,4),(1,0))
    C=stitch(C,dist,190*u)
    edge=(1-u)*22*w*.078
    C=tint(C,1-.32*g(edge,.68)*S(u,.87,.99)+.11*g(edge-1.53,.68)*S(u,.87,.99))
    C=tint(C,1-.13*g(u-.422,.0033)+.13*g(u-.415,.003))
    C=tint(C,1-.19*g(dist-6,.58)+.13*g(dist-6.86,.75))
    return textile(C*.945,x,y,z,u,v)
def lining(x,y,z,u,v):
    return textile(sample(926+tri(4*u)*43,180+v*377)*.69,x,y,z,u,v)
coatlocks={}
def coatWt(x,y,z,u,v):
    if (x,y,z) in coatlocks:return coatlocks[(x,y,z)]
    if z<325:
        base=torsoWt(x,y,z)
        a=S(abs(x),45,78)*S(z,209,147)*.48
        if a>0:
            w={k:t*(1-a) for k,t in base.items()};w['Clavicle'+side(np.sign(x))]=a
            return w
        return base
    # hanging front panels, independent trailing tails
    t=S(z,325,560)
    r=S(y,536,607)
    suf=side(1 if x>0 else -1)
    k=S(abs(x),13,47)
    return {'Hips':1-t,'Skirt'+suf:t*(1-r),'Tail'+suf:t*r*k,'Vent':t*r*(1-k)}
def brass(x,y,z,u,v):
    patina=noise(x+.5*y,z,2.3)
    return dict(col=tint([202,146,67],.94+.095*patina+.053*noise(x-y,z,.33)),height=patina*.025,metal=.71,rough=.39+.072*patina)
def button(s,k,X,Y,Z,r):
    # cast faces, bevel and brass lip
    t=np.linspace(0,2*pi,15)[None,:]
    d,rr=np.array([(-4,.75),(.7,1),(2,1),(2.8,.91),(2.32,.81),(3.6,.70),(4.49,.48),(4.67,.22)]).T[:,:,None]
    a=.39
    x=s*(X+r*rr*np.cos(t)*cos(a)+d*sin(a))
    y=Y+r*rr*np.cos(t)*sin(a)-d*cos(a)
    z=Z+r*rr*np.sin(t)
    def minted(x,y,z,u,v):
        col=sample(1303.6+1.54*(abs(x)-X),756.6+1.54*(z-Z))
        p=brass(x,y,z,u,v)
        p['col']=mix(p['col'],col,.62)
        p['col']=tint(p['col'],1-.43*g(v-.56,.047)+.12*g(v-.42,.054))
        p['metal']=.61
        return p
    sheet('Brass coat button',cols(x,y,z),minted,(82,37),coatWt,rev=s<0,loop=True,cap=2)
def coat():
    # Underlap: the vent stays open while a narrow inset protects the back of the legs.
    edges=np.array([[-17,629,446],[17,629,446],[-18,634,509],[18,634,509],[-24,639,559],[24,639,559],[-25,642,601],[25,642,601]])
    vertices=edges.reshape(4,2,3)
    sheet('Storm vent',vertices,lining,(85,242),lambda x,y,z,u,v:Wpair('Hips','Vent',S(z,325,560)),rev=True)
    for s in [-1,1]:
        P=panel(s)
        q=sheet('Oilskin',P,oiled,(550,1050),coatWt,rev=s<0,joint='coat')
        delta=unit(np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0)))*s*1.83
        Q=P-delta
        Q[:,0,0]+=s*.85;Q[:,-1,0]=P[:,-1,0]
        Q[-1,:,2]-=.6
        Q[0,:,2]+=1.21
        for i in range(len(Q)):
            for j in range(len(Q[i])):
                coatlocks[tuple(Q[i,j])]=coatWt(*P[i,j],0,0)
        sheet('Lining',Q,lining,(232,539),coatWt,rev=s>0,joint='lining')
        for i,(a,b,rev) in enumerate(((P[:,0],Q[:,0],s<0),(P[-1],Q[-1],s<0),(P[21:,-1],Q[21:,-1],s>0),(P[0],Q[0],s>0))):
            sheet('Bound edges',np.stack([a,b]),(154,110,56),(42,6),coatWt,rev=rev)
        for k,(X,Z,r) in enumerate([(57,244,8.76),(68.4,311.9,9.15),(80.8,391.1,9.68)]):
            j=np.argmin(abs(cut[:,0]-Z))
            y=np.interp(X,P[j,:10,0]*s,P[j,:10,1])
            button(s,k,X,y-1.2,Z,r)
        # turned back revers, including stitched buttonholes
        ridges=np.array([[32,532,147,35,530,147],[33,527,153,45,526.3,154],
          [33.7,521.8,161,63,526,168],[34.2,519.5,166,69.6,527.6,171.3],
          [34.4,518.4,169,68.9,526,174.4],[35.5,513.3,182,63,520,187.2],
          [38.8,508.1,201,55.7,513,204],[40.6,505.4,216,49.3,508.1,219],[42.9,506.5,237,44.3,507.1,238]])
        a=np.array([0,.064,.32,.6,.89,1])[None,:]
        xx,yy,zz,xf,yf,zf=ridges.T[:,:,None]
        R=cols(s*lerp(xx,xf,a),lerp(yy,yf,a)-np.sin(a*pi)*2.75,lerp(zz,zf,a))
        def lapel(x,y,z,u,v):
            # leather grain, stitch and slit, enlarged portrait
            C=sample(1755-105*u,554+v*212+u*33)
            base=sample(951+u*24,242+108*v)
            C=mix(base,C,.47*S(v,.2,.38)*S(u,.94,.75)*S(v,.72,.46))
            C=stitch(C,(1-u)*(abs(x)*.08+22),z)
            C=stitch(C,(v-.356)*92,x+y)
            C=tint(C,1-.19*g(v-.39,.019))
            C=stitch(C,u*26,z)
            H=(z-174)-.63*(abs(x)-54)
            C=tint(C,1+.16*g(H-1,.64)*g(abs(x)-55,4.4)-.53*g(H,.56)*g(abs(x)-55,5.6))
            return textile(C*1.13,x,y,z,u,v)
        sheet('Revers',R,lapel,(124,254),torsoWt,rev=s<0)
        lower=R+[0,2.7,0]
        sheet('Revers facing',lower,lining,(42,74),torsoWt,rev=s>0)
        for a,b,rev in [(R[:,0],lower[:,0],s<0),(R[:,-1],lower[:,-1],s>0),(R[0],lower[0],s>0),(R[-1],lower[-1],s<0)]:
            sheet('Turned seam',np.stack([a,b]),(132,92,47),(15,4),torsoWt,rev=rev)
        # rolled top collar: swept from outward tip to spine
        ctl=np.array([
          [(31,536,144),(37,529,151),(43,524,151),(55,530,155),(68,534,159),(71,535,158.6)],
          [(31,540,133),(36,537,136),(44,534,140),(54,536,146),(65,538,153),(67,539,154)],
          [(30,549,122),(35,548,125),(41,546,130),(47,544,134),(55,542,140),(58,541,143)],
          [(30,559,115),(34,559,118),(37,558,121),(43,557,126),(48,556,131),(51,555,136)],
          [(28,571,114),(31.5,571,116),(35,571,120),(39,572,123),(44,573,128),(46,573,133)],
          [(23,582,114),(26,583,116),(30,585,119),(34,586,123),(37,589,127),(39,590,133)],
          [(12,588,115),(15,590,116),(19,592,119),(21,595,123),(23,599,128),(24,601,133)],
          [(0,590,115),(0,592,116),(0,594,119),(0,598,123),(0,602,128),(0,604,133)]],float)
        # Flare the collar across the centre back and under the rolled scarf
        f=S(ctl[:,:,1],558,600)
        ctl[:,:,0]*=(1+.155*f)*s
        ctl[:,:,1]+=4.1*f
        ctl[:,:,2]+=f*2.2
        ctl[:2,:,2]+=np.array([0.,-.36,-.85,-.77,-.4,0.])
        def collar(x,y,z,u,v):
            C=sample(921+u*29,197+v*112)
            C=stitch(C,(1-u)*27,y+x)
            C=stitch(C,v*87,x+z)
            C=tint(C,1-.19*g(v-.093,.019)*S(u,.3,.7)+.17*g(v-.114,.026))
            C=tint(C,1-.21*g(u-.855,.017)+.16*g(u-.895,.027))
            return textile(C*1.03,x,y,z,u,v)
        sheet('Storm collar',ctl,collar,(144,209),torsoWt,rev=s>0,joint='storm')
        low=ctl+[0,.15,2.32]
        sheet('Under collar',low,lining,(44,80),torsoWt,rev=s<0)
        # Dark folded facing between the backs of the revers and the coat
        under=ctl[:,0].copy()
        under[:,0]*=.78;under[:,2]+=16
        sheet('Collar facing',np.stack([ctl[:,0],under]),(95,62,31),(40,21),torsoWt,rev=s>0)
        for a,b,rev in [(ctl[:,-1],low[:,-1],s<0),(ctl[0],low[0],s<0),(ctl[:,0],low[:,0],s>0)]:
            sheet('Piping',np.stack([a,b]),(171,125,66),(26,5),torsoWt,rev=rev)
sleevepath=[
(67,568,158,11,12),(71,568,159,14,16),(73,569,164,17.8,21.7),(75.5,569,172,20.1,24.8),
(78.3,570,184,21.3,26.2),(85.1,574.5,202,21.3,27.3),(93.7,579,223,20.65,27.7),
(100,583,237,21,28),(104,585,245,21.7,28.4),(107.2,586.7,251,21.9,28.5),
(110.3,587.3,257.2,21.5,28.6),(112.92,587.7,263.7,21.7,28.4),(116.3,587,271,22.4,28.9),
(119.4,586,277.7,21.8,28.8),(123,584.9,285,21.95,28.3),(128.1,583,296,22.7,27.5),
(134.4,580,311,23.1,26.2),(139.4,578,322,23.65,25.5),(144,576,333,23.2,24.4),(147.9,574,342,22.9,24)]
def sleeveWt(s):
    def weight(x,y,z,u,v):
        suf=side(s)
        if z<209:
            a=S(z,165,202);d=S(abs(x),49,95)
            c=.17+(1-d)*.41
            return {'UpperArm'+suf:1-(1-a)*c,'Clavicle'+suf:(1-a)*c*.78,'Chest':(1-a)*c*.22}
        return Wpair('UpperArm'+suf,'Forearm'+suf,S(z+.25*(abs(x)-110),232,286))
    return weight
def sleevepaint(x,y,z,u,v):
    # the visible seam follows the inside of each arm
    sx,sy,sz,sr,sd=np.array(sleevepath).T
    Z=np.clip(z,161,305)
    centre=ip(Z,(161,68),(176,69),(205,77),(241,92.5),(260,103),(280,110),(305,121))
    th=u*2*pi
    U=ip(Z,(152,4),(172,11),(210,16),(242,18),(271,19),(316,19))
    a=U*np.cos(th)
    f=sample(232+centre+a,Z)
    b=sample(910-centre-a*.92,Z)
    # Map the side view lengthwise, avoiding the surrounding paper
    d=sample(584+np.sin(th)*21,np.clip(z,168,309))
    c=mix(f,b,S(np.sin(th),-.72,.72))
    c=mix(c,d,.97*g(np.sin(th),.57))
    c=mix(c,sample(956+np.sin(th*1.4)*14,Z+75),S(c[...,2],106,165))
    c=tint(c,1-.47*g(u-.35,.006)+.22*g(u-.34,.007)-.48*g(u-.65,.006)+.23*g(u-.66,.006)-.21*g(u-.01,.005)-.21*g(u-.99,.005))
    return textile(c,x,y,z,u,v)
def sleeve(s):
    T=np.array(sleevepath)
    T[:,0]-=ip(T[:,2],(150,4),(184,7),(211,9),(272,10),(319,7),(342,4))
    T[:,0]*=s
    wt=sleeveWt(s)
    def crease(dx,dy,t,path):
        z=path[:,2:3]
        a=z+6*np.sin(t*2-.8)+1.4*np.cos(t*5)
        rip=(2.*np.sin(a*.39)+.75*np.sin(a*.74)+.5*np.sin(a*.94))*g(z-260,35)+.81*np.cos(6*t+z*.065)
        return dx*(1+.045*rip),dy*(1+.039*rip)
    cloth=tube('Oilskin sleeve',T,18,sleevepaint,(308,399),wt,axis=[s,0,0],mod=crease,cap=1)
    # raised welt

    # seam is textured through the full panel
    # Narrow raised sleeve welt follows the upper arm
    # Turnback cuff with a visible interior and a tailored rounded edge
    t=np.linspace(0,2*pi,21)[None,:]
    l,r=np.array([[-12,21],[-15,23],[-15,26.3],[-13.7,27.8],[-11.5,28.35],[10,29],[12,28.6],[13.65,26.8],[13.8,25],[13.35,23.8],[8,22.75],[4,15.5],[3,12.7]]).T[:,:,None]
    dz=l+.68*np.cos(3*t)
    R=r+.84*np.sin(3*t+l*.034)+.34*np.sin(7*t)
    P=cols(s*(135.5+R*np.cos(t)*.902+dz*.434),576.7+R*np.sin(t)*1.025-dz*.089,333.5+dz*.903-R*np.cos(t)*.434)
    def cuff(x,y,z,u,v):
        c=sample(136.9+223+tri(u*5.5)*18,322+np.clip((v-.27)*76,0,18))
        C=sample(587+np.sin(u*6.28)*21,315+np.clip((v-.3)*135,0,22))
        C=mix(C,c,.11)*.943
        C=tint(C,1-.34*g(u-.455,.006)-.35*g(u-.96,.006)+.24*g(v-.315,.025)+.17*g(v-.52,.028))
        C=tint(C,1-.43*S(v,.57,.73)+.21*g(v-.236,.039)+.14*g(v-.58,.035)-.13*g(v-.615,.017)-.27*g(v-.731,.039)-.28*g(u-.38,.006))
        return textile(C,x,y,z,u,v)
    sheet('Turnback',P,cuff,(314,122),wt,rev=s<0,loop=True,cap=2)
