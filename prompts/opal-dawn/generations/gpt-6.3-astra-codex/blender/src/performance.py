"""Portrait pose and optional seamless arc, all editable FK on named joints."""
from atelier import *
def turn(x=0.,y=0.,z=0.):
    return Euler((radians(x),radians(y),radians(z)),'XYZ').to_quaternion()
def restbone(rig,name): return rig.data.bones[name].matrix_local.to_3x3().to_quaternion()
class Pose:
    def __init__(self,arm):
        self.arm=arm
        self.pb=arm.pose.bones
        self.world={}
    def inherited(self,name):
        par=self.pb[name].parent
        while par is not None:
            if par.name in self.world: return self.world[par.name]
            par=par.parent
        return Quaternion()
    def set(self,name,q):
        rot=restbone(self.arm,name)
        b=self.pb[name];b.rotation_mode='QUATERNION'
        b.rotation_quaternion=rot.inverted() @ self.inherited(name).inverted() @ q @ rot
        self.world[name]=q
        return q
    def vector(self,name,u,z=None):
        d=unit(u)
        r=restbone(self.arm,name)
        par=self.inherited(name)
        if z is None:
            q=(par @ r @ Y).rotation_difference(d) @ par
        else:
            o=perp(d,V(z))
            basis=Matrix((d.cross(o),d,o)).transposed()
            q=basis.to_quaternion() @ r.inverted()
        return self.set(name,q)
    def key(self,frame):
        for name,q in self.world.items():
            b=self.pb[name]
            if b.rotation_quaternion.w<0: b.rotation_quaternion.negate()
            b.keyframe_insert('rotation_quaternion',frame=frame,group=name)
        self.pb['Root'].keyframe_insert('location',frame=frame,group='Root')
