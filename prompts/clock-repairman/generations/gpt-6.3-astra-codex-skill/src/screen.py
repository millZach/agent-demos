import bpy,sys,os,traceback
os.chdir('/path/to/build')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/clock.blend'))
def capture():
 try:
  bpy.ops.screen.screenshot(filepath=os.path.abspath("check/workspace.png"))
  import subprocess
  subprocess.run(['magick','import','-window','root','check/x11.png'])
  sc=bpy.context.scene;sc.render.filepath=os.path.abspath('check/viewport.png')
  area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
  region=next(r for r in area.regions if r.type=='WINDOW')
  with bpy.context.temp_override(area=area,region=region):
   bpy.ops.render.opengl(write_still=True,view_context=True)
  print("WORKSPACE CAPTURED",flush=True)
  arm=bpy.context.view_layer.objects.active
  print('SAVED',arm.name,arm.type,arm.animation_data.action.name,sc.frame_start,sc.frame_end,sc.render.fps,len(arm.data.bones))
  assert arm.type=='ARMATURE' and arm.animation_data.action.name=='Walk' and sc.frame_end==24 and sc.render.fps==24
  print('ACTIONS',[(a.name,list(a.frame_range),a.use_cyclic) for a in bpy.data.actions])
  print('TRIANGLES',sum(len(m.data.loop_triangles) for m in sc.objects if m.type=='MESH'))
  print('IMAGES',[(i.name,tuple(i.size),bool(i.packed_file)) for i in bpy.data.images])
  assert any(i.packed_file and tuple(i.size)==(2048,2048) for i in bpy.data.images)
  assert set(a.name for a in bpy.data.actions)=={'Walk','Hands'}
  sc.render.resolution_percentage=65
  sc.render.filepath=os.path.abspath("check/portrait.png")
  bpy.ops.render.render(write_still=True)
  arm.animation_data.action=bpy.data.actions['Hands'];arm.animation_data.action_slot=arm.animation_data.action.slots[0];sc.frame_end=67
  for f in [1,19,37,55]:
   sc.frame_set(f);bpy.context.view_layer.update()
   print('HANDS',f,tuple(map(lambda k: round(k,4),arm.pose.bones['Index3.L'].tail)))
  sc.frame_set(37)
  sc.render.filepath=os.path.abspath("check/point.png");bpy.ops.render.render(write_still=True)
  print("FILE TEST PASSED",flush=True)
 except Exception:traceback.print_exc()
 bpy.ops.wm.quit_blender()
bpy.app.timers.register(capture,first_interval=5.2)
