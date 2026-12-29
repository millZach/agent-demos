M.cat='face'
# layered rings define the dome, brow, infraorbital folds, muzzle, lips and chin
cranium=[
(17.0,0,-39,-39),(18,10,-57,-23),(21,18,-68,-13),(25,24,-74,-8),
(30,29,-78,-5),(35,32,-80,-3),(39,34,-81,-2),(43,36,-82,-1),
(47,38,-83,0),(51,39,-84,0),(54,40,-84,1),(56.8,40.7,-84,1),
(60,41,-84,0),(62,41.6,-85,-1),(65,41.6,-86,-2),(69,41,-87,-4),
(73.5,41,-89,-6),(77,42,-91,-10),(80,43,-91,-13),(82,44,-91,-15),
(83.2,45,-90,-16),(84,45,-92,-17),(85.4,46,-98,-18),(87,47,-100,-20),
(90,49,-101,-21),(94,51,-101,-23),(99,52,-100,-24),(105,52,-99,-26),
(111,50,-96,-29),(116,46,-92,-33),(121,39,-87,-39),(125,29,-81,-45),
(128,17,-74,-52),(129,0,-63,-63)]
facec=4
def headpt(r,k):
    h,w,f,b=cranium[r];a=abs(k);s=1 if k>0 else -1
    if w==0:return A([facec,f,h])
    if a>18:
        t=pi*(a-18)/16
        return A([facec+s*w*cos(t),(b+f)*.5+(b-f)*.5*sin(t),h])
    # even across central face, curved around the temples
    q=a/18;theta=mix(q*1.57,math.asin(min(q,1)),.85);X=w*sin(theta);x=s*X
    Y=(f+b)/2-(b-f)/2*max(0,cos(theta))**.76
    z=h+g(h,86,16)*(min(a/13,1)**1.9)*(10.5 if a<14 else 10.5*(18-a)/5)
    z+=min(1,X/14)*g(h,56,7)*.8
    Y+=g(X,18,9)*g(h,57,5)*6.2
    Y-=g(X,16,15)*g(h,49,4)*5.8+g(X,0,6)*g(h,54,9)*3.2
    Y-=g(X,27,8)*g(h,66,6)*8.5+g(X,17,6)*g(h,64,3)*3
    Y+=g(X,23,5)*g(h,74,5)*1.5
    Y-=g(X,6,13)*g(h,76,7)*4.4
    Y-=g(X,35,10)*g(h,98,17)*6
    Y+=g(X,16+.66*(h-70),1.8)*g(h,78,9)*2.2
    Y-=g(X,22+.67*(h-70),3)*g(h,78,10)*2.3
    Y+=g(X,29,5)*g(h,86,3)*2.75
    Y+=g(X,0,1.6)*g(h,77,4)*.77
    Y+=max(0,cos(theta))*(g(h,35,1.2)+g(h,42,1.5))
    if r in (20,21) and a>12:
        Y+=g(a,14,1.5)*1.2
    if r==21 and a==13:return headpt(20,k)
    return A([facec+x,Y,z])
# 52 samples around each ring
H=A([[headpt(i,j if j<=26 else j-52) for j in range(53)] for i in range(len(cranium))])
add(H,'face','head',cut=[(6,18,23,29),(9,13,4,12),(9,13,-12,-4),(20,21,-13,13)],d=2.55)
# connect nape and underside of chin to clavicles
nape=hole(H,6,18,23,29)
nape=roll(nape[::-1],-2)
nape=min([roll(r,k) for r in (nape,nape[::-1]) for k in range(36)],key=lambda p:np.sum((p-neckring)**2))
N=[nape]
for t in [.21,.51,.78]:
    R=mix(nape,neckring,t)
    # fill out muscular neck between skull and trapezoids
    R[:,0]+=(R[:,0]-3)*.23*sin(t*pi)
    R[:,2]+=(R[:,2]-72)*.23*sin(pi*t)
    R[:,1]-=sin(pi*t)*(16*smooth((R[:,2]-47)/38)+3)
    R[:,1]+=8*(1-smooth((R[:,2]-32)/30))
    N.append(R)
