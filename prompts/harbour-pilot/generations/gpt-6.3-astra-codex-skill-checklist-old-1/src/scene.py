import os,sys,bpy,math,pickle,mathutils as mu
from pathlib import Path
from math import sin,cos,pi
import numpy as np
from mathutils import Vector,Matrix,Quaternion,Euler
here=Path(__file__).resolve().parent
os.chdir(here)
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24;scene.frame_start=1;scene.frame_end=25
scene.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
def pos(p):return Vector((p[0]*.0022,p[1]*.0022,(822-p[2])*.0022))
def dv(p):return Vector((p[0]*.0022,p[1]*.0022,-p[2]*.0022))
def focus(ob):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
def make_mat():
    m=bpy.data.materials.new('01  •  Salt, leather & oilskin');m.use_nodes=True
    tree=m.node_tree;add=tree.nodes.new;link=tree.links.new
    bs=tree.nodes.get('Principled BSDF');bs.location=(240,240);tree.nodes.get('Material Output').location=(570,240)
    def tex(name,level):
        im=bpy.data.images.load(str(here/'work'/(name+'.png')))
        if name!='Paint':im.colorspace_settings.name='Non-Color'
        im.pack()
        t=add('ShaderNodeTexImage');t.image=im;t.location=(-640,level);t.label=name
        return t.outputs[0]
    link(tex('Paint',530),bs.inputs['Base Color'])
    n=add('ShaderNodeNormalMap');n.location=(-180,-430)
    link(tex('Relief',-440),n.inputs['Color']);link(n.outputs[0],bs.inputs['Normal'])
    orm=add('ShaderNodeSeparateColor');orm.location=(-200,30)
    link(tex('ORM',40),orm.inputs[0]);link(orm.outputs[1],bs.inputs['Roughness']);link(orm.outputs[2],bs.inputs['Metallic'])
    g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    g.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    g.nodes.new('NodeGroupInput')
    occ=add('ShaderNodeGroup');occ.node_tree=g;occ.location=(10,115)
    link(orm.outputs[0],occ.inputs[0])
    return m
def build():
    defs,pieces,atlas=pickle.load(open(here/'work/patterns.bin','rb'))
    arm=bpy.data.armatures.new('Pilot | deform')
    rig=bpy.data.objects.new('Harbour Pilot',arm)
    scene.collection.objects.link(rig);focus(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,(head,tail,parent) in defs.items():
        b=arm.edit_bones.new(name);b.head=pos(head);b.tail=pos(tail)
        if parent:b.parent=arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type='STICK';rig.show_in_front=False
    mat=make_mat()
    for name,data in pieces.items():
        me=bpy.data.meshes.new(name)
        P=[pos(p) for p in data['pts']]
        me.from_pydata(P,[],data['faces'])
        if me.validate(verbose=False):print('Corrected geometry',name)
        me.update()
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
        uv=me.uv_layers.new(name='Atlas')
        flat=[]
        for tile,coords in data['uv']:
            x,y,w,h=atlas[tile]
            for u,v in coords:flat.extend([x+u*w,y+v*h])
        uv.uv.foreach_set('vector',np.asarray(flat,dtype='f'))
        obj=bpy.data.objects.new(name,me);scene.collection.objects.link(obj)
        me.materials.append(mat);obj.parent=rig
        groups={}
        for i,w in enumerate(data['w']):
            if isinstance(w,str):w={w:1}
            for b,val in w.items():
                if b not in groups:groups[b]=obj.vertex_groups.new(name=b)
                groups[b].add([i],val,'REPLACE')
        if data['morph']:
            obj.shape_key_add(name='Basis')
            for morph,deltas in data['morph'].items():
                key=obj.shape_key_add(name=morph,from_mix=False)
                key.value=0
                for i,d in deltas.items():key.data[i].co=P[i]+dv(d)
        mod=obj.modifiers.new('Deform','ARMATURE')
        mod.object=rig;mod.use_deform_preserve_volume=False
        me.update()
        print(name,len(me.vertices),len(me.polygons))
    focus(rig)
    return rig
def configure():
    scene.render.engine='CYCLES'
    scene.cycles.samples=5;scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3;scene.cycles.diffuse_bounces=1;scene.cycles.glossy_bounces=1
    scene.cycles.use_adaptive_sampling=False
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX'
        prefs.get_devices()
        if any(d.type=='OPTIX' for d in prefs.devices):
            for d in prefs.devices:d.use=d.type=='OPTIX'
            scene.cycles.device='GPU'
    except Exception as e:print(e)
    print('Using',scene.cycles.device,flush=True)
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.render.film_transparent=True
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.world=bpy.data.worlds.new('Overcast')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.77,.83,.93,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value= .43
    for name,location,power,radius,c in [
        ('Cloud break',(-2.3,-3.4,4.4),232,3,(1,.91,.82)),
        ('Sky',(3.8,-2,2.8),110,3,(.75,.87,1)),
        ('Aft',(1.2,2.9,3.7),204,2,(1,.94,.85))]:
        l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='DISK';l.size=radius;l.color=c
        ob=bpy.data.objects.new(name,l);scene.collection.objects.link(ob)
        ob.location=location;ob.rotation_euler=(Vector((0,0,1.14))-ob.location).to_track_quat('-Z','Y').to_euler()
    c=bpy.data.cameras.new('Turntable');camera=bpy.data.objects.new('Turntable',c)
    scene.collection.objects.link(camera);scene.camera=camera
    c.type='ORTHO';c.clip_start=.01
def view(name,angle=0,center=(0,-12,70),span=125,width=530,height=530,elev=0,frame=None):
    if frame is not None:scene.frame_set(frame)
    c=scene.camera
    angle=math.radians(angle);elev=math.radians(elev)
    d=Vector((sin(angle)*cos(elev),-cos(angle)*cos(elev),sin(elev)))
    c.location=pos(center)+d*4
    c.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    c.data.ortho_scale=span*.0022*max(width/height,1)
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.render.filepath=str(here/'work'/(name+'.png'))
    bpy.ops.render.render(write_still=True)
if 'import' in A:
    bpy.ops.import_scene.gltf(filepath=str(here/'final/pilot.glb'))
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    print('Reimport',sum(len(f.vertices)-2 for ob in scene.objects if ob.type=='MESH' for f in ob.data.polygons),len(rig.data.bones))
else:
    rig=build()
    if (here/'motion.py').exists() and 'static' not in A:exec(open('motion.py').read())
    if 'save' in A:exec(open('save.py').read())
if "ao" in A:exec(open("ao.py").read())
if "diag" in A:exec(open("diagnose.py").read())
if 'skip' not in A:
    configure()
    if 'face' in A:
        view('front');view('turn',45);view('side',90,(0,-5,70),134)
        view('back',180,(0,4,70),134)
    if 'full' in A:
        for name,angle in [('fa',0),('fb',90),('fc',180),('fd',46),('fe',-90)]:
            view(name,angle,(0,-5,423),844,510,900)
    if 'test' in A:exec(open('test.py').read())
