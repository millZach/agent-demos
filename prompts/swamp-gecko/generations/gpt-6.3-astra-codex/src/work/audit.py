import collections
from mathutils.bvhtree import BVHTree as BVH
# components
def components(o):
    vertices={v.index:set() for v in o.data.vertices}
    for e in o.data.edges:
        a,b=e.vertices
        vertices[a].add(b);vertices[b].add(a)
    comps=[]
    while vertices:
        idv=next(iter(vertices.keys()))
        comp={idv};test=[idv]
        while test:
            n=test.pop()
            for m in vertices.pop(n):
                if m not in comp:
                    comp.add(m);test.append(m)
        comps.append(comp)
    return comps
co=components(objs[0])
sid={v:i for i,s in enumerate(co) for v in s}
ob=objs[0];me=ob.data
me.calc_loop_triangles()
tri=[list(poly.vertices) for poly in me.loop_triangles]
weights_by_v=[[ob.vertex_groups[g.group].name for g in sorted(v.groups,key=lambda g:-g.weight)] for v in me.vertices]
def val(t):
    return weights_by_v[t[0]][0]
def label(t):
    return str(sid[t[0]])+val(t)
print("Mesh islands:",[(j,len(s),weights_by_v[min(s)][:1]) for j,s in enumerate(co)])
missing=collections.defaultdict(list)
selfcts=collections.defaultdict(list)
hits=collections.defaultdict(list)
floor=collections.defaultdict(list)
stretch=collections.defaultdict(list)
edges=np.array([list(e.vertices) for e in me.edges])
def lengths(pts):
    return np.linalg.norm(pts[edges[:,0]]-pts[edges[:,1]],axis=1)
reference=lengths(np.array([v.co[:] for v in me.vertices]))
for fr in range(1,34):
    scene.frame_set(fr)
    dg=bpy.context.evaluated_depsgraph_get()
    ev=ob.evaluated_get(dg).data
    pts=[v.co.copy() for v in ev.vertices]
    ratio=lengths(np.array(pts))/reference
    for valr in (np.argmin(ratio),np.argmax(ratio)):
        stretch[val(edges[valr])].append((fr,valr,round(ratio[valr],3)))
    for i,x in enumerate(pts):
        if x.z<-.0001:floor[val((i,))].append((fr,x.z))
    bvh=BVH.FromPolygons(pts,tri,all_triangles=True)
    pairs=bvh.overlap(bvh)
    touch=set()
    for a,b in pairs:
        if a>=b:continue
        ta,tb=tri[a],tri[b]
        if set(ta).intersection(tb):continue
        ia,ib=sid[ta[0]],sid[tb[0]]
        touch.update((ia,ib))
        if ia==ib:
            selfcts[tuple(sorted([label(ta),label(tb)]))].append((fr,a,b))
        elif max(ia,ib)>=21 or min(ia,ib)==0:
            hits[(ia,ib)].append(fr)
    for i in range(len(co)):
        if i not in touch:missing[i].append(fr)
    if fr%4==1:
        print('FRAME',fr,'tail min',round(min(x.z for i,x in enumerate(pts) if weights_by_v[i][0].startswith("Tail"))*1000,2),'lowest',round(min(x.z for x in pts)*1000,2),'body',round(min(x.z for i,x in enumerate(pts) if val([i]) in ("Pelvis","Spine","Chest"))*1000,2))
print('NONCONTACT components',missing)
print('Self-crossing faces')
for k,v in selfcts.items():
    print(k,'N',len(v),'frames',sorted(set(x[0] for x in v)),'ex',v[0])
print('Ground penetrations',[(k,min(x[1] for x in v)*1000,len(v)) for k,v in floor.items()])
print('Stretch extremes',[(k,min(v,key=lambda q:q[2]),max(v,key=lambda q:q[2])) for k,v in stretch.items()])
print('Part contacts',[(k,len(v),len(set(v))) for k,v in hits.items()])
