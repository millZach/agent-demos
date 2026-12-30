# Local contact occlusion for UV islands. Bake in bind pose and exclude shared swatches.
import pickle,numpy as np,time,math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
V,F,uv,_,_=pickle.load(open('work/model.dat','rb'))
mask=pickle.load(open('work/unique.dat','rb'))
A=640
U=np.array(uv)*[A,-A]+[0,A]
P=np.array(V);tt=time.monotonic()
T=[];uvt=[];i=0;primary=[]
for f,m in zip(F,mask):
 for j in range(2,len(f)):
  if m and len(f)<5:
   primary.append(len(T))
   uvt.append([i,i+j-1,i+j])
  T.append([f[0],f[j-1],f[j]])
 i+=len(f)
bvh=BVHTree.FromPolygons(V,T,all_triangles=True,epsilon=0)
T=np.array(T)[primary];uvt=U[uvt]
s1=uvt[:,1]-uvt[:,0];s2=uvt[:,2]-uvt[:,0];o=uvt[:,0]
D=s1[:,0]*s2[:,1]-s1[:,1]*s2[:,0]
mn=np.ceil(uvt.min(1)-.5).astype(int);mx=np.floor(uvt.max(1)-.5).astype(int)
W=np.maximum(0,mx[:,0]+1-mn[:,0]);H=np.maximum(0,mx[:,1]+1-mn[:,1])
count=W*H
id=np.repeat(np.arange(len(count)),count)
k=np.arange(len(id))-(np.cumsum(count)-count)[id]
x=k%W[id]+mn[id,0];y=k//W[id]+mn[id,1]
dx=x+.5-o[id,0];dy=y+.5-o[id,1]
u=(dx*s2[id,1]-dy*s2[id,0])/D[id]
v=(dy*s1[id,0]-dx*s1[id,1])/D[id]
m=(u>=0)&(v>=0)&(u+v<=1)
id=id[m];xy=np.stack([x[m],y[m]],axis=1);wts=np.stack([1-u[m]-v[m],u[m],v[m]],axis=1)
p=P[T];normal=-np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
samples=(p[id]*wts[:,:,None]).sum(axis=1)
print('baking',len(id),'surface samples',time.monotonic()-tt,flush=True)
N=27
dirs=[]
for j in range(N):
 r=math.sqrt((j+.5)/N)
 angle=math.pi*(3-math.sqrt(5))*j
 dirs.append(Vector((r*math.cos(angle),r*math.sin(angle),math.sqrt(1-r*r))))
AO=np.zeros((A,A),np.float32)
for (x,y),q,n in zip(xy.tolist(),samples.tolist(),normal[id].tolist()):
 N0=Vector(n)
 R=N0.to_track_quat('Z','Y')
 point=Vector(q)+N0*.085
 o=0.
 for d in dirs:
  distance=bvh.ray_cast(point,R@d,14.75)[3]
  if distance is not None:o+=max(0,1-distance/14.75)
 AO[y,x]=min(.96,o/N)+.00001
np.save('work/occlusion.npy',AO)
print('AO complete',time.monotonic()-tt)

