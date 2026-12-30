from mathutils import Euler
# A single FK skeleton. Locally solve the walking stride, then key the results on the deform bones.
ad=bpy.data.armatures.new('Lamplighter')
rig=bpy.data.objects.new('Vesper',ad);C.collection.objects.link(rig)
C.view_layer.objects.active=rig;rig.select_set(True);ad.display_type='OCTAHEDRAL'
bpy.ops.object.mode_set(mode='EDIT')
bones={};parents={};starts={};ends={}
def bone(name,a,b,parent=None):
    q=ad.edit_bones.new(name);q.head=world(a);q.tail=world(b)
    q.head_radius=.009;q.tail_radius=.005
    if parent:
        q.parent=bones[parent]
        if (q.parent.tail-q.head).length<1e-5:q.use_connect=True
    bones[name]=q;parents[name]=parent;starts[name]=V(a);ends[name]=V(b)
bone('Root',(0,0,793),(0,-55,793))
bone('Hips',(0,1,350),(0,1,277),'Root')
bone('Spine',(0,1,277),(0,0,214),'Hips')
bone('Chest',(0,0,214),(0,0,156),'Spine')
bone('Neck',(0,0,156),(0,0,119),'Chest')
bone('Head',(0,0,119),(0,-3,43),'Neck')
bone('Tail.01',(3,44,41),(9,73,111),'Head')
bone('Tail.02',(9,73,111),(12,70,165),'Tail.01')
bone('Tail.03',(12,70,165),(3,82,215),'Tail.02')
bone('Sash.01',(42,-47,314),(43,-57,373),'Hips')
bone('Sash.02',(43,-57,373),(43,-60,425),'Sash.01')
bone('Lamp',(-54,-41,321),(-65,-68,397),'Hips')
def mirrored(p,d):return V((p[0]*d,p[1],p[2]))
for d,side in [(1,'.L'),(-1,'.R')]:
    def bx(base,a,b,parent):
        bone(base+side,mirrored(a,d),mirrored(b,d),parent+side if parent not in ('Hips','Chest') else parent)
    bx('Clavicle',(7,1,169),shoulder,'Chest')
    bx('UpperArm',shoulder,elbow,'Clavicle')
    bx('Forearm',elbow,wrist,'UpperArm')
    bx('Roll',elbow.lerp(wrist,.5),wrist,'Forearm')
    bx('Hand',wrist,hp((0,0,30)),'Forearm')
    for i,name in enumerate(digits+['Thumb']):
        for j in range(3):
            bx(name+'.0'+str(j+1),hp(digitjoints[i][j]),hp(digitjoints[i][j+1]),name+'.0'+str(j) if j else 'Hand')
    bx('Thigh',(39,1,350),(57,-4,542),'Hips')
    bx('Shin',(57,-4,542),(76,6,744),'Thigh')
    bx('Foot',(76,6,744),(79,-44,787),'Shin')
    bx('Toe',(79,-44,787),(83,-73,788),'Foot')
    bx('Apron',(43,-18,331),(65,-62,554),'Hips')
    bx('Train',(43,20,331),(65,64,554),'Hips')
bpy.ops.object.mode_set(mode='OBJECT')
for ob in objs:
    for group_ in ob.vertex_groups:assert group_.name in ad.bones,group_.name
    ob.parent=rig
    md=ob.modifiers.new('Skin • Vesper','ARMATURE');md.object=rig
    md.use_deform_preserve_volume=False
for name,fn,color in [('Body',lambda k:'.' not in k and k!='Lamp','THEME04'),('Cloth and gear',lambda k:k.startswith(('Apron','Train','Tail','Sash','Lamp')),'THEME09'),('Left',lambda k:k.endswith('.L'),'THEME03'),('Right',lambda k:k.endswith('.R'),'THEME01')]:
    coll=ad.collections.new(name)
    for k in parents:
        if fn(k):coll.assign(ad.bones[k]);ad.bones[k].color.palette=color
