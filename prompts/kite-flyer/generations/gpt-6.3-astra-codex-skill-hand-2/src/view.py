import subprocess
import bpy,os,sys,traceback
os.chdir('/path/to/kite')
base='/path/to/kite/'
def shoot():
 try:
  print('screen',bpy.context.screen.name,'area',[(a.type,a.width,a.height) for a in bpy.context.screen.areas])
  print('packed',[(im.name,bool(im.packed_file),im.filepath,list(im.size)) for im in bpy.data.images])
  print('timeline',bpy.context.scene.frame_start,bpy.context.scene.frame_end)
  print('actions',[(a.name,a.frame_range[:]) for a in bpy.data.actions])
  win=bpy.context.window_manager.windows[0]
  with bpy.context.temp_override(window=win,screen=win.screen):
   subprocess.run(['import','-window','root',base+'check/editor.png'],check=True)
   bpy.context.preferences.filepaths.temporary_directory=base+'check/'
 except Exception:
  traceback.print_exc()
 bpy.ops.wm.quit_blender()
 return None
def load():
 bpy.ops.wm.open_mainfile(filepath=base+'final/kite.blend')
 bpy.app.timers.register(shoot,first_interval=3.5,persistent=True)
bpy.app.timers.register(load,first_interval=.3)
