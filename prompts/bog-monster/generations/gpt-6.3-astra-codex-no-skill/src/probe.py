import bpy
print(bpy.app.version_string)
for a in bpy.ops.export_scene.gltf.get_rna_type().properties:
 print(a.identifier, a.default if hasattr(a,'default') else None, [v.identifier for v in a.enum_items] if a.type=='ENUM' else '')
print("cycles", bpy.context.preferences.addons['cycles'].preferences.get_devices_for_type('CUDA'))
