import bpy,os,traceback
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def shot():
 try:
  window=bpy.context.window_manager.windows[0]
  print('window',window.scene.name,[(a.type,a.width,a.height) for a in window.screen.areas],flush=True)
  ar=next(a for a in window.screen.areas if a.type=='VIEW_3D')
  rg=next(r for r in ar.regions if r.type=='WINDOW')
  with bpy.context.temp_override(window=window,area=ar,region=rg):
   scene=window.scene
   scene.render.resolution_x=1100
   scene.render.resolution_y=737
   scene.render.film_transparent=False
   scene.render.filepath=os.path.abspath('check/view.png')
   bpy.ops.render.opengl(view_context=True,write_still=True)
 except Exception:traceback.print_exc()
 finally:
  bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('work')+'/'
  bpy.ops.wm.quit_blender()
def start():
 bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('work')+'/'
 try:
  bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/bog.blend'))
  bpy.app.timers.register(shot,first_interval=4.0)
 except Exception:
  traceback.print_exc()
  bpy.ops.wm.quit_blender()
bpy.app.timers.register(start,first_interval=.5)
