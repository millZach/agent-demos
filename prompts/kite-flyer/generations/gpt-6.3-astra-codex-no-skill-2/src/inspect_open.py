import bpy,os,subprocess
root='/path/to/kite/'
def inspect():
 try:
  subprocess.run(['magick','import','-window','root',root+'review/open.png'],timeout=10)
 except Exception as e:
  print('screenshot',e)
 bpy.context.preferences.filepaths.temporary_directory=root+'review/'
 bpy.ops.wm.quit_blender()
def start(dummy):
 bpy.app.timers.register(inspect, first_interval=3)
bpy.app.handlers.load_post.append(bpy.app.handlers.persistent(start))
bpy.ops.wm.open_mainfile(filepath=root+'final/kite.blend')
