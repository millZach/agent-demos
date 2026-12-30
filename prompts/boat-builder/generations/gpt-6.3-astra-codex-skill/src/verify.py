import sys,os,bpy,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/woman.blend'))
sc=bpy.context.scene;arm=next(o for o in sc.objects if o.type=='ARMATURE')
print('BLEND',sc.frame_start,sc.frame_end,sc.render.fps,arm.animation_data.action.name)
print('bones',len(arm.data.bones),'images',len(bpy.data.images))
print('unpacked',[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file])
print('mesh tris',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in sc.objects if o.type=='MESH'))
def evalmesh():
    dg=bpy.context.evaluated_depsgraph_get();X=[]
    for o in sorted(sc.objects,key=lambda ob:ob.name):
        if o.type!='MESH':continue
        ob=o.evaluated_get(dg);mesh=ob.to_mesh()
        v=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',v.ravel())
        X.append(v);ob.to_mesh_clear()
    return np.concatenate(X)
for a in bpy.data.actions:
    arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
    print('PLAYBACK',a.name,list(a.frame_range))
    frames=([1,25],) if a.name=='Walk' else ([1,7,13],[21,27,33],[41,47,53],[61,67,73])
    for ff in frames:
        poses=[]
        for f in ff:
            sc.frame_set(f);bpy.context.view_layer.update();poses.append(evalmesh())
        print('phase',ff,'max diff (mm)',np.max(np.ptp(poses,axis=0))*1000)
        if a.name=='Walk':print('height',np.ptp(poses[0][:,2]))
        assert np.max(np.ptp(poses,axis=0))<.00001
print('PASS native')
if sc.camera is not None:
    arm.animation_data.action=bpy.data.actions['Walk']
    arm.animation_data.action_slot=bpy.data.actions['Walk'].slots[0]
    sc.frame_set(1)
    from studio import studio
    sc.render.filepath=os.path.abspath('checks/beauty.png')
    sc.render.resolution_percentage=70
    sc.cycles.samples=6
    sc.cycles.device='CPU'
    bpy.ops.render.render(write_still=True)
