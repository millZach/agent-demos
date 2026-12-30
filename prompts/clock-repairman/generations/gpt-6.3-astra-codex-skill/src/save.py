from mathutils import Vector,Quaternion
import json,struct
# organize deform rig by task
for n in ('Locomotion','Arms','Digits • L','Digits • R','Face','Locks','Accessories'):
 arm.data.collections.new(n)
for b in arm.data.bones:
 n=b.name
 groupname='Locomotion';theme='THEME04'
 if n.startswith(('UpperArm','Forearm','Twist','Clavicle','Hand')):groupname='Arms';theme='THEME03'
 if n.startswith(('Thumb','Index','Middle','Ring','Little')):groupname='Digits • '+n[-1];theme='THEME09'
 if n.startswith(('Eye','Lid','Jaw','Brow')):groupname='Face';theme='THEME02'
 if n.startswith(('Fringe','Crown')):groupname='Locks';theme='THEME05'
 if n.startswith(('Spanner','Case','Coil')):groupname='Accessories';theme='THEME06'
 arm.data.collections[groupname].assign(b);b.color.palette=theme
arm['Artist notes']='Walk in place • 24 fps • equivalent travel 1.11 m/s | Hands 1–67 | Rest Position for turnaround'
arm.data.display_type='STICK';arm.show_in_front=True
for A in D.actions:
 lo,hi=A.frame_range
 A.use_frame_range=True;A.frame_start=lo;A.frame_end=hi;A.use_cyclic=(A.name=='Walk')

arm.select_set(True);C.view_layer.objects.active=arm
sc.render.fps=24;sc.frame_start=1;sc.frame_end=24;sc.frame_set(1)
sc.name='Clocksmith'
# framed working file
sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=False;sc.cycles.max_bounces=2;sc.cycles.transparent_max_bounces=32
if not sc.world:sc.world=D.worlds.new('Pearl')
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.77,.76,.755,1)
sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
sc.render.resolution_x=840;sc.render.resolution_y=1280;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.filepath='//clock.png'
angle=radians(-24);e=radians(4)
off=Vector((sin(angle)*cos(e),-cos(angle)*cos(e),sin(e)))*6
ca=D.cameras.new("Portrait");ca.type="ORTHO";ca.ortho_scale=2.065
ob=D.objects.new('Portrait',ca);sc.collection.objects.link(ob);sc.camera=ob;target=Vector(world((0,0,381)));ob.location=target+off;ob.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler();ob.hide_set(True)
for screen in D.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active
   sp.overlay.show_overlays=False;sp.shading.type='SOLID';sp.shading.light='FLAT';sp.shading.color_type='TEXTURE';sp.shading.show_backface_culling=True;sp.shading.show_shadows=False;sp.shading.show_cavity=False;sp.shading.show_specular_highlight=False
   sp.shading.background_type='VIEWPORT';sp.shading.background_color=(.57,.55,.53)
   sp.region_3d.view_perspective='ORTHO';sp.region_3d.view_location=target;sp.region_3d.view_rotation=(-off).to_track_quat('-Z','Y');sp.region_3d.view_distance=2.13
  if area.type=='DOPESHEET_EDITOR' and screen.name=='Layout':
   area.spaces.active.mode='ACTION'
C.preferences.filepaths.save_version=0
if "stress" not in args:bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/clock.blend'),compress=True)
# Combine submeshes on export, leaving the working file editable.
bpy.ops.object.select_all(action='DESELECT')
meshobs=[o for o in sc.objects if o.type=='MESH']
for o in meshobs:o.select_set(True)
C.view_layer.objects.active=meshobs[0];bpy.ops.object.join();combined=C.view_layer.objects.active;combined.name='Clocksmith';combined.data.name='Clocksmith'
for mat in (flat,ink):
 N=mat.node_tree.nodes;L=mat.node_tree.links;tx=N.get('Image Texture')
 shader=N.new('ShaderNodeBsdfPrincipled');L.new(tx.outputs['Color'],shader.inputs['Base Color']);L.new(shader.outputs[0],N.get('Material Output').inputs['Surface'])
 shader.inputs['Roughness'].default_value=1
sc.frame_end=67
file=os.path.abspath('check/stress.glb' if 'stress' in args else 'final/clock.glb')
arm.select_set(True)
bpy.ops.export_scene.gltf(filepath=file,export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_merge_animation='ACTION',export_image_format='AUTO',export_skins=True,export_frame_range=False,export_force_sampling=True,export_anim_slide_to_zero=True,export_optimize_animation_size=True,export_reset_pose_bones=True,export_current_frame=False,use_selection=True,export_materials='EXPORT',export_yup=True,export_normals=True,export_texcoords=True,export_leaf_bone=False)
# standard unlit extension for the painted colour pass
doc=open(file,'rb').read()
jlen=struct.unpack_from('<I',doc,12)[0];gltf=json.loads(doc[20:20+jlen]);tail=doc[20+jlen:]
print('GLB',gltf.keys())
for m in gltf['materials']:
 m['doubleSided']=False;m.setdefault('extensions',{})['KHR_materials_unlit']={}
if len(gltf['textures'])==2 and gltf['textures'][0]==gltf['textures'][1]:
 gltf['textures'].pop()
 for m in gltf['materials']:m['pbrMetallicRoughness']['baseColorTexture']['index']=0
print(gltf['materials'])
gltf['extensionsUsed']=list(dict.fromkeys(gltf.get('extensionsUsed',[])+['KHR_materials_unlit']))
gltf['animations'].sort(key=lambda a: a['name']!='Walk')
for act in gltf.get('animations',[]):print(act['name'],len(act['channels']))
data=json.dumps(gltf,separators=(',',':')).encode()
data+=b' '*(-len(data)%4)
with open(file,'wb') as f:f.write(struct.pack('<4s4I',b'glTF',2,20+len(data)+len(tail),len(data),0x4e4f534a)+data+tail)
from rotations import align_signs
align_signs(file)

