"""face.py - bends the MakeHuman head into the drawn face and gives every expression as point offsets (numpy only)."""
import numpy as np
from collections import defaultdict
NB=13380
C=np.array([0,-.05,1.55]); SC=1.08

# ---- drawn eye opening, left eye, front view (x, z): inner corner -> upper -> outer corner ; inner -> lower -> outer
UP=np.array([(.0163,1.6345),(.0183,1.6405),(.0225,1.6460),(.0285,1.6487),(.0350,1.6495),(.0420,1.6489),(.0480,1.6464),(.0520,1.6416)])
LO=np.array([(.0163,1.6345),(.0190,1.6318),(.0240,1.6303),(.0310,1.6296),(.0380,1.6303),(.0442,1.6326),(.0490,1.6368),(.0520,1.6416)])
IRIS=(.0338,1.6406,.0110,.0125)     # centre x z, half width, half height

def eye_y(x,z):
    return -.1492+5.6*np.abs(x)**2+30*np.abs(x)**3-.10*(z-1.640)

def crv(K,u):
    """smooth curve through K by arc length, u 0..1"""
    K=np.asarray(K,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))]; s/=s[-1]
    n=len(K); m=np.zeros_like(K)
    m[1:-1]=((K[2:]-K[1:-1])/(s[2:]-s[1:-1])[:,None]*(s[1:-1]-s[:-2])[:,None]+(K[1:-1]-K[:-2])/(s[1:-1]-s[:-2])[:,None]*(s[2:]-s[1:-1])[:,None])/(s[2:]-s[:-2])[:,None]
    m[0]=(K[1]-K[0])/(s[1]-s[0])*1.5-m[1]*.5; m[-1]=(K[-1]-K[-2])/(s[-1]-s[-2])*1.5-m[-2]*.5
    u=np.atleast_1d(u); i=np.clip(np.searchsorted(s,u,'right')-1,0,n-2); h=(s[i+1]-s[i]); t=(u-s[i])/h
    t=t[:,None];h=h[:,None]
    return (2*t**3-3*t**2+1)*K[i]+(t**3-2*t**2+t)*h*m[i]+(-2*t**3+3*t**2)*K[i+1]+(t**3-t**2)*h*m[i+1]

class TPS:
    def __init__(s,A,B,reg=0):
        s.A=A;n=len(A);K=np.linalg.norm(A[:,None]-A[None],axis=2);K+=np.eye(n)*reg
        Q=np.c_[np.ones(n),A];M=np.zeros((n+4,n+4));M[:n,:n]=K;M[:n,n:]=Q;M[n:,:n]=Q.T
        s.w=np.linalg.lstsq(M,np.r_[B,np.zeros((4,3))],rcond=None)[0]
    def __call__(s,X):
        return np.linalg.norm(X[:,None]-s.A[None],axis=2)@s.w[:-4]+np.c_[np.ones(len(X)),X]@s.w[-4:]

class Topo:
    def __init__(s,F):
        s.nb=defaultdict(set);s.ef=defaultdict(set)
        for k,f in enumerate(F):
            for a,b in zip(f,f[1:]+f[:1]): s.nb[a].add(b);s.nb[b].add(a);s.ef[frozenset((a,b))].add(k)
    def loop(s,a,b):
        L=[a,b]
        while 1:
            p,c=L[-2:];fs=s.ef[frozenset((p,c))]
            n=[x for x in s.nb[c] if x!=p and not fs&s.ef[frozenset((c,x))]]
            assert len(n)==1
            if n[0]==L[0]: return L
            L.append(n[0])
    def ring(s,L,start):
        """neighbouring loop that begins with `start`, matched point by point"""
        R=[start];prev=set(L)
        for i in range(1,len(L)):
            c=[x for x in s.nb[L[i]] if x in s.nb[R[-1]] and x not in prev]
            R.append(c[0])
        return R
    def flood(s,seed,block):
        block=set(block);seen=set();st=[seed]
        while st:
            x=st.pop()
            if x in seen or x in block: continue
            seen.add(x);st+=s.nb[x]
        return seen

