import bpy,os,traceback,subprocess
path='/path/to/build'
bpy.context.preferences.filepaths.temporary_directory=path+'/check/'
bpy.context.preferences.edit.use_global_undo=False
bpy.ops.wm.open_mainfile(filepath=path+'/final/clock.blend')
def snap():
 try:
  win=bpy.context.window_manager.windows[0]
  area=next(a for a in win.screen.areas if a.type=='VIEW_3D')
  reg=next(r for r in area.regions if r.type=='WINDOW')
  with bpy.context.temp_override(window=win,screen=win.screen,area=area,region=reg):
   print('OPENED',bpy.context.scene.name,bpy.context.view_layer.objects.active.name)
   print('Frame',area.spaces.active.region_3d.view_distance)
   print('Image',[(im.name,im.size[:],bool(im.packed_file)) for im in bpy.data.images])
   print('tmp',bpy.app.tempdir)
   print('Screen',os.environ['DISPLAY'])
   subprocess.run(['import','-window','root',path+'/check/desk.png'],timeout=12)
   bpy.context.scene.render.resolution_x=area.width
   bpy.context.scene.render.resolution_y=area.height
   bpy.context.scene.render.filepath=path+'/check/vp.png'
   bpy.ops.render.opengl(write_still=True,view_context=True)
 except Exception as e:traceback.print_exc()
 finally:bpy.ops.wm.quit_blender()
bpy.app.timers.register(snap,first_interval=5)
