import bpy,sys,numpy as np,os
from mathutils import Vector
sys.dont_write_bytecode=True
bpy.ops.wm.read_factory_settings(use_empty=True)
file=sys.argv[-1]
bpy.ops.import_scene.gltf(filepath=os.path.abspath(file))
sc=bpy.context.scene
rig=next(k for k in sc.objects if k.type=='ARMATURE');rig.animation_data_create()
p=rig.pose.bones
def read(k):
 o=next(o for o in sc.objects if o.name.startswith(k))
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 me=e.to_mesh();a=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',a);e.to_mesh_clear()
 return a.reshape(-1,3)*400
for a in sorted(bpy.data.actions,key=lambda a:a.name,reverse=True):
 if "Range" in a.name: continue
 rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
 print('RESULT',a.name,list(a.frame_range))
 print('f | boots sole Y min Z and X | arm inner/outer X Y | winch outer X, Y | left hand head X | left knee angle')
 for f in (range(1,26) if a.name=='Walk' else [1,19,37,55,67]):
  sc.frame_set(f)
  b=read('14');L=b[b[:,0]>0];low=L[np.argmin(L[:,2])]
  arm=read('08');A=arm[arm[:,0]<0];h=A[A[:,2]<460]
  spool=read('12');reach=spool[np.argmin(spool[:,0])]
  l=p['Thigh.L'];ll=p['Shin.L'];knee=(l.tail-l.head).angle(ll.tail-ll.head)*180/np.pi
  print(f,'%4.1f %4.1f %4.1f | %3d %3d %3d | %3d %3d | %3d | %.2f'%(low[1],low[2],low[0],h[:,0].min(),h[:,0].max(),h[:,1].mean(),reach[0],reach[1],p['Hand.L'].head.x*400,knee))
