import bpy,os,traceback,subprocess
base='/path/to/pilot'
def protect():
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.edit.undo_steps=0
    bpy.context.preferences.filepaths.temporary_directory=base+'/work/'
def view():
    try:
        protect()
        a=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        r=next(r for r in a.regions if r.type=='WINDOW')
        with bpy.context.temp_override(area=a,region=r):
            bpy.context.scene.render.filepath=base+'/qa/vp.png'
            bpy.ops.render.opengl(write_still=True,view_context=True)
        print('VIEW OK',flush=True)
    except:traceback.print_exc()
    bpy.ops.wm.quit_blender()
    return None
def start():
    try:
        protect()
        bpy.ops.wm.open_mainfile(filepath=base+'/final/pilot.blend',load_ui=True)
        protect()
        bpy.app.timers.register(view,first_interval=2)
    except:traceback.print_exc();bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(start,first_interval=.7)