def arabesque(p,phase=0,open_arms=False):
    st=sin(phase);ct=cos(phase);lift=(1-ct)*.5
    hip=turn(-1+1.7*st,-6.6+3.8*st,5.-5*st)
    waist=turn(-2.6,12.8-5.0*st,12.+8*st)
    chest=turn(-2.8+2*st,13.8-4.*st,26.-11.*lift)
    head=turn(-4.4+4*lift,-14+8.2*lift,6.0+9.*st)
    p.set('Root',Quaternion())
    p.pb['Root'].location=(-.021+(.03 if open_arms else .018)*st,.008*lift,.0)
    p.set('Pelvis',hip);p.set('Waist',waist)
    p.set('Spine',turn(-4,18.7-6.5*st,15.-14*lift))
    p.set('Chest',chest)
    p.set('Neck',turn(-4.,-5.2+4.6*lift,11.+4.*st))
    p.set('Head',head)
    p.pb['Head'].scale=(1.047,)*3
    for sg,side in SIDES:
        S='.'+side
        p.set('Clavicle'+S,chest @ turn(-1,sg*1.*st,0))
        arm=unit((-.579-.09*lift,-.13-.23*lift,-.81+.1*lift)) if sg<0 else unit((-.12+.145*lift,.44-.32*lift,-.8899))
        fore=unit((-.384+.37*lift,-.34-.29*lift,.874-.15*lift)) if sg<0 else unit((.500-.08*lift,-.8548-.09*st,.1398+.23*lift))
        if open_arms and sg>0:
            # Show the arm in the moving study even when it is foreshortened.
            arm=unit((-.041+.052*lift,.401-.105*lift,-.878))
            fore=unit((.366-.14*lift+.032*st,-.925,.086+.205*lift))
        upperQ=p.vector('UpperArm'+S,arm)
        foreQ=p.vector('Forearm'+S,fore)
        p.set('ElbowHalf'+S,upperQ.slerp(foreQ,.5))
        # The hand rolls from the forearm. The copied rotations carry the wrist through
        # three intermediate joint frames from Mesh Wizard.
        aim=unit((.439+.33*lift,-.394-.22*lift,.808-.25*lift)) if sg<0 else unit((.768+.07*st,-.178-.14*lift,-.615+.37*lift))
        if open_arms and sg>0: aim=unit((.725+.046*st,-.36-.16*lift,-.585+.36*lift))
        dorsal=Quaternion(aim,(-1.033+.12*st if sg<0 else -1.0+.12*st))@perp(aim,-Y)
        # Split forearm roll over the long bones before adding the hand. This
        # avoids concentrating extreme pronation into the short wrist loops.
        bridge=aim.rotation_difference(fore) @ Matrix((aim.cross(dorsal),aim,dorsal)).transposed().to_quaternion()
        z=restbone(p.arm,'Hand'+S)@Z
        t0,t1=foreQ@z,bridge@Z
        twist=atan2(fore.dot(t0.cross(t1)),t0.dot(t1))
        if sg<0 and twist>1.9: twist-=TAU
        upperQ=p.set('UpperArm'+S,Quaternion(arm,.17*twist)@upperQ)
        foreQ=p.set('Forearm'+S,Quaternion(fore,.65*twist)@foreQ)
        p.set('ElbowHalf'+S,upperQ.slerp(foreQ,.5))
        p.vector('Hand'+S,aim,dorsal)
        radial=sg*aim.cross(dorsal)
        # Cumulative flexion is measured at each finger joint separately. The
        # portrait has four clearly exposed tips and a fifth turning into depth.
        hand_keys=([(29,6,27,48),(10,-4,14,32),(-1,15,42,64),(-10,24,52,82),(-16,24,65,97)]
                   if sg<0 else [(26,-1,9,15),(-2,-7,-1,13),(7,18,37,56),(15,31,68,85),(13,45,77,92)])
        for j,(name,angles) in enumerate(zip(('Thumb','Index','Middle','Ring','Little'),hand_keys)):
            spread=radians(angles[0]+2*st)
            fwd=unit(aim*cos(spread)+radial*sin(spread))
            flex=-dorsal
            if j==0: flex=unit(flex-.27*radial)
            for k in (1,2,3):
                f=radians(angles[k]+k*(st*2.5+5.*sin((j-2)*.61)*lift))
                u=fwd*cos(f)+flex*sin(f)
                nb=f'{name}{k}'+S
                rot=p.vector(nb,u)
                back=-(rot @ restbone(p.arm,nb) @ Z)
                goal=perp(u,-Y)
                angle=atan2(u.dot(back.cross(goal)),back.dot(goal))
                limit=radians((9. if sg<0 else ((30. if j==4 else 23.) if j>=3 else 13.)) if k>1 else ((22. if j==4 else 17.) if sg>0 and j>=3 else 7.))
                p.set(nb,Quaternion(unit(u),clamp(angle,-limit,limit)) @ rot)
        p.vector('Thigh'+S,(.095-.118*sg+.012*st,.108 if sg>0 else -.242,-1.))
        p.vector('Shin'+S,(.012+.03*sg,.13 if sg>0 else .043,-1.))
        p.set('Foot'+S,turn(5.2 if sg>0 else .3,0,sg*9.5))
        if 'Skirt'+S in p.pb: p.set('Skirt'+S,hip @ turn(1.,-sg*lift*3.6,0))
        if 'Ribbon.'+str(1 if sg<0 else 2) in p.pb:
            name='Ribbon.'+str(1 if sg<0 else 2)
            p.set(name,head @ turn(3.*st,sg*4.3*lift,0))
    if 'Skirt.Front' in p.pb:
        p.set('Skirt.Front',hip @ turn(-2.*st,0.,0))
        p.set('Charm.Brooch',hip)
        p.pb['Charm.Brooch'].location=(0,0,0)
        p.set('Skirt.Back',hip @ turn(-1.3*st,0.,0))
    if 'Pony.00' in p.pb:
        p.set('Tie.Crown',head)
        p.pb['Tie.Crown'].location=(0,0,0)
        for i in range(8):
            f=smooth(0,2,i)
            q=head.slerp(turn(0,0,6),f)
            q=q @ turn(2.2*sin(phase-.35*i),(.9+.31*i)*(sin(phase-.6*i)+sin(.6*i)),2.3*st)
            p.set(numbered(i,'Pony'),q)
    if 'Wing.L' in p.pb:
        for sg,side in SIDES:
            q=turn(0,-sg*3.5*st,sg*(5*st+6*lift))
            p.set('Wing.'+side,q)
            p.set('Quill.Secondary.'+side,q)
            p.set('Wing.Arc.'+side,q @ turn(0,-sg*5.6*st,sg*2.5*lift))
            p.set('Wing.Tip.'+side,q @ turn(0,-sg*(9.6*st+5.7*lift),sg*7.5*lift))
