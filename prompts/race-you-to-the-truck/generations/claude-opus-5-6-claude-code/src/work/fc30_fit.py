"""fc30_fit.py: puts a face of the kit on the place of the old head (frame of H, metres).  fit(who, wid) -> dict(v = all 26719 points, e = expression offsets (names en), R, s)"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.spatial import cKDTree
L="/root/collie/lib/"; _ld=lambda f:{k:v for k,v in np.load(f,allow_pickle=False).items()}; K=_ld(L+"fc30_kit.npz"); FIT=_ld(L+"hd30_fit.npz"); V0=K["v"].astype(float)*.01; I=K["i"].astype(np.float32)*.01; EX=K["e"].astype(np.float32)*.01; EN=[str(n) for n in K["en"]]
R0=np.array([[-1.,0,0],[0,0,1],[0,1,0]]); T0=lambda p:p@R0.T
V0=T0(V0); I=T0(I).astype(np.float32); EX=T0(EX).astype(np.float32)
lt,lv=K["lt"],K["lv"]; st=np.concatenate([[0],np.cumsum(lt)[:-1]]); QA=np.array([list(lv[a:a+n])+[-1]*(4-n) for a,n in zip(st,lt)])
P68=[1225,1888,1052,367,1719,1722,2199,1447,966,3661,4390,3927,3924,2608,3272,4088,3443,268,493,1914,2044,1401,3615,4240,4114,2734,2509,978,4527,4942,4857,1140,2075,1147,4269,3360,1507,1542,1537,1528,1518,1511,3742,3751,3756,3721,3725,3732,5708,5695,2081,0,4275,6200,6213,6346,6461,5518,5957,5841,5702,5711,5533,6216,6207,6470,5517,5966]
NS=14062; F=QA[(QA<NS).all(1)&(np.arange(len(QA))<14034)]
def _lap():
    e=np.concatenate([np.stack([F[:,i],F[:,(i+1)%4]],1) for i in range(4)]); e=e[(e>=0).all(1)]; a=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(NS,NS)).tocsr(); a=((a+a.T)>0).astype(float); d=np.asarray(a.sum(1)).ravel(); return sp.diags(1/d)@a-sp.identity(NS)
LAP=_lap(); LL=(LAP.T@LAP).tocsc()
eyeL,eyeR=slice(21451,23021),slice(23021,24591)      # kit: L = the person's left = -x here
mid=lambda p:(p.min(0)+p.max(0))/2
def ears(v):       # points of the ear: far out, by picture coordinates of the kit
    return EARL,EARR
_uvv=np.zeros((len(V0),2)); _uvv[lv]=K["vt"][K["lu"]]; UVV=_uvv
_f=np.arange(len(V0))<9409; EARL=np.flatnonzero(_f&(V0[:,0]<-.066)&(V0[:,2]>-.035)&(V0[:,2]<.045)&(V0[:,1]<.032)); EARR=np.flatnonzero(_f&(V0[:,0]>.066)&(V0[:,2]>-.035)&(V0[:,2]<.045)&(V0[:,1]<.032))
def rigid(v,who):
    g=lambda n:FIT[who+"_"+n].astype(float); A=[mid(v[eyeR]),mid(v[eyeL]),v[P68[8]],v[P68[48]],v[P68[54]],mid(v[EARR]),mid(v[EARL]),v[P68[27]]]; rid=g("nose_ridge"); nas=rid[np.abs(rid[:,2]-g("eye_r")[2]).argmin()]
    B=[g("eye_r"),g("eye_l"),(g("chin_front")+g("chin_under"))/2+[0,-.002,.002],g("mouth_r"),g("mouth_l"),g("ear_centre_r"),g("ear_centre_l"),nas]; A,B=np.array(A),np.array(B); A[3:5]=A[3:5].mean(0)*0+A[3:5]; w=np.array([3,3,3,.6,.6,1,1,2.]); w/=w.sum()
    a=(A*w[:,None]).sum(0); b=(B*w[:,None]).sum(0); H=((A-a)*w[:,None]).T@(B-b); U,S,Vt=np.linalg.svd(H); D=np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))]); R=Vt.T@D@U.T
    # only a nod is allowed, no turn or tilt
    th=np.arctan2(R[2,1],R[1,1]); R=np.array([[1,0,0],[0,np.cos(th),-np.sin(th)],[0,np.sin(th),np.cos(th)]]); s=((B-b)*w[:,None]*((A-a)@R.T)).sum()/(w[:,None]*(A-a)**2).sum(); return s,R,b-s*R@a,A,B
def fit(who,wid,extra=None,warp=True,verbose=False):
    wid=np.asarray(wid,np.float32); v=V0+np.tensordot(wid,I[:len(wid)],1)
    if extra is not None: v=v+extra
    s,R,t,A,B=rigid(v,who); v=s*v@R.T+t; e=(EX@R.T.astype(np.float32))*np.float32(s)
    if verbose: print(who,"scale %.3f nod %.1f"%(s,np.degrees(np.arctan2(R[2,1],R[1,1]))),"left over mm",((s*A@R.T+t-B)*1000).round(1).tolist())
    if warp:
        g=lambda n:FIT[who+"_"+n].astype(float); hv=g("head_v"); hq=FIT[who+"_head_quads"]; q=hv[hq]; pts=np.concatenate([hv]+[q@0+0 for _ in ()]+[q.mean(1),(q[:,0]+q[:,1])/2,(q[:,1]+q[:,2])/2]); nr=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]); nr/=np.linalg.norm(nr,axis=1)[:,None]+1e-12
        vn=np.zeros_like(hv); [np.add.at(vn,hq[:,i],nr) for i in range(4)]; vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12; pn=np.concatenate([vn,nr,nr,nr]); T=cKDTree(pts)
        x=v[:NS]; W=np.full(NS,2e-4); tg=np.zeros((NS,3)); eye=(g("eye_r")+g("eye_l"))/2; chin=g("chin_under"); sk=np.arange(NS)<11248
        # scalp and back of the head: on the old skull (the hair stands there); neck: on the old neck (the collar fits there)
        ear=np.zeros(NS,bool); ear[EARL]=ear[EARR]=True; cen=np.array([0,0,eye[2]+.01]); up=x[:,2]-eye[2]
        sc=np.clip((up-.050)/.018,0,1); back=np.clip((.004-x[:,1])/.02,0,1); scal=np.maximum(sc,back)*sk*~ear
        nk=np.clip((chin[2]-.004-x[:,2])/.02,0,1)*np.clip((chin[1]+.006-x[:,1])/.02,0,1)*sk
        w=np.maximum(scal,nk); 
        for it in range(3):
            d,i=T.query(x+tg*0 if it==0 else x+D); w_=w.copy(); far=d>.045; w_[far]*=.05; ta=pts[i]-x; W2=W+w_*.6; t2=ta*(w_>0)[:,None]*1.
            # nose bridge under the pads and the chin above the strap
            b=np.exp(-((x-[0,g("nose_tip")[1]-.017,eye[2]-.002])/[.008,.02,.012])**2@np.ones(3))*sk; j=b>.2; W2[j]=.25*b[j]; t2[j]=ta[j]
            for E_,n in ((EARR,"ear_centre_r"),(EARL,"ear_centre_l")): W2[E_]=.15; t2[E_]=g(n)-mid(x[E_])
            for q_ in (range(13294,14062),): W2[list(q_)]=.3; t2[list(q_)]=0
            D=np.stack([sl.spsolve(LL*8+sp.diags(W2),W2*t2[:,c]) for c in range(3)],1) if it==0 else sl.splu((LL*8+sp.diags(W2)).tocsc()).solve(W2[:,None]*t2)
        o=v.copy(); o[:NS]=x+D
        m=D[11248:13294]; o[14062:21451]+=m[(x[11248:13294,1]>.06)].mean(0); 
        if verbose: print("warp mm max",np.abs(D).max(0)*1000,"mouth",m.mean(0)*1000)
        v=o
    return dict(v=v,e=e,s=s,R=R)
if __name__=="__main__":
    import sys,time
    for w in ("woman","man"):
        t=time.time(); f=fit(w,np.zeros(4),verbose=True); print("%.1f s"%(time.time()-t))
    print(len(EARL),len(EARR),UVV[:9409].min(0),UVV[:9409].max(0),UVV[9409:11248].min(0),UVV[9409:11248].max(0))
