import numpy as np
data=np.load('build/atlas.npz')
t=data['tris']; k=data['kind'];size=2048
r=np.zeros((size,size,10),'f')
kind=np.full((size,size),-1,np.int8)
modes,idx=np.unique(k,return_inverse=True)
count=0;n=0
for i,row in enumerate(t):
 p=row[:,:2]*size-.5
 ax,ay=p[0]
 u,v=(p[1:]-p[0])
 x0,y0=np.ceil(p.min(0)).astype(int);x1,y1=np.floor(p.max(0)).astype(int)
 y,x=np.mgrid[y0:y1+1,x0:x1+1]
 den=u[0]*v[1]-u[1]*v[0];assert den>0
 a=((x-ax)*v[1]-(y-ay)*v[0])/den;b=((y-ay)*u[0]-(x-ax)*u[1])/den
 m=(a>=0)&(b>=0)&(a+b<=1);w=np.stack([1-a[m]-b[m],a[m],b[m]],axis=1)
 yy=(size-1)-y[m];xx=x[m]
 count+=np.count_nonzero(kind[yy,xx]>=0)
 n+=int(not m.any())
 r[yy,xx]=w@row[:,2:];kind[yy,xx]=idx[i]
print('Overlapping pixels',count,'triangles under one sample',n,'coverage',np.mean(kind>=0))
np.save('build/labels',kind);np.save('build/modes',modes)
np.save('build/raster',r[kind>=0])
