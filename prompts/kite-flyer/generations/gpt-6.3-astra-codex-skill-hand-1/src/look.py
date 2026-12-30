import sys,os,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,os.getcwd())
from core import *
args=sys.argv[sys.argv.index('--')+1:]
file='test/preview.glb'
if args[0].endswith('.glb') or args[0].endswith('.blend'):file=args.pop(0)
bpy.ops.wm.read_factory_settings(use_empty=True)
if file.endswith('.glb'):bpy.ops.import_scene.gltf(filepath=os.path.abspath(file))
else:bpy.ops.wm.open_mainfile(filepath=os.path.abspath(file))
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=int(os.getenv('SAMPLES','3'));scene.cycles.use_denoising=False;scene.cycles.max_bounces=0;scene.cycles.transparent_max_bounces=48
scene.world=bpy.data.worlds.new('grey paper');scene.world.color=(.715,.708,.708);scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.715,.708,.708,1)
scene.view_settings.view_transform='Standard';scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100
scene.render.fps=24
# Cycles ignores material viewport culling, apply a ray equivalent for the verification renders
for m in bpy.data.materials:
 if not m.node_tree:continue
 n=m.node_tree.nodes;l=m.node_tree.links.new
 im=next((k for k in n if k.type=='TEX_IMAGE'),None)
 if not im:continue
 geo=n.new('ShaderNodeNewGeometry');mix=n.new('ShaderNodeMixShader');trans=n.new('ShaderNodeBsdfTransparent');em=n.new('ShaderNodeEmission')
 l(im.outputs[0],em.inputs[0]);l(geo.outputs['Backfacing'],mix.inputs[0]);l(em.outputs[0],mix.inputs[1]);l(trans.outputs[0],mix.inputs[2]);l(mix.outputs[0],next(k for k in n if k.type=='OUTPUT_MATERIAL').inputs[0])
arm=next(k for k in scene.objects if k.type=='ARMATURE')
cam=bpy.data.objects.new('Proof',bpy.data.cameras.new('Proof'));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type='ORTHO'
views=dict(face=(0,0,75,139,860,850),crown=(0,0,65,115,790,720),bust=(0,0,97,192,860,850),body=(0,0,207,369,980,730),all=(0,0,386,780,820,1380),game=(0,0,353,822,930,1150),hip=(0,0,331,260,900,570),boots=(0,0,688,334,1100,530),shoes=(100,-15,690,156,580,700),legs=(0,0,508,520,710,1090),hand=(156,-12,342,118,760,780),arm=(135,-5,294,226,680,940),head=(0,0,63,109,680,670),chest=(0,0,181,249,870,720))
arm.data.pose_position='REST'
print('actions',[(a.name,list(a.frame_range)) for a in bpy.data.actions])
for mode in args:
 params=mode.split(',')
 if params[0].startswith('@'):
  act=next(a for a in bpy.data.actions if params[0][1:] in a.name)
  arm.data.pose_position='POSE';arm.animation_data_create();arm.animation_data.action=act;arm.animation_data.action_slot=act.slots[0]
  scene.frame_set(int(params[1])-1+int(act.frame_range[0]));continue
 name=params[0];a=radians(float(params[1]));b=radians(float(params[2])) if len(params)>2 else 0
 x,y,z,scale,w,h=views[name] if name in views else list(map(float,params[3:9]))
 mul=float(os.getenv('MUL','1'));w=int(w*mul);h=int(h*mul)
 aim=world((x,y,z));distance=4;cam.data.type='ORTHO'
 if name=='game':distance=3.35;cam.data.type='PERSP';cam.data.lens=54
 cam.location=aim+Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*distance
 cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale*S
 scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=os.path.abspath('test/'+name+params[1]+('_'+params[2] if len(params)>2 else '')+('.'+str(scene.frame_current-int(act.frame_range[0])+1) if arm.data.pose_position=='POSE' else '')+'.png')
 bpy.ops.render.render(write_still=True)
