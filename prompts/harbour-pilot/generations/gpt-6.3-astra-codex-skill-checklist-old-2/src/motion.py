# Sample analytic two-link solves and secondary motion into vanilla deform bones
scene.frame_start=1
scene.frame_end=32
scene.render.fps=30
scene.render.fps_base=1
rig.data.pose_position='POSE'
def rx(a):return Quaternion((1,0,0),radians(a))
def ry(a):return Quaternion((0,1,0),radians(a))
def rz(a):return Quaternion((0,0,1),radians(a))
def ident():return Quaternion((1,0,0,0))
def smooth(x):
    x=max(0,min(x,1))
    return (3-2*x)*x*x
def cubic(t,keys):
    for (a,av,am),(b,bv,bm) in zip(keys,keys[1:]):
        if a<=t<=b:
            x=(t-a)/(b-a)
            return av+(bv-av)*smooth(x)+(b-a)*x*(1-x)*(am*(1-x)-bm*x)
    return keys[-1][1]
arm=rig.data.bones
pb=rig.pose.bones
O={n:b.head_local/SCALE for n,b in arm.items()}
dirs={n:(b.tail_local-b.head_local)/SCALE for n,b in arm.items()}
axes={n:b.matrix_local.to_quaternion() for n,b in arm.items()}
def look(n,d,t=0):
    return Quaternion(d.normalized(),radians(t))@dirs[n].rotation_difference(d)
def SROLL(q):return 1-smooth((q-.61)/.1)
def gait(q,s):
    # foot motion, in reference units. Constant velocity through flat stance.
    h=0;dz=0
    pitch=0;toe=0
    slide=520
    dy=-152+slide*q
    if q<.11:
        pitch=cubic(q,[(0,-10,79),(.11,0,0)])
        a=radians(pitch)
        dy+=-25.4*(cos(a)-1)-57*sin(a)
        dz=-25.4*sin(a)+57*(cos(a)-1)
        toe=pitch
    elif q<=.61:
        pitch=cubic(q,[(.11,0,0),(.386,0,0),(.51,14,201),(.61,38,160)])
        a=radians(pitch)
        dy+=56*(cos(a)-1)-43*sin(a)
        dz=56*sin(a)+43*(cos(a)-1)
    else:
        a=radians(38)
        e=-152+slide*.61+56*(cos(a)-1)-43*sin(a)
        f=56*sin(a)+43*(cos(a)-1)
        dy=cubic(q,[(.61,e,326),(.653,e+7,0),(.812,-21,-1215),(.94,-157,0),(1,-152-25.4*(cos(radians(-10))-1)-57*sin(radians(-10)),440)])
        dz=cubic(q,[(.61,f,85),(.693,52,0),(.777,39,-230),(.874,15,-153),(.965,6,-42),(1,-25.4*sin(radians(-10))+57*(cos(radians(-10))-1),-20)])
        pitch=cubic(q,[(.61,38,160),(.667,43,0),(.776,23,-235),(.88,-3,-182),(.952,-12,0),(1,-10,79)])
        toe=pitch*smooth((q-.61)/.16)
    x=33+8*sin(pi*max(0,(q-.61)/.39))**2
    return Vector((x*s,20+dy,57.399+dz+max(0,pitch)*.010*SROLL(q))),rx(pitch),rx(toe)
def solveleg(D,n,s,H,target):
    thigh='Thigh'+n;shin='Shin'+n
    a,b=dirs[thigh].length,dirs[shin].length
    line=target-H
    d=line.length
    if d>a+b-.02:print('QA leg reach',frame,n,round(d-a-b,2))
    d=min(d,a+b-.02)
    U=line.normalized()
    plane=Vector((.072*s,-1,0))
    pole=(plane-U*plane.dot(U)).normalized()
    k=(a*a-b*b+d*d)/(2*d)
    K=H+k*U+math.sqrt(max(0,a*a-k*k))*pole
    D[thigh]=look(thigh,K-H)
    D[shin]=look(shin,H+d*U-K)
