import numpy as np
from PIL import Image
from scipy import ndimage as nd
class CV:
 INTER_CUBIC=2;BORDER_REPLICATE=0;INTER_AREA=1;COLOR_RGB2GRAY=1
 def setNumThreads(self,*x):pass
 def imread(self,f):return np.array(Image.open(f).convert('RGB'))[:,:,::-1]
 def imwrite(self,f,a):Image.fromarray(a[:,:,::-1]).save(f,compress_level=3)
 def resize(self,img,size,interpolation=2):
  if np.issubdtype(img.dtype,np.floating):return np.asarray(Image.fromarray(img.astype(np.float32)).resize(tuple(size),Image.Resampling.BICUBIC))
  return np.asarray(Image.fromarray(img).resize(tuple(size),Image.Resampling.LANCZOS))
 def remap(self,img,x,y,*args,**kw):return np.stack([nd.map_coordinates(img[:,:,k],(y,x),order=1,mode='nearest') for k in range(3)],-1)
 def dilate(self,H,kernel,anchor):return nd.maximum_filter1d(H,kernel.size,axis=1,origin=-(kernel.size//2))
 def GaussianBlur(self,img,ksize,sigma):return nd.gaussian_filter(img,sigma)
 def cvtColor(self,img,n):return img[:,:,0]*.3+img[:,:,1]*.59+img[:,:,2]*.11
 def Sobel(self,img,k,x,y):return nd.sobel(img,axis=x)
cv2=CV()
