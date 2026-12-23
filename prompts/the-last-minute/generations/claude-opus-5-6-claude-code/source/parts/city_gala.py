"""City: midnight, 56.0 to 60.0. Every burst follows real motion: stars leave fast, the air stops them, they droop, glow out and shed glitter that falls; smoke stays behind and is lit
from inside. Four depths: over the near roofs, over the river, over the far bank, along the horizon. All of it is computed from one clock, so nothing flickers."""
from parts.city_kit import *
import timeline as tl
G_ = {}
#          drag, fall, seconds of glowing trail, life, share of glitter, width
KIND = dict(gold=(1.70, 8.6, .95, 3.8, 1.0, 1.0), white=(2.10, 7.0, .42, 2.7, .55, 1.0), kamuro=(1.35, 9.8, 1.75, 5.2, 1.5, .85), palm=(1.05, 9.8, 1.50, 3.9, 0, 1.9), peony=(2.40, 6.0, .30, 2.3, .3, 1.0))
FIRST = (22.0, 300.0, 322.0, 56.42, 54)      # the rocket that hangs in the stopped sky all through the film, and bursts first (x, y, z, film second, radius)
W0 = lambda film: 1.0 + film - 56.0          # film time to world time
def burst(s, key, c, t0, R, n, kind, far=1.0, glit=8, seg=15):
    r = rng('gala', key); drag, grav, trail, life, share, wid = KIND[kind]; c = np.asarray(c, float); wid *= .135 * far
    if kind == 'palm': n = 15; k = np.arange(n) + .5; ph = np.arccos(1 - 1.55 * k / n); th = k * 2.39996; d = np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), np.cos(ph)], -1) + r.normal(size=(n, 3)) * .05
    else: d = r.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]; sp = R * drag / (1 - math.exp(-drag * 1.35)) * ((.90 + .14 * r.random(n)) if kind in ('peony', 'white', 'palm') else (.62 + .42 * r.random(n) ** .6)); v = d * sp[:, None]; hue = r.random() * .8 if kind != 'white' else 1.7
    s.stars(c, v, t0, trail * r.uniform(.8, 1.15, n), life * r.uniform(.82, 1.1, n), drag, grav, wid * r.uniform(.6, 1.3, n), (.45 if kind != 'kamuro' else .30) + 1.0 * r.random(n) ** 1.6, seg, hue)
    if kind in ('gold', 'kamuro', 'white') and far < 3: m = max(6, n // 7); q = r.normal(size=(m, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; s.stars(c, q * sp.mean() * .42, t0 + .02, .5, 1.7, drag, grav, wid, 1.2, 8, 1.6)      # a paler heart
    m = int(n * glit * share) if kind != 'palm' else int(n * glit * 7)
    if m:
        i = r.integers(0, n, m); ts = r.uniform(.10, 2.9 if kind in ('kamuro', 'palm') else 2.1, m); p = s.where(c, v[i], ts, drag, grav); u = v[i] * (np.exp(-drag * ts) * .22)[:, None] + r.normal(size=(m, 3)) * (1.4 + far * .5); s.stars(p, u, t0 + ts, r.uniform(.10, .30, m), r.uniform(.5, 1.7, m), 1.2, 7.0, wid / KIND[kind][5] * r.uniform(.55, 1.15, m), r.uniform(.35, 1.35, m), 3, hue)
def comet(s, x, y, c, t0, T=1.5, far=1.0, key=0):
    """the shell on its way up: a thin tail that sheds sparks"""
    r = rng('comet', key); dr, g = .55, 9.8; k = (1 - math.exp(-dr * T)) / dr; p = np.array([x, y, 100.0]); v = (np.asarray(c, float) - p + np.array([0, 0, g * (T - k) / dr])) / k; s.stars([p], [v], t0 - T, .42, T + .02, dr, g, .15 * far, .62, 12, .5); m = 46; ts = r.uniform(.1, T - .05, m); q = s.where(p, np.repeat(v[None], m, 0), ts, dr, g); s.stars(q, v * np.exp(-dr * ts)[:, None] * .10 + r.normal(size=(m, 3)) * 1.1, t0 - T + ts, .16, r.uniform(.4, .9, m), 1.4, 7, .11 * far, r.uniform(.35, .9, m), 3, .4)
def plan():
    """(x, y, z, film second, radius, stars, kind, width factor, glitter, segments)"""
    r = rng('gala plan'); P = [(*FIRST[:4], FIRST[4], 210, 'gold', .95, 9, 16), (-96, 262, 338, 56.78, 48, 180, 'kamuro', .85, 8, 16), (120, 280, 318, 56.98, 46, 150, 'white', .88, 8, 14), (-22, 246, 352, 57.22, 50, 170, 'gold', .8, 9, 15), (-172, 300, 296, 57.36, 46, 165, 'gold', .95, 8, 15), (62, 262, 350, 57.50, 44, 15, 'palm', .9, 8, 18)]
    P += [(-196, 236, 330, 58.92, 92, 260, 'kamuro', .85, 8, 17), (22, 262, 352, 59.14, 98, 280, 'kamuro', .9, 8, 17), (214, 240, 326, 59.34, 88, 240, 'gold', .88, 8, 16), (-84, 262, 330, 59.56, 78, 230, 'kamuro', .9, 8, 16), (120, 262, 344, 59.68, 72, 210, 'gold', .9, 8, 16)]
    A = [(-215, 318, 58, 'gold'), (190, 330, 60, 'kamuro'), (-60, 285, 50, 'white'), (300, 292, 58, 'gold'), (-318, 300, 62, 'kamuro'), (78, 268, 50, 'peony'), (-138, 322, 66, 'kamuro'), (150, 262, 48, 'gold'), (8, 330, 68, 'kamuro'), (-262, 258, 50, 'white'), (248, 330, 62, 'gold'), (-92, 262, 52, 'palm'), (62, 322, 58, 'gold'), (330, 268, 54, 'white'), (-190, 268, 52, 'gold'), (118, 330, 60, 'kamuro'), (-30, 270, 46, 'gold')]
    for i, (x, z, R, k) in enumerate(A): u = i / (len(A) - 1); P.append((x, 330 + r.uniform(-25, 40), z + r.uniform(-8, 8), 57.62 + 2.08 * u ** .88, R * 1.12, dict(kamuro=230, palm=15).get(k, 165), k, 1.0, 8, 16))
    ks = ['gold', 'kamuro', 'gold', 'white', 'gold', 'peony', 'kamuro', 'palm']
    for n, y, x1, z0, z1, R, st, w, gl, sg, a, b in ((24, 720, 640, 262, 400, 62, 110, 1.9, 4, 12, 57.2, 59.8), (24, 1320, 1240, 300, 520, 72, 80, 3.4, 1.6, 9, 57.0, 59.85), (34, 2700, 2650, 380, 820, 120, 46, 6.6, 0, 7, 56.9, 59.9)):
        xs = (np.arange(n) + .5) / n * 2 * x1 - x1; r.shuffle(xs)
        for i in range(n): u = (i + r.random() * .6) / n; P.append((xs[i] + r.normal() * x1 * .03, y * r.uniform(.92, 1.1), z0 + (z1 - z0) * r.random() ** 1.2, a + (b - a) * u ** .72, R * r.uniform(.8, 1.15), st, ks[int(r.integers(8))], w, gl, sg))
    # other parts of the city have been waiting too: small, far and low over the hills, left and right of the tower, in the half second when the sky is still empty. Wider than 2.5 = too far to see the rocket climb
    P += [(513, 1240, 466, 56.27, 58, 84, 'gold', 3.0, 1.8, 10), (-676, 1180, 511, 56.40, 54, 84, 'kamuro', 2.9, 1.8, 10), (975, 1420, 646, 56.54, 68, 80, 'gold', 3.3, 1.6, 10), (462, 1520, 652, 56.68, 62, 80, 'white', 3.4, 1.6, 10), (-990, 1300, 635, 56.77, 62, 80, 'gold', 3.2, 1.6, 10), (723, 1200, 494, 56.99, 56, 84, 'kamuro', 3.0, 1.8, 10)]
    return P
def build(c, Sky):
    G_.clear(); s = Sky(); s.tail = lambda q: .10 + 1.05 * (1 - q) ** 2.1; s.shine = (12.0, 1.5, 1.05); P = plan(); r = rng('gala up'); L = []
    for i, (x, y, z, t, R, n, k, w, gl, sg) in enumerate(P):
        burst(s, i, (x, y, z), W0(t), R, n, k, w, gl, sg); L.append((W0(t), x / max(y, 1), (1.0 if w < 1.1 else .45 if w < 2 else .22 if w < 4 else .10) * (1.25 if k == 'kamuro' else 1), KIND[k][3]))
        if i == 0: comet(s, x + 26, y, (x, y, z), W0(t), 2.3, w, 'first'); continue
        if w < 2.5: T = min(r.uniform(1.0, 1.5), t - 56.02); T > .5 and comet(s, x + r.normal() * 14, y, (x, y, z), W0(t), T, w, i)
    first = None; G_['parts'] = []
    for i, (q, a, b) in enumerate(s.shares(.5)): o = ghost(q.build(c, f'gala_{i}', first), True, False, False, False, True); first = first or o; G_['parts'].append((o, a - .06, b + .06, q.n)); dynval(o, 'hide_render')
    G_['L'] = np.array(L); print(f'[city] midnight: {len(P)} bursts, {s.n / 1e3:.0f}k points')
    # smoke: one soft card per burst, facing us; it opens with the stars, drifts, and glows while they burn
    eye = np.array([0, -35, 158.0]); Vs, F, U, A = [], [], [], []
    for i, (x, y, z, t, R, n, k, w, gl, sg) in enumerate(P):
        if w > 4: continue
        p = np.array([x, y, z], float); d = p - eye; d /= np.linalg.norm(d); a = np.cross(d, (0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(a, d); q = R * 1.25; j = len(Vs) * 4; p = p + d * 6; Vs.append([p + q * (sx * a + sy * b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); F.append((j, j + 1, j + 2, j + 3)); U += [(sx, sy, r.random()) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A += [(W0(t), 1.0 if w < 1.5 else .7 if w < 3 else .5, KIND[k][3])] * 4
    me = mesh('gala_smoke', np.concatenate(Vs), np.array(F))
    for nme, X in (('su', U), ('sv', A)): at = me.attributes.new(nme, 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.asarray(X, np.float32).ravel())
    with NewMat('c_galasmoke') as m:
        u, v, sd = xyz(attr('su')); t0, k, lf = xyz(attr('sv')); now = nd('ShaderNodeValue'); now.k.node.name = 'now'; age = now - t0; ag = mx(age, 0.0); gro = 1.0 - ex(ag * -1.7) * .72; uu, vv = (u - ag * .035) / gro, (v + ag * .02) / gro; rr = M('SQRT', uu * uu + vv * vv); q = vec(uu * 1.9, vv * 1.9, sd * 60.0); n = noise(q, 1.0, 6.0, .60, .7); n2 = noise(vec(uu * 5.0, vv * 5.0, sd * 60.0), 1.0, 4.0, .6)
        al = step(n * .75 + n2 * .25 + (1.0 - rr) * .42, .50, .92) * (1.0 - step(rr, .55, 1.0)) * step(age, 0.0, .8) * .58 * k; hot = ex(ag * -1.0) * (1.0 - step(rr, .0, .95)) * 1.15 + ex(ag * -.6) * .15; e = G.nt.nodes.new('ShaderNodeEmission'); feed(e.inputs[0], mix(step(ag, .0, 2.5), (1, .66, .33), (.80, .56, .40))); feed(e.inputs[1], hot * (n2 * 1.3 + .30) + .026); tr = G.nt.nodes.new('ShaderNodeBsdfTransparent'); mm = G.nt.nodes.new('ShaderNodeMixShader'); feed(mm.inputs[0], al); feed(mm.inputs[1], V(tr.outputs[0])); feed(mm.inputs[2], V(e.outputs[0])); m.out(V(mm.outputs[0]))
    m.m['nohaze'] = 1; o = add('gala_smoke', me, c, mat=m.m); ghost(o, True, False, False, False, True); G_['smoke'] = m.m.node_tree.nodes['now'].outputs[0]; dynval(m.m.node_tree, 'nodes["now"].outputs[0].default_value')
    # the same bursts as soft round lights that only mirrors see: calm reflections in the river and the windows, no sparkle noise
    Vs, F, A = [], [], []
    for i, (x, y, z, t, R, n, k, w, gl, sg) in enumerate(P):
        p = np.array([x, y, z], float); d = p - np.array([0, 340, 86.0]); d /= np.linalg.norm(d); a = np.cross(d, (0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(a, d); j = len(Vs) * 4; q = R * 1.1; Vs.append([p + q * (sx * a + sy * b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); F.append((j, j + 1, j + 2, j + 3)); A += [(W0(t), 1.0, KIND[k][3])] * 4
    me = mesh('gala_mirror', np.concatenate(Vs), np.array(F))
    for nme, X in (('su', [(sx, sy, 0.0) for _ in P for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), ('sv', A)): at = me.attributes.new(nme, 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.asarray(X, np.float32).ravel())
    with NewMat('c_galamirror') as mr:
        u, v, _ = xyz(attr('su')); t0, k, lf = xyz(attr('sv')); now = nd('ShaderNodeValue'); now.k.node.name = 'now'; ag = mx(now - t0, 0.0); gro = 1.0 - ex(ag * -2.2) * .85; rr = M('SQRT', u * u + v * v) / gro; e = G.nt.nodes.new('ShaderNodeEmission'); feed(e.inputs[0], (1, .66, .33)); feed(e.inputs[1], ex(rr * rr * -3.2) * (1.0 - step(rr, .75, 1.0)) * step(ag, 0.0, .45) * ex(ag * -.75) * (1.0 - step(ag / lf, .7, 1.0)) * 11.0); tr = G.nt.nodes.new('ShaderNodeBsdfTransparent'); ad = G.nt.nodes.new('ShaderNodeAddShader'); feed(ad.inputs[0], V(e.outputs[0])); feed(ad.inputs[1], V(tr.outputs[0])); mr.out(V(ad.outputs[0]))
    mr.m['nohaze'] = 1; ghost(add('gala_mirror', me, c, mat=mr.m), False, False, False, True, False); G_['mirror'] = mr.m.node_tree.nodes['now'].outputs[0]; dynval(mr.m.node_tree, 'nodes["now"].outputs[0].default_value')
    # its light on roofs and streets: three wide soft lights, left, middle and right
    G_['sun'] = []
    for x, pos in ((-1, (-330, 190, 300)), (0, (20, 420, 470)), (1, (340, 160, 290))): o = lamp('gala_light', c, pos, 'SUN', (0, 60, 120), .01, math.radians(26), (1, .69, .37)); G_['sun'].append((o.data, x * .8)); dynval(o.data, 'energy')
    nt = bpy.context.scene.world.node_tree; G_['sky'] = nt.nodes['gala'].outputs[0]; dynval(nt, 'nodes["gala"].outputs[0].default_value')
def level(w, side=None):
    """how bright the sky burns at world time w; side: only from this direction"""
    L = G_['L']; a = np.maximum(w - L[:, 0], 0); b = sm(a / .60) * np.exp(-a * .42) * np.clip(1 - (a / L[:, 3]) ** 3, 0, 1) * L[:, 2]
    if side is not None: b = b * np.exp(-((np.clip(L[:, 1], -1.2, 1.2) - side) / .62) ** 2)
    return float(b.sum())
def pose(t):
    if 'L' not in G_: return
    w = tl.world(t)
    for o, a, b, _ in G_['parts']: o.hide_render = not a < w < b
    G_['smoke'].default_value = w; G_['mirror'].default_value = w; G_['sky'].default_value = level(w) / 19
    for l, x in G_['sun']: l.energy = .27 * level(w, x) + .001
