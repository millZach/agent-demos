import bpy,os,sys,traceback
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def shot():
    try:
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                with bpy.context.temp_override(area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
                    bpy.ops.screen.screenshot(filepath=base+'/work/viewport.png')
                    bpy.context.scene.render.resolution_x=1200
                    bpy.context.scene.render.resolution_y=860
                    bpy.context.scene.render.filepath=base+'/work/gl.png'
                    bpy.ops.render.opengl(write_still=True,view_context=True)
                break
    except Exception:
        traceback.print_exc()
    bpy.ops.wm.quit_blender()
    return None
print('Export options', [k.identifier for k in bpy.ops.export_scene.gltf.get_rna_type().properties if 'anim' in k.identifier or 'slide' in k.identifier])
bpy.ops.wm.open_mainfile(filepath=base+'/final/heroine.blend')
bpy.app.timers.register(shot,first_interval=4.5)
