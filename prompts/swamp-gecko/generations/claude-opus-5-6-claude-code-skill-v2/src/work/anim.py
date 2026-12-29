"""Walk and Idle, keyed on the control rig. In place: the feet slide back at WALK_SPEED while they are down."""
import numpy as np, math, bpy
from mathutils import Vector, Matrix, Quaternion
FPS, WALK_N, IDLE_N = 30, 28, 120
STRIDE, DUTY = .135, .60
WALK_SPEED = STRIDE / (DUTY * WALK_N / FPS)
R = math.radians; tau = 2 * math.pi
def ss(a, b, x): t = min(max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t)
class Pose:
    def __init__(s, ro): s.ro = ro; s.PB = ro.pose.bones; s.rest = {b.name: b.bone.matrix_local.to_3x3() for b in s.PB}
    def clear(s):
        for b in s.PB: b.location = (0, 0, 0); b.rotation_euler = (0, 0, 0); b.scale = (1, 1, 1)
    def rot(s, n, x=0, y=0, z=0): s.PB[n].rotation_euler = (R(x), R(y), R(z))
    def loc(s, n, v): s.PB[n].location = s.rest[n].inverted() @ Vector(v)
    def key(s, f, names, loc=()):
        for n in names: s.PB[n].keyframe_insert('rotation_euler', frame=f)
        for n in loc: s.PB[n].keyframe_insert('location', frame=f)
def foot_path(p, lift):
    """phase 0 = touch-down. returns forward offset, height, pitch (toes down +), toe curl (up -), outward swing"""
    if p < DUTY:
        u = p / DUTY; peel = ss(.72, 1, u); return STRIDE * (.5 - u), 0., 26 * peel, -26 * peel - 8 * ss(.12, 0, u), 0.
    q = (p - DUTY) / (1 - DUTY); m = -STRIDE * (1 - DUTY) / DUTY; q2, q3 = q * q, q ** 3
    f = (2 * q3 - 3 * q2 + 1) * (-STRIDE / 2) + (q3 - 2 * q2 + q) * m + (-2 * q3 + 3 * q2) * (STRIDE / 2) + (q3 - q2) * m
    pitch = 26 * (1 - ss(0, .55, q)) - 12 * math.sin(math.pi * ss(.35, 1, q)); curl = -26 - 24 * math.sin(math.pi * min(q / .6, 1)) if q < .6 else -26 + 18 * ss(.6, 1, q); 
    return f, lift * math.sin(math.pi * q ** .9) ** 1.25, pitch, curl, .012 * math.sin(math.pi * q)
LIMBS = (('hand', 'finger', 'L', .00, .046), ('foot', 'toe', 'R', .05, .040), ('hand', 'finger', 'R', .50, .046), ('foot', 'toe', 'L', .55, .040))
def set_foot(P, c, t, sd, path):
    f, h, pitch, curl, out = path; n = f'ik_{c}.{sd}'; b = P.ro.data.bones[n]; s = 1 if sd == 'L' else -1; M = P.rest[n]; ax = M.col[0].copy()
    ball = Vector((0, 0, 0)); d = (b.tail_local - b.head_local); ball = d * .82; ball.z = -b.head_local.z + .006                    # roll over the ball of the foot
    q = Quaternion(ax, R(pitch)); off = ball - q @ ball; P.PB[n].location = M.inverted() @ (off + Vector((s * out, -f, h))); P.rot(n, pitch)
    for k in range(1, 5): P.rot(f'{t}{k}.{sd}', curl * (1 if k in (2, 3) else .8))
BODY = ['hips', 'spine', 'chest', 'neck', 'head', 'jaw', 'belly', 'tongue.01', 'tongue.02', 'tongue.03', 'eye.L', 'eye.R', 'lid_up.L', 'lid_up.R', 'lid_low.L', 'lid_low.R'] + [f'tail.{i:02d}' for i in range(1, 7)]
BLOC = ['hips', 'belly', 'tongue.01', 'head']
FEET = [f'ik_{c}.{s}' for c in ('hand', 'foot') for s in 'LR']; TOES = [f'{t}{k}.{s}' for t in ('finger', 'toe') for k in range(1, 5) for s in 'LR']
CONV = 7                                       # eyes turned in a touch so both look ahead
def eyes(P, up=0, low=0, yaw=0, pitch=0, l=0, r=0):
    P.rot('eye.L', pitch, 0, CONV + yaw); P.rot('eye.R', pitch, 0, -CONV + yaw)
    for s, e in (('L', l), ('R', r)): P.rot(f'lid_up.{s}', up + e - pitch * -.35); P.rot(f'lid_low.{s}', -low - e * .45)
def tongue(P, out, droop, mid=4, side=0):
    """slides forward and up over the lower lip first, then the last bone hangs or curls"""
    P.loc('tongue.01', (side * .012 * out, -.064 * out,   .0143 * out)); P.rot('tongue.01', -2 * out, 0, -6 * side * out); P.rot('tongue.02', mid * out, 0, -3 * side * out); P.rot('tongue.03', droop * out, 0, -4 * side * out)
