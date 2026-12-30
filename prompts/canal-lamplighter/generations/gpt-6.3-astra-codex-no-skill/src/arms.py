group('09   Rolled sleeves')
a=mark()
shoulder=V((52,1,183));elbow=V((101,1,264));wrist=V((161,-12,354))
ua='UpperArm.L';fa='Forearm.L';hand='Hand.L'
def sleevw(p):
    u=clamp((p-shoulder).dot((elbow-shoulder).normalized())/94)
    return weigh([(-.15,'Clavicle.L'),(.21,ua),(.87,ua),(1,fa)],u)
def sleeve(u,t,p):
    f=(.85+.08*cos(t*3+3*u)+.06*sin(t*4+u*9))*(1-.27*exp(-((u-.787+.042*cos(t*3))/.046)**2))
    if cos(t)>0 and sin(t)<-.31:f*=.77
    f*=1-.42*exp(-((sin(t)+.58-.24*cos(7*u))/.135)**2)*exp(-((u-.52)/.25)**2)
    f*=1-.51*exp(-((u-.75+.16*sin(t+.4))/.062)**2)*exp(-((sin(t)-.41)/.61)**2)
    return mul(navyl,f)
def sleevefold(p,u,t):
    r=(1.8*sin(t*5+u*10)+1.7*sin(t*3+.8))*sstep((u-.17)/.46)
    return p+V((.76*r*sin(t),-r*cos(t),-.46*r*sin(t)))
tube([(47,1,169,6,8),(53,1,176,15,17),(59,1,187,20.5,23.5),(67,1,200,21.4,24),(73,1,212,21,23.5),(81,1,221,22.5,23),(86,1,234,20,22),(93,1,244,19,21),(98,1,254,18,20),(101,1,262,16,17)],sleeve,sleevw,16,1,(.84,0,-.5),shade=.26,style=lambda u,t,p:uv(848.5+162.5*sin(t),1600+205*u),callback=sleevefold)
def cuffco(u,t,p):return mul(navy,(.91+.17*cos(4*t+u*4)-.11*sin(2*t)-.36*exp(-((u-.54-.065*sin(t*2))/ .085)**2))*(.7 if u>.83 else 1))
cuff=[(88.5,1,242,21,22),(89,1,243,23,23.5),(91,1,246,25,25),(95,1,252,24.4,24.5),(97,1,255.5,22,22.4),(99,1,258.5,23.7,23.8),(102.5,1,264,22.8,23),(104,1,266,21.7,22),(105,1,267.5,18,18.8),(104,1,266,14,15)]
tube(cuff,cuffco,sleevw,16,axis=(.85,0,-.53),shade=.36,callback=sleevefold)
mirror(a)
group('10   Hands • continuous skin')
a=mark()
# Local basis u = radial (thumb), v = back of hand, w = distal
palx=V((.886,0,-.464)).normalized();paly=V((0,1,0));palz=palx.cross(paly)
def hp(p):return wrist+palx*p[0]+paly*p[1]+palz*p[2]
def handxyz(p):
    p=V(p)-wrist;return V([p.dot(ax) for ax in (palx,paly,palz)])
digits=['Little','Ring','Middle','Index']
# rest lengths of proximal, middle and distal phalanges
fingerdefs=[(-11.75,28.7,-.155,13.7,8.2,7.6,3.38),(-4.03,31.7,-.061,16.4,10.5,8.9,3.85),(3.98,32.4,.022,18,11.3,9.4,4.02),(11.92,31.1,.102,16.9,10.1,8.85,3.83)]
def digitname(i,j):return (digits[i] if i<4 else 'Thumb')+'.0'+str(j+1)+'.L'
digitjoints=[]
for i,(x,z,ang,l1,l2,l3,r) in enumerate(fingerdefs):
    center=V((x,-.006*x*x,z))
    digitjoints.append([center+V((sin(ang)*f,0,cos(ang)*f)) for f in (0,l1,l1+l2,l1+l2+l3)])
digitjoints.append([V(p) for p in [(9.5,-2,8.5),(17.9,-5.8,21.4),(22.25,-6.6,30.8),(26.5,-6.25,40)]])
def combine(pairs):
    res=defaultdict(float)
    for a,v in pairs:
        for bone,q in (a.items() if isinstance(a,dict) else [(a,1)]):
            if v*q>.00001:res[bone]+=v*q
    return dict(res)
def webweights(t):
    X=t/4.;i=int(clamp(X,0,3));left=i-1 if t%4==0 and t not in (0,16) else i
    return combine([(digitname(left,0),.5),(digitname(i,0),.5)])
