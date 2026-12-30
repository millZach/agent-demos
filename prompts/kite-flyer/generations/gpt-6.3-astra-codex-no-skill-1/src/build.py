import os,sys,bpy,pickle,math
from mathutils import Vector,Matrix,Quaternion
from math import sin,cos,pi,radians as rad
sys.path.insert(0,os.getcwd())
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24;scene.frame_start=1;scene.frame_end=33
scene.view_settings.view_transform='Standard'
scene.render.engine='CYCLES';scene.cycles.samples=5;scene.cycles.use_denoising=False
scene.cycles.max_bounces=1;scene.cycles.transparent_max_bounces=20
scene.cycles.filter_width=1.2;scene.cycles.use_adaptive_sampling=False
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
scene.world=bpy.data.worlds.new('Rice paper')
scene.world.use_nodes=True
scene.world.color=(.62,.615,.615)
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.725,.71,.71,1)
S=.0025
def world(p):return Vector((p[0]*S,p[1]*S,(753-p[2])*S))
def direction(p):return Vector((p[0],p[1],-p[2]))
bones,obj=pickle.load(open('work/geo.dat','rb'))
arm=bpy.data.armatures.new('Kite • FK')
rig=bpy.data.objects.new('Kite',arm)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,(a,b,parent,r) in bones.items():
    bn=arm.edit_bones.new(name);bn.head=world(a);bn.tail=world(b)
    if parent:bn.parent=arm.edit_bones[parent];bn.use_connect=(bn.head-bn.parent.tail).length<1e-6
    if r:bn.align_roll(direction(r).normalized())
bpy.ops.object.mode_set(mode='OBJECT')
arm.display_type='OCTAHEDRAL'
for title,pattern,col in [('Torso',('Root','Hips','Spine','Chest','Neck','Head'),'THEME09'),('Arms',('Clavicle','Arm','Forearm','Hand'),'THEME04'),('Fingers',('Thumb','Index','Middle','Ring','Little'),'THEME03'),('Legs',('Thigh','Shin','Foot','Toe'),'THEME05'),('Equipment',('Pouch','Reel'),'THEME02')]:
    coll=arm.collections.new(title)
    for b in arm.bones:
        if b.name.startswith(pattern):
            coll.assign(b)
            b.color.palette=col
im=bpy.data.images.load(os.path.abspath('work/kite.png'));im.name='Kite  •  hand-painted colour'
im.pack()
mat=bpy.data.materials.new('Kite • ink & colour')
mat.use_nodes=True;mat.use_backface_culling=True
nt=mat.node_tree;nt.nodes.clear()
def node(t,x,y):
    n=nt.nodes.new('ShaderNode'+t);n.location=(x,y);return n
link=nt.links.new
picture=node('TexImage',-640,200);picture.image=im
bg_node=node('Background',-300,200);link(picture.outputs[0],bg_node.inputs[0])
out=node('OutputMaterial',285,200);link(bg_node.outputs[0],out.inputs[0])
nt.nodes.active=picture
allobs=[]
for name,vs,faces,uvs,ws in obj:
    mesh=bpy.data.meshes.new(name);ob=bpy.data.objects.new(name,mesh)
    allobs.append(ob)
    scene.collection.objects.link(ob)
    mesh.from_pydata([world(p) for p in vs],[],[f[::-1] for f in faces]);mesh.update()
    attr=mesh.uv_layers.new(name='Paint')
    attr.data.foreach_set('uv',[z for f in uvs for pair in f[::-1] for z in pair])
    if mesh.validate(verbose=False):print('FIXED GEOMETRY',name)
    for p in mesh.polygons:p.use_smooth=True
    ob.data.materials.append(mat)
    vg={}
    for j,w in enumerate(ws):
        for k,v in w.items():
            if k not in vg:vg[k]=ob.vertex_groups.new(name=k)
            vg[k].add([j],v,'REPLACE')
    ob.parent=rig;mod=ob.modifiers.new('Kite • skeleton','ARMATURE');mod.object=rig
    ob.select_set(True)
if 'Hips' in bones:
    exec(open('motion.py').read())
def inkshader():
    # Cycles uses explicit transparent closures for culled faces
    bg_node.location=(-280,-175)
    bg_node.label="Game colour   ·   glTF unlit"
    out.location=(285,-145);out.target='ALL'
    out.label="Game export"
    out_cycles=node('OutputMaterial',285,290);out_cycles.target='CYCLES'
    out_cycles.label='Cycles   /   cull back faces'
    e=node('Emission',-300,200)
    link(picture.outputs[0],e.inputs[0])
    g=node('NewGeometry',-310,515)
    trans=node('BsdfTransparent',-300,0)
    mix=node('MixShader',0,280)
    link(g.outputs['Backfacing'],mix.inputs[0])
    link(e.outputs[0],mix.inputs[1]);link(trans.outputs[0],mix.inputs[2]);link(mix.outputs[0],out_cycles.inputs[0])
    nt.nodes.active=picture
