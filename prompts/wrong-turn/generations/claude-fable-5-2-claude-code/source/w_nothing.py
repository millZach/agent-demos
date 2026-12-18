"""ALMOST NOTHING: one orange thread and one teal bead on blank paper, still arguing.
blender -b --factory-startup -P w_nothing.py -- out.png [samples] [scale]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yarn import *
from film import *
import figs
from figs import paint_mesh, man_rest, dot_bead, person
sm, sc = SAMPLES, SCALE
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
setup(samples=sm, scale=sc, bloom=.06); s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .57, .62, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
H = lambda c: np.array(hexc(c)[:3]); OR, TE = H('#EE4E04'), H('#058A84'); TM = wool_thread()
# heavy cotton paper, sweeping up into a wall
pa = Mat('paper', '#EFE7D8', .88, Sheen_Weight=.15, Subsurface_Weight=.10, Subsurface_Radius=(.4, .35, .3), Subsurface_Scale=.05); co = pa.n('ShaderNodeNewGeometry', 0); pa.bump(pa.noise(26, 8, co, rough=.7), .30, .02); pa.bump(pa.noise(3.2, 5, co), .22, .06); HITP = (.42, -1.75, 0.); WET = pa.t.nodes.new('ShaderNodeValue'); WET.outputs[0].default_value = -2.; ds = pa.n('ShaderNodeVectorMath', 1, operation='DISTANCE', i0=co, i1=HITP); edge = pa.math('SUBTRACT', WET.outputs[0], pa.math('ADD', ds, pa.math('ADD', pa.math('MULTIPLY', pa.noise(1.6, 5, co), .9), pa.math('MULTIPLY', pa.noise(22, 4, co), .14)))); wet = pa.ramp(pa.math('ADD', edge, .55), [(.50, 0.), (.60, 1.)]); rim_ = pa.ramp(edge, [(.10, 1.), (.75, 0.)])
pa.set(**{'Base Color': pa.mix(wet, pa.mix(pa.ramp(pa.noise(1.1, 6, co), [(.3, 0.), (.8, .35)]), '#F1E9DA', '#DCCFB8'), pa.mix(rim_, '#1A0803', '#4A220E')), 'Roughness': pa.ramp(wet, [(0., .88), (1., .34)])})
t = np.concatenate([np.stack([np.linspace(-16, 1.2, 60), np.zeros(60)], 1), [(1.2 + 1.8 * math.sin(a), 1.8 - 1.8 * math.cos(a)) for a in np.linspace(.03, math.pi / 2, 40)], np.stack([np.full(60, 3.), np.linspace(1.85, 18, 60)], 1)]); x = np.linspace(-14, 14, 80); P = np.stack([np.tile(x, (len(t), 1)), np.tile(t[:, 0:1], (1, 80)), np.tile(t[:, 1:2], (1, 80))], -1); grid('paper', P, pa.m, False)
M = 420; q = np.stack([rng.uniform(-6, 6, M), rng.uniform(-7, 1, M), np.full(M, .004)], 1); d = rng.normal(0, 1, (M, 3)) * [1, 1, .02]; d /= np.linalg.norm(d, axis=1, keepdims=True); n2 = np.cross(d, [0, 0, 1.]); k = np.linspace(0, 1, 8)[None, :, None]; cv = rng.uniform(-.08, .08, (M, 1, 1)); curves('flecks', list(q[:, None] + d[:, None] * k * rng.uniform(.06, .30, (M, 1, 1)) + n2[:, None] * cv * np.sin(k * 3.1)), [.0022] * M, [H(('#DCCDB0', '#D2C09F', '#E9DEC8')[i % 3]) for i in range(M)], TM)
# one line: it wanders in across the paper, stands up, and is him
R = .058; up = [(-9, -3.4, R), (-7.0, -2.6, R), (-5.2, -3.3, R), (-3.9, -2.5, R), (-4.4, -1.2, R), (-3.2, -.55, R), (-2.0, -.25, R + .02), (-1.52, -.06, .42), (-1.46, 0, 1.35), (-1.62, .02, 2.35), (-1.50, 0, 3.02), (-1.16, -.04, 3.20), (-.62, -.10, 2.98), (-.86, -.06, 3.34), (-.60, -.04, 3.50), (-.30, -.02, 3.66), (-.36, 0, 3.94), (-.82, .02, 4.16), (-.96, .04, 4.62), (-1.36, .05, 5.06), (-1.98, .05, 5.10), (-2.40, .04, 4.72), (-2.44, .02, 4.22)]
# the dot: a glazed bead that happens to look annoyed
gl = Mat('bead', '#0B8A85', .09, Coat_Weight=1., Coat_Roughness=.02, Subsurface_Weight=.35, Subsurface_Radius=(.2, .6, .6), Subsurface_Scale=.12); gl.bump(gl.noise(2.2, 4), .06, .05); B = empty('bead', (1.62, -.35, .56)); B.rotation_euler = (1.32, .0, .42); pr = [(.15, -.50), (.17, -.53)] + [(.565 * math.sin(a) ** .92, -.53 * math.cos(a)) for a in np.linspace(.36, math.pi - .36, 60)] + [(.17, .53), (.15, .50), (.145, 0.), (.15, -.50)]; lathe('b', pr, gl.m, B, 120)
# what they have left to say, stitched into the wall
def stitch(pts, col, n):
    C = bez(pts, 200); seg = np.array_split(np.arange(200), n); hole = bpy.data.materials.get('hole') or Mat('hole', '#8A7A62', 1.).m
    for q in seg: a, b = C[q[0]], C[q[-1]]; a, b = a + (b - a) * .07, b - (b - a) * .07; yarn('st', bez([a + [0, .05, 0], a + [0, -.02, 0], (a + b) / 2 + [0, -.055, 0], b + [0, -.02, 0], b + [0, .05, 0]], 30), None, col, .036, TM, fuzz=.8)
wy = 2.96; SEWN = []
def sew(at, every, pts, col, m=1):  # every stitch is its own object, so an argument can be sewn and then pulled out again
    C = bez(pts, 200)
    for i, q in enumerate(np.array_split(np.arange(200), m)):
        had = set(bpy.data.objects); stitch([C[q[0]], C[(q[0] + q[-1]) // 2], C[q[-1]]], col, 1); SEWN.append(([o for o in bpy.data.objects if o not in had], at + every * i))
def arrow_(at, x0, x1, z, col, m, h=.27, every=.085):
    s = 1 if x1 > x0 else -1; sew(at, every, [(x0, wy, z), ((x0 + x1) / 2, wy, z), (x1 - s * .05, wy, z)], col, m)
    for k, dz in ((0, h), (1, -h)): sew(at + every * (m + k), every, [(x1 + s * .05, wy, z), (x1 - s * h * .5, wy, z + dz * .5), (x1 - s * h, wy, z + dz)], col)
arrow_(.55, -1.05, -2.40, 6.45, OR, 4); arrow_(1.30, 1.35, 2.50, 2.75, TE, 3); arrow_(1.95, -.55, -2.75, 7.55, OR, 6, .34, .07); arrow_(2.25, 1.05, 2.95, 3.85, TE, 5, .34, .07); arrow_(2.60, -.10, -3.05, 8.75, OR, 8, .42, .05); arrow_(2.70, .85, 3.25, 5.10, TE, 7, .42, .05)
c = Vector((0, 0, 2)); light('key', (-8.5, -10.5, 9.5), (0, 1, 2.6), .75, 2700, '#FFE9CC'); light('fill', (7, -10, 6), c, 7, 250, '#C9DBFF'); light('wall', (0, -9, 13), (0, 3, 5), 7, 560, '#FFF4E4')
AIM = camera(58, .5); DUR = 7.0; HUSH = 3.25; NUDGE = 5.22
cof = Mat('coffee', '#1C0803', .03, Coat_Weight=1., Coat_Roughness=.0).m; a = np.linspace(0, math.pi, 60); DROP = lathe('drop', [(.17 * math.sin(q) * (1 - .55 * (q / math.pi) ** 3), -.17 * math.cos(q) + .16 * (q / math.pi) ** 4) for q in a], cof, seg=80); LAMPS = [(o.data, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT']; FALL, SPLAT = 5.80, 6.02
UP = np.array(up, float); BOW = np.array([(-1.52, -.06, .42), (-1.50, 0, 1.30), (-1.02, .02, 1.92), (-.22, 0, 1.62)]); NK = np.array([-1.50, 0, 3.02])
def rot2(P, th): c_, s_ = math.cos(th), math.sin(th); return np.stack([P[:, 0] * c_ - P[:, 2] * s_, P[:, 1], P[:, 0] * s_ + P[:, 2] * c_], 1)
def line(t):
    Q = UP.copy(); g_ = kf(t, (.25, 0.), (.45, 1., 'out2'), (.62, .35), (.80, 1., 'out2'), (1.05, .30), (1.75, .30), (1.95, 1., 'out2'), (2.10, .5), (2.30, 1.1, 'out2'), (2.45, .5), (2.62, 1.2, 'out2'), (2.80, .8), (3.00, 1.25, 'out2'), (HUSH, .9), (HUSH + .35, 0.)); turn = kf(t, (HUSH + .10, 1.), (HUSH + .38, -1.), (HUSH + .85, -1.), (HUSH + 1.10, 1.)); bow = kf(t, (4.45, 0.), (NUDGE - .12, .93), (NUDGE, 1.06, 'in2'), (NUDGE + .25, .94), (6.0, .97)); sq = .05 * ring(t, .02, 15, .18) + .018 * math.sin(t * 2.3)
    H_ = rot2((Q[10:] - NK) * np.array([turn if abs(turn) > .08 else .08, 1, 1]) + np.array([0, -.5, 0]) * (1 - abs(turn)) * np.clip((Q[10:, :1] - NK[0]), 0, 2), -.27 * g_ - .92 * bow + .16 * ring(t, SPLAT, 12, .25) + .05 * math.sin(t * 34) * (g_ > .6) * (t < HUSH)); nk = NK + np.array([.66 * g_, 0, -.20 * g_]); nk = nk * (1 - bow) + BOW[3] * bow; Q[10:] = H_ + nk
    for i in (7, 8, 9): z = Q[i, 2]; Q[i, 0] += .66 * g_ * (z / 3.02) ** 1.6 - .10 * g_ * math.sin(z); Q[i] = Q[i] * (1 - bow) + BOW[i - 7] * bow
    Q[7:, 2] *= 1 - sq; Q[7:, 0] += .03 * math.sin(t * 1.7) * (Q[7:, 2] / 5); Q[3:7, 1] += .05 * np.sin(t * 1.3 + np.arange(4)); return Q
def paper(t):
    drop('line', 'line_fuzz'); yarn('line', bez(line(t), 1600), None, OR, R, TM, None, fuzz=1.1, seed=4, n=470)
    for i, (S_, at) in enumerate(sorted(SEWN, key=lambda q: -q[1])):
        gone = 3.72 + .0265 * i
        for o in S_: o.hide_render = not (at <= t < gone)
    # the bead: hops when it answers, looks round when nobody is there, rolls when nudged
    hops = [(1.28, .62), (1.54, .42), (2.20, .78), (2.48, .62), (2.74, .90), (3.00, .55), (SPLAT + .02, .34)]; z = sum(h * math.sin(seg(t, a_, a_ + .24) * math.pi) for a_, h in hops if a_ < t < a_ + .24); sq = sum(ring(t, a_ + .24, 24, .09) for a_, h in hops) * .12 - .25 * z * .5; x = 1.62 + .10 * seg(t, 1.28, 3.0) - .10 * io(seg(t, 4.2, 5.0)); x += kf(t, (NUDGE, 0.), (NUDGE + .34, .42, 'out2'), (NUDGE + .95, -.02), (NUDGE + 1.1, 0.)); yaw = kf(t, (HUSH + .05, .42), (HUSH + .30, 1.15), (HUSH + .62, 1.15), (HUSH + .92, -.55), (4.35, -.55), (4.75, -.30)); tip_ = -.20 * z - kf(t, (4.5, 0.), (5.1, .20), (NUDGE + .9, .20), (6.0, .28))
    B.location = (x, -.35, .56 + z); B.scale = (1 + .5 * sq, 1 - sq, 1 + .5 * sq); B.rotation_euler = (Matrix.Rotation((x - 1.62) / .56 + tip_, 3, 'Y') @ Euler((1.32, 0, yaw)).to_matrix()).to_euler()
    q = seg(t, FALL, SPLAT); DROP.hide_render = not (FALL <= t < SPLAT); DROP.location = (HITP[0], HITP[1], 9.5 - 9.3 * q ** 1.5); WET.outputs[0].default_value = -2. if t < SPLAT else .55 + 1.1 * EASE['out3'](seg(t, SPLAT, SPLAT + .18)) + 21. * seg(t, SPLAT + .10, 6.92) ** 2.1
    dim = 1 - io(seg(t, 6.62, 6.96)); w.node_tree.nodes['Background'].inputs[1].default_value = .35 * dim
    for L, e in LAMPS: L.energy = e * dim
    far = io(seg(t, HUSH - .1, 4.6)); near = io(seg(t, 4.5, 5.6)); at = Vector((.1, -17. - 4.6 * far + 6.0 * near, 4.1 + .9 * far - 1.8 * near)); to = Vector((0, 0, 3.75 + .55 * far - 1.55 * near)); s = .02 * (t < HUSH)
    AIM((at.x + s * shake(t, 1), at.y, at.z + s * shake(t, 2)), tuple(to), (0, -.1, 2.))
# ---------------------------------------------------------------- how they got here: clay becomes thread, clay becomes glass
PRE = 2.5; KC = 1 / .427; KP, KB = .34 * KC, .37 * KC; AX = np.array([-1.5, .0])
def clay():
    m = Mat('clayn', rough=.62, Subsurface_Weight=.10, Subsurface_Radius=(.5, .25, .15), Subsurface_Scale=.11, Specular_IOR_Level=.38); wp = m.scale(m.n('ShaderNodeNewGeometry', 0), (.427,) * 3); col = m.n('ShaderNodeHueSaturation', Color=m.n('ShaderNodeAttribute', 0, attribute_name='paint'), Hue=.5, Value=.97); m.set(**{'Base Color': m.mix(m.ramp(m.noise(3.5, 6, wp), [(.3, 0.), (.75, .30)]), col, '#5A4636'), 'Roughness': m.ramp(m.noise(12, 4, wp), [(.3, .50), (.7, .75)])})
    d = m.n('ShaderNodeVectorMath', 1, operation='DISTANCE', i0=wp, i1=m.n('ShaderNodeTexVoronoi', 2, Vector=wp, Scale=3.2)); fp = m.math('SINE', m.math('ADD', m.math('MULTIPLY', d, 260.), m.math('MULTIPLY', m.noise(5, 2, wp), 9.))); m.bump(m.math('MULTIPLY', fp, m.ramp(m.noise(2.4, 3, wp), [(.48, 0.), (.60, 1.)])), .22, .009); m.bump(m.noise(7, 5, wp), .45, .07); return m.m
CN = clay(); PIL = paint_mesh('mrest', man_rest, (-2.4, -2.1, -5.0), (2.4, 1.5, 1.6), .052, CN, key=('mrest', 3), k=.05, soft=.02); PIL.scale = (KP,) * 3
STEPS = 13; DOTS = [paint_mesh('dbead%d' % i, lambda p, i=i: dot_bead(p, i / (STEPS - 1)), (-1.8, -1.5, -1.5), (1.8, 1.2, 1.7), .030, CN, key=('dbead', i, 4), k=.03, soft=.014) for i in range(STEPS)]
# the thread that wraps him: for every height and angle, how far out does he reach?
TURN = 1.15; NH, NT = 230, 180; Z_ = np.linspace(.03, (1.50 + 4.80) * KP, NH); TH = np.arange(NT) / NT * TAU
def shell():
    g = os.path.join(figs.CACHE, 'shell_2.npz')
    if os.path.exists(g): q = np.load(g); return q['R'], q['C']
    zz, aa = np.meshgrid(Z_, TH, indexing='ij'); cs, sn = np.cos(aa).ravel(), np.sin(aa).ravel(); r = np.full(zz.size, 2.6); c_, s_ = math.cos(-TURN), math.sin(-TURN)
    def q_(r): x, y = r * cs, r * sn; return np.float32(np.stack([(x * c_ - y * s_) / KP, (x * s_ + y * c_) / KP, zz.ravel() / KP - 4.80], 1))
    for _ in range(60): P = man_rest(q_(r)); d = np.min([e for _, e in P], 0); r = np.maximum(r - .7 * KP * d, 0.)
    D = np.stack([e for _, e in P], 1); col = np.array([hexc(figs.C[k])[:3] if isinstance(figs.C[k], str) else figs.C[k][:3] for k, _ in P])[D.argmin(1)].reshape(NH, NT, 3); R = r.reshape(NH, NT); out = R.copy()
    for i in range(NH):  # taut thread bridges the gaps, widest between the legs
        w_ = 34 if Z_[i] < 2.35 * KP else 5; out[i] = np.max([np.roll(R[i], k) * math.cos(k / NT * TAU) ** (1. if w_ > 9 else .3) for k in range(-w_, w_ + 1)], 0)
    for _ in range(3): out = (np.roll(out, 1, 1) + out * 2 + np.roll(out, -1, 1)) / 4
    e = np.pad(out, ((2, 2), (0, 0)), 'edge'); out = (e[:-4] + 2 * e[1:-3] + 3 * e[2:-2] + 2 * e[3:-1] + e[4:]) / 9; np.savez(g, R=out, C=col); return out, col
SR, SC = shell(); PITCH = .088; TN = (Z_[-1] - Z_[0]) / PITCH; M_ = int(TN * 64); U_ = np.linspace(0, 1, M_); TA = math.pi + .25 + U_ * TN * TAU; i0 = np.minimum((U_ * (NH - 1)).astype(int), NH - 2); fi = U_ * (NH - 1) - i0; j = (TA / TAU * NT) % NT; j0 = j.astype(int) % NT; j1 = (j0 + 1) % NT; fj = j - np.floor(j)
RH = ((SR[i0, j0] * (1 - fi) + SR[i0 + 1, j0] * fi) * (1 - fj) + (SR[i0, j1] * (1 - fi) + SR[i0 + 1, j1] * fi) * fj) + R * .55; CH = SC[i0, j0]; ZH = Z_[i0] * (1 - fi) + Z_[i0 + 1] * fi; ZH[-40:] += np.linspace(0, .03, 40); ZH = np.maximum(ZH, R)
L0 = line(0.); LC = bez(L0, 2200); k7 = int(2200 * 7 / (len(L0) - 1)); TAIL, STAND = LC[:k7], LC[k7:]; ST = np.stack([np.interp(U_, np.linspace(0, 1, len(STAND)), STAND[:, q]) for q in range(3)], 1)
gp = bpy.data.materials['bead'].node_tree.nodes['Principled BSDF'].inputs
def prelude(s):
    """s: seconds since the cut from the city"""
    paper(0.); drop('line', 'line_fuzz'); WIND0, WIND1 = .62, 1.50; pull = seg(s, 1.56, 2.36)
    # ---- him
    PIL.hide_render = s > WIND1 + .05; face = kf(s, (.34, .35), (.60, TURN)); PIL.location = (AX[0], AX[1], 4.80 * KP); PIL.rotation_euler = (0, 0, face)
    if s >= .40:
        lead = kf(s, (.40, .25), (WIND0, 1., 'in2')); grow = seg(s, WIND0, WIND1); grow = grow * .8 + .2 * io(grow)
        k = np.clip((pull * 1.55 - .55 * (1 - U_)), 0, 1); k = k * k * (3 - 2 * k); hug = 1 + .05 * math.sin(seg(s, WIND1, WIND1 + .14) * math.pi); ro = RH * hug * (1 - k) ** 1.25 * (1 + .10 * np.sin(U_ * 40 - s * 30) * np.sin(k * math.pi)); a = TA + 5. * k; ax_ = np.stack([np.full(M_, AX[0]), np.full(M_, AX[1]), ZH], 1) * (1 - k)[:, None] + ST * k[:, None]
        tip = np.clip(1 - (grow - U_) * TN / .55, 0, 1) ** 2 * (grow < 1); ro = ro * (1 + .30 * tip); H_ = ax_ + np.stack([ro * np.cos(a), ro * np.sin(a), 0 * a], 1); col = CH * (1 - np.clip(k * 1.6, 0, 1))[:, None] * .93 + OR * (.07 + .93 * np.clip(k * 1.6, 0, 1))[:, None]
        e = H_[0]; w_ = np.linspace(0, 1, k7)[:, None] ** 6; run_ = bez(np.concatenate([L0[:5], [(-3.55, -.95, R), (-2.85, -.62, R)], [e]]), k7); m = run_ * (1 - k[0]) + TAIL * k[0]; m[-1] = e; P = np.concatenate([m, H_]); C_ = np.concatenate([np.repeat(OR[None], len(m), 0) * (1 - w_) + col[0] * w_, col]); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); reach_ = arc[len(m) - 1] * lead if s < WIND0 else np.interp(len(m) - 1 + grow * (M_ - 1), np.arange(len(P)), arc); NY = 5800
        if os.environ.get('DBG'): print('DBG', round(s, 2), 'lead', round(lead, 2), 'grow', round(grow, 3), 'reach', round(float(reach_), 2), 'tail', round(float(arc[len(m) - 1]), 2), 'total', round(float(arc[-1]), 2), [round(float(np.interp(h, np.arange(len(P)), arc)), 1) for h in (900, 1500, 2500, 4000)])
        if pull >= 1: yarn('line', bez(L0, 1600), None, OR, R, TM, None, fuzz=1.1, seed=4, n=470)
        else: UP_ = np.concatenate([np.repeat(np.array([[.1, .2, 1.]]), len(m), 0), np.stack([np.cos(a), np.sin(a), 0 * a + .05], 1)]); yarn('line', P[::-1], UP_[::-1], C_[::-1], R, TM, None, fuzz=.14, seed=4, n=NY, cut=int(max(0, 1 - reach_ / arc[-1]) * NY))
    # ---- Dot
    q = io(seg(s, .70, 1.62)); i = int(round(q * (STEPS - 1))); glass = s >= 1.66; show(DOTS, -1 if glass else i); size = KB + (.565 - KB) * q; hop = .75 * math.sin(seg(s, 1.60, 1.92) * math.pi); sq = .16 * ring(s, 1.92, 24, .10) - .10 * math.sin(seg(s, 1.50, 1.60) * math.pi) * -1; loc = Vector((1.616 + .004 * q, -.35 * q, size * (1 - .5 * sq) + hop))
    for o in DOTS: o.location = loc; o.scale = (size * (1 + .5 * sq), size * (1 + .5 * sq), size * (1 - sq)); o.rotation_euler = (-.13 * q, 0, -.25 + .67 * q)
    for o in B.children: o.hide_render = not glass
    B.location = (loc.x, loc.y, .56 + hop); B.scale = (1 + .5 * sq, 1 - sq, 1 + .5 * sq); shine = io(seg(s, 1.66, 1.95)); gp['Roughness'].default_value = .60 - .51 * shine; gp['Coat Weight'].default_value = shine
def pose(t):
    if t < PRE: prelude(t); return
    PIL.hide_render = True; show(DOTS, -1); gp['Roughness'].default_value = .09; gp['Coat Weight'].default_value = 1.
    for o in B.children: o.hide_render = False
    paper(t - PRE)
run(pose, 1.2)
