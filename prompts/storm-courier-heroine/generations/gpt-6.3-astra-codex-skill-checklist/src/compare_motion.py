import numpy as np
from scipy.spatial import cKDTree
from replay import t,names
a=np.load('tests/source.npz')
b=np.concatenate([t[n]for n in names],axis=1)
v=np.concatenate([t[n+'-rest']for n in names],axis=0)
print('source',a['sample'].shape,'glb',b.shape)
u=a['sample']
# Positions after round trip, allowing UV seams and vertex splits
assert np.array_equal(b[0],b[32])
for i in range(len(u)):
 d,_=cKDTree(u[i]).query(b[i])
 f,_=cKDTree(b[i]).query(u[i])
 print(i,'max deviations %.5f mm / %.5f mm'%(d.max()*2.1,f.max()*2.1))
 if d.max()>.02 or f.max()>.02:print('verify bound',u[i][f.argmax()],b[i][d.argmax()])
