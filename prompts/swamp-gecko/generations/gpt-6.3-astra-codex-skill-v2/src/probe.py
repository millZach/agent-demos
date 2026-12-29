import bpy,os,sys,numpy
print(bpy.app.version_string,os.getcwd(),sys.version)
for i in 'scipy','PIL':
 try: print(__import__(i))
 except: print(i,'missing')
c=bpy.context.preferences.addons['cycles'].preferences
print(c.get_devices_for_type('OPTIX')[:])
print([k for k in bpy.ops.export_scene.gltf.get_rna_type().properties.keys()])