def reverse_pose(p):
    """A separate looking-back pose. Wing secondaries fan upwards for the extended hands."""
    p.set('Root',Quaternion())
    p.pb['Root'].location=(0.,0.,0.)
    p.set('Pelvis',turn(1,-2.5,3.))
    p.set('Waist',turn(1,4.2,6.))
    p.set('Spine',turn(0,2.0,10.))
    p.set('Chest',turn(2,-11.5,12.))
    p.set('Neck',turn(5,22.,57.))
    head=turn(13.,-6.,112.)
    p.set('Head',head)
    p.pb['Head'].scale=(1.047,)*3
    if 'Tie.Crown' in p.pb:
        p.set('Tie.Crown',head @ turn(-3.,0,108))
        p.pb['Tie.Crown'].location=restbone(p.arm,'Tie.Crown').inverted() @ V((.035,.015,-.018))
        p.set('Ribbon.1',head @ turn(18.,-8.,-143))
        p.set('Ribbon.2',head @ turn(22.,-10.,-151))
    if 'Charm.Brooch' in p.pb:
        p.set('Charm.Brooch',p.world['Pelvis'] @ turn(0,0,103))
        p.pb['Charm.Brooch'].location=restbone(p.arm,'Charm.Brooch').inverted() @ V((-.003,.110,.0))
    for sg,side in SIDES:
        S='.'+side
        p.set('Clavicle'+S,p.world['Chest'] @ turn(0.,-3.2 if sg>0 else 1.1,0.))
        if sg>0:
            ad=unit((.383,.653,-.65));fd=unit((.311,.728,.611))
            h=unit((-.592,.378,.712))
            spin=-.958
            key=[(-2,5,35,61),(16,19,60,92),(9,22,48,78),(0,21,32,57),(-16,-1,10,26)]
        else:
            ad=unit((-.15,.28,-.9482));fd=unit((-.3989,.6714,-.6246))
            h=unit((-.222,-.128,-.967))
            spin=.009
            key=[(10,23,44,54),(0,11,24,30),(-6,13,32,42),(-18,18,46,50),(-27,25,47,56)]
        dorsal=Quaternion(h,spin)@perp(h,Y)
        hand_basis=Matrix((h.cross(dorsal),h,dorsal)).transposed().to_quaternion()
        upper=p.vector('UpperArm'+S,ad)
        fore=p.vector('Forearm'+S,fd)
        ideal=h.rotation_difference(fd) @ hand_basis @ restbone(p.arm,'Hand'+S).inverted()
        z=restbone(p.arm,'Hand'+S)@Z
        t0,t1=fore@z,ideal@z
        twist=atan2(fd.dot(t0.cross(t1)),t0.dot(t1))
        upper=p.set('UpperArm'+S,Quaternion(ad,twist*.24)@upper)
        fore=p.set('Forearm'+S,Quaternion(fd,twist*.73)@fore)
        p.set('ElbowHalf'+S,upper.slerp(fore,.5))
        p.vector('Hand'+S,h,dorsal)
        radial=sg*h.cross(dorsal)
        for j,(name,angles) in enumerate(zip(('Thumb','Index','Middle','Ring','Little'),key)):
            a=radians(angles[0])
            fwd=unit(h*cos(a)+radial*sin(a))
            flex=-dorsal if j else unit(-dorsal-.23*radial)
            for k in (1,2,3):
                f=radians(angles[k]);u=unit(fwd*cos(f)+flex*sin(f))
                nb=f'{name}{k}'+S
                rot=p.vector(nb,u)
                back=-(rot @ restbone(p.arm,nb) @ Z)
                goal=perp(u,Y)
                angle=atan2(u.dot(back.cross(goal)),back.dot(goal))
                limit=radians(11. if k>1 else 7.)
                p.set(nb,Quaternion(u,clamp(angle,-limit,limit))@rot)
        p.vector('Thigh'+S,(-.074*sg,.05 if sg<0 else -.18,-1.))
        p.vector('Shin'+S,(.014*sg,.11 if sg<0 else .23,-1.))
        p.set('Foot'+S,turn(3.5 if sg>0 else 0.,0.,sg*8.))
        if 'Skirt'+S in p.pb: p.set('Skirt'+S,p.world['Pelvis'])
        if 'Wing'+S in p.pb:
            q=turn(8.,-5.0*sg,-29.5*sg)
            # The raised left scapula glides with the arm so that the
            # lower feather tiers clear it while retaining their fan.
            p.set('Wing'+S,turn(9.,6.,-34.) if sg>0 else q)
            if sg>0:
                joint=p.world['Chest'] @ restbone(p.arm,'Wing'+S)
                p.pb['Wing'+S].location=joint.inverted() @ V((.008,-.017,.057))
            p.set('Wing.Arc'+S,q)
            p.set('Wing.Tip'+S,q @ turn(0,sg*1.5,0))
            p.set('Quill.Secondary'+S,turn(27.,-22.,-32.) if sg>0 else turn(21.5,-19.5*sg,-33*sg))
    if 'Skirt.Front' in p.pb:
        p.set('Skirt.Front',p.world['Pelvis'])
        p.set('Skirt.Back',p.world['Pelvis'])
    if 'Pony.00' in p.pb:
        for i in range(8):
            q=turn(-25.*smooth(5,2,i)+3.8*sin(.86*i),1.6*sin(i*.72)+5.*smooth(5.,2.,i),-8*smooth(3,0,i))
            p.set(numbered(i,'Pony'),q)
    bpy.context.view_layer.update()
def sweep_locks(p,phase=0.,idle=False):
    """Let the high ponytail pass in front of the curved wing root."""
    if 'Pony.00' not in p.pb: return
    k=smooth(.12,-.75,sin(phase-.09))
    dx,dy,dz=(-3.*k,7.6+7.8*k,16.+5.*k) if idle else (0.,7.,16.)
    for i in range(8):
        w=smooth(-1.,1.,i)*smooth(5.,2.,i)
        name=numbered(i,'Pony')
        p.set(name,p.world[name] @ turn(dx*w,dy*w,dz*w))
def dance(arm,hands):
    p=Pose(arm)
    arabesque(p,0)
    sweep_locks(p)
    bpy.context.view_layer.update()
    for name in ('UpperArm.L','Forearm.L','Hand.L','UpperArm.R','Forearm.R','Hand.R','Head'):
        b=arm.pose.bones[name]
        print(name,'head',tuple(round(x*1000,1) for x in b.head),'end',tuple(round(x*1000,1) for x in b.tail))
