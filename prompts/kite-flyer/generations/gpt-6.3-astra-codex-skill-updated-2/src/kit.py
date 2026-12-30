import math, numpy as np, sys, pickle
from math import cos,sin,pi,sqrt,radians,atan2,exp
from PIL import Image, ImageDraw,ImageColor
from scipy.interpolate import CubicSpline, PchipInterpolator
from collections import defaultdict
tau=2*pi
A=lambda *a:np.array(a,dtype=float)
unit=lambda a: np.asarray(a)/max(1.e-9,np.linalg.norm(a))
lerp=lambda a,b,t:a+(b-a)*t
def clamp(x):return min(1,max(0,x))
def smooth(a,b,x):
 t=clamp((x-a)/(b-a));return t*t*(3-2*t)
def wt(a,b,t):
 t=clamp(t)
 if t<.0001:return a
 if t>.9999:return b
 if isinstance(a,str):a={a:1}
 if isinstance(b,str):b={b:1}
 return {n:a.get(n,0)*(1-t)+b.get(n,0)*t for n in a.keys()|b.keys()}
def ramp(stops,t):
 for (x,a),(y,b) in zip(stops,stops[1:]):
  if t<y:return wt(a,b,(t-x)/(y-x))
 return stops[-1][1]
def signpow(x,v):return np.sign(x)*abs(x)**v
def sample(P,n=8):
 p=np.array(P,float);a=np.arange(len(p))
 return CubicSpline(a,p,bc_type='natural')(np.linspace(0,len(p)-1,n))
def rgb(h):return ImageColor.getrgb('#'+h) if isinstance(h,str) else tuple(map(int,h))
def mix(a,b,t):return tuple(map(round,lerp(np.array(rgb(a)),np.array(rgb(b)),t)))
def path(P):
 if isinstance(P,str):return np.array([float(x) for x in P.replace(',',' ').split()]).reshape(-1,2)
 return np.array(P,float)
tiles={}
class Tile:
 def __init__(self,n,w,h,col='ffffff',box=None,scale=2):
  self.n=n; self.w=w; self.h=h;self.s=scale;self.box=box or (0,0,w,h)
  self.im=Image.new('RGB',(w*scale,h*scale),rgb(col));self.d=ImageDraw.Draw(self.im)
  tiles[n]=self
 def load(self,ar):
  self.im=Image.fromarray(ar).resize(self.im.size,Image.Resampling.LANCZOS)
  self.d=ImageDraw.Draw(self.im);return self
 def uv(self,x,y):
  a,b,c,d=self.box
  return (x-a)/(c-a),(y-b)/(d-b)
 def pts(self,P):
  p=path(P);a,b,c,d=self.box
  return [tuple(x) for x in np.rint((p-(a,b))*A(self.w*self.s/(c-a),self.h*self.s/(d-b))).astype(int)]
 def poly(self,c,P):
  self.d.polygon(self.pts(P),fill=rgb(c));return self
 def dot(self,c,x,y,rx,ry=None):
  ry=ry or rx;self.d.ellipse(self.pts([(x-rx,y-ry),(x+rx,y+ry)]),fill=rgb(c));return self
 def line(self,c,w,P,curve=False):
  if curve:P=sample(path(P),32)
  self.d.line(self.pts(P),fill=rgb(c),width=max(1,round(w*self.s*self.w/(self.box[2]-self.box[0]))),joint='curve');return self
 def slash(self,c,P,W,steps=22):
  p=path(P);p=sample(p,steps);w=np.interp(np.linspace(0,1,steps),np.linspace(0,1,len(W)),W)
  t=np.gradient(p,axis=0);d=np.stack([-t[:,1],t[:,0]],1);d*=.5*w[:,None]/np.maximum(1e-8,np.linalg.norm(d,axis=1)[:,None])
  return self.poly(c,np.vstack((p+d,(p-d)[::-1])))
 def grad(self,cs,horiz=False):
  ar=np.zeros((self.h*self.s,self.w*self.s,3),'u1');xx=np.linspace(0,1,ar.shape[int(horiz)])
  for i in range(3):
   z=np.interp(xx,[x for x,c in cs],[rgb(c)[i] for x,c in cs])
   ar[:,:,i]=z if horiz else z[:,None]
  return self.load(ar)
 def final(self):return self.im.resize((self.w,self.h),Image.Resampling.LANCZOS)
def palette(n):
 if isinstance(n,Tile):return n.n
 if n not in tiles:Tile(n,8,8,n,scale=1)
 return n
def atlas():
 size=2048;p=5
 ar=np.zeros((size,size,3),'u1');ar[:]=[39,26,34]
 height=np.zeros(size,int);mapping={}
 for n,t in sorted(tiles.items(),key=lambda k:-max(k[1].w,k[1].h)):
  w,h=t.w+2*p,t.h+2*p
  yvals=np.lib.stride_tricks.sliding_window_view(height,w).max(1);x=int(yvals.argmin());y=int(yvals[x])
  if y+h>size:raise ValueError(f'Atlas overflow: {n}, {y+h}')
  ar[y:y+h,x:x+w]=np.pad(np.asarray(t.final()),[(p,p),(p,p),(0,0)],mode='edge')
  height[x:x+w]=y+h;mapping[n]=(A(x+p,y+p),A(t.w,t.h))
 print('atlas',len(tiles),height.max(),int(height.mean()))
 Image.fromarray(ar).save('work/Kite.png')
 return ar,mapping
