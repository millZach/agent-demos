from math import sin,cos,pi,sqrt,radians
from collections import defaultdict
arm=bpy.data.armatures.new('Gatewarden • skeleton')
rig=attach(bpy.data.objects.new('Ogre',arm))
for ob in bpy.context.selected_objects:ob.select_set(False)
rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
bonedef=model['bones']
for name,a,b,parent in bonedef:
    bb=arm.edit_bones.new(name)
    bb.head=pos(a);bb.tail=pos(b);bb.use_deform=name!='Root'
    if parent:
        bb.parent=arm.edit_bones[parent]
        if (bb.head-bb.parent.tail).length<.00001:bb.use_connect=True
bpy.ops.object.mode_set(mode='OBJECT')
arm.display_type='STICK'
arm.show_names=False
sets={c:arm.collections.new(c) for c in ['Body','Face','Hands','Feet','Equipment','Cloth']}
for b in arm.bones:
    n=b.name
    c='Body'
    if n.startswith(('Index','Middle','Ring','Little','Thumb')):c='Hands'
    if n.startswith(('Eye','Jaw','Lid','Brow')):c='Face'
    if n.startswith(('Ball','Toe')):c='Feet'
    if n.startswith('Hem'):c='Cloth'
    if n in ('Mantle','Keys','Guard','Lantern','Goatee','Tassel'):c='Equipment'
    sets[c].assign(b)
    b.color.palette={'Body':'THEME04','Face':'THEME03','Hands':'THEME05','Feet':'THEME05','Equipment':'THEME02','Cloth':'THEME01'}[c]
body.parent=rig
modifier=body.modifiers.new('Skin • four weights','ARMATURE')
modifier.object=rig;modifier.use_deform_preserve_volume=False
batches=defaultdict(list)
for j,i in enumerate(used):
    for name,w in model['weights'][i].items():
        batches[(name,round(w,6))].append(j)
for b in arm.bones:
    if b.use_deform:body.vertex_groups.new(name=b.name)
for (name,w),ii in batches.items():body.vertex_groups[name].add(ii,w,'REPLACE')
scene.render.fps=24
period=36
scene.frame_start=1;scene.frame_end=period
scene.render.fps_base=1
def rot(x=0,y=0,z=0):
    return mathutils.Euler((radians(x),radians(y),radians(z)),'XYZ').to_matrix().to_4x4()
def qrot(q):return q.to_matrix().to_4x4()
def vec(M):return M.to_3x3()
def translate(V):return Matrix.Translation(V)
def smooth(a,b,t):
    c=max(0,min(1,(t-a)/(b-a)));return c*c*(3-2*c)
def SS(s):return '.L' if s>0 else '.R'
def B(name):return arm.bones[name].head_local
def params(p,s):
    # Constant ground speed while in stance. Roll over the ball then lift the whole sole.
    t=2*pi*p
    y=-56+254*p
    x=s*108
    roll=18*smooth(.465,.597,p)
    h=639
    if p<=.585:
        ankle=pos((x,y,h))
        pivot=pos((x,y-90,674))
        return pivot+vec(rot(roll))@(ankle-pivot),roll,-roll
    u=(p-.585)/.415
    y-=254*smooth(0,1,u)
    x+=s*(11*sin(pi*u)**2)
    roll=18+6*sin(pi*u)**2-22*smooth(.23,.76,u)+4*smooth(.76,1,u)
    h=639-(90*sin(radians(18))+35*(cos(radians(18))-1))*(1-smooth(.04,.99,u))-40*sin(pi*u)**2
    y-=(90*(1-cos(radians(18)))+35*sin(radians(18)))*(1-smooth(.06,.99,u))
    return pos((x,y,h)),roll,-18*(1-smooth(.01,.61,u))
def solve(hip,ankle,s):
    sd=SS(s)
    length1=(B('Shin'+sd)-B('Thigh'+sd)).length
    length2=(B('Foot'+sd)-B('Shin'+sd)).length
    line=ankle-hip;d=line.length
    if d>length1+length2:
        print('Step reach exceeded by',round((d-length1-length2)/S,3))
    line.normalize()
    pole=Vector((.25*s,-1,0));pole=(pole-line*line.dot(pole)).normalized()
    a=(d*d+length1*length1-length2*length2)/(2*d)
    return hip+a*line+pole*sqrt(max(.00002,length1**2-a*a))
