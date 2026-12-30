import numpy as np,pickle,sys,time,ctypes,os
from PIL import Image
from scipy import ndimage as nd
t0=time.time()
P,W,F,C,B=pickle.load(open('form.bin','rb'))
N=2048
pad=6
def pack(d):
 rect=[(i,max(9,round(u*d)),max(9,round(v*d))) for i,(tag,u,v) in enumerate(C)]
 rect.sort(key=lambda q:-q[2])
 out={};rows=[]
 for i,w,h in rect:
  for row in rows:
   if row[0]+w+pad*2<=N:break
  else:
   y=sum(r[2] for r in rows)
   if y+h+pad*2>N or w+pad*2>N:return None
   row=[0,y,h+pad*2];rows.append(row)
  out[i]=[row[0]+pad,row[1]+pad,w,h];row[0]+=w+2*pad
 return [out[i] for i in range(len(C))]
d=2.
while not (rect:=pack(d)):d-=.01
print('density',round(d,2),'fill',sum(w*h for x,y,w,h in rect)/N**2,flush=True)
pickle.dump((N,rect),open('atlas.bin','wb'))
lib=ctypes.CDLL(os.path.abspath('kiln.so'))
ptr=lambda a:ctypes.c_void_p(a.ctypes.data)
T=[];Fidx=[[] for c in C]
for i,(c,q,uv) in enumerate(F):
 for k in range(2,len(q)):
  ids=[q[0],q[k-1],q[k]];T.append(ids)
  if c in range(16,len(C)) and P[ids,0].mean()<-.1 and C[c][0] not in ('spike','tongue'):continue
  Fidx[c].append((ids,[uv[0],uv[k-1],uv[k]]))
T=np.array(T);g=P[T];cross=np.cross(g[:,2]-g[:,0],g[:,1]-g[:,0])
normals=np.zeros_like(P)
for jj in range(3):np.add.at(normals,T[:,jj],cross)
normals/=np.linalg.norm(normals,axis=1,keepdims=True).clip(1.e-9)
g=np.ascontiguousarray(g,'f');lib.init(ptr(g),len(T))
charts=[]
if 'raster' in sys.argv or not os.path.exists('charts.bin'):
 for i,(x,y,w,h) in enumerate(rect):
  idx,uv=zip(*Fidx[i]);idx=np.array(idx)
  arr=np.ascontiguousarray(np.concatenate([np.array(uv)*[w-1,h-1],P[idx],normals[idx]],axis=2),'f')
  block=np.zeros((h,w,6),'f')
  lib.raster(len(arr),ptr(arr),w,h,ptr(block))
  hole=block[:,:,1]<1.
  if hole.any():
   ix=nd.distance_transform_edt(hole,return_distances=False,return_indices=True)
   if hole.all():raise RuntimeError((i,C[i]))
   block[hole]=block[ix[0][hole],ix[1][hole]]
  pos,nn=np.split(block,2,axis=2);nn=nn/np.maximum(.0001,np.linalg.norm(nn,axis=2,keepdims=True))
  charts.append([np.ascontiguousarray(pos),np.ascontiguousarray(nn),np.ones((h,w),'f')])
 print('raster',time.time()-t0,flush=True)
 if 'quick' not in sys.argv:
  for i,(p,n,ao) in enumerate(charts):
   # sample a smaller contact field then filter before upscaling
   k=2 if min(ao.shape)>29 else 1
   sub=np.zeros_like(ao[::k,::k]);ps=np.ascontiguousarray(p[::k,::k]);ns=np.ascontiguousarray(n[::k,::k])
   lib.occlusion(ptr(ps),ptr(ns),ptr(sub),sub.size,14 if 'high' not in sys.argv else 32)
   sub=nd.gaussian_filter(sub,.84)
   if k>1:sub=nd.zoom(sub,np.divide(ao.shape,sub.shape),order=1)
   ao[:]=sub
  print('ao',time.time()-t0,flush=True)
 pickle.dump(charts,open('charts.bin','wb'))
else:
 charts=pickle.load(open('charts.bin','rb'))
if 'only' not in sys.argv:exec(open('paint.py').read())
