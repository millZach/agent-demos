# Sections laid out along the spine, then following the curve of the tail.
# x y z width height
back=[
(0,-1.44,1.24,0,0),
(0,-1.28,1.21,.64,.53),
(0,-1.12,1.16,.77,.62),
(0,-.96,1.12,.806,.685),
(0,-.76,1.084,.834,.730),
(0,-.56,1.052,.866,.754),
(0,-.36,1.03,.913,.774),
(0,-.16,1.02,.972,.79),
(0,.060,1.015,1.035,.803),
(0,.28,1.013,1.077,.805),
(0,.49,1.012,1.099,.801),
(0,.75,1.009,1.094,.789),
(0,1.01,1,1.06,.756),
(0,1.27,.979,.99,.709),
(0,1.53,.933,.85,.64),
(0,1.735,.86,.706,.568),
(0,1.93,.78,.583,.488),
(.015,2.105,.704,.525,.45),
(.055,2.29,.642,.553,.479),
(.125,2.49,.604,.606,.516),
(.228,2.71,.59,.65,.544),
(.373,2.94,.602,.663,.55),
(.546,3.16,.631,.635,.519),
(.76,3.36,.679,.57,.468),
(1.004,3.52,.75,.487,.409),
(1.262,3.635,.843,.397,.352),
(1.52,3.691,.95,.314,.294),
(1.744,3.686,1.065,.239,.237),
(1.923,3.63,1.186,.175,.182),
(2.054,3.535,1.31,.118,.135),
(2.131,3.448,1.407,.076,.094),
(2.166,3.391,1.467,.042,.054),
(2.183,3.35,1.51,0,0)]
back=[(x,y,z+.185*smooth((i-15)/5)-.073*smooth((i-24)/8),r,h) for i,(x,y,z,r,h) in enumerate(back)]
centers=[V(a[:3]) for a in back]
tailp=[14,17,19,21,23,25,27,29,32]
def tw(i):
    for j,k in enumerate(tailp[:-1]):
        if i<=k:
            return weights(('Pelvis' if j==0 else 'Tail.%02d'%j), 'Tail.%02d'%(j+1),.5 if i==k else .11)
        if i==k+1:
            return weights(('Pelvis' if j==0 else 'Tail.%02d'%j), 'Tail.%02d'%(j+1),.90)
    return 'Tail.08'
def bw(i):
    if i<7:return weights("Chest","Spine",smooth((i-4)/5))
    if i<10:return mixw(weights('Chest','Spine',smooth((i-4)/5)), 'Pelvis',smooth((i-8)/4))
    if i<=13:return weights('Spine','Pelvis',smooth((i-8)/4))
    return tw(i)
def bodybasis(i):
    c=centers[i]
    f=norm(centers[min(i+1,len(back)-1)]-centers[max(i-1,0)]) if i>=17 else Y
    f=norm((f.x,f.y,f.z*smooth((i-20)/9)))
    a=norm(f.cross(Z))
    return a,a.cross(f),f
rib=[]
for i,(x,y,z,w,h) in enumerate(back):
    a,b,f=bodybasis(i)
    rr=[skin.vert(centers[i]+a*(w*sin(2*pi*k/32))-b*(h*cos(2*pi*k/32)),bw(i)) for k in range(32)] if w else [skin.vert(centers[i],bw(i))]*32
    rib.append(rr)
    if i:
        cut=list(range(5,11))+list(range(21,27)) if 3<i<=7 or 10<i<=14 else []
        skin.bridge(rib[i-1],rr,'coat',(i-1)/32,i/32,cut)