parts={}
class Mesh:
 def __init__(self,name,bone):
  self.name=name;self.bone=bone;self.V=[];self.W=[];self.F=[];self.U=[];self.T=[];self.ink=[];self.co=[];parts[name]=self
 def v(self,p,b=None):
  b=b if b is not None else self.bone
  if callable(b):b=b(*p)
  if isinstance(b,str):b={b:1.}
  if len(b)>4:b=dict(sorted(b.items(),key=lambda item:-item[1])[:4])
  tot=sum(b.values());self.W.append({k:float(v/tot) for k,v in b.items() if v/tot>.00001})
  self.V.append(np.asarray(p,float))
  return len(self.V)-1
 def f(self,ids,t,uv=None,ink=0,flip=False):
  ids=list(map(int,ids));uv=list(uv) if uv is not None else [(.5,.5)]*len(ids)
  if flip:ids.reverse();uv.reverse()
  self.F.append(ids);self.T.append(palette(t));self.U.append(uv);self.ink.append(ink)
 def grid(self,ids,t,ink=0,closed=False,flip=False,uv=None,cap=None,capink=None):
  rows,cols=len(ids),len(ids[0]);n=cols if closed else cols-1
  uv=uv or (lambda i,j:(i/n,j/(rows-1)))
  for j in range(rows-1):
   for i in range(n):
    k=(i+1)%cols
    tx=t(i,j) if callable(t) else t
    if tx is None:continue
    self.f([ids[j][i],ids[j][k],ids[j+1][k],ids[j+1][i]],tx,[uv(i,j),uv(i+1,j),uv(i+1,j+1),uv(i,j+1)],ink(i,j) if callable(ink) else ink,flip)
  if cap:
   if not isinstance(cap,tuple):cap=(cap,cap)
   for j,c in enumerate(cap):
    if c:self.f(ids[-1 if j else 0],c,ink=ink if capink is None else capink,flip=flip^(j==0))
  return ids
 def outline(self):
  V=np.array(self.V);N=np.zeros_like(V);R=np.zeros(len(V));ids={}
  for f,r in zip(self.F,self.ink):
   if not r:continue
   p=V[f];n=unit(np.cross(p[2]-p[0],p[-1]-p[1]) if len(f)==4 else np.cross(p[1]-p[0],p[2]-p[0]))
   for i in f:
    N[i]+=n;R[i]=max(r,R[i])
  gain={1:1.23,2:1.0,3:1.10,4:1.52,5:1.55,6:1.51,7:1.53,8:1.4,9:1.85,10:1.42,11:1.65,12:1.7,13:1.64}
  R*=gain[int(self.name[:2])] if self.name[:2].isdigit() else 1.4
  old=len(self.F)
  for j in range(old):
   if not self.ink[j]:continue
   face=[]
   for i in self.F[j]:
    if i not in ids:ids[i]=self.v(V[i]+unit(N[i])*R[i],self.W[i])
    face.append(ids[i])
   self.f(face,'160f16',flip=True)
  self.co=[0]*old+[1]*(len(self.F)-old)
 def export(self,mapping):
  U=[]
  for n,u in zip(self.T,self.U):
   a,b=mapping[n];u=(a+b*np.array(u))/2048;u[:,1]=1-u[:,1]
   U.append(u.tolist())
  return (np.array(self.V), self.F, U, self.W, self.co)
def loft(m,rows,tx,ink=0,n=16,b=None,pow=1,cap=None,flip=False,**kw):
 ids=[]
 for j,row in enumerate(rows):
  z,x,y,rx,ry,*r=row
  ring=[]
  for i in range(n):
   a=tau*i/n;px=signpow(sin(a),r[0] if r else pow);py=-signpow(cos(a),r[0] if r else pow)
   ring.append(m.v((x+rx*px,y+ry*py,z),b))
  ids.append(ring)
 return m.grid(ids,tx,ink,True,flip,cap=cap,**kw)
def tube(m,path,r,c,n=7,ink=0,b=None,ref=(0,-1,0),cap=True,flip=False,**kw):
 P=np.asarray(path,float);tang=np.gradient(P,axis=0);ids=[]
 for j,(p,d) in enumerate(zip(P,tang)):
  d=unit(d);a=unit(np.cross(d,ref));up=np.cross(a,d);v=r if np.isscalar(r) else r[j]
  if not np.isscalar(v):v,h=v
  else:h=v
  ids.append([m.v(p+a*sin(tau*i/n)*v+up*cos(tau*i/n)*h,b) for i in range(n)])
 return m.grid(ids,c,ink,True,flip,cap=c if cap is True else cap,**kw)
def make():
 for m in parts.values():m.outline()
 tex,mp=atlas()
 res={k:m.export(mp) for k,m in parts.items()}
 pickle.dump(res,open('work/mesh','wb'))
 tri=[]
 for k,(V,F,U,W,co) in res.items():
  count=0;before=len(tri)
  for f,u,c in zip(F,U,co):
   a=np.column_stack((V[f],u))
   if not c:count+=len(f)-2
   for j in range(2,len(f)):tri.append(a[[0,j-1,j]])
  print(k,'paint',count,'total',len(tri)-before)
 print('Total',len(tri));return np.array(tri),tex
