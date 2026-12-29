import bpy,os,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
def temp():
    bpy.context.preferences.filepaths.temporary_directory=str(here/'work/tmp')+'/'
    bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.use_preferences_save=False
    print(bpy.app.tempdir,flush=True)
def shot():
    try:
        temp()
        win=bpy.context.window_manager.windows[0]
        area=next(a for a in win.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        subprocess.run(['magick','import','-window','root',str(here/'work/desktop.png')],timeout=8)
        with bpy.context.temp_override(window=win,screen=win.screen,area=area,region=region):
            print('space',area.spaces.active.shading.type,area.spaces.active.shading.color_type,area.spaces.active.region_3d.view_distance,flush=True)
            scene=bpy.context.scene
            scene.render.filepath=str(here/'work/windowview.png')
            scene.render.resolution_x=1024;scene.render.resolution_y=640
            bpy.ops.render.opengl(write_still=True,view_context=True)
    finally:
        temp()
        bpy.ops.wm.quit_blender()
def load():
    temp()
    bpy.ops.wm.open_mainfile(filepath=str(here/'final/pilot.blend'),load_ui=True)
    temp()
    bpy.app.timers.register(shot,first_interval=3.5)
temp()
bpy.app.timers.register(load,first_interval=1.15)
