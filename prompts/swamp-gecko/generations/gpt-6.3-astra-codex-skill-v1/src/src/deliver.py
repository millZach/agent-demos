import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from finish import *
from face import *
S=.20
def combine(objects,name):
 ob=objects[0];only(ob)
 for o in objects[1:]:o.select_set(True)
 if len(objects)>1:bpy.ops.object.join()
 ob.name=name;ob.data.name=name
 return ob
def grouped():
 model();rig=attach();importkeys()
 headparts=[c.ob for c in parts.values() if c.kind in ('eye','hood','nose','head','mouth')]
 headparts=[headparts[1]]+headparts[:1]+headparts[2:]
 head=combine(headparts,'Face • blink L & R')
 for key in head.data.shape_keys.key_blocks:key.value=0.
 lily=combine([c.ob for c in parts.values() if c.kind in ('pad','petals','gold')],'Lily • removable')
 body=combine([c.ob for c in parts.values() if c.kind=='body'],'Skin • body & tail')
 meshes=[head,body,lily]
 for o in meshes:
  o.data.transform(Matrix.Scale(S,4),shape_keys=True);o.data.update()
  print(o.name,len(o.data.vertices),len(o.data.materials),len(o.vertex_groups))
  print('Shape keys',list(o.data.shape_keys.key_blocks.keys()) if o.data.shape_keys else None)
  assert all(.99995<sum(g.weight for g in v.groups)<1.00005 and 1<=len(v.groups)<=4 for v in o.data.vertices)
 rig.data.transform(Matrix.Scale(S,4))
 m=body.data.materials[0]
 m.node_tree.nodes.active=next(n for n in m.node_tree.nodes if n.label=='Grove')
 for im in bpy.data.images:
  if im.packed_file:im.filepath_raw='//'+im.name
 only(rig);bpy.context.view_layer.update()
 walk(rig,S);sc=bpy.context.scene
 sc.name='Ripple • walk cycle'
 sc.unit_settings.system='METRIC'
 sc.frame_set(1)
 sc.timeline_markers.new('Left forefoot',frame=1)
 sc.timeline_markers.new('Right forefoot',frame=17)
 rig['Forward']='-Y in Blender (+Z in glTF)'
 rig['Cycle length']='32 frames at 30 fps • frame 33 repeats frame 1'
 rig['Stride (m)']=.916*S;rig['Forward speed (m/s)']=.916*S*30/32
 rig['Expression']='Use Blink.L and Blink.R on Face. Keep eye aim within ~12 degrees.'
 return rig,meshes
def cast(items,group):
 col=bpy.data.collections.new(group);bpy.context.scene.collection.children.link(col)
 for o in items:
  for parent in list(o.users_collection):parent.objects.unlink(o)
  col.objects.link(o)
 return col
def compose():
 sc=bpy.context.scene;ob=sc.camera
 target=V((.373,.272,.503))*S
 offset=V((4.86,-6.71,3.79))
 ob.location=target+offset*S
 ob.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
 ob.data.type='ORTHO';ob.data.ortho_scale=6.027*S;ob.data.clip_start=.01
 sc.render.resolution_x=1248;sc.render.resolution_y=824
 sc.render.filepath='//'
