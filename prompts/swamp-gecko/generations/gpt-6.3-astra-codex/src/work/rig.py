# All bone poses are FK in the files. The setter solves two-segment chains for the gait.
data=bpy.data.armatures.new('Pip • Skeleton')
arm=bpy.data.objects.new("Pip",data)
char.objects.link(arm)
bpy.context.view_layer.objects.active=arm
arm.select_set(True)
arm.show_in_front=True
data.display_type='OCTAHEDRAL'
data.show_names=False
bpy.ops.object.mode_set(mode='EDIT')
rest={}
riggroups={}
def bone(n,parent,start,end,group,connect=False):
    b=data.edit_bones.new(n)
    b.head=V(start)*U
    b.tail=V(end)*U
    if parent:
        b.parent=data.edit_bones[parent]
        if connect:b.use_connect=True
    if n=='Root':b.use_deform=True
    rest[n]=(parent,V(start),V(end))
    riggroups.setdefault(group,[]).append(n)
    return n
bone('Root',None,(0,0,0),(0,-.7,0),'Body')
bone('Pelvis','Root',(0,1.023,1),(0,.381,1.015),'Body')
bone('Spine','Pelvis',(0,.381,1.015),(0,-.46,1.071),'Body',True)
bone('Chest','Spine',(0,-.46,1.071),(0,-.914,1.344),'Body',True)
bone('Head','Chest',(0,-.914,1.344),(0,-2.197,1.52),'Face',True)
bone('Jaw','Head',(0,-1.31,1.218),(0,-2.31,.894),'Face')
for s,(e,n,a,b) in eyes.items():bone('Eye'+('.L' if s==1 else '.R'),'Head',e,e+norm(n+s*.273*a+b*.029)*.607,'Face')
bone('Lily','Head',anchor-ln*.078,anchor+ln*.169,'Flower')
bone('Bloom','Lily',flower+ln*.015,flower+ln*.52,'Flower')
for i,(k1,k2) in enumerate(zip(tailp,tailp[1:])):
    bone('Tail.%02d'%(i+1),'Tail.%02d'%i if i>0 else 'Pelvis',centers[k1],centers[k2],'Tail',i>0)
for (s,hind),(names,pts) in legs.items():
    for i,name in enumerate(names):
        bone(name,names[i-1] if i else ('Pelvis' if hind else 'Chest'),pts[i],pts[i+1],'Hind legs' if hind else 'Forelegs',i>0)
iknames={}
for (s,hind),(names,pts) in legs.items():
    suffix='.L' if s>0 else '.R'
    paw=('Foot IK' if hind else 'Hand IK')+suffix
    pole=('Knee' if hind else 'Elbow')+' Pole'+suffix
    iknames[(s,hind)]=(paw,pole)
    p,k,j,t,tip=pts
    bend=norm((k-p)-norm(j-p)*(k-p).dot(norm(j-p)))
    target=k+1.0*bend
    bone(paw,'Root',j,t,'Paw controls')
    bone(pole,'Root',target,target+.205*Z,'Bend controls')
    for n in (paw,pole):data.edit_bones[n].use_deform=False
bpy.ops.object.mode_set(mode='OBJECT')
for ig,(group,ns) in enumerate(riggroups.items()):
    grp=data.collections.new(group)
    for n in ns:
        grp.assign(data.bones[n])
        data.bones[n].color.palette=['THEME03','THEME09','THEME02','THEME04','THEME06','THEME05','THEME03','THEME04'][ig]
for ob in objs:
    ob.parent=arm
    deform=ob.modifiers.new("Skin • Pip",'ARMATURE')
    deform.object=arm
    deform.use_deform_preserve_volume=False
    for group in ob.vertex_groups:assert group.name in rest,group.name
    assert all(0<len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.00001 for v in ob.data.vertices)
def solve_leg(s,hind):
    nms,(p,k,j,t,tip)=legs[s,hind]
    up,low,d,ee=nms
    paw,pole=iknames[s,hind]
    con=arm.pose.bones[low].constraints.new('IK')
    con.name='Two bone • IK'
    con.target=arm
    con.subtarget=paw
    con.pole_target=arm
    con.pole_subtarget=pole
    con.chain_count=2
    con.use_stretch=False
    con.iterations=80
    bend=norm((k-p)-norm(j-p)*(k-p).dot(norm(j-p)))
    # projected pole direction and starting local X
    l=norm(k-p)
    x=norm(data.bones[up].matrix_local.to_quaternion()@X)
    vec=norm((j-p).cross(bend)).cross(l).normalized()
    con.pole_angle=atan2(l.dot(vec.cross(x)),vec.dot(x))
    rot=arm.pose.bones[d].constraints.new('COPY_ROTATION')
    rot.name='Paw orientation'
    rot.target=arm;rot.subtarget=paw
    rot.owner_space='POSE';rot.target_space='POSE'
    for n in [up,low,d]:data.bones[n].hide=True
    bpy.context.view_layer.update()
    err=(arm.pose.bones[up].tail-k*U).length
    if err>.0001:
        con.pole_angle*=-1
        bpy.context.view_layer.update()
    print('IK rest',up,con.pole_angle,(arm.pose.bones[up].tail-k*U).length)
