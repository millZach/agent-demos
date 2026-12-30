import bpy,sys,os,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[-1]))
arm,=[o for o in sc.objects if o.type=='ARMATURE']
print("objects",[(o.name,len(o.data.vertices)) for o in sc.objects if o.type=="MESH"]);obj=max((o for o in sc.objects if o.type=="MESH"),key=lambda o:len(o.data.vertices))
def verts(i):
 sc.frame_set(i)
 ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
 mesh=ob.data
 p=np.empty((len(mesh.vertices),3),'f')
 mesh.vertices.foreach_get('co',p.ravel())
 M=np.array(ob.matrix_world)
 return p@M[:3,:3].T+M[:3,3]
def act(name):
 a=next(a for a in bpy.data.actions if name in a.name)
 print('action',a.name,a.frame_range[:])
 arm.animation_data_create();arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
 return int(a.frame_range[0])
arm.data.pose_position='REST';p=verts(0);arm.data.pose_position='POSE'
f=act('Walk')
a=np.stack([verts(i+f) for i in range(25)])
print('Peak deviation on loop',abs(a[-1]-a[0]).max())
for side in (1,-1):
 sel=np.where((side*p[:,0]>0)&(p[:,2]<.040))[0]
 frames=np.arange(24);offset=(frames+(0 if side==1 else 12))%24
 shoe=a[offset][:,sel]
 floor=shoe[:,:,2].min(axis=1)*1000
 slip=np.abs(np.diff(shoe[2:10],axis=0)-np.array([0,.05,0])).max(axis=(0,1))*1000
 print('Side',side,'Support mm',floor[:14].round(4),'swing mm',floor[14:].round(3),'max flat slide per step XYZ mm',slip.round(4))
 assert abs(floor[:14]).max()<.11 and slip.max()<.12
 assert min(floor[14:])>0
assert abs(a[-1]-a[0]).max()<1.e-5
f=act('Hands')
a=np.stack([verts(i+f) for i in range(67)])
for start in (0,18,36,54):
 error=np.ptp(a[start:start+13],axis=0).max()
 print('hold',start+1,'peak motion',error)
 assert error<1.e-5
for side in (1,-1):
 finger=np.where((side*p[:,0]>.350)&(p[:,2]<1.06))[0]
 travel=np.linalg.norm(np.diff(a[::18,finger],axis=0),axis=2).max(axis=1)
 print('Fingertip travel',side,travel)
 assert min(travel)>.01
print('Motion tests passed')