add(N+[neckring],'skin','neck',d=1.24)
M.relaxat([neckring,nape,N[1],N[-1]],.53,3)
# deep mouth pouch, top rim and rolling lower lip
upper=H[20,np.arange(-13,14)%52];lower=H[21,np.arange(-13,14)%52]
mouth=[upper]
for t in [.12,.29,.5,.74,.92]:
    R=mix(upper,lower,t);q=np.cos(np.linspace(-pi/2,pi/2,len(R)))**.6
    R[:,1]+=q*(.8+18*sin(t*pi));R[:,2]+=q*(-2*sin(2*pi*t))
    mouth.append(R)
add(mouth+[lower],'mouth','mouth',group='body',d=1.6)
eyes={}
for s in [-1,1]:
    sd=side(s)
    def fp(a,y,z):return A([facec+s*a,y,z])
    # eyelid loops converge onto the sphere
    edge=hole(H,9,13,4,12) if s==1 else hole(H,9,13,-12,-4)[::-1]
    center=fp(18.55,-74,57.75);eyes[sd]=center
    def eyering(width,hi,lo,bias):
        R=[]
        for t in tau*seq(24):
            x=sin(t)*width;h=(-hi if cos(t)>0 else -lo)*cos(t)-.095*x
            y=-sqrt(max(1,8.9**2-x*x-h*h))+bias+x*.17
            R.append(center+xyz(s,x,y,h))
        return A(R)
    R=eyering(7,1.83,2.28,.1);edge=min([roll(Q,i) for i in range(24) for Q in (edge,edge[::-1])],key=lambda a:np.sum((a-R)**2))
    lids=[edge,mix(edge,eyering(8,3.4,3.7,-1.7),.66),eyering(7.46,2.65,3.27,-1.1),
          eyering(6.86,1.77,2.37,-.61),eyering(6.58,1.6,2,.38),eyering(5.2,1.45,1.7,3.46)]
    tag='lid'+sd
    add(lids,'lid',tag,d=3.4,group='body',sd=s)
    # interior of eye socket
    add([lids[-1],np.tile(center,(25,1))],'mouth',tag,d=.85,group='body')
    egg(center,[8.1,8.68,7.8],'eye','eye'+sd,16,10,2.8,sd=s)
    # sloping brows with a central knot
    rows=[]
    for a,y,h,r,dep in [(0,-83,49,1,1),(2,-85,48,4,4.5),(5,-86,48,6.2,5.8),(9,-86,49,7,6.45),(13,-85,49,6.1,6.7),(17,-83,48,5.5,6.3),(21,-81,47.9,5,6.1),(25,-78,48,5.3,5.3),(29,-74,49,5.1,4.5),(33,-69,51.5,4,4.3),(35,-64,55,2,3),(35,-61,56,0,0)]:
        rows.append(circle(fp(a,y,h),[0,0,r],xyz(s,.42*dep,dep,0),12))
    add(rows,'brow','brow'+sd,cap=1,d=2.85)
    # ragged helix with recessed concha
    outline=np.array([(34,54),(39,52),(44,51),(50,48.5),(54,48),(56,50),(56,54),(55,52.7),
        (53,55),(53.2,59),(55,61),(54.3,64),(53.5,62.8),(53,65),(50.8,69),(50,66),(49.2,69.4),(47,71.6),(43.5,71.2),(40,68),(39,65),(36,65)])
    e=[]
    for f,d in [(0,5),(.63,4),(1,-1.8),(.954,-4.6),(.801,-6.8),(.705,-6.6),(.56,-4.2),(.37,-2),(.2,-1.1),(0,-.8)]:
        row=[]
        for X,Z in outline:
            x=mix(45,X,f);h=mix(59.6,Z,f)
            y=-38+(x-44)*.38+(h-60)*.08+d
            if x<42:y-=4.8*g(h,63,3)
            row.append(fp(x,y,h))
        e.append(loop(row))
    add(e,'ear','ear'+sd,d=2.4,sd=s)
    # boar tusk emerging from the lower gum, right-hand point chipped
    tusk=[]
    for i,(x,y,h,b) in enumerate([(23,-90,94,4),(24,-93,91,6),(25,-94,88,5.8),(26,-94,84,5.25),(27,-94,80,4.5),(27.5,-94,77,3.8),(27.8,-93,74,2.55),(27.3,-92,71.4,1.55),(26.8,-93,70.3,.51),(26.6,-92.7,70,0)]):
        ring=circle(fp(x,y,h),xyz(s,b,.3*b,0),[0,b*.86,0],12)
        if s==1 and i>=6:
            ring[:,2]+=max(0,74-h)+np.maximum(0,np.sin(tau*seq(12)*3+1)*2.6)+np.cos(tau*seq(12))*.85
            if i==9:break
        tusk.append(ring)
    add(tusk,'tusk','jaw',cap=True,d=2.2,sd=s)
