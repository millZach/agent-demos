"""Blender 5.2 | assemble painted geometry, deform rig, baked walk and studio."""
from pathlib import Path
import bpy,math,numpy as np,os,json,sys
from mathutils import Matrix,Vector,Quaternion
from math import pi,cos,sin,radians
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'work'
OUT=ROOT/'final'
inputs=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='Hearth Warden'
asset=bpy.data.collections.new('GATEKEEPER')
scene.collection.children.link(asset)
bpy.context.preferences.filepaths.save_version=0
def surface():
 mat=bpy.data.materials.new('Warden  /  painted steel, hide & skin')
 mat.use_nodes=True
 tree=mat.node_tree
 shader=tree.nodes.get('Principled BSDF')
 shader.location=(250,150);tree.nodes.get('Material Output').location=(630,150)
 def node(t,x,y):
  a=tree.nodes.new(t);a.location=(x,y);return a
 def texture(name,y):
  nt=node('ShaderNodeTexImage',-670,y)
  im=bpy.data.images.load(str(DATA/(name+'.png')))
  if name!='Pigment':im.colorspace_settings.name='Non-Color'
  im.pack();im.filepath='//'+name+'.png'
  nt.image=im;nt.label=name+'   •   2048²';nt.width=266
  return nt
 diff=texture('Pigment',430);mr=texture('Finish',80);normal=texture('Relief',-300)
 sep=node('ShaderNodeSeparateColor',-230,20);sep.mode='RGB'
 nor=node('ShaderNodeNormalMap',-180,-300);nor.inputs['Strength'].default_value=.81
 def link(a,out,b,inp):tree.links.new(a.outputs[out],b.inputs[inp])
 link(diff,'Color',shader,'Base Color')
 link(mr,'Color',sep,'Color')
 link(sep,'Green',shader,'Roughness');link(sep,'Blue',shader,'Metallic')
 link(normal,'Color',nor,'Color');link(nor,'Normal',shader,'Normal')
 for n in tree.nodes:n.select=False
 diff.select=True;tree.nodes.active=diff
 return mat
def build():
 info=json.load(open(DATA/'rig.json'))
 data=np.load(DATA/'body.npz')
 p,n,f,uv=data['p'],data['n'],data['f'],data['uv']
 mesh=bpy.data.meshes.new('Warden • game topology')
 # Keep the authored cross-sections as editable quad loops in the working file.
 source=data['mat'];merge=data['merge']
 polygons=[];loops=[];ids=[]
 k=0
 while k<len(f):
  ids.append(int(source[k]))
  if merge[k]:
   assert f[k,2]==f[k+1,2] and f[k,0]==f[k+1,1]
   polygons.append([int(f[k,2]),int(f[k+1,0]),int(f[k,0]),int(f[k,1])])
   loops.extend((uv[k,2],uv[k+1,0],uv[k,0],uv[k,1]))
   k+=2
  else:
   polygons.append(f[k].tolist());loops.extend(uv[k])
   k+=1
 mesh.from_pydata(p.tolist(),[],polygons)
 print('Editable quads',np.count_nonzero(merge)//2)
 mesh.update()
 print('Validation changes',mesh.validate(verbose=True))
 mesh.polygons.foreach_set('use_smooth',np.ones(len(polygons),dtype=bool))
 mesh.normals_split_custom_set_from_vertices(n.tolist())
 u=mesh.uv_layers.new(name='Paint')
 u.data.foreach_set('uv',np.ascontiguousarray(loops,dtype=np.float32).ravel())
 # face-set numbers for isolation in sculpt mode
 patches=mesh.attributes.new('.sculpt_face_set','INT','FACE')
 patches.data.foreach_set('value',np.asarray(ids,dtype=np.int32)+1)
 mesh.materials.append(surface())
 obj=bpy.data.objects.new('Ogre',mesh)
 asset.objects.link(obj)
 ar=bpy.data.armatures.new('Warden skeleton')
 arm=bpy.data.objects.new('Gatekeeper',ar)
 asset.objects.link(arm)
 arm.select_set(True);bpy.context.view_layer.objects.active=arm
 bpy.ops.object.mode_set(mode='EDIT')
 for key,b in info['bones'].items():
  eb=ar.edit_bones.new(key);eb.head=b['head'];eb.tail=b['tail']
  if b['parent']:
   eb.parent=ar.edit_bones[b['parent']]
   eb.use_connect=(eb.parent.tail-eb.head).length<.00001
  eb.align_roll(Vector((0,-1,0)) if abs(eb.vector.normalized().y)<.96 else Vector((0,0,1)))
 bpy.ops.object.mode_set(mode='OBJECT')
 for name in ['Torso and head','Limbs','Fingers','Costume']:
  ar.collections.new(name)
 for i,key in enumerate(info['bones']):
  bn=ar.bones[key]
  group=0
  if key.startswith(('UpperArm','Clavicle','Forearm','Hand','Thigh','Shin','Foot','Toes')):group=1
  if key.startswith(('Index','Middle','Ring','Little','Thumb')):group=2
  if key.startswith(('Keys','Pauldron','Lantern','Train','Drape','Beard')):group=3
  ar.collections[group].assign(bn)
  bn.color.palette=['THEME04','THEME03','THEME05','THEME09'][group]
 ar.display_type='OCTAHEDRAL'
 arm.show_in_front=True
 obj.parent=arm
 mod=obj.modifiers.new('Skin • linear','ARMATURE');mod.object=arm
 groups=[obj.vertex_groups.new(name=k) for k in info['bones']]
 for i,(idx,weights) in enumerate(zip(data['boneid'],data['weights'])):
  for j,x in zip(idx,weights):
   if x>0:groups[j].add([i],float(x),'REPLACE')
 scene.frame_start=1;scene.frame_end=info['frames']+1
 scene.render.fps=info['fps']
 anim=arm.animation_data_create()
 action=bpy.data.actions.new('Walk')
 anim.action=action
 prev={}
 motion=data['motion']
 rest={k:ar.bones[k].matrix_local.copy() for k in info['bones']}
 for frame,matrices in enumerate(motion,1):
  current={}
  for key,delta in zip(info['bones'],matrices):
   parent=info['bones'][key]['parent']
   current[key]=Matrix(delta.tolist())@rest[key]
   local=rest[key].inverted()@current[key]
   if parent:local=rest[key].inverted()@rest[parent]@current[parent].inverted()@current[key]
   pb=arm.pose.bones[key]
   pb.rotation_mode='QUATERNION'
   q=local.to_quaternion().normalized()
   if key in prev and q.dot(prev[key])<0:q.negate()
   prev[key]=q
   pb.rotation_quaternion=q
   if key=='Pelvis':
    pb.location=local.to_translation()
    pb.keyframe_insert(data_path='location',frame=frame,group=key)
   if key not in ('Root','Eye.L','Eye.R'):
    pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=key)
 for layer in action.layers:
  for st in layer.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for pt in fc.keyframe_points:pt.interpolation='LINEAR'
 action.use_frame_range=True
 action.frame_start=1;action.frame_end=info['frames']+1
 action.use_cyclic=True
 for i,label in [(1,'L contact'),(9,'Passing'),(17,'R contact'),(25,'Passing'),(33,'Loop')]:
  scene.timeline_markers.new(label,frame=i)
 scene.frame_set(1)
 arm['Walk']='In place, 24 fps. One full stride = 1.008 m in 32 frames.'
 obj['Source']='Hand-built for the supplied ogre turnaround'
 obj['Triangles']=len(f)
 return arm,obj
