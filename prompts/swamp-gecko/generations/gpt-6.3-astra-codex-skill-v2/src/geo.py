from mathutils.bvhtree import BVHTree
import bmesh
from collections import defaultdict
def geometry(parts,label):
 dep=bpy.context.evaluated_depsgraph_get()
 trees=[];adj=defaultdict(set)
 for p in parts:
  evaluated=p.ob.evaluated_get(dep)
  bm=bmesh.new();bm.from_mesh(evaluated.data)
  bad=[e for e in bm.edges if not e.is_manifold or not e.is_contiguous]
  if bad or bm.calc_volume(signed=True)<=0:print('MESH ERROR',p.key,len(bad),bm.calc_volume(signed=True))
  if min(f.calc_area() for f in bm.faces)<1.e-9:print('TINY',p.key)
  bm.faces.ensure_lookup_table()
  tr=BVHTree.FromBMesh(bm)
  selfhit=[(a,b) for a,b in tr.overlap(tr) if a<b and not set(bm.faces[a].verts).intersection(bm.faces[b].verts)]
  if selfhit:print('SELF',label,p.key,len(selfhit),selfhit[:6])
  for pt,t in trees:
   if tr.overlap(t):
    adj[p.key].add(pt.key);adj[pt.key].add(p.key)
  trees.append((p,tr))
  bm.free()
 linked={'Mantle'}
 for k in range(len(parts)):
  linked.update(set.union(*(adj[key] for key in linked)))
 print('DETACHED',label,[p.key for p in parts if p.key not in linked])
 if label=='rest':
  for p in parts:print('links',p.key,sorted(adj[p.key]))
import rig
r=rig.rig_asset(parts,asset,1.)
for mode in ['rest','stretch','blink']:
 rig.pose(r,0.,mode)
 bpy.context.view_layer.update()
 geometry(parts,mode)
for i in range(32):
 rig.pose(r,i/32,frame=i)
 bpy.context.view_layer.update()
 geometry(parts,i)
