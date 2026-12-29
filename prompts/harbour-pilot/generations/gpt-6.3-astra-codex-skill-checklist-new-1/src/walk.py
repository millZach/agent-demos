tau=math.tau
def smooth(q,a,b):
    t=min(1.,max(0.,(q-a)/(b-a)));return t*t*(3.-2*t)
def rot(x=0,y=0,z=0):return Euler((radians(x),radians(y),radians(z)),'XYZ').to_quaternion()
def V(x,y,z):return Vector((x,y,z))
def sideof(s):return '.L' if s==1 else '.R'
def B(p):return pt(p)/scale
basis={k:b.matrix_local.to_quaternion() for k,b in obj.data.bones.items()}
rest={k:B(a) for k,(a,b,_) in bones.items()}
def pose(frame,d,q,write=True):
    controls={}
    for k,(a,b,par) in bones.items():
        prev=controls.get(par,Quaternion())
        now=q.get(k,prev)
        bo=obj.pose.bones[k]
        r=basis[k].inverted()@prev.inverted()@now@basis[k]
        if r.dot(bo.rotation_quaternion)<0:r.negate()
        bo.rotation_quaternion=r
        controls[k]=now
        if write and k in q:bo.keyframe_insert('rotation_quaternion',frame=frame,group=k)
    bo=obj.pose.bones['Pelvis'];bo.location=basis['Pelvis'].inverted()@(d*scale)
    if write:bo.keyframe_insert('location',frame=frame,group='Pelvis')
def lift(u):
    return -10*(1-smooth(u,0,.115))+22*smooth(u,.39,.575)+10*smooth(u,.575,.665)-42*smooth(u,.665,.946)
def footpath(u,s):
    # rear and front pivots. During support, forward speed is exactly 446 units per cycle.
    a=lift(u)
    liftheel=rot(a)
    pivot=V(0,30.35,-62) if a<0 else V(0,-52,-62)
    o=pivot-liftheel@pivot
    stride=446
    sw=smooth(u,.543,.956)
    y=6-106+stride*(u-sw)
    z=62+1.78*smooth(a,0,7)
    if u>.54:
        # additional clearance in the recovery phase
        o.z+=19*sin(pi*(u-.54)/.46)**2
        o.y-=21*sin(pi*(u-.54)/.46)**2
    toe=rot(a*(1-smooth(a,0,20)) if a>0 else a)
    return V(s*(31+5*sin(pi*sw)),y,z)+o,liftheel,toe
def legs(q,d,s,ankle,bend=0):
    side=sideof(s);hip=rest['Pelvis']+d+q['Pelvis']@(rest['Thigh'+side]-rest['Pelvis'])
    line=ankle-hip;length=line.length;line.normalize()
    upper=rest['Shin'+side]-rest['Thigh'+side];lower=rest['Foot'+side]-rest['Shin'+side]
    a,b=upper.length,lower.length
    D=min(length,a+b-.19)
    adj=(D**2+a*a-b*b)/(2*D)
    pole=V(.112*s+bend,-1,0)
    pole=(pole-line*pole.dot(line)).normalized()
    joint=hip+line*adj+pole*math.sqrt(max(0,a*a-adj*adj))
    q['Thigh'+side]=upper.rotation_difference(joint-hip)
    q['Shin'+side]=lower.rotation_difference(ankle-joint)
    return joint,hip,length
def fingers(q,s,amt=.28):
    side=sideof(s);hand=q.get('Hand'+side,Quaternion())
    for name,spread in [('Little',-16),('Ring',-3),('Middle',12),('Index',26),('Thumb',22)]:
        for i in range(3):
            k=name+'.0'+str(i+1)+side
            if name=='Thumb':a=rot(-16*amt,30*s*amt,-s*amt*(39+22*i))
            else:
                a=rot(-[75,163,217][i]*amt,0,0)@rot(0,s*spread*(.55+.4*amt))
            q[k]=hand@a
def walk(u):
    a=tau*u
    q={}
    sidelean=sin(a-.28);yaw=cos(a-.10);sway=sin(a-.42)
    d=V(11.1*sidelean,-1.8*sin(2*a-.4),-14.8-5.9*cos(2*a-.79))
    q['Pelvis']=rot(0,-2.7*sway,-5.8*yaw)
    q['Spine']=rot(2.4,.39*sway,-.77*yaw)
    q['Chest']=rot(3.05+.65*sin(2*a),2.35*sidelean,5.5*cos(a-.32))
    q['Neck']=rot(1.38+.46*sin(2*a-.45),-.17*sidelean,2.4*cos(a-.56))
    q['Head']=rot(.78+.7*sin(2*a-.81),-.85*sin(a-.63),1.46*cos(a-.63))
    q['Knot']=q['Head']@rot(1.92*sin(2*a-.26),1.61*sin(a-.77))
    q['Whistle']=q['Chest']@rot(-4-1.55*cos(2*a),2.85*sway,3.1*sin(a))
    for s in (1,-1):
        side=sideof(s)
        t=(u+(.5 if s==-1 else 0))%1.
        p=tau*t
        goal,q['Foot'+side],q['Toe'+side]=footpath(t,s)
        joint,hip,length=legs(q,d,s,goal)
        if length>=414.4:print('Hyper',u,s,length)
        front=math.degrees(atan2(joint.y-hip.y,hip.z-joint.z))
        q['TailFront'+side]=rot(min(-1.,front*.58-2.6)+1.93*sin(p-.75),s*(.73+1.2*cos(p-.82)),-4.5*yaw)
        q['TailBack'+side]=rot(max(1.4,front*.81+1.8)+1.5*sin(p-.52),s*(.27+1.26*cos(p-.72)),-3.1*yaw)
        wave=cos(p-.24)
        q['Clavicle'+side]=q['Chest']@rot(0,s*.51*sin(p),1.83*yaw)
        q['UpperArm'+side]=rot(10*wave-2,s*(4.4+.76*cos(2*p-.5)-1.14*sin(p)),3.1*yaw)
        q['Forearm'+side]=rot(14.7*cos(p-.52)-9,s*(7.6+2.95*cos(2*p-.43)-.0*sin(p)),2.3*yaw)
        q['Hand'+side]=rot(14*cos(p-.73)-10,-3.5*s,1*yaw)@rot(0,0,-s*82)@rot(0,20*s,0)
        fingers(q,s,.174+.036*sin(p-.55))
        q['Wisp'+side]=q['Head']@rot(3.7*sin(2*p-.54),2.66*s*sin(p-.56))
        q['Scarf'+side]=rot(-3+1.51*sin(2*p-.42),s*.87*cos(p-.09),1.64*cos(a-.07))
        gear='Glass' if s>0 else 'Hawser'
        q[gear]=rot(min(-1.8,front*.69-3.0)-1.54*sin(p-.46),1.84*s*sin(p-.87),-4.4*yaw+3.41*sin(p-.55))
    return d,q
def start(name):
    act=bpy.data.actions.new(name);obj.animation_data_create().action=act
    return act
if 'static' not in args:
    act=start('Walk')
    for frame in range(1,34):
        d,q=walk((frame-1)/32)
        pose(frame,d,q)
    sc.frame_start=1;sc.frame_end=32;sc.frame_set(1)
    for mark,frame in [('L • Contact',1),('Weight',4),('Passing',9),('Rise',12),('R • Contact',17),('Weight',20),('Passing',25),('Rise',28),('Loop',33)]:
        sc.timeline_markers.new(mark,frame=frame)
    bpy.context.view_layer.update()
    if 'stress' in args:exec(open('stress.py').read())