pb=rig.pose.bones
ident=Matrix.Identity(3)
sflip=Matrix.Diagonal(V((1,1,-1)))
rest={k:b.matrix_local.to_3x3() for k,b in ad.bones.items()}
def rot(x=0,y=0,z=0):return Euler((radians(x),radians(y),radians(z)),'XYZ').to_matrix()
def aim(a,b):return V(a).rotation_difference(V(b)).to_matrix()
def turn(v,degrees):return Quaternion(V(v).normalized(),radians(degrees)).to_matrix()
def reflect(M,d):
    m=Matrix.Diagonal(V((d,1,1)));return m@M@m
def handmat():return Matrix([palx,paly,palz]).transposed()
PH=handmat()
def digitPose(mode):
    # absolute rest-space rotations measured from palm axes
    res={}
    for i in range(4):
        pts=digitjoints[i];dd=pts[1]-pts[0];angle=math.degrees(atan2(dd.x,dd.z))
        if mode=='Open':
            splay=[-25,-9,6,20][i]
            angles=[-7,-3,2]
        elif mode=='Fist' or (mode=='Point' and i<3):
            splay=[-1.5,-.55,.15,2.8][i]
            angles=[[78,98,62],[76,101,67],[76,99,71],[74,102,67]][i]
        elif mode=='Point':
            splay=6;angles=[-2,1,2]
        else:
            splay=[-6,-2,.5,4][i];angles=[[23,30,14],[20,24,12],[15,21,10],[11,14,7]][i]
        cumulative=0
        for j in range(3):
            cumulative+=angles[j]
            q=rot(y=splay)@rot(x=cumulative)@rot(y=-angle)
            res[digitname(i,j)[:-2]]=PH@q@PH.transposed()
    # oppose the thumb separately from the finger curl
    thumbtargets={
        'Open':[(.82,-.15,.61),(.77,-.07,.63),(.69,.03,.72)],
        'Fist':[(.37,-.895,.25),(-.50,-.824,.34),(-.83,.25,.56)],
        'Point':[(.33,-.89,.3),(-.61,-.735,.29),(-.75,.137,.65)],
        'Relax':[(.559,-.431,.715),(.211,-.31,.94),(-.135,-.15,.97)]}
    for j,vec in enumerate(thumbtargets[mode]):
        Q=aim(digitjoints[4][j+1]-digitjoints[4][j],vec)
        twist={'Fist':[-33,-68,-97],'Point':[-33,-68,-97],'Open':[0,0,0],'Relax':[-8,-15,-17]}[mode][j]
        res[digitname(4,j)[:-2]]=PH@turn(vec,twist)@Q@PH.transposed()
    return res
poses={mode:digitPose(mode) for mode in ['Open','Fist','Point','Relax']}
rig.animation_data_create()
def newaction(name):
    ac=bpy.data.actions.new(name);ac.use_fake_user=True
    rig.animation_data.action=ac
    for b in pb:b.matrix_basis=Matrix.Identity(4)
    return ac
def keyframe(data,f,location=(0,0,0),allbones=False):
    rotmap={}
    for k,parent in parents.items():
        prev=rotmap.get(parent,ident)
        D=data.get(k,prev);rotmap[k]=D
        if not allbones and k not in data:continue
        local=rest[k].transposed()@sflip@prev.transposed()@D@sflip@rest[k]
        q=local.to_quaternion().normalized()
        if q.dot(pb[k].rotation_quaternion)<0:q.negate()
        pb[k].rotation_quaternion=q
        pb[k].keyframe_insert('rotation_quaternion',frame=f,group=k)
    if allbones:
        pb['Hips'].location=rest['Hips'].transposed()@sflip@V(location)*S
        pb['Hips'].keyframe_insert('location',frame=f,group='Hips')
def finishaction(ac,a,b):
    ac.use_frame_range=True;ac.frame_start=a;ac.frame_end=b
    for fc in ac.layers[0].strips[0].channelbag(ac.slots[0]).fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
