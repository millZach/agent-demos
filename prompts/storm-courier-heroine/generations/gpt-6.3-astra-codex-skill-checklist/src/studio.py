import numpy as np,math,os,sys,pickle,ctypes
import painter as cv2
from math import pi,cos,sin,sqrt,atan2
from collections import defaultdict
from functools import lru_cache
A=lambda x:np.array(x,dtype=float)
X,Y,Z=np.eye(3)
def norm(x): return x/max(1.e-8,np.linalg.norm(x))
def mix(a,b,t): return a*(1-t)+b*t
def sat(v):return min(1.,max(0.,v))
def ramp(a,b,v):return sat((v-a)/(b-a))
def sp(x,n):return math.copysign(abs(x)**n,x)
def crv(path,k=4):
 p=A(path);p=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]])
 r=[]
 for i in range(1,len(p)-2):
  a,b,c,d=p[i-1:i+3]
  for t in np.arange(k)/k:
   r.append(b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))))
 return np.array(r+[p[-2]])
def rgb(c): return tuple(bytes.fromhex(c.strip('#'))) if isinstance(c,str) else tuple(np.int32(c).tolist())
def shade(c,s):return np.clip(A(rgb(c))*s,0,255).astype(np.uint8)
def blend(a,b,v):return mix(A(rgb(a)),A(rgb(b)),v)
ink="16151c"; deep='0c161c'
tiles=[]
class Paint:
 def __init__(self,w,h,c,bounds=(0,0,1,1)):
  self.w=w;self.h=h;self.L,self.T,self.R,self.B=bounds;self.factor=2
  self.coords=A([self.L,self.T]);self.ratio=A([w/(self.R-self.L),h/(self.B-self.T)])
  self.pic=np.zeros((h*2,w*2,3),np.uint8);self.pic[:]=rgb(c);tiles.append(self)
 def grid(self):
  y,x=np.mgrid[0:self.h*2,0:self.w*2]
  return self.L+(x+.5)/self.ratio[0]/2,self.T+(y+.5)/self.ratio[1]/2
 def gradient(self,stops,axis=1):
  a=self.grid()[axis];s,c=zip(*stops)
  for i,g in enumerate(zip(*(rgb(x) for x in c))):self.pic[:,:,i]=np.interp(a,s,g)
  return self
 def tint(self,c,k):self.pic[:]=mix(self.pic,A(rgb(c)),np.clip(k,0,1)[:,:,None]);return self
 def pts(self,p):return np.rint((A(p)-self.coords)*self.ratio*2-.5).astype(np.int32)
 def poly(self,c,*p):cv2.fillPoly(self.pic,[self.pts(p)],rgb(c),lineType=16);return self
 def line(self,c,w,*p,curve=True):
  if len(p)>=3 and curve:p=crv(p,8)
  cv2.polylines(self.pic,[self.pts(p)],False,rgb(c),max(1,round(w*2)),lineType=16);return self
 def oval(self,c,x,y,rx,ry=None):
  cv2.ellipse(self.pic,tuple(self.pts([x,y])),tuple(np.rint(self.ratio*2*[rx,rx if ry is None else ry]).astype(int)),0,0,360,rgb(c),-1,lineType=16);return self
 def UV(self,u,v):return [(u-self.L)/(self.R-self.L),(v-self.T)/(self.B-self.T)]
@lru_cache(None)
def flat(c):return Paint(21,21,c)
def atlas(sz=2048):
 # bottom-left skyline packing with bleed around all islands
 out=np.zeros((sz,sz,3),np.uint8);out[:]=rgb(ink)
 height=np.zeros(sz,dtype=int);pad=6
 for tile in sorted(tiles,key=lambda t:-t.h):
  w,h=tile.w+2*pad,tile.h+2*pad
  win=np.lib.stride_tricks.sliding_window_view(height,w).max(1)
  x=win.argmin();y=win[x]
  if y+h>sz:raise ValueError(('Atlas overflow',y+h,sum(t.w*t.h for t in tiles)))
  height[x:x+w]=y+h;tile.pos=A([x+pad,y+pad])
  out[y:y+h,x:x+w]=cv2.copyMakeBorder(cv2.resize(tile.pic,(tile.w,tile.h),interpolation=3),pad,pad,pad,pad,cv2.BORDER_REPLICATE)
 print('Atlas',len(tiles),'tiles,',height.max(),'rows')
 return out
# weight distributions
def wdict(w):
 if isinstance(w,dict):return w
 return {w:1.}
def wm(a,b,t):
 if t<=0:return wdict(a)
 if t>=1:return wdict(b)
 r=defaultdict(float)
 for n,x in wdict(a).items():r[n]+=x*(1-t)
 for n,x in wdict(b).items():r[n]+=x*t
 return dict(r)
