import bpy,os,numpy as np,sys,collections
from mathutils.bvhtree import BVHTree
exec(open('import.py').read())
o=bpy.data.objects['Evenfall']
mesh=o.data
labels=np.array([o.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name if v.groups else '-' for v in mesh.vertices])
F=[j for j in mesh.loop_triangles if j.material_index==0 and labels[j.vertices[0]].endswith('.R' if 'right' in args else '.L') and labels[j.vertices[0]].startswith(('Hand.','Ring1','Ring2','Ring3','Index','Little','Thumb','Middle'))]
faces=np.array([j.vertices[:] for j in F])
def derive(j):
 d=labels[j][:,:] if False else [s.split('.')[0] for s in labels[j]]
 return collections.Counter(d).most_common(1)[0][0]
name=[derive(j) for j in faces]
d=collections.defaultdict(list)
for f in [1,*range(13,22),*range(33,42),*range(53,62)]:
 change(gestures,f)
 deps=bpy.context.evaluated_depsgraph_get()
 ob=o.evaluated_get(deps);m=ob.to_mesh()
 p=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',p);p=p.reshape(-1,3)
 ob.to_mesh_clear();tree=BVHTree.FromPolygons(p.tolist(),faces.tolist(),all_triangles=True)
 pairs=collections.Counter()
 for i,j in tree.overlap(tree):
  if i>=j or len(set(faces[i])&set(faces[j])): continue
  a,b=sorted([name[i],name[j]])
  if a[:-1]==b[:-1]:continue
  pairs[(a,b)]+=1
 print(f,'  '.join(f'{a} {b} {v}' for (a,b),v in pairs.most_common() if v>=3))
 for k,n in pairs.items():d[k].append((n,f))
print('peak',[(k,max(v)) for k,v in d.items()])
