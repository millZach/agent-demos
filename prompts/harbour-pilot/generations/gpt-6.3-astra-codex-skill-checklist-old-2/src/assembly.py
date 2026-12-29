import os,sys,pickle,math,collections,time
import bpy
import numpy as np
from mathutils import Vector,Matrix,Quaternion
from math import pi,sin,cos,radians
root='/path/to/pilot'
os.chdir(root)
sys.path.insert(0,root)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
scene=bpy.context.scene
scene.render.engine='CYCLES'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for db in [bpy.data.meshes,bpy.data.lights,bpy.data.cameras,bpy.data.materials]:
    for item in db:
        if item.users==0:db.remove(item)
SCALE=1.74/800
def coord(x,y,z):return Vector((x*SCALE,(y-563)*SCALE,(822-z)*SCALE))
def deselect():
    for o in bpy.context.selected_objects:o.select_set(False)
def active(ob):
    deselect();ob.select_set(True);bpy.context.view_layer.objects.active=ob
def material():
    mat=bpy.data.materials.new("1  ·  Brine, leather & brass")
    mat.use_nodes=True
    tree=mat.node_tree
    nodes=tree.nodes;link=tree.links.new
    bs=nodes.get('Principled BSDF')
    bs.location=(330,250)
    bs.inputs['Specular IOR Level'].default_value=.26
    nodes.get('Material Output').location=(650,250)
    def add_node(t,x,y):
        n=nodes.new(t);n.location=(x,y);return n
    def texture(name,y):
        n=add_node('ShaderNodeTexImage',-430,y)
        n.image=bpy.data.images.load(root+'/work/'+name+'.png')
        if name!='Paint':n.image.colorspace_settings.name='Non-Color'
        n.image.pack()
        n.image.filepath_raw='//'+name+'.png'
        return n
    base=texture('Paint',540)
    relief=texture('Relief',-150)
    orm=texture('ORM',195)
    split=add_node('ShaderNodeSeparateColor',-90,180)
    link(orm.outputs[0],split.inputs[0])
    # glTF occlusion socket
    oc=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    oc.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    group=add_node('ShaderNodeGroup',120,-480)
    group.node_tree=oc
    link(split.outputs[0],group.inputs[0])
    link(split.outputs[1],bs.inputs['Roughness'])
    link(split.outputs[2],bs.inputs['Metallic'])
    link(base.outputs[0],bs.inputs['Base Color'])
    norm=add_node('ShaderNodeNormalMap',-45,-148)
    link(relief.outputs[0],norm.inputs['Color'])
    link(norm.outputs[0],bs.inputs['Normal'])
    return mat
def assemble(patches,name,mat,arm=None):
    V=[];F=[];UV=[];WT=[];smooth=[];keys=collections.defaultdict(dict);weld={}
    for k,p in enumerate(patches):
        P=p['points'];uv=p['uv'];J,I=P.shape[:2]
        vi=np.empty((J,I),int)
        group=p['joint'] or k
        for j in range(J):
            for i in range(I):
                v=P[j,i];key=(group,tuple(np.round(v,5)))
                if key in weld:idx=weld[key]
                else:
                    idx=len(V);V.append(coord(*v));WT.append(p['weights'][j][i]);weld[key]=idx
                vi[j,i]=idx
                for nm,shape in p['shapes'].items():
                    if np.linalg.norm(v-shape[j,i])>.00001:keys[nm][idx]=coord(*shape[j,i])
        def polygon(ids,tex,sm=True):
            if not p['rev']:ids=ids[:1]+ids[:0:-1];tex=tex[:1]+tex[:0:-1]
            if len(set(ids))!=len(ids):
                sel=sorted({ids.index(t) for t in ids})
                ids=[ids[l] for l in sel];tex=[tex[l] for l in sel]
            if len(ids)<3:return
            if p['name'] in ('Lining','Oilskin') and len(ids)==4:
                for tri in ((0,1,2),(2,3,0)):
                    F.append([ids[t] for t in tri]);UV.extend([tex[t] for t in tri]);smooth.append(sm)
                return
            F.append(ids);UV.extend(tex);smooth.append(sm)
            if p['twoside']:
                F.append(ids[::-1]);UV.extend(tex[::-1]);smooth.append(False)
        for j in range(J-1):
            for i in range(I-1):
                a=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
                polygon([int(vi[t]) for t in a],[uv[t] for t in a])
        for j,f in [(0,1),(-1,2)]:
            if not (p['cap']&f):continue
            mid=len(V)
            V.append(coord(*P[j,:-1].mean(axis=0)));WT.append(p['weights'][j][0])
            for nm,shape in p['shapes'].items():
                keys[nm][mid]=coord(*shape[j,:-1].mean(axis=0))
            for i in range(I-1):
                a,b=(i+1,i) if j==0 else (i,i+1)
                polygon([int(vi[j,a]),int(vi[j,b]),mid],[uv[j,a],uv[j,b],(uv[j,a]+uv[j,b])*.49+uv[1 if j==0 else -2,a]*.02],False)
    me=bpy.data.meshes.new(name)
    me.from_pydata(V,[],F);me.update()
    layer=me.uv_layers.new(name='Brine')
    layer.data.foreach_set('uv',np.asarray(UV,'f').reshape(-1))
    me.polygons.foreach_set('use_smooth',np.asarray(smooth,bool))
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if keys:
        ob.shape_key_add(name='Basis')
        for nm,m in keys.items():
            shape=ob.shape_key_add(name=nm,from_mix=False)
            shape.value=0
            for idx,val in m.items():shape.data[idx].co=val
    if arm:
        lookup=collections.defaultdict(lambda:collections.defaultdict(list))
        for idx,weights in enumerate(WT):
            for b,w in weights.items():
                assert b in arm.data.bones,b
                lookup[b][round(w,6)].append(idx)
        for b,M in lookup.items():
            vg=ob.vertex_groups.new(name=b)
            for weight,indices in M.items():vg.add(indices,weight,'REPLACE')
        ob.parent=arm
        mod=ob.modifiers.new('Deform','ARMATURE');mod.object=arm
    print(name,len(V),'vertices',sum(len(f)-2 for f in F),'triangles',flush=True)
    return ob
