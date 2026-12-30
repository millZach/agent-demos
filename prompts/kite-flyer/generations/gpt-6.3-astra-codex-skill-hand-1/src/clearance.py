import os,sys,bpy,numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[-1]))
sc=bpy.context.scene
def obj(name):
 ob=next(o for o in sc.objects if o.name.startswith(name+' '))
 return (ob,[tuple(f.vertices) for f in ob.data.loop_triangles])
def sample(key):
 o,tris=key
 ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.data
 v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel());V=v.tolist()
 return BVHTree.FromPolygons(V,tris,all_triangles=True),V
arms=obj('08')
gear=[obj('12'),obj('13')]
for action in bpy.data.actions:
 if action.name not in ('Walk','Hands'):continue
 arm=bpy.data.objects['Kite']
 arm.animation_data.action=action;arm.animation_data.action_slot=action.slots[0]
 minimum=[(999.,0),(999.,0)]
 hits=[]
 for i in (range(96) if action.name=='Walk' else [0,48,72,120,144,192,216,264]):
  t=i/4+1
  sc.frame_set(int(t),subframe=t-int(t))
  tree,v=sample(arms)
  for j,k in enumerate(gear):
   tree2,v2=sample(k)
   pairs=tree.overlap(tree2)
   if pairs:hits.append((j,t,len(pairs)))
   dist=min(tree.find_nearest(x)[-1] for x in v2)
   minimum[j]=min(minimum[j],(round(dist*1000,3),t))
 print(action.name,'nearest mm & frame for reel, bag',minimum,'hits',hits)
