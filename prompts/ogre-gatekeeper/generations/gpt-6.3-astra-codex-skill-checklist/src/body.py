M.cat='trunk'
# height below the crown in sheet coordinates, half breadth, anterior & posterior depths
trunk=np.array([
(29,12,7,31),(33,45,-16,63),(42,79,-31,85),(56,108,-49,99),(73,127,-59,108),
(94,141,-63,115),(116,149,-66,118),(137,150,-68,119),(159,147,-70,119),
(181,139,-72,117),(201,134,-72,111),(218,129,-72,107),(229,128,-76,105),
(241,128,-85,106),(255,132,-98,109),(273,138,-111,115),(292,140,-120,120),
(308,137,-124,121),(322,130,-122,120),(337,124,-114,118),(353,126,-103,119),
(369,124,-96,116),(379,123,-90,112),(389,121,-87,107),(397,120,-83,102),(414,118,-78,94)],float)
def torso(h,t):
    r,f,b=(np.interp(h,trunk[:,0],col) for col in trunk.T[1:])
    x=r*sin(t);a=abs(x);y=(b+f)/2-(b-f)/2*cos(t);fr=max(cos(t),0);bk=max(-cos(t),0)
    y-=fr*(14*g(a,71,40)*g(h,165,58)+25*g(a,76,47)*g(h,196+.14*(a-70),21))
    y+=fr*(9*g(a,86,45)*g(h,218+.08*(a-70),8)+5*g(a,0,12)*g(h,183,39))
    y+=fr*(3.5*g(a,0,10)*g(h,323,5.3)+1.5*g(a,0,17)*g(h,315,31))
    y+=bk*(10*g(a,54,27)*g(h,96,62)-9*g(a,0,10)*g(h,106,97)+7*g(a,84,32)*g(h,172,29))
    y-=bk*(5*g(a,92,35)*g(h,230-.65*(a-74),10)+2*g(a,0,13)*g(h,262,83))
    h+=sin(t)**2*(4*g(h,133,55)-17*g(h,415,20))
    return A([x,y,h])
T=A([[torso(h,t) for t in tau*seq(48)] for h in trunk[:,0]])
# define the neck and deltoid openings
add(T,'skin','trunk',cut=[(1,9,-5,5),(3,11,8,16),(3,11,-16,-8)])
add([np.tile(ringmid(T[0]),(49,1)),T[0]],'skin','trunk')
neckring=hole(T,1,9,-5,5)
def surf_y(x,h,front=True):
    r=np.interp(h,trunk[:,0],trunk[:,1]);a=np.arcsin(np.clip(x/r,-.99,.99))
    return torso(h,a if front else pi-a)[1]
def midloop(P0,P1,n):return mix(A(P0),A(P1),seq(n)[:,None])
def digits(row,spans,mid,n=2):
    # split dorsal and palmar margins with shared interdigital web
    f,b=row;out=[]
    bridges=[midloop(f[k],b[k],n) for k in spans]
    for i,(a,b0) in enumerate(zip(spans,spans[1:])):
        out.append(np.vstack([f[a:b0],bridges[i][:-1] if False else bridges[i+1][:-1],b[a+1:b0+1][::-1],bridges[i][::-1]]))
    return out
def nail(p,axis,width,rad,l,tag):
    x,z=unit(A(axis[0])),unit(A(axis[1]));y=unit(np.cross(z,x))
    if y@axis[2]<0:y=-y
    def layer(off):
        G=[]
        for t,w in [(-1,.63),(-.77,.95),(-.25,1),(.62,.89),(.91,.73)]:
            G.append([p+l*t*z+width*w*s*x+(off+rad*(.04-.23*s*s-.16*t*t))*y for s in np.linspace(-1,1,5)])
        return A(G)
    surface(layer(.63),layer(-1.84),'nail',tag,d=1.2)
def surface(outer,inner,mat,tag,d=1,rim=None,**kw):
    group=len(M.groups);add(outer,mat,tag,group=group,d=d,**kw);add(inner,rim or mat,tag,group=group,d=d*.45,**kw)
    def edge(P):return np.vstack([P[0,:-1],P[:-1,-1],P[-1,:0:-1],P[:0:-1,0],P[0,0]])
    add([edge(outer),edge(inner)],rim or mat,tag,d=d*.55,group=group,**kw)
