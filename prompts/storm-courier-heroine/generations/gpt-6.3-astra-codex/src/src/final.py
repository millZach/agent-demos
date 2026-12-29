# Rig the painted mesh and construct a baked FK walk from analytic contact poses.
from math import sqrt,atan2
from mathutils import Euler
from collections import OrderedDict
spec=OrderedDict()
def bone(n,h,t,parent=None,group='Body'):
    spec[n]=(Vector(coord(h)),Vector(coord(t)),parent,group)
def sign(s):return '.L' if s==1 else '.R'
def V(p):return Vector(coord(p))
def dV(x,y,t):return Vector([x*scale,y*scale,-t*scale])
bone('Root',(0,0,866),(0,-92,866),None,'Root')
bone('Hips',(0,7,397),(0,6,320),'Root')
bone('Spine',(0,6,320),(0,5,249),'Hips')
bone('Chest',(0,5,249),(0,6,176),'Spine')
bone('Neck',(0,6,176),(0,7,137),'Chest')
bone('Head',(0,7,137),(0,12,52),'Neck')
for s in [1,-1]:
    suf=sign(s)
    bone('Clavicle'+suf,(s*9,5,186),(s*55,6,204),'Chest','Arms')
    bone('UpperArm'+suf,(s*55,6,204),(s*99,8,294),'Clavicle'+suf,'Arms')
    bone('Forearm'+suf,(s*99,8,294),(s*145,-6,384),'UpperArm'+suf,'Arms')
    bone('Hand'+suf,(s*145,-6,384),(s*156,-8,430),'Forearm'+suf,'Arms')
    for digit,a,b,c in [('Thumb',(166,-12,405),(179,-16,413),(191,-18,416)),('Index',(167,-9,427),(179.7,-11,443),(189.4,-13,452)),('Middle',(159,-9,430),(167,-10.5,451),(173.4,-12.9,463.5)),('Ring',(151,-8,431),(153,-9.6,453),(155,-11.7,465.56)),('Little',(143,-8,430),(140,-10,449),(139,-12,461.45))]:
        def mir(q):return (q[0]*s,q[1],q[2])
        bone(digit+'.01'+suf,mir(a),mir(b),'Hand'+suf,'Digits')
        bone(digit+'.02'+suf,mir(b),mir(c),digit+'.01'+suf,'Digits')
    bone('Thigh'+suf,(s*38,7,397),(s*62,1,596),'Hips','Legs')
    bone('Shin'+suf,(s*62,1,596),(s*78,15,801),'Thigh'+suf,'Legs')
    bone('Foot'+suf,(s*78,15,801),(s*82,-36,851),'Shin'+suf,'Legs')
    bone('Toe'+suf,(s*82,-36,851),(s*86,-72,855),'Foot'+suf,'Legs')
bone('Braid.01',(41,3,134),(40,-32,178),'Head','Gear')
bone('Braid.02',(40,-32,178),(44,-44,219),'Braid.01','Gear')
bone('Braid.03',(44,-44,219),(45,-46,252),'Braid.02','Gear')
bone('Tassel',(45,-46,252),(44,-46,287),'Braid.03','Gear')
bone('Satchel',(-74,5,357),(-89,5,441),'Hips','Gear')
rig=bpy.data.armatures.new('Heroine • skeleton')
arm=bpy.data.objects.new('Heroine',rig)
scene.collection.objects.link(arm)
ctx=bpy.context;ctx.view_layer.objects.active=arm;arm.select_set(True)
rig.display_type='STICK';arm.show_in_front=True
bpy.ops.object.mode_set(mode='EDIT')
for name,(h,t,par,group) in spec.items():
    b=rig.edit_bones.new(name);b.head=h;b.tail=t
    if par:
        b.parent=rig.edit_bones[par]
        if (b.head-b.parent.tail).length<1e-5:b.use_connect=True
    b.align_roll(Vector([0,-1,0]) if abs((t-h).normalized().y)<.97 else Vector([0,0,1]))