legs={}
limbrings={}
def limb(s,hind):
    suffix='.L' if s==1 else '.R'
    name='hind' if hind else 'fore'
    root=10 if hind else 3
    names=[a+suffix for a in (['Thigh','Shin','Hindfoot','Hindtoes'] if hind else ['UpperArm','Forearm','Forefoot','Foretoes'])]
    a,b,d,e=names
    def side(x,y,z):return V((x*s,y,z))
    if hind:
        p,k,j,t=side(.799,1.06,1.02),side(1.355,.571,.698),side(1.45,1.391,.219),side(1.74,1.203,.118)
    else:
        p,k,j,t=side(.664,-.56,1.116),side(1.224,-.201,.657),side(1.32,-1.036,.217),side(1.48,-1.335,.119)
    forward=norm((t.x-j.x,t.y-j.y,0))
    across=V((-forward.y*s,forward.x*s,0))
    legs[(s,hind)]=(names,[p,k,j,t,t+forward*.3])
    # boundary winds around the shoulder and hip openings; index 0 points back
    inds=[(root+4,8),(root+4,9),(root+4,10),(root+4,11),(root+3,11),(root+2,11),(root+1,11),(root,11),(root,10),(root,9),(root,8),(root,7),(root,6),(root,5),(root+1,5),(root+2,5),(root+3,5),(root+4,5),(root+4,6),(root+4,7)]
    seam=[rib[i][u*s%32] for i,u in inds]
    for idx in seam:
        skin.w[idx]=mixw(skin.w[idx],a,.21)
    rings=[seam];vs=[0]
    def ring(c,n,A,B,wt,v,turn=None):
        n=norm(n)
        if turn is None:
            y=norm(n.cross(side(s,0,0))) if False else norm(Y-Y.dot(n)*n)
            z=s*n.cross(y)
        else:y,z=turn
        rings.append(skin.ring(c,y*A,z*B,20,wt))
        vs.append(v)
    # Interpolate a local orthonormal section from upper limb to palm
    def section(c,n,A,B,wt,v,mix=0):
        n=norm(n)
        y1=norm(Y-Y.dot(n)*n)
        y2=norm(across-n*across.dot(n))
        y=norm(y1.lerp(y2,mix))
        z=s*n.cross(y)
        ring(c,n,A,B,wt,v,(y,z))
    if hind:
        section(side(1.079,.91,.936),side(.975,-.226,-.164),.423,.404,mixw('Pelvis',a,.65),.09)
        section(side(1.216,.77,.88),side(.816,-.422,-.39),.411,.401,a,.19)
        section(side(1.30,.636,.807),side(.556,-.432,-.776),.387,.39,weights(a,b,.09),.28)
        section(k,side(.29,.04,-1),.337,.357,weights(a,b,.36),.36)
        section(side(1.385,.648,.545),side(.20,.56,-.89),.295,.314,weights(a,b,.68),.45)
        section(side(1.409,.823,.419),side(.112,.806,-.55),.263,.282,weights(a,b,.95),.54)
        section(side(1.43,1.046,.341),side(.094,.84,-.46),.22,.244,b,.625)
        section(side(1.437,1.226,.296),side(.13,.76,-.565),.183,.189,weights(b,d,.07),.70)
        section(j,side(.49,.19,-.91),.154,.158,weights(b,d,.44),.78)
        section(side(1.555,1.383,.164),side(.73,-.479,-.471),.169,.113,weights(b,d,.84),.86,.28)
    else:
        section(side(.897,-.482,1.047),side(.89,.285,-.362),.339,.333,mixw('Chest',a,.69),.095)
        section(side(1.056,-.345,.928),side(.72,.425,-.561),.301,.298,a,.20)
        section(side(1.164,-.251,.797),side(.51,.325,-.764),.269,.27,weights(a,b,.13),.285)
        section(k,side(.318,-.16,-.958),.249,.246,weights(a,b,.44),.38)
        section(side(1.256,-.304,.516),side(.157,-.706,-.707),.234,.245,weights(a,b,.77),.475)
        section(side(1.28,-.478,.421),side(.084,-.863,-.503),.236,.254,b,.57)
        section(side(1.302,-.682,.341),side(.088,-.9,-.44),.212,.227,b,.645)
        section(side(1.313,-.861,.277),side(.113,-.91,-.38),.170,.184,weights(b,d,.1),.718)
        section(j,side(.296,-.879,-.44),.14,.153,weights(b,d,.46),.792,.25)
        section(side(1.376,-1.166,.148),side(.33,-.89,-.328),.159,.121,weights(b,d,.9),.855,.64)
    # hand orientation tracks the last forearm loop
    end=rings[-1]
    aa=norm(skin.pts[end[0]]-skin.pts[end[10]])
    bb=norm(skin.pts[end[5]]-skin.pts[end[15]])
    # choose rotation about long axis minimizing torsion
    def handsection(c,r,h,weight,v):
        nonlocal aa,bb
        dr=s*forward.cross(across)
        phase=atan2(aa.dot(dr)-bb.dot(across),aa.dot(across)+bb.dot(dr))
        rr=[]
        for i in range(20):
            angle=2*pi*i/20+phase
            rr.append(skin.vert(c+across*(cos(angle)*r)+dr*(sin(angle)*h),weight))
        rings.append(rr);vs.append(v)
    handsection(t-forward*.068,.226,.110,d,.905)
    handsection(t+forward*.055,.237,.101,weights(d,e,.1),.945)
    handsection(t+forward*.147,.177,.073,weights(d,e,.44),.978)
    rings.append([skin.vert(t+forward*.19,weights(d,e,.6))]*20);vs.append(1)
    skin.loft(rings,name,vs)
    limbrings[(s,hind)]=rings
    for _ in range(3):
        moves={}
        for ii in range(1,len(rings)-1):
            r=rings[ii]
            strength=(.29 if ii<=2 else .17 if ii<7 else .36 if ii<=10 else .13) if hind else (.26 if ii<=2 else .119)
            for jj,idv in enumerate(r):
                neighbors=[rings[ii-1][jj],rings[ii+1][jj],r[(jj-1)%20],r[(jj+1)%20]]
                mean=sum((skin.pts[q] for q in neighbors),V())/4
                moves[idv]=skin.pts[idv].lerp(mean,strength)
        for idv,co in moves.items():skin.pts[idv]=co
    # toes taper to a narrow neck, broad adhesive disc and flat underside
    for q,(ang,ln) in enumerate(zip([-71,-35,0,35,71],[.438,.552,.61,.572,.457])):
        theta=radians(ang)
        f=cos(theta)*forward+sin(theta)*across
        g=-sin(theta)*forward+cos(theta)*across
        cen=t+across*((q-2)*.032)-forward*.018
        ln*=1.06 if hind else 1
        rr=[]
        for v,r,h,z,wt in [(0,0,0,.112,0),(.17,.079,.068,.105,.035),(.40,.064,.057,.082,.44),(.595,.052,.048,.060,.91),(.72,.091,.051,.052,1),(.83,.105,.047,.047,1),(.94,.083,.040,.044,1),(1,0,0,.043,1)]:
            c=cen+ln*v*f
            c.z=z
            rr.append(skin.ring(c,g*r,Z*h,10,weights(d,e,wt),pi/10) if r else [skin.vert(c,weights(d,e,wt))]*10)
        skin.loft(rr,'finger',[0,.17,.4,.595,.72,.83,.94,1])