EYE_TOP=[13352,6785,11465,6787,6789,11515,6874,6930,6947,6953]
MID={881:None,1015:(-.1385,1.7520),251:(-.1555,1.7240),237:(-.1605,1.6915),227:(-.1610,1.6740),169:(-.1580,1.6590),132:(-.1553,1.6475),135:(-.1590,1.6345),
 164:(-.1678,1.6195),5134:(-.1757,1.6098),5054:(-.1788,1.6060),302:(-.1772,1.6024),307:(-.1728,1.5998),317:(-.1655,1.5975),5072:(-.1618,1.5945),362:(-.1633,1.5832),466:(-.1650,1.5788),
 495:(-.1634,1.5678),492:(-.1604,1.5628),724:(-.1582,1.5575),5162:(-.1632,1.5490),5171:(-.1620,1.5415),732:(-.1515,1.5372),991:(-.1255,1.5350),783:(-.1085,1.5310)}
# side points: old front (x,z) -> new (x,y,z) ; found as the nearest front point
SIDE=[((.0144,1.604),(.0096,-.1605,1.6008)),((.0100,1.6105),(.0064,-.1690,1.6065)),((.0165,1.6100),(.0122,-.1580,1.6068)),((.008,1.640),(.0056,-.1535,1.6375)),
 ((.012,1.625),(.0082,-.1580,1.6210)),
 ((.018,1.672),(.0190,-.1585,1.6760)),((.038,1.672),(.0400,-.1505,1.6770)),((.056,1.668),(.0585,-.1310,1.6740)),
 ((.020,1.700),(.0215,-.1560,1.7130)),((.045,1.700),(.0480,-.1410,1.7130)),
 ((.030,1.618),(.0315,-.1494,1.6180)),((.046,1.620),(.0480,-.1385,1.6200)),
 ((.022,1.600),(.0220,-.1550,1.6005)),((.036,1.598),(.0365,-.1480,1.5995)),((.048,1.598),(.0480,-.1355,1.5995)),
 ((.030,1.578),(.0280,-.1495,1.5752)),((.044,1.575),(.0405,-.1340,1.5745)),
 ((.012,1.5545),(.0095,-.1572,1.5560)),((.026,1.555),(.0215,-.1465,1.5565)),((.012,1.543),(.0090,-.1610,1.5480)),((.022,1.543),(.0170,-.1495,1.5470))]
# outline of the face seen from the front: old (x,z) -> new (x,z)
RIM=[((.0745,1.690),(.0765,1.7000),None),((.0720,1.665),(.0735,1.6700),None),((.0690,1.637),(.0705,1.6390),None),((.0630,1.603),(.0622,1.6060),None),
 ((.0560,1.571),(.0558,1.5775),-.066),((.0470,1.552),(.0385,1.5570),-.094),((.0340,1.540),(.0240,1.5455),-.122),((.0160,1.5335),(.0118,1.5390),-.146)]

