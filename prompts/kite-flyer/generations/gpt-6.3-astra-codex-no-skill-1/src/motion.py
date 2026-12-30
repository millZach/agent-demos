import json
import numpy as np
from math import sqrt
from mathutils import Euler
handdata=json.load(open('work/hand.json'))
def rot(deg,axis):return Matrix.Rotation(rad(deg),3,axis)
def X(deg):return rot(deg,'X')
def Y(deg):return rot(deg,'Y')
def Z(deg):return rot(deg,'Z')
identity=Matrix.Identity(3)
C=Matrix.Diagonal(Vector((1,1,-1)))
def side(s):return '.L' if s>0 else '.R'
def mirror(s):return Matrix.Diagonal(Vector((s,1,1)))
def qalign(u,v):
    return Vector(u).rotation_difference(Vector(v)).to_matrix()
def axis_from_z(z,ref):
    z=Vector(z).normalized()
    x=Vector(ref).cross(z).normalized();y=z.cross(x).normalized()
    return Matrix((x,y,z)).transposed()
def fingers(R,s,state):
    a=side(s);H=R['Hand'+a];Q=mirror(s)@Matrix(handdata['Q'])
    def setrot(n,delta):R[n+a]=H@Q@delta@Q.transposed()
    for f in range(4):
        k=handdata['digits'][f]
        start=handdata['fan'][f]
        if state=='wide':spread=[-24,-8,6,21][f];b=[-6,2,3]
        elif state=='relax':spread=[-6,-1,1,5][f];b=[16-f*3.8,22-f*3.2,10-f*1.7]
        elif state=='walk':spread=[-5,-1,1,4][f];b=[35-f*3,43-f*1.8,18-f]
        elif state=='point' and f==3:spread=5;b=[-5,1,2]
        else:
            spread=[-3,-1,1,3][f];b=[82.7-f*.43,94.7-f*.23,62-f*.68]
        for j in range(3):
            setrot(k+str(j+1),Y(spread)@X(sum(b[:j+1]))@Y(-start))
    w=Vector((.39,-.44,.83)).normalized()
    p=axis_from_z(w,(.33,.93,.21))
    if state=='wide':
        dest=[(.66,-.44,.64),(.85,-.25,.50),(.81,-.1,.58)];twist=-18
    elif state=='sweep':
        dest=[(.76,-.6,.28),(.57,-.77,.37),(.05,-.78,.6)];twist=-72
    elif state=='fist':
        dest=[(.56,-.81,.16),(-.05,-.97,.36),(-.69,-.44,.655)];twist=-114
    elif state=='point':
        dest=[(.55,-.78,.31),(.18,-.79,.56),(-.21,-.50,.84)];twist=-87
    else:
        dest=[(.31,-.56,.76),(.15,-.49,.87),(-.11,-.12,.99)];twist=-34
    for j,d0 in enumerate(dest):
        setrot('Thumb'+str(j+1),qalign(w,d0)@p@Z(twist*[.29,.7,1][j])@p.transposed())
def handpose(state):
    R={}
    for s in [1,-1]:
        a=side(s);m=mirror(s)
        f={'wide':0,'fist':1,'point':2,'relax':3}[state]
        R['Arm'+a]=m@X([1,-2,6,-4][f])@Y([-3,-7,-5,-8][f])@m
        R['Forearm'+a]=m@X([12,17,32,8][f])@Y([1,0,6,-3][f])@m
        R['Hand'+a]=m@X([3,10,35,9][f])@Y([3,-1,8,-5][f])@Z([-5,-13,-21,-23][f])@m
        fingers(R,s,state)
    return R,Vector((0,0,0))
def newaction(name):
    if not rig.animation_data:rig.animation_data_create()
    ac=bpy.data.actions.new(name);ac.use_fake_user=True
    rig.animation_data.action=ac
    for p in rig.pose.bones:p.rotation_mode='QUATERNION';p.matrix_basis=Matrix.Identity(4)
    return ac