def actionPose(t):
    a=t*2*pi
    D={}
    D['Root']=ident()
    D['Hips']=rz(-5.5*cos(a-.108))@ry(2.05*sin(a+.12))@rx(1.2+.85*sin(a*2-.35))
    offset=Vector((10.45*sin(a-.14),-1.4+1.08*sin(2*a+.3),-17.6-7.6*cos(2*a-.78)))
    D['Spine']=rz(-.85*cos(a-.18))@rx(2.65-1.1*cos(2*a-.32))@ry(-1.13*sin(a-.2))
    D['Chest']=rz(5.1*cos(a-.19))@ry(-1.65*sin(a-.13))@rx(3.1-.86*cos(2*a-.94))
    D['Neck']=rz(.61*sin(a-.77))@ry(.69*sin(a-.63))@rx(1.1+.8*sin(2*a-.75))
    D['Head']=rz(-1.31*cos(a-.79))@ry(.77*sin(a-.44))@rx(-.36+.81*sin(2*a-.92))
    D['Bun']=D['Head']@rx(2.8*sin(2*a-1.4))@ry(2.1*sin(a-.62))
    D['Whistle']=D['Chest']@ry(4.3*sin(a-.8))@rx(-3.5-2.4*sin(2*a-.83))
    D['Glass']=D['Hips']@rx(-5-3.5*cos(a-.23))@ry(-1.5*sin(a-.72))
    D['Hawser']=D['Hips']@rx(-8.85+7.1*cos(a+.067))@ry(.4+.65*sin(a-.46))
    D['Vent']=D['Hips']@rx(12+2.2*cos(2*a-.24))@ry(-2.3*sin(a-.42))
    for s in [1,-1]:
        n='.L' if s==1 else '.R'
        q=(t+(0 if s==1 else .5))%1
        phi=q*2*pi
        target,foot,toe=gait(q,s)
        H=O['Hips']+offset+D['Hips']@(O['Thigh'+n]-O['Hips'])
        solveleg(D,n,s,H,target)
        D['Foot'+n]=foot;D['Toe'+n]=toe
        D['Clavicle'+n]=D['Chest']@rz(2.24*cos(a-.08))@ry(s*.67*cos(phi*2-.74))
        # arms counter-swing. Sleeves stay away from the oilskin front
        swing=cos(phi-.37)
        uarm=Vector((s*(.331+.016*sin(phi)+.057*abs(cos(phi-2.20))**4),.101+.315*swing,-.981))
        fore=Vector((s*(.281+.021*cos(2*phi)+.091*abs(cos(phi-2.20))**4), -.144+.38*cos(phi-.61),-.96))
        hand=Vector((s*.094,-.102+.33*cos(phi-.7),-.98))
        D['UpperArm'+n]=look('UpperArm'+n,uarm,16*s)
        D['Forearm'+n]=look('Forearm'+n,fore,53*s)
        D['Hand'+n]=look('Hand'+n,hand,(64-2.9*sin(phi-.5))*s)
        for j,digit in enumerate(['Pinky','Ring','Middle','Index','Thumb']):
            spread=[-18,-7,3,15,24][j]
            curl=[28,23,19,16,17][j]+2.63*cos(phi-.51)
            rot=D['Hand'+n]@ry(s*spread)@rx(-curl)
            D[digit+'1'+n]=rot
            D[digit+'2'+n]=rot@rx(-[29,29,27,20,13][j])
            D[digit+'3'+n]=D[digit+'2'+n]@rx(-[18,17,18,14,8][j])
        D['Eye'+n]=D['Head']@rz(.93*cos(a-.98))
        D['Curl'+n]=D['Head']@rx(3.6*sin(2*a-1.1))@ry(-3.84*sin(a-.87))
        D['Scarf'+n]=D['Chest']@rx(-4+3.4*cos(phi*2-.83))@ry(3*sin(a-.58))
        # knee sweep and drag on the split tails
        D['Skirt'+n]=D['Hips']@rx(-5.4-11.1*cos(phi-.04))@ry(-s*(4.45+1.7*cos(phi-.52)))
        D['Tail'+n]=D['Hips']@rx(10.6-8.6*cos(phi-.51))@ry(-s*(1.7+1.57*cos(phi-.92)))
    return D,offset
prev={}
def applyPose(D,offset,frame=None):
    for b in pb:
        n=b.name
        parent=b.parent.name if b.parent else None
        parentD=D.get(parent,ident())
        rot=D.get(n,parentD)
        D[n]=rot
        b.rotation_mode='QUATERNION'
        q=axes[n].inverted()@parentD.inverted()@rot@axes[n]
        q.normalize()
        if n in prev and prev[n].dot(q)<0:q.negate()
        prev[n]=q.copy()
        b.rotation_quaternion=q
        if n=='Hips':
            b.location=axes[n].inverted()@(offset*SCALE)
            if frame is not None:b.keyframe_insert(data_path='location',frame=frame,group=n)
        if frame is not None:b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
for frame in range(1,34):
    applyPose(*actionPose((frame-1)/32),frame)
action=rig.animation_data.action
action.name='Walk'
for layer in action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for k in curve.keyframe_points:k.interpolation='LINEAR'
for f,n in [(1,'L · strike'),(5,'Load'),(9,'Pass'),(13,'Rise'),(17,'R · strike'),(21,'Load'),(25,'Pass'),(29,'Rise')]:
    scene.timeline_markers.new(n,frame=f)
scene.frame_set(1)
bpy.context.view_layer.update()
