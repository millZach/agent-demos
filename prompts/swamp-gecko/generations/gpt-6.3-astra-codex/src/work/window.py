import bpy,os,sys,traceback
from pathlib import Path
root=Path(__file__).resolve().parents[1]
folder='final' if 'final' in sys.argv else 'checks'
bpy.context.preferences.view.show_splash=False
bpy.ops.wm.open_mainfile(filepath=str(root/folder/'gecko.blend'),load_ui=True)
bpy.context.preferences.view.show_splash=False
bpy.context.preferences.filepaths.temporary_directory=str(root/'work/temp')+'/'
bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
bpy.context.preferences.edit.use_global_undo=False
import subprocess
def photo(path):
    subprocess.run(['magick','import','-window','root',str(root/'checks'/path)])
i=0
def photos():
    global i
    try:
        c=bpy.context
        win=c.window_manager.windows[0]
        area=next(a for a in win.screen.areas if a.type=='VIEW_3D')
        reg=next(r for r in area.regions if r.type=='WINDOW')
        with c.temp_override(window=win,area=area,region=reg):
            if i==0:
                print('Open on frame',c.scene.frame_current,c.view_layer.objects.active)
                photo('default.png')
                bpy.ops.screen.animation_play()
            elif i in (1,2):
                print('Play',i,'frame',c.scene.frame_current,win.screen.is_animation_playing)
                photo('playing%d.png'%i)
                if i==2:
                    if win.screen.is_animation_playing:bpy.ops.screen.animation_cancel(restore_frame=True)
                    area.spaces.active.overlay.show_overlays=True
                    bpy.ops.object.mode_set(mode='POSE')
            elif i==3:
                photo('controls.png')
                bpy.ops.wm.quit_blender()
                return None
        i+=1
        return .413 if i<3 else 1.1
    except Exception:
        traceback.print_exc()
        bpy.ops.wm.quit_blender()
        return None
bpy.app.timers.register(photos,first_interval=3,persistent=True)
