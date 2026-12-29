"""Pilot | dimensional pattern cutting, procedural material bake and skinning.
Coordinates in turnaround pixels, +X port, +Y aft, +T downward."""
import os,math,sys,pickle,random
from pathlib import Path
from collections import Counter
import numpy as np
from numpy import pi,sin,cos,sqrt,arctan2,exp,abs
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.ndimage import map_coordinates,gaussian_filter,zoom
from PIL import Image, ImageDraw
os.chdir(Path(__file__).resolve().parent)
a=np.asarray
rng=np.random.default_rng(8233)
random.seed(301)
def seq(n):return np.linspace(0,1,n)
def sat(q):return np.clip(q,0.,1.)
def smooth(q):return sat(q)**2*(3-2*sat(q))
def G(q):return exp(-q*q)
def norm(v):return np.linalg.norm(v,axis=-1,keepdims=True)
def unit(v):v=a(v);return v/np.maximum(norm(v),1e-12)
def mix(x,y,q):return a(x)+(a(y)-a(x))*q
def interp(x,points):
    t,y=zip(*points)
    return np.interp(x,t,y)
def spline(points,steps,loop=False):
    p=a(points)
    if loop:p=np.concatenate([p,p[:1]])
    t=np.linspace(0,1,len(p))
    return CubicSpline(t,p,bc_type='periodic' if loop else 'not-a-knot')(np.linspace(0,1,steps,endpoint=not loop))
def gridxy(w,h):
    return np.meshgrid(np.linspace(0,1,w,dtype=np.float32),np.linspace(0,1,h,dtype=np.float32))
def noise(u,x=10,y=None):
    h,w=u.shape
    return zoom(rng.normal(size=(y or x,x)).astype('f'),(h/(y or x),w/x),order=2)
ref=a(Image.open('reference.png')).astype('f')
def sample(x,t):
    x,t=np.broadcast_arrays(x,t)
    return np.stack([map_coordinates(ref[:,:,i],[t,x],order=1) for i in range(3)],-1)
def ch(x):return a(x)[...,None]
def grey(rgb):return rgb@a([.299,.587,.114],dtype='f')
def rgbmix(x,y,q):return mix(x,y,ch(q))
def grade(rgb,color,contrast=1):
    return (rgb-np.mean(rgb,axis=(0,1)))*contrast+a(color)
def soften(rgb,s):return gaussian_filter(rgb,(s,s,0))
def grain(u,k=1):return rng.standard_normal(u.shape,dtype='f')*k
tiles={}
# Surface normals come from a supersampled relief layer in texture space.
def tile(name,size,paint,rough=0.74,metal=0,strength=.5,detail=1):
    w,h=size
    ss=2 if max(size)>40 else 1
    U,V=gridxy(w*ss,h*ss)
    rgb=paint(U,V) if callable(paint) else paint
    if isinstance(rgb,tuple):rgb,rough,metal=rgb
    rgb=np.broadcast_to(rgb,(*U.shape,3)).astype('f').copy()
    lum=grey(rgb)
    d=lum-gaussian_filter(lum,ss*4)
    rel=gaussian_filter(d,ss*.53)*strength/22
    gy,gx=np.gradient(rel)
    n=unit(np.stack([-gx*ss,gy*ss,np.ones_like(U)],-1))
    occ=np.clip(1+np.minimum(d,0)*detail*.004,.55,1.)
    packed=np.stack([occ,np.clip(rough-d*.0014,.08,1),U*0+metal],-1)
    def reduce(arr):
        if ss>1:arr=arr.reshape(h,ss,w,ss,3).mean(axis=(1,3))
        return np.clip(arr+.5,0,255).astype('uint8')
    tiles[name]=(reduce(rgb),reduce(n*127.5+127.5),reduce(packed*255))
def flat(name,c,rough=.7,metal=0):tile(name,(10,10),a(c),rough,metal)
def pack():
    W=2048;pad=6
    buf=[np.zeros((W,W,3),dtype='uint8')+a(c,dtype='uint8') for c in ((61,38,20),(128,128,255),(255,186,0))]
    skyline=np.zeros(W,int)
    pos={}
    for name,imgs in sorted(tiles.items(),key=lambda it:-max(it[1][0].shape)):
        h,w=imgs[0].shape[:2];ww=w+2*pad;hh=h+2*pad
        rows=np.lib.stride_tricks.sliding_window_view(skyline,ww).max(axis=1)
        x=int(np.argmin(rows));y=int(rows[x])
        if y+hh>W:raise Exception('atlas overflows',name,y+hh)
        skyline[x:x+ww]=y+hh
        for out,img in zip(buf,imgs):
            out[y:y+hh,x:x+ww]=np.pad(img,((pad,pad),(pad,pad),(0,0)),mode='edge')
        pos[name]=((x+pad+.5)/W,1-(y+pad+.5)/W,(w-1)/W,-(h-1)/W)
    print('atlas',skyline.max(),round(skyline.mean()/W,2))
    for img,n in zip(buf,['Paint','Relief','ORM']):
        Image.fromarray(img).save('work/'+n+'.png',compress_level=2)
    return pos