def side(s):return '.L' if s>0 else '.R'
def xyz(s,x,y,h):return A([s*x,y,h])
# radius measured perpendicular to upper arm / forearm 
armspec=A([
(133,17,108,63,65,-1.24),(149,17,115,65,72,-1.04),(154,18,123,68,78,-.79),
(157,20,134,65,76,-.60),(163,23,150,60,70,-.48),(172,28,171,55,66,-.49),
(183,32,192,54,65,-.5),(191,37,211,51,61,-.53),(199,42,226,46,54,-.52),
(205,44,237,44,50,-.5),(212,42,248,48,52,-.47),(217,40,260,51,55,-.45),
(223,36,275,50,54,-.41),(230,31,291,46,50,-.36),(237,24,308,42,45,-.34),
(242,16,325,39,42,-.32),(246,7,342,36,39,-.26),(248,0,353,35,37,-.22),
(249,-6,365,35,35,-.14),(249,-9,374,37,34,-.08)])
def armring(s,spec,t,extra=0):
    x,y,h,r,w,ang=spec
    c,sn=cos(t),sin(t)
    delt=g(h,133,26)*g(sn,.81,.54)*(4 if s==1 else 8.5)
    bicep=g(h,201,32)*g(sn,-.33,.55)*max(0,c)*19
    tricep=g(h,177,46)*max(0,-c)*8.6
    elbow=g(h,236,14)*g(sn,.03,.42)*12*max(0,-c)
    tendon=g(h,270,28)*g(sn,.43,.35)*3
    R=sn*(r+extra+delt+tendon);Y=-c*(w+extra+bicep+tricep+elbow)
    X=x+R*cos(ang);Z=h+R*sin(ang)+Y*.13*g(h,340,54)
    X-=max(0,sn*.73+.27)*((40 if s>0 else 22)*g(h,139,62)+6*g(h,201,28))
    Z+=8*max(0,sn)*g(h,117,43)
    y+=4*g(h,122,32)
    X-=7.6*g(h,210,33)*g(sn,-.71,.35)*max(0,c)
    X+=3*g(h,131,27)*g(sn,.8,.34) if s<0 else 0
    Y*=1-(.18 if s>0 else .07)*g(h,135,46)
    return xyz(s,X,y+Y,Z)
