import os,bpy,traceback
from subprocess import run
def prefs():
 bpy.context.preferences.filepaths.save_version=0
 bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('tmp')+'/'
prefs()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/heroine.blend'))
prefs()
print('TMPDIR',bpy.app.tempdir)
def capture():
 try:
  print('temporary',bpy.app.tempdir)
  w=bpy.context.window_manager.windows[0]
  ar=next(a for a in w.screen.areas if a.type=='VIEW_3D')
  r=next(r for r in ar.regions if r.type=='WINDOW')
  with bpy.context.temp_override(window=w,area=ar,region=r):
   sc=bpy.context.scene
   sc.render.resolution_x=900;sc.render.resolution_y=720
   sc.render.filepath=os.path.abspath('tests/opengl.png')
   bpy.ops.render.opengl(write_still=True,view_context=True)
  run(['magick','import','-display',os.environ['DISPLAY'],'-window','root',os.path.abspath('tests/layout.png')],timeout=8)
 except Exception:traceback.print_exc()
 prefs();bpy.ops.wm.quit_blender()
bpy.app.timers.register(capture,first_interval=7,persistent=True)
