import os,bpy,subprocess,traceback,sys
os.chdir('/path/to/kite')
samples={'Walk':[], 'Hands':[]}
def capture(n):
 subprocess.run(['import','-window','root',os.path.abspath('work/'+n+'.png')],timeout=5,check=True)
def safe(fn):
 def wrapped(*a):
  try: return fn(*a)
  except Exception:
   traceback.print_exc()
   bpy.ops.wm.quit_blender()
 return wrapped
def log(scene,*args):
 a=scene.objects['Kite'].animation_data.action
 if a and a.name in samples:samples[a.name].append(scene.frame_current)
@safe
def finish():
 if bpy.context.screen.is_animation_playing:bpy.ops.screen.animation_cancel(restore_frame=False)
 for cl,nums in samples.items():print('PLAYED',cl,len(set(nums)),min(nums),max(nums),sum(1 for a,b in zip(nums,nums[1:]) if b<a),flush=True)
 bpy.context.scene.frame_set(37)
 bpy.app.timers.register(point,first_interval=.45)
@safe
def point():
 capture('handsBlender')
 bpy.ops.wm.quit_blender()
@safe
def change():
 if bpy.context.screen.is_animation_playing:bpy.ops.screen.animation_cancel(restore_frame=False)
 s=bpy.context.scene
 anim=s.objects['Kite'].animation_data
 anim.action=bpy.data.actions['Hands'];anim.action_slot=anim.action.slots[0];s.frame_end=67;s.frame_set(1)
 bpy.ops.screen.animation_play(sync=False)
 bpy.app.timers.register(finish,first_interval=4.5)
@safe
def start():
 capture('walkBlender')
 bpy.app.handlers.frame_change_post.append(log)
 bpy.ops.screen.animation_play(sync=False)
 bpy.app.timers.register(change,first_interval=2.65)
@safe
def load():
 bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/kite.blend'))
 bpy.app.timers.register(start,first_interval=2.)
bpy.app.timers.register(load,first_interval=1.)
