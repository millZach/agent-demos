exec(open('inspectmotion.py').read().split('for act in bpy.data.actions:')[0])
smallIDs={k:unvec(fmid[isles==k].mean(0))for k in set(isles)}
size=Counter(isles)
def links(p):
 tree=BVHTree.FromPolygons(p.tolist(),faces.tolist(),all_triangles=True)
 hits=np.array(tree.overlap(tree))
 X=isles[hits[:,0]];Y=isles[hits[:,1]]
 seeds=np.unique(np.column_stack((X[X<Y],Y[X<Y])),axis=0)
 parent={k:k for k in smallIDs}
 def walk(q):
  while parent[q]!=q:q=parent[q]
  return q
 for aa,bb in seeds:parent[walk(aa)]=walk(bb)
 return set(k for k in parent if walk(k)!=walk(skin))
for act in bpy.data.actions:
 arm.animation_data.action=act;arm.animation_data.action_slot=act.slots[0]
 print(act.name,act.frame_range[:],len(smallIDs),flush=True)
 report=defaultdict(list)
 sample=1 if 'all' in args else 5
 for f in range(0,int(act.frame_range[1])+1,sample):
  scene.frame_set(f)
  for k in links(points()):report[k].append(f)
 print(len(report),'loose parts')
 for k in sorted(report,key=lambda v:-size[v]):print(int(k),smallIDs[k],size[k],report[k][:24],flush=True)
