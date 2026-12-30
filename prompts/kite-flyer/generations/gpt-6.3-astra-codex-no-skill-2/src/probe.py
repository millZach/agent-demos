import bpy
print(bpy.app.version)
for op in [bpy.ops.export_scene.gltf,bpy.ops.import_scene.gltf]:
 for p in op.get_rna_type().properties:
  print(p.identifier,getattr(p,'default',''), [e.identifier for e in getattr(p,'enum_items',[])])