bpy.ops.object.mode_set(mode='OBJECT')
for name,(h,t,par,group) in spec.items():
    coll=rig.collections.get(group) or rig.collections.new(group)
    coll.assign(rig.bones[name])
    rig.bones[name].color.palette={'Arms':'THEME04','Legs':'THEME04','Body':'THEME03','Gear':'THEME09','Digits':'THEME05','Root':'THEME10'}[group]
    arm.pose.bones[name].rotation_mode='QUATERNION'
for obj in obs:
    for vg in obj.vertex_groups:
        assert vg.name in spec,vg.name
    obj.parent=arm
    mod=obj.modifiers.new('Skin','ARMATURE');mod.object=arm
# FK transforms are constructed in world space and written as local quaternions.
def R(a,ax):return Matrix.Rotation(radians(a),3,ax)
def X(a):return R(a,'X')
def Y(a):return R(a,'Y')
def Z(a):return R(a,'Z')
def clamp(x):return min(1,max(x,0))
def sm(x):x=clamp(x);return x*x*(3-2*x)
def ease(x):x=clamp(x);return x*x*x*(10+x*(-15+x*6))
def herm(u,keys):
    for i in range(len(keys)-1):
        a,v=keys[i];b,w=keys[i+1]
        if u<=b:return v+(w-v)*sm((u-a)/(b-a))
    return keys[-1][-1]
def length(n):
    h,t=spec[n][:2];return (t-h).length
