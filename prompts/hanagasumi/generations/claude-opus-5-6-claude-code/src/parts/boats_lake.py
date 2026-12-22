"""Life on the lake: ducks with ducklings, a heron on the old mooring stakes, koi, and the leaping koi with its splash."""
from boats_birds import *
def on_water(name, t, sx, dist):
    """Point of the lake seen at screen x sx (0..1) in shot name at time t, at a ground distance."""
    p, F, R, U, lens, _ = cam_frame(name, t); d = F + R * (sx * 2 - 1) * 18 / lens; d = d[:2] / np.hypot(*F[:2]); return p[:2] + d * dist
# ---------------------------------------------------------------- koi
KOI = [('kohaku', (.64, .60, .54), (.42, .060, .025), None), ('ogon', (.72, .42, .08), (.60, .30, .04), None), ('sanke', (.66, .62, .56), (.44, .05, .02), (.02, .02, .022)), ('red', (.45, .09, .025), (.50, .20, .06), None), ('showa', (.03, .03, .034), (.45, .055, .02), (.75, .72, .68)), ('white', (.66, .63, .57), (.74, .70, .60), None)]
def koi(kind, ln=.6, seed=0, fine=1):
    """One koi along +X, nose forward, z up. Returns G; the swimming bend is added by swim()."""
    g = G(seed); n, k = (54, 26) if fine else (26, 14); u = np.linspace(0, 1, n); a = np.arange(k) * TAU / k; rz = ln * np.interp(u, [0, .02, .08, .2, .38, .6, .8, .92, 1], [.006, .032, .064, .100, .116, .098, .056, .037, .038]); ry = ln * np.interp(u, [0, .02, .08, .2, .38, .6, .8, .92, 1], [.006, .038, .066, .090, .096, .076, .038, .016, .010]); x = ln * (.5 - u * .82); V = np.stack([np.repeat(x[:, None], k, 1), ry[:, None] * np.cos(a), rz[:, None] * np.sin(a) - .006 * ln * np.cos(u * 6)[:, None]], -1)
    _, base, c1, c2 = kind; top = np.sin(a)[None] * np.ones((n, 1)); U = np.repeat(u[:, None], k, 1); A = np.cos(a)[None] * np.ones((n, 1)); c = np.ones((n, k, 3)) * base; f = L.fbm(U * 5.2 + seed * 3.7, A * 1.1 + seed, seed, 3); m = (f > .02) & (top > -.35 + .5 * f) & (U > .04) & (U < .94); c[m] = c1
    if c2 is not None: m = L.fbm(U * 9 + seed, A * 2.1 - seed, seed + 5, 3) > .42; m &= top > -.2; c[m] = c2
    c = c * (1 - .30 * (np.clip(-top, 0, 1) < -1)[..., None]); sc = .5 + .5 * np.cos(U * 46 * math.pi + math.pi * ((np.arange(k) % 2)[None])); c = c * (1 - .22 * (sc * (U > .2) * (U < .95) * (top > -.6))[..., None]); c = np.where((top < -.3)[..., None], c * .6 + .4 * np.array([.78, .74, .66]) * (1 if kind[0] != 'showa' else .3), c); wc = np.stack([V[..., 0], np.repeat((a * .06)[None], n, 0), 0 * U], -1); g.add(V, ring_faces(n, k)[:, ::-1], None, 0, wc, .5, c.reshape(-1, 3), True)
    fin = np.array(base) * .9 if kind[0] != 'ogon' else np.array(base); rib = lambda P: P
    def web(root, tip, m=8, q=5, col=fin):      # fin: rays from a root line to a tip line, a little ragged
        w = np.linspace(0, 1, m)[:, None]; r = np.asarray(root, float); t = np.asarray(tip, float); R = cr(r, w[:, 0]) if len(r) > 2 else r[0] + (r[1] - r[0]) * w; T = cr(t, w[:, 0]) if len(t) > 2 else t[0] + (t[1] - t[0]) * w; s = np.linspace(0, 1, q); V = R[:, None] * (1 - s[:, None]) + T[:, None] * s[:, None]; g.add(V, ring_faces(m, q, False), None, 1, None, .5, np.clip(np.repeat((col * np.where(np.arange(m) % 2, 1.0, .82)[:, None])[:, None], q, 1), 0, 1).reshape(-1, 3), True)
    l = ln; tb = x[-1]; web([(tb + .02 * l, 0, -.036 * l), (tb + .02 * l, 0, .036 * l)], [(tb - .20 * l, 0, -.135 * l), (tb - .15 * l, 0, -.06 * l), (tb - .105 * l, 0, 0), (tb - .15 * l, 0, .07 * l), (tb - .21 * l, 0, .145 * l)], 13); web([(.16 * l, 0, .096 * l), (0, 0, .092 * l), (-.14 * l, 0, .066 * l)], [(.10 * l, 0, .165 * l), (-.06 * l, 0, .150 * l), (-.20 * l, 0, .100 * l)], 12)
    for s in (1, -1): web([(.27 * l, s * .055 * l, -.045 * l), (.22 * l, s * .06 * l, -.055 * l)], [(.22 * l, s * .20 * l, -.060 * l), (.13 * l, s * .19 * l, -.075 * l), (.12 * l, s * .10 * l, -.075 * l)], 8); web([(-.02 * l, s * .035 * l, -.088 * l), (-.06 * l, s * .035 * l, -.083 * l)], [(-.08 * l, s * .10 * l, -.125 * l), (-.14 * l, s * .06 * l, -.115 * l)], 6); g.ball((.435 * l, s * .043 * l, .016 * l), .0105 * l, 8, 0, (.012, .010, .008)); g.tube([(.475 * l, s * .02 * l, -.022 * l), (.49 * l, s * .034 * l, -.045 * l), (.475 * l, s * .04 * l, -.06 * l)], (.004 * l, .003 * l, .001 * l), 5, 0, col=np.array(base) * .8)
    web([(-.20 * l, 0, -.058 * l), (-.26 * l, 0, -.044 * l)], [(-.27 * l, 0, -.13 * l), (-.32 * l, 0, -.095 * l)], 6); return g
def swim(V, ln, ph, amp=1.0, bend=0.0):
    """Body wave: grows towards the tail. bend: steady curl to one side."""
    s = .5 - V[:, 0] / ln; A = ln * amp * (.012 + .085 * np.clip(s, 0, 1.3) ** 1.8); q = TAU * (ph - .85 * s); y = A * np.sin(q); d = -A * TAU * .85 * np.cos(q) / ln; y2 = bend * ln * (s - .45) ** 2; d2 = 2 * bend * (s - .45); dy = -(d + d2); W_ = V.copy(); W_[:, 1] = V[:, 1] + y + y2; W_[:, 0] = V[:, 0] - V[:, 1] * dy; return W_
def arch(V, th):
    """Bent like a bow in the upright plane: nose and tail th radians apart, both down."""
    k = th / .86 / max(np.ptp(V[:, 0]), 1e-6); a = k * V[:, 0]; W_ = V.copy(); W_[:, 0] = np.sin(a) / k + V[:, 2] * np.sin(a); W_[:, 2] = -(1 - np.cos(a)) / k + V[:, 2] * np.cos(a); return W_
