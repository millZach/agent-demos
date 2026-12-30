import bpy,os,traceback
path='/path/to/build'
bpy.ops.wm.open_mainfile(filepath=path+'/final/clock.blend')
def snap():
 try:
  win=bpy.context.window_manager.windows[0]
  area=next(a for a in win.screen.areas if a.type=='VIEW_3D')
  with bpy.context.temp_override(window=win,screen=win.screen,area=area):
   print('OPENED',bpy.context.scene.name,bpy.context.view_layer.objects.active.name)
   print('Image',[(im.name,im.size[:],bool(im.packed_file)) for im in bpy.data.images])
   bpy.ops.screen.screenshot(filepath=path+'/check/layout.png')
 except Exception as e:traceback.print_exc()
 finally:bpy.ops.wm.quit_blender()
bpy.app.timers.register(snap,first_interval=3)
