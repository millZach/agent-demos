from mathutils.bvhtree import BVHTree
from collections import Counter
dg=bpy.context.evaluated_depsgraph_get()
def handaudit(ob,t,details=False):
 scene.frame_set(t)
 ob=ob.evaluated_get(dg);me=ob.data
 tree=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(t.vertices) for t in me.loop_triangles],all_triangles=True)
 bones=[ob.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name.split('.')[0] for v in me.vertices]
 bads=Counter()
 for i,j in tree.overlap(tree):
  if i>=j:continue
  a=me.loop_triangles[i];b=me.loop_triangles[j]
  if set(a.vertices)&set(b.vertices):continue
  key='/'.join(sorted([bones[a.vertices[0]],bones[b.vertices[0]]]))
  bads[key]+=1
  if details:print(t,key,list(a.vertices),list(b.vertices))
 print(t,'self',sum(bads.values()),dict(bads))
if 'audit' in args:
 rig.animation_data.action=hands
 ob=[ob for ob in model.objects if ob.name.startswith('17') and ob.name.endswith('.L')][0]
 for t in [1,*range(14,22),*range(34,42),*range(54,62)]:
  handaudit(ob,t,t in [21,61])
 for ob in model.objects:
  me=ob.data
  bm=bmesh.new();bm.from_mesh(me)
  print(ob.name,'nonmanifold',sum(not e.is_manifold for e in bm.edges),'loose',sum(not v.link_edges for v in bm.verts),'small',sum(t.area<1e-12 for t in me.loop_triangles))
  bm.free()
 if 'details' in args:
  for t in (1,21,61):
   scene.frame_set(t)
   me=ob.evaluated_get(dg).data
   for i in list(range(302,309))+list(range(731,743)):
    loc=D((me.vertices[i].co-W(wrist(1)))/S)
    print('CO',t,i,tuple(round(loc.dot(a),1) for a in basis(1)))
if 'audit' in args:
 rig.animation_data.action=walk
 for t in (1,7,13,19):handaudit(ob if ob.name.startswith('17') else list(model.objects)[-1],t)
