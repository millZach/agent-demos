import bpy, os,sys,traceback,subprocess
base=os.path.dirname(os.path.realpath(__file__))
bpy.ops.wm.open_mainfile(filepath=base+'/final/kite.blend')
bpy.context.preferences.filepaths.temporary_directory=base+'/work/tmp/'
print('Temp path',bpy.app.tempdir)
def check():
 try:
  subprocess.run(['/usr/bin/import','-window','root',base+'/checks/view.png'],timeout=10,check=True)
  area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
  region=next(r for r in area.regions if r.type=='WINDOW')
  sc=bpy.context.scene;sc.render.resolution_x=620;sc.render.resolution_y=778
  sc.render.filepath=base+'/checks/gl.png'
  with bpy.context.temp_override(area=area,region=region):
   bpy.ops.render.opengl(write_still=True,view_context=True)
  print('Saved Blender window',flush=True)
 except Exception:
  traceback.print_exc()
 finally:bpy.ops.wm.quit_blender()
 return None
bpy.app.timers.register(check,first_interval=7.)
