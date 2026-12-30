import bpy,os,sys,traceback
basedir=os.getcwd()
file=os.path.abspath(sys.argv[-1])
def finish():
 bpy.ops.wm.quit_blender()
def capture():
 try:
  win=bpy.context.window_manager.windows[0]
  with bpy.context.temp_override(window=win):
   print(win.screen.name,[(ar.type,ar.width,ar.height)for ar in win.screen.areas])
   import subprocess
   bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=3)
   subprocess.run(['magick','import','-window','root',os.path.join(basedir,'test/window.png')],timeout=5)
 except:traceback.print_exc()
 return finish()
def startup():
 try:
  bpy.ops.wm.open_mainfile(filepath=file)
  bpy.app.timers.register(capture,first_interval=3.8)
 except:traceback.print_exc();return finish()
bpy.app.timers.register(startup,first_interval=1.0)
