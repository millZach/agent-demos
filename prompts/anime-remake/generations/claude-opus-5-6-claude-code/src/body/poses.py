"""test poses for the 53 bones: turns about world axes at rest, inside the parent's frame"""
from kit import *
AX = dict(X=Vector((1, 0, 0)), Y=Vector((0, 1, 0)), Z=Vector((0, 0, 1)))
def turn(rig, b, *rots):
    pb = rig.pose.bones[b]; R = rig.data.bones[b].matrix_local.to_quaternion(); q = Quaternion()
    for ax, d in rots: q = Quaternion(AX[ax] if isinstance(ax, str) else Vector(ax), math.radians(d)) @ q
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = R.inverted() @ q @ R
def aim(rig, b, d, roll=0):
    """turn bone b (after its parents were posed) so it points along world direction d"""
    bpy.context.view_layer.update(); pb = rig.pose.bones[b]; M_ = pb.matrix.to_3x3(); cur = M_.col[1].normalized(); d = Vector(d).normalized()
    q = Quaternion(d, math.radians(roll)) @ cur.rotation_difference(d); Rn = (q.to_matrix() @ M_).to_4x4(); Rn.translation = pb.matrix.translation; pb.matrix = Rn
def clear(rig):
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
def hands(rig, l='open', r='open'):
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hands.json')
    if not os.path.exists(f): return
    D = json.load(open(f))
    for p, s in ((l, '_l'), (r, '_r')):
        for b, q in D[p].items():
            if b.endswith(s): rig.pose.bones[b].rotation_quaternion = q
def drop(rig, z=0.0):
    """lower the hips until the lowest ankle or ball is on the ground"""
    bpy.context.view_layer.update()
    lo = min(min((rig.pose.bones[b].head.z - REST_Z[b]) for b in ('foot_l', 'foot_r')), min((rig.pose.bones[b].head.z - REST_Z[b]) for b in ('ball_l', 'ball_r')))
    pb = rig.pose.bones['Root']; R = rig.data.bones['Root'].matrix_local.to_3x3(); pb.location = pb.location + R.inverted() @ Vector((0, 0, z - lo)); bpy.context.view_layer.update()
REST_Z = dict(foot_l=.073, foot_r=.073, ball_l=.008, ball_r=.008)
def pose(rig, n):
    clear(rig); t = lambda b, *r: turn(rig, b, *r); a = lambda b, d, roll=0: aim(rig, b, d, roll)
    if n == 'rest': return
    if n == 'guard':      # deep, faces the camera side -Y turned to +X: left foot and left fist forward
        t('Root', ('Z', 62)); t('spine_01', ('X', 8), ('Z', -8)); t('spine_02', ('X', 6), ('Z', -10)); t('spine_03', ('Z', -10)); t('neck_01', ('Z', 12)); t('head', ('Z', 14))
        a('thigh_l', (.88, -.12, -.42)); a('calf_l', (.10, 0, -1)); a('foot_l', (.86, -.05, -.42)); a('thigh_r', (-.62, .1, -.78)); a('calf_r', (-.72, .12, -.68)); a('foot_r', (.35, -.6, -.52))
        a('upperarm_l', (.72, -.25, -.62)); a('lowerarm_l', (.55, -.12, .85)); a('hand_l', (.45, -.1, .9)); a('upperarm_r', (-.62, -.35, -.62)); a('lowerarm_r', (.88, -.42, -.05)); a('hand_r', (.95, -.25, 0))
        hands(rig, 'fist', 'fist')
    if n == 'uppercut':
        t('Root', ('Z', 50)); t('spine_01', ('X', -8)); t('spine_02', ('X', -8), ('Z', 12)); t('spine_03', ('Z', 12)); t('head', ('X', -20))
        t('clavicle_r', ('Y', 24)); a('upperarm_r', (.08, -.05, 1)); a('lowerarm_r', (.02, -.03, 1)); a('hand_r', (0, 0, 1)); a('upperarm_l', (.35, .35, -.8)); a('lowerarm_l', (.7, -.3, -.3))
        a('thigh_l', (.12, 0, -1)); a('calf_l', (-.05, 0, -1)); a('foot_l', (.35, -.1, -1)); a('ball_l', (.95, -.3, -.02)); a('thigh_r', (-.18, 0, -1)); a('calf_r', (-.3, 0, -1)); a('foot_r', (.3, -.1, -1)); a('ball_r', (.95, -.3, -.02)); hands(rig, 'fist', 'fist')
    if n == 'kick':
        t('Root', ('Z', 70)); t('pelvis', ('X', -14)); t('spine_01', ('X', -10)); t('spine_02', ('X', -4)); t('head', ('X', 14))
        a('thigh_l', (.88, -.05, .52)); a('calf_l', (.86, -.05, .58)); a('foot_l', (.35, 0, .95)); a('thigh_r', (-.05, .05, -1)); a('calf_r', (-.22, .05, -1)); a('foot_r', (.8, -.3, -.42))
        a('upperarm_l', (.1, -.7, -.5)); a('lowerarm_l', (.55, -.3, .7)); a('upperarm_r', (-.3, .6, -.5)); a('lowerarm_r', (.4, .3, .6)); hands(rig, 'fist', 'fist')
    if n == 'crouch':
        t('Root', ('Z', 55)); t('spine_01', ('X', 22)); t('spine_02', ('X', 16)); t('spine_03', ('X', 12)); t('neck_01', ('X', -14)); t('head', ('X', -22))
        a('thigh_l', (.92, -.3, .06)); a('calf_l', (-.22, 0, -1)); a('foot_l', (.86, -.2, -.42)); a('thigh_r', (.42, -.45, -.62)); a('calf_r', (-.93, .25, -.22)); a('foot_r', (-.1, -.2, -1)); a('ball_r', (.9, -.3, 0))
        a('upperarm_r', (.28, -.35, -.9)); a('lowerarm_r', (.12, -.1, -1)); a('hand_r', (.5, -.2, -.8)); a('upperarm_l', (-.1, .35, -.85)); a('lowerarm_l', (.6, 0, -.45)); hands(rig, 'fist', 'claw')
    if n == 'bow':
        t('Root', ('Z', 60)); t('pelvis', ('X', 22)); t('spine_01', ('X', 12)); t('spine_02', ('X', 10)); t('spine_03', ('X', 6)); t('neck_01', ('X', 12)); t('head', ('X', 14))
        for s in 'lr': a('thigh_' + s, (0, .02 if s == 'l' else -.02, -1)); a('calf_' + s, (-.02, 0, -1)); a('foot_' + s, (.86, -.05, -.42)); a('upperarm_' + s, (.12, -.3 if s == 'l' else .3, -1) if s == 'l' else (.12, .3, -1)); a('lowerarm_' + s, (.25, 0, -1))
    if n != 'rest': drop(rig)