def koi_mats(W): return [painted(W, 'koi', .22, vary=.05, scale=180, bumps=.05, coat=.8), painted(W, 'fin', .3, trans=.55, vary=.1, scale=90, coat=.3)]
PRINT = (320, 206, -.10, 1.12, .39)      # koi print: columns, rows, from where to where along the fish (0 nose, 1 tail tip), half width; both in body lengths
def koi_print(kind, dep, ln, seed):
    """What the camera sees of a koi dep metres down, laid flat: colour and strength. Water over it takes the edge off, dims it and pulls it to the lake's own green-brown."""
    nu, nv, u0, u1, vm = PRINT; U, Y = np.meshgrid(np.linspace(u0, u1, nu), np.linspace(-vm, vm, nv)); ay = np.abs(Y); _, base, c1, c2 = kind; base = np.array(base); w = np.interp(U, [0, .012, .04, .10, .20, .32, .48, .64, .78, .88, .90], [0, .030, .056, .082, .102, .108, .096, .066, .036, .024, 0]); body = ss(-.004, .006, w - ay) * (U > 0)
    f = L.fbm(U * 4.6 + seed * 3.7, Y * 7 + seed, seed, 3); c = base * np.ones((*U.shape, 3)); k = (ss(-.02, .06, f) * ss(.03, .07, U) * ss(.92, .84, U))[..., None]; c = c * (1 - k) + np.array(c1) * k
    if c2 is not None: k = ss(.26, .34, L.fbm(U * 8 + seed, Y * 12 - seed, seed + 5, 3))[..., None] * ss(.72, .62, U)[..., None]; c = c * (1 - k) + np.array(c2) * k
    c = c * (.50 + .50 * np.sqrt(np.clip(1 - (ay / np.maximum(w, 1e-3)) ** 2, 0, 1)))[..., None] * (1 - .35 * np.exp(-(Y / .008) ** 2) * ss(.32, .40, U) * ss(.72, .60, U))[..., None]      # round back, darker flanks, the folded fin along the ridge
    for sg in (1, -1): c = c * (1 - .85 * np.exp(-((U - .085) ** 2 + (Y - sg * .056) ** 2) / .010 ** 2))[..., None]
    fin = np.zeros(U.shape); fc = (.55 * base + .45 * np.array([.62, .58, .50])) if kind[0] != 'showa' else np.array([.30, .28, .26])
    def paddle_(root, ang, l, wd, a):      # one fin: a rounded fan, thinner to its edge
        for sg in (1, -1): x, y = U - root[0], sg * Y - root[1]; q = (x * math.cos(ang) + y * math.sin(ang)) / l; r = (-x * math.sin(ang) + y * math.cos(ang)); hw = wd * (.30 + .70 * np.sin(np.clip(q, 0, 1) ** .75 * math.pi * .80)); m = ss(-.02, .10, q) * ss(1.02, .86, q + .10 * (r / wd) ** 2) * ss(-.004, .008, hw - np.abs(r)) * a * (1 - .45 * np.clip(q, 0, 1)) * (.86 + .14 * np.cos(r / wd * 16)); np.maximum(fin, m, out=fin)
    paddle_((.200, .052), math.radians(54), .205, .052, .80); paddle_((.48, .052), math.radians(40), .125, .030, .60); q = (U - .84) / (.16 - .055 * np.clip(1 - ay / .09, 0, 1)); np.maximum(fin, ss(0, .12, q) * ss(1.02, .80, q) * ss(-.004, .010, .020 + .078 * np.clip(q, 0, 1) - ay) * .80 * (1 - .4 * np.clip(q, 0, 1)), out=fin)
    a = np.maximum(body, fin * (1 - body)); c = c * body[..., None] + fc * (1 - body)[..., None]; px = (u1 - u0) * ln / nu; sg = (.006 + .030 * dep) / px; g = np.exp(-.5 * (np.arange(-40, 41) / sg) ** 2); g /= g.sum(); T = np.dstack([c * a[..., None], a]); T = np.apply_along_axis(np.convolve, 0, T, g, 'same'); T = np.apply_along_axis(np.convolve, 1, T, g, 'same')
    a = T[..., 3]; c = T[..., :3] / np.maximum(a, 1e-4)[..., None]; m = 1 - math.exp(-1.7 * dep); return np.dstack([np.where(a[..., None] > 1e-3, c, fc) * (1 - m) + np.array([.017, .036, .027]) * m, a * .84 * math.exp(-1.15 * dep)])
def under_mat(W, name, im):
    """Fish under the surface. It uses the water's own live ripples: they shift what is seen, and where a ripple mirrors the bright sky the fish is gone."""
    def b(n):
        vm = lambda op, a, b=None, **k: n('ShaderNodeVectorMath', {0: a, **({1: b} if b is not None else {}), **k}, operation=op); P = n('ShaderNodeNewGeometry').outputs['Position']; xyz = lambda x, y, z=0.0: n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z}).outputs[0]; M = lambda op, *a: n.math(op, *a); sp = lambda v: n('ShaderNodeSeparateXYZ', {0: v}).outputs
        if getattr(W, 'ripple_nodes', None) is not None:      # the same two pictures and the same drifting gusts as the lake's surface
            tv = n('ShaderNodeValue').outputs[0]; W.tick.append(lambda fr: setattr(tv, 'default_value', fr['t'])); wd = math.radians(22); px, py, _ = sp(P)
            def tex(size): q = n('ShaderNodeTexImage', {'Vector': n('ShaderNodeMapping', {'Vector': P, 'Scale': (1 / size, 1 / size, 1)}).outputs[0]}, interpolation='Cubic'); W.ripple_nodes.append(q); return q
            a = sp(tex(W.ripple_size[0]).outputs[0]); q = tex(W.ripple_size[1]); z2, w2 = sp(q.outputs[0])[2], q.outputs[1]; al = M('ADD', M('MULTIPLY', px, math.cos(wd)), M('MULTIPLY', py, math.sin(wd))); ac = M('SUBTRACT', M('MULTIPLY', py, math.cos(wd)), M('MULTIPLY', px, math.sin(wd)))
            g = n('ShaderNodeTexNoise', {'Vector': xyz(M('MULTIPLY', M('SUBTRACT', al, M('MULTIPLY', tv, .9)), .020), M('MULTIPLY', ac, .062), M('MULTIPLY', tv, .02)), 'Scale': 1.0, 'Detail': 4, 'Roughness': .55, 'Distortion': .7}).outputs[0]; amp = M('MULTIPLY_ADD', n('ShaderNodeMapRange', {0: g, 1: .49, 2: .68}, interpolation_type='SMOOTHSTEP').outputs[0], .069, .016)
            s = vm('SCALE', xyz(M('ADD', a[0], M('MULTIPLY', z2, .8)), M('ADD', a[1], M('MULTIPLY', w2, .8))), Scale=amp).outputs[0]
        else: s = vm('MULTIPLY', vm('SUBTRACT', n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 4.0, 'Detail': 3}).outputs[1], (.5, .5, .5)).outputs[0], (.25, .25, 0)).outputs[0]
        N = vm('NORMALIZE', vm('SUBTRACT', (0, 0, 1), s).outputs[0]).outputs[0]; F = n('ShaderNodeFresnel', {'IOR': 1.333, 'Normal': N}).outputs[0]; dot = lambda v: vm('DOT_PRODUCT', s, v).outputs['Value']
        q = n('ShaderNodeTexImage', {'Vector': vm('ADD', n.attr('spot', out='Vector'), xyz(dot(n.attr('gu', out='Vector')), dot(n.attr('gv', out='Vector')))).outputs[0]}, image=im, extension='CLIP'); hide = n('ShaderNodeMapRange', {0: F, 1: .24, 2: .62, 3: 1.0, 4: .10}, interpolation_type='SMOOTHSTEP').outputs[0]
        return M('MULTIPLY', q.outputs[1], hide), n('ShaderNodeMixShader', {0: F, 1: n('ShaderNodeBsdfDiffuse', {0: q.outputs[0]}), 2: n('ShaderNodeBsdfGlossy', {'Roughness': .03, 'Normal': N})})
    return W.mat(f'{name}_under', b)
