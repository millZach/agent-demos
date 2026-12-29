import numpy as np
def correct(t,uv):
 p=t[:,:,:2]*2048
 a,b=(p[:,1]-p[:,0]).T,(p[:,2]-p[:,0]).T
 for i in np.where(a[0]*b[1]-a[1]*b[0]<=0)[0]:
  d=p[i,1]-p[i,0];d=np.array([-d[1],d[0]])/np.linalg.norm(d)
  key=t[i,2,:2].copy()
  target=key+d*1.40/2048
  t[:,:,:2][(t[:,:,:2]==key).all(axis=2)]=target
  uv[(uv.astype('f')==key.astype('f')).all(axis=1)]=target
if __name__=='__main__':
 r=np.load('build/atlas.npz')
 t=r['tris'];k=r['kind'];uv=np.load('build/uv00.npy')
 correct(t,uv)
 p=t[:,:,:2]*2048
 a,b=(p[:,1]-p[:,0]).T,(p[:,2]-p[:,0]).T
 print(np.min(a[0]*b[1]-a[1]*b[0]))
 np.savez('build/atlas.npz',tris=t,kind=k);np.save('build/uv00.npy',uv)
