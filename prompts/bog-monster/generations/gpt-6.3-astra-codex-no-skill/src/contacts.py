from mathutils.bvhtree import BVHTree
import itertools
def contacts(label):
 deps=bpy.context.evaluated_depsgraph_get()
 ev=mob.evaluated_get(deps)
 vs=[v.co.copy() for v in ev.data.vertices]
 parts=[];a=0;f=0
 for i,g in enumerate(shapes):
  m,n=g['p'].shape[:2]
  k=m*n;num=(m-1)*n+2
  ps=vs[a:a+k];pts=np.array(ps)
  parts.append((g['name'],pts.min(axis=0),pts.max(axis=0),BVHTree.FromPolygons(ps,[[u-a for u in face] for face in fs[f:f+num]])))
  a+=k;f+=num
 con={i:set() for i in range(len(parts))}
 for i,j in itertools.combinations(range(len(parts)),2):
  ni,ai,bi,tree=parts[i];nj,aj,bj,tr=parts[j]
  if any(bi<aj) or any(bj<ai):continue
  if tree.overlap(tr):
   con[i].add(j);con[j].add(i)
 users=set([0])
 while True:
  old=len(users)
  for k in list(users):users.update(con[k])
  if len(users)==old:break
 arr=[(i,p[0]) for i,p in enumerate(parts) if i not in users]
 print('DISCONNECTED',label,len(arr),arr,flush=True)
 print('Low',min(p.z for p in vs))
 return con
if 'rig' not in args:contacts('Base')
if 'rig' in args:
 for a,frames in [(attack,[1,7,18,22,30,33,35,38,42,49,65]),(walk,[1,6,11,15,17,24,28,31,33])]:
  arm.animation_data.action=a
  for f in frames:
   sc.frame_set(f)
   contacts(a.name+str(f))
 arm.animation_data.action=attack;sc.frame_set(1)