# One skinned draw per group. Store UV on loops, so tubular seams remain welded.
meshes={}
cat='Outfit'
def newmesh():return dict(pts=[],faces=[],uv=[],w=[],morph={})
bones={}
def bone(name,p,q,parent=None):bones[name]=(tuple(p),tuple(q),parent);return name
def weight(*pairs):
    w=Counter()
    for b,f in pairs:
        if f<1e-6:continue
        if isinstance(b,dict):w.update({k:v*f for k,v in b.items()})
        else:w[b]+=f
    total=sum(v for k,v in w.most_common(4))
    return {k:round(v/total,7) for k,v in w.most_common(4)}
def blend(a,b,t):
    if t<=0:return a
    if t>=1:return b
    return weight((a,1-t),(b,t))
def chain(t,first,*rest):
    for start,end,nextbone in rest:
        if t<=end:return blend(first,nextbone,smooth((t-start)/(end-start)))
        first=nextbone
    return first
def patch(P,mat,W,wrap=False,loop=False,flip=False,caps=False,uv=None,skip=None,morph=None,group=None,capmat=None):
    P=a(P);h,w=P.shape[:2]
    assert P.shape==(h,w,3),P.shape
    M=meshes.setdefault(group or cat,newmesh())
    k=len(M['pts'])
    ids=np.arange(k,k+h*w).reshape(h,w)
    M['pts'].extend(P.reshape(-1,3).tolist())
    if callable(W):M['w'].extend(W(p,i,j) for i,row in enumerate(P) for j,p in enumerate(row))
    elif isinstance(W,(list,np.ndarray)):M['w'].extend(v for row in W for v in row)
    else:M['w'].extend([W]*(h*w))
    if morph:
        for key,d in morph.items():
            M['morph'].setdefault(key,{}).update({int(index):v.tolist() for index,v in zip(ids.ravel(),d.reshape(-1,3)) if v@v>1e-10})
    if uv is None:uv=np.stack(gridxy(w+wrap,h+loop),axis=-1)
    uv=a(uv)
    def face(f,coords,m):
        if flip:f=f[::-1];coords=coords[::-1]
        M['faces'].append(tuple(map(int,f)))
        M['uv'].append((m,np.asarray(coords,dtype='f').tolist()))
    for i in range(h-1+loop):
        ii=(i+1)%h
        for j in range(w-1+wrap):
            if skip and skip(i,j):continue
            jj=(j+1)%w
            face([ids[i,j],ids[ii,j],ids[ii,jj],ids[i,jj]],[uv[i,j],uv[i+1,j],uv[i+1,j+1],uv[i,j+1]],mat if not callable(mat) else mat(i,j))
    if caps:
        for side in ([0,-1] if caps is True else caps):
            ang=np.arange(w)*2*pi/w
            coords=np.stack([.5+.45*sin(ang),.5-.45*cos(ang)],-1)
            face(ids[side,::1 if side==0 else -1],coords[::1 if side==0 else -1],capmat or mat)
    return ids
def tube(points,r,mat,W,n=8,loop=False,vec=None,caps=True,flip=False,uv=None,**kw):
    p=a(points,dtype=float)
    if loop:axis=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0))
    else:axis=unit(np.gradient(p,axis=0))
    if vec is None:vec=np.eye(3)[np.argmin(abs(axis[0]))]
    if a(vec).ndim==2:
        b=unit(np.cross(axis,vec));d=unit(np.cross(b,axis))
    else:
        D=[]
        for tangent in axis:
            vec=unit(a(vec)-tangent*np.dot(vec,tangent));D.append(vec)
        d=a(D);b=np.cross(axis,d)
    if isinstance(r,tuple):rx,ry=r
    else:rx=ry=r
    angle=2*pi*np.arange(n)/n
    off=(d*ch(rx))[:,None]*ch(cos(angle))+(b*ch(ry))[:,None]*ch(sin(angle))
    P=p[:,None]+off
    patch(P,mat,W,wrap=True,loop=loop,caps=(not loop and caps),flip=flip,uv=uv,**kw)
    return P
def oval(c,r,mat,W,n=12,m=8,R=None,**kw):
    ang=2*pi*np.arange(n)/n
    lat=np.linspace(-1.48,1.48,m)
    P=np.stack([np.outer(cos(lat),sin(ang)),-np.outer(cos(lat),cos(ang)),np.outer(sin(lat),np.ones(n))],-1)*a(r)
    if R is not None:P=P@a(R).T
    P=P+a(c)
    patch(P,mat,W,wrap=True,caps=True,**kw)
    return P
def loft(rows,n=20,ang0=0,power=1):
    t,x,y,rx,ry=a(rows).T
    u=np.arange(n)*2*pi/n+ang0
    return np.stack([ch(x)+ch(rx)*np.sign(sin(u))*abs(sin(u))**power,
               ch(y)-ch(ry)*np.sign(cos(u))*abs(cos(u))**power,ch(t)+np.zeros(n)],-1)
