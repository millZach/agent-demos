import bpy,os,traceback
base='/path/to/pilot'
def view():
    try:
        bpy.ops.screen.screenshot(filepath=base+'/qa/opening.png')
        print('VIEW OK',flush=True)
    except:traceback.print_exc()
    bpy.ops.wm.quit_blender()
    return None
def start():
    try:
        bpy.ops.wm.open_mainfile(filepath=base+'/final/pilot.blend',load_ui=True)
        bpy.app.timers.register(view,first_interval=3)
    except:traceback.print_exc();bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(start,first_interval=1)
