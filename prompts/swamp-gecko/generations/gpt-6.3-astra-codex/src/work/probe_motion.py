from collections import Counter,defaultdict
from mathutils.bvhtree import BVHTree as BVH
lb={}
for name,rings in [('B',rib)]+[('H' if hind else 'A',ls) for (s,hind),ls in limbrings.items()]:
    for i,rr in enumerate(rings):
        for k,idv in enumerate(rr):
            if idv in skin.ix and skin.ix[idv] not in lb:
                lb[skin.ix[idv]]=(name+str(i),k)
ob=objs[0];me=ob.data;me.calc_loop_triangles()
tri=[tuple(poly.vertices) for poly in me.loop_triangles if poly.vertices[0] in lb]
ta=[set(t) for t in tri]
def label(i):return lb[i][0]+'.'+str(lb[i][1])
def labels(t):return ','.join(label(i) for i in t)
def report(pts,k):
    tree=BVH.FromPolygons(pts,tri,all_triangles=True)
    hits=[(a,b) for a,b in tree.overlap(tree) if a<b and ta[a].isdisjoint(ta[b])]
    summary=Counter()
    detail=defaultdict(list)
    for a,b in hits:
        key=tuple(sorted((lb[tri[a][0]][0][0],lb[tri[b][0]][0][0])))
        summary[''.join(key)]+=1
        detail[key].append((labels(tri[a]),labels(tri[b])))
    print(k,'intersect',len(hits),dict(summary),'minZ',round(min(p.z for p in pts)*1000,3))
    if 'detail' in args or k=='rest':
        for key,v in detail.items():print('  ',''.join(key),v[::max(1,len(v)//4)][:5])
report([v.co for v in me.vertices],'rest')
for fr in (range(1,34) if 'all' in args else [1,3,5,7,9,11,13,15]):
    scene.frame_set(fr)
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    report([v.co for v in e.vertices],fr)
