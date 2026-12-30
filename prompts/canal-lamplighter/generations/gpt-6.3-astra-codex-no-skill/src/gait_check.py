exec(open('audit.py').read().split('for f in [0]')[0])
def overlaps(m):
    mesh=geom_eval(m)
    verts=[v.co.copy() for v in mesh.vertices]
    N=len(verts)//2
    faces1=[tuple(p.vertices) for p in mesh.polygons if p.vertices[0]<N]
    faces2=[tuple(p.vertices) for p in mesh.polygons if p.vertices[0]>=N]
    a=BVHTree.FromPolygons(verts,faces1)
    b=BVHTree.FromPolygons(verts,faces2)
    ov=a.overlap(b)
    return (len(ov),round(793-min(verts[faces1[i][0]].z for i,j in ov)/S,2)) if ov else '-'
for i in range(13):
    show(walk,i)
    print(i,'pants',overlaps(7),'shoes',overlaps(8),'forearm-sleeve',bonecounts(10,9))
