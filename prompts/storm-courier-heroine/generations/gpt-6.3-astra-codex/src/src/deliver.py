from collections import defaultdict
def stats(tag):
    print(tag,'triangles',sum(len(ob.data.loop_triangles) for ob in obs),'vertices',sum(len(ob.data.vertices) for ob in obs))
def join_mesh(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:ob.select_set(True)
    ctx.view_layer.objects.active=objects[0]
    bpy.ops.object.join()
    return objects[0]
def pack_scene():
    # Working file keeps paired mesh and ink sections in two collections.
    color=bpy.data.collections.new('01    Color');scene.collection.children.link(color)
    outlines=bpy.data.collections.new('02    Linework');scene.collection.children.link(outlines)
    for ob in obs:
        scene.collection.objects.unlink(ob)
        (outlines if ob.name.startswith('Ink') else color).objects.link(ob)
    arm.select_set(False)
    ctx.view_layer.objects.active=arm
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='METERS'
    scene.name='Heroine    /    Walk'
    scene.render.engine='CYCLES'
    scene.cycles.samples=8
    def setstyle(s):
        s.light='FLAT'
        s.color_type='TEXTURE'
        s.show_backface_culling=True
        s.show_shadows=False
        s.show_cavity=False
        s.show_specular_highlight=False
        s.show_object_outline=False
    setstyle(scene.display.shading)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.type='SOLID';setstyle(space.shading)
            space.shading.background_type='WORLD'
            space.clip_start=.009
            rv=space.region_3d
            rv.view_rotation=Euler((radians(87),0,radians(-10)),'XYZ').to_quaternion()
            rv.view_distance=2.22
            rv.view_location=(0,0,.835)
            rv.view_perspective='ORTHO'
    scene.world.color=(.52,.52,.54)
    cam=bpy.data.cameras.new('Portrait')
    scene.camera=bpy.data.objects.new('Portrait',cam)
    scene.collection.objects.link(scene.camera)
    cam.type='ORTHO';cam.ortho_scale=1.866
    v=Vector((-.24,-1,.055)).normalized()
    scene.camera.location=Vector((0,0,.82))+v*4
    scene.camera.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=864;scene.render.resolution_y=1296
    scene.render.filepath='//heroine.png'
    # Unlit shader link recognized by glTF. Camera renders use Eevee's material culling.
    scene.render.engine='CYCLES'
    scene.render.fps=30
    scene.timeline_markers.new('L • contact',frame=1)
    scene.timeline_markers.new('R • pass',frame=9)
    scene.timeline_markers.new('R • contact',frame=17)
    scene.timeline_markers.new('L • pass',frame=25)
    scene.timeline_markers.new('Loop',frame=33)
    arm['motion']='Walk • 32 frames at 30 fps • in place • frames 1 and 33 coincide'
    arm['front']='Faces -Y in Blender'
    arm['display']='Flat color, cull backfaces. Toggle overlays to see the bones.'
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
def export_game():
    ob=join_mesh(obs)
    ob.name='Courier';ob.data.name='Courier'
    arm.select_set(True)
    scene.frame_set(1)
    bpy.ops.export_scene.gltf(filepath=root+'/final/heroine.glb',export_format='GLB',use_selection=True,export_animations=True,export_anim_slide_to_zero=True,export_animation_mode='ACTIVE_ACTIONS',export_nla_strips_merged_animation_name='Walk',export_frame_range=True,export_force_sampling=True,export_anim_single_armature=True,export_yup=True,export_cameras=False,export_lights=False,export_skins=True,export_morph=False,export_attributes=False,export_extras=False,export_image_format='AUTO',export_def_bones=False,export_materials='EXPORT')
def use_unlit():
    for mat in bpy.data.materials:
        if not mat.use_nodes:continue
        tree=mat.node_tree
        texture=next((n for n in tree.nodes if n.type=='TEX_IMAGE'),None)
        if not texture:continue
        output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
        tree.links.new(texture.outputs[0],output.inputs[0])
        for node in list(tree.nodes):
            if node.type=='EMISSION':tree.nodes.remove(node)
        texture.location=(-285,0)
stats('OUTPUT')
use_unlit()
pack_scene()
if 'save' in arg:
    scene.render.engine='CYCLES'
    cycles_cull()
    # Lay out the renderer-specific culling graph for editing
    for mat in bpy.data.materials:
        if not mat.use_nodes:continue
        nodes=mat.node_tree.nodes
        layout={'NEW_GEOMETRY':(-600,370),'TEX_IMAGE':(-600,-70),'BSDF_TRANSPARENT':(-590,-435),'MIX_SHADER':(-130,80),'OUTPUT_MATERIAL':(130,80)}
        for n in nodes:
            if n.type in layout:n.location=layout[n.type]
        tex=next(n for n in nodes if n.type=='TEX_IMAGE')
        nodes.active=tex
        tex.width=250
        tex.label="Painted atlas    /    sRGB"
        tex.image.filepath="//Almanac.png"
    scene.use_preview_range=True
    scene.frame_preview_start=1
    scene.frame_preview_end=32
    bpy.ops.wm.save_as_mainfile(filepath=root+'/final/heroine.blend',compress=True)
    scene.use_preview_range=False
    use_unlit()
export_game()
