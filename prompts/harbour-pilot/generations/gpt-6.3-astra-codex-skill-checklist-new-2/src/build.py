import os,sys,time,math,pickle
from collections import defaultdict
import numpy as np
from numpy import cos,sin,sqrt,exp,pi,arctan2,stack,clip
from scipy import ndimage as ndi,interpolate as it
from PIL import Image
A=np.asarray; TAU=2*pi; V=lambda *x:np.array(x,dtype=float)
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)
def mix(a,b,f):return a+(b-a)*f
def ramp(x,lo,hi):return clip((x-lo)/(hi-lo),0,1)
def sm(x,lo,hi):
 f=ramp(x,lo,hi);return f*f*(3-2*f)
def ga(x,c,w): return exp(-((x-c)/w)**2)
def lerp(x,table): return np.interp(x,*np.array(table).T)
def ip(table,x):
 t=A(table);return it.PchipInterpolator(t[:,0],t[:,1:],axis=0)(x)
def path(pts,n,close=False):
 a=A(pts,float);a=np.vstack([a,a[0]]) if close else a
 return it.CubicSpline(np.arange(len(a)),a,bc_type='periodic' if close else 'natural')(np.linspace(0,len(a)-1,n,endpoint=not close))
def vec(x,y,z):return stack(np.broadcast_arrays(x,y,z),axis=-1)
def axes(p):return np.moveaxis(p,-1,0)
def sw(s):return '.L' if s>0 else '.R'
def dual(a,b,f):return {a:1-f,b:f}
def chain(x,ks):
 if x<=ks[0][0]:return ks[0][1]
 for (a,na),(b,nb) in zip(ks,ks[1:]):
  if x<=b:return combine(na,nb,(x-a)/(b-a))
 return ks[-1][1]
def weights(n):
 if isinstance(n,str):return {n:1.}
 if isinstance(n,tuple):n={i:v for i,v in n}
 w=sorted([(float(v),k) for k,v in n.items() if v>1e-5],reverse=True)[:4];tot=sum(v for v,k in w)
 return {k:v/tot for v,k in w}
def combine(a,b,f):
 d=defaultdict(float)
 for k,v in weights(a).items():d[k]+=v*(1-f)
 for k,v in weights(b).items():d[k]+=v*f
 return d
ref=A(Image.open('reference.png'),dtype=np.float32)
smooth=ndi.gaussian_filter(ref,(4,4,0))
def sample(x,y,img=ref):
 xy=np.broadcast_arrays(y,x);return stack([ndi.map_coordinates(img[:,:,k],xy,order=1,mode='nearest') for k in range(3)],-1)
def blend(c,d,f):return mix(c,d,A(f)[...,None])
def lum(c):return c@V(.26,.62,.12)
def tint(c,f):return c*A(f)[...,None]
def noise(x,y,f=1,seed=0):
 return ndi.map_coordinates(seeds[seed%len(seeds)],[y*f,x*f],order=1,mode='grid-wrap')
seeds=np.random.default_rng(34482).normal(size=(6,256,256)).astype('f')
def multi(u,v):
 return noise(u,v,.04)*4+noise(u,v,.17,2)*3+noise(u,v,.56,1)*2+noise(u,v,1.4,3)*2
def grade(c,d=.25):
 l=lum(c);return tint(c,(1-d)+d*np.clip(130/np.maximum(35,l),.6,1.6))
# Grid to atlas. A chart is shared only where the same surface finish is wanted.
charts={}; ob={}; bones=[]; material={}; scale=1.
def chart(key,w,h,fun,rough=182,metal=0,bump=.65):
 if key not in charts:charts[key]=[int(w),int(h),fun,rough,metal,bump]
 return key
def plain(key,color,rough=176,metal=0,var=1.0):
 if key not in charts:
  def shade(u,v):return V(*color)+(var*multi(u*65,v*65))[...,None]
  chart(key,56,56,shade,rough,metal,.5)
 return key
def obj(name,bone,weld=True):
 global cur,wt
 cur=ob.setdefault(name,dict(p=[],w=[],f=[],uv=[],m=[],index={},weld=weld,keys={}))
 wt=bone
