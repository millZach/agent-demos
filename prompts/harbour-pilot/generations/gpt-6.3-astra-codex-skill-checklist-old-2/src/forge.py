import numpy as np,os,pickle,sys,time
from math import pi,sin,cos,sqrt,radians
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.interpolate import CubicSpline,PchipInterpolator,interp1d
from PIL import Image
ref=np.array(Image.open('reference.png').convert('RGB'),dtype='f')
mesh=[]
bones={}
atlas=[]
rng=np.random.default_rng(315)
noisegrid=rng.normal(0,1,(512,512)).astype('f')
def clamp(t): return np.clip(t,0,1)
def smooth(t): t=clamp(t);return t*t*(3-2*t)
def lerp(a,b,t):return np.array(a)+(np.array(b)-np.array(a))*np.asarray(t)
def mix(a,b,t):return lerp(a,b,np.asarray(t)[...,None])
def tint(a,t):return np.asarray(a)*np.asarray(t)[...,None]
def cols(*args):return np.stack(np.broadcast_arrays(*args),-1)
def I(x,a,b):return clamp((x-a)/(b-a))
def S(x,a,b):return smooth((x-a)/(b-a))
def g(t,w=1):return np.exp(-(t/w)**2)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-10)
def sample(x,y):
    c=np.broadcast_arrays(np.asarray(y),np.asarray(x))
    return np.stack([map_coordinates(r,c,order=1,mode='nearest') for r in ref.transpose(2,0,1)],-1)
def noise(x,y,scale=1):
    return map_coordinates(noisegrid,np.broadcast_arrays(y/scale,x/scale),order=1,mode='grid-wrap')
def spline(points,n,kind='p'):
    p=np.array(points,dtype=float)
    tt=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(p[:,:3],axis=0),axis=-1),.1)**.75)]
    return (PchipInterpolator if kind=='p' else CubicSpline)(tt,p)(np.linspace(0,tt[-1],n))
def ip(t,*points):
    return np.interp(t,*np.asarray(points).T)
def Wpair(a,b,t):
    t=float(clamp(t))
    return {a:1-t,b:t}
def combine(w):
    if type(w)==str:return {w:1}
    w=sorted([(k,v) for k,v in w.items() if v>.0002],key=lambda i:-i[1])[:4]
    return {k:round(v/sum(t for _,t in w),6) for k,v in w}
def side(s):return '.L' if s==1 else '.R'
# Parametric patches. Local rows run from 0 to 1 down a panel or a lock.
class Patch:
    def __init__(self,name,P,tex,size,wt,rev=False,loop=False,cap=0,rough=.68,metal=0,bump=.4,ao=1.,joint=None,twoside=False):
        self.name=name; self.p=np.array(P,float); self.tex=tex; self.size=size; self.rough=rough; self.metal=metal; self.bump=bump; self.ao=ao;self.loop=loop
        self.rev=rev;self.cap=cap;self.wt=wt;self.joint=joint;self.twoside=twoside
        self.M,self.N=self.p.shape[:2]
        self.uv=None
        self.shapes={}
        self.off=len(mesh)
        mesh.append(self)
    def weights(self,j,i):
        if callable(self.wt):return combine(self.wt(*self.p[j,i],i/(self.N-1),j/(self.M-1)))
        return combine(self.wt)
    @property
    def tris(self):return ((self.N-1)*(self.M-1)*2+sum((self.N-1) for t in (1,2) if self.cap&t))*(2 if self.twoside else 1)
    def shape(self,name,points):
        self.shapes[name]=np.array(points)
        return self
    def maps(self,W,H,aa=1):
        u,v=np.meshgrid(np.linspace(0,1,W,dtype='f'),np.linspace(0,1,H,dtype='f'))
        c=[v*(self.M-1),u*(self.N-1)]
        x,y,z=[map_coordinates(r.astype('f'),c,order=1,mode='nearest') for r in self.p.transpose(2,0,1)]
        vals=self.tex(x,y,z,u,v) if callable(self.tex) else self.tex
        if isinstance(vals,dict): col=vals['col']
        else:col=vals;vals={}
        rgb=np.array(np.broadcast_to(col,(H,W,3)),dtype='f')
        def val(s):return vals.get(s,getattr(self,s))
        h=vals['height'] if 'height' in vals else rgb.mean(-1)/160.
        if 'height' not in vals: h=h-gaussian_filter(h,3*aa)
        h=(h+0*x)*val('bump')
        ny,nx=np.gradient(h)
        n=unit(cols(-nx*aa,ny*aa,1.))
        ao,rough,metal=[val(s) for s in ('ao','rough','metal')]
        return rgb,(n+1)*127.5,cols(ao,rough,metal+0*x)*255
def sheet(*args,**kw):return Patch(*args,**kw)
def ring(name,steps,n,tex,size,wt,mod=None,theta=(-pi,pi),**kw):
    # z,xc,yc,rx,ry
    steps=np.array(steps,float)
    t=np.linspace(*theta,n+1)[None,:]
    z,xc,yc,rx,ry=steps[:,:5].T[:,:,None]
    x=xc+rx*np.sin(t);y=yc-ry*np.cos(t)
    if mod is not None:x,y,z=mod(x,y,z,t,np.linspace(0,1,len(steps))[:,None],steps)
    return sheet(name,cols(x,y,z),tex,size,wt,loop=abs(theta[1]-theta[0]-2*pi)<1e-4,**kw)