def arms(s):
    M.cat='arms';nm='arm'+side(s)
    boundary=hole(T,3,11,8,16) if s==1 else hole(T,3,11,-16,-8)[::-1]
    # top front, top, rear, bottom, front, top front. 
    boundary=roll(boundary,-4)
    rings=[A([armring(s,spec,t) for t in tau*seq(32)]) for spec in armspec]
    for i in range(4):
        a=[.36,.63,.88,.96][i];R=rings[i]
        R[:,0]=mix(boundary[:,0],R[:,0],a)
        R[:,1]=mix(boundary[:,1],R[:,1],a)
        R[:,2]=mix(boundary[:,2],R[:,2],a)
    add([boundary]+rings,'skin',nm)
    M.relaxat([boundary]+rings[:4],.54,4)
    # broad hand, rotated so thumb rolls toward the body
    M.cat='hands'
    tag='hand'+side(s)
    u=xyz(s,.89,.456,0);v=xyz(s,.456,-.89,0);z=xyz(s,0,0,1)
    def p(x,y,h):return xyz(s,252,-18,h)+u*x+v*y
    H=[roll(rings[-1],-6)]
    for i,(h,dx,w,b,c) in enumerate([(382,-1,40,32,0),(391,-1,45,31,3),(404,0,47,29,4),(418,0,47,25,6),(428,1,46,21,8),(436,1,45,16.4,9)]):
        R=[]
        for j in range(33):
            a=tau*(j-6)/32
            # rectangle with rounded corners
            X,Y=sin(a),cos(a)
            ramp=min(1,i*.32+.34)
            xf=np.interp(j,[0,3,9,15,17,20,25,30,32],[-1,-1,0,1,1,.63,-.2,-1,-1])
            xf=np.interp(j,[0,1,15,17,31,32],[-1,-1,1,1,-1,-1])
            yf=np.interp(j,[0,1,3,13,15,17,19,29,31,32],[0,.73,1,1,.73,-.73,-1,-1,-.73,0])
            X=mix(X,xf,ramp);Y=mix(Y,yf,ramp)
            bump=g(X,-.62,.4)*max(-Y,0)*6
            R.append(p(X*w+dx,c+b*Y-bump,h-(5*X**2+2.5*X)*ramp))
        H.append(A(R))
    H=A(H)
    for i in range(1,len(H)):
        for j in range(33):
            # raised knuckles and tendons across the broad dorsum
            ridge=sum(g(j,c,.94) for c in [3,7,10.5,13.5])
            H[i,j]+=v*(5.1*ridge-1.4)*g(i,4.66,1.68)*smooth((16-j)/1.1)*smooth(j/1.1)
            if i in [2,3,4]:
                H[i,j]+=v*max(0,cos(tau*(j-8)/32))*g(j,8,3.75)*2.3
    H[-1,16]=(H[-1,15]+H[-1,17])*.5;H[-1,0]=H[-1,-1]=(H[-1,1]+H[-1,-2])*0.5;add(H,'skin',tag,cut=[(1,5,-2,2)],d=1.1)
    M.relaxat(H[:4],.48,3)
    wrist=hole(H,1,5,-2,2)
    thumb0=p(-35,-3,403)
    starts=[p(-31,9,434),p(-7,10,436),p(17,10,434),p(37,9,429),thumb0]
    ends=[p(-54,19,490),p(-13,18,506),p(21,15,505),p(56,8,482),p(-78,-3,433)]
    fingers=digits((H[-1,1:16],H[-1,31:16:-1]),[0,4,8,11,14],None,2)
    for j,R in enumerate(fingers+[wrist]):
        B=len(R)-1;start=starts[j];end=ends[j]
        r=[12.3,12.75,11.4,10.15,15.1][j]
        along=unit(end-start)
        across=unit(np.cross(along,v)*s);dorsal=unit(np.cross(across,along)*s)
        if j==4:dorsal=unit(dorsal*.75+across*.66);across=unit(np.cross(along,dorsal)*s)
        # orient matching loop by best web fit
        base=circle(start,across*r,-dorsal*r,B)
        R=min([roll(Q,k) for Q in (R,R[::-1]) for k in range(B)],key=lambda a:np.sum((base-a)**2))
        ft='digit'+str(j)+side(s)
        P=[R];joints=[]
        for t,b in [(.10,1.04),(.23,.97),(.33,1),(.41,1.03),(.49,.94),(.60,.89),(.69,.92),(.76,.86),(.86,.83),(.94,.756),(.985,.47),(1,0)]:
            center=mix(start,end,t)+dorsal*(sin(pi*t)*(5 if j!=4 else 1))
            P.append(circle(center,across*r*b,-dorsal*r*b*1.04,B))
        add(P,'skin',ft,d=1.15)
        M.relaxat([R,P[1]],.45,2)
        nail(mix(start,end,.834)+dorsal*(r*.88+(2.38 if j!=4 else .8)),(across,along-.22*dorsal,dorsal),r*.57,r,7.4 if j!=4 else 6.8,ft)
        fingerPoints[ft]=(start,end)
fingerPoints={}
for s in [-1,1]:arms(s)

