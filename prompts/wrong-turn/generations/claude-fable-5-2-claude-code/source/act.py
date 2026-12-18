"""Performance for the cockpit shot. Eyes lead, heads follow, everything overlaps. Lever slams at SLAM."""
from kit import *
import hands, skinhands
SLAM = 4.0; HIT = SLAM + .08; END = 5.75; DIVE = 6.5
io = lambda k: k * k * (3 - 2 * k)
EASE = dict(io=io, lin=lambda k: k, in2=lambda k: k * k, in3=lambda k: k ** 3, out2=lambda k: 1 - (1 - k) ** 2, out3=lambda k: 1 - (1 - k) ** 3, back=lambda k: 1 + 2.4 * (k - 1) ** 3 + 1.4 * (k - 1) ** 2, snap=lambda k: io(min(1, k * 1.15)))
def kf(t, *keys):
    if t <= keys[0][0]: return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            k = EASE[b[2] if len(b) > 2 else 'io']((t - a[0]) / (b[0] - a[0])); return tuple(x + (y - x) * k for x, y in zip(a[1], b[1])) if isinstance(b[1], tuple) else a[1] + (b[1] - a[1]) * k
    return keys[-1][1]
def seg(t, a, b): return min(1, max(0, (t - a) / (b - a)))
def decay(t, at, tau): return 0 if t < at else math.exp(-(t - at) / tau)
def blink(t, *at): return max(math.exp(-((t - a) / .045) ** 2) for a in at)
def ring(t, at, f, tau): return 0 if t < at else math.sin((t - at) * f) * math.exp(-(t - at) / tau)
_made = {}
def extras():
    """Coffee in zero gravity and the vortex outside."""
    m = Mat('coffeeblob', '#2A0F05', .03, Coat_Weight=1., Coat_Roughness=.0, Transmission_Weight=.55, IOR=1.33).m
    a = np.linspace(0, math.pi, 64); u = np.arange(96) / 96 * TAU; D = np.stack([np.sin(a)[:, None] * np.cos(u), np.sin(a)[:, None] * np.sin(u), -np.cos(a)[:, None] * np.ones_like(u)], -1); _made['dir'] = D
    _made['drops'] = [grid('drop%d' % i, D * .01, m) for i in range(9)]
    v = Mat('vortex', '#000000', 1.); co = v.obj(); v.n('ShaderNodeSeparateXYZ', Vector=co); t = v.t.nodes[-1]; r = v.math('SQRT', v.math('ADD', v.math('POWER', t.outputs[0], 2.), v.math('POWER', t.outputs[2], 2.))); lr = v.math('LOGARITHM', v.math('ADD', r, .05), math.e); tm = v.t.nodes.new('ShaderNodeValue'); _made['time'] = tm; gr = v.t.nodes.new('ShaderNodeValue'); _made['grow'] = gr
    an = v.math('ADD', v.math('ARCTAN2', t.outputs[0], t.outputs[2]), v.math('ADD', v.math('MULTIPLY', lr, 1.9), v.math('MULTIPLY', tm.outputs[0], 1.3))); q = v.n('ShaderNodeCombineXYZ', X=v.math('MULTIPLY', v.math('COSINE', an), 1.25), Y=v.math('MULTIPLY', v.math('SINE', an), 1.25), Z=v.math('ADD', v.math('MULTIPLY', lr, .9), v.math('MULTIPLY', tm.outputs[0], -2.6)))
    n = v.noise(1.9, 7, q, dist=.6); c = v.ramp(n, [(.30, '#0B0626'), (.42, '#5A1FB0'), (.50, '#FF3F8E'), (.57, '#FF9A3C'), (.64, '#FFF0C8'), (.74, '#17C7B8')]); core = v.ramp(v.math('DIVIDE', r, 5.), [(0., 1.), (1., 0.)]); v.set(**{'Emission Color': v.mix(v.math('MULTIPLY', v.math('POWER', core, 3.), .9), c, '#FFE9C0'), 'Emission Strength': v.math('ADD', v.math('MULTIPLY', v.math('POWER', core, 3.), 2.2), .42), 'Alpha': v.ramp(v.math('DIVIDE', r, v.math('ADD', gr.outputs[0], .001)), [(.80, 1.), (1., 0.)])}); o = mesh('vortex', [(-22, 0, -22), (22, 0, -22), (22, 0, 22), (-22, 0, 22)], [(0, 1, 2, 3)], v.m); o.location = (2.0, 22, 7.2); _made['vortex'] = o
    _made['base'] = {o.name: (o.location.copy(), o.rotation_euler.copy()) for o in bpy.data.objects}; _made['caps'] = {m.name: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value for m in bpy.data.materials if m.name.startswith(('cap', 'led', 'strip', 'way', 'road'))}; _made['watt'] = {o.name: o.data.energy for o in bpy.data.objects if o.type == 'LIGHT'}
