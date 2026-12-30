import numpy as np
from scipy.spatial import cKDTree
a=np.load('work/check_src.npz');b=np.load('work/check_bin.npz')
def get(a,k):return a[k].astype(float)
assert set(a.files)==set(b.files)
for clip in ('Walk','Hands'):
 keys=[key for key in a.files if key.startswith(clip)]
 u=np.concatenate([get(a,k) for k in keys[::7]],axis=1)
 v=np.concatenate([get(b,k) for k in keys[::7]],axis=1)
 p=cKDTree(u).query(v)[1]
 q=cKDTree(v).query(u)[1]
 errors=[]
 for k in keys:
  A=get(a,k);B=get(b,k)
  m1=np.linalg.norm(A[p]-B,axis=1)
  m2=np.linalg.norm(B[q]-A,axis=1)
  errors.append(max(m1.max(),m2.max()))
 print(clip,len(keys),'worst mm',1000*max(errors),'frame',np.argmax(errors))
 assert max(errors)<.0001
print('Vertex positions match for all keys')
