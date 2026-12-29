import bpy,sys,os
print(bpy.app.version_string,sys.version)
import importlib.util as iu
for m in ['numpy','PIL','scipy','cv2','trimesh','skimage','matplotlib','shapely','xatlas','numba']:
 print(m,iu.find_spec(m) is not None)
for p in bpy.ops.export_scene.gltf.get_rna_type().properties:
 if 'export' in p.identifier:
  print(p.identifier,p.default if hasattr(p,'default') else '-', [q.identifier for q in p.enum_items] if p.type=='ENUM' else '')
print("Cycles", bpy.context.preferences.addons['cycles'].preferences.get_devices_for_type('OPTIX'))
