from mathutils.bvhtree import BVHTree
import bmesh
from collections import Counter,defaultdict
def analyze():
 pts=[];ff=[];names=[];islands=[]
 for m in meshes:
  me=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
  b=bmesh.new();b.from_mesh(me)
  print(m.name,len(me.vertices),'tiny',sum(p.area<1e-11 for p in me.loop_triangles),'nonmanifold',sum(not e.is_manifold for e in b.edges),'inconsistent',sum(e.is_manifold and not e.is_contiguous for e in b.edges))
  def groups():
   while True:
    v=next((q for q in b.verts if not q.tag),None)
    if not v:return
    usable=[v]
    for p in usable:
     for edge in p.link_edges:
      q=edge.other_vert(p)
      if not q.tag:q.tag=True;usable.append(q)
    yield usable
  idx=len(pts)
  ids={}
  for vertices in groups():
   for v in vertices:ids[v.index]=len(islands)
   islands.append((m.name,vertices[0].index,[(q.co[:]) for q in vertices]))
  pts.extend(q.co.copy() for q in me.vertices)
  for f in me.loop_triangles:
   ff.append(tuple(i+idx for i in f.vertices));names.append(ids[f.vertices[0]])
  b.free()
 tree=BVHTree.FromPolygons(pts,ff,all_triangles=True)
 adj=defaultdict(set);counter=Counter()
 for a,b in tree.overlap(tree):
  if b==a:continue
  if names[a]!=names[b]:
   adj[names[a]].add(names[b])
  elif a<b and not set(ff[a]).intersection(ff[b]):counter[islands[names[a]][:2]]+=1
 vis={0};queue=[0]
 for a in queue:
  for b in adj[a]:
   if b not in vis:queue.append(b);vis.add(b)
 print('self',len(counter),counter.most_common(15))
 for nm,ind in counter:
  pairs=set()
  for a,b in tree.overlap(tree):
   if names[a]==names[b] and a<b and not set(ff[a]).intersection(ff[b]) and islands[names[a]][:2]==(nm,ind):pairs.add((ff[a][0]-sum(len(m.data.vertices) for m in meshes[:list(x.name for x in meshes).index(nm)])-ind,ff[b][0]-sum(len(m.data.vertices) for m in meshes[:list(x.name for x in meshes).index(nm)])-ind))
  if ind not in [1054,1776]:print(nm,ind,sorted(pairs)[:20])
 print('joined islands',len(vis),'of',len(islands))
 for k,it in enumerate(islands):
  if k in vis:continue
  name,v,ps=it
  avg=Vector(tuple(sum(x)/len(x)/sc for x in zip(*ps)))
  if False:continue
  print('unconnected',name,v,len(ps),'at',tuple(round(x,2) for x in (avg.x,avg.y,752-avg.z)))
analyze()
