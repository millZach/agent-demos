import bpy,sys,os,traceback,subprocess
from bpy_extras.view3d_utils import location_3d_to_region_2d
os.chdir('/path/to/build')
src='final/' if 'deliver' in sys.argv else 'checks/'
path=os.path.abspath(src+'lamp.blend')
bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('checks')
def capture(tag):
    window=bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=window):
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        rv=area.spaces.active.region_3d
        print('window',window.workspace.name,window.screen.name,'view',region.width,region.height,'frame',bpy.context.scene.frame_current)
        print('projected',*[tuple(location_3d_to_region_2d(region,rv,(0,0,z))) for z in [0,1.82]])
        subprocess.run(['/usr/bin/magick','import','-display',os.environ['DISPLAY'],'-window','root',os.path.abspath('checks/'+tag+'.png')],timeout=8)
def hands_check():
    try:
        capture('fingers')
        bpy.context.scene.frame_set(40)
        bpy.app.timers.register(done,first_interval=1.8)
    except Exception:traceback.print_exc();bpy.ops.wm.quit_blender()
    return None
def done():
    try:capture('pointing')
    except Exception:traceback.print_exc()
    bpy.ops.wm.quit_blender()
    return None
def switch():
    try:
        rig=bpy.context.active_object
        rig.animation_data.action=bpy.data.actions['Hands']
        bpy.context.scene.frame_end=72
        bpy.context.scene.frame_set(20)
        bpy.app.timers.register(hands_check,first_interval=1.7)
    except Exception:traceback.print_exc();bpy.ops.wm.quit_blender()
    return None
def stop():
    try:
        capture('playing')
        bpy.ops.screen.animation_cancel(restore_frame=True)
        bpy.app.timers.register(switch,first_interval=.45)
    except Exception:traceback.print_exc();bpy.ops.wm.quit_blender()
    return None
def screenshot():
    try:
        capture('working')
        bpy.ops.screen.animation_play()
        bpy.app.timers.register(stop,first_interval=1.36)
    except Exception:traceback.print_exc();bpy.ops.wm.quit_blender()
    return None
def begin():
    try:
        bpy.ops.wm.open_mainfile(filepath=path)
        bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('checks')
        bpy.app.timers.register(screenshot,first_interval=8)
    except Exception:
        traceback.print_exc();bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(begin,first_interval=.55)
