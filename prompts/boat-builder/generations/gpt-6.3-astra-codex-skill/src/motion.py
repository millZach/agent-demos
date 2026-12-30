"""FK controls with sampled two-link ankle targets. All translation and rotations are authored in rig space."""
from math import pi,cos,sin,atan2,sqrt,radians
pb=arm.pose.bones
def action(name):
    a=bpy.data.actions.new(name);a.use_fake_user=True
    arm.animation_data_create();arm.animation_data.action=a
    for b in pb:
        b.rotation_mode='QUATERNION';b.matrix_basis=Matrix.Identity(4)
    sc.frame_set(1)
    return a
def bind(act,fr=1):
    arm.animation_data.action=act
    arm.animation_data.action_slot=act.slots[0];sc.frame_set(fr);bpy.context.view_layer.update()
def turn(x=0,y=0,z=0):
    return Euler(tuple(map(radians,(x,y,z))),'XYZ').to_quaternion()
def axis(n):
    return pb[n].bone.matrix_local.to_quaternion()
def joint(n):
    return pb[n].bone.head_local
def length(n):
    return pb[n].bone.length
def between(u,v):
    return u.normalized().rotation_difference(v.normalized())
def follow(n,delta,parent,frame,move=None):
    b=pb[n];ori=axis(n)
    q=ori.inverted() @ parent.inverted() @ delta @ ori
    if q.w<0:q.negate()
    b.rotation_quaternion=q
    b.keyframe_insert('rotation_quaternion',frame=frame,group=n)
    if move is not None:
        b.location=ori.inverted()@move
        b.keyframe_insert('location',frame=frame,group=n)
    return delta
I=Quaternion()
def smooth(t):return min(max(t,0.),1.)**2*(3-2*min(max(t,0.),1.))
def cubic(t,K):
    if t<=K[0][0]:return K[0][1]
    for i in range(len(K)-1):
        a,p,m=K[i];b,q,n=K[i+1]
        if t<=b:
            s=(t-a)/(b-a);return p+(q-p)*smooth(s)+(m*(1-s)-n*s)*s*(1-s)*(b-a)
    return K[-1][1]
def target(t,sign):
    speed=18.6
    dy=cubic(t,[(0,-6*speed,speed),(13,7*speed,speed),(14.8,8.2*speed,0),(22.8,-6.7*speed,0),(24,-6*speed,speed)])
    pitch=cubic(t,[(0,-10,2.),(2.4,0,0),(7.4,0,0),(9.6,5.4,4.),(11,12,5.2),(14,31,5.8),(15.5,36.5,0.),(19.5,11,-9),(22.5,-12,0),(24,-10,2.)])
    lift=cubic(t,[(0,0,0),(13,0,0),(16.3,21.,4),(18.,25.,0),(21,11.5,-5.0),(24,0,0)])
    # Roll over a toe or a heel, carrying the support point at constant velocity
    y=637 if pitch<0 else 544
    q=turn(pitch)
    k=pt((sign*28,y+dy,784-lift))
    p=k+q@Vector((0,(615-y)*S,54*S))
    # Seat the actual curved sole, including toe spring, against the floor.
    sole=O['Boots | stacked soles'][0]
    sole=sole[sole[:,0]*sign>0]
    support=np.max((sole[:,2]-730)*cos(radians(pitch))-(sole[:,1]-615)*sin(radians(pitch)))
    p.z=(support+lift)*S
    p.x+=sign*8*S*smooth((t-13)/4)*smooth((23-t)/4)
    return p,q
