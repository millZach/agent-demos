# A neutral presentation view for F12, kept outside the export
studio=bpy.data.collections.new('Portrait lights • Blender only')
sc.collection.children.link(studio)
def fixture(label,dat,loc,focus):
    x=bpy.data.objects.new(label,dat);studio.objects.link(x);x.location=loc
    x.rotation_euler=(Vector(focus)-x.location).to_track_quat('-Z','Y').to_euler()
    x.hide_set(True)
    return x
camera=bpy.data.cameras.new('Harbour')
camera.type='ORTHO';camera.ortho_scale=1.95
sc.camera=fixture('Turnaround',camera,(-2,-4.9,1.51),(0,-.035,.85))
for label,location,power,radius,tint in [('Window',(-2,-2.5,3.6),128,3.15,(1,.96,.92)),('Rim',(1.8,2.1,3),108,2.5,(.87,.93,1))]:
    ld=bpy.data.lights.new(label,'AREA')
    ld.energy=power;ld.shape='DISK';ld.size=radius;ld.color=tint
    fixture(label,ld,location,(0,0,1.23))
sc.render.engine='CYCLES';sc.cycles.samples=28;sc.cycles.max_bounces=3
sc.cycles.use_denoising=True;sc.cycles.device='CPU'
sc.render.resolution_x=760;sc.render.resolution_y=1120;sc.render.resolution_percentage=100
sc.render.filepath='//preview-';sc.render.image_settings.file_format='PNG'
sc.world.color=(.644,.65,.661)
sc.world.use_nodes=True
sky=sc.world.node_tree.nodes.get('Background')
sky.inputs[0].default_value=(.642,.652,.673,1);sky.inputs[1].default_value=1.02
obj['Playback']='Walk | 30 fps | 32 frames | in-place | 0.899 m/s'
obj['Rig']='Enable overlays to see the FK skeleton. A-pose via Rest Position. Eyelids use the two shape keys on Face and neck.'
for im in bpy.data.images:
    if im.packed_file:im.filepath='//'+im.name

