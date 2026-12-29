from math import sin,cos,pi,radians
if 'glb' in argv:
    rig=next(i for i in scene.objects if i.type=='ARMATURE')
    body=next(i for i in scene.objects if i.type=='MESH')
def eval_skin():
    bpy.context.view_layer.update()
    evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    tmp=evaluated.to_mesh()
    raw=np.empty(len(tmp.vertices)*3,dtype='f')
    tmp.vertices.foreach_get('co',raw)
    evaluated.to_mesh_clear()
    R=raw.reshape(-1,3)@np.array(evaluated.matrix_world.to_3x3()).T+evaluated.matrix_world.translation[:]
    return R*np.array([1,1,-1])/S+[0,0,698]
if 'test' in argv:
    lo=round(min(a.frame_range[0] for a in bpy.data.actions)) if 'glb' in argv else 1
    data=[]
    for frame in range(lo,lo+37):
        scene.frame_set(frame)
        p=eval_skin()
        data.append(p)
        print('CHECK',frame,'sole at',p[:,2].max(),'bounds',np.round(p.min(0),1),np.round(p.max(0),1))
    print('LOOP',np.max(abs(data[0]-data[-1])))
    np.save('art/check'+('g' if 'glb' in argv else 'b')+'.npy',np.array(data,dtype='f'))
    scene.frame_set(1)
for c in argv:
    if c[0]=='%':
        _,f,a=c.split('%')
        scene.frame_set(int(f))
        shot('pose'+str(f)+'_'+str(a),float(a),0,580,666,722)

if 'stress' in argv or 'neutral' in argv:
    print('Actions',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
    rig.animation_data_clear()
    eye=Matrix.Identity(4)
    def reset():
        for pbone in rig.pose.bones:pbone.matrix_basis=eye
    def twist(name,x=0,y=0,z=0):
        pb=rig.pose.bones[name]
        bb=pb.bone.matrix_local.to_3x3()
        R=mathutils.Euler((radians(x),radians(y),radians(z)),'XYZ').to_matrix()
        pb.rotation_mode='QUATERNION';pb.rotation_quaternion=(bb.inverted()@R@bb).to_quaternion()
    reset()
    bind=eval_skin()
    print('rest shape',len(bind),'bounds',bind.min(0),bind.max(0))
    np.save('art/restg.npy',bind)
    if 'stress' in argv:
        twist('Head',5,3,28);twist('Neck',0,0,8)
        twist('Jaw',20)
        twist('Lid_Upper.L',18);twist('Lid_Lower.L',-11)
        twist('Eye.R',0,0,8)
        shot('stressHead',35,4,624,638,211,focus=(4,-76,104))
        reset()
        twist('Jaw',17)
        for sd in ('.L','.R'):
            twist('Lid_Upper'+sd,17.4);twist('Lid_Lower'+sd,-11)
            twist('Brow'+sd,-3)
        shot('stressBlink',0,0,600,640,183,(4,-70,96))
        reset()
        twist('Clavicle.R',0,20);twist('UpperArm.R',-12,111);twist('Forearm.R',-20,6)
        twist('Clavicle.L',0,-15);twist('UpperArm.L',-6,-83);twist('Forearm.L',-38,-14);twist('Mantle',0,-56)
        for n in ('Index','Middle','Ring','Little'):
            for i in range(1,4):twist(n+str(i)+'.R',36,-18)
        twist('Thumb1.R',12,6)
        twist('Spine',0,0,12);twist('Chest',0,0,19)
        shot('stressReach',-8,0,757,800,922,(0,0,259))
        shot('stressReachRear',154,12,726,780,941,(0,0,267))
        reset()
        for s,sd in ((1,'.L'),(-1,'.R')):
            twist('Thigh'+sd,-48,-s*5)
            twist('Shin'+sd,92)
            twist('Guard',-46)
            twist('Foot'+sd,-44)
            twist('UpperArm'+sd,-22,-s*9)
            twist('Forearm'+sd,-40)
            twist('Hand'+sd,26)
        for i in range(12):
            a=i*pi/6
            twist('Hem.%02d'%i,-41*max(0,cos(a))-21*abs(sin(a)), -7*sin(a))
        twist('Chest',-16);twist('Spine',-12);twist('Head',19)
        twist('Keys',-49);twist('Lantern',-49)
        shot('stressSquat',-43,6,683,692,778,(0,-60,318))
        reset()
        twist('Thigh.L',-53,-4);twist('Shin.L',55);twist('Foot.L',-1)
        twist('Thigh.R',18,2);twist('Shin.R',56);twist('Foot.R',-26);twist('Guard',-28)
        twist('UpperArm.R',-30);twist('Forearm.R',-55);twist('UpperArm.L',31);twist('Forearm.L',-38)
        twist('Mantle',18);twist('Lantern',-8);twist('Keys',-51)
        for i in range(12):
            a=i*pi/6
            twist('Hem.%02d'%i,-39*max(0,sin(a)) if cos(a)>=-.01 else 12,-7*sin(a))
        twist('Chest',-12);twist('Head',10)
        shot('stressRun',63,3,696,750,798,(0,0,325))
        reset();bpy.context.view_layer.update()

if 'sequence' in argv:
    scene.cycles.samples=4
    for frame in range(0,36,3):
        scene.frame_set(frame)
        shot('walkF%02d'%frame,0,0,316,352,739,(0,0,358))
        shot('walkS%02d'%frame,90,0,229,352,739,(0,0,358))
        if frame%6==0:shot('walkB%02d'%frame,-160,9,316,352,747,(0,0,358))