hands=newaction('Hands')
handkeys=[(0,'Open'),(12,'Open'),(20,'Fist'),(32,'Fist'),(40,'Point'),(52,'Point'),(60,'Relax'),(72,'Relax')]
for f,m in handkeys:
    hands.pose_markers.new(m+(' • hold' if f%20 else '')).frame=f
def handframe(f):
    for (start,A),(end,B) in zip(handkeys,handkeys[1:]):
        if start<=f<=end:break
    data={}
    accum={}
    for k,ra in poses[A].items():
        t=(f-start)/(end-start)
        if A=='Open' and B=='Fist':
            if k.startswith('Thumb'):t=clamp((t-.1)*1.1111)
            elif '.03' in k:t=clamp(t*1.13)
        if A=='Point' and B=='Relax' and not k.startswith('Thumb'):
            t=clamp((t-.2)*1.25)
        if A=='Point' and B=='Relax' and k.startswith('Thumb'):
            t=clamp(t*1.98)
        rb=poses[B][k]
        prev=k[:-1]+str(int(k[-1])-1)
        if prev in accum:
            ra=poses[A][prev].transposed()@ra
            rb=poses[B][prev].transposed()@rb
        step=ra.to_quaternion().slerp(rb.to_quaternion(),sstep(t)).to_matrix()
        accum[k]=accum.get(prev,ident)@step
        if A=='Point' and B=='Relax' and k=='Thumb.01':
            accum[k]=PH@rot(10.5*sin(pi*t),0,0)@PH.transposed()@accum[k]
        if A=='Fist' and B=='Point' and k=='Index.01':
            accum[k]=PH@rot(0,3.8*sin(pi*t),0)@PH.transposed()@accum[k]
        q=accum[k].to_quaternion()
        for d,side in [(1,'.L'),(-1,'.R')]:data[k+side]=reflect(q.to_matrix(),d)
    return data
for f in range(73):
    if f in [a for a,b in handkeys] or 12<f<20 or 32<f<40 or 52<f<60:keyframe(handframe(f),f,allbones=True)
finishaction(hands,0,72)
walk=newaction('Walk')
# Predict contact through the sole and solve a forward-pole two link chain
def solve(hip,target,a,b):
    m=target-hip
    v=m.normalized()
    z=clamp(m.length,abs(a-b)+.00001,a+b-.00002)
    length=(a*a-b*b+z*z)/(2*z)
    pole=V((0,-1,0));pole=(pole-v*pole.dot(v)).normalized()
    return hip+v*length+pole*sqrt(max(0,a*a-length*length)),hip+v*z
