"""Hairline, swept waves and a three-strand plait."""
from model import *
from scipy.ndimage import gaussian_filter1d
R=np.random.default_rng(1228)
def style():
    def tied(p):
        return cuts([(85,'Head'),(111,'Braid.01'),(144,'Braid.02'),(175,'Braid.03'),(201,'Braid.04')],p[2])
    for i,(h,y,H,Y) in enumerate([(86,644,123,652),(123,652,152,656),(152,656,183,658),(183,658,209,661)]):
        bone('Braid.%02d'%(i+1),(0,y,h),(0,Y,H),'Head' if i==0 else 'Braid.%02d'%i)
    obj('Hair | part and waves')
    # cap, ends dip behind the ears
    G=[]
    for f in [.01,.21,.42,.62,.78,.9,.98,1.,1.03]:
        row=[]
        for i in range(40):
            b=i*tau/40;t=min(b,tau-b)
            end=np.interp(t,[0,.24,.47,.7,.95,1.2,1.4,1.7,1.92,2.3,2.8,pi],[35,32,34,40,50,59,58,56,64,86,98,99])
            u=np.arccos((60-end)/44)*f;d=sin(u)*(1-.14*ramp(.98,1.03,f));row.append((35.9*sin(b)*d,608-(45 if cos(b)>0 else 48)*cos(b)*d,60-44*cos(u)))
        G.append(row)
    grid(G,'roots','Head',True)
    def lock(pts,width,n=14,m=7,squash=.58,guide=None,mat='wave',wisps=1,sg=1,weight='Head',offset=0,rough=1):
        n=n+5 if width>5 else n+4
        pp=a(pts,float)
        C=CubicSpline(np.arange(len(pts)),pp,bc_type='natural')(np.linspace(0,len(pts)-1,n));t=np.linspace(0,1,n)
        C[:,0]*=sg
        if width>2 and guide is None:
            C=gaussian_filter1d(C,.74,axis=0,mode='nearest')
            C[:,0]+=sg*1.32*sin(.72+offset*.36)*np.sin(pi*t)*np.sin(10*t+sg)
            C[:,1]+=1.2*np.sin(t*9+sg+offset)*np.sin(t*pi)
            C[:,2]+=1.02*np.cos(t*17-1.07*sg+offset*1.92)*np.sin(t*pi)
            C[:,0]+=1.24*np.sin(t*11+sg*.73+offset*.6)*(1.-t)**.9
            C[:,2]+=1.46*np.cos(11*t+sg*1.34+offset*.6)*np.sin(t*pi)
            if sg<0:
                C[:,2]-=1.25*np.exp(-((C[:,1]-586)/13)**2)*np.exp(-((C[:,2]-28)/11)**2)
        if width<1.9:
            C=gaussian_filter1d(C,.75,axis=0,mode="nearest")
            C[:,0]+=sg*.87*np.sin(t*11+sg*1.7)*np.sin(pi*t)
            C[:,1]+=1.25*np.sin(t*19+sg*.68)*np.sin(pi*t)
        if sg<0:C+=np.stack((np.sin(t*10+offset)*.68,np.sin(t*12+offset)*.78,np.cos(t*11+offset)*1.02),1)*rough
        if guide is None:guide=unit((C-[0,607,59])*[1,.79,1.05])
        else:guide=np.tile(guide,(n,1))
        T,B,U=frames(C,guide)
        phase=R.random()*5
        # wide with convex crown
        rad=width*np.interp(t,[0,.10,.32,.54,.75,.92,1],[.24,.68,.96,.98,.85,.54,.05])
        if width>5:rad*=1.+.082*np.sin(t*15+offset*2+sg*.64)+.042*np.sin(t*30+offset)
        if width>5:
            C[:,1]+=3.89*np.exp(-((C[:,1]-570)/10)**2)
            C[:,2]+=.72*np.exp(-((C[:,2]-30)/6)**2)
            C[:,0]+=2.51*np.cos(t*12+sg*.87)*ramp(31,16,C[:,2])
            C[:,0]+=sg*1.64*np.sin(12.5*t+offset)*np.sin(t*pi)
        if width<1.8:rad=.55*width*np.interp(t,[0,.17,.54,.85,1],[.4,1,.77,.38,.04])
        ang=np.linspace(-pi,pi,m,endpoint=False)
        G=C[:,None]+rad[:,None,None]*(B[:,None]*np.cos(ang)[None,:,None]*squash+U[:,None]*np.sin(ang)[None,:,None])
        u0=R.uniform(0,.38);v0=R.uniform(0,.25)
        grid(G,mat,weight,True,uv=lambda u,v,p:(u0+u*.56,v0+v*.73))
        for j in range(wisps):
            theta=R.uniform(-1.2,1.2)+.48*np.sin(t*8+phase)
            d=(B*(np.cos(theta)*squash)[:,None]+U*np.sin(theta)[:,None])
            C2=C+d*rad[:,None]+B*((np.sin(pi*t))*(R.uniform(.07,.86)+.62*np.sin(t*14+phase)))[:,None]
            wid=R.uniform(.047,.132)
            ribbon(C2,U,wid,weight)
        if width>7.52:
            # Split edge, a scuff of much finer irregular thread over the large lock.
            rr=np.random.default_rng(int(989+abs(offset*53)+width*23+17*sg))
            for z in (-1,1):
                alpha=rr.uniform(.11,1.02)*z+rr.uniform(.14,.59)*np.sin(t*rr.uniform(7.,14.2)+rr.random()*5)
                d=(B*(np.cos(alpha)*squash)[:,None]+U*np.sin(alpha)[:,None])
                e=(U*np.cos(alpha)[:,None]-B*(np.sin(alpha)*squash)[:,None])
                C2=C+d*rad[:,None]*.96+B*((np.sin(pi*t))**.6*(rr.uniform(.22,.87)+rr.uniform(.27,.61)*np.sin(t*rr.uniform(13.,22.)+phase+z)))[:,None]
                W=e*(rr.uniform(.14,.32)*np.sin(pi*(t*.979+.010))**.77)[:,None]
                u=rr.uniform(.055,.82)
                grid(np.stack([C2-W,C2+W],axis=1),'wave',weight,uv=lambda x,y,p:(u+x*.079,y))
    def ribbon(C,D,width,w):
        t=np.linspace(0,1,len(C));W=D*(width*(.04+np.sin(t*pi)**.48))[:,None]
        v=R.uniform(.04,.83);grid(np.stack((C-W,C+W),axis=1),'wave',w,uv=lambda u,t,p:(v+u*.09,t))
    waves=[
    # from the part over the top
    ([(0,571,34), (2,572,28),(11,581,20),(16,595,19),(11,613,20),(16,627,26),(12,640,35),(7,646,53),(0,649,71)],8.4),
    ([(2,574,30),(9,574,24),(18,581,22),(23,598,26),(21,616,24),(24,632,33),(16,644,45),(10,649,57),(-2,649,76)],8.3),
    ([(0,572,33),(8,569,30),(16,571,30),(22,582,34),(27,594,31),(29,605,35),(29,621,35),(21,638,48),(10,652,60),(1,652,78)],7.8),
    ([(12,571,33),(18,571,34),(23,578,40),(28,586,42),(32,602,39),(32,615,41),(29,628,47),(21,640,59),(11,647,64),(-2,650,82)],7.6),
    ([(20,574,36),(24,578,43),(28,585,49),(32,594,50),(35,606,47),(31,619,49),(27,634,60),(19,642,65),(11,649,68),(-3,651,87)],7.1),
    ([(24,581,45),(27,584,51),(30,592,57),(33,602,56),(31,614,53),(30,623,58),(24,633,72),(13,643,73),(0,651,84)],6.),
    ([(31,609,52),(33,618,58),(31,623,67),(26,631,75),(18,641,79),(9,646,82),(-3,651,91)],6.5),
    ([(27,620,60),(30,622,73),(26,625,81),(19,632,86),(11,641,90),(1,646,97)],6.)
    ]
    for sg in [1,-1]:
        for j,(P,r) in enumerate(waves):lock(P,r,15 if j<6 else 11,6,.62,sg=sg,offset=j*.93,wisps=1 if j<3 else 0)
        lock([(19,576,38),(24,578,44),(23,577,49),(26,582,53),(29,585,61),(28,586,67),(29,588,75),(30,592,81),(30,591,88),(31,587,94)],.93,25,5,.68,sg=sg)
        lock([(24,579,44),(27,582,51),(31,589,59),(30,594,67),(32,595,71),(34,593,78),(32,596,86),(31,601,93),(33,603,99),(35,599,104),(32,596,111)],.63,19,5,.8,sg=sg,wisps=2)
        lock([(30,608,51),(33,617,55),(37,620,62),(38,618,67),(36,615,72),(35,614,82),(32,617,88),(33,617,95),(38,614,100),(36,615,107)],.43,16,4,.84,sg=sg)
        lock([(22,576,39),(25,577,42),(23,577,45),(21,578,47)],.81,8,5,.56,sg=sg)
        lock([(0,575,32),(2,581,25),(6,594,18),(4,607,17),(1,623,21),(6,635,27),(9,644,39),(6,649,50),(0,652,65)],7,15,6,.62,sg=sg,offset=sg*1.8,wisps=1)
        lock([(2,630,25),(7,639,32),(5,649,44),(1,651,55),(4,654,69),(1,654,82)],6.4,10,6,.53,sg=sg,offset=sg*3,wisps=1)
        lock([(1,570,35),(6,569,31),(13,572,29),(18,577,34),(24,584,39),(31,598,36),(34,616,44)],2.7,15,5,.69,sg=sg,wisps=2)
        # Soft overlapping wisps grow from the forehead and temples, changing direction at the part.
        for j,(start,r) in enumerate([
        ([(.22,571.67,35.4),(5,571.6,34.3),(12,573.1,33.6),(17,575,35.4),(22,577,42),(28,586,46),(32,597,44)],3.36),
        ([(10,571,33),(16,573,34.2),(20,575,39),(22,577,44),(26,580,49.7),(29,586,58),(29.4,593,68.5)],1.98),
        ([(24,579,46),(28,583,51),(30,589,58),(32,594,61),(34,600,65),(35,604,63)],1.74)]):
            lock(start,r,13,5,.61,sg=sg,offset=j*2.56,wisps=1)
        # Fine strands sit close enough to catch glints, without outlining the head
        for i in range(3):
            points,r=waves[R.integers(0,8)];C=path(points,18);C[:,0]*=sg;T,B,U=frames(C,unit(C-[0,607,58]))
            t=np.linspace(0,1,len(C));cc=C+B*(((np.sin(t*pi))**.35)*(r*.55+.68+R.uniform(.27,1.08)*np.sin(t*21+i)))[:,None]+U*(2.4*np.cos(t*11+i))[:,None]
            ribbon(cc,U,R.uniform(.031,.055),'Head')
        for k in range(6):
            q=np.linspace(0,1,22)
            c=np.stack((sg*(28.+3*sin(k*1.7)+3.7*np.sin(q*4+k*1.04)+2.11*np.sin(15*q+k)+2.96*q),596+3.6*np.sin(q*13+sg*.98*k)+k*2.3,48.+q*(49+8*cos(k*2.88))),1)
            B=unit(np.cross(np.gradient(c,axis=0),np.tile([.72*sg,-.72,0],(len(c),1))))
            ribbon(c,B,.043+.039*R.random(),'Head')
    # Parting: the small locks lie against the actual surface of the brow before turning out.
    from portrait import fit,head
    from scipy.interpolate import LinearNDInterpolator
    F=head.build(fit(),(0.,568.8,720.),44.6)['skin'][0]
    F[:,2]=784-F[:,2];F=F[(F[:,2]<59)&(F[:,1]<600)]
    forehead=LinearNDInterpolator(F[:,[0,2]],F[:,1])
    for sg in (1,-1):
        for j in range(24):
            x=.3+j*1.01
            z=np.interp(x,[0,4,9,15,19,22,25,26],[36.6,35.3,34.9,36.,38.,42.,47.6,53])
            z+=.51*sin(.84*j+sg*.8)+.38*sin(1.63*j)
            y=float(forehead(sg*x,z).item())
            if not np.isfinite(y):continue
            k=ramp(12,24,x)
            p0=a([sg*x,y,z])
            d0=a([sg*(.65+1.*k+R.normal()*.36),-1.18,-1.86+1.35*k])
            d1=a([sg*(1.4+1.52*k),-2.6,-4.42+4.61*k])
            d2=a([sg*(2.12+3.93*k),-1.88,-7.61+7.57*k])
            C=p0+np.array([[0.,.37,.06],d0,d1,d2])
            C[1:,1]=np.maximum(C[1:,1],568+3.25*k)
            C[-1,1]+=1.12+3.18*k
            D=unit(np.cross(np.gradient(C,axis=0),[sg*.3,-.95,-.1]))
            W=D*a([.052,.74,1.22,.55])[:,None]
            u0=R.uniform(.02,.85)
            grid(np.stack([C-W,C+W],1),'wave','Head',uv=lambda u,v,p:(u0+u*.051,.18+v*.33))
    # In silhouette the short flyaways around the temples run in loose, interrupted arcs.
    rr=np.random.default_rng(953)
    for sg in [1,-1]:
        for j in range(12):
            ix=rr.integers(0,6)
            pts,r=waves[ix]
            c=path(pts,64)
            j0=rr.integers(1,28)
            c=c[j0:j0+26:2].copy();c[:,0]*=sg
            t=np.linspace(0.,1.,len(c));a0=rr.uniform(0,5)
            T,B,U=frames(c,unit(c-[0.,608.,61.]))
            C=c+B*((np.sin(t*pi)**.7)*(r*.61+rr.uniform(.4,1.61)+1.12*np.sin(t*11.3+a0)))[:,None]+U*(1.5+2.32*np.sin(t*6.7+a0))[:,None]
            ribbon(C,U,rr.uniform(.052,.093),'Head')
    obj('Hair | plait and tie')
    # interlaced lobes cross alternately in front of and behind one another
    for i in range(3):
        t=np.linspace(0,1,51)
        ph=t*14.+t*t*5.3+tau*i/3+.133*np.sin(16*t+1.34*i)
        scale=np.interp(t,[0,.14,.4,.72,1],[1.22,1.09,.87,.62,.33])
        C=np.stack((np.sin(ph)*7.68*scale+1.94*np.sin(8.7*t)+.57*np.sin(t*15-1.32),642+12.85*t+4.94*ramp(.045,.35,t)-3.26*np.sin(t*pi)+1.39*np.sin(12*t)+np.sin(2*ph)*4.64*scale,78+t*106),1)
        tube(C,6.46*scale*(1+.075*np.sin(t*22+1.8*i)),'wave',tied,7,cap=True,uv=lambda u,v,p:(u*.75+i*.075,v*2.15))
    tube([(0,661.4,h) for h in (181,182,185,186)], [3.7,4.1,3.95,3.2],'tie',tied,10,cap=True)
    for i in [-1,1]:
        lock([(0,662,183),(1,663,188),(2.66,665.,193),(1.12,666,201),(-.25,663,207),(-2.36,661.91,212+i*2)],3.84,10,6,.8,guide=(0,1,0),sg=i,weight=tied,wisps=2)
    lock([(0,664,184),(0,666,189),(1,669,196),(0,669,201),(-3,665,205)],3.1,9,6,.8,guide=(0,1,0),weight=tied)
