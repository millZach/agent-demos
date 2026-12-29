# 24 fps in-place contact cycle. Solve the two-link legs against ankle
# targets in rig space. Toe roll tracks the foot pivot during push-off.
scale=.0022
def rx(d):return Quaternion((1,0,0),math.radians(d))
def ry(d):return Quaternion((0,1,0),math.radians(d))
def rz(d):return Quaternion((0,0,1),math.radians(d))
def resthead(n):return rig.data.bones[n].head_local.copy()/scale
def restaxis(n):return (rig.data.bones[n].tail_local-rig.data.bones[n].head_local)/scale
def qrest(n):return rig.data.bones[n].matrix_local.to_quaternion().normalized()
def curve(t,p):
    for i,((begin,x,m0),(end,y,m1)) in enumerate(zip(p,p[1:])):
        if begin<=t<=end:
            d=end-begin
            u=(t-begin)/d
            return (1-u)**2*((1+2*u)*x+u*d*m0)+u**2*((3-2*u)*y-(1-u)*d*m1)
    return p[-1][1]
def footpath(t,s):
    angle=curve(t,[(0,-10,3.5),(2,0,0),(9,0,0),(12,18,6.8),(14,33,7),(16,43,0),(18,30,-11),(21,0,-7),(23,-11,0),(24,-10,3.5)])
    toe=angle if t<9 else curve(t,[(9,0,0),(14,0,0),(16,25,10),(18,25,-7),(21,0,-7),(23,-11,0),(24,-10,3.5)])
    q=rx(angle)
    v=Vector((0,-50,-54) if t>=9 else (0,27.6,-67))
    shift=v-q@v
    if t<=14:
        y=8-120+20*t+shift.y
        dz=shift.z
    else:
        y=curve(t,[(14,130.5,11),(15.38,140.4,0),(17,108,-37),(19,21,-52),(21,-75,-38),(22.8,-113,0),(24,-100.8,15.8)])
        dz=curve(t,[(14,18.5,3.1),(16,49,10),(17.25,55,0),(19,47,-10),(21,26,-10),(23,10,-6),(24,3.66,-.97)])
    sway=0 if t<14 else 7*sin((t-14)*pi/10)**2
    return Vector((s*(32+sway),y,67+dz)),q,rx(toe)
def solveLeg(n1,n2,base,goal,s):
    a=restaxis(n1);b=restaxis(n2);offset=goal-base
    unit=offset.normalized()
    dist=min(offset.length,a.length+b.length-.025)
    projected=(a.length_squared-b.length_squared+dist**2)/(2*dist)
    axis=Vector((.105*s,-1,0))
    axis=(axis-unit*axis.dot(unit)).normalized()
    joint=base+unit*projected+axis*math.sqrt(max(a.length_squared-projected**2,0))
    if dist<offset.length-.05:print('Reach clamp',n1,offset.length-dist)
    return a.rotation_difference(joint-base),b.rotation_difference(goal-joint)
def author(f):
    t=f-1;theta=2*pi*t/24
    wave=sin(theta-.09);lead=cos(theta-.10)
    lift=cos(theta*2-.56)
    D={'Root':Quaternion()}
    D['Hips']=rz(-6.3*lead)@ry(-2.35*wave)@rx(-.35+.71*sin(2*theta))
    offset=Vector((11.3*wave,1.7*sin(theta*2),-13.2-7.73*lift))
    center=resthead('Hips')+offset
    D['Spine']=rz(-1.42*cos(theta-.25))@ry(-1.13*wave)@rx(2.7+.8*lift)
    D['Chest']=rz(6.45*cos(theta-.32))@ry(1.48*wave)@rx(3.4-.68*sin(2*theta))
    D['Neck']=rz(3*cos(theta-.46))@rx(1.9)
    D['Head']=rz(-.95*lead)@ry(-.54*wave)@rx(.37-.73*sin(2*theta-.22))
    D['Chignon']=D['Head']@rx(2.1*sin(theta*2-.63))
    D['Hawser']=D['Hips']@rx(-10.15+8.8*cos(theta+.53))@ry(-3.82-1.1*sin(theta+.4))
    D['Spyglass']=D['Hips']@rx(-6.5-5.5*cos(theta+.49))@ry(1.4-.6*cos(theta-.4))
    D['Whistle']=D['Chest']@ry(5.1*sin(theta-.32))@rx(-1.3-1.7*sin(theta*2))
    for s,L in [(1,'.L'),(-1,'.R')]:
        time=(t+(12 if s<0 else 0))%24
        ph=time*pi/12
        hip=center+D['Hips']@(resthead('Thigh'+L)-resthead('Hips'))
        goal,dfoot,dtoe=footpath(time,s)
        D['Thigh'+L],D['Shin'+L]=solveLeg('Thigh'+L,'Shin'+L,hip,goal,s)
        D['Foot'+L]=dfoot
        D['Toe'+L]=dtoe
        D['TailFront'+L]=D['Hips']@rx(-5.8-6.6*cos(ph-.12)-1.45*sin(2*ph)-8.7*max(0,cos(ph+.88))**2)@ry(s*(1.65*sin(ph-.66)-2.3*max(0,cos(ph+.83))**2))
        D['TailBack'+L]=D['Hips']@rx(8.7-7.6*cos(ph-1.02))@ry(-1.75*s*cos(ph-.64))
        D['Scarf'+L]=D['Chest']@rx(-.3-1.16*sin(theta*2-.8))@ry(1.17*wave)
        D['Wisp'+L]=D['Head']@ry(4.5*sin(theta-.94))@rx(5*sin(theta*2-.62))
        armSwing=cos(ph-.24)
        D['Clavicle'+L]=D['Chest']@rz(s*1.23*armSwing)
        D['UpperArm'+L]=rx(12.7*armSwing+4)@ry(s*(3.13-.85*sin(ph)+2.9*cos(ph-.08)**4))
        D['Forearm'+L]=rx(17.2*cos(ph-.06)-10.4)@ry(s*(4.32-1.25*sin(ph)-1.25*sin(ph)**2+1.27*cos(ph-.1)**4))
        H=rx(15.8*armSwing-8.5)@rz(-s*(71+4*armSwing))@ry(s*21.45)
        D['Hand'+L]=H
        for j,n in enumerate(['Index','Middle','Ring','Little','Thumb']):
            q=H
            for kk in range(1,4):
                if j==4:q=q@ry(s*14.9)@rz(-s*6.2)
                else:
                    if kk==1:q=q@ry(s*[16,5,-5,-13][j])
                    q=q@Quaternion(Vector((.932,0,.362*s)),math.radians(-[12+j*2,19+j*1.8,11+j][kk-1]-1.4*wave))
                D[n+'.0'+str(kk)+L]=q
    for name,q in D.items():
        pb=rig.pose.bones[name]
        parent=D.get(pb.parent.name,Quaternion()) if pb.parent else Quaternion()
        basis=qrest(name)
        local=basis.inverted()@parent.inverted()@q@basis
        if local.w<0:local.negate()
        pb.rotation_mode='QUATERNION';pb.rotation_quaternion=local.normalized()
        if name=='Hips':
            pb.location=basis.inverted()@(offset*scale)
            pb.keyframe_insert('location',frame=f,group=name)
        if name!='Root':pb.keyframe_insert('rotation_quaternion',frame=f,group=name)
for frame in range(1,26):author(frame)
act=rig.animation_data.action
act.name='Walk'
for layer in act.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
rig['Walk speed (m/s)']=1.056
rig['Loop']='24 fps | 1–25 • endpoint repeated'
scene.frame_set(1)
