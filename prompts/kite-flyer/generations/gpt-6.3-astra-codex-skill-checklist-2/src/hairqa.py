exec(open('audit.py').read())
H='Windblown hair';E='Expression';P='Portrait'
fs={n:tri(n) for n in (H,E,P)}
def wt(n):
 ob=bpy.data.objects[n];return [ob.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name for v in ob.data.vertices]
labels={n:np.array([Counter(wt_).most_common(1)[0][0] for wt_ in np.array(wt(n))[fs[n]]]) for n in (H,E,P)}
rig.pose_position='REST';vl.update()
rest={n:verts(n) for n in (H,E,P)}
for f in [-1,0,3,6,7,13,21,22,23]:
 if f>=0:select('Walk',f)
 vs={n:verts(n) for n in (H,E,P)}
 b={n:BVHTree.FromPolygons(vs[n].tolist(),fs[n].tolist(),all_triangles=True) for n in (H,E,P)}
 print(f)
 for a,g in [(H,E),(H,P),(E,P)]:
  res=b[a].overlap(b[g])
  pairs=Counter((labels[a][i],labels[g][j]) for i,j in res)
  print(a,g,len(res),dict(pairs))
  if f in [-1,7]:
   for p0 in pairs:
    abc=[(i,j) for i,j in res if (labels[a][i],labels[g][j])==p0]
    if len(abc)>100:continue
    c=rest[a][fs[a][sorted(set(i for i,j in abc))]].mean(axis=1)
    print(p0,'c',np.round(c.min(0),2),np.round(c.max(0),2))
for f in [7,21]:
 select('Walk',f);view('fringe'+str(f),(0,0,82),134,0,0,(540,540))

