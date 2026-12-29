import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from deliver import *
clean()
bpy.ops.wm.open_mainfile(filepath=base+'final/gecko.blend',load_ui=False)
sc=bpy.context.scene
for o in list(sc.objects):
 if o.type=='ARMATURE' or (o.type=='MESH' and o.name!='Shadow floor'):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.import_scene.gltf(filepath=base+'final/gecko.glb',import_pack_images=True)
for o in sc.objects:
 if o.type=='MESH' and o.name!='Shadow floor' and not o.find_armature():o.hide_render=True
assert len([o for o in sc.objects if o.type=='MESH' and not o.hide_render])==2,[(o.name,o.type) for o in sc.objects]
sc.frame_start=0;sc.frame_end=31
rig=next(o for o in sc.objects if o.type=='ARMATURE')
print('Replaying',rig.animation_data.action.name,rig.animation_data.action.frame_range)
gpu();sc.cycles.samples=14;sc.render.use_persistent_data=True
sc.render.resolution_x=960;sc.render.resolution_y=634
sc.render.image_settings.file_format='PNG'
sc.render.filepath=base+'views/glb/step'
bpy.ops.render.render(animation=True)
o=next(b for b in sc.objects if b.type=='MESH' and b.find_armature())
sc.frame_set(8)
o.data.shape_keys.key_blocks['Blink.L'].value=1.
render('reloadedWink',V((1.8,-6.54,1.8))*S,V((.0,-1.1,1.24))*S,3.4*S,(804,594))
