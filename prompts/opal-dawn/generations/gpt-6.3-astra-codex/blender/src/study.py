"""Temporary articulation and collision study. Never modifies its input scene or character."""
from pathlib import Path
import sys,argparse
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from atelier import *
from actions import reset,finish,activate,expression,key_pose
from performance import turn,Pose,restbone
from look import render
import audit,night
p=argparse.ArgumentParser()
p.add_argument('asset',type=Path)
p.add_argument('--hands',type=Path,default=here/'hands')
p.add_argument('--out',type=Path,default=here.parent/'checks'/'exercise')
p.add_argument('--glb',action='store_true')
p.add_argument('--render',action='store_true')
p.add_argument('--fit',action='store_true')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(args.hands.resolve()))
import hands
out=args.out.resolve();out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(args.asset.resolve()))
scene=bpy.context.scene
rig=audit.active_arm()
objects.extend(audit.meshes())
if bpy.data.collections.get(night.NIGHT): night.show(scene,False)
scene.cycles.samples=2;scene.cycles.device='CPU'
scene.render.threads_mode='FIXED';scene.render.threads=2

def knees(p,s,side,offset,ankle):
    t='Thigh.'+side;k='Shin.'+side
    pelvis=rig.data.bones['Pelvis'].head_local
    hip=offset+pelvis+p.world['Pelvis']@(rig.data.bones[t].head_local-pelvis)
    down=ankle-hip
    a=rig.data.bones[t].length;b=rig.data.bones[k].length
    distance=clamp(down.length,abs(a-b)+.0002,a+b-.00002)
    y=unit(down)
    l=(a*a-b*b+distance*distance)/(2*distance)
    f=perp(y,V((s*.105,-1.,.0)))
    knee=hip+l*y+sqrt(max(0.,a*a-l*l))*f
    tq=p.vector(t,knee-hip,-Y)
    p.vector(k,ankle-knee,-Y)
    return tq
def frame(number,name,phase=0.):
    stride=sin(phase);beat=cos(phase)
    walk=name=='walk';run=name=='run';crouch=name=='crouch'
    raise_arms=name=='reach'
    twist=name=='twist'
    look=name=='look'
    grip=name=='fist'
    p=Pose(rig)
    for b in rig.pose.bones:
        if b.constraints: continue
        b.rotation_mode='QUATERNION'
        b.rotation_quaternion=Quaternion()
        b.scale=(1.,1.,1.);b.location=(0.,0.,0.)
    offset=V((-.024*stride if walk else 0.,.037 if crouch else 0.,
        -.15 if crouch else -.081 if run else -.028+.004*cos(2*phase) if walk else -.006))
    p.set('Root',Quaternion())
    p.pb['Root'].location=restbone(rig,'Root').inverted()@offset
    hip=p.set('Pelvis',turn(3. if crouch else 0.,-2.7*stride if walk else 0.,-7*beat if walk else -12. if twist else 0.))
    waist=p.set('Waist',turn(9. if crouch else 3.,0.,-3*beat if walk else 2.))
    p.set('Spine',turn(14. if crouch else 7. if run else 1.5,0.,21. if twist else 2.))
    chest=p.set('Chest',turn(20. if crouch else 11. if run else 0.,-3. if twist else 0.,
        38. if twist else 8.*beat if walk else 0.))
    p.set('Neck',turn(7. if crouch else 2.,0.,23. if look else 16. if twist else 0.))
    h=p.set('Head',turn(-2.,-6. if look else 0.,62. if look else 28. if twist else 0.))
    p.pb['Head'].scale=(1.047,)*3
    for s,side in SIDES:
        suf='.'+side
        f=(phase/TAU*2+(0 if s>0 else 1))%2.
        if walk:
            along=(f if f<=1 else 1-smooth(1,2,f))*.26-.13
            lift=.072*sin((f-1)*pi)**1.38 if f>1 else 0.
            goal=V((.082*s,.012+along,.081+lift))
        elif run: goal=V((.095*s,-.172 if s>0 else .27,.082 if s>0 else .205))
        elif crouch: goal=V((.138*s,.105,.082))
        else: goal=V((.101*s,.011,.082))
        tq=knees(p,s,side,offset,goal)
        p.set('Foot'+suf,turn(24. if run and s<0 else 0.,0.,s*5.))
        if 'Skirt'+suf in p.pb: p.set('Skirt'+suf,hip.slerp(tq,.27 if not crouch else .56))
        p.set('Clavicle'+suf,chest @ turn(0.,-s*12. if raise_arms else 0.,0.))
        arm=unit((.21*s,(.29*beat*s if walk else .49*s if run else -.32 if grip else -.06),-.93))
        fore=unit((.16*s,(.30*beat*s-.105 if walk else -.76 if run else -.92 if grip else -.18),.29 if grip else -.78 if run else -.92))
        if raise_arms: arm=unit((.47*s,-.46,.76));fore=unit((-.15*s,-.23,.96))
        if crouch: arm=unit((.44*s,-.69,-.56));fore=unit((.07*s,-.91,.22))
        if twist: arm=unit((.71*s,-.12,-.65));fore=unit((.64*s,-.66,-.12))
        aq=p.vector('UpperArm'+suf,arm)
        fq=p.vector('Forearm'+suf,fore)
        p.set('ElbowHalf'+suf,aq.slerp(fq,.5))
        p.vector('Hand'+suf,fore)
        hands.pose(rig,side,'fist' if grip else 'relaxed',.74 if grip else .62)
        if 'Wing'+suf in p.pb:
            q=turn(3.*stride,3.*s*beat,7.*s*stride)
            for stem in ('Wing','Wing.Arc','Wing.Tip','Quill.Secondary'): p.set(stem+suf,q)
    if 'Skirt.Front' in p.pb:
        p.set('Skirt.Front',turn(-36. if crouch else -17. if run else -7. if walk else 0.,0.,0.)@hip)
        p.set('Skirt.Back',hip)
        front=p.pb['Skirt.Front']
        # Push the cowl clear of a raised leg with the existing fabric control.
        delta=V((0.,-.014,-.041)) if crouch else V((0.,-.004,-.017)) if run else V()
        front.location=restbone(rig,'Skirt.Front').inverted()@delta
        front.keyframe_insert('location',frame=number,group=front.name)
    if 'Pony.00' in p.pb:
        for i in range(8):
            lag=turn(4.*sin(phase-.37*i),3.*cos(phase-.45*i),-.35*i)
            p.set(numbered(i,'Pony'),h.slerp(lag,smooth(0,3,i)))
        # Free space for the hanging arm at the back of its swing.
        for i in range(8):
            w=smooth(-1.,1.,i)*smooth(5.,2.,i)
            n=numbered(i,'Pony')
            p.set(n,p.world[n] @ turn(0.,24.*w,12.*w))
    key_pose(p,number,True)
    expression(rig,number,1. if name=='blink' else 0.,1. if name=='blink' else 0.,1. if name=='mouth' else .02)

