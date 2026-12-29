import bpy,os,sys,traceback
from bpy.app.handlers import persistent
os.chdir(os.path.dirname(os.path.abspath(__file__)))
target='final/heroine' if 'final' in sys.argv else 'tests/fixture'
def capture():
 try:
  w=bpy.context.window_manager.windows[0]
  area=next(a for a in w.screen.areas if a.type=='VIEW_3D')
  region=next(r for r in area.regions if r.type=='WINDOW')
  space=area.spaces.active
  print('Viewport',space.shading.type,region.width,region.height,bpy.app.tempdir)
  with bpy.context.temp_override(window=w,screen=w.screen,area=area,region=region):
   sc=bpy.context.scene
   sc.render.resolution_x=region.width;sc.render.resolution_y=region.height
   sc.render.filepath=os.path.abspath('tests/opengl.png')
   bpy.ops.render.opengl(write_still=True,view_context=True)
   bpy.ops.screen.screenshot(filepath=os.path.abspath('tests/workbench.png'))
 except BaseException:traceback.print_exc()
 finally:
  bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('tests')+'/'
  bpy.ops.wm.quit_blender()
@persistent
def opened(dummy):
 bpy.app.timers.register(capture,first_interval=12)
def begin():
 bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('tests')+'/'
 bpy.app.handlers.load_post.append(opened)
 bpy.ops.wm.open_mainfile(filepath=os.path.abspath(target+'.blend'))
bpy.app.timers.register(begin,first_interval=.45)
