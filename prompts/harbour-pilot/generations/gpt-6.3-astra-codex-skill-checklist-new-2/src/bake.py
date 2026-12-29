# Ray-bake exterior occlusion into the unique atlas islands
import numpy as np,sys,pickle,os,math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
os.chdir('/path/to/pilot')
ob,bones,charts,sz=pickle.load(open('work/pilot.dat','rb'))
p=[];t=[];u=[];areas=[];polys=[]
allow=('Weathered','Tendons','Pewter','Storm','Collar','Oilcloth','Turn down','Sailcloth','Aran','Boots','Sleeve','Twist')
for k,b in ob.items():
 r=len(p)
 p.extend(b['p'])
 for f,uv,mat in zip(b['f'],b['uv'],b['m']):
  for j in range(1,len(f)-1):
   t.append([r+f[0],r+f[j],r+f[j+1]])
   if mat.startswith(allow):
    x,y,w,h=charts[mat]
    u.append([((x+a*(w-1))/2,(y+v*(h-1))/2) for a,v in [uv[0],uv[j],uv[j+1]]])
    areas.append(0.71 if mat.startswith(('Oilcloth','Sleeve','Storm','Collar')) else .51 if mat.startswith(('Aran','Weathered')) else .42)
    polys.append(len(t)-1)
p=np.array(p);t=np.array(t)
normals=np.zeros_like(p)
v=p[t]
a=np.cross(v[:,2]-v[:,0],v[:,1]-v[:,0])
a/=np.maximum(1.e-9,np.linalg.norm(a,axis=1)[:,None])
for i in range(3):np.add.at(normals,t[:,i],a)
normals/=np.maximum(1.e-8,np.linalg.norm(normals,axis=1)[:,None])
tree=BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
N=72;ti=np.arange(N)+.5;rad=np.sqrt(ti/N);theta=ti*2.39996
dirs=[Vector(l) for l in np.stack((np.cos(theta)*rad,np.sin(theta)*rad,np.sqrt(1-rad*rad)),axis=1)]
Z=Vector((0,0,1));occl=np.zeros(len(p))
for i in np.unique(t[polys].ravel()):
 n=Vector(normals[i])
 if n.length<.6:continue
 q=Z.rotation_difference(n);o=Vector(p[i])+n*.19
 shadows=0
 for d in dirs:
  h=tree.ray_cast(o,q@d,40.)
  if h[0] is not None:shadows+=1/(1.+h[3]/10)
 occl[i]=shadows/N
print('Baked',len(p),'pts')
np.savez('work/ao.npz',uv=u,f=t[polys],values=occl,amt=areas)