def stage(rig,meshes):
 sc=bpy.context.scene;char=set([rig]+meshes)
 cast(char,'01   Ripple')
 setup(clay=False,samples=48)
 for o in set(sc.objects)-char:
  o.location*=S
  if o.type=='LIGHT':
   o.data.energy*=S*S*.86;o.data.size*=S
  if o.type=='MESH':
   o.name='Shadow floor'
   o.data.transform(Matrix.Translation((0,0,.00175)))
   m=o.data.materials[0];tree=m.node_tree;bs=tree.nodes.get('Principled BSDF')
   def add(kind,loc):
    n=tree.nodes.new(kind);n.location=loc;return n
   tex=add('ShaderNodeNewGeometry',(-998,252))
   dist=add('ShaderNodeVectorMath',(-774,264));dist.operation='DISTANCE';dist.inputs[1].default_value=(0,.06,0)
   ramp=add('ShaderNodeValToRGB',(-553,207))
   ramp.color_ramp.elements[0].color=(.061,.184,.201,1)
   ramp.color_ramp.elements[1].color=(.005,.018,.044,1)
   ramp.color_ramp.elements[1].position=.956
   tree.links.new(tex.outputs[0],dist.inputs[0]);tree.links.new(dist.outputs[1],ramp.inputs[0]);tree.links.new(ramp.outputs[0],bs.inputs['Base Color'])
   bs.inputs['Specular IOR Level'].default_value=.12
 compose()
 studio=cast(set(sc.objects)-char,'02   Studio  •  render only')
 for o in studio.objects:o.hide_set(True)
 only(rig)
 rig.show_in_front=True
 sc.render.engine='CYCLES';sc.cycles.device='CPU'
 sc.render.resolution_percentage=100
 sc.frame_set(1)
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active;rv=sp.region_3d
    sp.clip_start=.005;sp.clip_end=100
    rv.view_location=V((.073,.052,.104));rv.view_distance=.895
    rv.view_rotation=(-V((4.38,-6.033,3.74))).to_track_quat('-Z','Y')
    rv.view_perspective='ORTHO'
    sp.overlay.show_overlays=(screen.name!="Layout")
    sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.color_type='TEXTURE'
    sp.shading.background_type='VIEWPORT';sp.shading.background_color=(.035,.062,.081)
    if 'paint.sl' in bpy.context.preferences.studio_lights:sp.shading.studio_light='paint.sl'
    sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
    sp.shading.curvature_ridge_factor=.55
    sp.shading.show_specular_highlight=False
   if screen.name=='Layout' and area.type=='DOPESHEET_EDITOR':
    reg=next(r for r in area.regions if r.type=='WINDOW')
    with bpy.context.temp_override(screen=screen,area=area,region=reg):
     if bpy.ops.action.view_all.poll():bpy.ops.action.view_all()
 sc.sync_mode='FRAME_DROP' 
 bpy.context.view_layer.update()
def export(rig,meshes):
 sc=bpy.context.scene
 for o in list(sc.objects):
  if o not in [rig]+meshes:bpy.data.objects.remove(o,do_unlink=True)
 merged=combine(meshes,'Ripple • Gecko')
 for key in merged.data.shape_keys.key_blocks:key.value=0.
 only(rig);merged.select_set(True)
 sc.frame_start=1;sc.frame_end=33;sc.frame_set(1)
 print('export',len(merged.data.materials),list(merged.data.shape_keys.key_blocks.keys()),len(merged.data.vertices),len(rig.data.bones),sum(len(p.vertices)-2 for p in merged.data.polygons))
 bpy.ops.export_scene.gltf(filepath=base+'final/gecko.glb',export_format='GLB',
   export_image_format='AUTO',use_selection=True,export_cameras=False,export_lights=False,
   export_yup=True,export_apply=False,export_texcoords=True,export_normals=True,export_tangents=True,
   export_skins=True,export_influence_nb=4,export_all_influences=False,export_animations=True,
   export_rest_position_armature=True,export_animation_mode='ACTIONS',export_frame_range=True,export_anim_slide_to_zero=True,
   export_frame_step=1,export_force_sampling=True,export_morph=True,export_morph_normal=True,export_morph_tangent=False,
   export_try_sparse_sk=True,export_morph_reset_sk_data=True,export_optimize_animation_size=True,
   export_extras=False,export_leaf_bone=False,export_materials='EXPORT')
def main():
 rig,meshes=grouped()
 stage(rig,meshes)
 bpy.data.orphans_purge(do_recursive=True)
 bpy.ops.wm.save_as_mainfile(filepath=base+'final/gecko.blend',check_existing=False,compress=True)
 export(rig,meshes)
if __name__=='__main__':main()
