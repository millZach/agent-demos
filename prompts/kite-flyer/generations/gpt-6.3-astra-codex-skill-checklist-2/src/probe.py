import bpy,sys
print(bpy.app.version)
print(bpy.utils.script_paths())
print([x.identifier for x in bpy.ops.export_scene.gltf.get_rna_type().properties])