for s in [-1,1]: 
    limb(s,False)
    limb(s,True)
# Blend the perimeter of the leg openings into their sockets
from collections import defaultdict
nbr=defaultdict(set)
for face in skin.fs:
    for a,b in zip(face,face[1:]+face[:1]):
        nbr[a].add(b);nbr[b].add(a)
blendverts=[]
for k in (3,10):
    for i in range(k,k+5):
        for j in range(5,12):
            if i in (k,k+4) or j in (5,11):
                for s in [-1,1]:blendverts.append(rib[i][s*j%32])
for fac in [.58,.46,.28]:
    changes={}
    for a in blendverts:
        avg=sum((skin.pts[b] for b in sorted(nbr[a])),V())/len(nbr[a])
        changes[a]=skin.pts[a].lerp(avg,fac)
    for a,co in changes.items():skin.pts[a]=co
exec(open('work/shape.py').read())
# Head. The lip loops fold back inside the smile before turning out again.
hc=-1.379
K=48
face=[]
def cheek(theta):
    st=sin(theta);ct=cos(theta)
    return st*(1+.099*ct*ct),-ct*(1+.17*st*st)
def headring(rx,ry,zz,dy=0,curve=0,wt=0):
    if not rx:return [skin.vert((0,hc+dy,zz),weights('Head','Jaw',wt))]*K
    rr=[]
    for k in range(K):
        theta=2*pi*(k-K//2)/K
        x,y=cheek(theta)
        v=sin(theta)**4
        z=zz+v*curve
        c=V((x*rx,hc+dy+ry*y,z))
        rr.append(skin.vert(c,weights('Head','Jaw',wt*smooth((-y+.16)/.70))))
    return rr
face.extend([headring(0,0,.59,.002,0,1),headring(.465,.451,.607,-.012,.026,1),
headring(.831,.754,.667,-.023,.103,1),headring(1.05,.948,.744,-.024,.185,1),
headring(1.172,1.046,.841,-.023,.216,1)])
# lower lip, inner mouth, upper lip
lip=[];mouthspan=10
for row,(rad,cz,sz,wt) in enumerate([
(-.047,-.051,-.06,1.),(-.009,-.024,-.033,1.),(.006,.006,0.,1.),
(-.023,.029,.013,.98),(-.08,.023,.011,.96),(-.279,.049,.011,.89),
(-.322,.118,.011,.5),(-.275,.202,.017,.11),(-.086,.218,.023,.023),
(-.023,.223,.021,.005),(.012,.25,.034,0),(.026,.293,.055,0)]):
    rr=[]
    for k in range(K):
        theta=2*pi*(k-24)/K
        edge=abs(k-24)
        x,y=cheek(theta)
        rise=smooth((edge-1)/9)
        if edge<10:
            fade=1-(edge/10)**2.9
            z0=.937+.029*sin(theta)**2+.335*rise**1.76
            z=z0+cz*fade+sz*(1-fade)
            pr=rad*fade-.012*rise-.037*rise**4
            c=(x*(1.249+pr),hc-.036+y*(1.091+pr),z)
            w=wt*(1-.79*rise**2)
        elif row in (0,11):
            z0=1.311-.141*smooth((edge-10)/5)
            z=z0+sz*(.154+1.82*smooth((edge-10)/3))
            pr=-.014+(.051 if row==11 else -.023)*smooth((edge-10)/3)-.038*(1-smooth((edge-10)/1.6))
            c=(x*(1.249+pr),hc-.036+y*(1.091+pr),z)
            w=wt*.135*clamp((12-edge)/2)
        else:
            rr.append(None);continue
        rr.append(skin.vert(c,weights('Head','Jaw',w)))
    lip.append(rr)
# Close each end into a single commissure, to taper the dark corners
for j in range(1,11):
    for k in [14,34]:
        lip[j][k]=lip[0 if j<6 else 11][k]
face.append(lip[0])
skin.loft(face,'chin',[0,.22,.46,.68,.86,.93])
for i,(lo,hi) in enumerate(zip(lip,lip[1:])):
    m='throat' if 3<=i<=9 else ('chin' if i<3 else 'face')
    v0,v1=[((i-3)/7.,(i-2)/7.),(.93+.023*i,.93+.023*(i+1)),(0,.04)][0 if m=='throat' else (1 if m=='chin' else 2)]
    skin.bridge(lo,hi,m,v0,v1,skip=set(range(14))|set(range(34,K)))
skin.bridge(lip[0],lip[-1],'face',0,.04,skip=range(14,34))
head=[lip[-1],
    headring(1.306,1.155,1.352,-.038,.072),
    headring(1.326,1.159,1.463,-.022,.047),
    headring(1.305,1.119,1.577,-.004,.029),
    headring(1.247,1.025,1.713,.018,.022),
    headring(1.150,.934,1.856,.033,.005),
    headring(1.013,.812,1.993,.067,-.007),
    headring(.848,.666,2.09,.061,-.011),
    headring(.623,.504,2.15,.052,-.007),
    headring(.332,.287,2.186,.039,-.004),
    headring(0,0,2.20,.036)]
skin.loft(head,'face',[.04,.106,.169,.233,.32,.42,.519,.611,.722,.86,1])
# Tongue, modelled in the mouth
skin.blob((0,-2.294,1.005),X*.517,Y*.222,Z*.109,weights('Jaw','Head',.075),'tongue',24,9,.86)
eyes={}
for s in [-1,1]:
    suffix='.L' if s>0 else '.R'
    n=norm((s*.474,-.86,.191))
    a,b=axes(n)
    b=-b
    e=V((s*.748,-1.875,1.855))
    eyes[s]=(e,n,a,b)
    # high vaulted sockets
    glance=norm(n+s*.273*a+b*.029)
    ac,bc=axes(glance)
    bc=-bc
    rings=[]
    for v,r,zz in [(-.873,0,.0),(-.78,.32,.067),(-.614,.485,.097),(-.4,.57,.092),(-.203,.607,.068),(-.061,.599,.052),(.039,.56,.039),(.105,.516,.033),(.148,.47,.018),(.16,.446,.017),(.09,0,.01)]:
        c=e+n*v+b*zz
        rings.append(skin.ring(c,a*r,b*r*.98,32,'Head') if r else [skin.vert(c,'Head')]*32)
    skin.loft(rings,'hood')
    # dark waterline
    loops=[]
    for v,r in [(.042,0),(.108,.505),(.157,.52),(.197,.506),(.207,.481),(.16,0)]:
        loops.append(skin.ring(e+n*v,a*r,b*r,32,'Head') if r else [skin.vert(e+n*v,'Head')]*32)
    skin.loft(loops,'rim')
    # globes with polar projection, hiding the UV seam behind the rim
    loops=[]
    for j,ang in enumerate((0,13,25,37,48,58,67,76,91,118,150,180)):
        rad=sin(radians(ang))*.506
        c=e+glance*(cos(radians(ang))*.506)
        bone='Eye'+suffix
        rr=eye.ring(c,ac*rad,bc*rad,32,bone) if j not in [0,11] else [eye.vert(c,bone)]*32
        if j:
            for k in range(32):
                nxt=(k+1)%32
                def irisuv(i,ang):
                    theta=2*pi*i/32
                    rad=min(ang/94.,1)*.49
                    return uv('iris',.5-rad*cos(theta),.5-rad*sin(theta))
                eye.face([old[k],old[nxt],rr[nxt],rr[k]],[irisuv(k,prev),irisuv(nxt,prev),irisuv(nxt,ang),irisuv(k,ang)],'iris')
        old=rr;prev=ang
    # nostril 
    c=V((s*.237,-2.498,1.54))
    nn=norm((s*.176,-.859,.517))
    aa,bb=axes(nn)
    aa=Q(nn,-s*.45)@aa
    bb=aa.cross(nn)
    skin.blob(c,aa*.067,bb*.044,nn*.029,'Head','nostril',12,5)
exec(open('work/details.py').read())