for s,hind in legs:solve_leg(s,hind)
arm.animation_data_create()
act=bpy.data.actions.new("Walk")
arm.animation_data.action=act
axes_q={n:data.bones[n].matrix_local.to_quaternion() for n in rest}
pose=arm.pose.bones
for b in pose:b.rotation_mode='QUATERNION'
prev={}
checks={}
def step(t,frame):
    rots={}
    pos={}
    def origin(n):
        parent,offset,end=rest[n]
        if not parent:return offset
        return pos[parent]+rots[parent]@(offset-rest[parent][1])
    def drive(n,q,shift=None):
        parent=rest[n][0]
        pos[n]=origin(n)
        if shift is not None:pos[n]+=shift
        rots[n]=q
        locq=rots[parent].inverted()@q if parent else q
        r=axes_q[n]
        local=r.inverted()@locq@r
        if n=='Root' or n.startswith(('UpperArm','Forearm','Forefoot','Thigh','Shin','Hindfoot')):return
        if n in prev and local.dot(prev[n])<0:local.negate()
        prev[n]=local
        b=pose[n]
        b.rotation_quaternion=local
        b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
        if shift is not None:
            b.location=r.inverted()@(shift*U)
            b.keyframe_insert(data_path='location',frame=frame,group=n)
    phi=2*pi*t
    drive('Root',Q())
    roll=.069*sin(phi-.11)
    lift=-.046*sin(2*phi+.59)
    yaw=.223*cos(phi-.028)
    bodyshift=V((-.106*cos(phi)-.065*sin(phi),.036*cos(phi*2-.12),lift+.033))
    drive('Pelvis',Q(Z,yaw)@Q(Y,roll)@Q(X,.023*cos(phi*2+.35)),bodyshift)
    drive('Spine',Q(Z,-.052*cos(phi-.49))@Q(Y,-.019*sin(phi-.34))@Q(X,.027*cos(phi*2-.57)))
    drive('Chest',Q(Z,-.232*cos(phi-.384))@Q(X,-.033*sin(phi*2-.32))@Q(Y,-.074*sin(phi-.493)))
    faceq=Q(Z,-.071*cos(phi-.911))@Q(Y,-.055*sin(phi-1.041))@Q(X,-.04+.033*sin(phi*2-1.12))
    drive('Head',faceq)
    drive('Jaw',faceq@Q(X,.016+.029*sin(2*phi-1.59)))
    for suffix in ('.L','.R'):
        drive('Eye'+suffix,faceq@Q(Z,.034*cos(phi-.65))@Q(X,-.012*sin(phi*2-.514)))
    padq=faceq@Q(Y,.041*sin(phi-1.49))@Q(X,.033*sin(phi*2-1.92))
    drive('Lily',padq)
    drive('Bloom',padq@Q(Y,.123*sin(phi-2.09))@Q(X,.102*sin(phi*2-2.666)))
    for i in range(8):
        twist=(.321+.023*i)*cos(phi-.549*i-.16)
        arch=.03+.058*sin(2*phi-.653*i-.827)+.047*sin(phi-1.614-.231*i)
        taildir=norm(centers[tailp[i+1]]-centers[tailp[i]])
        drive('Tail.%02d'%(i+1),Q(Z,twist)@Q(norm(taildir.cross(Z)),arch)@Q(taildir,.054*sin(phi-.58*i)))
    for (s,hind),(ns,(p,k,j,h,toe)) in legs.items():
        up,low,paw,digits=ns
        parent=rest[up][0]
        cycle=(t+(.59375 if hind else 0)+(.5 if s==-1 else 0))%1.
        contact=20/32
        stride=1.64
        swing=clamp((cycle-contact)/(1-contact))
        lift=sin(pi*swing)**2
        travel=(cycle-contact*.5-smooth(swing))*stride
        outward=s*(.23 if hind else .214)*lift
        zlift=lift*(.295 if hind else .315)
        target=j+V((outward,travel,zlift))
        shoulder=origin(up)
        aim=target-shoulder
        dist=aim.length
        aim.normalize()
        R=(k-p).length;S=(j-k).length
        assert abs(R-S)<dist<R+S,(frame,up,dist,R+S)
        along=(R*R-S*S+dist*dist)/(2*dist)
        radius=sqrt(R*R-along*along)
        restdir=norm(j-p)
        bend=norm((k-p)-restdir*(k-p).dot(restdir))
        pole=norm(bend-aim*bend.dot(aim))
        knee=shoulder+aim*along+pole*radius
        def delta(a,b):
            return norm(a).rotation_difference(norm(b))
        first=delta(k-p,knee-shoulder)
        second=delta(j-k,target-knee)
        drive(up,first)
        drive(low,second)
        assert (origin(paw)-target).length<.0001
        flick=lift*sin(2*pi*swing)
        fq=Q(Z,s*.249*lift)@Q(X,.195*flick)@Q(Y,-s*.059*lift)
        drive(paw,fq)
        drive(digits,fq@Q(X,.171*flick+.071*lift))
        ik,polebone=iknames[s,hind]
        drive(ik,fq,target-j)
        drive(polebone,Q(),knee+pole*1.0-rest[polebone][1])
        checks[frame,up]=knee*U
        checks[frame,low]=target*U
    assert len(rots)==len(rest)
for frame in range(1,34):step((frame-1)/32,frame)
act.name='Walk'
act.use_fake_user=True
act.use_frame_range=True
act.frame_start=1;act.frame_end=33
act.use_cyclic=True
for layer in act.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for key in fc.keyframe_points:key.interpolation='LINEAR'
                fc.update()
for f,n in [(1,'L plant'),(6,'Pass'),(14,'R rear plant'),(17,'R plant'),(22,'Pass'),(30,'L rear plant')]:
    scene.timeline_markers.new(n,frame=f)
print('Joints',len(rest),'action',act.frame_range)
scene.frame_set(1)

err=defaultdict(list)
for fr in range(1,34):
    scene.frame_set(fr)
    for (f,n),v in checks.items():
        if f==fr:err[n].append((v-arm.pose.bones[n].tail).length)
print('Max IK error (m)',{n:round(max(ls),8) for n,ls in err.items()})
scene.frame_set(1)
exec(open('work/widgets.py').read())
