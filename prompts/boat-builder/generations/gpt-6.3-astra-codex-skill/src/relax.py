# Open neutral with light curvature. Keep the performance keys in the measured kit coordinate frames.
def neutral_fingers():
    original_pose=hands.pose
    offsets={}
    for s,side in (('L',1),('R',-1)):
        original_pose(arm,s,'relaxed',.135)
        for finger,degrees in [('Thumb',-9.6),('Index',-14),('Middle',-10.5),('Ring',-7.5),('Little',1.)]:
            b=arm.pose.bones[finger+'1.'+s]
            m=arm.pose.bones['Middle1.'+s].bone.matrix_local.to_3x3()
            ax=b.bone.matrix_local.to_3x3().inverted()@m.col[2]
            b.rotation_quaternion=Quaternion(ax,math.radians(degrees*side))@b.rotation_quaternion
            for j in range(1,4):
                n=finger+str(j)+'.'+s
                offsets[n]=arm.pose.bones[n].rotation_quaternion.copy()
    bpy.context.view_layer.update()
    curves={n:arm.pose.bones[n].matrix.copy() for n in offsets}
    for s in 'LR':
        ob=bpy.data.objects['Hand and forearm.'+s]
        ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        P=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',P)
        ev.to_mesh_clear()
        ob.data.vertices.foreach_set('co',P)
    for n in offsets:arm.pose.bones[n].rotation_quaternion=Quaternion()
    bpy.ops.object.mode_set(mode='EDIT')
    for n,mat in curves.items():arm.data.edit_bones[n].matrix=mat
    bpy.ops.object.mode_set(mode='OBJECT')
    def pose_adjusted(armature,side,name,amount=1.,frame=None,finger_bone='{finger}{n}.{side}'):
        original_pose(armature,side,name,amount,None,finger_bone)
        for n,o in offsets.items():
            if n[-1]!=side:continue
            p=armature.pose.bones[n];p.rotation_quaternion=o.inverted()@p.rotation_quaternion
            if frame is not None:p.keyframe_insert('rotation_quaternion',frame=frame,group=n)
    hands.pose=pose_adjusted
    bpy.context.view_layer.update()
neutral_fingers()
