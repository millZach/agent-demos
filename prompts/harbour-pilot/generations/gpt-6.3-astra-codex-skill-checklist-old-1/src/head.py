cat='Portrait'
# Rows give portrait height, frontal half-width, and depths at midline,
# temple, and occiput. The last rings turn under the jaw and into the neck.
profile=[
(35,39,-33,-9,8),(49,66,-40,-9,14),(67,78,-44,-9,19),
(82,85,-46.5,-9,22),(99,90,-48.2,-9,24),(115,93,-49,-9,25),
(128,95,-49.5,-9,25),(140,96,-50,-9,25),(148,96,-49.6,-9,25),
(154,96,-48.7,-9,25),(157,96,-48,-9,25),(160,96,-47.2,-9,25),
(175,96,-46.6,-9,24),(178,96,-46.8,-9,24),(183,97,-47.3,-9,24),
(190,98,-47.4,-9,24),(200,99,-47.7,-9,23),(210,99,-47.9,-9,22),
(218,98,-48.3,-9,21),(225,97,-48.7,-9,20),(232,95,-49.1,-9,19),
(237,94,-49.6,-9,18),(242,93,-50,-9,17),(246,92,-50.3,-9,16),
(251,91,-50.6,-9,15),(258,89,-51.4,-9,14),(264,88,-52,-9,13),
(269,87,-52.7,-9,12),(273.6,86,-52.4,-9,11),(275,86,-52.35,-9,10.8),
(279,85,-52.5,-9,10),(285,84,-52.1,-9,9),(294,82,-50.9,-9,8),
(306,80,-51.8,-9,8),(317,77,-52.9,-9,8),(326,73,-53.1,-9,7),
(335,64,-52.7,-10,7),(342,53,-51.1,-12,7),(347,46,-48,-13,7),
(350,49,-42,-13,7),(356,56,-36,-12,7),(372,62,-32,-11,7),
(396,67,-30,-9,9),(428,73,-29,-7,12),(464,85,-31,-4,18),(506,104,-35,0,27)]
# Paired edge loops around actual palpebral and oral openings.
ix=a([0,4,8,12,16,21,26,31,36,41,46,51,56,61,66,71,76,81,85.5,89,92,94.5,96])
ix=np.r_[-ix[:0:-1],ix]
eye0,eye1=11,12
mouth0,mouth1=28,29
def Z(t):return 17.3+.25*t
def eyeLid(x,upper):
    q=sat((x-21)/50)
    return 172-1.8*q+(-10.3 if upper else 4)*sin(pi*q)**.84-1.35*sin(pi*q*2-.5)*sin(pi*q)*(-1 if upper else 1)
def globe(x,t):
    return -38.2-sqrt(np.maximum(0,7.05**2-((x-46)/4)**2-((t-168)/4)**2))
def noseform(x,t):
    # Broken bridge, bulb, folded alae and columella.
    d=interp(t,[(128,0),(144,1),(153,2),(165,3),(175,5),(190,7.7),(210,11.6),(218,12.5),(225,12.7),(232,12.2),(237,11.1),(242,9),(246,4.6),(251,1.3),(260,0)])
    w=interp(t,[(128,13),(171,12),(206,15),(226,16.5),(238,13),(246,9),(255,6)])
    return d*exp(-(x/w)**2.4)+5.2*G((x-21)/8.2)*G((t-228)/12)-1.35*G((x-19)/5)*G((t-237)/3)
def fd(x,t,rad,fy,sy):
    cosphi=sqrt(max(0,1-(x/rad)**2))
    y=fy+(sy-fy)*(1-cosphi)**1.26
    # bone at orbit, temporal fossa, cheek, jowl, and chin
    y+=1.6*G((x-78)/18)*G((t-159)/30)
    y-=2.65*G((x-55)/26)*G((t-143)/12)
    y+=2.85*G((x-44)/24)*G((t-166)/16)
    y-=2.65*G((x-60)/24)*G((t-200)/23)
    y+=1.9*G((x-74)/15)*G((t-251)/28)
    y-=1.0*G((x-74)/16)*G((t-299)/19)
    y+=1.4*G((x-37-(t-236)*.43)/4.2)*G((t-254)/27)
    y+=.72*G((x-49)/6)*G((t-285)/17)
    y+=1.2*G((x-23)/9)*G((t-320)/20)
    y-=.55*G((x-8)/4)*G((t-258)/10)
    return y-noseform(x,t)
