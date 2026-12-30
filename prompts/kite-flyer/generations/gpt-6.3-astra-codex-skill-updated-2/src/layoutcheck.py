import os,bpy
os.chdir('/path/to/kite')
def done():
 try:
  print('LOADED',bpy.context.scene.name,bpy.context.scene.frame_current, len(bpy.context.scene.objects))
  import subprocess
  subprocess.run(['import','-window','root',os.path.abspath('work/layout2.png')],timeout=8)
 except Exception as e:print(str(e))
 finally:bpy.ops.wm.quit_blender()
def load():
 bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/kite.blend'))
 bpy.app.timers.register(done,first_interval=3.)
bpy.app.timers.register(load,first_interval=1.)
