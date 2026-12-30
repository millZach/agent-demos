import os,sys,bpy
dst=os.path.abspath('work/viewport.png')
def snap():
    try:
        for a in bpy.context.window.screen.areas:
            if a.type=="VIEW_3D":
                sp=a.spaces.active
                print(sp.shading.type,sp.shading.light,sp.shading.color_type,sp.region_3d.view_distance)
                r=next(r for r in a.regions if r.type=="WINDOW")
                with bpy.context.temp_override(area=a,region=r):
                    scene=bpy.context.scene;scene.render.resolution_x=955;scene.render.resolution_y=648;scene.render.filepath=dst
                    bpy.ops.render.opengl(write_still=True,view_context=True)
                break
    finally:
        bpy.ops.wm.quit_blender()
def opened():
    bpy.app.timers.register(snap,first_interval=1.5)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/kite.blend'))
bpy.context.preferences.filepaths.temporary_directory=os.path.abspath('work/tmp')
bpy.context.preferences.edit.use_global_undo=False
bpy.app.timers.register(opened,first_interval=.5)
