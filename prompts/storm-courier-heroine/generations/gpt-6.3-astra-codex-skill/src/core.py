import numpy as np, math, os, sys, pickle, time
from scipy.interpolate import CubicHermiteSpline,PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw
from math import pi, sin,cos
from numpy import sin as sn,cos as cs, exp, sqrt,abs,minimum as mn,maximum as mx,clip
from numpy.linalg import norm
V=np.asarray
def unit(v): return v/mx(norm(v,axis=-1,keepdims=True),1e-10)
def dot(a,b):return np.sum(a*b,-1)
def spow(a,k):return np.where(abs(a)<1e-12,0.,np.sign(a)*abs(a)**k)
def smooth(a,b,x):
 t=clip((x-a)/(b-a),0.,1.)
 return t*t*(3-2*t)
def mix(a,b,f):return a+(b-a)*f
def herm(data,x=None,k=1,period=False):
 a=np.array(data,float)
 if x is None:x=np.arange(len(a))/(len(a)-1)
 if period: return CubicSpline(x,a,bc_type='periodic')
 return CubicHermiteSpline(x,a,k*np.gradient(a,x,axis=0))
def curve(data, k=.85, dist=3):
 a=V(data,float)
 l=np.r_[0,np.cumsum(norm(np.diff(a[:,:dist],axis=0),axis=1)**.8)]
 return herm(data,l/l[-1],k)
def arr(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),-1)
def clamp(x):return clip(x,0,1)
def col(a):
 if isinstance(a,str):
  return V(list(bytes.fromhex(a.strip('#'))),float)
 return V(a,float)
def tint(a,b,x):return mix(col(a),col(b),V(x)[...,None])
def dark(a,f):return col(a)*V(f)[...,None]
def line(x,c,w,aa=.002):return smooth(w+aa,w-aa,abs(x-c))
def gauss(x,c,w):return exp(-((x-c)/w)**2)
def paste(A,B,mask):return mix(A,B,clamp(mask)[...,None])
def rotate(p,t):
 x,y,z=np.moveaxis(p,-1,0)
 return arr(cs(t)*x-sn(t)*y,sn(t)*x+cs(t)*y,z)
def directions(p):
 a=np.gradient(p,axis=1); b=np.gradient(p,axis=0)
 return unit(np.cross(a,b))
def sun(n):return dot(n,V([-.34,-.51,-.79]))
def toon(n,shade=.78):
 l=sun(n)
 return (shade+(1-shade)*smooth(-.22,-.16,l))*(.975+.065*l)+.055*smooth(.82,.95,l)
def simple(c,shade=.78,edge=0,ends=0):
 def paint(u,v,p,n):
  b=toon(n,shade)
  if edge:b*=.44+.56*smooth(0,edge,mn(u,1-u))
  if ends:b*=.42+.58*smooth(0,ends,mn(v,1-v))
  return dark(c,b)
 return paint
def weight(name):
 if isinstance(name,str):return lambda p,u,v:{name:np.ones_like(u)}
 return name
def bend(a,b,t):return {a:1-t,b:t}
def chain(names,factors):
 d={names[0]:1}
 for k,t in enumerate(factors):
  d[names[k]]-=t; d[names[k+1]]=t
 return d
