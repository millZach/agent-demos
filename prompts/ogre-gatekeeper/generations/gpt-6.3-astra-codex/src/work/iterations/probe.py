import bpy, sys
print("Blender",bpy.app.version_string)
print("glTF",bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
