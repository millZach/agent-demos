import bmesh
sc.name='Attack'
sc.frame_set(1)
arm.animation_data.action=attack
ctx.view_layer.update()
def cap_triangles():
 # keep the long loft quads for editing, triangulate end caps for MikkTSpace
 bm=bmesh.new()
 bm.from_mesh(mesh)
 caps=[f for f in bm.faces if len(f.verts)>4]
 bmesh.ops.triangulate(bm,faces=caps,ngon_method='EAR_CLIP')
 bm.to_mesh(mesh)
 bm.free()
 mesh.update()
 mesh.calc_loop_triangles()
 print('Ready',len(mesh.vertices),len(mesh.loop_triangles),len(mesh.polygons),flush=True)
cap_triangles()
for m in mesh.materials:
 m.use_backface_culling=True
 for node in m.node_tree.nodes:
  if node.type=='TEX_IMAGE' and node.image.name.startswith('Bog_Paint'):
   node.select=True;m.node_tree.nodes.active=node
for o in [mob,arm]:o.select_set(True)
sc.frame_start=1;sc.frame_end=65
ctx.view_layer.objects.active=arm
ctx.view_layer.update()
print('EXPORT',flush=True)
bpy.ops.export_scene.gltf(
 filepath=os.path.abspath('final/bog.glb'),export_format='GLB',
 use_selection=True,export_yup=True,export_texcoords=True,export_normals=True,
 export_tangents=True,export_materials='EXPORT',export_image_format='AUTO',
 export_skins=True,export_def_bones=False,export_animations=True,
 export_force_sampling=True,export_frame_range=False,export_animation_mode='ACTIONS',
 export_anim_single_armature=True,export_action_filter=False,export_merge_animation='ACTION',
 export_frame_step=1,export_anim_slide_to_zero=True,export_leaf_bone=False,
 export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,
 export_current_frame=False,export_reset_pose_bones=True,export_rest_position_armature=True,
 export_influence_nb=4,export_all_influences=False,export_morph=False,
 export_cameras=False,export_lights=False,export_extras=False)
print('WROTE',os.path.getsize('final/bog.glb'),flush=True)
# Two playback scenes share one mesh, skeleton definition and all paint.
arm.animation_data.action=attack
def setup(scene,action,keys,length):
 scene.render.fps=24;scene.frame_start=1;scene.frame_end=length
 for f,key in keys:scene.timeline_markers.new(key,frame=f)
 scene.frame_set(1)
setup(sc,attack,[(1,'Rest'),(7,'Dip'),(18,'Rear'),(22,'Roar'),(30,'Windup'),(35,'Rake'),(41,'Follow'),(53,'Recover'),(65,'Rest')],65)
sc.render.engine='CYCLES'
sc.cycles.samples=24
sc.cycles.use_denoising=True
sc.cycles.max_bounces=3
sc.render.resolution_percentage=100
sc.render.resolution_x=1080;sc.render.resolution_y=1080
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=True
sc.render.filepath='//study.png'
sc.view_settings.view_transform='Khronos PBR Neutral';sc.view_settings.exposure=-.34
sc.world=bpy.data.worlds.new('Overcast')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.48,.51,.58,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.96
studio=bpy.data.collections.new('Studio • render only')
sc.collection.children.link(studio)
def aim(o,pt):
 o.rotation_euler=(pt-o.location).to_track_quat('-Z','Y').to_euler()
for name,loc,energy,size,color in [('Cloudbreak',(-3.7,-4.2,6.4),440,3.5,(1,.91,.79)),('Sky',(3,-3.2,3.3),165,3.6,(.84,.91,1)),('Rim',(1,3.8,5.6),510,3,(1,.95,.84)),('Bounce',(-2,1,.6),70,3,(.94,.85,.7))]:
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=loc;aim(o,xyz((0,646,295)))
ca=bpy.data.cameras.new('Portrait');cam=bpy.data.objects.new('Portrait',ca);studio.objects.link(cam);sc.camera=cam
ca.type='ORTHO';ca.ortho_scale=4.44;ca.clip_end=100
c=xyz((0,655,303))
cam.location=c+Vector((.46,-.88,.12))*8;aim(cam,c)
studio.hide_viewport=True
studio.hide_select=True
mob.select_set(False)
# Set editor state for immediate materials and a clean orbit view.
for scr in bpy.data.screens:
 for area in scr.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active
   sp.overlay.show_overlays=False
   sp.shading.type='SOLID'
   sp.shading.light='STUDIO'
   sp.shading.color_type='TEXTURE'
   sp.shading.show_cavity=True
   sp.shading.cavity_type='BOTH'
   sp.shading.curvature_ridge_factor=.84
   sp.shading.curvature_valley_factor=.94
   sp.shading.cavity_ridge_factor=.63
   sp.shading.cavity_valley_factor=.91
   sp.shading.show_object_outline=False
   sp.shading.show_specular_highlight=True
   sp.shading.studio_light='paint.sl'
   sp.shading.studiolight_rotate_z=.43;sp.shading.studiolight_background_alpha=0.
   sp.shading.studiolight_intensity=.86
   sp.clip_start=.01;sp.clip_end=300
   reg=sp.region_3d;reg.view_distance=4.23
   reg.view_location=xyz((0,657,322))
   reg.view_rotation=(Vector((-.48,.91,-.108))).to_track_quat('-Z','Y')
   reg.view_perspective='ORTHO'
# Duplicated scene objects refer to the original mesh and armature data
other=sc.copy();other.name='Walk';other.use_fake_user=True;other.timeline_markers.clear()
ao=arm.copy();mo=mob.copy()
other.collection.objects.unlink(arm);other.collection.objects.unlink(mob)
other.collection.objects.link(ao);other.collection.objects.link(mo)
mo.parent=ao;mo.modifiers[0].object=ao;ao.animation_data.action=walk
setup(other,walk,[(1,'Left contact'),(9,'Pass'),(17,'Right contact'),(25,'Pass'),(33,'Loop')],33)
for layer in other.view_layers:
 layer.objects.active=ao
for scene in (other,sc):
 scene.frame_set(1)
sc.frame_set(1);ctx.view_layer.update()
print('SCENE USERS',[(s.name,s.users) for s in bpy.data.scenes], flush=True)
for im in bpy.data.images:
 if im.packed_file:im.filepath_raw='//'+im.name
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/bog.blend'),compress=True,relative_remap=False)
print('BLEND',os.path.getsize('final/bog.blend'),flush=True)