H=[];UV=[];D=[];BL=[];BR=[]
backn=14;cw=len(ix)//2
for i,(val,rad,fy,sy,by) in enumerate(profile):
    row=[];uv=[];delta=[];bl=[];br=[]
    for j,xx in enumerate(list(ix)+[None]*(backn-1)):
        blink=np.zeros(3);op=np.zeros(3);z=val
        if xx is not None:
            xp=xx*rad/96
            x=abs(xp)
            if 8<=i<=15 and 21<=abs(xx)<=71:
                up=i<=eye0
                z+=(eyeLid(abs(xx),up)-profile[eye0 if up else eye1][0])*[0,.27,.7,1,1,.72,.4,0][i-8]
            if 25<=i<=32:
                z+=(-1.72*G((x-36)/14)+.36*G(x/7))*G((val-274)/15)
            y=fd(x,z,rad,fy,sy)
            if 7<i<16:
                q=smooth((abs(xx)-15)/6)*smooth((77-abs(xx))/6)
                f=q*[0,.12,.65,1,1,.7,.26,0][i-8]
                y=mix(y,globe(x,z)-.49,f)
                tz=mix(eyeLid(abs(xx),False),eyeLid(abs(xx),True),.19)
                move=(tz-eyeLid(abs(xx),i<=eye0))*[0,.14,.53,1,1,.62,.3,0][i-8]*q
                blink=a([0,(globe(x,z+move)-globe(x,z))*f-.21*f,Z(z+move)-Z(z)])
            if 14<x<78 and 134<z<202:
                y=min(y,globe(x,z)-.68)
                blink[1]=min(blink[1],globe(x,z+4*blink[2])-.67-y)
            if i>=mouth1:
                f=G((x/48)**2)*smooth((45-x)/13)*smooth((380-val)/43)
                op=a([0,1.48*f,4.4*f])
            elif i>=25:
                op=a([0,-.24,-.39])*G(x/30)*smooth((45-x)/13)*G((val-274)/8)
            if i>=34:
                z-=smooth((val-284)/60)*smooth((389-val)/39)*22*(x/rad)**3
            # The jaw turns in below the ear. Increase texel space around the profile.
            y-=5.5*G((z-309)/45)*(x/rad)**3
            y-=1.1*G((x-41-(366-z)*.41)/7)*G((z-376)/30)
            p=[xp/4,y,Z(z)]
            wrap=max(0,np.arcsin(x/rad)-.91)/.661
            turn=wrap**1.24*39+(1-rad/96)*60*(x/rad)**3
            uvp=[.5+np.sign(xp)*(x+turn)/380,sat((min(z,388)+max(0,z-388)*.365-25)/408)]
        else:
            theta=(j-len(ix)+1)*pi/backn
            p=[rad/4*cos(theta),sy+(by-sy)*sin(theta),Z(z)-smooth((z-284)/60)*smooth((389-z)/39)*5.5]
            p[1]-=5.5*G((z-309)/45)*cos(theta)**4
            uvp=[.5+np.sign(cos(theta)+.001)*(135+54*(1-abs(cos(theta))))/380,sat((min(z,388)+max(0,z-388)*.365-25)/408)]
        row.append(p);delta.append(op);uv.append(uvp)
        bl.append(blink if p[0]>0 else [0]*3);br.append(blink if p[0]<0 else [0]*3)
    H.append(row);D.append(delta);UV.append(uv);BL.append(bl);BR.append(br)
H=a(H);UV=a(UV)
for k in range(5):
    sm=(np.roll(H,1,axis=1)+np.roll(H,-1,axis=1)+np.roll(H,1,axis=0)+np.roll(H,-1,axis=0))*.25
    H=rgbmix(H,sm,.65*smooth((H[:,:,2]-83)/12)*smooth((123-H[:,:,2])/15)*(.45+.55*smooth((H[:,:,1]+50)/17)))
offset=6
H,UV,D,BL,BR=[np.roll(A,offset,axis=1) for A in (H,UV,D,BL,BR)]
cw+=offset
UV=np.concatenate([UV,UV[:,:1].copy()],axis=1)
UV[:,-1,0]=.999
UV[:,0,0]=.001
def holes(i,j):
    mid=abs(j-cw+.5)
    return (i==eye0 and 5<mid<15) or (i==mouth0 and mid<11)
