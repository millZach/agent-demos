import bpy,numpy as np,os,sys
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.abspath("final/kite.blend"))
scene=bpy.context.scene
rig=scene.objects['Kite']
meshes=sorted([o for o in scene.objects if o.type=='MESH'],key=lambda x:x.name)
print("Source",len(meshes),"meshes",sum(sum(len(f.vertices)-2 for f in m.data.polygons) for m in meshes),"triangles",len(rig.data.bones),"bones")
print('Actions',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions],rig.animation_data.action.name)
print('Texture',[(m.name, m.size[:],m.packed_file.size) for m in bpy.data.images if m.packed_file])
for ar in bpy.context.screen.areas:
    if ar.type=='DOPESHEET_EDITOR':print('Action editor',ar.spaces.active.mode)
def pos(ob):
    m=ob.evaluated_get(dg).data;v=np.empty(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get("co",v)
    return v.reshape((-1,3))
def hands(ob):
    m=ob.evaluated_get(dg).data
    nv=len(m.vertices)//2;m.calc_loop_triangles()
    tri=[list(t.vertices) for t in m.loop_triangles if max(t.vertices)<nv]
    pts=[v.co*400 for v in m.vertices[:nv]]
    b=BVHTree.FromPolygons(pts,tri,all_triangles=True)
    return sum(1 for i,j in b.overlap(b) if i<j and not set(tri[i])&set(tri[j]))
for name,last in [('Walk',25),('Hands',73)]:
    ac=bpy.data.actions[name]
    rig.animation_data.action=ac;rig.animation_data.action_slot=ac.slots[0]
    steps=[];hits=[]
    for fr in range(1,last+1):
        scene.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get()
        steps.append(np.concatenate([pos(m) for m in meshes]))
        if name=='Hands' or fr<3:
            contacts=[hands(m) for m in meshes[-2:]]
            if any(contacts):hits.append((fr,contacts))
    print('Source intersections on skin',name,hits)
    np.save('work/source_'+name+'.npy',np.array(steps))

