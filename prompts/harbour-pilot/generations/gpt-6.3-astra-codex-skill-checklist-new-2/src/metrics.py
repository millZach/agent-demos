from mathutils.bvhtree import BVHTree
from collections import Counter
def inspect_clip():
 dg=C.evaluated_depsgraph_get()
 pairs=[(1,11),(1,12),(6,11),(6,12),(10,14),(10,16),(10,20),(10,22),(10,23),(11,14),(12,14),(13,14),(13,19),(13,21),(14,15),(14,16),(14,17),(14,18),(14,20),(14,22),(14,23),(15,18),(16,17),(16,22),(16,23),(19,23),(19,22),(20,23)]
 ids={int(o.name[:2]):o for o in meshes}
 print(' '.join('%s.%s'%t for t in pairs))
 for f in range(0,30):
  arm.data.pose_position='POSE' if f else 'REST'
  S.frame_set(f or 1)
  C.view_layer.update()
  trees={i:BVHTree.FromObject(o,dg) for i,o in ids.items()}
  counts=[len(trees[a].overlap(trees[b])) for a,b in pairs]
  boot=ids[17].evaluated_get(dg)
  foot=arm.pose.bones['Foot.L'].head
  print('pose %2d '%f,' '.join('%3d'%n if n else '  -' for n in counts),'min h',*[round(min(v.co.z for v in boot.data.vertices if k*v.co.x>0)/unit,2) for k in [-1,1]],'foot',round(foot.y/unit,1),round(foot.z/unit,1))
 for o in meshes:
  import bmesh
  bm=bmesh.new();bm.from_mesh(o.data)
  issues=[e for e in bm.edges if e.is_manifold and not e.is_contiguous]
  opens=[e for e in bm.edges if e.is_boundary]
  print(o.name,'open',len(opens),'bad direction',len(issues),'singular',sum(e.calc_length()<1e-7 for e in bm.edges),'nonmanifold',sum(len(e.link_faces)>2 for e in bm.edges),'isolated',sum(len(v.link_edges)==0 for v in bm.verts))
  bm.free()
inspect_clip()
