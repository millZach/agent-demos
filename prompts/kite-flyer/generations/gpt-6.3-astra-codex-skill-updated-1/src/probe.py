import bpy
print(bpy.app.version)
for p in bpy.ops.export_scene.gltf.get_rna_type().properties:
 if 'export_' in p.identifier: print(p.identifier,p.default if hasattr(p,'default') else '', list(p.enum_items.keys()) if p.type=='ENUM' else '')
