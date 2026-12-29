from draft import *
import time
from scipy.ndimage import distance_transform_edt as edt
def improve():
 # soften overlapping volumes at knuckles, palm and ankle
 from scipy.spatial import cKDTree
 for group in ['leg.L','leg.R','hand.L','hand.R']:
  sub=[p for p in parts if p.soft==group]
  for a in sub:
   other=np.vstack([b.p for b in sub if b!=a]);no=np.vstack([b.n for b in sub if b!=a])
   dst,idx=cKDTree(other).query(a.p,5)
   data=no[idx]
   dp=np.sum(a.n[:,None]*data,-1)
   weight=G(dst/(10 if group.startswith('leg') else 6))*sm((dp+.71)/.75)
   a.n=unit(a.n+.72*np.sum(broad(weight)*data,axis=1))
def pack(size,pad=4):
 for a in parts:
  m=a.mat
  if m=='kilt':a.dim*=A([.36 if a.info!=-1 else .51,.84 if a.info!=-1 else .7])
  if m=='skin':a.dim*=A([1.23,1.2])
  if m in ('brow','face','nose','lip','eye','lid'):a.dim*=1.17
  if m in ('finger','nail','arm','foot','leg'):a.dim*=1.18
  if m=='sash':a.dim*=A([1,1])
  if m in ('stud','horn','iron','keeper','wrap','shield','belt'):a.dim*=.89
 def attempt(f):
  heights=np.zeros(size,np.int32)
  for a in sorted(parts,key=lambda x:max(x.dim),reverse=True):
   dx,dy=np.maximum(6,np.ceil(a.dim*f).astype(int))
   w,h=sorted([dx+2*pad,dy+2*pad])
   if max(w,h)>size:return False
   from scipy.ndimage import maximum_filter1d
   top=maximum_filter1d(heights,w,mode='nearest')[w//2:w//2+size-w+1]
   x=int(np.argmin(top));y=top[x]
   if y+h>size:return False
   heights[x:x+w]=y+h
   a.box=(x+pad,y+pad,dx,dy,dx>dy)
  return True
 lo=.15;hi=2.
 for _ in range(14):
  k=(lo+hi)*.5
  if attempt(k):lo=k
  else:hi=k
 assert attempt(lo)
 print('factor',lo,'coverage',sum(a.box[2]*a.box[3] for a in parts)/size**2)
 for a in parts:
  x,y,w,h,r=a.box
  uv=a.uv*[w-1,h-1]
  if r:uv=uv[...,::-1]
  a.st=uv+[x,y]
def pixels(a):
 x,y,w,h,r=a.box
 uv=a.uv*[w-1,h-1]
 iv=np.concatenate((uv,np.zeros_like(uv[...,:1])),axis=2)
 z,fid,bc=raster(iv.reshape(-1,3),np.arange(iv.shape[0]*3).reshape(-1,3),w,h)
 # interior slots for tears are dilated with adjacent paint
 if (fid<0).any():
  yj,xj=edt(fid<0,return_distances=False,return_indices=True)
  fid=fid[yj,xj];bc=bc[yj,xj]
 face=a.faces[fid]
 def ip(data):return np.sum(data[face]*bc[...,None],-2)
 p=ip(a.p);n=unit(ip(a.n))
 # axis fractions
 u,v=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h))
 return p,n,u,v
def ao(samples=40):
 verts,norm,faces,material,uv=geometry()
 p=np.empty((sum(a.box[2]*a.box[3] for a in parts),3),np.float32)
 n=np.empty_like(p)
 k=0
 for a in parts:
  pos,nor,*_=pixels(a)
  count=pos.size//3
  a.slice=slice(k,k+count)
  p[a.slice]=pos.reshape(-1,3);n[a.slice]=nor.reshape(-1,3);k+=count
 center=A([0,0,350]);p-=center
 S=1280;scale=1.37
 occ=np.zeros(len(p),np.float32)
 ptr=lambda ar:ctypes.c_void_p(ar.ctypes.data)
 for i in range(samples):
  rot=np.ascontiguousarray(look(i*137.507765,np.degrees(np.arcsin((i+.5)*2/samples-1))),np.float32)
  coords=(verts-center)@rot.T*[scale,scale,1]+[S/2,S/2,0]
  z=raster(coords,faces,S,S,True)
  lib.accum(len(p),S,ptr(z),ptr(p),ptr(n),ptr(rot),ptr(occ),ctypes.c_float(scale),ctypes.c_float(4/samples))
 return occ
if __name__=='__main__':
 build();improve();pack(2048)
 for a in parts:
  if max(a.dim)>355 or a.mat in ('eye','brow','nose','lip'):print(a.name,a.box)
 t=time.time()
 occ=ao(64)
 print(time.time()-t,'s',len(occ),occ.mean(),occ.max())
 np.save('work/ao',occ)
