import bpy,os,numpy as np,traceback
base='/path/to/ogre'
bpy.ops.wm.open_mainfile(filepath=base+'/final/ogre.blend')
scene=bpy.context.scene
bpy.context.preferences.filepaths.temporary_directory=base+'/tmp/'
rig=next(ob for ob in scene.objects if ob.type=='ARMATURE')
mesh=next(ob for ob in scene.objects if ob.type=='MESH')
print('Timeline',scene.frame_start,scene.frame_end,'fps',scene.render.fps,'action',rig.animation_data.action.name,'frames',list(rig.animation_data.action.frame_range))
imgs=[im for im in bpy.data.images if im.source=='FILE' and im.users]
for im in imgs:
    print('Packed',im.name,im.filepath,im.packed_file.size if im.packed_file else False,im.size[:])
    assert im.packed_file and im.size[0]>0
print('Mesh',len(mesh.data.vertices),len(mesh.data.loop_triangles),'joints',len(rig.data.bones))
print('Missing weights',len([v for v in mesh.data.vertices if not v.groups]),'max',max(len(v.groups) for v in mesh.data.vertices))
print('Mesh validation changed:',mesh.data.validate(verbose=False))
def points(f):
    scene.frame_set(f)
    ob=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    temp=ob.to_mesh()
    p=np.empty(3*len(temp.vertices),'f');temp.vertices.foreach_get('co',p);ob.to_mesh_clear()
    return p
p=points(1);print('movement',max(abs(points(10)-p)),'loop',max(abs(points(37)-p)))
scene.frame_set(1)
def capture():
    try:
        win=bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=win):
            area=next(a for a in win.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            with bpy.context.temp_override(window=win,area=area,region=region):
                scene.render.resolution_x=1160
                scene.render.resolution_y=780
                scene.render.filepath=base+'/checks/workbench.png'
                bpy.ops.render.opengl(write_still=True,view_context=True)
            bpy.ops.screen.screenshot(filepath=base+'/checks/open.png')
    except Exception:traceback.print_exc()
    bpy.ops.wm.quit_blender()
if not bpy.app.background:bpy.app.timers.register(capture,first_interval=6.6)
