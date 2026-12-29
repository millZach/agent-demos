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
    if n=='Root':b.use_deform=False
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
bpy.ops.object.mode_set(mode='OBJECT')
for ig,(group,ns) in enumerate(riggroups.items()):
    grp=data.collections.new(group)
    for n in ns:
        grp.assign(data.bones[n])
        data.bones[n].color.palette=['THEME03','THEME09','THEME02','THEME04','THEME06','THEME05'][ig]
for ob in objs:
    ob.parent=arm
    deform=ob.modifiers.new("Skin • Pip",'ARMATURE')
    deform.object=arm
    deform.use_deform_preserve_volume=False
    for group in ob.vertex_groups:assert group.name in rest,group.name
    assert all(0<len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.00001 for v in ob.data.vertices)
arm.animation_data_create()
act=bpy.data.actions.new("Walk")
arm.animation_data.action=act
axes_q={n:data.bones[n].matrix_local.to_quaternion() for n in rest}
pose=arm.pose.bones
for b in pose:b.rotation_mode='QUATERNION'
prev={}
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
        if n=='Root':return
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
