import bpy, sys
print(bpy.app.version_string)
print([p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties])
print(bpy.context.preferences.addons['cycles'].preferences.get_devices_for_type('OPTIX'))
