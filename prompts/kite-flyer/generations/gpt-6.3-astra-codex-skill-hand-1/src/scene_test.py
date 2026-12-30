import bpy,os,sys
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[-1]))
scene=bpy.context.scene;arm=next(o for o in scene.objects if o.type=='ARMATURE')
print('frame',scene.frame_start,scene.frame_end,scene.frame_current,'active',arm.animation_data.action.name)
print('actions',[(a.name,a.frame_range[:]) for a in bpy.data.actions])
print('packed',[(i.name,i.size[:],bool(i.packed_file)) for i in bpy.data.images])
print('bind',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in scene.objects if o.type=='MESH'))
scene.render.filepath=os.path.abspath('test/native.png')
bpy.ops.render.render(write_still=True)
