import art,rig,bmesh
from collections import defaultdict
scale=.1
art.attach_uv(parts)
material=art.material(parts,True)
for p in parts:
 p.ob.data.transform(Matrix.Scale(scale,4))
 p.ob.data.update()
r=rig.rig_asset(parts,asset,scale)
arm=r.ob
sc.render.fps=30;sc.render.fps_base=1.
sc.frame_start=1;sc.frame_end=33
for i in range(33):rig.pose(r,(i%32)/32.,frame=i+1,save=True)
act=arm.animation_data.action
act.name='Walk'
act.use_fake_user=True
for layer in act.layers:
 for strip in layer.strips:
  for bag in strip.channelbags:
   for fcu in bag.fcurves:
    for pt in fcu.keyframe_points:pt.interpolation='LINEAR'
    fcu.update()
for f,label in [(1,'Front L'),(15,'Rear L'),(17,'Front R'),(31,'Rear R'),(33,'Loop')]:sc.timeline_markers.new(label,frame=f)
# Objects are joined in bind pose. Blender keeps the quad layout editable.
arm.data.pose_position='REST'
bpy.context.view_layer.update()
model=art.combine(parts,asset,'Mallow • skin')
arm.data.pose_position='POSE'
sc.frame_set(1)
bpy.context.view_layer.update()
assert len(model.data.materials)==1
assert len(model.modifiers)==1
model.data.calc_loop_triangles()
print('Character',len(model.data.vertices),'vertices',len(model.data.loop_triangles),'triangles',len(arm.data.bones),'bones')
g=[len(v.groups) for v in model.data.vertices]
print('Weights',min(g),max(g),'largest normalization error',max(abs(sum(x.weight for x in v.groups)-1) for v in model.data.vertices))
assert min(g)>0 and max(g)<=4
mesh=model.data
bm=bmesh.new();bm.from_mesh(mesh)
assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
bm.free()
print('min area',min(t.area for t in mesh.loop_triangles))
# Ease direct inspection in the outliner. Only the armature and the skin travel with the GLB.
arm.select_set(True)
bpy.context.view_layer.objects.active=arm
sc.name='Mallow • swamp gecko'
sc.unit_settings.system='METRIC'
sc.unit_settings.length_unit='CENTIMETERS'
# Same lighting in game units
for obj0 in list(sc.objects):
 if obj0.type=='LIGHT':
  obj0.location*=scale
  obj0.data.energy*=scale**2
  obj0.data.size*=scale
cam.data.clip_start=.002
cam.data.clip_end=40
floor.data.materials[0].node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.072,.132,.151,1)
def game_photo(name,loc,at,lens=52,w=1280,h=776,samples=16,ortho=False):
 photo(name,np.array(loc)*scale,np.array(at)*scale,lens,(w,h),not ortho,samples)
def studio_pass():
 sc.view_settings.look='None'
 sc.view_settings.view_transform='Khronos PBR Neutral'
 sc.view_settings.exposure=-.825
studio_pass()
cam.location=(.456,-.709,.385)
cam.data.lens=49
point(cam,(0,.023,.047))
sc.render.resolution_x=1280
sc.render.resolution_y=818
sc.cycles.samples=48
sc.render.filepath='//Mallow.png'
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   v=area.spaces.active
   v.clip_start=.001;v.clip_end=75.
   v.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
   v.region_3d.view_distance=.569
   v.region_3d.view_location=(.006,.022,.05)
   v.region_3d.view_perspective='PERSP'
   v.overlay.show_overlays=not screen.name.startswith("Layout")
   v.overlay.show_floor=False;v.overlay.show_axis_x=False;v.overlay.show_axis_y=False
   v.overlay.show_cursor=False;v.overlay.show_relationship_lines=False
   v.overlay.show_outline_selected=False
   v.shading.type='SOLID'
   v.shading.light='STUDIO'
   v.shading.color_type='TEXTURE'
   v.shading.show_cavity=True;v.shading.cavity_type='WORLD';v.shading.curvature_ridge_factor=.35
   v.shading.show_specular_highlight=True
   v.shading.background_type='WORLD'
sc.world.color=(.041,.07,.084)
sc.frame_set(1)
bpy.context.view_layer.update()
dest=os.path.abspath('final' if phase=='deliver' else 'work')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.export_scene.gltf(filepath=dest+'/gecko.glb',export_format='GLB',use_selection=True,
 export_yup=True,export_texcoords=True,export_normals=True,export_tangents=True,export_materials='EXPORT',
 export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=True,
 export_frame_step=1,export_anim_slide_to_zero=True,export_skins=True,export_influence_nb=4,export_all_influences=False,
 export_rest_position_armature=True,export_optimize_animation_size=True,
 export_cameras=False,export_lights=False,export_morph=False,export_leaf_bone=False)
model.select_set(False)
arm.select_set(True)
arm.show_in_front=True
bpy.context.view_layer.objects.active=arm
sc.frame_end=32;sc.frame_set(1)
sc.sync_mode='NONE'
sc.tool_settings.use_keyframe_insert_auto=False
bpy.ops.wm.save_as_mainfile(filepath=dest+'/gecko.blend',compress=True)
bpy.ops.render.render(write_still=False)
bpy.data.images['Render Result'].save_render(filepath=os.path.abspath('checks/'+phase+'_hero.png'))
sc.frame_set(23)
game_photo(phase+'_side',(7.9,-4.47,3.36),(0,.47,.782),49,1240,790,20)
sc.frame_set(9)
game_photo(phase+'_back',(-2.42,6.45,4.59),(0,.743,.76),46,990,780,18)
sc.frame_set(13)
game_photo(phase+'_face',(-.877,-5.2,1.79),(0,-1.1,1.202),54,872,674,16)
