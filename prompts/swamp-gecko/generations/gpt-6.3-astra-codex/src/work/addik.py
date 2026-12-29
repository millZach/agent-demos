s=open('work/rig1.py').read()
s=s.replace("bpy.ops.object.mode_set(mode='OBJECT')","""iknames={}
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
bpy.ops.object.mode_set(mode='OBJECT')""")
s=s.replace("'THEME05'][ig]","'THEME05','THEME03','THEME04'][ig]")
s=s.replace("arm.animation_data_create()",'''def solve_leg(s,hind):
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
    x=norm(data.bones[up].x_axis)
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
arm.animation_data_create()''')
s=s.replace("prev={}","prev={}\nchecks={}")
s=s.replace("        if n=='Root':return","""        if n=='Root' or n.startswith(('UpperArm','Forearm','Forefoot','Thigh','Shin','Hindfoot')):return""")
s=s.replace("        drive(digits,fq@Q(X,.171*flick+.071*lift))","""        drive(digits,fq@Q(X,.171*flick+.071*lift))
        ik,polebone=iknames[s,hind]
        drive(ik,fq,target-j)
        drive(polebone,Q(),knee+pole*1.0-rest[polebone][1])
        checks[frame,up]=knee*U
        checks[frame,low]=target*U""")
s+="""\nerr=defaultdict(list)
for fr in range(1,34):
    scene.frame_set(fr)
    for (f,n),v in checks.items():
        if f==fr:err[n].append((v-arm.pose.bones[n].tail).length)
print('Max IK error (m)',{n:round(max(ls),8) for n,ls in err.items()})
scene.frame_set(1)
"""
open('work/rig.py','w').write(s)
