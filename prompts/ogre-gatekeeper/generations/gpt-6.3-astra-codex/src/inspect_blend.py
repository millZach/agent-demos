import bpy,sys,traceback,subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
from bpy.app.handlers import persistent
sequence=0
def display():
 global sequence
 try:
  area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
  region=next(r for r in area.regions if r.type=='WINDOW')
  scene=bpy.context.scene
  with bpy.context.temp_override(area=area,region=region):
   if sequence==0:
    print('Range',scene.frame_start,scene.frame_end,'packed',[(i.name,i.source,bool(i.packed_file)) for i in bpy.data.images])
    print('objects',[(o.name,o.type) for o in scene.objects])
    print('armature',bpy.context.view_layer.objects.active.name, bpy.data.objects['Gatekeeper'].animation_data.action.name)
    print('view mode',area.spaces.active.shading.type,area.spaces.active.shading.color_type)
    subprocess.run(['import','-window','root',str(base/'work/open.png')],timeout=10)
    bpy.ops.screen.animation_play()
   if sequence==1:
    print('Playback sample',scene.frame_current, bpy.context.screen.is_animation_playing)
    subprocess.run(['import','-window','root',str(base/'work/play.png')],timeout=10)
    bpy.ops.screen.animation_cancel(restore_frame=True)
    area.spaces.active.overlay.show_overlays=True
    bpy.ops.object.mode_set(mode='POSE')
   if sequence==2:
    subprocess.run(['import','-window','root',str(base/'work/bones.png')],timeout=10)
    bpy.ops.wm.quit_blender();return None
   sequence+=1
   return .91
 except Exception:
  traceback.print_exc();bpy.ops.wm.quit_blender();return None
@persistent
def launch(*args):
 bpy.app.timers.register(display,first_interval=3.2)
bpy.app.handlers.load_post.append(launch)
try:bpy.ops.wm.open_mainfile(filepath=str(base/'final/ogre.blend'))
except Exception:traceback.print_exc();bpy.ops.wm.quit_blender()
