import mathutils.bvhtree as bvh
bones,meshes,tex=pickle.load(open(here/'work/patterns.bin','rb'))
def labels(ob):
    d=meshes[ob.name];classes={}
    for name,uv in d['uv']:classes[name]=classes.get(name,0)+1
    print(ob.name,classes)
for ob in scene.objects:
    if ob.type=='MESH' and ob.name in meshes:labels(ob)
def posed(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co=np.empty(len(ev.data.vertices)*3,dtype='f')
    ev.data.vertices.foreach_get('co',co)
    return co.reshape(-1,3)/.0022
def buildTree(mesh,pts,mats,zmin=None,zmax=None):
    d=meshes[mesh]
    if not isinstance(mats,tuple):mats=(mats,)
    ids=[i for i,(mat,u) in enumerate(d['uv']) if mat in mats and (not 'gold' in mats or 'Spyglass' in str(d['w'][d['faces'][i][0]]))]
    if zmin is not None:ids=[i for i in ids if d['pts'][d['faces'][i][0]][2]>zmin]
    if zmax is not None:ids=[i for i in ids if d['pts'][d['faces'][i][0]][2]<zmax]
    return bvh.BVHTree.FromPolygons(pts.tolist(),[d['faces'][i] for i in ids])
dg=bpy.context.evaluated_depsgraph_get()
for f in range(1,26):
    scene.frame_set(f);dg.update()
    suit=posed(scene.objects['Oilskins']);gear=posed(scene.objects['Details'])
    coat=buildTree('Oilskins',suit,('coat-1','coat1'),295)
    hand=buildTree('Details',gear,('palm','digit','skin','nail'),335)
    legs=buildTree('Oilskins',suit,'denim')
    coil=buildTree('Details',gear,'rope')
    lens=buildTree('Details',gear,('brass','gold','leather'),315)
    p=buildTree('Oilskins',suit,('wool','rib'),215)
    cuffs=buildTree('Oilskins',suit,'cuffs')
    def n(a,b):return len(a.overlap(b))
    ankle=rig.pose.bones['Foot.L'].head/.0022
    toe=rig.pose.bones['Toe.L'].head/.0022
    print('gait',f,*[round(float(v),3) for v in (ankle.y,ankle.z,toe.y,toe.z,np.min(suit[:,2]))],'coat hits: legs hand cuff rope glass wool, leg rope glass',n(coat,legs),n(coat,hand),n(coat,cuffs),n(coat,coil),n(coat,lens),n(coat,p),n(legs,coil),n(legs,lens))
