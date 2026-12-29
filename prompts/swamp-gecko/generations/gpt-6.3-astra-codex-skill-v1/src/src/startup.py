import bpy,os,sys,traceback,subprocess
root='/path/to/gecko/'
def go():
 try:
  bpy.ops.wm.open_mainfile(filepath=root+'final/gecko.blend',load_ui=True)
  bpy.app.timers.register(show,first_interval=3.8,persistent=True)
 except Exception:
  traceback.print_exc()
  bpy.ops.wm.quit_blender()
def show():
 try:
  window=bpy.context.window_manager.windows[0]
  area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
  with bpy.context.temp_override(window=window,area=area):
   subprocess.run(['import','-window','root',root+'views/start.png'],timeout=10)
   bpy.ops.screen.animation_play()
  bpy.app.timers.register(quit,first_interval=2.43)
 except Exception:
  traceback.print_exc()
  bpy.ops.wm.quit_blender()
def quit():
 try:
  window=bpy.context.window_manager.windows[0]
  area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
  with bpy.context.temp_override(window=window,area=area):
   print('Timeline running',bpy.context.screen.is_animation_playing,bpy.context.scene.frame_current)
   subprocess.run(['import','-window','root',root+'views/playing.png'],timeout=10)
   bpy.ops.screen.animation_cancel()
 except Exception:
  traceback.print_exc()
 bpy.ops.wm.quit_blender()
bpy.app.timers.register(go,first_interval=.48,persistent=True)
