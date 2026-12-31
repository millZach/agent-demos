"""pair.py i,k from to step | all from to step : do the drawn surfaces of two people cut each other (triangles against triangles, Blender's BVH), and how near do they come?  hair left out"""
import sys; sys.path[:0]=["/root/worlds/src"]
import numpy as np, time
from mathutils.bvhtree import BVHTree
from common import film
from people import crowd, person, scene
a=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[-4:]
P=crowd.PEOPLE; _c={}; NM="SKIN HAIR TOP UNDER BOTTOM SHOE ON THING".split()
def body(i):
    p=P[i]
    if p["id"] not in _c:
        A=person.load(p["id"]); pid=np.asarray(A["pid"]); full=a[0]!="all"
        if full: K=np.arange(len(pid)); Q=np.asarray(A["q"])
        else: K=np.asarray(A["i1"]); Q=np.asarray(A["q1"])
        if Q.max()>=len(K): m=np.full(len(pid),-1); m[K]=np.arange(len(K)); Q=m[Q]
        g=pid[K]%8 if pid.max()<8 else pid[K]; keep=(g[np.clip(Q,0,None)]!=1).all(1)&(Q[:,:3]>=0).all(1); Q=Q[keep]
        F=[tuple(int(v) for v in dict.fromkeys(f) if v>=0) for f in Q]; F=[f for f in F if len(f)>2]; _c[p["id"]]=(A,K,F,g,np.array([f[0] for f in F]))
    return _c[p["id"]]
def pts(i,t):
    p=P[i]; A,K,F,g,f0=body(i); X=np.asarray(person.at_frame(A,scene.frame(p,A,t),K),float)*p["scale"]*(-1 if p.get("mirror") else 1,1,1); x,y,z,h=crowd.place(p,t); h=np.radians(h)
    return np.stack([X[:,0]*np.cos(h)-X[:,1]*np.sin(h)+x,X[:,0]*np.sin(h)+X[:,1]*np.cos(h)+y,X[:,2]+z],1)
def meet(i,k,t,near=True):
    A,B=pts(i,t),pts(k,t); lo=np.maximum(A.min(0),B.min(0))-.02; hi=np.minimum(A.max(0),B.max(0))+.02
    if (lo>hi).any() and not near: return 0,None,None,None
    TA=BVHTree.FromPolygons(A.tolist(),body(i)[2]); TB=BVHTree.FromPolygons(B.tolist(),body(k)[2]); o=TA.overlap(TB); w=None
    if o:
        ia=np.array([q[0] for q in o]); ib=np.array([q[1] for q in o]); ca=A[body(i)[4][ia]]; w=f"height {ca[:,2].min():.2f}-{ca[:,2].max():.2f}, {sorted({NM[int(v)%8] for v in body(i)[3][body(i)[4][ia]]})} in {sorted({NM[int(v)%8] for v in body(k)[3][body(k)[4][ib]]})}, size {np.ptp(ca,0).round(3).tolist()}"
    d=None
    if near and not o:
        c=B.mean(0); s=A[np.argsort(np.hypot(*(A[:,:2]-c[:2]).T))[:6000:3]]; r=[(TB.find_nearest(q)[3],q) for q in s.tolist()]; d=min(r); d=(round(d[0],3),[round(v,2) for v in d[1]])
    return len(o),w,d,None
t0=time.time(); T=np.arange(float(a[1]),float(a[2]),float(a[3]))
if a[0]!="all":
    i,k=map(int,a[0].split(","))
    for t in T:
        q=crowd.place(P[i],t-film.END if t>20 else t); r=crowd.place(P[k],t-film.END if t>20 else t); n,w,d,_=meet(i,k,t-film.END if t>20 else t); print(f"PAIR {t*60:.0f} {t:.3f} s centres {np.hypot(q[0]-r[0],q[1]-r[1]):.2f} m  cuts {n} {w or ''} nearest {d}",flush=True)
else:
    G={}; N=set()
    for t in T:
        u=t-film.END if t>20 else t; c=film.cam("city",t); cam=np.array(c[0]); look=np.array(c[1])-cam; up=np.arctan2(look[2],look[1]); L=[]
        for i,p in enumerate(P):
            x,y,z,h=crowd.place(p,u); r=np.array((x,y,z+1.4))-cam; f=r[1]*np.cos(up)+r[2]*np.sin(up); v=-r[1]*np.sin(up)+r[2]*np.cos(up)
            if 1<f<45 and abs(r[0])<f*film.HALF+.4 and v>-f*film.HALF*9/16-.3: L.append((i,x,y,f))
        for j,(i,x,y,f) in enumerate(L):
            for k,x2,y2,f2 in L[j+1:]:
                if (x-x2)**2+(y-y2)**2>1.1**2: continue
                N.add((i,k)); n,w,_,_=meet(i,k,u,False)
                if n: G.setdefault((i,k),[]).append((n,round(float(t),2),round(f,1),w))
    print(f"PAIR {len(T)} moments, {len(N)} pairs nearer than 1.1 m, {len(G)} cut each other, {time.time()-t0:.0f} s",flush=True)
    for (i,k),v in sorted(G.items(),key=lambda g:-max(g[1])[0])[:25]: w=max(v,key=lambda q:q[0]); print(f"PAIR   #{i} {P[i]['id']} {P[i]['kind']} grp {P[i].get('grp')} and #{k} {P[k]['id']} {P[k]['kind']}: {len(v)} moments {min(q[1] for q in v)}..{max(q[1] for q in v)} s, worst {w}",flush=True)