class Face:
    def __init__(s,P,F,wh,wn,joint):
        """P all points (metres), F body faces, wh/wn head and neck weights"""
        s.wn=wn;s.P0=P[:NB].copy();s.T=T=Topo(F);s.F=F
        # which points belong to the part
        keep=(wh[:NB]+wn[:NB]>.02)&(P[:NB,2]>1.44)
        # eye rings, left; right by mirror search
        tree=np.round(s.P0,5)
        mir={}
        key={tuple(q):i for i,q in enumerate(np.round(s.P0*1e4).astype(int))}
        def mirror(i):
            q=s.P0[i]*[-1,1,1];d=np.abs(s.P0-q).sum(1);return int(d.argmin())
        s.mirror=mirror
        R=[T.loop(6785,6784)]
        r0=T.ring(R[0],13352); rings=[r0,R[0]]
        for st in EYE_TOP[2:]:
            rings.append(T.ring_ex(rings[-1],rings[-2],st) if hasattr(T,'ring_ex') else s._next(rings[-1],rings[-2],st))
        s.ringL=[[int(i) for i in r] for r in rings]
        s.ringR=[[mirror(i) for i in r] for r in s.ringL]
        s.pocket=T.flood(7891,s.ringL[0])|T.flood(mirror(7891),s.ringR[0])
        s.lip=[int(i) for i in T.loop(474,7229)]            # line where the lips meet
        s.lip_in=[int(i) for i in T.loop(520,7267)]
        s.inside=T.flood(605,s.lip_in)
        assert len(s.pocket)<1200 and len(s.inside)<1500,(len(s.pocket),len(s.inside))
        ins=np.array(sorted(s.inside));dd=np.linalg.norm(s.P0[ins][:,None]-s.P0[s.lip_in][None],axis=2).min(1);deep=set(ins[dd>.0065].tolist())
        s.keep=np.array([i for i in range(NB) if keep[i] and i not in s.pocket and i not in deep])
        s._warp()
    def _next(s,L,prev,start):
        T=s.T;R=[start];pv=set(L)|set(prev)
        for i in range(1,len(L)):
            c=[x for x in T.nb[L[i]] if x in T.nb[R[-1]] and x not in pv]
            if len(c)!=1: raise RuntimeError(('ring',L[i],c))
            R.append(c[0])
        return R
    def sim(s,p): return C+SC*(p-C)
    def _warp(s):
        P0=s.P0;src=[];dst=[]
        def add(i,t,both=True):
            src.append(s.sim(P0[i]));dst.append(np.array(t,float))
            if both and abs(P0[i][0])>1e-4: j=s.mirror(i);src.append(s.sim(P0[j]));dst.append(np.array(t,float)*[-1,1,1])
        outer=np.array(sorted(set(s.keep)-s.inside-set(np.concatenate(s.ringL[:3]+s.ringR[:3]).tolist())))
        front=outer[(P0[outer,1]<-.085)]
        def near(x,z,pool): return int(pool[((P0[pool][:,[0,2]]-[x,z])**2).sum(1).argmin()])
        for i,t in MID.items(): add(i,(0,*t) if t else s.sim(P0[i]))
        used=set(MID)
        for a,b in SIDE:
            i=near(*a,front)
            if i in used: continue
            used.add(i);add(i,b)
        # silhouette points of the face
        side=outer[(P0[outer,1]<-.05)&(P0[outer,0]>0)]
        for a,b,y in RIM:
            d=((P0[side][:,[0,2]]-a)**2).sum(1);i=int(side[d.argmin()])
            if i in used: continue
            used.add(i);yy=s.sim(P0[i])[1] if y is None else y;add(i,(b[0],yy,b[1]))
        # eye opening
        r1=s.ringL[1];Q=P0[r1];ii=int(Q[:,0].argmin());oo=int(Q[:,0].argmax());n=len(r1)
        s.corner=(ii,oo)
        def arc(a,b,d):
            L=[a]
            while L[-1]!=b: L.append((L[-1]+d)%n)
            return L
        d=1 if P0[r1[(ii+3)%n]][2]>P0[r1[(ii-3)%n]][2] else -1
        s.up=arc(ii,oo,d);s.lo=arc(ii,oo,-d)
        s.open=np.zeros((n,2))
        for L,K in ((s.up,UP),(s.lo,LO)):
            q=P0[[r1[k] for k in L]];u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];s.open[L]=crv(K,u/u[-1])
        cx,cz=.034,1.6400
        for k in range(n):
            x,z=s.open[k];add(r1[k],(x,eye_y(x,z)-.0014,z))
            o=np.array([x-cx,z-cz]);o/=np.linalg.norm(o)
            add(s.ringL[0][k],(x+o[0]*.0002,eye_y(x,z)+.0010,z+o[1]*.0002))
            if k%2==0:
                x2,z2=x+o[0]*.0045,z+o[1]*.0055;add(s.ringL[5][k],(x2,eye_y(x2,z2)-.0024-.0012*max(0,o[1]),z2))
        # mouth line
        for k,i in enumerate(s.lip):
            q=P0[i]
            if q[0]<-1e-5: continue
            x=q[0]/.0228*.0185;up=k<=len(s.lip)//4 or k>=len(s.lip)*3//4
            z=1.5731+.0006*np.cos(x/.0185*np.pi)+(.00015 if up else -.00015);y=-.1614+(x/.0185)**2*.0074
            add(i,(x,y,z),both=abs(q[0])>1e-5)
        # neck stays; skull keeps its scaled place
        for (x,y,z) in ((.05,-.01,1.50),(.045,.02,1.49),(.03,-.07,1.49),(.0,-.09,1.49),(.055,-.03,1.515),(0,.025,1.51)):
            i=int(s.keep[((P0[s.keep]-[x,y,z])**2).sum(1).argmin()])
            if i not in used: used.add(i);add(i,P0[i])
        for (x,y,z) in ((.05,-.06,1.745),(.05,.01,1.745),(.08,-.05,1.70),(.075,0,1.69),(.05,.04,1.68),(.06,.02,1.63),(.02,.05,1.70),(.084,-.045,1.64),(.078,-.05,1.605),(.0,.047,1.64),(.0,.028,1.60),(.065,-.035,1.585)):
            i=int(outer[((P0[outer]-[x,y,z])**2).sum(1).argmin()])
            if i not in used: used.add(i);add(i,s.sim(P0[i]))
        s.src,s.dst=np.array(src),np.array(dst);s.tps=TPS(s.src,s.dst,0)
        i=np.array(sorted(s.inside));dd=np.linalg.norm(P0[i][:,None]-P0[s.lip_in][None],axis=2).min(1)
        s.cav=(i,bump(dd/.018));s.base=s.full(P0)
    def full(s,P):
        """old points -> new face, before the smoothing"""
        Q=s.tps(s.sim(P[:NB]));w=np.clip((P[:NB,2]-1.500)/.026,0,1);w=np.maximum(w*w*(3-2*w),0)
        # below the jaw only the front moves up to the chin; the neck itself keeps its place
        Q=P[:NB]*(1-w[:,None])+Q*w[:,None]
        e=(np.abs(P[:NB,0])>.0735)&(P[:NB,2]<1.665)&(P[:NB,2]>1.59)&(P[:NB,1]>-.075);c=np.array([.076,-.045,1.632]);Q[e]=Q[e]*1.;k=bump((np.abs(P[:NB,0])-.0735)/.004)*e*.16;sg=np.sign(P[:NB,0:1]);Q=Q+(c*np.c_[sg,np.ones((NB,2))]-Q)*k[:,None]
        k=bump((P[:NB,2]-1.472)/.028)*(1-bump((P[:NB,2]-1.560)/.03))*np.clip(s.wn[:NB]*1.3,0,1)*.13;Q[:,0]*=1-k;Q[:,1]+=(-.022-Q[:,1])*k*.8
        # the mouth cavity stays well inside the narrower jaw
        if hasattr(s,'cav'):
            i,k=s.cav;Q[i,0]*=1-.42*k;Q[i,2]+=.004*k
        return Q
    def smooth(s,X,w,it):
        """weighted relaxation; w per point"""
        ids=np.nonzero(w>.001)[0];nbs=[list(s.T.nb[i]) for i in ids]
        for _ in range(it):
            Y=np.array([X[n].mean(0) for n in nbs]);X=X.copy();X[ids]+=(Y-X[ids])*w[ids][:,None]*.6
        return X

