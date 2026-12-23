"""python eye/_spd.py a b step: position, speed forward, turn of the view and roll, on the laptop"""
import sys; sys.path[:0]=["src","eye"]
import path as w, numpy as np
a,b,st=map(float,sys.argv[1:4]); T=np.arange(a,b,1/120); C=[w.camera(t) for t in T]; M=np.array([c["m"][:3,:3] for c in C]); P=np.array([c["m"][:3,3] for c in C])
D=np.einsum("nji,njk->nik",M[:-1],M[1:]); om=np.degrees(np.arccos(np.clip((np.trace(D,axis1=1,axis2=2)-1)/2,-1,1)))*120; v=np.linalg.norm(np.diff(P,axis=0),axis=1)*120
for k in range(0,len(om),int(st*120)):
    f=-M[k][:,2]; o=w.OE if T[k]<w.JUMP1 else w.CUP if T[k]<w.JUMP2 else w.OP; r=M[k]; print(f"{T[k]:6.2f} pos {np.round(P[k]-o,3)} fwd {np.round(f,2)} speed {v[k]:7.3f} turn {om[k]:5.0f}")
ok=(om<2000); print("fastest",om[ok].max(),"at",T[:-1][ok][om[ok].argmax()],"turned in all",om[ok].sum()/120)