def sides(s):return '.L' if s==1 else '.R'
class Model:
 def __init__(self):
  self.ao=[];self.g=[];self.tiles=[];self.paths={};self.clay='clay' in sys.argv;self.dense='dense' in sys.argv;self.grp='Form';self.bone='Head';self.s=1
 def surface(self,name,fun,nu,nv,c,tex=None,w=None,flip=False,cyclic=True,caps=False,mirror=None,du=1):
  # Continuous patches sampled at two resolutions, the open seams share vertices.
  if mirror is None:mirror=self.s
  if w is None:w=self.bone
  factor=3 if self.dense else 1
  def steps(n):
   if isinstance(n,int):return np.linspace(0.,1.,n*factor+1)
   return np.interp(np.linspace(0.,len(n)-1,(len(n)-1)*factor+1),np.arange(len(n)),n)
  U=steps(nu);B=steps(nv)
  u,v=np.meshgrid(U,B)
  p=fun(u,v)
  assert p.shape==u.shape+(3,) and np.isfinite(p).all(),name
  h,r=u.shape
  weightmap=weight(w)(p,u,v)
  p=p*V([mirror,1,1])
  if cyclic:
   assert np.max(abs(p[:,0]-p[:,-1]))<.01,(name,np.max(abs(p[:,0]-p[:,-1])))
  idx=np.arange(h*(r-int(cyclic))).reshape(h,-1)
  if cyclic:idx=np.c_[idx,idx[:,0]]
  faces=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
  uv=np.stack([u,v],-1)
  uvf=np.stack([uv[:-1,:-1],uv[:-1,1:],uv[1:,1:],uv[1:,:-1]],-2).reshape(-1,4,2)
  if flip!=(mirror==1):
   faces=faces[:,::-1];uvf=uvf[:,::-1]
  crop=-1 if cyclic else None
  xyz=p[:,:crop].reshape(-1,3)
  ws={k:np.broadcast_to(a,u.shape)[:,:crop].flatten() for k,a in weightmap.items()}
  mask=False
  if isinstance(c,tuple) and len(c)==2 and callable(c[0]): c,mask=c
  if tex is None:
   if callable(c):tex=(80,80)
   else:tex=(12,12)
  if self.clay:tex=(4,4)
  reuse=(str(c),tex) if not callable(c) else None
  if reuse and reuse in self.paths: tile=self.paths[reuse]
  else:
   tile=len(self.tiles)
   tw,th=tex
   if self.clay:color=np.full((th,tw,3),186.)
   elif not callable(c):color=np.broadcast_to(col(c),(th,tw,3))
   else:
    # oversample the small patches for cleaner painted edges
    fac=2 if max(tw,th)<290 else 1
    ut,vt=np.meshgrid(np.linspace(0.,1.,tw*fac),np.linspace(0.,1.,th*fac))
    pt=fun(ut,vt)
    no=directions(pt)*(-1 if flip else 1)
    color=c(ut,vt,pt,no*V([mirror,1,1]))
    if fac==2:
     color=color.reshape(th,fac,tw,fac,3).mean((1,3))
     pt=pt.reshape(th,fac,tw,fac,3).mean((1,3))
     no=unit(no.reshape(th,fac,tw,fac,3).mean((1,3)))
    if 'fast' not in sys.argv:
     self.ao.append((len(self.g),tile,np.ascontiguousarray(pt*V([mirror,1,1]),'f'),np.ascontiguousarray(no*V([mirror,1,1]),'f')))
   self.tiles.append((name,np.uint8(clip(color+.5,0,255))))
   if reuse:self.paths[reuse]=tile
  self.g.append((self.grp,name,xyz,faces,uvf,ws,tile))
  # end caps as fans with edge colours
  for i,cap in enumerate((caps,caps) if isinstance(caps,bool) else caps):
   if not cap:continue
   j=(h-1)*i;ids=idx[j,:-1]; ev=uv[j]
   center=xyz[ids].mean(axis=0)
   ff=np.stack([np.arange(r-1),np.roll(np.arange(r-1),-1),np.full(r-1,r-1)],-1)
   uv0=np.stack([ev[:-1],ev[1:],(ev[:-1]+ev[1:])*.5],1)
   if (i==0)^(flip!=(mirror==1)):ff=ff[:,::-1];uv0=uv0[:,::-1]
   self.g.append((self.grp,name+' • finish',np.vstack([xyz[ids],center]),ff,uv0,{k:np.r_[a[ids],a[ids].mean()] for k,a in ws.items()},tile))
  return fun
 def loft(self,name,rows,nu,nv,c,tex=None,w=None,k=.84,deform=None,power=1,arc=None,caps=True,**kwargs):
  # cross sections (down, centre x,y, radii x,y, exponent, tilt)
  rows=np.array([list(row)+[power,0][len(row)-5:] for row in rows],float)
  f=herm(rows[:,1:],rows[:,0],k)
  z0=rows[0,0];z1=rows[-1,0]
  def fun(u,v):
   z=mix(z0,z1,v)
   x,y,a,b,e,d=np.moveaxis(f(z),-1,0)
   t=arc(u,v) if arc else (u-.5)*2*pi
   X=a*spow(sn(t),e);Y=-b*spow(cs(t),e)
   p=arr(x+X*cs(d),y+Y,z-X*sn(d))
   if deform:p=deform(p,t,u,v)
   return p
  return self.surface(name,fun,nu,nv,c,tex,w,cyclic=not bool(arc),caps=caps,**kwargs)
 def blob(self,name,center,r,c,nu=10,nv=6,tex=None,w=None,rot=None,power=1,**kwargs):
  def fun(u,v):
   lat=(v-.5)*pi;lon=(u-.5)*2*pi
   p=spow(arr(sn(lon)*cs(lat),-cs(lon)*cs(lat),sn(lat)),power)*V(r)
   if rot is not None:p=p@V(rot).T
   return p+V(center)
  return self.surface(name,fun,nu,nv,c,tex,w,caps=False,**kwargs)
 def tube(self,name,path,c,nu=6,nv=None,tex=None,w=None,axis=None,normal=None,k=.84,caps=True,power=1,mod=None,**kwargs):
  # path of xyz,radius, optional thickness and normal xyz
  d=V(path,float)
  if d.shape[1]==4:d=np.c_[d,d[:,3]]
  f=curve(d,k)
  if nv==None:nv=max(2,round((len(path)-1)*1.45))
  if axis is None and normal is None and d.shape[1]==5:
   dirs=unit(np.diff(d[:,:3],axis=0))
   axis=np.eye(3)[np.argmin(abs(dirs).max(0))]
  def fun(u,v):
   pv=f(v); tangent=unit(f(v,1)[...,:3])
   if axis is not None:
    b=unit(np.cross(V(axis),tangent)); a=unit(np.cross(tangent,b))
   else:
    a=unit(np.cross(tangent,V(normal) if normal is not None else pv[...,5:8])); b=unit(np.cross(a,tangent))
   ang=2*pi*(u-.5)
   l=spow(sn(ang),power)*pv[...,3];q=spow(cs(ang),power)*pv[...,4]
   if mod:l,q=mod(l,q,u,v)
   return pv[...,:3]+a*l[...,None]+b*q[...,None]
  return self.surface(name,fun,nu,nv,c,tex,w,caps=caps,**kwargs)
 def pipe(self,name,path,r,c,nu=5,nv=None,**kw):return self.tube(name,[(*p,r) for p in path],c,nu,nv,**kw)
 def save(self):
  print('tiles',len(self.tiles),'size',sum(a.size//3 for _,a in self.tiles),'tris',sum(len(f)*(f.shape[1]-2) for _,_,_,f,*_ in self.g))
  for key in dict.fromkeys(x[0] for x in self.g): print(key,sum(len(f)*(f.shape[1]-2) for g,_,_,f,*_ in self.g if g==key))
  if self.ao:
   import occlusion
   occlusion.bake(self)
  # bin pack texture atlas
  border=5
  inds=sorted(range(len(self.tiles)),key=lambda i:-max(self.tiles[i][1].shape[:2]))
  for size in ([512,1024,2048] if self.clay else [2048,3072,4096]):
   space=np.zeros(size,int);loc={}
   for i in inds:
    tile=self.tiles[i][1];h,w=tile.shape[:2];rot=h<w
    if rot:w,h=h,w
    ww=w+2*border;hh=h+2*border
    xx=np.r_[0,np.nonzero(space[:-1]!=space[1:])[0]+1]
    xx=xx[xx<=size-ww]
    best=min((space[x:x+ww].max(),x) for x in xx)
    y,x=best
    if y+hh>size:break
    space[x:x+ww]=y+hh;loc[i]=(x+border,y+border,w,h,rot)
   else:break
  assert len(loc)==len(inds),'atlas too small'
  atlas=np.zeros((size,size,3),np.uint8)+35
  for i,(x,y,w,h,rot) in loc.items():
   a=self.tiles[i][1]
   if rot:a=a.transpose(1,0,2)
   atlas[y-border:y+h+border,x-border:x+w+border]=np.pad(a,((border,border),(border,border),(0,0)),mode='edge')
  print('atlas resolution',size,'usage',max(space),flush=True)
  Image.fromarray(atlas).save('art/Painted.png',compress_level=4)
  groups={}
  for g,name,xyz,faces,uvf,ws,tile in self.g:
   x,y,w,h,rot=loc[tile]
   if rot:uvf=uvf[...,::-1]
   uvf=(uvf*V([w-1,h-1])+V([x+.5,y+.5]))/size
   uvf[...,1]=1-uvf[...,1]
   groups.setdefault(g,[]).append((name,xyz.tolist(),faces.tolist(),uvf.reshape(-1,2).tolist(),{k:a.tolist() for k,a in ws.items()}))
  with open('art/model.bin','wb') as fp:pickle.dump(groups,fp,protocol=4)
M=Model()
loft=M.loft;surface=M.surface;blob=M.blob;tube=M.tube;pipe=M.pipe
