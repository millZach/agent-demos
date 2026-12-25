"""seams.py (farm, in lead/): where old pictures stand next to new ones: is the step over the seam larger than the steps around it? per 32x18 field; prints overall step in levels, and the field that sticks out most"""
import cv2, numpy as np
g=lambda n: cv2.resize(cv2.imread(f"out/fnf/{n:06d}.jpg",0),(320,180),interpolation=cv2.INTER_AREA).astype(np.float32).reshape(18,10,32,10).mean((1,3))
for s in (113,237,301,365,1083,1470,2114,2181):
    A=np.stack([g(n) for n in range(s-5,s+7)]); d=np.diff(A,axis=0); d2=np.abs(d[1:-1]-(d[:-2]+d[2:])/2); k=4   # d[5] is s->s+1 ; second difference index 4
    o=np.delete(d2,[k-1,k,k+1],0).max(0); x=d2[k]-o; p=np.unravel_index(x.argmax(),x.shape); m=d.mean((1,2))
    print(f"{s}->{s+1}: mean steps {' '.join(f'{v:+.2f}' for v in m)} (seam is the 6th) | worst field {p} {d2[k][p]:.2f} against {o[p]:.2f}")
