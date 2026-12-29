import os,bpy,traceback
os.chdir('/path/to/pilot')
def snap():
 try:
  s=bpy.context.scene
  area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
  r=next(r for r in area.regions if r.type=='WINDOW')
  print('Viewport',area.width,area.height)
  print('Active texture',bpy.data.materials[0].node_tree.nodes.active)
  print('Packed',[(i.name,bool(i.packed_file)) for i in bpy.data.images])
  print('Frames',s.frame_start,s.frame_end,s.frame_current)
  with bpy.context.temp_override(area=area,region=r):
   s.render.resolution_x=r.width;s.render.resolution_y=r.height;s.render.resolution_percentage=100
   s.render.filepath='/path/to/pilot/checks/viewport.png'
   bpy.ops.render.opengl(write_still=True,view_context=True)
 except Exception:traceback.print_exc()
 finally:bpy.ops.wm.quit_blender()
def load():
 bpy.ops.wm.open_mainfile(filepath='/path/to/pilot/final/pilot.blend',load_ui=True,use_scripts=False)
 bpy.app.timers.register(snap,first_interval=.9)
bpy.app.timers.register(load,first_interval=.1)