def basepoint(p):return V((p[0]/S,p[1]/S,793-p[2]/S))
def at(i):return handxyz(basepoint(G.pts[i]))
def skincol(m,f=1):return mul(mix(skin,'ef9b82',clamp(m)),f)
rings=[]
# forearm continues to the joint, then tapers into the carpal arch
fore=[(.0,15.3,15.6),(.09,15.5,15.8),(.16,15.6,15.4),(.28,15.15,14.7),(.45,13.1,12.4),(.65,11.1,10.75),(.80,10,9.3),(.91,9.72,8.85),(1.,10.1,8.23)]
armdir=(wrist-elbow).normalized()
for f,rx,ry in fore:
    mid=elbow.lerp(wrist,f)
    D=armdir.lerp(palz,sstep((f-.76)/.24)).normalized()
    A=V((D.z,0,-D.x)).normalized();B=D.cross(A)
    R=[]
    for j in range(32):
        t=(j/16.-.5)*pi
        p=mid+A*(rx*sin(t))+B*(-ry*cos(t))
        w=blend(ua,fa,.46+.54*sstep(f/.17)) if f<.2 else blend(fa,'Roll.L',sstep((f-.22)/.65)) if f<.86 else blend('Roll.L',hand,.46*sstep((f-.86)/.14))
        co=skincol(.086+.25*exp(-((f-.12)/.12)**2)+.082*sin(t*2+f),.96+.047*cos(t-.55))
        R.append(G.point(p,co,w))
    if rings:bridge(rings[-1],R)
    else:cap(R)
    rings.append(R)
def handsection(j,z,rx,ry,k):
    t=min(j,32-j);v=t/8-1
    M=clamp(z/20)
    X=sin(pi*.5*v)*(1-M)+v*M
    y=ry*(max(0.,1.-X*X)**(.5-.22*M))
    x=X*rx
    # abductor of thumb and hypothenar pad
    if j<=16:y=-y-1.6*exp(-((x-8)/5.5)**2-((z-14)/9.6)**2)-.7*exp(-((x+9)/5)**2-((z-18)/8)**2)
    y-=.007*x*x*M
    if k>=4:
        x=clamp(x,-15.9,15.9)
        y*=1-.15*abs(cos(pi*t/4))**3*sstep((k-4)/2)
        z-=sstep((k-3)/3)*(.012*x*x+max(0,-x)*.12)
        if k==6:z+=.75*cos(t*pi/2)
    return V((x,y,z))
palm=[(0,10.1,8.23),(5,11.9,8.1),(10.5,13.35,7.8),(16.5,14.45,7.4),(22,15.3,6.75),(27.6,15.85,6.02),(33.4,16,5.08)]
palmrings=[rings[-1]]
for k,(z,rx,ry) in enumerate(palm[1:],1):
    R=[]
    for j in range(32):
        t=min(j,32-j)
        local=handsection(j,z,rx,ry,k)
        if k==1:w=blend('Roll.L',hand,.89)
        elif k>4:w=combine([(hand,.93 if k==5 else .61),(webweights(t),.07 if k==5 else .39)])
        else:w=hand
        if 11<=j<=20 and k<=4:
            q=[0,.19,.52,.6,.39][k]*sstep((t-11)/4)
            w=combine([(w,1-q),(digitname(4,0),q)])
        tone=.12+.11*exp(-((z-10)/4)**2)+.11*sin(j*.5)*sin(z/10)+.12*exp(-((z-32)/4)**2)
        if 13<j<18 and k in [2,3]:R.append(None);continue
        R.append(G.point(hp(local),skincol(tone),w))
    L=palmrings[-1]
    for j in range(32):
        if k in [2,3,4] and 13<=j<18:continue
        m=(j+1)%32
        G.face([L[j],R[j],R[m],L[m]])
    palmrings.append(R)
# Connect four continuous web saddles at palm's distal margin.
web={}
for j in [4,8,12]:
    A=at(R[j]);B=at(R[32-j])
    web[j]=G.point(hp((A+B)*.5+V((0,0,1.25))),skincol(.55),combine([(hand,.48),(webweights(j),.52)]))
def fingerroot(i):
    a=i*4
    seq=[R[q] for q in range(a,a+5)]
    if a+4!=16:seq.append(web[a+4])
    seq+=[R[(32-q)%32] for q in range(a+4,a-1,-1) if q not in (0,16)]
    if a!=0:seq.append(web[a])
    return seq
def thumbroot():
    return palmrings[1][13:19]+[palmrings[i][18] for i in (2,3)]+palmrings[4][13:19][::-1]+[palmrings[i][13] for i in (3,2)]
def fingerW(i,f,l1,l2):
    a,b,c=[digitname(i,j) for j in range(3)]
    return weigh([(-4,hand),(5,a),(l1-5.15,a),(l1+5.15,b),(l1+l2-3.8,b),(l1+l2+3.8,c)],f)
