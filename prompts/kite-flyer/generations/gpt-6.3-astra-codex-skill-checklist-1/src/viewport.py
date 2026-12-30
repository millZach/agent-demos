import sys,bpy
r='/path/to/kite/'
def finish():
 try:
  print('screen',bpy.context.window.screen.name)
  from PIL import ImageGrab
  import os
  ImageGrab.grab(xdisplay=os.environ['DISPLAY']).save(r+'views/grab.png')
  bpy.ops.screen.screenshot(filepath=r+'views/blender.png')
 finally:
  bpy.ops.wm.quit_blender()
def go():
 bpy.ops.wm.open_mainfile(filepath=r+sys.argv[sys.argv.index('--')+1])
 bpy.context.preferences.filepaths.temporary_directory=r+"work/tmp/"
 bpy.context.preferences.edit.use_global_undo=False
 bpy.app.timers.register(finish,first_interval=3)
bpy.app.timers.register(go,first_interval=.1)
