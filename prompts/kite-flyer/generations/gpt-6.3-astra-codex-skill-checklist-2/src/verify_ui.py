import bpy,os,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
def shot(name):
 assert os.environ['DISPLAY'].startswith(':') and int(os.environ['DISPLAY'][1:].split('.')[0])>=99
 print('Scene',bpy.context.scene.frame_current,'animation',bpy.context.screen.is_animation_playing)
 subprocess.run(['import','-window','root',str(root/'check'/(name+'.png'))],timeout=8,check=True)
def point():
 try:
  shot('handPlayback')
 finally:
  bpy.ops.wm.quit_blender()
def fist():
 shot('handStart')
 bpy.ops.screen.animation_play()
 bpy.app.timers.register(point,first_interval=.81)
def stop():
 try:
  shot('playback')
  bpy.ops.screen.animation_cancel(restore_frame=True)
  ac=bpy.data.actions['Hands'];ob=bpy.context.view_layer.objects.active
  ob.animation_data.action=ac;ob.animation_data.action_slot=ac.slots[0]
  bpy.context.scene.frame_end=66
  bpy.context.scene.frame_set(18)
  bpy.app.timers.register(fist,first_interval=.45)
 except:
  bpy.ops.wm.quit_blender()
  raise
def play():
 try:
  shot('workspace')
  bpy.ops.screen.animation_play()
  bpy.app.timers.register(stop,first_interval=.53)
 except:
  bpy.ops.wm.quit_blender()
  raise
def load():
 bpy.ops.wm.open_mainfile(filepath=str(root/'final'/'kite.blend'),load_ui=True,use_scripts=False)
 bpy.app.timers.register(play,first_interval=3.1)
bpy.app.timers.register(load,first_interval=.6)
