"""Offline fruit fracture and contact cache. The only simulated bodies are fruit and juice."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import numpy as np, math, random, pickle, time
from scipy.spatial import SphericalVoronoi,ConvexHull,Voronoi,cKDTree
from scipy.spatial.transform import Rotation
from itertools import combinations
from math import pi,cos,sin
r=np.random.default_rng(821)
def unit(p):
    return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1.e-8)
def fib(n):
    k=np.arange(n)
    z=1-(k+.5)*2/n
    a=2.39996322973*k
    return np.stack([np.sqrt(1-z*z)*np.cos(a),np.sqrt(1-z*z)*np.sin(a),z],axis=1)
scale=np.array([.466,.357,.341])
origin=np.array([0.,0.,1.516])
c0=unit(fib(71)+r.normal(size=(71,3))*.056)
sv=SphericalVoronoi(c0)
sv.sort_vertices_of_regions()
blocks=[]
def add(typ,cent,vs,fs,ms,rad,fixed=False):
    blocks.append((typ,cent,np.array(vs,dtype='f')-cent,fs,ms,rad,fixed))
def jitter(p,s):
    v=np.array([np.sin(p[1]*65+p[2]*72),np.cos(92*p[2]+p[0]*44),np.sin(p[0]*74-p[1]*51)])
    return unit(p+s*v)
def face(fs,ms,ids,ma,p):
    a,b,c=[p[i] for i in ids[:3]]
    if np.dot(np.cross(b-a,c-b),a)<0: ids=ids[::-1]
    fs.append(ids)
    ms.append(ma)
for i,poly in enumerate(sv.regions):
    outer=[]
    for j,k in zip(poly,poly[1:]+poly[:1]):
        u,v=sv.vertices[j],sv.vertices[k]
        steps=max(3,int(.5+np.linalg.norm(u-v)*19))
        for a in range(steps):
            q=unit(u+(v-u)*(a/steps))
            outer.append(jitter(q,.011))
    u=c0[i]
    n=len(outer)
    v=[u*scale]
    f=[]; mat=[]
    rings=5
    for j in range(1,rings+1):
        for o in outer:
            p=unit(u*(1-j/rings)+o*(j/rings))
            v.append(scale*p)
    for j in range(rings):
        for k in range(n):
            a=1+j*n+k
            b=1+j*n+(k+1)%n
            face(f,mat,[0,a,b] if j==0 else [a-n,a,b,b-n],0,v)
    flip=np.dot(np.cross(outer[1]-outer[0],outer[0]),outer[2]-outer[0])>0
    for depth,ma in [(.015,0),(.075,1),(.144,2),(.205,3)]:
        prev=len(v)-n
        for k,p in enumerate(outer):
            d=depth*(1+.085*sin(p[0]*27+p[1]*41+p[2]*53))
            v.append((1-d)*scale*jitter(p,depth*.047))
        for k in range(n):
            a=prev+k; b=prev+(k+1)%n
            side=[a,b,b+n,a+n]
            pts=[v[j] for j in side[:3]]
            if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),pts[0]-u*scale)<0: side=side[::-1]
            f.append(side); mat.append(ma)
    s=len(v)
    v.append(scale*u*.791)
    for k in range(n):
        a=s-n+k; b=s-n+(k+1)%n
        face(f,mat,[s,a,b],3,v)
        f[-1]=f[-1][::-1]
    cent=scale*u*.909
    add(0,cent,v,f,mat,.058,u[2]<-.584)
print('shells',len(blocks),flush=True)
# Irregular partitions inside the shell, closed by a dense layer of guard sites.
inside=unit(r.normal(size=(169,3)))*r.random((169,1))**(1/3)*.734
vor=Voronoi(np.r_[inside,fib(515)*.907])
for i,p in enumerate(inside):
    poly=vor.regions[vor.point_region[i]]
    pts=vor.vertices[poly]
    pts=unit(pts)*np.minimum(np.linalg.norm(pts,axis=1,keepdims=True),.795)*scale
    center=np.mean(pts,axis=0)
    pts=center+(pts-center)*.97
    hull=ConvexHull(pts)
    fs=[]; mats=[]
    for iv in hull.simplices:
        a,b,c=pts[iv]
        fs.append(list(iv if np.dot(np.cross(b-a,c-b),a-center)>0 else iv[::-1]))
        mats.append(3 if r.random()<.84 else 4)
    radius=(.75*hull.volume/pi)**(1/3)
    add(1,center,pts,fs,mats,.77*radius,(center[2]<-.178 and abs(center[0])<.19))
# Hard pits, macerated small pulp, translucent globules and atomised spray.
def body_sphere(n):
    p=fib(n); fs=[]
    for idx in ConvexHull(p).simplices:
        a,b,c=p[idx]
        fs.append(list(idx if np.dot(np.cross(b-a,c-b),a)>0 else idx[::-1]))
    return p,fs
for typ,num,n,ma in [(2,105,28,5),(3,257,13,4),(4,1440,12,6),(5,2350,7,7)]:
    geo,faces=body_sphere(n)
    for _ in range(num):
        cent=unit(r.normal(size=3))*scale*r.uniform(.23,.765)
        if typ==2:
            rad=r.uniform(.004,.006)
            v=geo*[.72,.43,1.46];v[:,:2]*=(1-.34*geo[:,2:3])
        elif typ==3:
            rad=r.uniform(.005,.020)
            v=geo*r.uniform(.6,1.19,(n,1))
        else:
            rad=r.uniform(.0025,.009)**1.02 if typ==4 else r.uniform(.00055,.0025)
            v=geo*[1,1,r.uniform(1,2.44)]
        add(typ,cent,cent+rad*v,faces,[ma]*len(faces),rad)
N=len(blocks)
print('bodies',N,flush=True)
kind=np.array([b[0] for b in blocks])
center=np.array([b[1] for b in blocks])
fixed=np.array([b[-1] for b in blocks])
radius=np.array([b[-2] for b in blocks])
p=center+origin
t=np.arange(N)
large=kind<2
liquid=kind>=4
orient=unit(r.normal(size=(N,3)))
spin=r.uniform(3,14,N)*np.where(kind<2,1,2)
vhat=unit(center/scale+r.normal(size=(N,3))*np.where(large[:,None],.18,.31))
# Sweep the release through the partitions over the course of the close-up.
release=.017+np.clip(.5+center[:,0]/.81,0,1)*.098
release+=r.uniform(-.005,.007,N)
release[~large]=r.uniform(.034,.128,(~large).sum())
release[fixed]=1.e4
v=vhat*r.uniform(.93,2.46,(N,1))
v[:,0]+=.6+np.where(large,.12,.51)
v[:,2]+=1.35+r.uniform(-.42,.56,N)
v[liquid]*=r.uniform(1.15,1.89,(liquid.sum(),1))
# Correlated fans, like a stretched curtain of juice pulled into threads.
sprays=[]
for k in range(19):
    a=r.uniform(0,6.283)
    start=np.array([r.choice([-.27,.25]),r.uniform(-.176,.176),r.uniform(-.112,.16)])
    d=unit(np.array([np.sign(start[0])*r.uniform(.3,1.3),cos(a),sin(a)+.36]))
    flow=d*r.uniform(2.,4.6)+[1.,0,1.3]
    tangent=unit(np.cross(d,[0.,0.,1.]))
    sprays.append((start,flow,tangent,.023+(start[0]+.27)*.103,r.uniform(.16,.39)))
    idx=np.where(liquid)[0][k*118:(k+1)*118]
    u=r.uniform(0,1,len(idx))[:,None]
    p[idx]=origin+start+r.normal(size=(len(idx),3))*.013
    v[idx]=flow*(.51+u*.77)+r.normal(size=(len(idx),3))*.17+r.uniform(-1,1,(len(idx),1))*tangent*.59
    release[idx]=sprays[-1][3]+r.normal(size=len(idx))*.009
vel0=v.copy()
elapsed=np.zeros(N)
rot=np.zeros(N)
sleep=np.zeros(N,bool)
rads=radius[:,None]
# Use the support points of the large pieces against the dirt.
verts=np.concatenate([b[2] for b in blocks if b[0]<2])
vi=np.repeat(np.where(large)[0],[len(b[2]) for b in blocks if b[0]<2])
def support(i):
    x=blocks[i][2]
    return -np.min(x@Rotation.from_rotvec(orient[i]*rot[i]).as_matrix()[2])
# Rasterize the upward surface of the irregular remnant for landing contacts.
field=np.zeros((401,321),float)
grid=np.array([.4,.32]);resolution=.002
for block in blocks:
    if not block[-1]:continue
    verts=block[2]+block[1]+origin
    points=(verts[:,:2]+grid)/resolution
    for faceids in block[3]:
        for kk in range(1,len(faceids)-1):
            vs=[faceids[0],faceids[kk],faceids[kk+1]]
            pts=points[vs]
            x0,y0=np.maximum(0,np.floor(pts.min(axis=0)).astype(int))
            x1,y1=np.minimum([400,320],np.ceil(pts.max(axis=0)).astype(int))
            if x0>x1 or y0>y1:continue
            a,b,c=pts
            M=np.array([b-a,c-a]).T
            if abs(np.linalg.det(M))<1.e-7:continue
            X,Y=np.mgrid[x0:x1+1,y0:y1+1]
            q=np.linalg.inv(M)@np.stack([X.ravel()-a[0],Y.ravel()-a[1]])
            ok=np.all(q>=0,axis=0)&(q.sum(axis=0)<=1)
            z=verts[vs,2]
            vals=(z[0]+(z[1:]-z[0])@q)*ok
            field[X,Y]=np.maximum(field[X,Y],vals.reshape(X.shape))
def basin_z(j):
    q=Rotation.from_rotvec(orient[j]*rot[j]).apply(blocks[j][2])
    x,y=np.clip(np.round((q[:,:2]+p[j,:2]+grid)/resolution).astype(int),[0,0],[400,320]).T
    return np.max(field[x,y]-q[:,2])
def clock(frame):
    x=frame-420.
    if x<0: return max(0,.140+x*.00188+.00000053*x*x)
    if x<15: return .140+x*.00188+x*x*((1/30-.00188)/30)
    return .140+15*(1/30+.00188)/2+(x-15)/30
times=np.array([clock(f) for f in range(343,601)])
hist=[]; curr=0.; hit=[]; has_hit=np.zeros(N,bool)
tops=np.full(N,.0)
bounds=np.where(kind<2,radius*1.8,radius*.88)
for frame,t1 in enumerate(times):
    while curr<t1-1.e-7:
        dt=min(.007,t1-curr); curr+=dt
        active=(release<=curr)&~sleep
        decay=np.where(kind==5,2.3,np.where(liquid,.87,.26))
        v[active]*=1-dt*decay[active,None]
        v[active,2]-=9.81*dt
        p[active]+=v[active]*dt
        rot[active]+=spin[active]*dt
        # Iterative, damped contact impulses between released chunks and the bowl.
        if curr<1.83:
            pairs=cKDTree(p[:240]).query_pairs(.149,output_type='ndarray')
            i,j=pairs.T
            ok=(active[i]|active[j])&((release[i]<=curr)|fixed[i])&((release[j]<=curr)|fixed[j])
            i,j=i[ok],j[ok]
            diff=p[i]-p[j]
            dist=np.linalg.norm(diff,axis=1)
            gap=(radius[i]+radius[j])*.9-dist
            ok=gap>0
            i,j=i[ok],j[ok];normal=diff[ok]/np.maximum(1.e-5,dist[ok,None])
            amp=-np.minimum(((v[i]*active[i,None]-v[j]*active[j,None])*normal).sum(axis=1),0)
            for a,b,sign in [(i,j,1),(j,i,-1)]:
                wt=active[a]*sign*np.where(active[b],.46,.94)
                np.add.at(p,a,normal*(gap[ok]*wt*.63)[:,None])
                np.add.at(v,a,normal*(amp*wt*1.16)[:,None])
        # Catch pulp in the remaining bowl. A sugary surface damps the spin.
        if curr>.323:
            rr=(p[:,0]/.275)**2+(p[:,1]/.192)**2
            rim=1.326+.024*np.minimum(rr,1.)
            for j in t[active&large&(rr<1)&(p[:,2]<rim+.169)&(p[:,2]>1.19)&(v[:,2]<0)]:
                z=basin_z(j)
                if p[j,2]>z:continue
                p[j,2]=z
                v[j,:2]*=.44
                v[j,2]=abs(v[j,2])*.114
                spin[j]*=.357
                if v[j,2]<.32:
                    sleep[j]=True;active[j]=False;v[j]=0.;spin[j]=0.
        # A stationary mast plus a shallow foot in the sand.
        inside=(p[:,2]<1.176+radius)&(abs(p[:,0])<.146+radius)&(abs(p[:,1])<.139+radius)&active
        ids=t[inside]
        if len(ids):
            m=p[ids]
            ds=np.array([.146-abs(m[:,0]),.139-abs(m[:,1]),1.176-m[:,2]]).T+radius[ids,None]
            ix=ds.argmin(axis=1)
            side=np.where(ix==2,1,np.sign(p[ids,ix]))
            p[ids,ix]+=side*ds[np.arange(len(ix)),ix]
            v[ids,ix]=side*np.maximum(abs(v[ids,ix])*.22,.04)
            v[ids,:2]+=unit(p[ids,:2])*.058
        # Use each irregular body's actual support points at the top and the sides.
        for j in t[active & large & (p[:,2]<1.39) & (abs(p[:,0])<.31) & (abs(p[:,1])<.31)]:
            q=Rotation.from_rotvec(orient[j]*rot[j]).apply(blocks[j][2])+p[j]
            ds=np.column_stack([.147-abs(q[:,0]),.140-abs(q[:,1]),1.177-q[:,2]])
            contacts=(ds>0).all(axis=1)
            if not contacts.any():continue
            depths=ds[contacts].max(axis=0)
            ix=depths.argmin()
            side=1. if ix==2 or p[j,ix]>0 else -1.
            p[j,ix]+=side*depths[ix]
            v[j,ix]=side*max(abs(v[j,ix])*.23,.034)
        ids=t[active&(p[:,2]<bounds+.089)&large]
        for i in ids:
            bounds[i]=support(i)
        hits=active&(p[:,2]<=bounds+np.where(large,-.0013,.0004))
        if hits.any():
            for j in t[hits&~has_hit&(kind<=3)]:
                hit.append((frame+343,int(kind[j]),float(radius[j]),float(p[j,0])))
            has_hit[hits]=True
            p[hits,2]=bounds[hits]+np.where(large[hits],-.0013,.0004)
            v[hits,2]=abs(v[hits,2])*np.where(kind[hits]<3,.255,.083)
            v[hits,:2]*=.69
            spin[hits]*=.65
            rest=hits&((v[:,2]<.27)|liquid)
            sleep[rest]=True
            v[rest]=0.
    hist.append((p.copy().astype('f'),rot.copy().astype('f')))
    if frame%45==0:print('frame',frame+343,'asleep',int(sleep.sum()),flush=True)
print('still moving',np.where(~fixed&~sleep)[0][:40],flush=True)
print('max height',max(v[0][:,2].max() for v in hist))
vs=np.concatenate([b[2] for b in blocks])
ids=np.repeat(np.arange(N),[len(b[2]) for b in blocks])
fs=[]; mats=[]; base=0
for typ,cent,verts,faces,m,rad,stuck in blocks:
    fs.extend([[int(a+base) for a in f] for f in faces]); mats.extend(m);base+=len(verts)
cache=dict(base=vs.astype('f'),center=center.astype('f'),ids=ids.astype('i'),faces=fs,mats=mats,
    pos=np.stack([z[0] for z in hist]),rot=np.stack([z[1] for z in hist]),axis=orient.astype('f'),times=times,
    fixed=fixed,kind=kind,sprays=sprays,release=release,hit=hit)
with open('fruit.bin','wb') as fp:pickle.dump(cache,fp,protocol=4)
np.savetxt('patter.csv',np.array(hit),delimiter=',',fmt='%.5f')
print('completed',len(vs),len(fs),flush=True)