HOSE = lambda v, a: 1 + .13 * np.abs(np.sin(v * 70)) ** .6
def base(n): return _made['base'][n][0]
def pose(t, P, D, CO, cam_o, cam_d, aim):
    if not _made: extras()
    ob = bpy.data.objects; g = io(seg(t, HIT + .05, HIT + 1.25)); jolt = decay(t, HIT, .16); shake = decay(t, HIT, .30); br = math.sin(t * 1.9)
    # ---- pilot ----
    yaw = kf(t, (0, .10), (.46, .10), (.92, .44, 'io'), (2.46, .42), (2.58, .50), (2.72, .36), (2.86, .48), (3.0, .41), (3.62, .41), (3.84, .30, 'out2'), (HIT, .30), (HIT + .14, -.18, 'out2'), (HIT + .85, .34)); pit = kf(t, (0, .07), (.46, .07), (.66, .13), (.95, .03), (2.0, .05), (2.2, .10), (2.45, .06), (3.62, .06), (3.84, -.07, 'out2'), (HIT, -.07), (HIT + .14, .20, 'out2'), (HIT + .9, .02)); rol = kf(t, (0, 0), (.46, 0), (.95, -.045), (2.5, -.02), (3.6, -.05), (HIT, 0), (HIT + .14, -.22, 'out2'), (HIT + .9, .05))
    P['head'].rotation_euler = (pit + .012 * br, rol, yaw); P['head'].location.z = 5.15 + .018 * br + .10 * g; P['root'].rotation_euler = (0, kf(t, (HIT, 0.), (HIT + .13, -.13, 'out2'), (HIT + 1., -.02)), 0); P['root'].location.z = .16 * g
    ey = kf(t, (0, (.10, 0.)), (.34, (.10, 0.)), (.42, (.02, .46), 'snap'), (.62, (.02, .46)), (.95, (.15, .33)), (1.98, (.15, .33)), (2.05, (.42, .12), 'snap'), (2.36, (.42, .12)), (2.43, (.13, .36), 'snap'), (3.30, (.13, .36)), (3.37, (.42, .13), 'snap'), (HIT, (.40, .16)), (HIT + .1, (0., .1), 'snap'), (HIT + .45, (.10, .12)), (HIT + .55, (.24, .30), 'snap'), (END, (.02, .34)))
    wide = kf(t, (3.42, 0.), (3.54, 1., 'out2'), (HIT, 1.), (HIT + .08, 1.5, 'out2'), (HIT + .9, .75)); glare = kf(t, (2.40, 0.), (2.52, 1., 'out2'), (3.40, 1.), (3.52, 0.)); bl = blink(t, .52, 1.52, 2.24, 4.75)
    up = -.16 + kf(t, (.4, .10), (.6, .10), (.9, 0.)) + .13 * glare - .46 * wide; up += (.62 - up) * bl; lo = .42 - .10 * glare + .10 * wide; lo += (.10 - lo) * bl * .6
    for n in 'LR': P['eye' + n].rotation_euler = (ey[0], 0, ey[1]); P['lidU' + n].rotation_euler = (up + ey[0] * .18, 0, 0); P['lidD' + n].rotation_euler = (lo, 0, 0); s = -1 if n == 'L' else 1; b = P['brow' + n]; b.location = base('brow' + n) + Vector((0, -.02 * wide, -.035 * glare + .13 * wide + .02 * kf(t, (.5, 0.), (.7, 1., 'out2'), (1.2, 0.)))); b.rotation_euler = (0, s * (-.16 * glare + .12 * wide), 0)
    lag = .5 * (yaw - kf(t - .09, (0, .10), (.46, .10), (.92, .44, 'io'), (HIT, .30), (HIT + .14, -.18, 'out2'), (HIT + .85, .34))); ob['tache'].rotation_euler = (.05 * jolt, .10 * glare * math.sin(t * 17) * .22 + .12 * ring(t, HIT, 18, .25), -lag * .12); P['hat'].location = base('hat') + Vector((-.10 * g, 0, .55 * g + .12 * jolt)); P['hat'].rotation_euler = (-.16 + .10 * g, .05 - .22 * g, .15 * g)
    P['mug'].rotation_euler = (.04 - .16 * jolt, -.06 + kf(t, (HIT, 0.), (HIT + .1, .34, 'out2'), (HIT + .6, .06)), .12); P['mug'].location = base('mug') + Vector((0, 0, .015 * br + .06 * jolt))
    P['reach']('R', P['mug'], skinhands.grip_pose())
    # impatient fingers, then a death grip on the desk
    dr = seg(t, .95, 1.05) * (1 - seg(t, 2.35, 2.45)); lift = tuple(dr * .13 * max(0, math.sin((t - .95) * 11.5 + i * .85)) ** 2.2 + .10 * g for i in range(4))
    if max(lift) > .002 or _made.get('drum'): skinhands.drum(P['handL'], lift); _made['drum'] = max(lift) > .002
    # ---- Dot ----
    by = kf(t, (0, -.16), (.86, -.16), (1.12, -.50, 'back'), (1.80, -.50), (2.02, -.40), (2.74, -.40), (3.02, -.48), (3.36, -.40), (3.85, -.36), (SLAM, -.22, 'in2'), (HIT + .16, -.62, 'out2'), (HIT + 1, -.36)); bx = kf(t, (0, -.02), (.86, -.02), (1.12, -.12, 'back'), (1.8, -.12), (2.02, .10), (2.74, .08), (3.02, -.10), (3.36, .08), (HIT, .06), (HIT + .9, -.30)); bz = kf(t, (3.4, 0.), (3.85, -.07), (SLAM + .04, .13, 'in2'), (HIT + .16, -.24, 'out2'), (HIT + 1., .08)); hop = .06 * math.exp(-((t - 1.02) / .07) ** 2)
    DR = base('dot') + Vector((.0, 0, hop + .012 * math.sin(t * 2.3) + .42 * g)); D['root'].location = DR; D['body'].rotation_euler = (bx, bz, by)
    pl = kf(t, (0, (.04, .02)), (.74, (.04, .02)), (.82, (-.13, .12), 'snap'), (1.70, (-.13, .12)), (1.78, (-.12, -.14), 'snap'), (2.66, (-.12, -.14)), (2.74, (-.12, .13), 'snap'), (3.28, (-.12, .13)), (3.35, (-.12, -.13), 'snap'), (HIT, (-.08, -.12)), (HIT + .12, (0., 0.), 'snap'), (HIT + .6, (-.12, .06)), (END, (-.12, .14))); D['pupil'].location = (pl[0], 0, pl[1])
    lidz = kf(t, (0, .42), (.86, .42), (1.10, .16, 'back'), (1.74, .16), (1.86, .30), (2.70, .24), (2.82, .12), (3.28, .12), (3.40, .22), (3.9, .10), (HIT, .10), (HIT + .10, .78, 'out2'), (END, .62)); cl = blink(t, .30, 2.30, 4.95); lidz += (-.62 - lidz) * cl; D['shut'](lidz); D['lid'].rotation_euler = (0, kf(t, (.86, .02), (1.10, .24, 'back'), (1.8, .20), (2.0, .06), (2.74, .05), (2.84, .20), (HIT, .22), (HIT + .1, 0., 'out2')), 0)
    # lever, and the claw that should not be near it
    la = kf(t, (3.62, -.42), (3.84, -.50), (SLAM + .04, .62, 'in3'), (SLAM + .12, .50), (SLAM + .2, .56)); CO['lever'].rotation_euler = (.10, la, 0); kb = base('console') + base('lever') + Euler((.10, la, 0)).to_matrix() @ Vector((0, 0, 1.36))
    rest = Vector((1.30, -2.25, 2.02)); grab = kb + Vector((.24, .10, .20)); c1 = rest.lerp(grab, .52) + Vector((.05, 0, .16)); q = kf(t, (2.10, tuple(rest)), (2.52, tuple(c1), 'io'), (3.06, tuple(c1 + Vector((.02, 0, .02))))); at = Vector(q)
    if t > 3.06: at = at.lerp(grab + Vector((0, 0, .14)), io(seg(t, 3.06, 3.36))).lerp(grab, io(seg(t, 3.40, 3.52)))
    if t > HIT + .3: at = at.lerp(Vector((1.10, -2.3, 2.7)), io(seg(t, HIT + .3, HIT + 1.2)))
    tap = .03 * math.sin(t * 26) * seg(t, 2.56, 2.62) * (1 - seg(t, 2.92, 3.0)); at.z += tap; K = D['clawL']; K.location = at - DR
    hands.close(D['jawL'], kf(t, (2.1, .3), (2.5, -.25), (3.38, -.25), (3.54, .62, 'out2'), (HIT + .3, .62), (HIT + .6, -.2))); hands.close(D['jawR'], .25 + .12 * math.sin(t * 2) - .4 * g)
    # arms: one clean arc from shoulder to wrist; the claw points the way the arm arrives
    M = D['body'].rotation_euler.to_matrix()
    def arm_(side, K, hose, reach, droop):
        hub = M @ Vector((side * 1.34, 0, -.12)); out = M @ Vector((side, 0, 0)); tip = K.location; elbow = hub + out * .62 + Vector((0, -.45, -.55 + droop)); d = (tip - elbow).normalized().lerp(reach, .35).normalized(); K.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); w = tip - d * .13; L = (w - hub).length; h1 = hub + (out * .8 + Vector((0, -.25, -.30 + droop))).normalized() * L * .42; h2 = w - d * L * .40
        retube(ob[hose], [(1 - k) ** 3 * hub + 3 * (1 - k) ** 2 * k * h1 + 3 * (1 - k) * k * k * h2 + k ** 3 * w for k in [i / 12 for i in range(13)]], .088, HOSE)
    arm_(-1, K, 'hoseL', Vector((-.15, -.75, -.5)).lerp(Vector((-.75, -.35, -.35)), io(seg(t, 2.1, 3.4)) * (1 - io(seg(t, HIT + .3, HIT + 1.1)))), .9 * g)
    D['clawR'].location = Vector((1.02, -1.72, -.92 + .7 * g + .03 * math.sin(t * 2))); arm_(1, D['clawR'], 'hoseR', Vector((-.35, -.75, -.4)), .9 * g)
    ob['whip'].rotation_euler = ob['bulb'].rotation_euler = (0, 0, 0); sw = .10 * ring(t, 1.0, 22, .25) + .16 * ring(t, HIT, 20, .45)
    for n in ('whip', 'bulb'): o = ob[n]; o.location = base(n) + Vector((sw * (1 if n == 'bulb' else .35), 0, 0))
    for n, h in (('book2', .30), ('book1', .13)): ob[n].location = base(n) + Vector((.06 * g, 0, h * g)); ob[n].rotation_euler = (.08 * g, -.10 * g * (1 if n == 'book1' else -1.4), .12 * g)
    ob['dice'].rotation_euler = (.04 * math.sin(t * 1.3) + .2 * g, .05 * math.sin(t * 1.7) + .55 * ring(t, HIT, 7, .7) * (1 - g) - 2.1 * g, 0)
    # ---- the world reacts ----
    fl = 1. if t < HIT else 1 - .85 * decay(t, HIT, .5) * (math.sin(t * 61) > -.2) - .15 * (math.sin(t * 37) > .5); hot = seg(t, HIT, HIT + .10)
    for n, v in _made['caps'].items(): bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v * max(.1, fl) * (.55 if n.startswith('cap') else 1) * (1 + (.5 * math.sin(t * (5 + hash(n) % 5)) if n.startswith('cap') and t < HIT else 0) * .25)
    W = _made['watt']; ob['key'].data.energy = W['key'] * (1 - .35 * g) * (.35 + .65 * fl); ob['window'].data.energy = W['window'] * (1 + 1.5 * hot * (.8 + .2 * math.sin(t * 13))); c1, c2 = hexc('#C77BFF'), hexc(('#FF5FA0', '#FF9A4A', '#3FE0D0')[int(t * 5) % 3]); ob['window'].data.color = [a + (b - a) * hot * .65 for a, b in zip(c1[:3], c2[:3])]
    _made['time'].outputs[0].default_value = (t - HIT) * (1.0 - .35 * g); _made['grow'].outputs[0].default_value = 22 * EASE['out3'](seg(t, HIT, HIT + .55)); _made['vortex'].hide_render = t < HIT
    # ---- coffee ----
    st = Vector((-1.36, -2.62, 2.10)); en = Vector((.30, -3.0, 4.55)); k = EASE['out2'](seg(t, HIT + .03, END)); DD = _made['dir']
    for i, o in enumerate(_made['drops']):
        o.hide_render = t < HIT + .03
        if o.hide_render: continue
        rs = [.25, .085, .06, .105, .045, .07, .035, .05, .03][i]; e = en if i == 0 else Vector((-.95 + .28 * i + .15 * math.sin(i * 5.), -2.75 + .3 * math.sin(i * 3.), 2.9 + .95 * abs(math.sin(i * 2.3)) + .1 * i)); kk = k if i == 0 else EASE['out3'](seg(t, HIT + .03 + .012 * i, END + .2)); p = st.lerp(e, kk); p.x += .22 * math.sin(kk * math.pi); r = rs * min(1, seg(t, HIT + .02, HIT + .20) * 1.3); stretch = 1 + 1.5 * decay(t, HIT, .16)
        wob = 1 + (.10 * np.sin(DD[..., 2] * 3.2 + t * 8 + i) + .07 * np.sin(DD[..., 0] * 4.1 - t * 6.3 + i * 2) + .05 * np.sin(DD[..., 1] * 5 + t * 9)) * (1 if i == 0 else .6); V_ = DD * (r * wob)[..., None] * np.array([1 / math.sqrt(stretch), 1 / math.sqrt(stretch), stretch]); o.data.vertices.foreach_set('co', np.float32(V_).ravel()); o.data.update(); o.location = p
    ob['coffee'].location = (0, 0, -.30 * io(seg(t, HIT, HIT + .25))); ob['coffee'].scale = (.97, .97, 1)
    # ---- camera: a slow push, then a hit ----
    pu = io(seg(t, 0, SLAM)) * .9 + .9 * g; n = lambda s: float(vnoise(np.array([t * 11., s, .3]), 4)); sh = shake * .30 + .018
    at_ = Vector((.15 + .10 * g + n(1.) * sh, -15.5 + pu, 5.6 - .30 * g + n(2.) * sh)); to = Vector((.15 + n(5.) * sh * .5, 0, 3.42 + .10 * pu + n(7.) * sh * .5)); face = Vector((-1.0, -1.1, 5.2)); dotf = Vector((1.8, -1.6, 3.2)); f = face.lerp(dotf, kf(t, (.78, 0.), (1.1, .55), (2.0, .55), (2.4, .1), (2.8, .75), (3.4, .4), (HIT, .3))).lerp(_made['drops'][0].location if t > HIT + .03 else face, io(seg(t, HIT + .35, HIT + 1.0)))
    if t > END: d0 = _made['drops'][0].location.copy(); cam_d.clip_start = .004; q = seg(t, END, DIVE); v = at_ - d0; L = v.length; at_ = d0 + v.normalized() * math.exp(math.log(L) + (math.log(.275) - math.log(L)) * q ** 1.7); to = to.lerp(d0, io(min(1, q * 1.5))); f = d0 + v.normalized() * .25; cam_d.dof.aperture_fstop = .24 if q < .7 else 1.2
    aim(cam_o, cam_d, at_, to, f); cam_o.rotation_euler.rotate_axis('Z', -.10 * ring(t, HIT, 9, .35) + .035 * g)