def vid(p,w=None):
 if cur['weld']:
  k=tuple(round(float(x),4) for x in p)
  if k in cur['index']:return cur['index'][k]
 n=len(cur['p'])
 if cur['weld']:cur['index'][k]=n
 cur['p'].append(tuple(map(float,p)))
 if w is None:w=wt
 cur['w'].append(weights(w(*p) if callable(w) else w))
 return n
def shape(idx,key,offset):
 cur['keys'].setdefault(key,{})[int(idx)]=tuple(map(float,offset))
def face(ids,uv,mat,rev=False):
 i=[j for j,v in enumerate(ids) if v!=ids[j-1]]
 if len(i)<3:return
 if rev:i=i[::-1]
 cur['f'].append([int(ids[j]) for j in i]);cur['uv'].append([tuple(map(float,uv[j])) for j in i]);cur['m'].append(mat)
def grid(p,mat,rev=False,loop=True,ends=False,w=None,u=None,v=None,skip=None,pole=False):
 p=A(p);nr,nc,_=p.shape
 ids=np.array([[vid(p[j,i],w(j,i) if callable(w) else w) for i in range(nc)] for j in range(nr)])
 if loop:ids0=np.c_[ids,ids[:,0]]
 else:ids0=ids
 if u is None:u=np.linspace(0,1,nc+int(loop))
 if v is None:v=np.linspace(0,1,nr)
 uv=stack(np.broadcast_arrays(u,v[:,None] if v.ndim==1 else v),axis=-1)
 for j in range(nr-1):
  for i in range(nc-1+int(loop)):
   if skip and skip(j,i):continue
   t=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
   face([ids0[k] for k in t],[uv[k] for k in t],mat,rev)
 if ends:
  for j in (0,-1):
   if ends=='last' and j==0 or ends=='first' and j!=0:continue
   if len(set(ids[j]))>2:
    face(ids[j],uv[j,:nc],mat,rev^(j!=0))
 return ids
def surf(p,base,cb,w,h,loop=True,**kw):
 # build a raster from nonuniform projection coordinates
 p=A(p,dtype='f')
 if loop:p=np.concatenate((p,p[:,:1]),axis=1)
 def tex(u,v):
  q=[v*(len(p)-1),u*(p.shape[1]-1)]
  return cb(u,v,*[ndi.map_coordinates(p[:,:,k],q,order=1,mode='nearest') for k in range(p.shape[-1])])
 return chart(base,w,h,tex,**kw)
def tube(points,r,mat,n=7,orient=(1,0,0),rev=False,closed=False,cap=True,w=None,ratio=1.,phase=0):
 a=A(points,float);t=unit(np.roll(a,-1,axis=0)-np.roll(a,1,axis=0) if closed else np.gradient(a,axis=0))
 b=unit(np.cross(t,orient));c=unit(np.cross(b,t))
 if np.ndim(orient)==1:
  c[0]=unit(c[0] if np.linalg.norm(c[0])>.5 else np.cross(t[0],[0,1,0]))
  for i in range(1,len(a)):
   c[i]=unit(c[i-1]-np.dot(c[i-1],t[i])*t[i])
  b=np.cross(t,c)
 rr=np.broadcast_to(r,len(a))[:,None,None]
 th=(np.arange(n)*TAU/n+phase)[None,:,None]
 p=a[:,None,:]+rr*(c[:,None,:]*cos(th)+b[:,None,:]*sin(th)*np.broadcast_to(ratio,len(a))[:,None,None])
 if closed:p=np.concatenate([p,p[:1]])
 grid(p,mat,rev=rev,ends=cap and not closed,w=w)
 return p
def ball(o,r,mat,n=12,m=7,w=None,orient=None):
 a=np.arange(n)*TAU/n;b=np.linspace(-pi/2,pi/2,m+1)[:,None]
 p=vec(sin(a)*cos(b),-cos(a)*cos(b),sin(b))*A(r)
 if orient is not None:p=p@A(orient)
 p+=A(o)
 return grid(p,mat,w=w)
def oval(x,y,h,rx,ry,n=16,ang=0):
 a=np.arange(n)*TAU/n+ang;return vec(x+rx*sin(a),y-ry*cos(a),h)
def caploop(row,mat,rev=False,w=None):
 ids=[vid(p,w) for p in row];a=np.arange(len(row))*TAU/len(row)
 face(ids,np.c_[.5+.45*sin(a),.5-.45*cos(a)],mat,not rev)
