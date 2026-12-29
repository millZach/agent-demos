"""Courier • authoring scene and exchange file. Run via blender.sh only."""
import os,sys,pickle,math,json,struct
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
from math import radians,sin,cos,pi
HERE=os.path.dirname(__file__)
def path(x):return os.path.join(HERE,x)
args=sys.argv[sys.argv.index('--')+1:]
S=.0021
reflect=np.diag([1.,1.,-1.])
def space(p):return S*(np.asarray(p)-[0,0,866])@reflect
def linear(h):return tuple((x/255/12.92 if x/255<.04045 else ((x/255+.055)/1.055)**2.4) for x in bytes.fromhex(h))
def mattex():
 mat=bpy.data.materials.new('Courier  •  Painted colour')
 mat.use_nodes=True;mat.use_backface_culling=True
 nodes=mat.node_tree.nodes;link=mat.node_tree.links.new;nodes.clear()
 tx=nodes.new('ShaderNodeTexImage');tx.location=(-540,220)
 im=bpy.data.images.load(path('maps/Courier.png'));im.pack();tx.image=im;im.name='Courier • Albedo + ink | 2048'
 tx.label='sRGB  /  2048 × 2048';tx.interpolation='Linear'
 sh=nodes.new('ShaderNodeEmission');sh.location=(-170,250);link(tx.outputs[0],sh.inputs[0])
 back=nodes.new('ShaderNodeNewGeometry');back.location=(-560,-60)
 hide=nodes.new('ShaderNodeBsdfTransparent');hide.location=(-155,80)
 mix=nodes.new('ShaderNodeMixShader');mix.location=(90,240)
 link(back.outputs['Backfacing'],mix.inputs[0]);link(sh.outputs[0],mix.inputs[1]);link(hide.outputs[0],mix.inputs[2])
 out=nodes.new('ShaderNodeOutputMaterial');out.location=(330,240)
 link(mix.outputs[0],out.inputs[0])
 nodes.active=tx
 return mat
def exchange_shader(mat):
 nt=mat.node_tree
 t=next(i for i in nt.nodes if i.type=='TEX_IMAGE')
 o=next(i for i in nt.nodes if i.type=='OUTPUT_MATERIAL')
 sh=nt.nodes.new('ShaderNodeBackground')
 nt.links.new(t.outputs[0],sh.inputs[0]);nt.links.new(sh.outputs[0],o.inputs[0])
 mat.use_backface_culling=True
def rigscene():
 arm=bpy.data.armatures.new('Courier | Deform')
 rig=bpy.data.objects.new('Courier',arm);studio.objects.link(rig)
 bpy.context.view_layer.objects.active=rig;rig.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 for n,(parent,start,end)in bones.items():
  b=arm.edit_bones.new(n);b.head=space(start);b.tail=space(end)
  if parent:
   b.parent=arm.edit_bones[parent]
   if (b.head-b.parent.tail).length<1.e-6:b.use_connect=True
  b.align_roll(Vector((0,-1,0)) if abs(b.vector.normalized().y)<.95 else Vector((0,0,1)))
 bpy.ops.object.mode_set(mode='OBJECT')
 arm.display_type='OCTAHEDRAL';rig.show_in_front=True
 for c,names,palette in [
 ('Balance',['Root','Hips','Spine','Chest','Neck','Head'],'THEME09'),
 ('Legs',['Thigh','Shin','Foot','Toe'],'THEME04'),
 ('Arms',['Clavicle','UpperArm','Forearm','Hand'],'THEME03'),
 ('Fingers',['Thumb','Pinky','Index','Middle','Ring'],'THEME06'),
 ('Hair & bag',['Plait','Tassel','Bob','Satchel'],'THEME07')]:
  group=arm.collections.new(c)
  for b in arm.bones:
   if any(b.name.startswith(n)for n in names):
    group.assign(b);b.color.palette=palette
 rig['About']='1.26 m stride  |  32 frames @ 30 fps  |  in place'
 rig['Front']='-Y   •   Z up   •   Ground at origin'
 rig['Facial controls']='Shape keys on 01 Portrait'
 return rig
def poses(obj,m):
 # convert world transforms around bind pivots to the armature's local bone bases
 for n,(par,h,t) in bones.items():
  b=obj.pose.bones[n]
  R,tr=m[n]
  Rp,tp=m[par] if par else (np.eye(3),np.zeros(3))
  B=np.array(b.bone.matrix_local.to_3x3())
  T=reflect@B
  d=T.T@Rp.T@((R-Rp)@h+tr-tp)*S
  q=Matrix(T.T@Rp.T@R@T).to_quaternion()
  if q.dot(b.rotation_quaternion)<0:q.negate()
  b.rotation_mode='QUATERNION';b.rotation_quaternion=q
  b.location=d
  if np.linalg.norm(d)>1.e-5 and n!='Hips':print('Unexpected translation',n,d)
def walkkeys():
 for i,m in enumerate(anim,0):
  poses(rig,m)
  for b in rig.pose.bones:
   b.keyframe_insert(data_path='rotation_quaternion',frame=i,group=b.name)
   if b.name=='Hips':b.keyframe_insert(data_path='location',frame=i,group=b.name)
 a=rig.animation_data.action;a.name='Walk'
 for layer in a.layers:
  for strip in layer.strips:
   for cb in strip.channelbags:
    for fcu in cb.fcurves:
     for k in fcu.keyframe_points:k.interpolation='LINEAR'
 for n,i in [('L • heel',1),('L • down',3),('Pass / R',9),('R • heel',17),('R • down',19),('Pass / L',25),('Loop',33)]:scene.timeline_markers.new(n,frame=i-1)
