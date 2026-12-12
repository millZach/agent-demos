import bpy,sys
p=bpy.context.preferences.addons['cycles'].preferences
for backend in ['OPTIX','CUDA']:
    p.compute_device_type=backend
    p.refresh_devices()
    print(backend,[(d.name,d.type) for d in p.devices],flush=True)
print('Denoising',bpy.context.scene.cycles.denoiser)

