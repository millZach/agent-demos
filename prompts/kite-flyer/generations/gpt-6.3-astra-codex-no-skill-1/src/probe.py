import bpy,sys
print(bpy.app.version)
print([(prop.identifier,prop.default if hasattr(prop,'default') else '') for prop in bpy.ops.export_scene.gltf.get_rna_type().properties])
print([a.name for a in bpy.context.scene.objects])
import io_scene_gltf2
print(io_scene_gltf2.__file__)
import numpy
