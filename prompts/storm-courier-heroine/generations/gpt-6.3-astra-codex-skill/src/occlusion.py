import ctypes as ct
import numpy as np
from scipy.ndimage import gaussian_filter
lib=ct.CDLL('./contact.so')
def ptr(a):return ct.c_void_p(a.ctypes.data)
def bake(M):
 from core import smooth,mix,mn,mx
 tris=[];ids=[]
 for j,(g,name,V,F,*_) in enumerate(M.g):
  if '• finish' in name:continue
  f=F[:,[0,1,2,0,2,3]].reshape(-1,3)
  tris.append(V[f]);ids.extend([j]*len(f))
 tr=np.ascontiguousarray(np.vstack(tris),'f')
 ii=np.ascontiguousarray(ids,np.int32)
 lib.setup(len(ii),ptr(tr),ptr(ii))
 for j,tile,p,n in M.ao:
  g,name=M.g[j][:2]
  a,b=M.tiles[tile]
  h,w=b.shape[:2]
  if g.startswith("16") or h*w<1000 or name.startswith('Sling'):continue
  result=np.empty((h,w,3),'f')
  lib.bake(h*w,ptr(p),ptr(n),j,12,ptr(result))
  ao,ink,sha=np.moveaxis(gaussian_filter(result,(.95,.95,0)),-1,0)
  hair=g[:2] in ['10','11','12']
  occ=.25*ao+.12*smooth(.29,.44,ao)+.31*smooth(.12,.6,ink)+.09*smooth(.21,.33,sha)
  if hair:occ=occ*.69+.26*smooth(.19,.42,ink)+.07*smooth(.12,.31,sha)
  if g[:2]=='01':occ=.18*ao+.25*smooth(.27,.45,ink)+.09*smooth(.12,.18,sha)
  if name=='Cheeks':
   x,y,z=np.moveaxis(p,-1,0)
   occ*=.04+.96*mx(smooth(101,89,z),smooth(23,33,abs(x)))
  M.tiles[tile]=(a,np.uint8(np.clip(b*(1-occ[...,None])+.5,0,255)))
