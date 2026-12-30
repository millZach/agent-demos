import subprocess
import bpy,os,traceback
os.chdir('/path/to/build')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/bog.blend'))
def check():
 try:
  scene=bpy.context.scene;rig=bpy.data.objects['Reedmaw Rig']
  print('scene objects',[(o.name,o.type) for o in scene.objects],flush=True)
  print('armature',rig.name,len(rig.pose.bones),rig.animation_data.action.name,scene.frame_start,scene.frame_end,scene.render.fps,flush=True)
  print('packed',[(im.name, bool(im.packed_file)) for im in bpy.data.images])
  print('actions',[(a.name,a.frame_range[:],len(a.pose_markers)) for a in bpy.data.actions])
  for area in bpy.context.screen.areas:print(area.type,area.width,area.height,area.ui_type)
  subprocess.run(['import','-window','root','look/window.png'],timeout=10)
  action=bpy.data.actions['Attack']
  rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
  scene.frame_end=84;scene.frame_set(24)
  bpy.context.view_layer.update()
  bpy.app.timers.register(attack,first_interval=1.6)
 except:
  traceback.print_exc()
  bpy.ops.wm.quit_blender()
def attack():
 try:subprocess.run(['import','-window','root','look/windowattack.png'],timeout=10)
 finally:bpy.ops.wm.quit_blender()
bpy.app.timers.register(check,first_interval=2.5)
