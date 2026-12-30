import bpy,os,traceback,sys
from pathlib import Path
home=Path('/path/to/build')
os.chdir(home)
bpy.context.preferences.edit.use_global_undo=False
bpy.context.preferences.filepaths.temporary_directory=str(home/"work/tmp")
def take():
 try:
  print('Loaded',bpy.context.screen.name,bpy.context.scene.frame_end,bpy.context.scene.frame_current)
  for a in bpy.context.screen.areas:
   if a.type=='VIEW_3D':print('Viewport',a.width,a.height,a.spaces.active.region_3d.view_distance)
  import subprocess
  if os.path.exists("/usr/bin/import"):subprocess.run(["/usr/bin/import","-window","root",str(home/"checks/ui.png")],timeout=10)
  a=next(a for a in bpy.context.screen.areas if a.type=="VIEW_3D")
  with bpy.context.temp_override(area=a,region=next(r for r in a.regions if r.type=="WINDOW")):
   bpy.context.scene.render.resolution_x=864; bpy.context.scene.render.resolution_y=622; bpy.context.scene.render.filepath=str(home/"checks/viewport.png")
   bpy.ops.render.opengl(write_still=True,view_context=True)
  bpy.ops.screen.screenshot(filepath=str(home/'checks/editor.png'))
 except:traceback.print_exc()
 finally:bpy.ops.wm.quit_blender()
def start():
 try:
  bpy.ops.wm.open_mainfile(filepath=str(home/'final/woman.blend'),load_ui=True)
  bpy.app.timers.register(take,first_interval=4.2)
 except:
  traceback.print_exc();bpy.ops.wm.quit_blender()
bpy.app.timers.register(start,first_interval=.8)

