"""Lofting and skinning tools. Pattern coordinates are horizontal, depth and distance from the top of the sheet."""
from collections import defaultdict
import numpy as np
import pickle,math,random,os,sys
from math import cos,sin,pi,atan2,sqrt,radians,exp
from scipy.interpolate import CubicSpline,PchipInterpolator
a=np.asarray
tau=2*pi
def unit(v):
    v=a(v,dtype=float)
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)
def sat(t):return np.clip(t,0.,1.)
def ramp(x,y,v):
    t=sat((v-x)/(y-x));return t*t*(3-2*t)
def lerp(u,v,t):return a(u)*(1-t)+a(v)*t
def weights(*terms):
    d=defaultdict(float)
    for w,m in terms:
        if isinstance(w,str):d[w]+=m
        else:
            for k,f in w.items():d[k]+=f*m
    dd=sorted(((k,f) for k,f in d.items() if f>.0001),key=lambda x:-x[1])[:4]
    return {k:f/sum(x[1] for x in dd) for k,f in dd}
def blend(w1,w2,t):return weights((w1,1-t),(w2,t))
def cuts(stops,v):
    if v<=stops[0][0]:return stops[0][1]
    for (s1,w1),(s2,w2) in zip(stops,stops[1:]):
        if v<s2:return blend(w1,w2,ramp(s1,s2,v))
    return stops[-1][1]
def upper(p):
    x,y,h=p
    return cuts([(178,'Chest'),(242,'Spine'),(290,'Pelvis')],h)
def lerpw(w1,w2,t): return blend(w1,w2,t)
def orient(side):return 1 if side=='L' else -1
def path(P,n):
    P=a(P,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
    return CubicSpline(t,P,bc_type='natural')(np.linspace(0,t[-1],n))
def sample(w,p):
    return w(p) if callable(w) else w
mats={}
bones={}
objects={}
class Object:
    def __init__(self,name):
        self.name=name; self.verts=[]; self.w=[]; self.f=[]; self.uv=[]; self.mat=[];self.smooth=[]
    def add(self,p,w):
        x=len(self.verts);self.verts.append(p);self.w.append(sample(w,p));return x
    def face(self,f,uv,mat,flip=False,smooth=True):
        if flip:f=f[::-1];uv=uv[::-1]
        self.f.append(tuple(f));self.uv.append(uv);self.mat.append(mat);self.smooth.append(smooth)
    def out(self):
        return (a(self.verts),self.f,self.w,self.mat,self.uv,self.smooth)
def obj(name):
    global O
    O=objects.setdefault(name,Object(name))
    return O
def bone(n,p,t,b=None,z=None):
    bones[n]=(tuple(p),tuple(t),b,z)
def grid(P,mat,w,closed=False,uv=None,flip=False,cap=False,smooth=True,wrap=False,capmat=None,skip=None):
    P=a(P,float);m,n=P.shape[:2]; cols=n+int(closed);rows=m+int(wrap)
    ids=np.array([[O.add(p,w if not isinstance(w,(list,np.ndarray)) else w[j][i]) for i,p in enumerate(row)] for j,row in enumerate(P)])
    if uv is None:uv=np.stack(np.meshgrid(np.linspace(0,1,cols),np.linspace(0,1,rows)),axis=-1)
    elif callable(uv):uv=[[uv(i/(cols-1),j/(rows-1),P[j%m,i%n]) for i in range(cols)] for j in range(rows)]
    uv=a(uv)
    if closed:ids=np.c_[ids,ids[:,0]]
    if wrap:ids=np.r_[ids,ids[:1]]
    for j in range(rows-1):
        for i in range(cols-1):
            if skip and skip(j,i):continue
            k=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
            O.face([ids[q] for q in k],[uv[q] for q in k],mat(j,i) if callable(mat) else mat,flip,smooth)
    if cap:
        for r in (0,-1):
            u=P[r].mean(0);i=O.add(u,w if not isinstance(w,(list,np.ndarray)) else w[r][0])
            for j in range(n):
                pts=[(.5,.5)]+[(.5+.47*cos(q*tau/n),.5+.47*sin(q*tau/n)) for q in (j,j+1)]
                O.face([i,ids[r,j],ids[r,(j+1)%n]],pts,capmat or mat,flip^(r==-1),False)
    return ids

def frames(C,ref=None):
    T=unit(np.gradient(C,axis=0))
    if ref is None:ref=np.eye(3)[np.argmin(abs(T[0]))]
    if np.ndim(ref)==2:
        B=unit(np.cross(T,ref));A=unit(np.cross(B,T))
    else:
        last=ref;A=[]
        for d in T:
            last=unit(last-a(d)*np.dot(last,d));A.append(last)
        A=a(A);B=unit(np.cross(T,A))
    return T,A,B
def tube(P,r,mat,w,n=8,steps=0,ref=None,cap=False,uv=None,angle=0,squash=1,capmat=None):
    C=a(P,float)
    if steps:C=path(C,steps)
    T,A,B=frames(C[:,:3],ref)
    if r is None:r=C[:,3]
    if callable(r):r=a([r(t) for t in np.linspace(0,1,len(C))])
    r=np.broadcast_to(a(r),(len(C),))
    ang=tau*np.arange(n)/n+angle
    G=C[:,None,:3]+(A[:,None]*np.cos(ang)[None,:,None]+B[:,None]*np.sin(ang)[None,:,None]*squash)*r[:,None,None]
    return grid(G,mat,w,closed=True,cap=cap,uv=uv,capmat=capmat)
def oval(n):return np.stack([np.sin(np.arange(n)*tau/n),-np.cos(np.arange(n)*tau/n)],1)
def stud(p,N,r,h,w,mat='brass',n=10):
    N=unit(N);p=a(p);C=[p+N*h*t for t in (-.14,.3,.72,.98,1.)]
    return tube(C,a([1.,1.,.89,.64,.18])*r,mat,w,n,cap=True)
def dump(fname='tmp/pattern.pkl'):
    count=0
    with open(fname,'wb') as f:
        for k,v in objects.items():
            c=sum(len(q)-2 for q in v.f)
            print('%28s %6i'%(k,c))
            count+=c
        print(len(bones),'bones plus hands and head.',count,'triangles plus kits.')
        pickle.dump((bones,{name:o.out() for name,o in objects.items()}),f,protocol=4)
def patchsurf(o):
    # Exact distances to the tetrahedralized pattern for laying straps, pocket welts etc.
    V=a(o.verts);I=np.array([[f[0],f[i],f[i+1]] for f in o.f for i in range(1,len(f)-1)])
    tri=V[I];R=[]
    def ray(ax,sg):
        i=(ax+1)%3;j=(ax+2)%3
        e,f,g=tri.transpose(1,0,2)
        b,c=f-e,g-e;det=b[:,i]*c[:,j]-b[:,j]*c[:,i];ok=abs(det)>1e-8
        e,b,c,det=[x[ok] for x in (e,b,c,det)]
        def at(p):
            x=p[i]-e[:,i];y=p[j]-e[:,j]
            u=(x*c[:,j]-y*c[:,i])/det
            v=(y*b[:,i]-x*b[:,j])/det
            good=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
            if not good.any():return None
            return sg*np.max(sg*(e[good,ax]+u[good]*b[good,ax]+v[good]*c[good,ax]))
        return at
    return ray
