import bpy, os, sys
print(bpy.app.version,os.getcwd(),sys.argv)
print('EXPORT', [x.identifier for x in bpy.ops.export_scene.gltf.get_rna_type().properties])
print('RENDER',bpy.context.scene.render.engine)
