# Working scene. Keep the game export independent of viewport/studio settings.
import os
ctx.preferences.filepaths.save_version=0
mesh=ob.data
scene.render.fps=30
scene.name='Reedmaw'
scene.render.image_settings.file_format='PNG'
scene.world=bpy.data.worlds.new('Gallery')
scene.world.color=(.27,.27,.27)
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.63,.64,.65,1)
arm.show_in_front=False
arm.data.display_type='STICK'
arm.data.show_names=False
arm.data.show_axes=False
arm['Playback']='Walk 0 – 40   •   Attack 0 – 84   •   30 fps'
arm['Distance per walk cycle']=1.188
arm['Game forward']='-Y in Blender'
arm['Role']='Bog hunter'
arm.data.pose_position='POSE'
for group in ('Core','Face','Claws','Legs','Tail','Moss'):
 arm.data.collections.new(group)
for n,b in arm.data.bones.items():
 group='Core'
 if n.startswith(('Eye','Lid','Mandible','Tongue')):group='Face'
 if n.startswith(('Palm','Index','Long','Outer','Thumb')):group='Claws'
 if n.startswith(('Foot','Toe','Hock','Shin','Thigh')):group='Legs'
 if n.startswith('Tail.'):group='Tail'
 if n.startswith('Moss.'):group='Moss'
 arm.data.collections[group].assign(b)
for act in bpy.data.actions:
 act.use_frame_range=True;act.frame_start=0;act.frame_end=40 if act.name=='Walk' else 84
 act.use_cyclic=act.name=='Walk'
 if act.name=='Attack':
  for f,n in [(0,'Rest'),(8,'Load'),(22,'Spread'),(24,'Roar'),(33,'Snarl'),(41,'Windup'),(47,'Clench'),(49,'Max reach'),(50,'Cross center'),(53,'Rake'),(57,'Follow through'),(66,'Release'),(75,'Settle'),(84,'Rest')]:act.pose_markers.new(n).frame=f
 if act.name=='Walk':
  for f,n in [(0,'Left down'),(10,'Passing'),(20,'Right down'),(30,'Passing'),(40,'Loop')]:act.pose_markers.new(n).frame=f
activate(arm)
def viewport():
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active
    sp.overlay.show_overlays=False
    sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
    sp.shading.light='STUDIO';sp.shading.studio_light='paint.sl'
    sp.region_3d.view_distance=4.08;sp.region_3d.view_perspective='ORTHO'
    sp.region_3d.view_location=(0,0,1.61)
    sp.region_3d.view_rotation=Vector((-.51,.855,-.11)).to_track_quat('-Z','Y')
   if area.type=='PROPERTIES' and screen.name=='Layout':area.spaces.active.context='OUTPUT'
   if area.type=='DOPESHEET_EDITOR' and screen.name in ('Layout','Animation'):
    area.spaces.active.mode='ACTION'
    area.spaces.active.dopesheet.show_only_selected=False
viewport()
scene.frame_end=39
scene.frame_set(0)
def doexport(path):
 bpy.ops.export_scene.gltf(filepath=os.path.abspath(path),export_format='GLB',export_materials='EXPORT',export_texcoords=True,export_normals=True,export_tangents=True,export_morph=False,export_skins=True,export_animations=True,export_frame_range=False,export_rest_position_armature=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_anim_single_armature=True,export_optimize_animation_size=True,export_anim_slide_to_zero=True,export_leaf_bone=False,export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/bog.blend'),compress=True)
doexport('final/bog.glb')

if 'qa' in args:exec(open('stress.py').read())
