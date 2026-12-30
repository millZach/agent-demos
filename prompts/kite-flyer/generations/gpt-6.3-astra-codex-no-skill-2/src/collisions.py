from mathutils.bvhtree import BVHTree
from collections import Counter,defaultdict
def selfcross(ob):
 g=bpy.context.evaluated_depsgraph_get()
 ev=ob.evaluated_get(g).data
 vv=[v.co for v in ev.vertices]
 ff=[tuple(p.vertices) for p in ev.loop_triangles if vv[p.vertices[0]].x>0]
 def label(i):
  v=ob.data.vertices[i]
  group=ob.vertex_groups[max(v.groups,key=lambda a:a.weight).group].name
  return group.split('.')[0]
 tree=BVHTree.FromPolygons(vv,ff,all_triangles=True)
 pairs=Counter()
 edges=defaultdict(list)
 for a,b in tree.overlap(tree):
  if a<=b:continue
  if set(ff[a]).intersection(ff[b]):continue
  key=tuple(sorted((label(ff[a][0]),label(ff[b][0]))))
  pairs[key]+=1
  edges[key].append((ff[a][0],ff[b][0]))
 return {k:(v,edges[k][0]) for k,v in pairs.items()}
ob=bpy.data.objects['Bare hands and forearms']
rig.animation_data.action=hands
for i in [1]+[n+j*.25 for n in (13,33,53) for j in range(33)]:
 scene.frame_set(int(i),subframe=i-int(i));print('CROSS',i,selfcross(ob))
exec(open('measure.py').read())