studies=['stand','run','crouch','reach','twist','look','fist','blink','mouth','stand']
reset(rig)
for i,name in enumerate(studies,1): frame(i,name)
exercise=finish(rig,'90  ·  Stress study')
reset(rig)
for i in range(25): frame(i+1,'walk',i*TAU/24.)
walk=finish(rig,'91  ·  Gait study')
activate(rig,walk)
for side in 'LR': hands.hang(rig,side,range(1,26),turn=80,trail=5)
for f in (1,4,7,10,13,16,19,22,25):
    activate(rig,walk,f)
    pts=[tuple(round(u,5) for u in rig.pose.bones['Foot.'+side].head) for side in 'LR']
    print('Gait',f,pts,flush=True)
    if args.render:
        for yaw in [0,90]:
            render(scene,out,'gait-'+str(yaw)+'-'+str(f),(0,0,930),1880,yaw,0,300,514)
if args.render:
    for f,name in enumerate(studies[:-1],1):
        activate(rig,exercise,f)
        if name in ('look','blink','mouth'):
            render(scene,out,name,(0,0,1626),337,0,0,440,440)
        elif name=='fist':
            for side in 'RL':
                pos=rig.pose.bones['Middle1.'+side].head*1000
                render(scene,out,'fist-'+side,pos,236,34 if side=='L' else -34,0,424,424)
        else:
            render(scene,out,name,(0,0,1020),2200,24 if name in ('run','crouch') else 0,0,406,630)
if args.fit:
    for f,name in [(2,'run'),(3,'crouch'),(4,'reach')]:
        activate(rig,exercise,f)
        for yaw in (0,54):
            z=1320. if f==4 else (790. if f==3 else 850.)
            render(scene,out,name+'-fit-'+str(yaw),(0,0,z),524,yaw,0,440,395)
if args.glb:
    from package_model import glb
    activate(rig,exercise,1)
    glb(out/'study.glb',rig,True)
print('TEMPORARY STUDIES COMPLETE',flush=True)
