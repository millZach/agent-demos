"""Hearth Warden | lofts and patches. Study units x right, d away, h down."""
import numpy as np, math
from numpy import sin,cos,pi,exp,sqrt,arctan2,abs,clip,sign
from scipy.interpolate import PchipInterpolator as Pchip, CubicSpline
from types import SimpleNamespace
A=lambda x:np.asarray(x,dtype=float)
def unit(x):return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def length(x):return np.linalg.norm(x,axis=-1)
def stack(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),-1)
def broad(a):return np.asarray(a)[...,None]
def sat(x):return clip(x,0.,1.)
def sm(x):x=sat(x);return (3.-2.*x)*x*x
def G(x):return exp(-np.square(x))
def gs(x,h,c,t,w,v):return G((x-c)/w)*G((h-t)/v)
def mix(a,b,t):return a+(b-a)*t
def powr(x,e):return sign(x)*abs(x)**e
def sample(t,n=1):return np.linspace(0,t,n,endpoint=False)
def curve(rows):
 a=A(rows)
 return Pchip(a[:,0],a[:,1:],extrapolate=True)
def spacing(a,minval=.16):
 s=a.clip(min=minval*max(a.mean(),1.e-6))
 return np.concatenate(([0],s.cumsum()/s.sum()))
def ids(side):return '.L' if side>0 else '.R'
def add(name,xyz,mat,bone='Spine',wrap=True,rev=False,loop=False,cap=False,density=1,info=(),uv=None,mask=None,soft=0,hard=False):
 p=A(xyz).copy()
 assert np.isfinite(p).all(),name
 rows,cols=p.shape[:2]
 v=p.reshape((-1,3))
 # faces stored in model study space, reverse for Blender
 idx=np.arange(rows*cols).reshape(rows,cols)
 if wrap:idx=np.concatenate((idx,idx[:,0:1]),axis=1)
 if loop:idx=np.concatenate((idx,idx[0:1]),axis=0)
 pos=v[idx];l1=length(np.diff(pos,axis=1));l2=length(np.diff(pos,axis=0))
 du=spacing(l1.mean(0));dv=spacing(l2.mean(1))
 if uv is not None:
  if uv[0] is not None:du=A(uv[0])
  if uv[1] is not None:dv=A(uv[1])
 uv0=np.stack(np.meshgrid(du,dv),axis=-1)
 ix=np.arange(idx.size).reshape(idx.shape)
 fq=np.stack((ix[:-1,:-1],ix[:-1,1:],ix[1:,1:],ix[1:,:-1]),axis=-1)
 if mask is not None:fq=fq[mask]
 fq=fq.reshape(-1,4)
 if rev:fq=fq[:,::-1]
 quads=len(fq) if mat not in ("kilt","ear","beard") else 0
 tri=fq[:,[[0,1,2],[0,2,3]]].reshape(-1,3)
 uvflat=uv0.reshape(-1,2)
 ixflat=idx.ravel()
 # pole fans for closed ends
 if cap:
  for end in ([0,-1] if cap==True else cap):
   k=ix[end];n=len(k)-1
   a=len(uvflat)
   cp=v[idx[end,:-1]].mean(0)
   v=np.vstack((v,cp))
   ixflat=np.r_[ixflat,np.full(n,len(v)-1)]
   uvflat=np.vstack((uvflat,np.stack(((du[1:]+du[:-1])*.5,np.full(n,dv[end])),-1)))
   cf=np.stack((k[1:],k[:-1],np.arange(a,a+n)),axis=1)
   if (end!=0)^rev:cf=cf[:,::-1]
   tri=np.vstack((tri,cf))
 faces=ixflat[tri]
 vec=np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]])
 nrm=np.zeros_like(v)
 for j in range(3):np.add.at(nrm,faces[:,j],unit(vec))
 nf=unit(nrm)
 part=SimpleNamespace(quads=quads,name=name,p=v,n=nf,faces=faces,uv=uvflat[tri],mat=mat,bone=bone,info=info,soft=soft,hard=hard,xyz=p,du=du,dv=dv,wrap=wrap,loop=loop,dim=A([np.percentile(l1.sum(1),76),np.percentile(l2.sum(0),76)])*density)
 parts.append(part)
 return part
parts=[]
def loft(name,rows,n,mat,bone,sgn=1,deform=None,cap=True,ex=1,**kw):
 # h, x, d, xradius, dradius
 r=A(rows)
 h,x,d,rx,rd=[q[:,None] for q in r.T]
 t=sample(pi*2,n)[None,:]-pi
 p=stack(x+rx*powr(sin(t),ex),d-rd*powr(cos(t),ex),h)
 if deform:p=deform(p,t,h)
 p[...,0]*=sgn
 return add(name,p,mat,bone,cap=cap,rev=sgn==-1,**kw)
def ball(name,center,radius,mat,bone,n=10,m=6,orient=None,ex=1,**kw):
 t=sample(2*pi,n)[None,:]-pi;b=np.linspace(-pi/2+pi/(m*2),pi/2-pi/(m*2),m)[:,None]
 p=powr(stack(sin(t)*cos(b),-cos(t)*cos(b),sin(b)),ex)*A(radius)
 if orient is not None:p=p@A(orient)
 return add(name,p+A(center),mat,bone,cap=True,**kw)
def tube(name,path,r,mat,bone,n=8,axis=(0,1,0),loop=False,cap=True,tilt=0,**kw):
 c=A(path);w=np.roll(c,-1,axis=0)-np.roll(c,1,axis=0)
 if not loop:w[0]=c[1]-c[0];w[-1]=c[-1]-c[-2]
 w=unit(w)
 # first vector = projection of guide
 j=unit(np.cross(w,A(axis)));i=np.cross(j,w)
 t=sample(2*pi,n)[None,:]+tilt
 r=A(r)
 if r.ndim<2:r=np.broadcast_to(r,(len(c),));r=np.stack((r,r),axis=-1)
 p=c[:,None]+broad(cos(t)*r[:,0:1])*i[:,None]+broad(sin(t)*r[:,1:])*j[:,None]
 return add(name,p,mat,bone,loop=loop,cap=cap and not loop,**kw)
def ring(name,c,rx,rz,thick,mat,bone,n=20,m=7,axes=((1,0,0),(0,0,1)),**kw):
 t=sample(pi*2,n);a,b=A(axes)
 path=A(c)+broad(rx*cos(t))*a+broad(rz*sin(t))*b
 return tube(name,path,thick,mat,bone,m,axis=np.cross(a,b),loop=True,**kw)
def stats():
 from collections import Counter
 c=Counter()
 for a in parts:c[a.mat]+=len(a.faces)
 print(len(parts),'patches',sum(c.values()),'triangles',c)
