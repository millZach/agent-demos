import os,bpy,sys,subprocess
def capture(name):
    subprocess.run(['magick','import','-window','root','checks/'+name+'root.png'],timeout=10)
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    with bpy.context.temp_override(area=area,region=region):
        sc=bpy.context.scene;sc.render.filepath=os.path.abspath('checks/'+name+'view.png')
        sc.render.resolution_x=892;sc.render.resolution_y=637;sc.render.resolution_percentage=100
        bpy.ops.render.opengl(write_still=True,view_context=True)
os.chdir('/path/to/pilot')
folder=sys.argv[-1]
def screen():
    try:
        capture('screen')
        print('View',bpy.context.scene.frame_current)
        bpy.context.scene.frame_set(9)
        bpy.ops.screen.animation_play()
        bpy.app.timers.register(done,first_interval=.48)
    except:
        import traceback;traceback.print_exc()
        bpy.ops.wm.quit_blender()
def done():
    print('Playing',bpy.context.screen.is_animation_playing,bpy.context.scene.frame_current)
    bpy.ops.screen.animation_cancel(restore_frame=False)
    capture('play')
    bpy.ops.wm.quit_blender()
def start():
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(folder+'/pilot.blend'))
    bpy.app.timers.register(screen,first_interval=1.75)
bpy.app.timers.register(start,first_interval=.51)