def wf(z,*keys):
 if z<=keys[0][0]:return wdict(keys[0][1])
 for (v,a),(u,b) in zip(keys,keys[1:]):
  if z<=u:return wm(a,b,(z-v)/(u-v))
 return wdict(keys[-1][1])
class Group:
 def __init__(self):
  self.ink=set();self.verts=[];self.faces=[];self.tex=[];self.weights=[];self.keys={}
 def add(self,p,w,keys=None):
  i=len(self.verts);self.verts.append(p);self.weights.append(wdict(w))
  if keys:
   for k,v in keys.items():self.keys.setdefault(k,{})[i]=v
  return i
 def f(self,ind,tex,uv=None):
  if isinstance(tex,str):tex=flat(tex)
  self.faces.append(list(ind));self.tex.append((tex,uv if uv is not None else [[.5,.5]]*len(ind)))
 def asdict(self,sz):
  uv=[(A(u)*[t.w,t.h]+t.pos)/sz for t,u in self.tex]
  return dict(ink=self.ink,verts=A(self.verts),faces=self.faces,uv=uv,weights=self.weights,keys=self.keys)
groups=defaultdict(Group)
group="Body"
def setgroup(g):
 global group
 group=g
def mesh(points,faces,tex,w,uv=None,flip=False,edge=0,key=None,edgecolor=deep,edgevec=None,edgefaces=None):
 pts=A(points)
 G=groups[group];begin=len(G.verts)
 if isinstance(tex,str):tex=flat(tex)
 for i,p in enumerate(pts):
  G.add(p,w(p,i) if callable(w) else w,key(p,i) if key else None)
 for j,F in enumerate(faces):
  f=list(F)
  t=tex(j) if callable(tex) else tex
  u=uv(f,j) if callable(uv) else [uv[i] for i in f] if uv is not None else None
  if flip:f=f[::-1];u=u[::-1] if u is not None else None
  G.f([i+begin for i in f],t,u)
 if edge:
  if edgevec is None:
   ns=np.zeros_like(pts)
   for f in faces:
    a,b,c=pts[f[0]],pts[f[1]],pts[f[-1]]
    v=norm(np.cross(b-a,c-a))
    ns[list(f)]+=v
   ns=ns/np.maximum(1.e-7,np.linalg.norm(ns,axis=1,keepdims=True))*(-1 if flip else 1)
  else:ns=A(edgevec)
  start=len(G.verts)
  for i,p in enumerate(pts):
   e=edge(p,i) if callable(edge) else edge
   G.add(p+ns[i]*e,G.weights[begin+i],{k:v[begin+i]+ns[i]*e for k,v in G.keys.items() if begin+i in v})
  G.ink.update(range(len(G.faces),len(G.faces)+len(edgefaces if edgefaces is not None else faces)))
  for f in (edgefaces if edgefaces is not None else faces):G.f([i+start for i in (f if flip else f[::-1])],edgecolor)
 return begin
def grid(rows,tex,w,uv=None,closed=True,caps=True,flip=False,edge=.65,key=None,capcolor=None,**kwargs):
 m,n=len(rows),len(rows[0]);pts=A(rows).reshape((-1,3));faces=[];us=[]
 for j in range(m-1):
  for i in range(n if closed else n-1):
   b=(i+1)%n;faces.append([j*n+i,j*n+b,(j+1)*n+b,(j+1)*n+i])
   if uv is not None:us.append([uv[j][i],uv[j][i+1],uv[j+1][i+1],uv[j+1][i]])
 count=len(faces)
 if caps:
  faces.extend([list(range(n))[::-1],list(range((m-1)*n,m*n))])
  if uv is not None:us.extend([[[.5,.01]]*n,[[.5,.99]]*n])
 def texfn(j):return tex if j<count or capcolor is None else capcolor
 return mesh(pts,faces,texfn,w,(lambda f,j:us[j]) if us else None,flip,edge,key,**kwargs)
def lathe(prof,tex,w,n=16,edge=.68,power=1,caps=True,flip=False,deform=None,uvfn=None,**kw):
 # (z, radiusX, radiusY, centerY, centerX) positive z down
 rows=[];uv=[]
 for j,row in enumerate(prof):
  z,rx,ry,y,x=(list(row)+[0,0])[:5]
  r=[];us=[]
  for i in range(n+1):
   u=i/n;a=(u-.5)*2*pi
   p=A([x+rx*sp(sin(a),power),y-ry*sp(cos(a),power),z])
   if deform:p=deform(p,a,j)
   if i<n:r.append(p)
   us.append(uvfn(p,a,j) if uvfn else [u,(z-prof[0][0])/(prof[-1][0]-prof[0][0])])
  rows.append(r);uv.append(us)
 return grid(rows,tex,w,uv,caps=caps,flip=flip,edge=edge,**kw)
