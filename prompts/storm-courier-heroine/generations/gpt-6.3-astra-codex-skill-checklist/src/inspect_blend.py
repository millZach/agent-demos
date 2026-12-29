import bpy,os,sys,math
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/heroine.blend'))
for k in bpy.data.shape_keys:print(k.name,[(b.name,b.value)for b in k.key_blocks],k.use_relative)
for ob in bpy.data.objects:
 if ob.type=='MESH' and ob.data.shape_keys:
  print('H',ob.active_shape_key_index,ob.show_only_shape_key,ob.data.shape_keys.use_relative)
  print('min val',min(x.co.z for x in ob.data.vertices))
print('base mesh',bpy.data.objects['01   Portrait'].data.vertices[1536].co)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/heroine.glb'))
print('Scene',bpy.context.scene.frame_start, bpy.context.scene.frame_end)
for o in bpy.data.objects:print(o.name,o.type)
for m in bpy.data.materials:
 print(m.name,[x.type for x in m.node_tree.nodes])
for k in bpy.data.shape_keys:print(k.name,[(b.name,b.value)for b in k.key_blocks])
