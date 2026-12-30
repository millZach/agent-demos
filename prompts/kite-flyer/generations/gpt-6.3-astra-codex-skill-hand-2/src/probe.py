import bpy,os,sys
print(bpy.app.version,os.getcwd(),bpy.utils.user_resource('SCRIPTS'))
print([m.__file__ for m in sys.modules.values() if hasattr(m,'__file__') and 'gltf' in str(m.__file__)][:3])
print([f.identifier for f in bpy.ops.export_scene.gltf.get_rna_type().properties])
print([f.identifier for f in bpy.types.Material.bl_rna.properties if 'cull' in f.identifier])
print(bpy.context.scene.render.engine)
