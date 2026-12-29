# Keep the convenient preview scene out of the game export
bpy.context.preferences.filepaths.save_version=0
scene.frame_set(1)
scene.frame_start=1
scene.frame_end=36
scene.render.fps=24
scene.render.filepath='//render_'
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.cycles.device='CPU'
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True);body.select_set(True)
bpy.context.view_layer.objects.active=rig
body['Design']='Gatekeeper • single material, right knee plate, left pauldron'
rig['Motion']='Walk in place • 24 fps, 36 frames, repeat on 37'
rig['Stride (m)']=1.016
rig['Travel (m/s)']=1.016/1.5
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.0
props={prop.identifier for prop in bpy.ops.export_scene.gltf.get_rna_type().properties}
opts=dict(filepath=os.path.abspath('final/ogre.glb'),export_format='GLB',use_selection=True,export_yup=True,
    export_texcoords=True,export_normals=True,export_tangents=True,export_materials='EXPORT',
    export_animations=True,export_frame_range=False,export_anim_slide_to_zero=True,export_force_sampling=True,export_skins=True,export_all_influences=False,
    export_animation_mode='ACTIONS',export_optimize_animation_size=True,export_extras=False,export_cameras=False,export_lights=False,export_def_bones=False,export_anim_single_armature=True)
print('unsupported options',list(set(opts)-props))
bpy.ops.export_scene.gltf(**{k:v for k,v in opts.items() if k in props})
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=rig
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':
            sp=ar.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.type='SOLID'
            sp.shading.light='STUDIO'
            sp.shading.color_type='TEXTURE'
            sp.shading.show_cavity=True
            sp.shading.cavity_type='WORLD'
            sp.shading.curvature_ridge_factor=.5
            sp.shading.curvature_valley_factor=.5
            sp.shading.show_specular_highlight=False
            sp.region_3d.view_distance=4.10
            sp.region_3d.view_location=pos((0,0,356))
            sp.region_3d.view_rotation=mathutils.Euler((radians(86),0,radians(-17))).to_quaternion()
            sp.region_3d.view_perspective='ORTHO'
nodes.active=base
for no in nodes:no.select=no==base
# packed images use relative paths for editing
for im in [base.image,normal.image,orm.image]:
    im.filepath='//'+im.name
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/ogre.blend'),compress=True)
scene.cycles.device='GPU';scene.cycles.samples=10
