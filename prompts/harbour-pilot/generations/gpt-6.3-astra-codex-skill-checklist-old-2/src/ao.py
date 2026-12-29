rig.data.pose_position='REST'
scene.render.engine='CYCLES'
scene.cycles.samples=4
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
if any(d.use for d in pref.devices):scene.cycles.device='GPU'
mat=objs[0].data.materials[0]
nt=mat.node_tree
N=nt.nodes;link=nt.links.new
for n in N:n.select=False
sh=N.new('ShaderNodeAmbientOcclusion')
sh.inputs['Distance'].default_value=.051
sh.samples=12
em=N.new('ShaderNodeEmission')
link(sh.outputs['AO'],em.inputs['Color'])
link(em.outputs[0],N['Material Output'].inputs['Surface'])
T=N.new('ShaderNodeTexImage')
w,h=next(n.image.size for n in N if n.type=='TEX_IMAGE' and n.image)
target=bpy.data.images.new('Ao bake',width=w,height=h,alpha=False,float_buffer=False)
target.colorspace_settings.name='Non-Color'
T.image=target;T.select=True;N.active=T
active(objs[0])
for o in objs:o.select_set(True)
print('QA bake',w,h,flush=True)
bpy.ops.object.bake(type='EMIT',margin=5,margin_type='EXTEND',use_clear=True)
target.filepath_raw=root+'/work/Cavity.png'
target.file_format='PNG'
target.save()
print('QA baked',flush=True)