def ik(s,hip,ank,qfoot,qp,f):
    t='Thigh.'+s;h='Shin.'+s;g='Foot.'+s;sg=1 if s=='L' else -1
    a=length(t);b=length(h);v=ank-hip;d=v.length;v.normalize()
    u=max(min((a*a-b*b+d*d)/(2*d),a-.00001),0)
    pole=Vector((.065*sg,-1,0));pole=(pole-pole.dot(v)*v).normalized()
    knee=hip+v*u+pole*sqrt(abs(a*a-u*u))
    qt=between(joint(h)-joint(t),knee-hip);qs=between(joint(g)-joint(h),ank-knee)
    follow(t,qt,qp,f);follow(h,qs,qt,f);follow(g,qfoot,qs,f)
    follow('Toe.'+s,qfoot,qfoot,f)
    print('GAIT',s,f,'err',round(max(0,d-a-b)/S,2),'ankle',np.round([ank.y/S,ank.z/S],1),'knee',np.round([knee.x/S,knee.y/S],1),'thigh',round(math.degrees(qt.to_euler().x),2))
    return qt,qs
def arms(s,upper,fore,spine,frame):
    sg=1 if s=='L' else -1
    n='UpperArm.'+s;m='Forearm.'+s;h='Hand.'+s
    u=between(joint(m)-joint(n),Vector(upper));v=between(joint(h)-joint(m),Vector(fore))
    follow(n,u,spine,frame);follow(m,v,u,frame);follow(h,v,v,frame)
    return u,v
def step(f):
    a=(f-1)*pi/12
    dx=8.4*sin(a-.14)
    bob=6.5+2.0*max(0,cos(2*a+2.01))**3+4.65*cos(2*a-1.04)+.74*cos(4*a-1.61)
    dp=Vector((dx*S,1.4*sin(2*a)*S,-bob*S))
    qp=follow('Pelvis',turn(1.4+1.2*cos(2*a-.44),-3.45*sin(a-.33),-5.4*cos(a-.25)),I,f,dp)
    qs=follow('Spine',turn(2.4+.68*cos(2*a-.57),-.88*sin(a-.1),-.42*cos(a-.66)),qp,f)
    qc=follow('Chest',turn(2.54+.71*cos(2*a-.84),.82*sin(a-.28),5.4*cos(a-.39)),qs,f)
    qn=follow('Neck',turn(.86+.5*cos(2*a-.93),.35*sin(a-.51),2.7*cos(a-.5)),qc,f)
    qh=follow('Head',turn(-.25+.60*cos(2*a-1.34),-.65*sin(a-.44),1.12*cos(a-.74)),qn,f)
    bp=qh
    for i in range(1,5):
        q=turn(2.+i*.83+1.45*sin(2*a-.42*i),-3.75*sin(a-.52*i),2*cos(a-.6*i))
        bp=follow('Braid.%02d'%i,q,bp,f)
    for s,sign in [('L',1),('R',-1)]:
        t=(f-1+(0 if sign>0 else 12))%24
        r=t*pi/12
        start=joint('Pelvis')+dp+qp@(joint('Thigh.'+s)-joint('Pelvis'))
        ank,q=target(t,sign)
        qt,ql=ik(s,start,ank,q,qp,f)
        # Divided front lifts over leading knees. The two back stays follow the trailing legs.
        hip=math.degrees(qt.to_euler().x)
        sw=1.3*sin(r-.57)
        apron=min(-2.,hip+.2)+sw
        hem=max(2.,hip+2.)+sw
        follow('Apron.'+s,turn(apron,sign*.86,-1*cos(a-.25)),qt,f)
        follow('Hem.'+s,turn(hem,sign*.74,-1.2*cos(a-.29)),qp,f)
        tool='Mallet' if sign<0 else 'Chisels'
        follow(tool,turn(-1.4+min(0,apron)*.39+1.2*cos(r-1.18),-sign*(1.4+.74*sin(r-.96)),-5.1*cos(a-.36)),qp,f)
        qc1=follow('Clavicle.'+s,turn(2,1.5*sin(a-.6),6.12*cos(a-.39)),qc,f)
        # Contralateral pendulum, slight elbow lead
        phase=cos(r-.25);ext=.5-.5*phase
        elbow=.23*phase+.085
        fore=.32*cos(r-.52)-.217
        # Elbow clearance around the tool rack in the forward half of the swing
        sweep=.5-.5*cos(r+.16)
        spread=.278+(.120 if sign<0 else .067)*sweep
        if sign<0:spread+=.13*max(0,cos(r-4.16))**2+.115*max(0,cos(r-2.82))**4
        else:spread+=.065*max(0,cos(r-4.78))**4
        arms(s,(sign*spread,elbow,-.925),(sign*(.223+.018*sweep),fore,-.92),qc1,f)
    head.blink(arm,0.,frame=f)
    head.jaw(arm,0.,frame=f)