def animate(frame):
    p=((frame-1)%period)/period
    t=p*2*pi;C=cos(t);sn=sin(t)
    scene.frame_set(frame)
    change={}
    def put(n,R=None,absolute=False,loc=None):
        b=arm.bones[n];P=change[b.parent.name] if b.parent else Matrix.Identity(4)
        if R==None:R=Matrix.Identity(4)
        if not absolute:R=P.to_3x3().to_4x4()@R
        pt=B(n)
        m=translate(loc if loc is not None else P@pt)@R@translate(-pt)
        change[n]=m
        if n=='Root':return
        pb=rig.pose.bones[n]
        rest=b.matrix_local
        d=rest.inverted()@P.inverted()@m@rest
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=d.to_quaternion().normalized()
        pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
        if n=='Hips':
            pb.location=d.to_translation()
            pb.keyframe_insert(data_path='location',frame=frame,group=n)
    put('Root')
    sway=17.5*sin(t-.065)
    squat=16.5+5.4*cos(2*t-.92)
    put('Hips',rot(.78*sin(2*t-.4),-2.24*sn,-5.25*C),True,pos((sway,10-2.2*sin(2*t+.6),408+squat)))
    put('Spine',rot(-1.73+1*sin(2*t-1.02),-.12*sn,-1.25*cos(t-.46)),True)
    put('Chest',rot(-3.2+1.15*sin(2*t-1.43),1.65*sin(t-.58),4.05*cos(t-.18)),True)
    put('Neck',rot(-1.68+.9*sin(2*t-2),.95*sin(t-.83),2.2*cos(t-.36)),True)
    put('Head',rot(-.45+1.22*sin(2*t-2.48),.7*sin(t-.81),1.28*cos(t-.62)),True)
    put('Jaw',rot(-1.2+.72*sin(2*t-2.06)))
    put('Goatee',rot(3.2*sin(2*t-2.77)-1.8,3*cos(t-.34)))
    put('Tassel',rot(4.5*sin(2*t-3.17),2.6*cos(t-.84)))
    pitchByLeg={}
    for s in [-1,1]:
        sd=SS(s);f=(p+(0 if s==1 else .5))%1
        blink=smooth(21,23,frame)*(1-smooth(23,26,frame))
        put('Lid_Upper'+sd,rot(17.4*blink));put('Lid_Lower'+sd,rot(-11*blink))
        put('Brow'+sd,rot(-2.6*blink,.7*s*sin(2*t)))
        put('Clavicle'+sd,rot(1.4*s*cos(t+.15),s*.76*sin(2*t-.4),1.28*cos(t+.18)))
        swing=s*cos(t-.22)
        put('UpperArm'+sd,rot(12.8*swing+2.4,-s*(1.9+1.3*sin(t-.25)*s),-1.22*C))
        put('Forearm'+sd,rot(-4.1+3.1*s*cos(t-.76),s*.34,-s*1.3))
        put('Hand'+sd,rot(-2.2+3.14*s*cos(t-1.34),s*.8,s*(1.45+1.3*cos(t-.71))))
        for j,n in enumerate(('Index','Middle','Ring','Little','Thumb')):
            for k in range(1,4):
                curl=(3+j+1.25*s*cos(t-1.65))*(.62 if j==4 else 1)
                put(n+str(k)+sd,rot(curl,s*curl*.51,0))
        ankle,roll,toe=params(f,s)
        hip=change['Hips']@B('Thigh'+sd)
        knee=solve(hip,ankle,s)
        for n,c,a,b in [('Thigh','Shin',hip,knee),('Shin','Foot',knee,ankle)]:
            old=(B(c+sd)-B(n+sd)).normalized()
            put(n+sd,qrot(old.rotation_difference((b-a).normalized())),True)
        put('Foot'+sd,rot(roll),True)
        put('Ball'+sd,rot(toe))
        pitchByLeg[s]=min(0,math.degrees(math.atan2(knee.y-hip.y,hip.z-knee.z))+7.55)
    put('Mantle',rot(5.5*cos(t-.38),-1.8-.72*sin(2*t),.93*cos(t)))
    pa=change['Thigh.R'].to_quaternion().slerp(change['Shin.R'].to_quaternion(),.56)
    put('Guard',qrot(pa),True)
    put('Lantern',rot(-7.7+pitchByLeg[-1]*.88+3*cos(t-1.36),4.8+3.4*sin(t-.55),4.3*cos(t-.88)))
    put('Keys',rot(-3.7+pitchByLeg[1]*.82-3.7*cos(t-.98),-4.8+4*sin(t-.51),-9*cos(t-.93)))
    for i in range(12):
        a=i*pi/6
        s=sin(a);c=cos(a)
        kick=pitchByLeg[1 if s>=0 else -1]
        if c>.95:pitch=-6+3*sin(2*t-1.2)-3.1*cos(t-.86)
        elif c>.1:pitch=kick*.91-4.6+2.2*sin(t*2-1.7)
        elif c<-.95:pitch=6.75+3.8*sin(2*t-2.25)
        elif c<-.1:pitch=8.3+.25*kick+3*sin(t-.67)*s
        else:pitch=.63*kick-1.3
        put('Hem.%02d'%i,rot(pitch,-5.45*s+2.3*cos(t-.8),1.3*cos(t-.32)))
for frame in range(1,period+2):animate(frame)
act=rig.animation_data.action;act.name='Walk'
act.use_fake_user=True
for layer in act.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for key in curve.keyframe_points:key.interpolation='LINEAR'
for name,num in [('L • contact',1),('R • pass',10),('R • contact',19),('L • pass',28),('Repeat',37)]:
    scene.timeline_markers.new(name,frame=num)
scene.frame_set(1)
bpy.context.view_layer.update()
print('RIGGED',len(arm.bones),'bones',len(used),'used points')

