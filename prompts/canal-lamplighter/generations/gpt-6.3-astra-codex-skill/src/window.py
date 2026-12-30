import bpy,os,subprocess
bpy.ops.wm.open_mainfile(filepath=os.path.abspath("final/lamp.blend"))
def shot():
 try:
  print('Temporary path',bpy.app.tempdir)
  bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('check')+'/'
  bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
  w=bpy.context.window_manager.windows[0];a=next(a for a in w.screen.areas if a.type=='VIEW_3D');r=next(r for r in a.regions if r.type=='WINDOW')
  print(w,a,r)
  with bpy.context.temp_override(window=w,area=a,region=r):
   sc=bpy.context.scene;sc.render.filepath=os.path.abspath('check/glwindow.png')
   sc.render.resolution_x=1092;sc.render.resolution_y=760
   bpy.ops.render.opengl(write_still=True,view_context=True)
  if os.path.exists('/usr/bin/import'):subprocess.run(['import','-window','root',os.path.abspath('check/viewport.png')],timeout=10)
 finally:bpy.ops.wm.quit_blender()
bpy.app.timers.register(shot,first_interval=3.2)
