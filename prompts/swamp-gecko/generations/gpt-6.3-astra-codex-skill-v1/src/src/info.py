import bpy,numpy as np
print(bpy.app.version_string, np.__version__)
cp=bpy.context.preferences.addons['cycles'].preferences
print(cp.get_devices_for_type('OPTIX'))
print(bpy.ops.object.quadriflow_remesh.get_rna_type().properties.keys())
print(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
