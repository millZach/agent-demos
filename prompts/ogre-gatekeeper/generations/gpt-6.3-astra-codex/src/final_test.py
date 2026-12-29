from pathlib import Path
import bpy,numpy as np,sys,math
base=Path(__file__).resolve().parent
def validate(obj,arm,offset):
 sc=bpy.context.scene
 assert len(obj.data.loop_triangles)==49808 and len(arm.data.bones)==52
 assert arm.animation_data and arm.animation_data.action
 print('action',arm.animation_data.action.name,arm.animation_data.action.frame_range[:])
 assert len(obj.data.uv_layers)==1
 assert len(obj.data.materials)==1
 print('Mesh',(len(obj.data.vertices),len(obj.data.polygons),len(obj.data.loop_triangles)))
 print('Packed',[(n.image.name,n.image.size[:],bool(n.image.packed_file)) for n in obj.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE'])
 bounds=[];p=None;floor=[];shapes=[]
 for i in range(33):
  sc.frame_set(i+offset)
  bpy.context.view_layer.update()
  ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
  co=np.empty((len(ev.data.vertices),3),np.float32)
  ev.data.vertices.foreach_get('co',co.ravel())
  assert np.isfinite(co).all()
  if p is None:p=co.copy()
  bounds.append([np.min(co,0),np.max(co,0)])
  shapes.append(co)
  floor.append(np.min(co[:,2]))
 print('Maximum loop displacement',abs(p-co).max(),'height above floor',min(floor),max(floor))
 assert abs(p-co).max()<.00005 and min(floor)>-.001 and max(floor)<.002
 return np.array(bounds),np.array(shapes)
bpy.ops.wm.open_mainfile(filepath=str(base/'final/ogre.blend'))
scene=bpy.context.scene
assert scene.frame_start==1 and scene.frame_end==32 and scene.render.fps==24
assert all(im.packed_file for im in bpy.data.images if im.type=='IMAGE')
a,b=validate(bpy.data.objects['Ogre'],bpy.data.objects['Gatekeeper'],1)
# Import clean, to prevent accidental cross-file texture reuse.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(base/'final/ogre.glb'))
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
offset=int(round(arm.animation_data.action.frame_range[0]))
c,d=validate(obj,arm,offset)
print('bounds mismatch:',np.max(abs(a-c)))
assert np.max(abs(a-c))<.00005
print('Verified source and re-import')