def walkframe(f):
    F=f%24;t=pi*F/12;data={}
    location=V((9.7*sin(t-.09),0,11.6+6.3*sin(2*t+.19)+2.9*cos(2*t)))
    data['Hips']=rot(.65,-2.7*sin(t),-4.7*cos(t));data['Spine']=rot(3,.86*sin(t),1.55*cos(t))
    data['Chest']=rot(3.8,-1.4*sin(t),5.8*cos(t-.11));data['Neck']=rot(2,-.38*sin(t),1*cos(t))
    data['Head']=rot(.33+.83*sin(2*t-.5),.72*sin(t-.5),-1.3*cos(t))
    data['Tail.01']=rot(-4+3.5*sin(2*t-.63),5.6*sin(t-.31),-1*cos(t))
    data['Tail.02']=rot(-5+5.1*sin(2*t-1.4),8.7*sin(t-1),-2*cos(t))
    data['Tail.03']=rot(-7+8*sin(2*t-1.85),12*sin(t-1.3),-3*cos(t))
    # keep hanging items clear of the hem
    data['Lamp']=data['Hips']@rot(7+6.6*cos(t-.52),-7+2.1*sin(t-.9),1)
    data['Sash.01']=data['Hips']@rot(6+4*cos(t-.4),2+3*sin(t),0)
    data['Sash.02']=data['Hips']@rot(8+6*cos(t-.6),2+3.7*sin(t-.4),0)
    knees={}
    for d,side in [(1,'.L'),(-1,'.R')]:
        # shoulders counter-swing, relaxed elbows and a distributed forearm roll
        c=d*cos(t-.035);q=d*sin(t-.035)
        upper=V((.438+.014*q,.325*c+.068,.94)).normalized()
        lower=V((.254+.019*q,.30*c-.26+.05*q,.93)).normalized()
        data['Clavicle'+side]=data['Chest']
        data['UpperArm'+side]=reflect(turn(upper,-12)@aim(elbow-shoulder,upper),d)
        fore=aim(wrist-elbow,lower)
        data['Forearm'+side]=reflect(turn(lower,-27)@fore,d)
        data['Roll'+side]=reflect(turn(lower,-77)@fore,d)
        hw=turn(lower,-79)@aim(palz,lower)@PH@rot(4-3*q,3+3*c,0)@PH.transposed()
        data['Hand'+side]=reflect(hw,d)
        for k,M in poses['Relax'].items():data[k+side]=reflect(hw@M,d)
        ph=(F+(12 if d<0 else 0))%24
        # ankle, toe pitch and lateral recovery
        samples=[(-3,-62,722,-4,40),(0,-110,739,12,36),(3,-55,744,0,36),(6,0,744,0,36),(9,55,744,0,36),(12,108,727,-14,36),
            (15,119,695,-36,41),(18,36,704,-24,42),(21,-62,722,-4,40),(24,-110,739,12,36),(27,-55,744,0,36)]
        _,y,h,pitch,width=spline(samples,3)[ph+3]
        if 0<=ph<=13:
            h=793-max((sin(radians(pitch))*v+cos(radians(pitch))*z for v,z in [(29,49),(-80,48.8),(-30,48.8),(10,49)]))
        hip=starts['Hips']+location+data['Hips']@(starts['Thigh'+side]-starts['Hips'])
        thigh=ends['Thigh'+side]-starts['Thigh'+side];shin=ends['Shin'+side]-starts['Shin'+side]
        knee,ankle=solve(hip,V((width*d,y,h)),thigh.length,shin.length)
        data['Thigh'+side]=aim(thigh,knee-hip)
        data['Shin'+side]=aim(shin,ankle-knee)
        data['Foot'+side]=rot(pitch,0,0)
        knees[d]=knee
    for d,side in [(1,'.L'),(-1,'.R')]:
        fwd=max(-knees[d].y,-knees[-d].y*.67,8)
        aft=max(knees[d].y,knees[-d].y*.57,4)
        data['Apron'+side]=rot(.247*fwd+1.6,1.9*d,-3.4*cos(t))
        data['Train'+side]=rot(-.26*aft-3.2,2.2*d,-3.4*cos(t))
    data['Lamp']=data['Hips']@rot(22.4+3.8*cos(t-2.75)-2.1*sin(2*t-.65),-2+1.5*sin(t),0)
    data['Sash.01']=data['Hips']@rot(24.5+4.2*sin(2*t+.35),1.2+1.7*sin(t),0)
    data['Sash.02']=data['Hips']@rot(26.5+6*sin(2*t-.6),1.2+2*sin(t-.4),0)
    return data,location
for f in range(25):
    dd,lo=walkframe(f);keyframe(dd,f,lo,True)
finishaction(walk,0,24)
walk.use_cyclic=True
for f,m in [(0,'L • strike'),(6,'L • pass'),(12,'R • strike'),(18,'R • pass'),(24,'Loop')]:
    walk.pose_markers.new(m).frame=f
def show(act,f):
    rig.animation_data.action=act
    for b in pb:b.matrix_basis=Matrix.Identity(4)
    sc.frame_set(int(f),subframe=f%1)
    C.view_layer.update()
sc.frame_start=0;sc.frame_end=24;show(walk,0)
print('Skeleton',len(pb),'actions',list(bpy.data.actions.keys()))
