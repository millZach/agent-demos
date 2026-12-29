import bpy,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/path/to/gecko/final/gecko.glb')
for ng in bpy.data.node_groups:
 print(ng.name)
 for o in ng.interface.items_tree:print(o.name,o.socket_type,o.in_out,getattr(o,'default_value',None))
import io_scene_gltf2.blender.imp.material as mat
print(dir(mat))
