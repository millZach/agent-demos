import os,sys,bpy,math
from mathutils import Vector
from math import sin,cos,radians as rad
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/kite.glb'))
rig=next(o for o in scene.objects if o.type=='ARMATURE')
flyer=scene.objects['Flyer']
mat=flyer.data.materials[0]
assert mat.use_backface_culling
print('Reimported',len(flyer.data.vertices),len(flyer.data.polygons),len(rig.data.bones),[a.name for a in bpy.data.actions])
# Cycles does not implement glTF's raster backface flag. Match it with ray visibility.
nt=mat.node_tree
mix=next(n for n in nt.nodes if n.type=='MIX_SHADER')
geom=nt.nodes.new('ShaderNodeNewGeometry');inverse=nt.nodes.new('ShaderNodeMath');inverse.operation='SUBTRACT';inverse.inputs[0].default_value=1.
nt.links.new(geom.outputs['Backfacing'],inverse.inputs[1]);nt.links.new(inverse.outputs[0],mix.inputs[0])
scene.view_settings.view_transform='Standard';scene.render.engine='CYCLES'
scene.cycles.use_denoising=False;scene.cycles.max_bounces=1;scene.cycles.transparent_max_bounces=20
scene.cycles.filter_width=1.2;scene.cycles.use_adaptive_sampling=False
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('World')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.725,.71,.71,1)
S=.0025
def world(p):return Vector((p[0]*S,p[1]*S,(753-p[2])*S))
def switch(name):
    ad=rig.animation_data;ad.action=bpy.data.actions[name];ad.action_slot=ad.action.slots[0]
    for t in ad.nla_tracks:t.mute=True
    scene.frame_set(0)
snippet=open('build.py').read()
exec(snippet[snippet.index('camera=bpy.data.cameras.new'):snippet.index("if 'portrait' in args:")])
rig.data.pose_position='REST';scene.frame_set(1)
for i,a in enumerate([0,90,180,33,-44,145]):
    render('import%d'%i,(0,0,385),782,a,0,522,936,samples=6)
render('ihead',(0,0,96),184,0,0,730,730,samples=8)
render('ithree',(0,0,78),153,35,3,580,580,samples=6)
render('iback',(0,0,78),153,180,4,580,580,samples=6)
rig.data.pose_position='POSE'
switch('Hands')
for i,fr in enumerate([0,20,40,60]):
    scene.frame_set(fr)
    x,y,z=rig.pose.bones['Hand.L'].tail
    render('iHand'+str(i),(x/S,y/S,753-z/S),119,0,-12,430,430,samples=6)
    render('iPair'+str(i),(0,-8,256),540,0,3,650,350,samples=6)
switch('Walk')
for i in range(24):render('export_walk%02d'%i,(0,0,385),800,40,4,242,400,frame=i,samples=3)

