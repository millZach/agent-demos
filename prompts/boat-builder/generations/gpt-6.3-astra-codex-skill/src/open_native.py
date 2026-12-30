import os,bpy,subprocess
base=os.path.dirname(os.path.abspath(__file__))
def capture(path):
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=3)
    subprocess.run(['magick','import','-silent','-window','root',base+'/checks/'+path+'.png'],timeout=10)
def show_playback():
    try:
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        print("Native viewport",area.width,area.height,area.spaces.active.shading.color_type)
        capture('layout')
        sc=bpy.context.scene
        arm=next(o for o in sc.objects if o.type=='ARMATURE')
        act=bpy.data.actions['Hands']
        arm.animation_data.action=act
        arm.animation_data.action_slot=act.slots[0]
        sc.frame_end=73
        sc.frame_set(41)
        bpy.app.timers.register(finish,first_interval=1.25)
    except Exception:
        import traceback;traceback.print_exc()
        bpy.ops.wm.quit_blender()
def finish():
    try:capture('layout2')
    finally:bpy.ops.wm.quit_blender()
bpy.ops.wm.open_mainfile(filepath=base+'/final/woman.blend')
bpy.app.timers.register(show_playback,first_interval=4.5,persistent=True)