# nose and nostrils
P=[]
for h,y,w,r in [(51,-83,4,3),(55,-84,6,4.6),(58,-85,7,5.5),(61,-87,8,6.2),(64,-90,9,6.7),(66.5,-92,8.9,5.8),(68,-93,7.6,5),(70,-92.8,5,4.1),(71.5,-92,3,2.8),(72,-91,0,0)]:
    P.append(circle([facec,y,h],[w,0,0],[0,r,0],16))
add(P,'nose','head',cap=1,d=3)
for s in [-1,1]:
    P=[]
    for a,y,z,r in [(3,-90,67,3),(6,-90.4,64.5,4.2),(9.7,-90,63.4,3.8),(12.1,-89.7,64.5,3.4),(12.4,-89.4,66.9,3),(11.3,-89,69,2.3),(9.8,-88,69.2,1.2)]:
        P.append([facec+s*a,y,z])
    tube(P,[3,4.2,3.8,3.4,3,2.3,1.2],'nose','head',10,2.55)
    egg([facec+s*9.3,-91.2,67.5],[3.5,1.25,1.7],'nostril','head',10,5,1.7,axes=[[.96*s,0,-.26],[0,1,0],[.26*s,0,.96]])
# plaited and tied beard
M.cat='beard'
beardProfile=A([(96,-98,1,1),(100,-99,9,4),(104,-101,14,6),(110,-103,18,7),(116,-103,19.5,9),(121,-103,18,10),(126,-102,15,10),
    (130,-101,12.7,9),(133,-100,11,8),(138,-100,11.8,8),(143,-100,8.7,7.6),(147,-101,8.2,7),(151,-101,8.4,7),
    (155,-102,8.8,7.8),(161,-102,9,8),(166,-101,7.9,6.5),(170,-101,5.3,5.2),(174,-100,2.6,3),(179,-98,0,0)])
def beardpt(h,t,k=1):
    y,w,r=(np.interp(h,beardProfile[:,0],a) for a in beardProfile.T[1:])
    return A([facec+sin(t)*w*k,y-cos(t)*r*k,h])
add([[beardpt(h,a,1+.102*sin(11*a+h*.23)) for a in seq(20)*tau] for h,*_ in beardProfile],'hair','beard',cap=1,d=2.3)
for z0,z1,width,n,phase in [(99,135,1.6,13,.19),(125,151,1.4,10,.28),(149,179,1.33,9,.26)]:
    for k,a in enumerate(seq(n)[:-1]*tau):
        P=[]
        for t in seq(6):
            z=mix(z0+1.7*sin(k*14),z1+3*sin(k*25),t);ang=a+phase*sin(t*4+1.7)+t*.23
            P.append(beardpt(z,ang,.89+.089*sin(t*pi)))
        tube(P,A([.45,.89,1,.94,.75,.47,.035])*width,'lock','beard',5,1.22)
for i in range(4):
    a=tau*seq(16)[:-1]
    P=[beardpt(143.2+i*2.12+1.25*sin(t+i*2.88),t,1.025) for t in a]
    tube(P,1.44,'cord','beard',5,1.4,closed=True)