def tube(name,path,n,tex,size,wt,r=1,axis=None,steps=None,roll=0,mod=None,cap=3,**kw):
    # optional radius 1 and 2 at every station
    path=np.asarray(path,float)
    if steps:path=spline(path,steps,'c')
    A=path[:,:3]
    rad1=path[:,3] if path.shape[1]>3 else r
    rad2=path[:,4] if path.shape[1]>4 else rad1
    tangent=unit(np.gradient(A,axis=0))
    if axis is None:axis=np.eye(3)[np.argmin(abs(tangent[0]))]
    a1=np.broadcast_to(axis,A.shape).copy().astype(float)
    for j,T in enumerate(tangent):
        if j and np.ndim(axis)==1:a1[j]=a1[j-1]
        a1[j]=unit(a1[j]-np.dot(a1[j],T)*T)
    a2=np.cross(tangent,a1)
    th=np.linspace(0,pi*2,n+1)[None,:]+np.asarray(roll).reshape(-1,1)
    dx=np.cos(th)*np.asarray(rad1).reshape(-1,1);dy=np.sin(th)*np.asarray(rad2).reshape(-1,1)
    if mod is not None:dx,dy=mod(dx,dy,th,path)
    P=A[:,None,:]+dx[...,None]*a1[:,None,:]+dy[...,None]*a2[:,None,:]
    return sheet(name,P,tex,size,wt,loop=True,cap=cap,**kw)
def ball(name,C,R,n,m,tex,size,wt,rot=np.eye(3),mod=None,**kw):
    a=np.linspace(-pi/2+.065,pi/2-.065,m+1)[:,None]
    t=np.linspace(-pi,pi,n+1)[None,:]
    P=cols(np.cos(a)*np.sin(t),-np.cos(a)*np.cos(t),np.sin(a))
    if mod:P=mod(P,a,t)
    return sheet(name,(P*np.array(R))@np.array(rot).T+np.array(C),tex,size,wt,loop=True,cap=3,**kw)
def line(name,pts,r,col,wt,n=5,sz=(8,24),steps=None,**kw):
    return tube(name,pts,n,col,sz,wt,r=r,steps=steps,**kw)
def bone(name,start,end,parent=None,**kw):
    bones[name]=(start,end,parent,kw)
def pack(W,H,scale,pad):
    sizes=[(max(4,round(p.size[0]*scale))+pad*2,max(4,round(p.size[1]*scale))+pad*2,p) for p in mesh]
    # Skyline, tall charts first
    heights=np.zeros(W,dtype=int)
    for w,h,p in sorted(sizes,key=lambda x:-max(x[0],x[1])):
        best=None
        for tw,th,rot in ((w,h,False),(h,w,True)):
            if tw>W or th>H:continue
            for x in np.r_[0,np.where(np.diff(heights)!=0)[0]+1]:
                if x+tw>W:continue
                y=heights[x:x+tw].max()
                if y+th>H:continue
                score=y+th*.085
                if best is None or score<best[0]:best=score,x,y,tw,th,rot
        if best is None:return False
        _,x,y,tw,th,rot=best
        heights[x:x+tw]=y+th
        p.uv=(x+pad,y+pad,w-2*pad,h-2*pad,rot)
    return True
def build(W=2048,H=2048,scale=1,pad=6):
    A=sum((p.size[0]+pad*2)*(p.size[1]+pad*2) for p in mesh)
    print(len(mesh),'patches',sum(p.tris for p in mesh),'tris, needed Mpx',A/1e6,flush=True)
    scale=min(scale,sqrt(W*H/A))
    while not pack(W,H,scale,pad):scale*=.96
    print('atlas scale',scale,flush=True)
    maps=[np.empty((H,W,3),np.uint8) for _ in range(3)]
    for m,c in zip(maps,[(81,61,38),(128,128,255),(255,172,0)]):m[:]=c
    for p in mesh:
        x,y,w,h,rot=p.uv
        try:rgb,norm,orm=p.maps(w,h,scale)
        except:print('Failure',p.name);raise
        if rot:norm=cols(255-norm[...,1],255-norm[...,0],norm[...,2])
        for dest,data in zip(maps,(rgb,norm,orm)):
            if rot:data=np.swapaxes(data,0,1)
            a,b=data.shape[:2]
            dest[y-pad:y+a+pad,x-pad:x+b+pad]=np.pad(np.clip(data+.5,0,255).astype('B'),((pad,pad),(pad,pad),(0,0)),mode='edge')
    for m,n in zip(maps,['Paint','Relief','ORM']):
        Image.fromarray(m).save('work/'+n+'.png',compress_level=3)
    ps=[]
    for p in mesh:
        x,y,w,h,rot=p.uv
        u,v=np.meshgrid(np.linspace(0,1,p.N),np.linspace(0,1,p.M))
        u*=w-1;v*=h-1
        if rot:u,v=v,u
        uv=cols((x+.5+u)/W,1-(y+.5+v)/H)
        weights=[[p.weights(j,i) for i in range(p.N)] for j in range(p.M)]
        ps.append(dict(name=p.name,points=p.p,uv=uv,weights=weights,rev=p.rev,cap=p.cap,loop=p.loop,joint=p.joint,shapes=p.shapes,twoside=p.twoside))
    with open('work/model.p','wb') as f:pickle.dump((bones,ps),f,protocol=4)
    print('model ready',flush=True)
