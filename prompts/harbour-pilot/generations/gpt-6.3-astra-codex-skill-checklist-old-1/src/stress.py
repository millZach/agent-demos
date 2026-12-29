def rx(d):return Quaternion((1,0,0),math.radians(d))
def ry(d):return Quaternion((0,1,0),math.radians(d))
def rz(d):return Quaternion((0,0,1),math.radians(d))
def assign(rot,offset=Vector((0,0,0))):
    rig.animation_data_clear()
    done={}
    for bone in rig.data.bones:
        pb=rig.pose.bones[bone.name]
        name=bone.name
        p=done.get(bone.parent.name,Quaternion()) if bone.parent else Quaternion()
        q=rot.get(name,p)
        basis=bone.matrix_local.to_quaternion()
        pb.matrix_basis=Matrix.Identity(4)
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=basis.inverted()@p.inverted()@q@basis
        if name=='Hips':pb.location=basis.inverted()@(offset*.0022)
        done[name]=q
    bpy.context.view_layer.update()
def stress():
    assign({'Thigh.L':rx(-52),'Thigh.R':rx(18),'Shin.L':rx(-7),'Shin.R':rx(72),'Foot.L':rx(5),'Foot.R':rx(56),
        'Spine':rx(13),'Chest':rz(13)@rx(17),'Head':rx(3),'UpperArm.R':rx(-33),'UpperArm.L':rx(39),
        'Forearm.R':rx(-87),'Forearm.L':rx(-33),'TailFront.L':rx(-42)@ry(-10),'TailBack.R':rx(34),'Spyglass':rx(-42),'Hawser':rx(2)})
    view('runpose',57,(0,-4,424),850,470,725)
    D={'Spine':rx(22),'Chest':rx(30),'Head':rx(-8),'Spyglass':rx(-53),'Hawser':rx(-55)}
    for s,L in [(1,'.L'),(-1,'.R')]:
        D.update({'Thigh'+L:ry(-s*12)@rx(-58),'Shin'+L:rx(44),'Foot'+L:rx(0),
            'UpperArm'+L:rx(-46),'Forearm'+L:rx(-96),'TailFront'+L:rx(-53)@ry(-14*s),'TailBack'+L:rx(8)})
    assign(D,Vector((0,10,-139)))
    view('squat',40,(0,-29,456),829,490,725)
    assign({'Clavicle.L':ry(-24),'UpperArm.L':ry(-135),'Forearm.L':ry(-151),'Clavicle.R':ry(22),'UpperArm.R':ry(113),'Forearm.R':ry(140)})
    view('lift',18,(0,0,141),515,620,615)
    assign({'Spine':rz(20),'Chest':rz(43),'Neck':rz(52),'Head':rz(70)})
    view('twist',22,(0,-5,272),562,510,667)
    assign({'Neck':rz(-14),'Head':rz(-55),'Eye.L':rz(-64),'Eye.R':rz(-64)})
    view('glance',-7,(0,-5,109),212,530,570)
    assign({})
    for k in ['Blink.L','Blink.R','JawOpen']:bpy.data.objects['Portrait'].data.shape_keys.key_blocks[k].value=1
    view('blink',13,(0,-16,68),113,540,590)
    view('blinkB',-48,(0,-16,68),113,540,590)
stress()
