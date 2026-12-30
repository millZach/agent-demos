import bpy
print(bpy.app.version)
print([(e.identifier,e.default) for e in bpy.ops.export_scene.gltf.get_rna_type().properties if hasattr(e,"default") and 'anim' in e.identifier])
print(bpy.context.preferences.addons['cycles'].preferences.get_device_types(bpy.context))