def actionkey(frame,R,offset,prior):
    for name in bones:
        p=rig.pose.bones[name];par=p.parent
        M=arm.bones[name].matrix_local.to_3x3()
        parent=R[par.name] if par else identity
        if name not in R:R[name]=parent
        q=(M.transposed()@C@parent.transposed()@R[name]@C@M).to_quaternion().normalized()
        if name in prior and q.dot(prior[name])<0:q.negate()
        prior[name]=q;p.rotation_quaternion=q
        p.keyframe_insert('rotation_quaternion',frame=frame,group=name)
        if name=='Hips':
            p.location=M.transposed()@C@offset*S
            p.keyframe_insert('location',frame=frame,group=name)
def actionswitch(ac,f=1):
    rig.animation_data.action=ac
    rig.animation_data.action_slot=ac.slots[0]
    scene.frame_end=int(ac.frame_range[1])
    scene.frame_set(f)
handsclip=newaction('Hands')
prev={}
for state,fr in [('wide',1),('fist',21),('point',41),('relax',61)]:
    handsclip.pose_markers.new(state.title()).frame=fr
    for k in (fr,fr+12):actionkey(k,*handpose(state),prev)
def timedkeys(fr,first,second):
    def smooth(x):
        x=min(1,max(0,x));return x*x*(3-2*x)
    f1=handpose(first)[0];f2=handpose(second)[0]
    sweep=handpose('fist')[0]
    for s in [1,-1]:fingers(sweep,s,'sweep')
    def local(R,name):
        p=rig.pose.bones[name]
        return (R.get(p.parent.name,identity).transposed()@R[name]).to_quaternion()
    for j in range(1,8):
        R={};t=j/8
        for name in f1:
            thumb=name.startswith('Thumb')
            finger=any(name.startswith(k) for k in handdata['digits'][:4])
            a,b=local(f1,name),local(f2,name)
            if thumb and fr in (13,33):
                pivot=.64 if fr==13 else .36
                mid=local(sweep,name)
                if t<pivot:a,b,v=a,mid,t/pivot
                else:a,b,v=mid,b,(t-pivot)/(1-pivot)
            elif finger and fr==13:v=t/.78
            elif finger and fr==33:v=(t-.22)/.78
            else:v=t
            R[name]=R.get(rig.pose.bones[name].parent.name,identity)@a.slerp(b,smooth(v)).to_matrix()
        actionkey(fr+j,R,Vector((0,0,0)),prev)
timedkeys(13,'wide','fist')
timedkeys(33,'fist','point')
timedkeys(53,'point','relax')
actionswitch(handsclip)


# Walk. Solve the knees analytically, with a rolling heel, toe and planted sole.
def restpoint(b,idx=0):
    return Vector(bones[b][idx])
def spline(points,t):
    j=0
    while j<len(points)-2 and t>points[j+1][0]:j+=1
    a,b,c,d=[Vector(points[i]) for i in (max(j-1,0),j,j+1,min(j+2,len(points)-1))]
    x=(t-b.x)/(c.x-b.x);m=(c-a)*((c.x-b.x)/(c.x-a.x));n=(d-b)*((c.x-b.x)/(d.x-b.x))
    return (2*x**3-3*x*x+1)*b+(-2*x**3+3*x*x)*c+(x**3-2*x*x+x)*m+(x**3-x*x)*n
footdata={}
for s in [-1,1]:
    a=side(s);ank=restpoint('Foot'+a)
    name,vs,ff,uu,ww=next(item for item in obj if item[0].startswith('06'))
    footdata[s]=[(Vector(v)-ank,w.get('Toe'+a,0)) for v,w in zip(vs,ww) if v[0]*s>0 and v[2]>729]