walk=action('Walk')
for f in range(1,26):step(f)
for s in 'LR':hands.hang(arm,s,range(1,26),turn=82.,trail=4.35)
handaction=action('Hands')
posekeys=[(1,'open'),(13,'open'),(21,'fist'),(33,'fist'),(41,'point'),(53,'point'),(61,'relaxed'),(73,'relaxed')]
for f,pose in posekeys:
    # Shift the centre of gravity with the effort, keeping the soles where they are.
    phase={'open':0.,'fist':1.,'point':-.72,'relaxed':.2}[pose]
    d=Vector((3.3*phase,1.1*phase,-1.8-.71*phase))*S
    base=follow('Pelvis',turn(.4+.52*phase,-phase*.72,.8*phase),I,f,d)
    ribs=follow('Spine',turn(.3+.75*phase,-phase*.26,.57*phase),base,f)
    chest=follow('Chest',turn(.21+.83*phase,.67*phase,-1.08*phase),ribs,f)
    neck=follow('Neck',turn(.54*phase,.29*phase,-1.35*phase),chest,f)
    hd=follow('Head',turn(1.3*phase,-.71*phase,-1.6*phase),neck,f)
    for j in range(1,5):
        hd=follow('Braid.%02d'%j,turn(1.25+.86*j+.81*phase,j*.36*phase,0),hd,f)
    for s,sg in [('L',1),('R',-1)]:
        hip=joint('Pelvis')+d+base@(joint('Thigh.'+s)-joint('Pelvis'))
        targetfoot=pt((sg*76,615,730))
        qt,sh=ik(s,hip,targetfoot,I,base,f)
        follow('Apron.'+s,turn(-4.85-1.1*phase,.44*phase),qt,f)
        follow('Hem.'+s,turn(.3+.33*phase,.41*phase),base,f)
        follow('Mallet' if sg<0 else 'Chisels',turn(.57*phase,0,0),base,f)
        clav=follow('Clavicle.'+s,turn(.75*phase,0,-sg*1.7*phase),chest,f)
        point=pose=='point';palm=pose=='open'
        q=follow('UpperArm.'+s,turn(-2 if not point else -8,sg*1,0),clav,f)
        qf=follow('Forearm.'+s,turn(-5 if not point else -17,sg*2,0),q,f)
        # Modest ulnar deviation, with palm facing camera in the open hand
        qh=turn(-2 if not point else -4,sg*(11 if pose=='fist' else 13.5 if not point else -1),-sg*(6 if not point else 37))@qf
        follow('Hand.'+s,qh,qf,f)
        hands.pose(arm,s,pose,frame=f)
        if pose=='fist':
            hands.pose(arm,s,'fist',.967,frame=f)
        if pose=='relaxed':
            hands.pose(arm,s,'relaxed',.63,frame=f)
    head.blink(arm,0,frame=f);head.jaw(arm,0,frame=f)
bind(walk)
if 'stress' in args:
    exec(compile(open('stress.py').read(),'stress.py','exec'))
if 'motion' in args:
    studio()
    for label in args[args.index('motion')+1:]:
        k,view=label.split('_');key=k[0];f=int(k[1:]);bind({'w':walk,'h':handaction,'s':globals().get('test')}[key],f)
        if view[0]=='p':
            p=pb['Hand.L'];C=p.head.lerp(p.tail,.92)
            snap(label,C,124,float(view[1:]),0,525,560)
        else:snap(label,pt((0,604,405)),812,float(view),0,452,760)