def export():
    os.makedirs('final',exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath('final/kite.glb'),export_format='GLB',export_animation_mode='ACTIONS',export_anim_slide_to_zero=True,export_rest_position_armature=True,export_optimize_animation_size=True,export_force_sampling=True,export_frame_range=False,export_texcoords=True,export_yup=True,export_vertex_color='NONE',export_image_format='AUTO',export_materials='EXPORT',use_selection=True)
if 'export' in args:
    exec(open('pack.py').read())
    gameob=prepare()
    export()
    finish(gameob)
inkshader()
if 'save' in args:
    import bmesh
    for ob in allobs:
        ob.select_set(False)
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        loose=[v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm,geom=loose,context='VERTS')
            bm.to_mesh(ob.data);ob.data.update()
        bm.free()
    camdat=bpy.data.cameras.new('Preview • orthographic')
    preview=bpy.data.objects.new('Preview',camdat);scene.collection.objects.link(preview)
    camdat.type='ORTHO';camdat.ortho_scale=2.04
    vv=Vector((sin(rad(11)),-cos(rad(11)),.035)).normalized()
    preview.location=world((0,0,384))+vv*4
    preview.rotation_euler=(-vv).to_track_quat('-Z','Y').to_euler()
    preview.hide_set(True)
    scene.camera=preview;scene.render.resolution_x=700;scene.render.resolution_y=960
    scene.cycles.samples=10
    scene.render.filepath="//"
    rig['Clips']='Walk 1–25 (loop 1–24)   •   Hands 1–73 (open, fist, point, relaxed)'
    rig['Rest pose']='A-pose, palms to front. Toggle overlays for rig.'
    im.filepath_raw="//kite.png"
    bpy.context.view_layer.objects.active=rig
    rig.select_set(False)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.region_3d.view_distance=2.32
                sp.region_3d.view_location=(0,0,.95)
                sp.region_3d.view_rotation=(-vv).to_track_quat('-Z','Y')
                sp.region_3d.view_perspective='ORTHO'
                sp.shading.background_type='WORLD'
                sp.overlay.show_overlays=False;sp.shading.type='SOLID';sp.shading.color_type='TEXTURE';sp.shading.light='FLAT';sp.shading.show_backface_culling=True
    for ac in (handsclip,walkclip):
        ac.use_frame_range=True
        ac.frame_start=1
        ac.frame_end=73 if ac==handsclip else 25
        ac.use_cyclic=ac==walkclip
    actionswitch(walkclip,13)
    scene.frame_end=24
    for screen in bpy.data.screens:
        if screen.name.startswith('Layout'):
            for a in screen.areas:
                if a.type=='DOPESHEET_EDITOR':
                    a.ui_type='DOPESHEET'
                    a.spaces.active.mode='ACTION'
                    a.spaces.active.dopesheet.show_only_selected=False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/kite.blend'))
    if 'testmat' in args:
        bpy.ops.export_scene.gltf(filepath=os.path.abspath('work/reexport.glb'),export_format='GLB',export_animations=False,export_materials='EXPORT')
        bpy.context.scene.render.filepath=os.path.abspath('work/default.png')
        bpy.ops.render.render(write_still=True)
camera=bpy.data.cameras.new('Proof');cam=bpy.data.objects.new('Proof',camera)
scene.collection.objects.link(cam);scene.camera=cam
camera.type='ORTHO'
def render(name,cen,scale,az=0,el=0,w=640,h=640,yaw=None,frame=None,samples=4,per=False):
    if frame is not None:scene.frame_set(frame)
    a=rad(az);e=rad(el);v=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    if yaw:v=Vector(yaw).normalized()
    cam.location=world(cen)+v*(5 if not per else S*scale*1.9)
    cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    camera.type='PERSP' if per else 'ORTHO'
    camera.lens=68
    camera.ortho_scale=S*scale;camera.clip_start=.005
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.cycles.samples=samples
    scene.render.filepath=os.path.abspath('work/'+name+'.png')
    bpy.ops.render.render(write_still=True)
if 'portrait' in args:
    for i,a in enumerate([0,90,36,180,-90]):
        render('face'+str(i),(0,0,62),116,a,0,580,510)
if 'custom' in args:exec(open('view.py').read())