def tube(path,tex,w,n=8,edge=.45,axis=None,side=None,sub=1,flip=False,caps=True,power=1,uvfn=None,phase=0,deform=None,**kw):
 # axis = preferred local width, side = direction of viewer. CCW looking along path in design coords
 path=crv(path,sub) if sub>1 else A(path)
 rows=[];uv=[];last=None
 for j,item in enumerate(path):
  p=item[:3];rw=item[3];rd=item[4] if len(item)>4 else rw
  d=norm(path[min(j+1,len(path)-1),:3]-path[max(j-1,0),:3])
  if side is not None:
   front=side(p,j) if callable(side) else A(side)
   U=norm(np.cross(d,front))
  elif axis is not None:
   ax=axis(p,j) if callable(axis) else A(axis)
   U=norm(ax-d*np.dot(d,ax))
  elif last is not None:U=norm(last-d*np.dot(d,last))
  else:U=norm(np.cross(d,X if abs(d[0])<.8 else Y))
  if last is not None and U@last<0:U=-U
  V=np.cross(d,U);last=U
  row=[];us=[]
  for i in range(n+1):
   a=(i/n-.5)*2*pi+phase
   q=p+U*sp(sin(a),power)*rw-V*sp(cos(a),power)*rd
   if deform:q=deform(q,a,j)
   if i<n:row.append(q)
   us.append(uvfn(q,a,j) if uvfn else [i/n,j/(len(path)-1)])
  rows.append(row);uv.append(us)
 return grid(rows,tex,w,uv,edge=edge,flip=flip,caps=caps,**kw)
def line(path,r,c,w,n=5,edge=0,sub=1,**kw):tube([(*p,r) for p in path],c,w,n,edge,sub=sub,**kw)
def ball(p,scale,tex,w,n=10,k=5,edge=.36,basis=None,**kw):
 if np.isscalar(scale):scale=(scale,)*3
 def deform(q,a,j):return A(p)+(q*A(scale))@(np.eye(3) if basis is None else basis)
 return lathe([(sin(a),cos(a),cos(a))for a in np.linspace(-1.4,1.4,k)],tex,w,n=n,edge=edge,deform=deform,**kw)
def output(sz=2048,save=False):
 img=atlas(sz)
 objects={g:m.asdict(sz) for g,m in groups.items()}
 if "trim" in sys.argv:
  from trim import cut
  objects=cut(objects)
 counts={g:sum(len(f)-2 for f in m['faces']) for g,m in objects.items()}
 print('Triangles',counts,sum(counts.values()))
 if save:
  cv2.imwrite('maps/Courier.png',img[:,:,::-1])
  with open('model.bin','wb')as f:pickle.dump(objects,f,protocol=4)
 return img,objects
def draw(data,yaw=0,pitch=0,W=520,H=920,cen=(0,0,440),s=1,res=2,pose={},choose=None,bg='dedddd'):
 tex,objects=data
 out=np.zeros((H*res,W*res,3),np.uint8);out[:]=rgb(bg);depth=np.full(out.shape[:2],1.e8,'f')
 a,b=np.deg2rad([yaw,pitch]);R=A([[cos(a),sin(a),0],[-sin(a)*sin(b),cos(a)*sin(b),cos(b)],[-sin(a)*cos(b),cos(a)*cos(b),-sin(b)]])
 render=ctypes.CDLL('./raster.so').raster
 ptr=lambda a:ctypes.c_void_p(a.ctypes.data)
 for name,m in objects.items():
  if choose and name not in choose:continue
  v=m['verts'].copy()
  for k,f in pose.items():
   for i,p in m['keys'].get(k,{}).items():v[i]=mix(v[i],p,f)
  p=np.ascontiguousarray(((v-cen)@R.T*s+[W*.5,H*.5,0])*res,np.float32)
  F=[];U=[]
  for f,u in zip(m['faces'],m['uv']):
   for j in range(1,len(f)-1):
    F.append((f[0],f[j],f[j+1]));U.append((u[0],u[j],u[j+1]))
  tri=np.array(F,np.int32);uv=np.array(U,np.float32)
  render(ptr(p),ptr(tri),ptr(uv),len(F),ptr(tex),tex.shape[1],tex.shape[0],ptr(out),ptr(depth),W*res,H*res)
 return cv2.resize(out,(W,H),interpolation=cv2.INTER_AREA)
def sheet(name,*imgs):cv2.imwrite('tests/'+name+'.png',np.hstack(imgs)[:,:,::-1])