def studio():
 lights=bpy.data.collections.new('STUDIO  /  render only')
 scene.collection.children.link(lights)
 def aim(obj,p):obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
 def lamp(name,location,target,color,watts,size):
  light=bpy.data.lights.new(name,'AREA')
  light.energy=watts;light.color=color;light.shape='DISK';light.size=size
  o=bpy.data.objects.new(name,light);lights.objects.link(o)
  o.location=location;aim(o,target);o.hide_set(True)
 lamp('Window',(-3,-4.6,5.9),(0,0,1.6),(1,.88,.77),380,4.)
 lamp('Bounce',(3.2,-3.2,2.8),(0,0,1.4),(.78,.86,1.),235,3.9)
 lamp('Rim',(.5,2.8,5.6),(0,0,1.5),(1.,.93,.85),335,3.55)
 cam=bpy.data.cameras.new('Portrait')
 cam.type='ORTHO';cam.ortho_scale=3.05
 o=bpy.data.objects.new('Inspection',cam);lights.objects.link(o)
 o.location=(-2,-10,2.35);aim(o,(0,-.02,1.38));o.hide_set(True);scene.camera=o
 w=bpy.data.worlds.new('Soft grey')
 w.use_nodes=True
 w.node_tree.nodes.get('Background').inputs['Color'].default_value=(.7,.72,.78,1)
 w.node_tree.nodes.get('Background').inputs['Strength'].default_value=.49
 scene.world=w
 scene.render.engine='CYCLES'
 scene.cycles.samples=32;scene.cycles.use_denoising=True
 scene.cycles.max_bounces=3
 scene.render.resolution_percentage=100;scene.render.resolution_x=880;scene.render.resolution_y=960
 scene.view_settings.view_transform='Khronos PBR Neutral'
 scene.view_settings.look='None'
 scene.render.image_settings.file_format='PNG'
 scene.render.filepath='//ogre.png'
def layout():
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active
    sp.region_3d.view_distance=3.64
    sp.region_3d.view_location=(0,-.03,1.36)
    sp.region_3d.view_rotation=Quaternion((0,0,1),radians(-14))@Quaternion((1,0,0),radians(86))
    sp.region_3d.view_perspective='ORTHO'
    sp.shading.type='SOLID';sp.shading.light='STUDIO'
    sp.shading.studio_light='paint.sl';sp.shading.color_type='TEXTURE'
    sp.shading.show_specular_highlight=False
    sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
    sp.shading.curvature_ridge_factor=.45;sp.shading.curvature_valley_factor=.52
    sp.overlay.show_overlays=False
    sp.shading.background_type='WORLD'
   if area.type=='DOPESHEET_EDITOR' and screen==bpy.context.screen:
    try:
     reg=next(r for r in area.regions if r.type=='WINDOW')
     with bpy.context.temp_override(area=area,region=reg):
      if bpy.ops.action.view_all.poll():bpy.ops.action.view_all()
    except Exception as err:print('Timeline',err)
 scene.frame_end=32;scene.frame_set(1)
 scene.sync_mode='FRAME_DROP'
arm,obj=build()
studio()
if 'draft' not in inputs:
 obj.select_set(True);arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.export_scene.gltf(filepath=str(OUT/'ogre.glb'),export_format='GLB',use_selection=True,export_image_format='AUTO',export_normals=True,export_tangents=True,export_animations=True,export_frame_range=True,export_force_sampling=True,export_animation_mode='ACTIONS',export_anim_slide_to_zero=True,export_skins=True,export_rest_position_armature=True,export_optimize_animation_size=True,export_def_bones=False,export_apply=False,export_cameras=False,export_lights=False,export_leaf_bone=False,export_yup=True)
 obj.select_set(False)
layout()
arm.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ogre.blend'),compress=True)
