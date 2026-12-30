from mathutils.bvhtree import BVHTree
import bmesh
def meshobj(i):
    return objs[i-1]
def parts(obj):
    m=obj.data
    neighbors=defaultdict(set)
    for e in m.edges:
        v,w=e.vertices
        neighbors[v].add(w);neighbors[w].add(v)
    idx={};sizes=[]
    for v in m.vertices:
        if v.index in idx:continue
        pile=[v.index];s=0
        while pile:
            a=pile.pop()
            if a in idx:continue
            idx[a]=len(sizes);s+=1
            pile+=list(neighbors[a])
        sizes.append(s)
    return idx,sizes
def vname(o,v):
    Vt=o.data.vertices[v]
    return o.vertex_groups[max(Vt.groups,key=lambda x:x.weight).group].name
def geom_eval(i):
    o=meshobj(i);return o.evaluated_get(C.evaluated_depsgraph_get()).data
def surf(i,selection=lambda v:True):
    m=geom_eval(i)
    verts=[v.co.copy() for v in m.vertices]
    faces=[tuple(p.vertices) for p in m.polygons if selection(p.vertices[0])]
    return BVHTree.FromPolygons(verts,faces),faces,verts
def bonecounts(i,j,ah=None,bh=None):
    a,aa,av=ah or surf(i);b,bb,bv=bh or surf(j)
    r=defaultdict(int)
    for x,y in a.overlap(b):
        if i==j and (x>=y or set(aa[x])&set(bb[y])):continue
        b1=vname(meshobj(i),aa[x][0]);b2=vname(meshobj(j),bb[y][0])
        if (b1.endswith('.R') or b2.endswith('.R')) and i==j:continue
        r[(b1,b2)]+=1
    return ' '.join('%s-%s:%s'%(a,b,n) for (a,b),n in r.items()) or '.'
idx,sizes=parts(meshobj(10));print('Hand shells',sizes)
for f in [0]+[n*.25 for a in [12,32,52] for n in range(a*4,a*4+33)]:
    show(hands,f)
    hx=surf(10,lambda v:sizes[idx[v]]>100)
    print(f,'hands',bonecounts(10,10,hx,hx))
for f in range(24):
    show(walk,f)
    ms={i:surf(i) for i in [5,6,7,10,11,12,13]}
    feet=geom_eval(8)
    low=[min(v.co.z for v in feet.vertices if v.co.x*d>0)/S for d in [1,-1]]
    print('gait',f,'foot clearance',','.join('%.2f'%x for x in low),*(str(i)+'/'+str(j)+' '+bonecounts(i,j,ms[i],ms[j]) for i,j in [(5,7),(5,6),(5,12),(5,13),(10,5),(10,11),(10,12),(10,6)]))
for o in objs:
    bm=bmesh.new();bm.from_mesh(o.data)
    print('defects',o.name,'loose',sum(1 for v in bm.verts if not v.link_faces),'open',sum(1 for e in bm.edges if e.is_boundary),'nonmanifold',sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary),'inconsistent',sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous),'tiny',sum(1 for f in bm.faces if f.calc_area()<1e-12))
    bm.free()