patch(H,'portrait',neck,True,caps=True,uv=UV,skip=holes,capmat='skin',morph={'Blink.L':a(BL),'Blink.R':a(BR),'JawOpen':a(D)})
for s in [-1,1]:
    l=control(s)
    E=bone('Eye'+l,(11.5*s,-38.2,Z(168)),(11.5*s,-46,Z(168)),'Head')
    # Inset eyes, separately aimable with shaped outer rims.
    angle=np.arange(20)*pi/10
    r=a([.15,1.15,2.4,3.65,4.9,5.9,6.55,7.05,6.4,4,1.5])
    X=ch(r)*cos(angle);T=ch(r)*sin(angle)
    Y=-38.2+ch(np.where(np.arange(len(r))<8,-1.,1.)*sqrt(np.maximum(0,7.05**2-r**2)))+X*0
    EYE=np.stack([X+s*11.5,Y,T+Z(168)],-1)
    uv=uvgrid(.5+X/14.25,.5+T/14.25)
    patch(EYE,'iris',E,True,uv=np.concatenate([uv,uv[:,:1]],1),caps=True,flip=True,capmat='hole',group='Details')
    for idx in (eye0,eye1):
        jj=cw+s*np.arange(5,16)
        Q=H[idx,jj]
        lid=(a(BL) if s==1 else a(BR))[idx,jj]
        layers=a([Q,Q+[0,1.85,0]])
        patch(layers,'lashes' if idx==eye0 else 'skinshade','Head',morph={'Blink'+l:a([lid,lid])},flip=(s==1)==(idx==eye1))
        if idx==eye0:
            tube(Q+[0,-.035,0],.06+.17*sin(seq(11)*pi),'lashes','Head',5,morph={'Blink'+l:np.repeat(lid[:,None],5,axis=1)})
    # cupped auricle, tragus, concha and a raised helix
    c=a([s*25.3,-10.5,74])
    tangent=a([s*.55,.835,0]);outward=a([s*.835,-.55,0])
    ang=np.arange(14)*pi/7
    ear=[]
    for sc,d in ((.1,-1.15),(.47,-.21),(.61,1.12),(.73,.72),(.86,1.86),(1,.35),(.84,-2.51),(.3,-3.8)):
        ear.append(c+(ch(cos(ang)*(4.45-.82*sin(ang))) * tangent+ch(sin(ang)*8.3)*[0,0,1])*sc+outward*d)
    patch(ear,'ear','Head',True,caps=True,flip=s<0,group='Details')
    oval(c+outward*.5-tangent*2.3+[0,0,1],[1,1.1,1.6],'skin','Head',8,5,group='Details')
    # nostril shading and soft tufted brows
    oval([s*4.82,-54.6,Z(235.6)],[1.02,.42,.46],'lashes','Head',8,4,group='Details')
    for k in range(3):
        q=seq(10);x=18+q*60+k;z=145-12*sin(pi*q*.89)+k*3
        brow=[]
        for X,T in zip(x,z):
            rad,fy,sy=[np.interp(T,a(profile)[:,0],a(profile)[:,i]) for i in (1,2,3)]
            brow.append([s*X/4,fd(X,T,rad,fy,sy)-.26,Z(T)])
        tube(brow,(.1+.48*sin(pi*q)**.55,.19+.42*sin(pi*q)), 'locks4','Head',5,vec=[0,0,1],group='Details')
# mouth, teeth and oral cavity
for i in [mouth0,mouth1]:
    J=slice(cw-11,cw+12)
    Q=H[i,J];move=a(D)[i,J]
    patch([Q,Q+[0,1.7,0],Q+[0,4.6,0]],'lipint','Head',morph={'JawOpen':a([move,move,move])},flip=i==mouth1)
x=np.linspace(-12,12,15)
for start,end,y,mat,op in [(82.5,92.7,-48.4,'cavity',0),(85.0,87,-50.25,'teeth',0),(85.9,87.3,-49.9,'teeth',1)]:
    P=a([np.stack([x,y+.034*x*x,x*0+v],-1) for v in (start,end)])
    patch(P,mat,'Head',morph={'JawOpen':np.broadcast_to([0,1.35*op,4.4*op],P.shape)})
