act.use_fake_user=True
other=start('Stress')
for idx,key in enumerate(['Run','Crouch','Reach','Twist','Look','Grasp','Speak']):
    q={k:Quaternion() for k in bones};d=V(0,0,0)
    if key=='Run':
        d,r=walk(.2);q.update(r)
        q['Spine']=rot(8,0,-6);q['Chest']=rot(12,0,7)
        q['Forearm.R']=rot(-56,-17);q['UpperArm.R']=rot(-14,-5);q['Hand.R']=q['Forearm.R']@rot(0,0,82)
        q['Forearm.L']=rot(-24,1);q['UpperArm.L']=rot(27,-1);q['Hand.L']=q['Forearm.L']@rot(0,0,-82)
        q['Thigh.R']=rot(-47,-4);q['Shin.R']=rot(40,-3);q['Foot.R']=rot(23);q['Toe.R']=rot(21)
        q['TailFront.R']=rot(-43);q['Hawser']=rot(-42);q['TailBack.R']=rot(4)
        for s in (1,-1):fingers(q,s,.57)
    if key=='Crouch':
        d=V(0,59,-110)
        q['Chest']=rot(23);q['Spine']=rot(18);q['Neck']=rot(11)
        q['Whistle']=rot(-6)
        for s in (1,-1):
            side=sideof(s)
            joint,hip,L=legs(q,d,s,rest['Foot'+side],.18*s)
            q['TailFront'+side]=rot(-54,-s*9)
            q['TailBack'+side]=rot(4)
            q['Scarf'+side]=rot(-4)
            q['Clavicle'+side]=q['Chest']
            q['UpperArm'+side]=rot(-36)
            q['Forearm'+side]=rot(-64)
            q['Hand'+side]=rot(-70)@rot(0,0,-s*78)
            fingers(q,s,.37)
        q['Glass']=rot(-53);q['Hawser']=rot(-53)
    if key=='Reach':
        for s in (1,-1):
            side=sideof(s)
            q['Clavicle'+side]=rot(0,-21*s)
            for k in ['UpperArm','Forearm','Hand']:q[k+side]=rot(-6,-137*s,0)
            fingers(q,s,.18)
    if key=='Twist':
        q['Spine']=rot(0,0,17);q['Chest']=rot(0,0,38)
        for k in q:
            if k not in ['Root','Pelvis','Spine'] and not k.startswith(('Shin','Thigh','Toe','Foot','Tail','Hawser','Glass')):q[k]=q['Chest']
    if key=='Twist':
        q['Scarf.L']=rot(-4,1,26);q['Scarf.R']=rot(-4,-1,26)
    if key=='Look':
        q['Neck']=rot(-7,0,21)
        for k in q:
            if k.startswith(('Head','Jaw','Eye','Knot','Wisp')):q[k]=rot(-10,0,67)
    if key=='Grasp':
        for s in (1,-1):fingers(q,s,.98)
    if key=='Speak':q['Jaw']=rot(13)
    pose(idx+1,d,q)
sc.frame_set(1)

