# Relax and turn the fingers in the neutral bind. Keys are compensated in local space.
offsetQ={}
def restFingers(A,L):
 def mat(k):
  b=A['bones'][k];Y=unit(b[1]-b[0]);X=unit(cross(Y,b[2]))
  m=np.eye(4);m[:3,:3]=np.stack([X,Y,cross(X,Y)],1);m[:3,3]=b[0]
  return m
 P=A['verts'];F=A['faces']
 # adjust the control points on fingertip and wrist rings, keeping the same cage
 nv=len(P)
 fine=hands._finer(P,F,A['uv'])[0][:nv]
 for i,p in enumerate(P):
  fingers=sum(w[i] for k,w in A['weights'].items() if k[-1].isdigit())
  f=.29+.53*fingers
  if i<len(hands.D['slim']):P[i]=mix(p,fine[i],f)
 B=A['bones'];M={};posed=np.zeros_like(P);wSum=np.zeros(len(P))
 i=hands.POSES.index('relaxed')
 for j,n in enumerate(hands.BONES):
  if not n[-1].isdigit():M[n]=np.eye(4)
  else:
   g=.63 if n.startswith("Thumb") else .56 if n.startswith("Little") else .49
   a,b=[Euler([float(v) for v in np.radians(hands.D[h+"_poses"][i,j])]).to_quaternion() for h in ['slim','broad']]
   q=Quaternion().slerp(a.slerp(b,.72),g)
   if L=='.R':q=Quaternion((q.w,q.x,-q.y,-q.z))
   offsetQ[n+L]=q
   T=mat(n);m=M['Hand' if n[-1]=='1' else n[:-1]+str(int(n[-1])-1)]@T@arr(q.to_matrix().to_4x4())@np.linalg.inv(T)
   M[n]=m;a,b,z=B[n]
   B[n]=(m[:3,:3]@a+m[:3,3],m[:3,:3]@b+m[:3,3],m[:3,:3]@z)
  w=A['weights'][n];m=M[n];posed+=w[:,None]*(P@m[:3,:3].T+m[:3,3]);wSum+=w
 A['verts']=posed/wSum[:,None]
def compensate(action):
 for n,q in offsetQ.items():
  path=arm.pose.bones[n].path_from_id('rotation_quaternion')
  channels=[c for c in fcurves(action) if c.data_path==path]
  channels.sort(key=lambda c:c.array_index)
  if len(channels)!=4:continue
  for keys in zip(*(c.keyframe_points for c in channels)):
   r=q.inverted()@Quaternion([k.co.y for k in keys])
   for k,a in zip(keys,r):k.co.y=a
  for c in channels:c.update()