M.cat='legs'
legspec=np.array([
(403,76,10,55,73),(423,83,10,61,76),(448,90,6,64,74),(470,98,3,59,67),(489,103,-1,54,62),
(505,107,-4,51,58),(520,110,-6,51,55),(533,111,-4,50,53),(544,112,0,47,51),(554,114,5,49,53),
(569,115,11,50,53),(584,117,15,47,50),(601,119,17,39,45),(612,120,17,36,43),(622,121,16,36,43),
(631,121,15,37,44),(641,122,13,39,45),(652,122,12,40,48),(665,123,13,41,50),(678,124,15,43,49),
(688,125,16,41,45),(695,125,15,36,38),(698,125,15,26,28)],float)
def legpt(s,h,t,extra=0):
    a,b,r,w=(np.interp(h,legspec[:,0],q) for q in legspec.T[1:])
    sn,cs=sin(t),cos(t)
    muscle=gauss((h-576)/29)*(3*cs*-1+2*sn)
    shin=4*gauss((h-575)/42)*gauss((sn+.16)/.28)*max(cs,0)
    knee=6*gauss((h-518)/25)*gauss(sn/.63)*max(cs,0)
    ankle=3.1*gauss((h-633)/10)*gauss(cs/.36)
    return xyz(s,a+(r+extra+muscle+ankle)*sn,b-(w+extra+muscle+shin+knee)*cs,h)
def legs(s):
    M.cat='legs'
    tag='leg'+side(s)
    R=T[-1,:25] if s==1 else T[-1,::-1][:25]
    R=roll(np.vstack([R,midloop(R[-1],R[0],4)[1:]+np.array([[0,0,13],[0,0,17],[0,0,13],[0,0,0]])]),-1)
    # reshape crotch so split flows around thighs
    K=[R]+[A([legpt(s,h,a) for a in tau*seq(28)]) for h,*_ in legspec[1:]]
    # roll each leg around from the outermost point
    K[0]=roll(R,6)
    for i in (1,2):K[i]=mix(K[0],K[i],.82 if i==1 else .96)
    K=A(K);add(K,'skin',tag,cut=[(15,21,-6,6)])
    M.relaxat(K[:3],.48,3)
    add([K[-1],np.tile(ringmid(K[-1]),(29,1))],'skin',tag)
    M.cat='feet';tag='foot'+side(s)
    ankle=hole(K,15,21,-6,6);L=[ankle]
    for i,(y,w,u,h) in enumerate([(-33,43,123,634),(-47,49,123,642),(-61,55,125,648),(-75,57,127,652),(-87,56,129,657)]):
        def row(t,hh,b):
            return A([xyz(s,u+w*k,y+k*7,hh+(k**2)*b) for k in np.linspace(-1,1,13)])
        upper=row(y,h,9);bottom=row(y,698,-3)
        R=np.vstack([upper[:-1],midloop(upper[-1],bottom[-1],6)[:-1],bottom[:0:-1],midloop(bottom[0],upper[0],6)])
        for j in range(1,6 if i<4 else 1):R[12+j,0]+=s*3*sin(j*pi/6);R[-j-1,0]-=s*3*sin(j*pi/6)
        L.append(R)
    add(L,'skin',tag)
    M.relaxat(L[:3],.52,3)
    toes=digits((L[-1][:13],L[-1][30:17:-1]),[0,4,7,10,12],None,6)
    for j,base in enumerate(toes):
        ft='toe'+str(j)+side(s)
        n=len(base)-1
        w=[19.6,15.6,13.1,11][j];x=[91,126,154,177][j];end=[-117,-117,-110,-102][j]
        # each toe inset at the web
        start=ringmid(base)
        last=xyz(s,x,end,698-w*.92)
        Z=[base];offs=[4,3,3,2][j]
        for t,k in [(.18,.98),(.4,1),(.58,1),(.76,.96),(.91,.85),(.984,.54),(1,0)]:
            center=mix(start,last,t)
            radius=w*(1.0 if j==0 else 1.1)
            center[2]=698-radius*.78
            R=circle(center,xyz(s,w*k,0,0),[0,0,radius*k*1.19],n)
            R=roll(R,-offs//2);R[:,2]=np.minimum(R[:,2],698)
            if t==.18:R=mix(base,R,.67)
            Z.append(R)
        add(Z,'skin',ft,d=1.08)
        M.relaxat([base,Z[1]],.53,3)
        loc=mix(start,last,.78);loc[2]=698-radius*1.69;loc[1]=end+(.155 if j!=3 else .148)*(start[1]-end)
        nail(loc,([s,0,0],[0,-1,.71],[0,-.71,-1]),w*.65,w,w*.51,ft)
        toePoints[ft]=(start,last)
toePoints={}
for s in [-1,1]:legs(s)

