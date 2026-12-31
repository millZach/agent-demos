"""Reusable keyframed poses and a breathing, feathered four-second loop."""
from atelier import *
from performance import Pose,arabesque,reverse_pose,sweep_locks
EXPRESSIONS=('Blink.L','Blink.R','Part lips')
def install_expressions(arm):
    for name in EXPRESSIONS:
        arm[name]=0.
        arm.id_properties_ui(name).update(min=0.,max=1.,soft_min=0.,soft_max=1.,description='Expression amount')
    for ob in objects:
        if not ob.data.shape_keys: continue
        for key in ob.data.shape_keys.key_blocks:
            if key.name not in EXPRESSIONS: continue
            fc=key.driver_add('value')
            drv=fc.driver
            drv.type='AVERAGE'
            v=drv.variables.new()
            v.name='amount';v.type='SINGLE_PROP'
            v.targets[0].id=arm
            v.targets[0].data_path=f'["{key.name}"]'
def reset(arm):
    arm.animation_data_create();arm.animation_data.action=None
    for b in arm.pose.bones:
        b.rotation_mode='QUATERNION'
        b.location=(0.,0.,0.)
        b.scale=(1.,1.,1.)
        b.rotation_quaternion=Quaternion()
    for name in EXPRESSIONS: arm[name]=0.
    bpy.context.view_layer.update()
def key_pose(p,frame,all_joints=False):
    # Explicit defaults prevent a control from retaining the preceding action's pose.
    for b in p.arm.pose.bones:
        if b.constraints: continue
        if all_joints or b.name in p.world or b.name.startswith(('Ribbon','Charm','Tie.','Drop','Quill')):
            if b.rotation_quaternion.w<0: b.rotation_quaternion.negate()
            b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name)
        if b.name in ('Root','Pelvis','Tie.Crown','Charm.Brooch','Wing.L'):
            b.keyframe_insert('location',frame=frame,group=b.name)
        if b.name=='Head': b.keyframe_insert('scale',frame=frame,group=b.name)
def expression(arm,f,a=0.,b=0.,v=0.):
    for name,x in zip(EXPRESSIONS,(a,b,v)):
        arm[name]=float(x)
        arm.keyframe_insert(data_path=f'["{name}"]',frame=f,group='Expression')
def finish(arm,name):
    a=arm.animation_data.action
    a.name=name;a.use_fake_user=True
    return a
def activate(arm,action,frame=1):
    arm.animation_data.action=action
    if action.slots: arm.animation_data.action_slot=action.slots[0]
    # On glTF reimport Blender assigns each morph to its own Action slot.
    # Keep these on the same take while checking the exported rig.
    if len(action.slots)>1:
        slots={s.identifier:s for s in action.slots}
        for keys in bpy.data.shape_keys:
            ad=keys.animation_data
            if not ad or not ad.action_slot or ad.action==action: continue
            selected=slots.get(ad.action_slot.identifier)
            if selected is None: continue
            ad.action=action
            ad.action_slot=selected
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
def make_actions(arm):
    install_expressions(arm)
    reset(arm)
    p=Pose(arm);arabesque(p,0.)
    sweep_locks(p)
    for f in (1,2):
        key_pose(p,f,True)
        expression(arm,f)
    portrait=finish(arm,'02  ·  Moon Pearl   /   portrait')
    reset(arm)
    p=Pose(arm);reverse_pose(p)
    for f in (1,2):
        key_pose(p,f,True)
        expression(arm,f)
    turn=finish(arm,'03  ·  Nightfall   /   looking back')
    reset(arm)
    for f in range(1,98,4):
        theta=TAU*(f-1)/96
        p=Pose(arm)
        arabesque(p,theta,open_arms=True)
        sweep_locks(p,theta,True)
        for name,factor in (('Drop.Neck',1.),('Drop.Hip',1.4)):
            if name in p.pb:
                b=p.pb[name]
                b.rotation_quaternion=Quaternion(Y,radians(2.8*factor*sin(theta-.37)))@Quaternion(Z,radians(4*factor*sin(theta*2)))
        key_pose(p,f,True)
    for frame,blink,part in [(1,0,0),(15,0,.08),(20,0,.19),(23,1,.22),(24,1,.21),(28,0,.16),
                             (41,0,.09),(58,0,.04),(72,0,.14),(76,1,.15),(80,0,.1),(91,0,.01),(97,0,0)]:
        expression(arm,frame,blink,blink,part)
    sway=finish(arm,'01  ·  Aurora   /   four-second loop')
    activate(arm,sway)
    bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=96
    return sway,portrait,turn
def isolate(arm,view,frame):
    if arm.animation_data and arm.animation_data.action:
        activate(arm,next(act for act in bpy.data.actions if act.name.startswith(view)),frame)