def bump(t): t=np.clip(t,0,1); return t*t*(3-2*t)

class Drawn(Face):
    """smoothed face plus all expressions"""
    def __init__(s,P,F,wh,wn,tg):
        super().__init__(P,F,wh,wn,0);s.tg=tg
        X=s.base;w=np.zeros(NB)
        def zone(x,z,rx,rz,a,ymax=-.07):
            d=np.sqrt(((np.abs(X[:,0])-x)/rx)**2+((X[:,2]-z)/rz)**2);v=a*bump(1.6*(1-d))*(X[:,1]<ymax);np.maximum(w,v,out=w)
        zone(.032,1.603,.034,.030,1.);zone(.030,1.576,.022,.024,1.);zone(0,1.588,.020,.009,.7);zone(0,1.562,.024,.009,.7)
        zone(.034,1.640,.036,.030,1.);zone(.034,1.672,.040,.022,1.);zone(0,1.672,.016,.020,.8);zone(.014,1.552,.014,.014,.4);zone(.045,1.565,.022,.022,.7)
        zone(.0135,1.6035,.0050,.007,.6);zone(.045,1.60,.03,.035,.8,-.05)
        hard=set(s.lip)|set(s.lip_in)|s.inside
        for R in (s.ringL,s.ringR): hard|=set(R[0])|set(R[1])
        w[list(hard)]=0
        for i in (5054,5134,302): w[i]=0
        s.w=w;s.rest=s.S(s.base)
    def S(s,X): return s.smooth(X,s.w,30)
    def mh_shape(s,mix):
        Q=s.P0.copy()
        for n,a in mix.items(): Q[s.tg['i_'+n]]+=s.tg['d_'+n]*a
        return s.S(s.full(Q))-s.rest
    def lids(s,side,up,lo,fade=8):
        """move the lids; up(x,z,u)/lo(...) -> new z. u 0 inner .. 1 outer"""
        D=np.zeros((NB,3));R=s.ringL if side=='l' else s.ringR;X=s.rest;n=len(R[1]);mv=np.zeros((n,3))
        for L,f in ((s.up,up),(s.lo,lo)):
            for j,k in enumerate(L[1:-1],1):
                u=j/(len(L)-1);p=X[R[1][k]];x=abs(p[0]);z=f(x,p[2],u);mv[k]=(0,eye_y(x,z)-eye_y(x,p[2]),z-p[2])
        for r,L in enumerate(R):
            a=1 if r<2 else max(0,1-(r-1)/fade)**1.2
            D[L]=mv*a
        return D
    def edge(s,K,x):
        q=crv(K,np.linspace(0,1,120));o=np.argsort(q[:,0]);return np.interp(x,q[o,0],q[o,1])
    def field(s,x,z,rx,rz,v,both=True):
        X=s.rest;D=np.zeros((NB,3))
        for sg in ((1,-1) if both else (1,)):
            d=np.sqrt(((X[:,0]*sg-x)/rx)**2+((X[:,2]-z)/rz)**2);w=bump(1-d)*(X[:,1]<-.08);D+=w[:,None]*np.array([v[0]*sg,v[1],v[2]])
        for i in s.inside: D[i]=0
        return D
    def keys(s):
        K={};close=lambda x:s.edge(LO,x)+.22*(s.edge(UP,x)-s.edge(LO,x))
        K['blink_l']=s.lids('l',lambda x,z,u:close(x)-.0002,lambda x,z,u:close(x)+.0002);K['blink_r']=s.lids('r',lambda x,z,u:close(x)-.0002,lambda x,z,u:close(x)+.0002)
        sn=lambda u:np.sin(np.pi*u)
        K['wide']=s.lids('l',lambda x,z,u:z+.0030*sn(u),lambda x,z,u:z-.0012*sn(u))+s.lids('r',lambda x,z,u:z+.0030*sn(u),lambda x,z,u:z-.0012*sn(u))
        K['squint']=s.lids('l',lambda x,z,u:z-.0034*sn(u),lambda x,z,u:z+.0036*sn(u))+s.lids('r',lambda x,z,u:z-.0034*sn(u),lambda x,z,u:z+.0036*sn(u))
        angry=lambda x,z,u:z-.0046*np.sin(np.pi*np.clip(u,0,1)**.62)
        lidang=s.lids('l',angry,lambda x,z,u:z+.0010*sn(u))+s.lids('r',angry,lambda x,z,u:z+.0010*sn(u))
        K['brow_down']=s.field(.014,1.664,.026,.020,(-.0026,-.0008,-.0080))+s.field(.045,1.670,.026,.018,(-.001,0,-.0020))+lidang*.80
        K['brow_up']=s.field(.032,1.668,.042,.024,(0,0,.0068))
        K['brow_inner']=s.field(.013,1.664,.024,.020,(0,0,.0070))+s.field(.050,1.670,.02,.016,(0,0,-.0022))
        m=s.mh_shape
        K['jaw']=m({'mouth-open':.55});K['smile']=m({'mouth-corner-puller':1.})
        K['snarl']=m({'mouth-upward-retraction':1.,'nose-left-elevation':.35,'nose-right-elevation':.35})
        K['grit']=m({'mouth-retraction':.8,'mouth-part-later':.75,'mouth-depression-retraction':.5})+s.field(.0170,1.573,.015,.014,(.0022,.0060,0));K['press']=m({'mouth-compression':1.})
        for n in ('look_l','look_r','look_u','look_d'): K[n]=np.zeros((NB,3))
        K['shout']=m({'mouth-open':.86,'mouth-upward-retraction':.45,'mouth-depression-retraction':1.0,'mouth-retraction':.45,'nose-left-elevation':.3,'nose-right-elevation':.3})+K['brow_down']*1.15+K['squint']*.15+s.field(.0175,1.572,.013,.014,(.0050,.0040,-.0030))+s.field(0,1.5775,.016,.009,(0,-.0006,.0032))
        K['determined']=K['brow_down']*.85+m({'mouth-compression':.35,'mouth-corner-puller':.12})+K['squint']*.12
        K['pant']=m({'mouth-open':.34,'mouth-depression':.25})+K['brow_inner']*.55+s.field(.034,1.64,.03,.02,(0,0,0))+K['squint']*.30
        K['narrow']=K['squint']*.62+lidang*.45+K['brow_down']*.35
        K['gentle']=m({'mouth-corner-puller':.62})+K['squint']*.32+K['brow_up']*.18
        return K
