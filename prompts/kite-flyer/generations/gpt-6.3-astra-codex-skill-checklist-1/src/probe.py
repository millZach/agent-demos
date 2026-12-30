import bpy,sys,os
print('BLENDER',bpy.app.version,sys.version,os.getcwd())
for k in ['numpy','PIL','scipy','cv2']:
 import importlib.util
 print(k, importlib.util.find_spec(k))
print([p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties])