def shoal(W, mv, name, places, seed=0):
    """places: list of (x, y, heading, depth of the back, length, kind).
    The lake lets nothing show from below where it is deep, so each fish is a soft print on a strip of mesh lying on the surface, at the spot where the bent line of sight to the fish goes through. The strip swims."""
    rg = np.random.default_rng(seed); film = W.shot in [q[0] for q in L.SHOTS]; T0 = next((q[1] / L.FPS for q in L.SHOTS if q[0] == W.shot), 0.0); nu, nv, u0, u1, vm = PRINT; n = len(places); A = np.vstack([koi_print(KOI[p[5]], p[3], p[4], seed + i) for i, p in enumerate(places)]); im = bpy.data.images.new(f'boats_{name}', nu, nv * n, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.use_half_precision = True; im.pixels.foreach_set(A.astype('f4').ravel()); im.update()
    mu, mw = 48, 9; u, v = np.linspace(u0, u1, mu), np.linspace(-vm, vm, mw); UU, VV = np.meshgrid(u, v, indexing='ij'); q0 = ring_faces(mu, mw, False); Q = np.concatenate([q0 + i * mu * mw for i in range(n)]); spot = np.concatenate([np.stack([(UU - u0) / (u1 - u0), (i + (VV + vm) / (2 * vm)) / n, 0 * UU], -1).reshape(-1, 3) for i in range(n)]); ph, w, f, sp_ = rg.uniform(0, TAU, n), rg.uniform(.10, .26, n) * rg.choice([-1, 1], n), rg.uniform(.9, 1.3, n), rg.uniform(.28, .45, n)
    ob = raw_mesh(W, name, np.zeros((len(spot), 3)), Q, None, [under_mat(W, name, im)], None, True, dict(spot=('FLOAT_VECTOR', spot), gu=('FLOAT_VECTOR', 0 * spot), gv=('FLOAT_VECTOR', 0 * spot))); ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False; me = ob.data
    def shape(t):
        out, G1, G2 = [], [], []; C = cam_frame(W.shot, t)[0] if film else None
        for i, (x, y, h0, dep, ln, _) in enumerate(places):
            q = t - T0; h = h0 + w[i] * q; r = sp_[i] / w[i]; cx, cy = x + r * (math.sin(h) - math.sin(h0)), y - r * (math.cos(h) - math.cos(h0)); s = np.clip(u, 0, 1.12); am = ln * (.010 + .056 * s ** 1.5); a = TAU * (f[i] * t - .95 * u) + ph[i]; lat = am * np.sin(a) + ln * .12 * math.sin(.5 * t + ph[i]) * (s - .4) ** 2; X = ln * (.42 - u); d = np.gradient(lat, X); l = np.sqrt(1 + d * d); bx, by = X[:, None] - VV * ln * (d / l)[:, None], lat[:, None] + VV * ln * (1 / l)[:, None]; c, z = math.cos(h), math.sin(h); wx, wy = bx * c - by * z, bx * z + by * c
            if film:      # seen nearer to the camera by depth times the tangent of the bent ray, and a little taller than it would be from so low
                e = np.array([cx, cy]) - C[:2]; D = np.linalg.norm(e); e = e / D; si = math.sin(math.atan2(D, max(C[2] - L.WATER, .2))) / 1.333; al = wx * e[0] + wy * e[1]; k = .65 * al - dep * si / math.sqrt(1 - si * si); wx, wy = wx + e[0] * k, wy + e[1] * k
            xu, xv, yu, yv = np.gradient(wx, u, axis=0), np.gradient(wx, v, axis=1), np.gradient(wy, u, axis=0), np.gradient(wy, v, axis=1); D_ = xu * yv - xv * yu; D_ = np.where(np.abs(D_) < .02, .02 * np.sign(D_ + 1e-9), D_); K = 2.7 * (dep + .06); o = 0 * wx
            out.append(np.stack([cx + wx, cy + wy, o + L.WATER + .0012 + .0004 * i], -1)); G1.append(np.stack([yv, -xv, o], -1) / D_[..., None] * K / (u1 - u0)); G2.append(np.stack([-yu, xu, o], -1) / D_[..., None] * K / (2 * vm * n))
        for k, g in (('gu', G1), ('gv', G2)): me.attributes[k].data.foreach_set('vector', np.concatenate(g).astype('f4').ravel())
        return np.concatenate(out).reshape(-1, 3)
    mv.verts(ob, shape, False); return shape, A

# ---------------------------------------------------------------- ripples laid over the lake: rings and little wakes
def water_skin(W):
    """Same look as the deep lake, with slopes of its own; clear where the ripples die out."""
    def b(n):
        s = n.attr('slope', out='Vector'); N = n('ShaderNodeVectorMath', {0: n('ShaderNodeVectorMath', {0: (0, 0, 1), 1: s}, operation='SUBTRACT').outputs[0]}, operation='NORMALIZE').outputs[0]; f = n('ShaderNodeFresnel', {'IOR': 1.333, 'Normal': N}); wt = n.mix(rmap(n, n.attr('white'), .25, 1), (.012, .034, .028, 1), (.62, .62, .58, 1)); return n.attr('mask'), n('ShaderNodeMixShader', {0: f, 1: n('ShaderNodeBsdfDiffuse', {0: wt}), 2: n('ShaderNodeBsdfGlossy', {'Roughness': .03, 'Normal': N})})
    return W.mat('ripple', b)
class Ripple:
    """Round patch of water, m rings by k spokes; fn(t) -> centre, heading, slopes (m,k,3) in its own frame, mask (m,k), white (m,k)."""
    def __init__(s, W, name, rad, fn, m=90, k=72, z=.0035):
        s.r = rad * np.linspace(.001, 1, m) ** 1.15; s.a = np.arange(k) * TAU / k; R, A = np.meshgrid(s.r, s.a, indexing='ij'); s.R, s.A, s.X, s.Y = R, A, R * np.cos(A), R * np.sin(A); s.fn, s.z = fn, z; s.fade = ss(1, .72, R / rad); V = np.stack([s.X, s.Y, 0 * R], -1).reshape(-1, 3); Z = np.zeros(len(V)); s.ob = raw_mesh(W, name, V, ring_faces(m, k), None, [water_skin(W)], None, True, dict(slope=('FLOAT_VECTOR', 0 * V), mask=('FLOAT', Z), white=('FLOAT', Z))); W.tick.append(s.tick)
    def tick(s, fr):
        c, h, S, M, Wh = s.fn(s, fr['t']); co, si = math.cos(h), math.sin(h); S = np.stack([S[..., 0] * co - S[..., 1] * si, S[..., 0] * si + S[..., 1] * co, 0 * S[..., 0]], -1); me = s.ob.data; s.ob.location = (c[0], c[1], L.WATER + s.z); s.ob.rotation_euler = (0, 0, h); s.ob.hide_render = bool(M.max() < .004)
        for a, v, k in (('slope', S, 'vector'), ('mask', M * s.fade, 'value'), ('white', Wh, 'value')): me.attributes[a].data.foreach_set(k, np.ascontiguousarray(v, 'f4').ravel())
        me.update()
def rings(R, age, amp, speed=.62, lam=.20, life=2.6):
    """Slope and strength of a ring packet that ran out from a splash age seconds ago."""
    if age <= 0: return 0 * R, 0 * R
    e = R - speed * age * (1 - .12 * age); w = .16 + .13 * age; env = np.exp(-(e / w) ** 2) * math.exp(-age / life) * ss(0, .12, age); inner = .45 * np.exp(-((R - speed * .45 * age) / (w * .8)) ** 2) * math.exp(-age / (life * .7)); return amp * (env * np.cos(TAU * e / (lam * (1 + .35 * age))) + inner * np.cos(TAU * R / (lam * .6) - 9 * age)), np.clip((env + inner) * 2.2, 0, 1)
def paddle(rad):
    """Little V-shaped wake of a swimming bird."""
    def f(s, t, k=9.0): X, Y = s.X, s.Y; b = np.clip(.05 - X, 0, None); v = .36 * b + .05; e = (np.abs(Y) - v) / (.045 + .09 * b); env = np.exp(-e ** 2) * np.exp(-b * 1.25) * (b > 0); tr = np.exp(-(Y / (.06 + .15 * b)) ** 2) * np.exp(-b * 1.5) * (b > 0) * .5; sl = .20 * env * np.cos(e * 2.6 + b * 30) + .10 * tr * np.sin(b * 42); S = np.stack([-.5 * sl, np.sign(Y) * sl, 0 * sl], -1); return S, np.clip(1.8 * (env + tr), 0, 1), 0 * X
    return f

# ---------------------------------------------------------------- ducks
TEAL, BUFF = (.02, .10, .055), (.42, .30, .17)
def duck(kind, seed=0, h=.0085):
    """Floating duck, x forward, z = 0 the waterline. kind: mallard, hen, mandarin, mandarin_hen, chick."""
    b = Blob(.035); z = np.array; c = dict(body=(.42, .40, .37), breast=(.16, .055, .03), head=TEAL, neck=TEAL, wing=(.34, .29, .24), rump=(.03, .03, .03), tail=(.70, .68, .64)) if kind == 'mallard' else dict(body=(.30, .20, .11), breast=(.30, .19, .10), head=(.28, .19, .11), neck=(.33, .23, .14), wing=(.24, .16, .09), rump=(.30, .21, .12), tail=(.42, .33, .22)) if kind == 'hen' else dict(body=(.50, .33, .16), breast=(.13, .03, .10), head=(.62, .24, .05), neck=(.60, .20, .04), wing=(.10, .09, .08), rump=(.16, .11, .07), tail=(.12, .10, .08)) if kind == 'mandarin' else dict(body=(.27, .24, .20), breast=(.24, .20, .16), head=(.20, .19, .20), neck=(.22, .20, .19), wing=(.20, .17, .14), rump=(.33, .30, .26), tail=(.25, .22, .18))
    if kind == 'chick': b = Blob(.018); Y, D_ = (.62, .42, .10), (.16, .10, .04); b.cap((-.035, 0, .022), (.025, 0, .024), .032, .034, Y).cap((-.05, 0, .034), (-.066, 0, .042), .014, .007, D_).cap((.034, 0, .04), (.045, 0, .066), .019, .018, Y).cap((.050, 0, .078), (.057, 0, .078), .0225, .019, Y).cap((-.03, 0, .046), (.02, 0, .044), .017, .015, D_).cap((.043, 0, .093), (.05, 0, .093), .011, .010, D_); h = .0036
    else:
        b.cap((-.15, 0, .025), (.09, 0, .03), .082, .084, c['body'], flat=((0, 1, 0), 1.10)).cap((.12, 0, .045), (.13, 0, .055), .070, .066, c['breast']).cap((-.21, 0, .05), (-.255, 0, .07), .050, .028, c['rump']).cap((-.26, 0, .075), (-.315, 0, .098), .024, .008, c['tail'], flat=((0, 0, 1), .5)).cap((.150, 0, .085), (.178, 0, .185), .044, .031, c['neck'], 1).cap((.19, 0, .218), (.222, 0, .222), .0385, .031, c['head'], 2)
        for s in (1, -1): b.cap((-.21, s * .040, .095), (.05, s * .068, .080), .020, .042, c['wing'], k=.018, flat=((0, 1, 0), .55))
        if kind.startswith('mandarin'): b.cap((.165, 0, .232), (.115, 0, .205), .024, .013, (.48, .12, .03) if kind == 'mandarin' else c['head'], 2)      # crest down the nape
    V, Q, col, B = b.mesh(h, 2); N = vnormals(V, Q); x, y, zz = V.T; rg = np.random.default_rng(seed); ay = np.abs(y); f = L.fbm(x * 60 + seed, y * 60 + zz * 45, seed + 2, 3)
    if kind == 'mallard': m = (B[:, 1] > .3) & (zz > .118) & (zz < .134); col[m] = (.78, .76, .70); m = (x < -.2) & (zz > .03) & (zz < .07) | (x < -.17) & (ay < .03) & (zz > .09); col[m] = (.02, .02, .022); m = (ay > .05) & (x > -.13) & (x < -.09) & (zz > .055) & (zz < .10); col[m] = (.05, .07, .30)
    if kind in ('hen', 'mandarin_hen', 'chick'): sc = np.sin(x * 210 + 2.5 * np.sin(y * 90 + zz * 80)) * (zz < .16); col = col * (1 + (.38 if kind == 'hen' else .18 if kind != 'chick' else 0) * np.clip(sc + .7 * f, -1, 1))[:, None]
    if kind == 'mandarin':
        m = (zz > .222) & (ay > .012) & (x < .222) & (x > .10); col[m] = (.80, .76, .66); m = (x > .195) & (zz > .238); col[m] = (.05, .11, .09); m = (x > .14) & (zz > .125) & (zz < .205) & (ay > .017); st = .5 + .5 * np.sin((x - zz * .6) * 420); col[m] = (np.array([.66, .24, .04]) * (.62 + .55 * st[m])[:, None]); m = (x > .055) & (x < .115) & (zz < .115); q = ((x[m] - .055) / .015).astype(int) % 2; col[m] = np.where(q[:, None] > 0, (.78, .76, .72), (.02, .02, .03)); m = (x < .05) & (zz < .06) & (x > -.16); col[m] = (.46, .31, .15); m = (x < .10) & (zz < .012); col[m] = (.74, .70, .62)
    g = G(seed); g.add(V, Q, None, 0, V, .4, np.clip(col, 0, 1), True); R0 = [np.arange(len(V))]; bw = [B]
    def extra(n0, bone): k = sum(len(p['V']) for p in g.p) - n0; w = np.zeros((k, B.shape[1])); w[:, min(bone, B.shape[1] - 1)] = 1; bw.append(w)
    cnt = lambda: sum(len(p['V']) for p in g.p)
    s_ = .30 if kind == 'chick' else 1.0; H = np.array([.052, 0, .076]) if kind == 'chick' else np.array([.215, 0, .220]); bill = {'mallard': (.55, .45, .06), 'hen': (.45, .24, .06), 'mandarin': (.60, .06, .03), 'mandarin_hen': (.24, .22, .22), 'chick': (.18, .13, .10)}[kind]; bl = .062 * (.42 if kind == 'chick' else 1 if kind in ('mallard', 'hen') else .72); n0 = cnt(); u = np.linspace(0, 1, 9); hr = .055 * s_ if kind != 'chick' else .016; P = np.c_[H[0] + (.024 if kind != 'chick' else .014) + bl * u, 0 * u, H[2] - .008 * s_ - .012 * s_ * u + .004 * s_ * np.sin(u * 5)]; ww = bl * np.interp(u, [0, .5, .85, 1], [.24, .20, .23, .06]); g.sweep(P, np.array([(math.cos(a), math.sin(a)) for a in np.arange(10) * TAU / 10]), (0, 0, 1), np.c_[ww, bl * np.interp(u, [0, .5, 1], [.20, .09, .03])], True, 1, True, bill); [g.ball(H + np.array([.008 * s_, s * .0325 * (1 if s_ == 1 else .60), .010 * s_ + (.002 if s_ < 1 else 0)]), .0058 * (1 if s_ == 1 else .5), 8, 1, (.012, .01, .009)) for s in (1, -1)]; extra(n0, 2)
    n0 = cnt()
    if kind == 'mandarin':      # the two orange sails
        for s in (1, -1): u, v, hh = feather_shape(8, 5); X = .03 - .085 * v[None] * hh[:, None] - .05 * u[:, None]; Z = .085 + .105 * u[:, None] ** .8 * np.ones((1, 5)); Yy = s * (.055 - .012 * u[:, None] + .01 * v[None] ** 2); cc = np.where((np.abs(v)[None] > .8)[..., None] & (v[None] > 0)[..., None], (.75, .72, .66), (.68, .27, .05)) * np.ones((8, 5, 3)); g.add(np.stack([X, Yy * np.ones_like(X), Z], -1), ring_faces(8, 5, False), None, 0, None, .4, cc.reshape(-1, 3), True)
    elif kind != 'chick':      # folded flight feathers crossing over the rump
        for s in (1, -1):
            for j in range(5): u, v, hh = feather_shape(6, 3); f0 = unit(np.array([-1, -s * .13 * (1 - j * .15), .02 + .03 * j])); sd = unit(np.array([0, 1, .3 * s])); g.add(np.array([-.12 + .022 * j, s * (.058 - .004 * j), .098 + .004 * j]) + f0 * (.125 * u)[:, None, None] + sd * (.014 * hh[:, None] * v)[..., None], ring_faces(6, 3, False), None, 0, None, None, np.array(c['wing']) * (.55 + .12 * j), True)
    if cnt() > n0: extra(n0, 0)
    return g, np.vstack(bw), Rig([(-1, (0, 0, 0)), (0, (.150, 0, .08)), (1, (.188, 0, .205))]) if kind != 'chick' else Rig([(-1, (0, 0, 0))])
def ducks(W, mv, near=True):
    M = [painted(W, 'plume', .62, trans=.06, vary=.14, scale=110, bumps=.35, sheen=.2), painted(W, 'bill', .28, bumps=.05, coat=.3)]; T = L.SHOTS[1][1] / L.FPS
    A = on_water('lake', T + .5, .73, 10.0); B = on_water('lake', T + 1.55, .60, 14.0); C_ = on_water('lake', T + .35, .22, 17.0); fam = [('hen', 0), *[('chick', .52 + .17 * j) for j in range(6)]]
    S = [('mandarin', A, 2.55, .20, 1.0, 0), ('mandarin_hen', A + (.62, .42), 2.62, .20, 1.0, 1), ('mallard', C_, .5, .22, 1.0, 2), ('mallard', C_ + (-1.1, 1.5), .35, .20, 1.0, 3), ('hen', C_ + (.9, 1.0), .62, .21, 1.0, 4)]
    h = 2.9; first = None; d = np.array([math.cos(h), math.sin(h)]); nrm = np.array([-d[1], d[0]]); S += [(k, B - d * lag + nrm * (.09 * math.sin(j * 2.4) if j else 0), h, .24, 1.0, 10 + j) for j, (k, lag) in enumerate(fam)]; S += [('mandarin', np.array((-101.0, -77.0)), 1.0, .12, 1, 30), ('mandarin_hen', np.array((-101.8, -77.5)), .8, .12, 1, 31), ('mallard', np.array((70.0, -88.0)), 2.0, .15, 1, 32), ('hen', np.array((70.8, -89.0)), 2.2, .15, 1, 33)]; made = {}
    for k, p, hd, v, sc, sd in S:
        if W.near([(*p, 8)])[0] > 110 or not W.seen([(*p, 8)], 2.5)[0]: continue
        if k not in made: made[k] = duck(k, len(made), (.0072 if W.near([(*p, 8)])[0] < 16 else .0092))
        g, B_, rig = made[k]; V0 = g.arrays()[0].astype('f4') if k != 'chick' else None
        if k == 'chick' and first is not None: ob = W.link(bpy.data.objects.new(f'boats_{k}{sd}', first))      # ducklings keep their shape, so they share one mesh
        else: ob = g.mesh(W, f'{k}{sd}', M); first = ob.data if k == 'chick' else first
        wob = lambda t, sd=sd, v=v: .10 * math.sin(.5 * t + sd)
        def place(t, p=p, hd=hd, v=v, sd=sd, sm=k == 'chick'): q = p + np.array([math.cos(hd), math.sin(hd)]) * (v * (t - T) + (.035 * math.sin(2.1 * t + sd * 1.9) if sm else .02 * math.sin(3 * t + sd))) + np.array([-math.sin(hd), math.cos(hd)]) * .05 * math.sin(.6 * t + sd); return (q[0], q[1], L.WATER + .008 * math.sin(2.2 * t + sd) - (.004 if sm else .012)), (.03 * math.sin(1.9 * t + sd), .03 * math.sin(2.6 * t + sd), hd + .10 * math.sin(.6 * t + sd))
        mv.add(ob, place)
        if k != 'chick': mv.verts(ob, lambda t, V0=V0, B_=B_, rig=rig, sd=sd: rig.pose(V0, B_, {1: rot(0, .10 * math.sin(3.0 * t + sd), .25 * math.sin(.7 * t + sd * 2)), 2: rot(0, -.10 * math.sin(3.0 * t + sd), .45 * math.sin(.9 * t + sd * 1.3))}), False)
        if W.shot in ('lake', 'free') and near: f = paddle(1); Ripple(W, f'wake{sd}', 1.5 if k != 'chick' else .55, lambda s, t, place=place, f=f: (place(t)[0], place(t)[1][2], *f(s, t)), 38, 40, .0035 + .0004 * (sd % 7))

# ---------------------------------------------------------------- heron and the stakes
def heron(seed=0):
    """Grey heron standing, feet at z = 0, facing +X, neck drawn into an S."""
    g = G(seed); GR, LG, DK = (.27, .29, .33), (.62, .62, .62), (.03, .032, .04); S = cr([(-.235, .335, .006, .012), (-.17, .375, .030, .036), (-.08, .435, .058, .070), (.02, .50, .066, .080), (.10, .560, .050, .062), (.155, .605, .034, .042), (.185, .655, .023, .027), (.165, .715, .0185, .021), (.120, .770, .0165, .0185), (.115, .825, .016, .018), (.150, .872, .0175, .020), (.190, .892, .0225, .0245), (.232, .894, .019, .019), (.262, .889, .011, .011), (.33, .876, .0065, .007), (.395, .864, .0012, .0015)], np.linspace(0, 1, 90)); P = np.c_[S[:, 0], 0 * S[:, 0], S[:, 1]]; k = 22; T, sd, up = frames(P, (0, 0, 1)); T = unit(np.gradient(P, axis=0)); sd = np.tile([0, 1.0, 0], (90, 1)); up = np.cross(T, sd); a = np.arange(k) * TAU / k; V = P[:, None] + sd[:, None] * (S[:, 2:3] * np.cos(a))[..., None] + up[:, None] * (S[:, 3:4] * np.sin(a))[..., None]; u = np.linspace(0, 1, 90)[:, None]; top = np.sin(a)[None] * np.ones((90, 1)); c = np.ones((90, k, 3)) * LG; c[np.broadcast_to(u < .30, c.shape[:2]) & (top > -.3)] = GR; fr_ = (u > .34) & (u < .66) & (np.abs(np.cos(a))[None] < .33) & (top < 0); c[fr_ & (np.sin(u * 300) > -.2)] = DK; hd = np.broadcast_to(u > .70, top.shape) & (np.abs(np.cos(a))[None] > .45) & (top > .1) & (u < .80); c[hd] = DK; c[np.broadcast_to(u > .82, top.shape)] = (.55, .30, .06); g.add(V, ring_faces(90, k), None, 0, None, .4, c.reshape(-1, 3), True)
    for s in (1, -1):
        g.ball((.214, s * .0205, .900), .0052, 8, 1, (.6, .42, .03)); g.ball((.215, s * .0245, .900), .0028, 8, 1, (.01, .01, .01)); g.tube(cr([(.165, s * .006, .905), (.10, s * .012, .905), (.03, s * .016, .872)], np.linspace(0, 1, 8)), np.linspace(.0045, .0008, 8), 5, 0, col=DK)
        kn = (.015 + .02 * s, s * .038, .205); g.tube([(-.01, s * .034, .44), (-.02, s * .036, .33), kn], (.026, .012, .0072), 8, 0, col=(.45, .42, .34)); g.ball(kn, .0095, 8, 1, (.32, .27, .16)); g.tube([kn, (.02 + .03 * s, s * .04, .01)], (.0062, .0058), 8, 1, col=(.34, .29, .17)); [g.tube([(.02 + .03 * s, s * .04, .008), (.02 + .03 * s + l * math.cos(q), s * .04 + l * math.sin(q), .004)], (.005, .002), 5, 1, col=(.30, .26, .16)) for q, l in ((0, .09), (.55, .08), (-.55, .08), (math.pi, .05))]
        n = 0      # folded wing: rows of long grey feathers, dark flight feathers below
        for row, (m, ln, wd, col, zz) in enumerate(((9, .24, .020, DK, .0), (12, .17, .021, (.24, .26, .30), .012), (14, .12, .020, GR, .022), (14, .09, .018, (.33, .35, .39), .030))):
            for j in range(m): q = (j + .5) / m; x = lerp(-.10, .115, q) - .02 * row * 0; i = np.argmin(np.abs(S[:45, 0] - x)); b = lerp(-.35, .85, row / 3) + .10 * math.sin(j); base = P[i] + sd[i] * s * (S[i, 2] + .006 + .002 * row) * math.cos(b) + up[i] * (S[i, 3] + .004) * math.sin(b); f = unit(-T[i] + np.array([0, -s * .16, -.10])); N = unit(sd[i] * s * math.cos(b) + up[i] * math.sin(b)); N = unit(N - f * (N @ f)); u_, v_, h_ = feather_shape(7, 3); sr = np.cross(N, f); g.add(base + f * (ln * u_)[:, None, None] + sr * (wd * h_[:, None] * v_)[..., None] + N * (.004 + .01 * u_[:, None] - .003 * v_ ** 2)[..., None], ring_faces(7, 3, False), None, 0, None, None, np.array(col) * g.rg.uniform(.85, 1.12), True)
    for j in range(9): q = g.rg.uniform(-1, 1); g.tube(cr([(.135, q * .02, .575), (.15, q * .026, .50), (.14, q * .03, .43 + .02 * abs(q))], np.linspace(0, 1, 6)), np.linspace(.0045, .0008, 6), 4, 0, col=(.66, .65, .62))
    return g
def stakes(W, mv):
    """Old mooring stakes with a slack rope; the heron stands on the tallest."""
    T = L.SHOTS[1][1] / L.FPS; o = on_water('lake', T + .55, .60, 15.5); M = [bpy.data.materials['boats_hull'], bpy.data.materials['boats_straw']]; g = G(60); rg = g.rg; tops = []
    for j, (dx, dy, h) in enumerate(((0, 0, .95), (1.25, .5, .7), (2.4, .75, .55), (3.7, 1.3, .8), (-.35, .28, .35))): b = np.array([dx, dy, -2.2]); t = np.array([dx + rg.normal(0, .06), dy + rg.normal(0, .06), h]); n = 14; u = np.linspace(0, 1, n); r = .062 * (1 - .15 * u) * (1 + rg.normal(0, .035, n)); a = np.arange(9) * TAU / 9; g.sweep(b + (t - b) * u[:, None] + np.c_[.012 * np.sin(u * 9 + j), .012 * np.cos(u * 7 + j), 0 * u], np.c_[np.cos(a), np.sin(a)] * rg.uniform(.9, 1.1, (9, 1)), None, r, True, 0, True, (.72, .70, .68)); tops.append(t)
    for p, q in ((0, 1), (1, 2), (2, 3)): u = np.linspace(0, 1, 22); P = tops[p] + (tops[q] - tops[p]) * u[:, None] + (0, 0, -.16); P[:, 2] -= .32 * 4 * u * (1 - u); g.tube(P, .011, 6, 1, col=(.8, .72, .55))
    for t in tops[:4]: a = np.linspace(0, TAU * 3, 50); g.tube(np.c_[t[0] + .068 * np.cos(a), t[1] + .068 * np.sin(a), t[2] - .19 + a / TAU * .02], .011, 6, 1, col=(.8, .72, .55))
    ob = g.mesh(W, 'stakes', M); ob.location = (o[0], o[1], L.WATER); return np.array([o[0] + tops[0][0], o[1] + tops[0][1], L.WATER + tops[0][2]])
def herons(W, mv):
    M = [feather_mat(W), painted(W, 'horn', .3, bumps=.05, scale=200)]; at = []
    if W.shot in ('lake', 'free'): at.append((stakes(W, mv), 2.5))
    at += [(np.array([82.0, -75.6, float(L.height(82.0, -75.6))]), 2.9), (np.array([-88.0, -83.6, float(L.height(-88.0, -83.6))]), .6)]
    for i, (p, h) in enumerate(at):
        if W.near([p])[0] > 130 or not W.seen([p], 3)[0]: continue
        g = heron(i); ob = g.mesh(W, f'heron{i}', M); V0 = g.arrays()[0].astype('f4'); z = V0[:, 2]; x = V0[:, 0]; w = ss(.56, .84, z + .25 * np.clip(x - .02, 0, .2)) * (x > .02 - .4 * (z > .8)); ob.location, ob.rotation_euler = p, (0, 0, h)
        def bend(t, V0=V0, w=w, i=i): y = .55 * math.sin(.55 * t + i) + .25 * math.sin(1.3 * t + 2 * i); a = y * w; c, s = np.cos(a), np.sin(a); X, Y = V0[:, 0] - .12, V0[:, 1]; return np.c_[.12 + X * c - Y * s, X * s + Y * c, V0[:, 2] + .012 * w * math.sin(.9 * t)]
        mv.verts(ob, bend, False)

# ---------------------------------------------------------------- the leap
def drops(W, name, n):
    """n round drops in one object; 'r' and 'velocity' per drop."""
    me = bpy.data.meshes.new(f'boats_{name}'); me.vertices.add(n); me.attributes.new('r', 'FLOAT', 'POINT'); me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
    def wet(n): f = n('ShaderNodeFresnel', {'IOR': 1.33}); lit = n('ShaderNodeMixShader', {0: .5, 1: n('ShaderNodeBsdfDiffuse', {0: (.8, .8, .78, 1)}), 2: n('ShaderNodeBsdfTranslucent', {0: (.9, .9, .88, 1)})}); return n('ShaderNodeMixShader', {0: f, 1: n('ShaderNodeMixShader', {0: .45, 1: n('ShaderNodeBsdfRefraction', {'IOR': 1.33, 'Roughness': 0.0}), 2: lit}), 2: n('ShaderNodeBsdfGlossy', {'Roughness': .02})})
    m = W.mat('drop', wet); g = bpy.data.node_groups.new(me.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = NT(g); gi, go = N('NodeGroupInput'), N('NodeGroupOutput'); r = next(o for o in N('GeometryNodeInputNamedAttribute', {'Name': 'r'}, data_type='FLOAT').outputs if o.enabled); g.links.new(N('GeometryNodeSetMaterial', {'Geometry': N('GeometryNodeMeshToPoints', {'Mesh': gi.outputs[0], 'Radius': r}).outputs[0], 'Material': m}).outputs[0], go.inputs[0]); ob = bpy.data.objects.new(me.name, me); ob.modifiers.new('drops', 'NODES').node_group = g; W.link(ob); return ob
def leap(W, mv):
    """One koi jumps, highest at 3.6 s: out of the water nose up, over in a bow, back in nose down. Splash where it leaves, a small crown and rings where it lands."""
    ap, g_, h = 3.6, 9.81, .39; ta = math.sqrt(2 * h / g_); t0, t1 = ap - ta, ap + ta; c = on_water('lake', ap, .58, 12.2); R = cam_frame('lake', ap)[2]; F = cam_frame('lake', ap)[1]; d = unit(np.array([-R[0] + .30 * F[0], -R[1] + .30 * F[1]])); vx = 1.25; hd = math.atan2(d[1], d[0]); ln = .68; W0 = L.WATER; k = koi(KOI[0], ln, 11, 1); ob = k.mesh(W, 'leaper', koi_mats(W)); V0 = k.arrays()[0].astype(float)
    def pos(t):      # free flight of the middle of the body; under water it runs straight on and slows
        q = min(max(t, t0), t1); s = t - q; s = .24 * math.tanh(s / .24); v = -g_ * (q - ap); return np.array([*(c + d * vx * (q - ap + s)), W0 + h - g_ / 2 * (q - ap) ** 2 + v * s])
    def place(t): q = max(-1.35, min(1.35, (t - ap) / ta)); return pos(t), (math.radians(-24 + 9 * q), math.radians(63) * q, hd)
    bow = lambda t: math.radians(22 + 50 * math.exp(-((t - ap - .02) / .20) ** 2))
    mv.add(ob, place); mv.verts(ob, lambda t: arch(swim(V0, ln, 2.2 * t, .75, .55 * math.sin((t - t0) * 5.6)), bow(t)))
    rg = np.random.default_rng(4); e0, e1 = pos(t0)[:2] + d * .03, pos(t1)[:2] + d * .03; B = []; w0, w1 = t0 - .085, t1 - .085      # when the nose breaks the surface, out and in
    def burst(n, at, when, up, out, fwd, size, lag=.10, hollow=0.0): a = rg.uniform(0, TAU, n); a = a + .35 * np.sin(5 * a + when * 40) * (hollow > 0); s = hollow + (1 - hollow) * rg.random(n) ** .7; B.append((np.c_[at[0] + .07 * np.cos(a), at[1] + .07 * np.sin(a), np.full(n, W0)], np.c_[np.cos(a) * out * s + d[0] * fwd, np.sin(a) * out * s + d[1] * fwd, up * rg.uniform(.25, 1, n) ** .8 * (1.15 - .5 * s)], when + rg.uniform(0, lag, n), size * np.exp(rg.normal(-.35, .55, n))))
    burst(1100, e0, w0, 2.5, .95, .45, .0062, .16, .25); burst(450, e0, w0 + .06, 3.0, .40, .75, .0056, .14); burst(900, e1, w1, 2.5, 1.15, .30, .0052, .10, .6); burst(450, e1, w1 + .05, 1.5, 1.7, .25, .0042, .12, .5); burst(350, e1, w1 + .20, 2.2, .16, .05, .0060, .12)
    n = 240; w = np.sort(rg.uniform(t0 - .02, t0 + .50, n)); tail = np.array([pos(q) - .36 * ln * np.array([*(d * math.cos(-place(q)[1][1])), math.sin(-place(q)[1][1])]) - (0, 0, .05 * ln) for q in w]); vel = np.array([(pos(q + .01) - pos(q - .01)) / .02 for q in w]); B.append((tail + rg.normal(0, .028, (n, 3)), vel * .62 + rg.normal(0, .26, (n, 3)), w, .0056 * np.exp(rg.normal(-.3, .5, n)))); P0, V_, T0, S = (np.concatenate([b[i] for b in B]) for i in range(4)); ob2 = drops(W, 'drops', len(P0)); me = ob2.data
    def tick(fr): t = fr['t']; q = np.clip(t - T0, 0, None)[:, None]; dr = (1 - np.exp(-.6 * q)) / .6; P = P0 + V_ * dr * (1, 1, 1) - np.array([0, 0, g_ / 2]) * q * q; al = (t > T0) & (P[:, 2] > W0 - .01); P[~al] = (e1[0], e1[1], W0 - 1.5); me.vertices.foreach_set('co', P.astype('f4').ravel()); me.attributes['r'].data.foreach_set('value', np.where(al, S, 0).astype('f4')); v = V_ - np.array([0, 0, g_]) * q; me.attributes['velocity'].data.foreach_set('vector', np.where(al[:, None], v, 0).astype('f4').ravel()); me.update(); ob2.hide_render = not bool(al.any())
    W.tick.append(tick)
    def glass(n):
        """Thrown sheet of water: clear film, white and full of holes towards its torn rim."""
        f = n('ShaderNodeFresnel', {'IOR': 1.33}); p = n.attr('uv', out='Vector'); q = n.math('ADD', n.math('MULTIPLY', noise(n, p, 1, 5, .65, .4), .7), n.math('MULTIPLY', noise(n, vec(n, p, (3.1, 1.2, 1)), 1, 3), .3)); hole = rmap(n, n.math('ADD', q, n.math('MULTIPLY', n.math('SUBTRACT', n.attr('mask'), 1.0), .62)), .40, .50); wt = rmap(n, n.math('ADD', n.attr('white'), n.math('MULTIPLY', n.math('SUBTRACT', q, .5), 2.2)), .3, 1.0)
        return hole, n('ShaderNodeMixShader', {0: wt, 1: n('ShaderNodeMixShader', {0: f, 1: n('ShaderNodeBsdfTransparent', {0: (.86, .92, .90, 1)}), 2: n('ShaderNodeBsdfGlossy', {'Roughness': .04, 'Normal': bump(n, q, .8, .02)})}), 2: n('ShaderNodeMixShader', {0: .5, 1: n('ShaderNodeBsdfDiffuse', {0: (.78, .78, .76, 1)}), 2: n('ShaderNodeBsdfTranslucent', {0: (.85, .85, .83, 1)})})})
    m, kk = 20, 144; gm = W.mat('crown', glass); a = np.arange(kk) * TAU / kk
    for j, (at, when, H, R0, life) in enumerate(((e0, w0 - .01, .20, .11, .42), (e1, w1, .17, .13, .42))):
        fing = np.clip(sum(np.maximum(np.cos((a - rg.uniform(0, TAU)) / 2) ** 2, 0) ** 260 * rg.uniform(.3, 1.3) for _ in range(34)), 0, 1.4); wob = .16 * np.sin(a * 3 + j) + .10 * np.sin(a * 7 + 2 * j) + .06 * np.sin(a * 17); u = np.linspace(0, 1, m)[:, None]; uv = np.stack([np.cos(a) * 3.2 * np.ones((m, 1)), np.sin(a) * 3.2 * np.ones((m, 1)), (u * 1.6 + 5 * j) * np.ones((1, kk))], -1); z0 = np.zeros(m * kk); co = raw_mesh(W, f'crown{j}', np.zeros((m * kk, 3)), ring_faces(m, kk), None, [gm], None, True, dict(mask=('FLOAT', z0), white=('FLOAT', z0), uv=('FLOAT_VECTOR', uv))); co.location = (at[0], at[1], W0 - .004)
        def shape(fr, co=co, when=when, H=H, R0=R0, fing=fing, wob=wob, life=life):
            q = fr['t'] - when; co.hide_render = not 0 < q < life
            if co.hide_render: return
            hh = H * math.sin(min(q / (life * .95), 1) * math.pi) ** .7; r = R0 + .55 * (1 - math.exp(-3.0 * q)); top = hh * (.62 + wob + .55 * fing); rr = r * (1 + .10 * wob) * (.78 + .22 * u + .42 * u ** 2 * min(q * 3, 1)); Vv = np.stack([rr * np.cos(a), rr * np.sin(a), top * u], -1); die = float(ss(life, life * .45, q)); mk = np.clip(1.15 - u * (.55 + .9 * (1 - np.clip(fing, 0, 1))) * (.55 + 1.2 * q / life), 0, 1) * (.35 + .65 * die) * (die > 0); me = co.data; me.vertices.foreach_set('co', Vv.astype('f4').ravel()); me.attributes['mask'].data.foreach_set('value', (mk * np.ones((m, kk))).astype('f4').ravel()); me.attributes['white'].data.foreach_set('value', ((.15 + .75 * u ** 1.3 + .35 * q) * np.ones((m, kk))).astype('f4').ravel()); me.update()
        W.tick.append(shape)
    def ringed(s, t):
        q = [(e0, w0 + .05, .06), (e1, w1 + .04, .36)]; mid = (e0 + e1) / 2; S = np.zeros((*s.R.shape, 3)); M = np.zeros(s.R.shape); Wh = np.zeros(s.R.shape)
        for e, w, am in q: dx, dy = s.X + mid[0] - e[0], s.Y + mid[1] - e[1]; r = np.hypot(dx, dy) + 1e-4; th = np.arctan2(dy, dx); rq = r * (1 + .075 * np.sin(2 * th + 1.1 + 3 * w) + .05 * np.sin(3 * th + 2.2 * w) + .03 * np.sin(7 * th + 1.7 * t)) + .055 * L.fbm(dx * 1.9 + .4 * t, dy * 1.9, 5, 3); sl, mk = rings(rq, t - w, am); mk = mk * (1 if w > ap else np.clip(.55 + .9 * L.fbm(s.X * 3.1 + .3 * t, s.Y * 8.0 + .4 * t, 23, 3), .12, .85)); sl = sl * (.55 + .75 * np.clip(L.fbm(dx * 1.3, dy * 1.3 + .3 * t, 8, 2) + .5, 0, 1.3)); S[..., 0] += sl * dx / r; S[..., 1] += sl * dy / r; M = np.maximum(M, mk); age = t - w; Wh = np.maximum(Wh, (np.exp(-(r / (.20 + .40 * max(age, 0))) ** 2) * (.75 + .6 * L.fbm(dx * 13, dy * 13, 3, 3)) * math.exp(-max(age, 0) * 1.7) * 1.15 * float(ss(0, .08, age)))) if age > 0 else Wh
        chop = np.stack([L.fbm(s.X * 2.6 + .5 * t, s.Y * 5.2, 21, 3), L.fbm(s.X * 2.6, s.Y * 5.2 + .6 * t, 22, 3), 0 * s.X], -1); S += .16 * chop      # the lake's own ripple goes on through the rings
        return mid, 0.0, S, np.maximum(M, np.clip(Wh * 1.6, 0, 1)), Wh
    Ripple(W, 'rings', 3.1, ringed, 150, 110, .008)

SHOAL = ((.03, .40, 4.9, 24, .20, .68, 0), (.03, .60, 5.6, -148, .23, .66, 1), (.03, .51, 6.6, 34, .42, .64, 2), (.03, .72, 6.0, 12, .50, .62, 3), (.03, .24, 5.7, 158, .50, .62, 5), (.03, .80, 7.4, -165, .45, .65, 0),
         (.27, .47, 5.7, 22, .21, .67, 1), (.27, .66, 6.6, -158, .42, .64, 0),
         (.50, .42, 6.2, -22, .22, .67, 0), (.50, .62, 7.2, 30, .44, .64, 1), (.50, .28, 8.0, 165, .46, .66, 3), (.80, .36, 7.6, 25, .27, .66, 1), (.80, .62, 8.4, -24, .46, .64, 5))
def build(W, mv):
    sh = W.shot; rg = np.random.default_rng(12)
    if sh in ('lake', 'free'):
        T = L.SHOTS[1][1] / L.FPS; P = []      # seconds into the shot, place across the picture, metres away, heading off the line of sight in degrees, depth, length, kind. Few are clear, most are faint
        for tt, sx, dist, turn, dep, ln, kd in SHOAL: q = on_water('lake', T + tt, sx, dist); e = q - cam_frame('lake', T + tt)[0][:2]; P.append((q[0], q[1], math.atan2(e[1], e[0]) + math.radians(turn), dep, ln, kd))
        shoal(W, mv, 'koi', P, 3); leap(W, mv)
    if sh == 'free' or (W.near([(-116, -86, 8)])[0] < 90 and W.seen([(-116, -86, 8)], 12)[0]): shoal(W, mv, 'pond', [(-118 + rg.uniform(-7, 7), -92 + rg.uniform(-6, 6), rg.uniform(0, TAU), rg.uniform(.2, .5), rg.uniform(.5, .7), i % 6) for i in range(12)], 40)
    ducks(W, mv); herons(W, mv)
