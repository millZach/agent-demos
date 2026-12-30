import sys,bpy
sys.dont_write_bytecode=True
sys.path.append('~/.agents/skills/blender-game-assets/hands')
import hands
print(bpy.app.version_string)
print(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
for k in ['export_animation_mode','export_format','export_materials','export_merge_animation']:
 print(k,bpy.ops.export_scene.gltf.get_rna_type().properties[k].enum_items.keys())
skin=[246/255,199/255,162/255]; shade=[178/255,116/255,82/255]
hands.paint('/path/to/build/hand.png',skin=skin,look='flat',shade=shade,nail=[1,.838,.735],lines=6,size=1024)
hands.paint_arm('/path/to/build/fore.png',skin=skin,look='flat',shade=shade,sleeve=.73,size=512)
