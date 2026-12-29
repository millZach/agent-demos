from math import *
import numpy as np, pickle, sys, os, collections, random
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial.transform import Rotation
V=np.array
def unit(a):return a/max(1.e-8,np.linalg.norm(a))
def ip(x,a,b):return min(1.,max(0.,(x-a)/(b-a)))
def lerp(a,b,u):return a+(b-a)*u
def sm(x,a,b):
    u=ip(x,a,b);return u*u*(3.-2*u)
def row(t,pts):
    z=np.asarray(pts)
    return np.array([np.interp(t,z[:,0],c) for c in z.T[1:]])
def ga(x,r):return exp(-(x/r)**2)
def rot(angle,axis):return Rotation.from_rotvec(unit(np.array(axis,dtype=float))*radians(angle)).as_matrix()
def cs(points,steps):return CubicSpline(np.linspace(0,1,len(points)),points,bc_type='natural')(np.linspace(0,1,steps))
def rnd(v,expo=.8):return copysign(abs(v)**expo,v)
def angles(n,offset=0):return np.linspace(offset,offset+tau,n+1)
def wrap(X):return np.vstack((X,X[:1]))
def mix(d,e,t):
    d={d:1} if isinstance(d,str) else d;e={e:1} if isinstance(e,str) else e
    return {k:a for k in d.keys()|e.keys() if (a:=d.get(k,0)*(1-t)+e.get(k,0)*t)>1e-5}
def bind(v,*pts):
    if v<=pts[0][0]:return pts[0][1]
    for (x,a),(y,b) in zip(pts,pts[1:]):
        if v<=y:return mix(a,b,ip(v,x,y))
    return pts[-1][1]
def LR(s):return '.L' if s>0 else '.R'
def reflect(a,s):return np.array(a)*[s,1,1]
patches=[];bones={};group='';parts=collections.Counter()
def bone(name,a,b,parent=None):bones[name]=(V(a,float),V(b,float),parent)
def grid(name,points,tex,w,flip=False,den=1.,meta=None,extra=None,keys=None,skip=None,weld=None):
    v=np.array(points,float)
    nr,nc,_=v.shape
    if callable(w):weights=[[w(*p) for p in r] for r in v]
    elif isinstance(w,str) or isinstance(w,dict):weights=[[w]*nc for i in range(nr)]
    else:weights=w
    assert len(weights)==nr and len(weights[0])==nc,(name,len(weights),nr)
    patches.append(dict(name=name,g=group,v=v,tex=tex,w=weights,flip=flip,den=den,meta=meta,extra=extra,keys=keys,skip=skip or set(),weld=weld or name))
    parts[group]+=2*(nr-1)*(nc-1)
def lathe(name,centres,n,tex,w,s=1,offset=0,expo=1,fn=None,**kw):
    rr=[]
    for i,(h,x,y,rx,ry,*etc) in enumerate(centres):
        rr.append([reflect(fn(i,t,x+rx*rnd(sin(t),expo),y-ry*rnd(cos(t),expo),h) if fn else [x+rx*rnd(sin(t),expo),y-ry*rnd(cos(t),expo),h],s) for t in angles(n,offset)])
    grid(name,rr,tex,w,flip=s<0,**kw)
def sweep(centres,rs,n,orient=(1,0,0),ellip=1,twist=0):
    ca=np.array(centres,float);R=[];ax=np.array(orient,float)
    for i,p in enumerate(ca):
        T=unit(ca[min(i+1,len(ca)-1)]-ca[max(0,i-1)])
        B=unit(np.cross(T,ax));ax=unit(np.cross(B,T))
        a,b=(rs[i] if np.ndim(rs)>0 else rs), (ellip[i] if np.ndim(ellip)>0 else ellip)
        R.append([p+a*(ax*cos(t)+B*b*sin(t)) for t in angles(n,twist*i)])
    return np.array(R)
def tube(name,points,rs,n,tex,w,orient=(1,0,0),ellip=1,steps=None,s=1,twist=0,**kw):
    if steps:
        points=cs(points,steps)
        if np.ndim(rs)>0:rs=np.maximum(cs(rs,steps),.02)
    r=sweep(points,rs,n,orient,ellip,twist)
    grid(name,reflect(r,s),tex,w,flip=s<0,**kw)
def oval(name,p,r,n,m,tex,w,s=1,R=None,**kw):
    rings=[]
    for a in np.linspace(-pi/2,pi/2,m+1):
        rings.append([p+(np.eye(3) if R is None else R)@(V([cos(a)*sin(t),-cos(a)*cos(t),sin(a)])*r) for t in angles(n)])
    grid(name,reflect(rings,s),tex,w,flip=s<0,**kw)
def torso(x,y,h):return bind(h,(182,'Chest'),(240,'Spine'),(289,'Pelvis'))
bone('Root',[0,574,822],[0,574,762])
bone('Pelvis',[0,574,346],[0,574,277],'Root')
bone('Spine',[0,574,277],[0,575,211],'Pelvis')
bone('Chest',[0,575,211],[0,570,144],'Spine')
bone('Neck',[0,570,144],[0,560,87],'Chest')
bone('Head',[0,560,87],[0,555,27],'Neck')
bone('Jaw',[0,554,76],[0,522,98],'Head')
bone('Knot',[0,594,75],[0,614,89],'Head')
for s in (-1,1):
    side=LR(s)
    def sb(n,a,b,par):bone(n+side,reflect(a,s),reflect(b,s),par)
    sb('Clavicle',(8,570,149),(66,573,171),'Chest')
    sb('UpperArm',(66,573,171),(106,587,260),'Clavicle'+side)
    sb('Forearm',(106,587,260),(151,586,349),'UpperArm'+side)
    sb('Hand',(151,586,349),(165,584,389),'Forearm'+side)
    sb('Thigh',(42,574,346),(55,569,565),'Pelvis')
    sb('Shin',(55,569,565),(71,580,760),'Thigh'+side)
    sb('Foot',(71,580,760),(79,527,803),'Shin'+side)
    sb('Toe',(79,527,803),(80,495,805),'Foot'+side)
    sb('TailFront',(54,518,318),(89,502,600),'Pelvis')
    sb('TailBack',(50,620,318),(61,649,600),'Pelvis')
    sb('Scarf',(25,520,150),(30,500,251),'Chest')
    sb('Wisp',(32,548,65),(33,541,108),'Head')
bone('Glass',[48,513,302],[59,507,405],'Pelvis')
bone('Hawser',[-41,514,294],[-51,506,424],'Pelvis')
bone('Whistle',[1,508,193],[1,508,217],'Chest')
exec(open('pack.py').read())

