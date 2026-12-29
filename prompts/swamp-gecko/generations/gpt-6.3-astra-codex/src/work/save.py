# Save a clean edit-ready scene and a game-only export.
out=base+'/final/' if 'final' in args else base+'/checks/'
prefs=bpy.context.preferences
prefs.filepaths.save_version=0
bpy.context.view_layer.update()
for ob in bpy.context.selected_objects:ob.select_set(False)
for ob in objs+[arm]:ob.select_set(True)
bpy.context.view_layer.objects.active=arm
scene.frame_set(1)
export=bpy.ops.export_scene.gltf(filepath=out+'gecko.glb',export_format='GLB',
     export_animations=True,export_animation_mode='ACTIONS',
     export_frame_range=False,export_force_sampling=True,export_anim_slide_to_zero=True,
     export_def_bones=True,export_optimize_animation_size=True,
     export_optimize_animation_keep_anim_armature=False,export_optimize_animation_keep_anim_object=False,
     export_influence_nb=4,export_rest_position_armature=True,use_selection=True,
     export_normals=True,export_texcoords=True,export_tangents=False,export_materials='EXPORT',
     export_yup=True,export_apply=False,export_lights=False,export_cameras=False)
print("GLB",export)
assert export=={'FINISHED'}
exec(open('work/continuous.py').read())
for ob in objs:ob.select_set(False)
# Studio kept out of the working viewport, F12 preview stays available.
stage.hide_viewport=True
stage.hide_render=False
scene.frame_set(11)
look(32,17,(.41,.382,.913),8.73,(1280,720),15.3)
scene.cycles.samples=48
scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.render.filepath='//Pip_'
scene.render.fps=30
scene.frame_start=1;scene.frame_end=32
scene.sync_mode='FRAME_DROP'
scene.use_preview_range=False
scene.render.use_file_extension=True
# Keep atlas packed and relative
img.filepath_raw='//Pip.png'
# Default editing view
for screen in bpy.data.screens:
    if screen.name.startswith(('Layout','Animation','Modeling','Sculpting')):
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                v3=sp.region_3d
                aim=V((.41,.373,.982))*U
                sp.lens=54
                sp.clip_start=.006;sp.clip_end=120
                v3.view_location=aim
                v3.view_distance=U*7.68
                v3.view_rotation=camera.rotation_euler.to_quaternion()
                v3.view_perspective='PERSP'
                sp.overlay.show_floor=False
                sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False;sp.overlay.show_axis_z=False
                sp.overlay.show_cursor=False
                sp.overlay.show_text=True
                sp.overlay.show_relationship_lines=False
                sp.overlay.show_outline_selected=False
                sp.overlay.show_overlays=not screen.name.startswith('Layout')
                sp.shading.type='SOLID'
                sp.shading.light='STUDIO'
                sp.shading.color_type='TEXTURE'
                sp.shading.studio_light='paint.sl'
                sp.shading.show_specular_highlight=True
                sp.shading.show_cavity=True
                sp.shading.cavity_type='WORLD'
                sp.shading.curvature_ridge_factor=.2
                sp.shading.curvature_valley_factor=.37
                sp.shading.cavity_ridge_factor=.31
                sp.shading.cavity_valley_factor=1.14
                sp.shading.background_type='WORLD'
                sp.show_region_ui=False
            if area.type=='PROPERTIES':area.spaces.active.context='DATA'
scene.world.color=(.054,.078,.099)
for n in [b.name for b in data.bones]:
    if hasattr(arm.pose.bones[n],"select"):arm.pose.bones[n].select=False
data.bones.active=data.bones['Pelvis']
bpy.ops.wm.save_as_mainfile(filepath=out+'gecko.blend',compress=True)
print("Saved",out,"•",len(objs),'meshes')
if 'savecheck' in args:
    bpy.ops.render.render(write_still=False)
    bpy.data.images['Render Result'].save_render(base+'/checks/camera.png')
