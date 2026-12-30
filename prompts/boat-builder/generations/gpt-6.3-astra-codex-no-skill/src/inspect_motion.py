from mathutils.bvhtree import BVHTree
import numpy as np
from collections import defaultdict
groups=pickle.load(open('work/groups','rb'))
V,F,_,w,B=pickle.load(open('work/model.dat','rb'))
V=np.array(V);F=[tuple(f) for f in F]
FBy=defaultdict(list)
for n,g in enumerate(groups):
 f=F[n]
 if g=='Waxed apron' and np.mean(V[list(f),2])<322:g='Bib'
 if g=='Twill' and np.mean(V[list(f),2])<347:g='Seat'
 FBy[g].append(f)
selections=['Twill','Waxed apron','Arms and hands','Chisels and pouch','Mallet','Lace boots','Tool belt','Bib','Harness','Waves and plait','Shirt']
def test_all():
 print('sets',[(g,len(FBy[g])) for g in selections])
 bootvs=[sorted({i for f in FBy["Lace boots"] for i in f if s*V[i,0]>0}) for s in (1,-1)]
 tests=[('Twill','Waxed apron'),('Chisels and pouch','Waxed apron'),('Mallet','Waxed apron'),('Chisels and pouch','Arms and hands'),('Mallet','Arms and hands'),('Waxed apron','Arms and hands'),('Shirt','Harness')]
 for k in range(1,28):
  action('Walk',k)
  mesh=model.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
  G=np.zeros(len(V)*3,np.float32)
  mesh.vertices.foreach_get('co',G)
  G=G.reshape(-1,3)/S;G[:,2]=784-G[:,2]
  G=G.tolist()
  feet=[max(G[i][2] for i in vv) for vv in bootvs]
  BVS={g:BVHTree.FromPolygons(G,FBy[g]) for g in set(sum(([a,b] for a,b in tests),[]))}
  def hits(a,b):
   H=BVS[a].overlap(BVS[b])
   if not H:return '-'
   pts=[G[FBy[a][h][0]] for h,j in H]
   x,y,z=map(round,np.mean(pts,axis=0))
   return str(len(H))+'@'+str((x,y,z))
  print('LOOK',k,' '.join('%6.2f'%(784-z) for z in feet),' | '.join(hits(a,b) for a,b in tests))
test_all()
