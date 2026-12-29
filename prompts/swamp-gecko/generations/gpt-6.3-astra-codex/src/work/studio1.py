def setup():
    global stage,camera
    stage=bpy.data.collections.new("STUDIO  /  Render only")
    scene.collection.children.link(stage)
    cam=bpy.data.cameras.new("Portrait")
    cam.clip_start=.01
    cam.clip_end=100
    camera=bpy.data.objects.new("Portrait",cam)
    stage.objects.link(camera)
    scene.camera=camera
    def light(name,loc,power,size,color):
        data=bpy.data.lights.new(name,'AREA')
        data.shape='DISK'
        data.energy=power*U**2
        data.size=size*U
        data.color=color
        ob=bpy.data.objects.new(name,data)
        stage.objects.link(ob)
        ob.location=V(loc)*U
        ob.rotation_euler=(V((0,0,1))*U-ob.location).to_track_quat('-Z','Y').to_euler()
    light("Window",(-4,-5,8),850,5.0,(1,.88,.765))
    light("Sky",(6,-2,5),460,4.5,(.745,.899,1))
    light("Edge",(2,5,6),900,3.5,(1,.906,.725))
    light("Bounce",(-3,-4,1),65,4.0,(1,.747,.54))
    me=bpy.data.meshes.new('Seamless')
    me.from_pydata([(-18,-18,-.001),(18,-18,-.001),(18,18,-.001),(-18,18,-.001)],[],[(0,1,2,3)])
    ob=bpy.data.objects.new('Seamless',me)
    stage.objects.link(ob)
    mat=bpy.data.materials.new('Cloud')
    mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.32,.41,.49,1)
    me.materials.append(mat)
    world=bpy.data.worlds.new("Soft sky")
    world.use_nodes=True
    world.node_tree.nodes.get('Background').inputs[0].default_value=(.68,.787,1,1)
    world.node_tree.nodes.get('Background').inputs[1].default_value=.48
    scene.world=world
    scene.render.engine='CYCLES'
    cp=bpy.context.preferences.addons['cycles'].preferences
    cp.compute_device_type='OPTIX'
    cp.refresh_devices()
    for d in cp.devices:d.use=d.type=='OPTIX'
    scene.cycles.device='GPU'
    scene.cycles.samples=10
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPTIX'
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - High Contrast'
    scene.view_settings.exposure=-.62
def look(yaw,el,target,width,res=(840,630),persp=0):
    yaw=radians(yaw);el=radians(el)
    d=V((sin(yaw)*cos(el),-cos(yaw)*cos(el),sin(el)))
    dat=camera.data
    dat.type='ORTHO' if not persp else 'PERSP'
    dat.ortho_scale=width*U
    if persp:dat.lens=36*persp/width
    camera.location=(V(target)+d*(persp or 11))*U
    camera.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x,scene.render.resolution_y=res
def shot(name,*params,samples=10):
    look(*params)
    scene.cycles.samples=samples
    scene.render.filepath=base+'/checks/'+name+'.png'
    bpy.ops.render.render(write_still=True)
setup()
if 'form' in args:
    shot('three',34,19,(.59,.28,1.32),7.55,(1140,710),15)
    shot('front',0,0,(0,-.8,1.57),5.12,(920,655))
    shot('profile',90,0,(0,.62,1.58),7.05,(1120,590))
    shot('top',0,90,(0,.62,1),7.1,(740,740))
    shot('play',158,31,(.42,.74,.95),7.35,(846,720),10)
if 'stride' in args:
    for t in (1,5,9,13,17,21,25,29):
        scene.frame_set(t)
        shot('side%02d'%t,90,4,(0,.71,1.45),7.58,(870,455))
        shot('walk%02d'%t,41,22,(.53,.25,1.26),8.12,(860,540),14)
        shot('rear%02d'%t,176,35,(.46,.809,1.04),7.853,(650,634),11)
