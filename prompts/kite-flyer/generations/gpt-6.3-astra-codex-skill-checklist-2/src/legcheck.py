exec(open('audit.py').read())
from collections import Counter
pn='Cargo trousers'
fs=tri(pn)
rig.pose_position='REST';vl.update()
rp=verts(pn)
c=rp[fs].mean(1)
for f in [-1,*np.arange(0,24,.25)]:
 if f>=0:select('Walk',f)
 pos=verts(pn)
 t=BVHTree.FromPolygons(pos.tolist(),fs.tolist(),all_triangles=True)
 hit=[(i,j) for i,j in t.overlap(t) if i<j and not set(fs[i]).intersection(fs[j])]
 ids=np.unique(hit)
 if hit:print('f',f,'hits',len(hit))
 for lo,hi in [(285,372),(372,440),(440,620)]:
  pairs=[(i,j) for i,j in hit if lo<=c[i,2]<hi]
  if not pairs:continue
  k=np.unique(pairs)
  print(lo,'pairs',len(pairs),'rest extents',np.round(c[k].min(0),1),np.round(c[k].max(0),1),'pose extents',np.round(pos[fs[k]].mean(1).min(0),1),np.round(pos[fs[k]].mean(1).max(0),1))
  print([(np.round(c[i],0).tolist(),np.round(c[j],0).tolist()) for i,j in pairs[:2]])
