"""Searches ARC_Y and ARC_Z of sppath.py: the calmest way over the forest (50 s, laptop).  python space/fit_arc.py SEED
W = measured glide / glide of the plain model in glide.py, frame by frame (22 December, look/space/mo2)."""
import sys, math, time; sys.path[:0]=["src","space"]
import numpy as np, sppath as P
from glide import GX, GY
TOP=24.; dt=1/60; FR=np.arange(1932,2024,3); W=dict(zip(FR,np.interp(FR,[1932,1940,1944,1948,1952,1956,1960,1964,1968,1972,1976,1984,1992],[.38,.44,.54,.70,.87,1.02,1.02,.95,.87,.80,.75,.70,.65])))
E_={f:(P.eye(f/60),P.eye(f/60+dt)) for f in FR}; M={f:(a["m"][:3,:3],b["m"][:3,:3],math.tan(math.radians(a["hfov"])/2),math.tan(math.radians(b["hfov"])/2)) for f,(a,b) in E_.items()}; G=np.stack([GX.ravel(),GY.ravel()],1); rays={f:np.stack([GX*M[f][2],GY*M[f][2],-np.ones_like(GX)],-1).reshape(-1,3)@M[f][0].T for f in FR}
P._pos(32.5)
def setc(c): P.ARC_Y,P.ARC_Z=tuple(c[:4]*100),tuple(c[4:]*100)
def med(f):
    a,b=P._pos(f/60),P._pos(f/60+dt); d=rays[f]; h=a[2]+P.O[2]-P.WATER-TOP
    if h<4: return 9,1
    l=d[:,2]<-h/6000
    if l.sum()<60: return 0,0
    d=d[l]; r=(a+d*(h/-d[:,2])[:,None]-b)@M[f][1]; xy=r[:,:2]/-r[:,2:]/M[f][3]; return float(np.median(np.hypot(*(xy-G[l]).T))/2/dt),l.mean()
TT=np.linspace(*P.ARC,40)
def cost(c):
    setc(c); m=np.array([med(f) for f in FR]); g=m[:,0]*np.clip(m[:,1]/.18,0,1)**.5*np.array([W[f] for f in FR]); pp=np.array([P._pos(t) for t in TT]); v=np.diff(pp,axis=0)/(TT[1]-TT[0]); vy=v[:,1]; acc=np.diff(v,axis=0)/(TT[1]-TT[0])
    return float(np.mean(g**16)**(1/16))+np.clip(.98*vy[:-1]-vy[1:],0,None)[:28].max()/40+np.clip(vy[0]*.90-vy,0,None).max()/40+.00006*np.sqrt((acc**2).sum(1)).max()+.0006*max(0,vy.max()-1900)+.002*max(0,(pp[:,2].max()+P.O[2]-P.WATER)-160)+.012*max(0,np.linalg.norm(P._pos(32.4)-P._old_pos(32.4))-5)+.0004*np.linalg.norm(P._pos(33.27)-P._old_pos(33.27))
rng=np.random.default_rng(int(sys.argv[1])); c=np.r_[P.ARC_Y,P.ARC_Z]/100; b=cost(c); b0=b; sg=.15; t0=time.time()
while time.time()-t0<50:
    n=c+rng.normal(0,sg,8)*(rng.random(8)<.5); v=cost(n)
    if v<b: c,b=n,v; sg=min(1,sg*1.4)
    else: sg=max(.004,sg*.985)
setc(c); print("cost %.3f -> %.3f"%(b0,b),"Y",np.round(c[:4]*100,2).tolist(),"Z",np.round(c[4:]*100,2).tolist()); print(" ".join("%d:%.2f"%(f,med(f)[0]*W[f]) for f in FR)); print(" ".join("%d:%.0f"%(f,P._pos(f/60)[2]+P.O[2]-P.WATER) for f in FR))

print("off the old way at 1944, 1996, 2008:",*[np.round(P._pos(f/60)-P._old_pos(f/60)).tolist() for f in (1944,1996,2008)])
