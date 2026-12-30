import bpy,sys
print(bpy.app.version_string)
for p in bpy.ops.export_scene.gltf.get_rna_type().properties:
 if any(t in p.identifier for t in ['anim','nla','action','skin','armature','sample','deform','sparse','frame','bone','normals','color']):print(p.identifier,getattr(p,'default',None),[q.identifier for q in getattr(p,'enum_items',[])])
