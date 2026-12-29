import bpy,os,sys,pickle,numpy as np,math,mathutils
from mathutils import Vector,Matrix,Quaternion
os.chdir('/path/to/ogre')
argv=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def run(file):exec(compile(open(file+'.py').read(),file+'.py','exec'),globals())
S=.004
def pos(p):return Vector((p[0]*S,p[1]*S,(698-p[2])*S))
def attach(ob,coll=None):
    (coll or scene.collection).objects.link(ob);return ob
if 'glb' in argv:bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/ogre.glb'))
else:
    model=pickle.load(open('art/model.bin','rb'))
    V,F,groups=[model[k] for k in ('V','F','groups')]
    mesh=bpy.data.meshes.new('Gatewarden • sculpt')
    used=sorted(set(i for v,*_ in F for i in v))
    ix={i:j for j,i in enumerate(used)}
    verts=[pos(V[i]) for i in used];faces=[[ix[i] for i in v[::-1]] for v,sel,idx in F]
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    body=attach(bpy.data.objects.new('Gatewarden',mesh))
    if 'paint' in argv:run('material')
    else:
        mat=bpy.data.materials.new('Clay')
        mat.use_nodes=True;mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.27,.225,.19,1);mat.roughness=.62
        mesh.materials.append(mat)
    if 'rig' in argv:run('action')
def lights():
    scene.render.engine='CYCLES'
    try:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='OPTIX'
        pref.get_devices()
        for device in pref.devices:
            print(device.name,device.type)
            device.use=device.type=='OPTIX'
        if any(d.use for d in pref.devices):scene.cycles.device='GPU'
    except Exception as exc:print(exc)
    scene.cycles.samples=9;scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.render.film_transparent=True
    scene.view_settings.view_transform='Khronos PBR Neutral'
    scene.world=bpy.data.worlds.new('Linen');scene.world.color=(.51,.51,.51)
    studio=bpy.data.collections.new('Studio • render only');scene.collection.children.link(studio)
    def area(name,pt,power,size,color):
        l=bpy.data.lights.new(name,'AREA');l.shape='DISK';l.size=size;l.energy=power;l.color=color
        ob=attach(bpy.data.objects.new(name,l),studio);ob.location=pt;ob.rotation_euler=(Vector((0,0,1.3))-ob.location).to_track_quat('-Z','Y').to_euler()
    area('Softbox',(-3,-4,5.8),295,3.7,(1,.94,.86))
    area('Bounce',(4,-2,4),190,3.5,(.87,.93,1))
    area('Backlight',(.5,3,4.5),217,3,(1,.93,.85))
    camera=bpy.data.cameras.new('Turntable');cam=attach(bpy.data.objects.new('Turntable',camera),studio)
    scene.camera=cam;studio.hide_viewport=True
    return cam
cam=lights()
def point(angle=0,elevation=0,w=630,h=724,scale=724,focus=(0,0,350),mult=1,persp=False):
    target=pos(focus);a=math.radians(angle);b=math.radians(elevation)
    offset=Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
    cam.location=target+offset*(scale*S*(1.34 if persp else 2.2))
    cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
    cam.data.type='PERSP' if persp else 'ORTHO';cam.data.ortho_scale=scale*S;cam.data.lens=48
    scene.render.resolution_x=round(w*mult);scene.render.resolution_y=round(h*mult)
    scene.render.resolution_percentage=100
def shot(out,*args,**kw):
    point(*args,**kw)
    scene.render.filepath=os.path.abspath('checks/'+out+'.png')
    bpy.ops.render.render(write_still=True)
point(-25,6,960,1080,770)
if 'save' in argv:run('deliver')
if 'poses' in argv:run('poses')
for a in argv:
    if a[0]=='@':
        cmd=a[1:].split(',');name=cmd.pop(0)
        args=list(map(float,cmd));shot(name,*(args if len(args)<8 else args[:5]+[args[5:8]]+args[8:]))

