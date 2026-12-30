from mathutils.bvhtree import BVHTree
def tree(ob,name=None):
    m=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    m.calc_loop_triangles()
    vs=[v.co/S for v in m.vertices];tris=[list(f.vertices) for f in m.loop_triangles]
    if name:tris=[t for t in tris if name(t,vs)]
    return BVHTree.FromPolygons(vs,tris,all_triangles=True)
actionswitch(walkclip)
for i in range(24):
    scene.frame_set(i+1)
    P=rig.pose.bones
    def head(k):return P[k].head/S
    def pts(p):return tuple(round(x,2) for x in p)
    hip=head('Thigh.L')
    ankle=head('Foot.L')
    lower=head('Shin.L')
    g=tree(allobs[-3]);h=tree(allobs[-2]);j=tree(allobs[-1])
    lg=tree(allobs[4],lambda t,v:min(t)>=984 and max(t)<1304)
    rg=tree(allobs[4],lambda t,v:max(t)<320)
    bottom=[round(min(v.co.z/S for v in allobs[5].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices if s*v.co.x>0),2) for s in [1,-1]]
    print('step',i,'angle',round(math.degrees((lower-hip).angle(ankle-lower)),1),'span',round((ankle-hip).length-350.6,1),'ankle',pts(ankle),'floor',bottom,'gearHands',len(g.overlap(h)),len(g.overlap(j)),'legs',len(lg.overlap(rg)))

