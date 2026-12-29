import numpy as np
from scipy.spatial import cKDTree
a=np.load('work/blend.npy');b=np.load('work/glb.npy')
print('samples',a.shape,b.shape)
delta=[]
for i,(s,t) in enumerate(zip(a,b)):
    dist=max(cKDTree(s).query(t)[0].max(),cKDTree(t).query(s)[0].max())
    delta.append(dist)
    if dist>1.e-4:print('frame',i,'error',dist)
print('max distance',max(delta),'meters')
assert max(delta)<1.e-4
