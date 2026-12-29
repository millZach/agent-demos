import bpy,sys,time
print(sys.version)
for m in ('openvdb','pyopenvdb','scipy','numpy','OpenImageIO','PIL'):
    try:
        mod=__import__(m); print(m,'ok',getattr(mod,'__version__',''))
    except Exception as e: print(m,'NO',e)
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'; p.refresh_devices()
print([(d.name,d.type) for d in p.devices])
print('gltf', 'io_scene_gltf2' in bpy.context.preferences.addons)
print([e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
