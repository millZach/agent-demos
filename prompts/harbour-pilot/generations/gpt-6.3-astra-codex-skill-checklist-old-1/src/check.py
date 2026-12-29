import bpy
print(bpy.app.version_string)
print([p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties])
