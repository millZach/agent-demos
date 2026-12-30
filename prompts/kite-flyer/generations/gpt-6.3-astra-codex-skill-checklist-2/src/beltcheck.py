exec(open('audit.py').read())
names=['Kite reel','Tool pouch',hands,'Cargo trousers','Jersey','Flight jacket']
fs={o:tri(o) for o in names};faces=fs['Kite reel']
for f in [-1,*np.arange(0,24,.25)]:
 if f==-1:rig.pose_position='REST';vl.update()
 else:select('Walk',f)
 vs={o:verts(o) for o in names[:4]}
 b={o:BVHTree.FromPolygons(vs[o].tolist(),fs[o].tolist(),all_triangles=True) for o in vs}
 for o in names[:2]:
  for check in (hands,'Cargo trousers'):
   hit=b[o].overlap(b[check])
   if check=='Cargo trousers':hit=[v for v in hit if v[0]>=(124 if o=='Kite reel' else 28)]
   if hit:print(f,o,check,len(hit),np.round(vs[o][fs[o][np.unique([i for i,j in hit])]].mean((0,1)),2))
