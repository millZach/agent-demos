from mathutils.bvhtree import BVHTree
import numpy as np
geo={o.name[:2]:o for o in obs}
shoe=geo['09'];mitten=geo['04']
def positions(key,dep):
 m=geo[key].evaluated_get(dep).data
 xyz=np.empty(len(m.vertices)*3,np.float32)
 m.vertices.foreach_get("co",xyz)
 return xyz.reshape(-1,3)*480.
def bv(key,dp):
 return BVHTree.FromObject(geo[key],dp)
minimum=1
for F in range(1,26):
 sc.frame_set(F)
 dp=bpy.context.evaluated_depsgraph_get()
 xyz=positions('09',dp);hand=positions('04',dp)
 a=xyz[xyz[:,0]>0];b=xyz[xyz[:,0]<0]
 handR=hand[len(hand)//2:];handL=hand[:len(hand)//2]
 parts={k:bv(k,dp) for k in ('08','04','07','03','05','12','06')}
 col=[len(parts[a].overlap(parts[b])) for a,b in [('08','04'),('07','04'),('03','04'),('08','06'),('05','12')]]
 print("Stride",F,"Feet",round(a[:,2].min(),2),round(b[:,2].min(),2),"Hnd",handR.mean(axis=0).astype(int),handL.mean(axis=0).astype(int),"Collisions",col)
 for a,b in [('05','12'),('08','06'),('07','04')]:
  if F not in [1,7,10,13,16,17,18,19,20]:continue
  pairs=parts[a].overlap(parts[b])
  if pairs:
   m=geo[b].evaluated_get(dp).data
   indices=list(set(v for _,idx in pairs for v in m.polygons[idx].vertices))
   pts=positions(b,dp)[indices]
   print('intersections',F,b,pts.min(0).astype(int),pts.max(0).astype(int))
 if F==1:full=[positions(k,dp) for k in geo]
 if F==25:print('loop error',max(abs(positions(k,dp)-v).max() for k,v in zip(geo,full)))
sc.frame_set(1)