def ring(o,rx,ry,axis,r,mat,n=16,m=5,w=None):
 a=np.arange(n)*TAU/n
 tube(o+vec(rx*cos(a),ry*sin(a),0)@A(axis),r,mat,m,axis[2],closed=True,w=w)
XY=np.eye(3);XZ=XY[[0,2,1]];YZ=XY[[1,2,0]]
def bone(name,head,tail,parent=None,roll=None):
 bones.append((name,tuple(head),tuple(tail),parent,roll))
def report():
 tri=0
 for k,b in ob.items():
  used=set(k for face in b['f'] for k in face)
  if len(used)<len(b['p']):
   index={old:i for i,old in enumerate(sorted(used))}
   for k in ['p','w']:b[k]=[b[k][j] for j in sorted(used)]
   b['f']=[[index[k] for k in face] for face in b['f']]
  n=sum(len(f)-2 for f in b['f']);tri+=n;print(k,len(b['p']),n);b.pop('index',None)
 print('triangles',tri,'bones',len(bones),'tex area',round(sum(q[0]*q[1] for q in charts.values())/1e6,2))
def pack(size):
 global scale
 for k in range(75):
  chunks={}; pad=8
  rows=np.zeros(size,int);ok=True
  for name,(w,h,*_) in sorted(charts.items(),key=lambda kv:-kv[1][1]):
   w,h=max(12,int(w*scale)),max(12,int(h*scale));ww=w+2*pad;hh=h+2*pad
   if ww>size:ok=False;break
   ys=ndi.maximum_filter1d(rows,size=ww,origin=-(ww//2))[:size-ww+1]
   x=ys.argmin();y=ys[x]
   if y+hh>size:ok=False;break
   rows[x:x+ww]=y+hh
   chunks[name]=int(x+pad),int(y+pad),w,h
  if ok:break
  scale*=.96
 assert ok
 print('atlas',size,'scale',scale)
 rgb=np.zeros((size,size,3),'uint8');nm=np.zeros_like(rgb);orm=np.zeros_like(rgb)
 nm[:]=[128,128,255];orm[:]=[255,181,0]
 for name,(x,y,w,h) in chunks.items():
  _,_,cb,r,m,b=charts[name]
  u,v=np.meshgrid(np.linspace(0,1,w,dtype='f'),np.linspace(0,1,h,dtype='f'))
  if w*h>240000:
   blocks=[cb(u[i:i+130],v[i:i+130]) for i in range(0,h,130)]
   c=tuple(np.concatenate(k) if np.ndim(k[0]) else k[0] for k in zip(*blocks)) if isinstance(blocks[0],tuple) else np.concatenate(blocks)
   del blocks
  else:c=cb(u,v)
  if isinstance(c,tuple):
   c,height,*props=c
   if len(props):r=props[0]
   if len(props)>1:m=props[1]
  else:height=lum(c)
  height=height.astype('f')
  dy,dx=np.gradient(ndi.gaussian_filter(height,.72)-ndi.gaussian_filter(height,4.5*scale))
  normal=unit(vec(-dx*b/40,dy*b/40,1))*127.45+127.5
  for canvas,t in [(rgb,c),(nm,normal),(orm,vec(np.ones((h,w))*255,r,m))]:
   assert np.isfinite(t).all(), name
   canvas[y-pad:y+h+pad,x-pad:x+w+pad]=np.pad(clip(t+.5,0,255).astype('uint8'),[(pad,pad),(pad,pad),(0,0)],mode='edge')
  del c,height,u,v
 for name,a in [('paint',rgb),('relief',nm),('finish',orm)]:
  im=Image.fromarray(a)
  if name!='paint' and size>2048:im=im.resize((size//2,)*2,Image.Resampling.LANCZOS)
  im.save('work/'+name+'.png',compress_level=2)
 return chunks
def load(name):
 exec(compile(open('work/'+name+'.py').read(),name+'.py','exec'),globals())
load('head')
if 'body' in sys.argv:load('body')
if 'hands' in sys.argv:load('hands')
if 'hair' in sys.argv:load('hair')
if 'gear' in sys.argv:load('gear')
report()
sz=4096 if 'body' in sys.argv else 2048
chunks=pack(sz)
pickle.dump((ob,bones,chunks,sz),open('work/pilot.dat','wb'),protocol=4)

