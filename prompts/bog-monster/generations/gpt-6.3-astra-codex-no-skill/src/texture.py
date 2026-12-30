import numpy as np
from scipy.ndimage import gaussian_filter as blur, map_coordinates as coords,maximum_filter1d,zoom
import os,random,sys,math,pickle,ctypes,time
from PIL import Image
from math import pi
from numpy.linalg import norm
clock=time.time()
np.seterr(invalid='raise',divide='raise')
size=2048
border=5
with open('work/sculpt.pkl','rb') as fp:bones,shapes=pickle.load(fp)
def f32(x):return np.ascontiguousarray(x,dtype=np.float32)
def units(x):return x/np.maximum(.00002,norm(x,axis=-1,keepdims=True))
def roll(g):return np.concatenate((g,g[:,:1]),1)
def field(g):
 p=g['p']
 u=np.roll(p,-1,axis=1)-np.roll(p,1,axis=1)
 v=np.gradient(p,axis=0)
 n=units(np.cross(u,v))
 if np.sum(n*(p-p.mean(axis=1,keepdims=True)))<0:n=-n
 return n
def alloc(d):
 rect=[]
 for i,g in enumerate(shapes):
  area=g['s']*d
  w,h=np.maximum(9,np.round(area)).astype(int)
  rect.append((i,int(w)+2*border,int(h)+2*border))
 skyline=np.zeros(size,dtype=np.int32)
 dims={}
 for i,w,h in sorted(rect,key=lambda r:-r[2]):
  if w>size or h>size:return None
  height=maximum_filter1d(skyline,w,mode='nearest',origin=-(w//2))[:size-w+1]
  x=int(np.argmin(height));y=int(height[x])
  if y+h>size:return None
  dims[i]=(x+border,y+border,w-border*2,h-border*2)
  skyline[x:x+w]=y+h
 return dims
def frame(g):
 p=g['p']
 t=g['mat']
 lens=norm(np.diff(roll(p),axis=1),axis=2)
 circum=lens.sum(axis=1)
 ns=norm(np.diff(p,axis=0),axis=2).mean(axis=1)
 g['h']=np.insert(np.cumsum(ns),0,0)
 g['h']/=g['h'][-1]
 g['u']=np.insert(np.cumsum(lens.mean(axis=0)),0,0)
 g['u']/=g['u'][-1]
 f=g.get('focus',1)
 if t=='body':f=1.25
 if t=='tail':f=.92
 if t in ['eye','white','pupil']:f=2.
 if t in ['moss','armor','teeth','claw']:f*=.82
 g['s']=np.array([circum.mean()*.60+circum.max()*.32,ns.sum()])*f
 g['n']=field(g)
for g in shapes:frame(g)
low,high=.1,5
for _ in range(11):
 d=(low+high)/2
 dims=alloc(d)
 if dims is not None:low=d;store=dims
 else:high=d
print('paint density',low,'space',sum(w*h for _,_,w,h in store.values())/size**2,store[0],flush=True)
uv=[]
for i,g in enumerate(shapes):
 x,y,w,h=store[i]
 uu,vv=np.meshgrid((x+.5+(w-1)*g['u'])/size,1-(y+.5+(h-1)*g['h'])/size)
 uv.append(np.stack([uu,vv],axis=-1))
with open('work/uv.pkl','wb') as f:pickle.dump(uv,f)
def grid(g,n,w,h):
 src=roll(g[n])
 iu=np.interp(np.linspace(0,1,w),g['u'],np.arange(len(g['u'])))
 iv=np.interp(np.linspace(0,1,h),g['h'],np.arange(len(g['h'])))
 v,u=np.meshgrid(iv,iu,indexing='ij')
 return np.stack([coords(S,[v,u],order=1,mode='nearest',output=np.float32) for S in src.transpose(2,0,1)],axis=2)
def occlusion():
 pts=[];tri=[];offset=0;px=[];nx=[]
 for i,g in enumerate(shapes):
  p=g['p'];m,n=p.shape[:2]
  pts.extend(p.reshape(-1,3))
  for j in range(m-1):
   for k in range(n):
    a=j*n+k+offset;b=j*n+(k+1)%n+offset
    tri.extend(((a,b,a+n),(a+n,b,b+n)))
  for j in [0,m-1]:
   a=offset+j*n
   for k in range(1,n-1):tri.append((a,a+k,a+k+1))
  offset+=n*m
  _,_,w,h=store[i]
  W,H=max(w//2,5),max(h//2,5)
  g['adim']=(H,W)
  px.append(grid(g,'p',W,H).reshape(-1,3));nx.append(grid(g,'n',W,H).reshape(-1,3))
 pts=f32(pts);tri=np.array(tri,dtype=np.int32)
 px=f32(np.vstack(px));nx=f32(units(np.vstack(nx)))
 vals=np.zeros(len(px),dtype='f')
 lib=ctypes.CDLL(os.path.abspath('work/ao.so'))
 ptr=lambda p:ctypes.c_void_p(p.ctypes.data)
 lib.shade(len(pts),ptr(pts),len(tri),ptr(tri),len(px),ptr(px),ptr(nx),ptr(vals))
 idx=0
 for g in shapes:
  h,w=g['adim']
  g['ao']=blur(vals[idx:idx+h*w].reshape(h,w),.83)
  idx+=h*w
 print('occlusion',time.time()-clock,flush=True)
occlusion()
exec(open('pigment.py').read())
color=np.zeros((size,size,3),np.uint8)
normal=np.zeros_like(color);normal[:]=(128,128,255)
rough=np.full((size,size),150,dtype=np.uint8)
def fill(dest,arr,x,y,w,h):
 b=border
 pad=((b,b),(b,b))+((0,0),)*(arr.ndim-2)
 dest[y-b:y+h+b,x-b:x+w+b]=np.pad(np.clip(arr,0,255).astype('uint8'),pad,'edge')
for i,g in enumerate(shapes):
 x,y,w,h=store[i]
 u,v=np.meshgrid(np.linspace(0,1,w,dtype='f'),np.linspace(0,1,h,dtype='f'))
 P=grid(g,'p',w,h);N=units(grid(g,'n',w,h))
 ao=g['ao'];ao=zoom(ao,(h/ao.shape[0],w/ao.shape[1]),order=1)
 al,hei,ro=paint(i,g,P,N,u,v,ao)
 # height field in design units, tangent Y points up, rows run down
 hei=hei+0*u
 du=np.gradient(P,axis=1);dv=np.gradient(P,axis=0)
 dh,ds=np.gradient(blur(hei,.53))
 dx=-ds/np.clip(norm(du,axis=2),.37,2.0)
 dy=dh/np.clip(norm(dv,axis=2),.37,2.0)
 nm=units(np.stack([np.clip(dx,-1,1),np.clip(dy,-1,1),np.ones_like(dx)],-1))
 al+=.46*(al-blur(al,(1.04,1.04,0)))
 fill(color,al,x,y,w,h);fill(normal,128+127*nm,x,y,w,h);fill(rough,255*(ro+0*u),x,y,w,h)
 if i%100==0:print(i,time.time()-clock,flush=True)
img=Image.fromarray
img(color).save('work/Bog_Paint.png',compress_level=3)
img(normal).save('work/Bog_Relief.png',compress_level=3)
img(rough).resize((size//2,size//2),Image.Resampling.BILINEAR).save('work/Bog_Sheen.png',compress_level=4)
print('bake',time.time()-clock,flush=True)