def digitskin(i):
    pts=digitjoints[i]
    thumb=i==4
    l1,l2,l3=[(b-a).length for a,b in zip(pts,pts[1:])]
    r=4.5 if thumb else fingerdefs[i][-1]
    L=l1+l2+l3
    def interp(f):
        s=0
        for a,b in zip(pts,pts[1:]):
            d=(a-b).length
            if f<=s+d+.001:return a.lerp(b,(f-s)/d)
            s+=d
        return pts[-1]
    def frame(f):
        D=(interp(min(L,f+1.8))-interp(max(0,f-1.8))).normalized()
        A=V((D.z,0,-D.x)).normalized();B=D.cross(A)
        return A,B,D
    prev=thumbroot() if thumb else fingerroot(i)
    root=prev
    count=len(prev)
    phi=pi*(.5-5/count) if thumb else (-pi/2 if i==0 else -pi/2+2*pi/count)
    # thumb starts on radial boundary of the palm
    rr=[(10.15,1.01)] if thumb else [(5.6,1.03)]
    rr+=[(l1-4,.94),(l1-1.95,.982),(l1,1.0),(l1+2.35,.961),(l1+4,.896),(l1+l2-3.1,.862),(l1+l2,.89),(l1+l2+2.2,.866),(L-4.6,.834),(L-2.6,.793),(L-1.35,.67),(L-.54,.46),(L,.18)]
    for idx,(f,fac) in enumerate(rr):
        A,B,D=frame(f)
        R=[];center=interp(f)
        w=fingerW(i,f,l1,l2)
        if thumb and idx==0:w=blend(hand,digitname(4,0),.66)
        for j in range(count):
            t=2*pi*j/count+phi;Q=r*fac
            p=center+A*(Q*sin(t))-B*(Q*(1.095-.06*sstep((f-l1)/l2))*cos(t))
            if thumb and idx<3:
                q=[.49,.27,.085][idx]
                p=p.lerp(at(root[j]),q)
                p.x+=max(0.,(16-p.x)*.45)*sstep((p.z-14)/6)
                p.y-=max(0.,(16-p.x)*.3)*sstep((p.z-13)/6)
            crease=(.115 if cos(t)>.1 else .035)
            tint=.10+.13*(f/L)+crease*(exp(-((f-l1)/1.7)**2)+exp(-((f-l1-l2)/1.5)**2))+.14*sstep((f-L+4)/4)
            R.append(G.point(hp(p),skincol(tint,.99+.03*sin(t)),w))
        bridge(prev,R);prev=R
    cap(prev,True)
    # convex nail plate and ivory free edge
    base=l1+l2+.9
    nailrows=[]
    for q,sz in [(0,.35),(.1,.57),(.27,.61),(.69,.59),(.85,.55),(.97,.4)]:
        f=base+(l3-2.25)*q
        A,B,D=frame(f);center=interp(f)
        normal=.5*B+.866*A if thumb else B
        cross=.5*A-.866*B if thumb else A
        h=findrow(rr,f)[1]*r*1.03+.116-(.27 if q==0 or q>.95 else 0)
        nailrows.append([hp(center+normal*(h*sqrt(1-(sz*x)**2)-.268*abs(x)**4)+cross*(r*sz*x)) for x in (-1,-.56,0,.56,1)])
    sheet(nailrows,lambda u,t,p:mix('f5a895','ffdfcf',.82 if u>.9 else .38+.18*cos((t-.5)*pi)),digitname(i,2),True)
for i in range(5):digitskin(i)
# unobtrusive palm creases, draped onto the skin
def crease(coords):
    pts=[]
    for j,k,r in coords:
        u=int(j);v=int(k);f=j-u;g=k-v
        def q(n):
            ids=palmrings[n]
            return at(ids[u]).lerp(at(ids[u+1]),f)
        loc=q(v).lerp(q(v+1),g);loc.y-=.046
        pts.append((*hp(loc),r))
    def ww(p):
        q=handxyz(p);x,y,z=q
        if z>22:return blend(hand,'Middle.01.L',.056)
        return blend(hand,'Thumb.01.L',.31*sstep((x-4)/5))
    tube(pts,'cf826b',ww,4,1,'auto')
crease([(3.,4.7,.03),(5,4.54,.18),(7,4.52,.24),(9,4.68,.17),(11,4.8,.01)])
crease([(5,1.75,.03),(6,2.21,.16),(8,2.89,.28),(9,3.48,.26),(10,4.16,.04)])
crease([(3.7,3.41,.03),(5,3.4,.13),(7,3.64,.19),(8,4.,.08)])
mirror(a)
