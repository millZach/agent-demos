import bpy,sys,os
path='/path/to/kite/'
bpy.ops.wm.open_mainfile(filepath=path+'final/kite.blend')
if 'two' in sys.argv:
 for mat in bpy.data.materials:
  t=mat.node_tree;nd=t.nodes
  old=next(n for n in nd if n.type=='OUTPUT_MATERIAL')
  old.target='CYCLES'
  new=nd.new('ShaderNodeOutputMaterial')
  new.target='ALL';new.is_active_output=True
  t.links.new(next(n for n in nd if n.type=='BACKGROUND').outputs[0],new.inputs[0])
 sc=bpy.context.scene
 sc.render.resolution_percentage=45;sc.render.filepath=path+'views/double.png'
 bpy.ops.render.render(write_still=True)
bpy.ops.export_scene.gltf(filepath=path+'work/reexp.glb',export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False)