def feet(s,t):
    a=side(s);t=t%24
    # pitch and toe flex
    key=[(0,11,0,0),(2,0,0,0),(7,0,0,0),(9,-3,3,0),(11,-13,13,0),(12,-22,21,0),(13,-34,30,0),(14,-42,31,0),(15,-45,22,4),(16,-42,10,12),(18,-23,1,21),(20,-3,0,18),(22,11,0,10),(23,13,0,5),(24,11,0,0)]
    _,r,flex,lift=spline(key,t)
    L=Z(6*s);B=Z(-16*s)
    F=L@X(r)@B;T=L@X(r+flex)@B;base=L@B
    pivot=restpoint('Toe'+a)-restpoint('Foot'+a)
    off=(F-T)@pivot
    height=max(((F@p)*(1-f)+(off+T@p)*f).z for p,f in footdata[s])
    if t<15:
        ref=Vector((s*(-5 if t<4 else 20),25 if t<4 else -65,76))
        adjust=base@ref-(F@ref if t<4 else off+T@ref)
        y=-126+22*t+adjust.y;x=38*s+adjust.x
    else:
        _,y,x0=spline([(13,114,43),(14,122.5,44),(15,122,45),(16,104,46),(18,35,47),(20,-52,44),(22,-110,40),(23,-120,37.5),(24,-111,36.4)],t)
        x=s*x0
    return Vector((x,y,753-height-lift)),F,T
def walk(t,debug=False):
    R={};phase=2*pi*t/24
    c=cos(phase);w=sin(phase)
    offset=Vector((12*sin(phase+.10),0,4.2+6*cos(2*phase-.58)))
    R['Hips']=Z(-5.95*c)@Y(3.2*w)@X(-1.1)
    R['Spine']=Z(.65*c)@Y(-1.2*w)@X(-3)
    R['Chest']=Z(7.4*cos(phase-.18))@X(-4.3+.8*sin(phase*2))@Y(-1.6*w)
    R['Neck']=Z(3*c)@Y(-.7*w)@X(-1)
    R['Head']=Z(-1.4*sin(phase))@Y(-.7*w)@X(1.15+.95*sin(phase*2-.35))
    for s in [-1,1]:
        a=side(s);m=mirror(s)
        tau=(t+(12 if s<0 else 0))%24
        phi=phase+(pi if s<0 else 0)
        ankle,F,T=feet(s,tau)
        pelvis=restpoint('Hips')
        hip=pelvis+offset+R['Hips']@(restpoint('Thigh'+a)-pelvis)
        v=ankle-hip
        thigh=restpoint('Thigh'+a,1)-restpoint('Thigh'+a)
        shin=restpoint('Shin'+a,1)-restpoint('Shin'+a)
        pole=Vector((.12*s,-1,0))
        d=v.normalized();pole=(pole-d*pole.dot(d)).normalized()
        k=(v.length_squared+thigh.length_squared-shin.length_squared)/(2*v.length)
        if k>thigh.length-.06 and debug:print('limit',t,s,round(v.length-thigh.length-shin.length,2))
        knee=hip+d*min(k,thigh.length)+pole*sqrt(max(.08,thigh.length_squared-k*k))
        R['Thigh'+a]=qalign(thigh,knee-hip)@rot(-4*s,thigh)
        R['Shin'+a]=qalign(shin,ankle-knee)@rot(-7*s,shin)
        R['Foot'+a]=F;R['Toe'+a]=T
        # gear follows the belt with a delayed swing at its loops
        R['Pouch' if s>0 else 'Reel']=R['Hips']@X(2+10*max(0,cos(phi-.65)))@Y(3.4*s)
        R['Clavicle'+a]=R['Chest']@Z(2.6*c)
        # shoulder counter-swing and elbow follow-through
        swing=cos(phi-.21)
        ad=-11-21*swing
        bend=19-5*cos(phi-.50)+4*cos(2*phi+.15)
        clearance=(6*max(0,-sin(phi))**2 if s<0 else 0)
        R['Arm'+a]=m@X(ad)@Y(-10+.7*clearance+1.5*cos(2*phi))@rot(-18,Vector((41,3,74)))@m
        R['Forearm'+a]=m@X(ad+bend-12)@Y(-15+clearance+1.6*sin(phi))@rot(-60,Vector((49,-20,81)))@m
        R['Hand'+a]=m@X(ad+bend+2.6*sin(phi))@Y(14+clearance*.5)@Z(-87)@Matrix(handdata['Q']).transposed()@m
        fingers(R,s,'walk')
    return R,offset
walkclip=newaction('Walk')
prev={}
for t in range(25):actionkey(t+1,*walk(t,True),prev)
for k,n in [(1,'Left contact'),(7,'Passing'),(13,'Right contact'),(19,'Passing')]:
    walkclip.pose_markers.new(n).frame=k
actionswitch(walkclip)

