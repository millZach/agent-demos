"""corrective smoothing of the bent right wrist, worked out once for every 30th of a second, kept in rest space as six shapes (wrist.Smooth reads them):  ./W -p -m 2 -t 1 src/woman/smoothw.py [out.npz]   about a minute, no card"""
import sys, time; sys.path.insert(0, "/root/worlds/src")
from woman import env, take, pose, wrist as wr
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
LAM, FINE = 3000., 25.          # mm4: how wide it smooths (12000 makes the wrist thin), what counts as fine relief and is put back
OUT = sys.argv[1] if len(sys.argv) > 1 else f"{env.CACHE}/wrist_soft.npz"; z0=time.time(); B=list(pose.skel.BONES); rest=pose.HR.rest(); inv=np.stack([np.linalg.inv(rest[b]) for b in B]); d=np.load(f"{env.CACHE}/hand/WR.npz"); v,f=d["v"].astype(float),d["f"]; ns=np.arange(336,542,2).tolist(); MM=np.zeros((len(ns),len(B),4,4))
for q,k in enumerate(ns):
    a=take.at(k/60)["armR"]
    for j,b in enumerate(B): MM[q,j]=a[b] if b in a else rest[b]
D=dict(M=MM)
T=np.concatenate([f[:,:3],f[:,[0,2,3]]]) if f.shape[1]==4 else f; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
N=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]); n=np.zeros_like(v); [np.add.at(n,T[:,k],N) for k in range(3)]; n/=np.linalg.norm(n,axis=1)[:,None]+1e-15
W=[(d["wv"]*(d["wi"]==k)).sum(1).astype(float) for k in range(len(B))]; W2=np.stack(wr.share(v,W,B),1); Df=wr.form(v,n); L_=wr.LINES,wr.KNOB; wr.LINES=wr.KNOB=0.; E=wr.side(v,n); wr.LINES,wr.KNOB=L_          # bone and creases lie on top of the smooth wrist
y=v[:,1]*1e3; band=(y>-74)&(y<44); idx=np.flatnonzero(band); new=-np.ones(len(v),int); new[idx]=np.arange(len(idx)); t=new[T[band[T].all(1)]]; X=v[idx]*1e3; m=len(idx)
# cotangent Laplacian in mm on the straight arm
I,J,C=[],[],[]; ar=np.zeros(m)
for k in range(3):
    a,b,c=t[:,k],t[:,(k+1)%3],t[:,(k+2)%3]; e1,e2=X[b]-X[a],X[c]-X[a]; cr=np.linalg.norm(np.cross(e1,e2),axis=1)+1e-9; co=np.clip((e1*e2).sum(1)/cr,-3,6)/2; I+=[b,c]; J+=[c,b]; C+=[co,co]; np.add.at(ar,a,cr/6)
S=sp.coo_matrix((np.concatenate(C),(np.concatenate(I),np.concatenate(J))),(m,m)).tocsr(); K=sp.diags(np.asarray(S.sum(1)).ravel())-S; ar=np.maximum(ar,1e-3); Mi=sp.diags(1/ar); Q=(K@Mi@K).tocsc(); M=sp.diags(ar)
yy=X[:,1]; free=np.flatnonzero((yy>-68)&(yy<38)); hold=np.setdiff1d(np.arange(m),free)
def solver(lam):
    A=(M+lam*Q).tocsc(); lu=sl.splu(A[free][:,free],permc_spec="MMD_AT_PLUS_A",options=dict(SymmetricMode=True)); Afo=A[free][:,hold]
    def go(P): U=P.copy(); U[free]=lu.solve(ar[free,None]*P[free]-Afo@P[hold]); return U
    return go
big,fine=solver(LAM),solver(FINE); print(f"{m} points, {len(free)} free, factored after {time.time()-z0:.0f} s",flush=True)
ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); mask=ss(-66,-46,yy)*(1-ss(16,36,yy)); det=X-fine(X); O=[]
for k in ns:
    Mq=D["M"][ns.index(k)]@inv; a={b:D["M"][ns.index(k)][j] for j,b in enumerate(B)}; ad=wr.add2(Df,E,n,a)[idx]; T4=np.einsum("ij,jkl->ikl",W2[idx],Mq); R=T4[:,:3,:3]; o=np.einsum("ikl,il->ik",R,v[idx]+ad)*1e3; P=big(o)+np.einsum("ikl,il->ik",R,det); de=(P-o)*mask[:,None]; O.append(np.linalg.solve(R,de[...,None])[...,0])
O=np.array(O); U,Sg,Vt=np.linalg.svd(O.reshape(len(ns),-1),full_matrices=False); r=6; A=U[:,:r]*Sg[:r]; e=np.abs(O.reshape(len(ns),-1)-A@Vt[:r]).max(); sc=np.abs(Vt[:r]).max(1); env.save(OUT,idx=idx.astype(np.int32),shape=(Vt[:r]/sc[:,None]*32000).round().astype(np.int16).reshape(r,-1,3),amp=(A*sc/32000*1e-3).astype(np.float64),t=np.array(ns)/60)
print(f"largest move {np.linalg.norm(O,axis=2).max():.1f} mm, six shapes leave {e:.3f} mm; done after {time.time()-z0:.0f} s")
