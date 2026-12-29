from pathlib import Path
import bpy,sys,math,os
from mathutils import Vector
from math import sin,cos,radians,pi
base=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=str(base/'final/ogre.blend'))
scene=bpy.context.scene
if 'glb' in args:
 for obj in list(scene.objects):
  if obj.type in ('MESH','ARMATURE'):bpy.data.objects.remove(obj,do_unlink=True)
 bpy.ops.import_scene.gltf(filepath=str(base/'final/ogre.glb'))
arm=next(o for o in scene.objects if o.type=='ARMATURE')
cam=scene.camera
def gpu_select():
 prefs=bpy.context.preferences.addons['cycles'].preferences
 for api in ['OPTIX','CUDA']:
  try:
   prefs.compute_device_type=api
   prefs.refresh_devices()
   for d in prefs.devices:d.use=d.type==api
   if any(d.use for d in prefs.devices):
    scene.cycles.device='GPU';print('GPU',api);return
  except Exception as e:print('skip',api,e)
 scene.cycles.device='CPU'
gpu_select()
scene.render.engine='CYCLES';scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.use_persistent_data=True
scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
def snap(tag,yaw,el=0,frame=0,w=640,h=720,extent=2.90,focus=(0,0,1.37),samples=12):
 arm.data.pose_position='REST' if frame==0 else 'POSE'
 scene.frame_set(max(frame,1));bpy.context.view_layer.update()
 yaw,el=radians(yaw),radians(el);p=Vector(focus)
 cam.location=p+Vector((sin(yaw)*cos(el)*10,-cos(yaw)*cos(el)*10,10*sin(el)))
 cam.rotation_euler=(p-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=extent
 scene.render.resolution_x=w;scene.render.resolution_y=h
 scene.render.filepath=str(base/'work'/(tag+'.png'))
 scene.cycles.samples=samples
 bpy.ops.render.render(write_still=True)
for group in args:
 if group=='sheet':
  snap('render0',0);snap('render1',90,w=384);snap('render2',180);snap('render3',-90,w=384)
  snap('render4',-36,7);snap('render5',0,90,w=720,h=384,extent=2.77)
 elif group=='face':
  snap('head0',0,1,w=722,h=720,extent=.795,focus=(0,-.3,2.365),samples=24)
  snap('head1',48,3,w=760,h=720,extent=.89,focus=(0,-.29,2.365),samples=24)
 elif group=='steps':
  for i in range(1,33,4):snap('pose'+str(i),-44,4,frame=i,w=435,h=520,extent=3.05,focus=(0,0,1.36),samples=8)
 elif group=='hero':
  snap('hero',-24,3,frame=1,w=686,h=720,extent=3.05,samples=32)
 elif group=='check':
  for i in [1,9,17,25]:snap('gait'+str(i),86,1,frame=i,w=338,h=560,extent=3.01,samples=8)
