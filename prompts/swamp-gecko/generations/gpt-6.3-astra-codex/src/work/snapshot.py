import os,sys,bpy,numpy as np
from mathutils import Vector as V,Matrix as M
from math import radians,sin,cos,pi
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(base)
args=sys.argv[sys.argv.index('--')+1:]
d=base+('/final/' if 'final' in args else '/checks/')
bpy.ops.wm.open_mainfile(filepath=d+'gecko.blend')
scene=bpy.context.scene
rig=bpy.data.objects['Pip']
print('SAVED',len(rig.pose.bones),'bones',rig.animation_data.action.name,scene.frame_start,scene.frame_end,len(rig.pose.bones['Forearm.L'].constraints))
print('Atlas',[(i.name,tuple(i.size),i.packed_file.size if i.packed_file else None) for i in bpy.data.images if i.source=='FILE'])
def sample(tag,objects,start,cam=None):
    data=[]
    for frame in range(start,start+33):
        scene.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        pts=[]
        for ob in objects:
            ev=ob.evaluated_get(dg)
            xs=np.empty(len(ev.data.vertices)*3,np.float32)
            ev.data.vertices.foreach_get('co',xs)
            xs=xs.reshape(-1,3)
            pts.append((np.c_[xs,np.ones(len(xs))]@np.array(ev.matrix_world).T)[:,:3])
        data.append(np.concatenate(pts))
    np.save('checks/'+tag+'.npy',np.array(data))
    if cam:
        fx=cam.data.lens/36
        raw=np.concatenate(data)
        pp=(np.c_[raw,np.ones(len(raw))]@np.linalg.inv(np.array(cam.matrix_world)).T)
        xy=.5-pp[:,:2]/pp[:,2:3]*fx*np.array([1,1280/720])
        print('CAMERA bounds',xy.min(axis=0),xy.max(axis=0))
    print(tag,np.array(data).shape,'max loop error',np.abs(data[0]-data[-1]).max())
sample('source',list(rig.children),1,scene.camera)
# Move an actual foot target and check that the two-bone chain follows.
scene.frame_set(7)
pb=rig.pose.bones['Hand IK.L']
fore=rig.pose.bones['Forearm.L']
p0=fore.tail.copy()
pb.location.z+=.024
bpy.context.view_layer.update()
print('POSE TEST', (fore.tail-p0).length,'target error',(pb.head-fore.tail).length)
assert (fore.tail-p0).length>.019 and (pb.head-fore.tail).length<.00001
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=d+'gecko.glb')
arm=next(ob for ob in scene.objects if ob.type=='ARMATURE')
print('IMPORTED OBJECTS',[(ob.name,ob.type,len(ob.data.vertices) if ob.type=='MESH' else 0,ob.hide_render) for ob in scene.objects])
objs=[ob for ob in scene.objects if ob.type=='MESH' and ob.find_armature()==arm]
assert len(objs)==3
a=arm.animation_data.action
print('RE-IMPORT',len(arm.data.bones),'joints',len(objs),'meshes',a.name,a.frame_range[:],scene.render.fps)
sample('roundtrip',objs,int(round(a.frame_range[0])))
U=.12
exec(open('work/studio.py').read().split("if 'form'")[0])
start=int(round(a.frame_range[0]))
for t in [0,4,8,12,16,20,24,28]:
    scene.frame_set(t+start)
    shot('gfront%02d'%t,32,18,(.556,.44,1.09),8.717,(848,520),15)
    shot('gback%02d'%t,165,33,(.457,.925,.975),8.615,(650,565),12)
scene.frame_set(start+10)
shot('glam',32,17,(.556,.44,1.09),8.421,(1280,720),15,samples=36)