def skeleton(bones):
    ar=bpy.data.armatures.new('Pilot • skeleton')
    ob=bpy.data.objects.new('Harbour Pilot',ar)
    bpy.context.collection.objects.link(ob)
    active(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    for nm,(a,b,parent,kw) in bones.items():
        eb=ar.edit_bones.new(nm);eb.head=coord(*a);eb.tail=coord(*b)
        if parent:eb.parent=ar.edit_bones[parent]
        if kw.get('roll') is not None:eb.align_roll(Vector(kw['roll']))
        eb.use_deform=kw.get('deform',True)
    bpy.ops.object.mode_set(mode='OBJECT')
    ar.display_type='OCTAHEDRAL'
    return ob
def load_model():
    with open('work/model.p','rb') as f:bones,patches=pickle.load(f)
    rig=skeleton(bones) if bones else None
    mat=material()
    face=[p for p in patches if p['shapes'] or p['joint']=='dermis']
    rest=[p for p in patches if not (p['shapes'] or p['joint']=='dermis')]
    objs=[assemble(face,'01 • Expression',mat,rig)]
    if rest:objs.append(assemble(rest,'02 • Foul weather kit',mat,rig))
    return objs,rig

def studio():
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    try:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='OPTIX';pref.refresh_devices()
        for d in pref.devices:d.use=d.type=='OPTIX'
        if any(d.use for d in pref.devices):sc.cycles.device='GPU'
        print('Cycles',sc.cycles.device)
    except Exception as e:print(e)
    sc.cycles.samples=4;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=1
    sc.render.image_settings.file_format='PNG'
    sc.render.resolution_percentage=100
    sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'
    sc.world.use_nodes=True
    sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.72,.73,.77,1)
    sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.85
    sc.render.film_transparent=False
    def softbox(name,loc,power,size,col):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.energy=power;lamp.shape='DISK';lamp.size=size;lamp.color=col
        b=bpy.data.objects.new(name,lamp);bpy.context.collection.objects.link(b);b.location=loc
        b.rotation_euler=(Vector((0,0,1))-b.location).to_track_quat('-Z','Y').to_euler()
    softbox('Clouds',(-2.95,-3.7,4.65),223,4.7,(1,.91,.83))
    softbox('Foam',(2.65,-2.6,2.6),80,3.3,(.85,.92,1))
    softbox('Edge',(1,2.65,3.7),106,3.7,(1,.94,.84))
    camdata=bpy.data.cameras.new('Lens')
    cam=bpy.data.objects.new('Lens',camdata);bpy.context.collection.objects.link(cam)
    sc.camera=cam
def still(label,angle=0,focus=(0,563,420),ext=846,w=375,h=846,elevation=0,persp=False,samples=4):
    sc=bpy.context.scene
    cam=sc.camera
    sc.render.resolution_x=w;sc.render.resolution_y=h
    a,el=radians(angle),radians(elevation)
    target=coord(*focus)
    cam.data.type='PERSP' if persp else 'ORTHO'
    cam.data.ortho_scale=ext*SCALE*max(1,w/h)
    cam.data.lens=68
    d=cam.data.ortho_scale*cam.data.lens/36 if persp else 4
    cam.location=target+Vector((sin(a)*cos(el),-cos(a)*cos(el),sin(el)))*d
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.cycles.samples=samples
    sc.render.filepath=root+'/qa/'+label+'.png'
    bpy.ops.render.render(write_still=True)
    print('Saved',label,flush=True)
def portrait():
    for a in [0,43,90,180,-60,5]:
        still('h'+str(a),a,(0,552,74),125,455,510,elevation=70 if a==5 else 0,persp=a in (43,-60),samples=5)
def full():
    for a in [0,90,180,-90,-40,130]:
        still('f'+str(a),a,(0,561,421),848,466 if a%180!=90 else 314,848,elevation=8 if a==130 else 0,persp=a in (-40,130))
if 'reimport' in args:
    scene.render.fps=30
    bpy.ops.import_scene.gltf(filepath=root+'/final/pilot.glb')
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    objs=sorted([o for o in scene.objects if o.type=='MESH' and o.find_armature()==rig],key=lambda o:o.name)
    rig.data.pose_position='REST'
else:
    objs,rig=load_model()
    if rig:exec(open('motion.py').read())
if 'save' in args:exec(open('save.py').read())
if any(t in args for t in ['portrait','full','detail','pose','move','test','bake','cameraqa']):
    studio()
    if 'portrait' in args:portrait()
    if 'full' in args:full()
    for t in ['detail','cameraqa','move','test','pose','bake']:
        if t in args:exec(open(t+'.py').read())