def torus(c,r,thick,mat,W,axis=1,n=16,m=6,**kw):
    ang=2*pi*np.arange(n)/n
    p=np.zeros((n,3));p[:,(axis+1)%3]=r*cos(ang);p[:,(axis+2)%3]=r*sin(ang)
    tube(p+a(c),thick,mat,W,m,True,np.eye(3)[axis],**kw)
def rectpath(c,u,v,w,h,r):
    p=[]
    for i in range(4):
        for t in np.linspace(i*pi/2,(i+1)*pi/2,4):
            x=(w-r)*(1 if i in (0,3) else -1)+r*cos(t)
            y=(h-r)*(1 if i<2 else -1)+r*sin(t)
            p.append(c+a(u)*x+a(v)*y)
    return a(p)
def uvgrid(u,v):return np.stack(np.broadcast_arrays(u,v),-1)
def linearuv(w,v):return uvgrid(seq(w),ch(v))
def control(s):return '.L' if s==1 else '.R'
def body(p,i=0,j=0):
    return chain(p[2],'Chest',(185,263,'Spine'),(263,311,'Hips'))
def neck(p,i=0,j=0):
    return chain(p[2],'Head',(94,112,'Neck'),(121,148,'Chest'))
def leg(p,i=0,j=0):
    s=control(np.sign(p[0]))
    return chain(p[2],'Hips',(330,417,'Thigh'+s),(516,584,'Shin'+s),(725,775,'Foot'+s))
def arm(s):
    def weigh(p,i=0,j=0):
        lr=control(s);x,y,t=p
        f=(abs(x)-70)*.42+(t-164)*.907
        return chain(f,'UpperArm'+lr,(80,127,'Forearm'+lr),(188,219,'Hand'+lr))
    return weigh
def skeleton():
    bone('Root',(0,0,822),(0,0,773))
    bone('Hips',(0,0,365),(0,0,295),'Root')
    bone('Spine',(0,0,295),(0,0,219),'Hips')
    bone('Chest',(0,0,219),(0,-1,138),'Spine')
    bone('Neck',(0,-1,138),(0,-10,89),'Chest')
    bone('Head',(0,-10,89),(0,-11,32),'Neck')
    for s in (-1,1):
        l=control(s)
        bone('Clavicle'+l,(s*12,0,150),(s*71,1,170),'Chest')
        bone('UpperArm'+l,(s*71,1,170),(s*111,3,261),'Clavicle'+l)
        bone('Forearm'+l,(s*111,3,261),(s*150,-8,349),'UpperArm'+l)
        bone('Hand'+l,(s*150,-8,349),(s*168,-11,391),'Forearm'+l)
        bone('Thigh'+l,(s*39,0,369),(s*53,-9,564),'Hips')
        bone('Shin'+l,(s*53,-9,564),(s*70,8,755),'Thigh'+l)
        bone('Foot'+l,(s*70,8,755),(s*75,-42,809),'Shin'+l)
        bone('Toe'+l,(s*75,-42,809),(s*79,-75,809),'Foot'+l)
        bone('TailFront'+l,(s*66,-34,309),(s*101,-56,584),'Hips')
        bone('TailBack'+l,(s*37,36,309),(s*51,66,584),'Hips')
skeleton()
for script in ['paint','head','hair','clothes','arms','legs','gear']:
    if Path(script+'.py').exists():exec(compile(open(script+'.py').read(),script+'.py','exec'))
    print(script, {k:sum(len(f)-2 for f in m['faces']) for k,m in meshes.items()},flush=True)
# Merge coincident corners of the palpebral fissures, remove hidden thumb-patch vertices.
for group,M in meshes.items():
    reindex={};shared={};clean=[];cleanUV=[];used=set()
    for face in M['faces']:used.update(face)
    keep=[]
    for i,j in enumerate(M['pts']):
        if i not in used:continue
        key=tuple(round(q,6) for q in j)
        if group=='Portrait' and 59<j[2]<61 and i<3000 and key in shared:
            reindex[i]=shared[key]
        else:
            reindex[i]=len(keep);shared[key]=len(keep);keep.append(i)
    M['pts']=[M['pts'][i] for i in keep]
    M['w']=[M['w'][i] for i in keep]
    for morph,d in M['morph'].items():M['morph'][morph]={reindex[k]:v for k,v in d.items() if k in reindex}
    for f,(mat,uv) in zip(M['faces'],M['uv']):
        pairs=dict(zip([reindex[k] for k in f],uv))
        if len(pairs)<3:continue
        clean.append(tuple(pairs));cleanUV.append((mat,list(pairs.values())))
    M['faces']=clean;M['uv']=cleanUV
tex=pack()
for k,m in meshes.items():
    for mat,_ in m['uv']:assert mat in tiles,mat
    for W in m['w']:
        for b in W if isinstance(W,dict) else [W]:assert b in bones,b
    assert np.isfinite(m['pts']).all()
pickle.dump((bones,meshes,tex),open('work/patterns.bin','wb'))
print('Triangles:',sum(len(f)-2 for m in meshes.values() for f in m['faces']),'bones',len(bones))
