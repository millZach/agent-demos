import numpy as np
from scipy.optimize import least_squares
d=np.load('near.npz'); p=d['p']; c=np.array([9.8,4.2])
for lo,hi in ((.7,2),(2,4),(4,7),(7,10),(10,14),(14,18),(18,22),(22,26),(26,30)):
    q=p[(p[:,2]>lo)&(p[:,2]<hi)]; r=np.hypot(q[:,0]-c[0],q[:,1]-c[1]); q=q[r<7.0 if lo<4 else r<4.2]
    f=least_squares(lambda v:np.hypot(q[:,0]-v[0],q[:,1]-v[1])-v[2],[*c,3.],loss='soft_l1',f_scale=.15).x; r=np.hypot(q[:,0]-f[0],q[:,1]-f[1]); az=np.degrees(np.arctan2(q[:,0]-f[0],q[:,1]-f[1]))%360
    prof=[f'{k*30}:{np.median(r[(az//30)==k]):.1f}' for k in range(12) if ((az//30)==k).sum()>3]; print(f'{lo}-{hi} m n={len(q)} centre {f[0]:.2f} {f[1]:.2f} radius {f[2]:.2f} width {2*f[2]:.2f}', ' '.join(prof))
