import numpy as np
from scipy.ndimage import gaussian_filter,maximum_filter
from PIL import Image
d=np.load('work/ao.npz');u=d['uv'];f=d['f'];oc=d['values'][f]*d['amt'][:,None]
im=np.zeros((2048,2048),'f')
for xy,val in zip(u,oc):
 a,b,c=xy
 lo=np.floor(xy.min(0)).astype(int);hi=np.ceil(xy.max(0)).astype(int)
 dx1,dy1=b-a;dx2,dy2=c-a
 det=dx1*dy2-dx2*dy1
 if abs(det)<1e-7:continue
 x=np.arange(lo[0],hi[0]+1)+.25-a[0]
 y=np.arange(lo[1],hi[1]+1)[:,None]+.25-a[1]
 p=(x*dy2-y*dx2)/det;q=(y*dx1-x*dy1)/det
 mask=(p>=-.01)&(q>=-.01)&(p+q<=1.01)
 arr=val[0]+p*(val[1]-val[0])+q*(val[2]-val[0])
 buf=im[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
 buf[mask]=arr[mask]
ext=maximum_filter(im,5)
im=gaussian_filter(np.where(im>0,im,ext),.93)
rgb=np.array(Image.open('work/finish.png'))
rgb[:,:,0]=np.clip(np.round((1-im)*255),0,255)
Image.fromarray(rgb).save('work/finish.png')
print('AO min',rgb[:,:,0].min(),'mean',rgb[:,:,0].mean())

