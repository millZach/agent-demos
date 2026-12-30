import bpy, os, pickle, sys, math, json
from mathutils import Vector,Quaternion,Matrix
from math import radians,pi,sin,cos
os.chdir(os.path.dirname(os.path.abspath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
S=.00245
def point(v):return Vector((v[0]*S,v[1]*S,(752-v[2])*S))
def col(c):return [((b/255+.055)/1.055)**2.4 if b/255>.04045 else b/255/12.92 for b in bytes.fromhex(c)]+[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;vl=bpy.context.view_layer
sc.render.fps=24
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.render.engine='BLENDER_WORKBENCH'
sc.world=bpy.data.worlds.new('Paper');sc.world.color=col('dcdbdb')[:3]
def setup(sh):
 sh.type='SOLID';sh.light='FLAT';sh.color_type='TEXTURE';sh.show_backface_culling=True;sh.show_object_outline=False;sh.show_cavity=False;sh.show_specular_highlight=False;sh.show_shadows=False
 sh.background_type='WORLD'
setup(sc.display.shading)
sc.display.render_aa='16'
def make():
 global arm,rig,bs
 data,bs=pickle.load(open('kite.pkl','rb'))
 rig=bpy.data.armatures.new("Kite • Skeleton");arm=bpy.data.objects.new("Kite",rig)
 sc.collection.objects.link(arm)
 rig.display_type='OCTAHEDRAL';arm.show_in_front=False
 vl.objects.active=arm;arm.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for name,(a,b,p) in bs.items():
  bone=rig.edit_bones.new(name);bone.head=point(a);bone.tail=point(b)
  if p:
   bone.parent=rig.edit_bones[p]
   if (bone.head-bone.parent.tail).length<1e-5:bone.use_connect=True
 bpy.ops.object.mode_set(mode='OBJECT')
 for b in rig.bones:
  b.color.palette='THEME04' if b.name.endswith('.L') else 'THEME03' if b.name.endswith('.R') else 'THEME10'
  name='Fingers' if any(d in b.name for d in ['Index','Middle','Ring','Thumb','Pinky']) else 'Expression' if b.name.startswith(('Mouth','Lid','Brow','Eye')) else 'Body'
  (rig.collections.get(name) or rig.collections.new(name)).assign(b)
 def mat(n,ink=False):
  ma=bpy.data.materials.new(n);ma.use_nodes=True;ma.use_backface_culling=True
  tr=ma.node_tree;tr.nodes.clear();out=tr.nodes.new('ShaderNodeOutputMaterial');out.location=(270,0)
  ma.diffuse_color=col('21141c' if ink else 'da6a32')
  if not ink:
   t=tr.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(os.path.abspath('kite.png'));t.image.name='Kite • Painted color';t.image.pack()
   tr.nodes.active=t;t.location=(-200,0)
  else:
   t=tr.nodes.new('ShaderNodeRGB');t.outputs[0].default_value=ma.diffuse_color
  tr.links.new(t.outputs[0],out.inputs[0])
  return ma
 mats=[mat("Daylight • Painted cel"),mat('Ink • Edge',True)]
 for name,(vs,fs,ts,ws) in data.items():
  me=bpy.data.meshes.new(name);me.from_pydata([point(p) for p in vs],[],fs);me.update()
  obj=bpy.data.objects.new(name,me);sc.collection.objects.link(obj);obj.parent=arm
  if ts:
   uv=me.uv_layers.new(name='Paint');uv.uv.foreach_set("vector",[c for x in ts for c in x])
  me.materials.append(mats[int(not ts)])
  for poly in me.polygons:poly.use_smooth=True
  for i,weights in enumerate(ws):
   for n,v in weights.items():
    g=obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n)
    g.add([i],v,'REPLACE')
  md=obj.modifiers.new("Skin",'ARMATURE');md.object=arm;md.use_deform_preserve_volume=False
 if os.path.exists("motion.py"):exec(compile(open("motion.py").read(),"motion.py","exec"),globals())
 bpy.ops.object.select_all(action='DESELECT')
 vl.objects.active=arm;arm.select_set(True)
 sc.unit_settings.system='METRIC'
 sc.render.filepath='//kite_'
 for area in bpy.context.screen.areas:
  if area.type=='DOPESHEET_EDITOR':
   area.spaces.active.mode='ACTION'
  if area.type=='VIEW_3D':
   sp=area.spaces.active;setup(sp.shading)
   sp.overlay.show_overlays=False
   rv=sp.region_3d;rv.view_distance=2.61;rv.view_location=point((0,0,382));rv.view_perspective='ORTHO';rv.view_rotation=Quaternion((0,0,1),radians(-12))@Quaternion((1,0,0),pi/2)
 vl.update()
 if 'save' in args:
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/kite.blend'),compress=True)
 if 'export' in args:
  # Batch the painted objects for gameplay while retaining the named parts in the working file.
  if 'batch' in args:
   bpy.ops.object.select_all(action='DESELECT')
   for obj in sc.objects:
    if obj.type=='MESH' and not obj.name.startswith('Ink'):obj.select_set(True)
   vl.objects.active=bpy.data.objects['Portrait']
   bpy.ops.object.join()
   vl.objects.active.name='Kite • Painted mesh'
   vl.objects.active.data.name='Kite • Painted mesh'
   bpy.ops.object.select_all(action='DESELECT')
   vl.objects.active=arm
  bpy.ops.export_scene.gltf(filepath=os.path.abspath('final/kite.glb'),export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=False,export_anim_slide_to_zero=True,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,export_image_format='AUTO',export_rest_position_armature=True,export_current_frame=False,export_leaf_bone=False)
def load():
 global arm,rig
 bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/kite.glb'))
 arm=next(o for o in sc.objects if o.type=='ARMATURE')
 rig=arm.data
 print('Imported',len(arm.data.bones),'bones',[(a.name,list(a.frame_range)) for a in bpy.data.actions])
 for m in bpy.data.materials:
  if m.node_tree:
   for n in m.node_tree.nodes:
    if n.type=='TEX_IMAGE':m.node_tree.nodes.active=n
if 'load' in args:load()
else:make()
if 'rest' in args:rig.pose_position='REST'
def view(label,focus,span,yaw=0,elev=0,size=(768,768)):
 cam=sc.camera
 if not cam:
  cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam
 yaw=radians(yaw);elev=radians(elev)
 forward=Vector((sin(yaw)*cos(elev),-cos(yaw)*cos(elev),sin(elev)))
 cam.location=point(focus)+forward*4
 cam.rotation_euler=(-forward).to_track_quat('-Z','Y').to_euler()
 cam.data.type='ORTHO';cam.data.ortho_scale=span*S
 sc.render.resolution_x,sc.render.resolution_y=size;sc.render.resolution_percentage=100
 sc.render.filepath=os.path.abspath('check/'+label+'.png')
 bpy.ops.render.render(write_still=True)
if 'portrait' in args:
 for deg in [0,40,90,180,-40,-90]:
  view('head'+str(deg),(0,0,72),132,deg,0,(704,704))
if 'full' in args:
 for deg in [0,40,90,180,-40,-90]:
  view('all'+str(deg),(0,0,384),790,deg,0,(768,1280))
if 'extra' in args:exec(compile(open("extra.py").read(),"extra.py","exec"),globals())
if 'audit' in args:exec(open('audit.py').read())
if 'clash' in args:exec(open('clash.py').read())
if 'qa' in args:exec(open('qa_views.py').read())
if 'stress' in args:exec(open('stress.py').read())
if 'thumbs' in args:exec(open('thumbs.py').read())
if 'hf' in args:exec(open('hf.py').read())
if 'beltcheck' in args:exec(open('beltcheck.py').read())
if 'legcheck' in args:exec(open('legcheck.py').read())
if 'parts' in args:exec(open('glbparts.py').read())
if 'hairqa' in args:exec(open('hairqa.py').read())
