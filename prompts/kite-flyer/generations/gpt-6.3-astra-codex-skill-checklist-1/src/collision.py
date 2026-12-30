from mathutils.bvhtree import BVHTree as BV
from collections import Counter
def idxinfo(m):
 m.obj.data.calc_loop_triangles()
 # only the colour layer
 tris=np.array([t.vertices[:] for t in m.obj.data.loop_triangles if t.material_index==0],'i')
 names=[max(weights(w),key=weights(w).get) for w in m.W]
 m.tr=tris;m.nam=np.array([Counter(names[i] for i in t).most_common(1)[0][0] for t in tris]);m.centres=np.array(m.pts)[tris].mean(1)
for m in parts:idxinfo(m)
def getp(m):
 e=m.obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 p=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',p)
 p=p.reshape((-1,3))/U;e.to_mesh_clear();p[:,2]=752-p[:,2]
 return p
def tree(m,p):return BV.FromPolygons(p.tolist(),m.tr.tolist(),all_triangles=True)
def contacts(m,n):
 p=getp(m);t=tree(m,p);q=getp(n) if n!=m else p;u=tree(n,q) if n!=m else t
 hit=np.array(t.overlap(u),'i').reshape((-1,2))
 if n==m:
  a,b=hit.T
  # ignore edge neighbours and narrow creases
  ok=(a<b)&(np.linalg.norm(m.centres[a]-m.centres[b],axis=1)>5)&~((m.tr[a][:,:,None]==m.tr[b][:,None,:]).any(axis=(1,2)))
  if n==A:ok&=m.centres[a,0]>0
  hit=hit[ok]
 return hit,p,q
def grouping(m,n,verbose=False):
 hit,p,q=contacts(m,n)
 result=defaultdict(list)
 for a,b in hit:
  k1=m.nam[a].split('.')[0];k2=n.nam[b].split('.')[0]
  result[k1+'/'+k2].append(np.mean(p[m.tr[a]],axis=0))
 return {k:len(v) if not verbose else [len(v),list(map(round,np.mean(v,axis=0)))] for k,v in result.items()}
def handcheck():
 for f in [0,12,*range(13,21),*range(32,41),*range(52,61)]:
  useact(HA,f)
  print('hand',f,grouping(A,A,True))
  if f in [20,34]:
   for name in ['thumb','index','middle','ring','little']:
    loc=[(pb[name+'.0%d.L'%i].head-C((151,-5,311)))/U for i in range(1,4)]+[(pb[name+'.03.L'].tail-C((151,-5,311)))/U]
    print(name,np.array([[D(x).normalized().dot(p) for x in axes(1)] for p in loc]).round(1).tolist())
def walkcheck():
 for f in range(24):
  useact(WA,f)
  print('walk',f,'hands vs reel',grouping(A,R,True),'hips vs reel',grouping(P,R,True),'pouch', {k:v for k,v in grouping(P,G,True).items() if 'pouch' in k},'shirt/jacket',grouping(T,J,True) if f%5==0 else '')
if 'hc' in args:handcheck()
if 'wc' in args:walkcheck()
if 'detail' in args:
 for f in [20,40,60]:
  useact(HA,f);hit,p,q=contacts(A,A)
  print('DETAIL',f,len(hit),'mid',len(A.pts)//2)
  for i,j in hit:
   if ('index' in A.nam[i] or 'little' in A.nam[i] or 'thumb' in A.nam[j] or 'hand' in A.nam[j]):
    print(A.nam[i],A.tr[i]-len(A.pts)//2,A.nam[j],A.tr[j]-len(A.pts)//2)
if 'deep' in args:
 for k in range(24*6):
  useact(WA,k/6)
  for pair in [(A,R),(A,G),(A,P),(P,R),(A,A)]:
   h=grouping(*pair,True)
   if h:print('Deep walk',k/6, pair[0].name[:2],pair[1].name[:2],h)
 for k in range(72*5):
  f=k/5
  if any(x<f<y for x,y in [(0,12),(20,32),(40,52),(60,72)]):continue
  useact(HA,f)
  h=grouping(A,A,True)
  if h:print('Deep Hands',f,h)
if 'wear' in args:
 rig.data.pose_position='REST';bpy.context.view_layer.update()
 print('resting',grouping(P,R,True))
 h,p,q=contacts(P,R)
 print('points',np.round(p[P.tr[h[:,0]]].mean(1),1).tolist()[:25])
 for m in (T,J,G,P):
  print(m.name,grouping(A,m,True))