def align(v,w):return v.rotation_difference(w).to_matrix()
scene.frame_start=1;scene.frame_end=33;scene.render.fps=30
scene.render.fps_base=1
rots={name:rig.bones[name].matrix_local.to_3x3() for name in spec}
prev={}
sole_pts=[v.co.copy()-spec['Foot.L'][0] for ob in obs if ob.name.endswith('Lug soles') for v in ob.data.vertices if v.co.x>0]
def walk(frame):
    phase=((frame-1)%32)/32
    th=2*pi*phase
    sway=sin(th-.13);swing=cos(th)
    # A light vertical spring, with the low point just after heel strike.
    drop=15.8+8.8*cos(2*th-.96)
    offset=dV(12.8*sway,1.55*sin(2*th-.82),drop)
    m={'Root':X(0)}
    m['Hips']=Z(-6.35*swing)@Y(-2.25*sway)@X(-.6+.7*sin(2*th))
    m['Spine']=Z(-1.7*cos(th-.3))@Y(1.55*sway)@X(1.2*sin(2*th-.4)+1.2)
    chest=m['Chest']=Z(5.2*cos(th-.2))@Y(2.65*sin(th+.21))@X(.9+1.15*sin(2*th-.62))
    m['Neck']=Z(2*cos(th-.4))@Y(1.3*sway)@X(.52*sin(2*th-.3)-1.7)
    m['Head']=Z(-1.4*sin(th-.6))@Y(.67*sin(th-.8))@X(.87*cos(2*th-1.3)-.9)
    m['Braid.01']=Z(8.2*cos(th-.25))@Y(1.65*sway-.7)@X(-3.7+.8*sin(2*th-.45))
    m['Braid.02']=chest@Y(3.3*sin(th-.8))@X(-.7+1.15*sin(2*th-.88))
    m['Braid.03']=chest@Y(4.2*sin(th-1.2))@X(1.7*sin(2*th-1.05)-.75)
    m['Tassel']=chest@Y(7.4*sin(th-1.82))@X(3.4*sin(2*th-1.5))
    m['Satchel']=m['Hips']@X(3.4*cos(th-.89)+.3)@Y(-1.2+.85*cos(th-1))
    for s in [1,-1]:
        suf=sign(s)
        # Shoulder swing opposes forward travel of same-side leg
        u=(phase+(0 if s>0 else .5))%1.0
        a=u*2*pi
        m['Clavicle'+suf]=chest@Z(1.1*cos(th-.1))
        pitch=14.3*cos(a-.16)+5.3
        inward=11.6 if s>0 else 3.2
        upper=X(pitch)@Y(s*(inward-(3.6 if s>0 else 3.1)*sin(a)**2))@Z(2.1*cos(th))
        m['UpperArm'+suf]=upper
        bend=-10+5*cos(a-.63)
        low=X(pitch+bend+8.5)@Y(s*(inward+(.92 if s==1 else .1)-(1.8 if s==1 else .73)*sin(a)**2))
        fore='Forearm'+suf
        axis=(spec[fore][1]-spec[fore][0]).normalized()
        m[fore]=low@R(31*s,axis)
        hand=m['Hand'+suf]=X(pitch+bend-2.5*sin(a))@Y(s*(-3.2+1.3*sin(a)))@Z(-s*(73+4*sin(a)))@Y(13*s)
        for dig,turn,curl in [('Little',-18,27),('Ring',-4,24),('Middle',7,21),('Index',18,15),('Thumb',14,9)]:
            q=hand@X(-curl*.55-2*sin(a))@Y(turn*s)
            m[dig+'.01'+suf]=q;m[dig+'.02'+suf]=q@X(-.72*curl)
        # Contact foot rotates about the heel or ball before toe-off, with a smooth swing.
        thigh,shin,foot,toe=[n+suf for n in ['Thigh','Shin','Foot','Toe']]
        pitch=herm(u,[(0,-11),(.098,0),(.375,0),(.5,14),(.644,38),(.812,7),(.929,-.3),(1,-11)])
        roll=X(pitch)
        dy=15-131+534*(u-ease((u-.56)/.44))
        pivot=dV(0,31 if pitch<0 else -68,65)
        bend=pivot-roll@pivot
        lift=herm(u,[(0,0),(.568,0),(.72,28),(.853,21),(.924,15),(1,0)])
        bend.z=-min((roll@point).z for point in sole_pts)-65*scale
        target=V((s*(38+8.4*sm((u-.56)/.13)*sm((1-u)/.17)),dy,801-lift))+bend
        hip=spec['Hips'][0]+offset+m['Hips']@(spec[thigh][0]-spec['Hips'][0])
        line=target-hip
        L=length(thigh);l=length(shin)
        d=min(L+l-.0002,line.length);n=line.normalized()
        z=(d*d+L*L-l*l)/(2*d)
        pole=Vector((.156*s,-1,0));pole=(pole-n*pole.dot(n)).normalized()
        knee=n*z+pole*sqrt(max(0,L*L-z*z))
        m[thigh]=align(spec[thigh][1]-spec[thigh][0],knee)
        m[shin]=align(spec[shin][1]-spec[shin][0],line-knee)
        m[foot]=roll;m[toe]=roll
        if line.length>d+.001:print('Reach',frame,s,(line.length-d)/scale)
    for n,(_,_,par,_) in spec.items():
        pb=arm.pose.bones[n];rest=rots[n]
        local=(rest.inverted()@(m[par].inverted() if par else X(0))@m[n]@rest).to_quaternion()
        if n in prev and prev[n].dot(local)<0:local.negate()
        prev[n]=local.copy()
        pb.rotation_quaternion=local
        if n=='Hips':
            pb.location=rest.inverted()@offset
            pb.keyframe_insert('location',frame=frame,group=n)
        if n!='Root':pb.keyframe_insert('rotation_quaternion',frame=frame,group=n)
for k in range(1,34):walk(k)
action=arm.animation_data.action
action.name="Walk"
action.use_fake_user=True
action.use_cyclic=True
for layer in action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for key in fc.keyframe_points:key.interpolation='LINEAR'
scene.frame_set(1)
arm.select_set(False)
ctx.view_layer.update()
print('Rig',len(rig.bones),'bones')
def gait(prefix,angles=(0,90,180,-40),frames=(1,5,9,13,17,21,25,29)):
    for angle in angles:
        for frame in frames:
            scene.frame_set(frame)
            render(f'{prefix}{angle}_{frame}',angle,0,450,918,388,866)
    scene.frame_set(1)
if 'check' in arg:exec(open('src/diagnose.py').read())
if 'walk' in arg:
    cycles_cull()
    gait('walk')
    for a,frame in [(0,1),(-89,9),(40,17),(160,25),(-39,10),(96,3)]:
        scene.frame_set(frame)
        render(f'clip{a}_{frame}',a,3,289,458,764,1068)
    sys.exit(0)
if 'export' in arg:exec(open('src/deliver.py').read())