def walk_pose(P, t):
    w = tau * t; c, s = math.cos, math.sin; P.clear()
    P.loc('hips', (.009 * s(w + .4), 0, -.004 - .0065 * c(2 * w - 1.0))); P.rot('hips', 1.2 * s(2 * w - .6), 4.5 * s(w + .3), -8.5 * c(w - .15))
    P.rot('spine', 0, -2.5 * s(w + .3), 8 * c(w - .25)); P.rot('chest', -1.4 * s(2 * w - 1.0), -4 * s(w + .3), 9 * c(w - .35))
    P.rot('neck', -2 + 1.8 * s(2 * w - 1.5), 1.5 * s(w), -5.0 * c(w - .5)); P.rot('head', -2 + 2.4 * s(2 * w - 2.1), 3.2 * s(w - .5), -5.5 * c(w - .75))
    P.rot('jaw', 7.5 + 1.8 * s(2 * w - 2.8)); tongue(P, 1.0, 40 + 13 * s(2 * w - 3.4), 3, .8)
    P.loc('belly', (.011 * s(w - .7), 0, .0085 * c(2 * w - 2.3))); P.rot('belly', 0, 0, 0)
    for i in range(1, 7): P.rot(f'tail.{i:02d}', (4.5 if i == 1 else 2.0) + 2.0 * s(2 * w - 1.2 - .55 * i), 0, (3.5 + 2.1 * i) * c(w - .5 - .62 * i))
    eyes(P, up=4 + 2.5 * s(2 * w - 2.2), low=0, yaw=2.0 * c(w - .8), pitch=0)
    for cn, tn, sd, ph, lift in LIMBS: set_foot(P, cn, tn, sd, foot_path((t - ph) % 1, lift))
def bump(t, a, b, c, d): return ss(a, b, t) * (1 - ss(c, d, t))
def idle_pose(P, f):
    t = f / IDLE_N; w = tau * t; s = math.sin; P.clear(); br = s(2 * w); sec = f / FPS
    look = bump(sec, .75, 1.0, 1.75, 2.05) - .8 * bump(sec, 2.2, 2.5, 3.1, 3.5)
    P.loc('hips', (.004 * s(w), 0, .0015 * br)); P.rot('hips', 0, 1.2 * s(w), 0); P.rot('spine', -.8 * br, 0, 0); P.rot('chest', -1.2 * s(2 * w - .3), -1.0 * s(w), -2 * look)
    lag = bump(sec, .85, 1.15, 1.85, 2.2) - .8 * bump(sec, 2.3, 2.65, 3.2, 3.65)
    P.rot('neck', 1.5 * s(2 * w - .7), 0, -6 * lag); P.rot('head', -2 + 1.2 * s(2 * w - 1.1) - 3 * bump(sec, .8, 1.1, 1.8, 2.1), 7 * lag, -9 * lag)
    P.loc('belly', (0, 0, -.007 * s(2 * w - .5))); lick = bump(sec, 2.62, 2.78, 2.98, 3.14); P.rot('jaw', 6.0 + 1.0 * s(2 * w - 1) + 7 * lick); tongue(P, 1 + .22 * lick, 40 + 5 * s(2 * w - 1.6) - 92 * lick, 3 - 24 * lick, .8 - .6 * lick)
    for i in range(1, 7): P.rot(f'tail.{i:02d}', (3.0 if i == 1 else 1.5) + 1.2 * s(2 * w - .4 * i), 0, (1.5 + 1.8 * i) * s(w - .5 * i))
    bl = lambda a: bump(sec, a, a + .10, a + .13, a + .30); b = max(bl(.62), bl(2.08), bl(2.36)); eyes(P, up=3 + 77 * b, low=38 * b, yaw=-15 * look, pitch=-4 * bump(sec, .8, .95, 1.7, 2.0))
    for cn, tn, sd, ph, lift in LIMBS: set_foot(P, cn, tn, sd, (0, 0, 0, 0, 0))
    tap = bump(sec, 1.15, 1.22, 1.25, 1.33) + bump(sec, 1.38, 1.45, 1.48, 1.58)
    for k in range(1, 5): P.rot(f'finger{k}.R', -26 * tap)
def make(ro):
    sc = bpy.context.scene; sc.render.fps = FPS; P = Pose(ro); ro.animation_data_create(); acts = {}
    for name, n, fn, step in (('Idle', IDLE_N, idle_pose, 2), ('Walk', WALK_N, lambda P, f: walk_pose(P, f / WALK_N), 1)):
        a = bpy.data.actions.new(name); a.use_fake_user = True; ro.animation_data.action = a
        for f in range(0, n + 1, step): fn(P, f % n); P.key(f + 1, BODY + FEET + TOES, BLOC + FEET)
        a.use_frame_range = True; a.frame_start, a.frame_end = 1, n + 1; a.use_cyclic = True; acts[name] = a
    P.clear(); sc.frame_start, sc.frame_end = 1, WALK_N; sc.frame_set(1); return acts
