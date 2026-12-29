import os,sys,bpy,numpy as np
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
def sample(label):
    scene=bpy.context.scene;arm=next(ob for ob in scene.objects if ob.type=='ARMATURE')
    deform=[ob for ob in scene.objects if ob.type=='MESH' and any(mod.type=='ARMATURE' for mod in ob.modifiers)]
    act=arm.animation_data.action
    a,b=map(int,act.frame_range)
    assert b-a==32 and scene.render.fps==30
    print(label,len(deform),'skinned meshes,',len(arm.data.bones),'bones,',act.name,a,b)
    rest=[];data=[]
    for i in [None]+list(range(a,b+1)):
        arm.data.pose_position='REST' if i is None else 'POSE'
        scene.frame_set(i if i is not None else a)
        deps=bpy.context.evaluated_depsgraph_get();deps.update()
        pts=[]
        for ob in deform:
            ev=ob.evaluated_get(deps);me=ev.data
            v=np.empty(len(me.vertices)*3,np.float32)
            me.vertices.foreach_get('co',v)
            M=np.array(ev.matrix_world)
            pts.append(v.reshape(-1,3)@M[:3,:3].T+M[:3,3])
        data.append(np.concatenate(pts,axis=0))
    data=np.array(data,dtype=np.float32)
    print(label,'deltas',abs(data[1]-data[-1]).max(),'min / max floor',data[1:,:,2].min(),data[1:,:,2].min(1).max(),'displacement',np.linalg.norm(np.diff(data[1:],axis=0),axis=-1).max())
    np.save('work/'+label+'.npy',data)
    assert np.isfinite(data).all() and (np.abs(data[1]-data[-1])<1e-5).all()
bpy.ops.wm.open_mainfile(filepath=root+'/final/heroine.blend')
print('preview',bpy.context.scene.frame_preview_start,bpy.context.scene.frame_preview_end)
sample('blend')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=root+'/final/heroine.glb',merge_vertices=False)
sample('glb')
