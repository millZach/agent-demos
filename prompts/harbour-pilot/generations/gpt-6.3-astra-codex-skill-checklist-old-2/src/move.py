rig.data.pose_position='POSE'
def sequence(samples,label,angle,wide,elev=0):
    copies=[]
    for idx,frame in enumerate(samples):
        scene.frame_set(frame-1 if 'reimport' in args else frame)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        for ob in objs:
            src=ob.evaluated_get(dg)
            me=bpy.data.meshes.new_from_object(src,depsgraph=dg,preserve_all_data_layers=True)
            cp=bpy.data.objects.new('Check',me)
            bpy.context.collection.objects.link(cp)
            cp.matrix_world=ob.matrix_world
            cp.rotation_euler.z-=radians(angle)
            cp.location.x+=(idx-.5*(len(samples)-1))*wide*SCALE
            copies.append(cp)
    for ob in objs:ob.hide_render=True
    still(label,0,(0,563,418),847,int(len(samples)*wide*.86),728,elevation=elev,samples=4)
    for o in copies:
        me=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(me)
    for ob in objs:ob.hide_render=False
sequence([1,5,9,13,17,21],'side',90,484)
sequence([1,5,9,13,17,25],'walk',0,325)
sequence([1,6,10,14,20,25],'back',153,343,9)