def makeskin(n,data):
 v=space(data['verts']);uv=np.concatenate([u[::-1] for u in data['uv']]).astype('f');uv[:,1]=1-uv[:,1]
 me=bpy.data.meshes.new(n);me.from_pydata(v.tolist(),[],[f[::-1]for f in data['faces']])
 me.update()
 assert not me.validate(verbose=True),n
 layer=me.uv_layers.new(name='Courier UV')
 layer.data.foreach_set('uv',uv.ravel())
 me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
 me.materials.append(mat)
 o=bpy.data.objects.new(n,me);studio.objects.link(o)
 o.parent=rig
 # create a consistent bone list so joined meshes share the same skin
 vg={n:o.vertex_groups.new(name=n)for n in bones}
 for i,w in enumerate(data['weights']):
  assert w and len(w)<=4
  for b,x in w.items():
   if x>0:vg[b].add([i],float(x),'REPLACE')
 if data['keys']:
  o.shape_key_add(name='Basis')
  for k,d in data['keys'].items():
   key=o.shape_key_add(name=k,from_mix=False);key.value=0
   for i,x in d.items():key.data[i].co=space(x)
 mod=o.modifiers.new('Courier  /  deformation','ARMATURE');mod.object=rig
 return o
def configure(scene):
 scene.render.fps=30;scene.render.fps_base=1;scene.frame_start=0;scene.frame_end=31
 scene.render.resolution_x=1024;scene.render.resolution_y=1024;scene.render.resolution_percentage=100
 scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
 scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.cycles.transparent_max_bounces=64
 scene.cycles.max_bounces=1;scene.cycles.use_adaptive_sampling=False
 if not scene.world:scene.world=bpy.data.worlds.new('Paper')
 scene.world.color=linear('dbdada');scene.world.use_nodes=True
 scene.world.node_tree.nodes['Background'].inputs[0].default_value=(*linear('dbdada'),1)
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
 scene.render.film_transparent=False;scene.render.filter_size=1.1
def camera(scene):
 c=bpy.data.cameras.new('Proof | Orthographic');cam=bpy.data.objects.new('Proof | Orthographic',c)
 scene.collection.objects.link(cam);scene.camera=cam
 return cam
def lens(cam,yaw=0,elev=0,cen=(0,0,448),size=927,persp=False):
 a,b=radians(yaw),radians(elev)
 vec=Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
 cam.data.type='PERSP' if persp else 'ORTHO'
 cam.data.lens=46;cam.data.ortho_scale=size*S
 cam.location=Vector(space(cen))+vec*(size*S*46/36 if persp else 5)
 cam.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
 return cam
def viewport():
 for screen in bpy.data.screens:
  for ar in screen.areas:
   if ar.type!='VIEW_3D':continue
   sp=ar.spaces.active
   sp.shading.type='SOLID';sp.shading.light='FLAT';sp.shading.color_type='TEXTURE'
   sp.shading.show_cavity=False;sp.shading.show_shadows=False;sp.shading.show_specular_highlight=False;sp.shading.show_backface_culling=True
   sp.shading.background_type='WORLD';sp.shading.show_object_outline=False
   sp.overlay.show_overlays=False
   sp.region_3d.view_location=Vector(space([0,0,450]));sp.region_3d.view_distance=2.18
   sp.region_3d.view_rotation=Quaternion((0,0,1),radians(23))@Quaternion((1,0,0),radians(89))
   sp.region_3d.view_perspective='ORTHO'
def render(scene,fname,yaw,elev,cen,size,w,h,persp=False):
 lens(scene.camera,yaw,elev,cen,size,persp)
 scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=path('tests/'+fname+'.png')
 bpy.ops.render.render(write_still=True)
def export():
 # keep the editing scene modular. Deliver two skinned primitives to the game.
 bpy.ops.object.select_all(action='DESELECT')
 for o in skins[1:]:o.select_set(True)
 bpy.context.view_layer.objects.active=skins[1]
 bpy.ops.object.join()
 skins[1].data.name='Courier | Costume';skins[1].name='Courier | Costume';skins[0].name='Courier | Expressions'
 for ob in [rig,skins[0],skins[1]]:ob.select_set(True)
 bpy.context.view_layer.objects.active=rig
 scene.frame_end=32;scene.frame_set(0)
 exchange_shader(mat)
 bpy.ops.export_scene.gltf(filepath=path('final/heroine.glb'),export_format='GLB',use_selection=True,export_yup=True,export_apply=False,
 export_skins=True,export_animations=True,export_animation_mode='ACTIONS',export_frame_range=True,export_frame_step=1,
 export_force_sampling=True,export_optimize_animation_size=True,export_morph=True,export_morph_normal=False,export_normals=True,
 export_morph_animation=False,export_leaf_bone=False,export_image_format='AUTO',export_def_bones=False)
def build():
 global studio,scene,rig,bones,anim,mat,skins
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.context.preferences.filepaths.save_version=0
 scene=bpy.context.scene;scene.name='COURIER   /   Walk';configure(scene)
 studio=bpy.data.collections.new('Courier   •   Character')
 scene.collection.children.link(studio)
 bones,anim,examples=pickle.load(open(path('motion.bin'),'rb'))
 objects=pickle.load(open(path('model.bin'),'rb'))
 mat=mattex();rig=rigscene()
 skins=[makeskin(n,m)for n,m in objects.items()]
 walkkeys()
 scene.frame_set(15);bpy.context.view_layer.update()
 cam=camera(scene);lens(cam,23,2)
 viewport()
 bpy.ops.wm.save_as_mainfile(filepath=path('final/heroine.blend'),compress=True)
 if 'check' in args:
  render(scene,'authored',23,2,(0,0,465),915,546,906)
 export()
if __name__=='__main__':build()
