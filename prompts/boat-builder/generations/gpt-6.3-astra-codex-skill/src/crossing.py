# The GLB is joined by material. Test tool holders against each bare limb after skinning.
def clearance():
    ob=next(o for o in sc.objects if o.type=='MESH')
    me=ob.data;me.calc_loop_triangles()
    tri=np.empty((len(me.loop_triangles),3),'i');me.loop_triangles.foreach_get('vertices',tri.ravel())
    mats=np.empty(len(tri),'i');me.loop_triangles.foreach_get('material_index',mats)
    set_ids=[i for i,m in enumerate(me.materials) if 'Hands' in m.name or 'Forearms' in m.name]
    gi=[g.index for g in ob.vertex_groups if g.name in ('Mallet','Chisels')]
    gear=np.array([any(g.group in gi and g.weight>.05 for g in v.groups) for v in me.vertices])
    C=tri[gear[tri].any(axis=1)]
    D=tri[np.isin(mats,set_ids)]
    assert len(D)>4000 and len(C)>700
    def reduced(F):
        idx,f=np.unique(F.flatten(),return_inverse=True)
        return idx,f.reshape((-1,3)).tolist()
    cg,cf=reduced(C);ag,af=reduced(D)
    def at():
        p=world(ob)
        g=BVHTree.FromPolygons(p[cg].tolist(),cf,all_triangles=True)
        a=BVHTree.FromPolygons(p[ag].tolist(),af,all_triangles=True)
        return len(a.overlap(g))
    for label,n,count in [('Walk',24,8),('Hands',72,2)]:
        bind(label,1)
        clashes=[]
        for f in np.linspace(0,n,n*count+1):
            sc.frame_set(int(f),subframe=float(f%1.));bpy.context.view_layer.update()
            hit=at()
            if hit:clashes.append((float(f)+1,hit))
        print('CLEARANCE',label,'samples',n*count+1,'contacts',clashes,flush=True)
    bind()
clearance()
