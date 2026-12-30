import bpy, numpy
print(bpy.app.version_string)
for p in bpy.ops.export_scene.gltf.get_rna_type().properties:
 if any(s in p.identifier for s in ['anim','action','frame','sample','armature','bone','skin','morph','slide','nla','rest']): print(p.identifier,p.type,getattr(p,'default',''),[i.identifier for i in getattr(p,'enum_items',[])])
print([(d.name,d.type) for d in bpy.context.preferences.addons['cycles'].preferences.get_devices_for_type('OPTIX')])
