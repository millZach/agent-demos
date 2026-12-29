import bpy,sys,os
os.chdir('/path/to/pilot')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[-1]+'/pilot.blend'))
sc=bpy.context.scene
sc.render.filepath=os.path.abspath('checks/studio.png')
bpy.ops.render.render(write_still=True)

