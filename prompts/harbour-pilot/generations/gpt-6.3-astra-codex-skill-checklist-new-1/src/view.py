import math,mathutils,os
sc.render.engine='CYCLES'
sc.cycles.samples=5
sc.cycles.max_bounces=2
sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=False
sc.render.film_transparent=True
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.image_settings.compression=15
sc.render.use_persistent_data=True
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
for d in pref.get_devices_for_type('OPTIX'):d.use=d.type=='OPTIX'
sc.cycles.device='GPU'
world=bpy.data.worlds.new('Overcast')
world.use_nodes=True;sc.world=world
world.node_tree.nodes.get('Background').inputs[0].default_value=(.77,.783,.8,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.84
cam=link('Look',bpy.data.cameras.new('Look'));sc.camera=cam;cam.data.type='ORTHO'
def area(name,pos,power,size,color=(1.,1.,1.)):
    d=bpy.data.lights.new(name,'AREA');o=link(name,d);o.location=pos
    d.energy=power;d.shape='DISK';d.size=size;d.color=color
    o.rotation_euler=(Vector((0,0,1.23))-o.location).to_track_quat('-Z','Y').to_euler()
    return o
key=area('North light',(-2,-2.5,3.6),111,3.15,(1,.97,.92))
rim=area('Horizon',(1.8,2.1,3),93,2.5,(.91,.95,1))
def shot(name,deg=0,center=(0,570,410),height=850,w=512,h=960,el=0,sa=5):
    a=math.radians(deg);e=math.radians(el)
    p=pt(center);cam.location=p+4*Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.rotation_euler=(p-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=height*scale*max(1,w/h)
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.cycles.samples=sa
    sc.render.filepath=os.path.abspath('checks/'+name+'.png')
    bpy.ops.render.render(write_still=True)
for a in args[args.index('view')+1:]:
    if a=='head':
        for deg in [0,42,90,180]:shot('head'+str(deg),deg,(0,560,68),120,520,580,0,8)
    elif a=='body':
        for deg in [0,40,90,180]:shot('body'+str(deg),deg,(0,574,420),846,544,996)
    elif a=='test':exec(open('test.py').read())
    elif a=="inspect":exec(open("seams.py").read())

    elif a=='demo':exec(open('demo.py').read())
