import bpy,sys
print(bpy.app.version)
print([k for k in bpy.ops.export_scene.gltf.get_rna_type().properties.keys()])
print([k for k in bpy.ops.import_scene.gltf.get_rna_type().properties.keys()])
print(dir(bpy.data.actions.new("a")))
print(bpy.context.scene.render.engine)
