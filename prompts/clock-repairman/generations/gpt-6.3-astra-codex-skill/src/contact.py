from mathutils.bvhtree import BVHTree
# calculate the pressure points during a pose using the actual deformed skin in drawing units
H=D.actions['Hands']
P=arm.pose.bones
arm.animation_data.action=H;arm.animation_data.action_slot=H.slots[0]
arm.data.pose_position='POSE'
o=next(o for o in D.objects if o.type=='MESH' and o.name.endswith('Skin.L'))
m=o.data;m.calc_loop_triangles()
F=np.array([list(t.vertices) for t in m.loop_triangles if t.material_index==0])
M=max(F.ravel())+1; V=np.array([list(v.co) for v in m.vertices[:M]])/S
W=np.zeros((M,len(o.vertex_groups)))
for pt in m.vertices[:M]:
 for z in pt.groups:W[pt.index,z.group]=z.weight
names=[g.name for g in o.vertex_groups]
grp=np.array([next((j+1 for j,a in enumerate(['Thumb','Index','Middle','Ring','Little']) if a in s),0) for s in names])
bodypart=grp[W[F].mean(1).argmax(1)]
rest=V[F].mean(1)
def skin(delta):
 A={}
 for k in names:
  b=P[k];B=b.bone.matrix_local
  if k in delta:q=b.rotation_quaternion@Quaternion((1,0,0),radians(delta[k]))
  else:q=b.rotation_quaternion
  x=B@q.to_matrix().to_4x4()@B.inverted()
  if b.parent.name in A:x=A[b.parent.name]@x
  A[k]=x
 # sort by depth in chain and use precomputed pose mapping for hand
 A={}
 for k in sorted(names,key=lambda n:len(P[n].parent_recursive)):
  b=P[k]
  if not k[-3].isdigit():A[k]=b.matrix@b.bone.matrix_local.inverted();continue
  B=b.bone.matrix_local
  q=b.rotation_quaternion@Quaternion((1,0,0),radians(delta.get(k,0)))
  A[k]=A[b.parent.name]@B@q.to_matrix().to_4x4()@B.inverted()
 T=np.array([A[k] for k in names])[:,:3];T[:,:,3]/=S
 return np.einsum('ij,ikj->ik',np.c_[V,np.ones(len(V))],(W@T.reshape(len(T),12)).reshape(-1,3,4))
def hits(Q):
 tree=BVHTree.FromPolygons(Q.tolist(),F.tolist(),all_triangles=True)
 a,b=np.array(tree.overlap(tree),int).reshape(-1,2).T
 sel=(a<b)&(np.linalg.norm(rest[a]-rest[b],axis=1)>13)
 return collections.Counter(tuple(sorted([int(bodypart[x]),int(bodypart[y])])) for x,y in zip(a[sel],b[sel]))
for frame in np.arange(1,67.1,.25):
 sc.frame_set(int(frame),subframe=frame%1);C.view_layer.update()
 base=hits(skin({}))
 print('FRAME',frame,'initial',dict(base))
