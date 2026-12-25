"""Hold Still: the place itself: ground from the laser scan, forest floor, mountains and valley from real heights. Changed only by the lead.
    land.near(kind)      ground up to 1400 m        land.far()      900 m to 170 km        land.floor_mat(kind)"""
import bpy, numpy as np, os, math, ground
S = "/root/work/holdstill/share/"; TEX = "/root/work/holdstill/tex/"


def mesh(name, V, F, attrs=None, smooth=True):
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); k = F.shape[1]; m.loops.add(F.size); m.loops.foreach_set("vertex_index", np.asarray(F, np.int32).ravel()); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32)); m.update(calc_edges=True)
    if smooth: m.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for n, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1: t = m.attributes.new(n, "FLOAT", "POINT"); t.data.foreach_set("value", a)
        else: t = m.attributes.new(n, "FLOAT_COLOR", "POINT"); t.data.foreach_set("color", np.concatenate([a, np.ones((len(a), 1), np.float32)], 1).ravel() if a.shape[1] == 3 else a.ravel())
    return m


def add(name, m, mat=None):
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o


def grid(nr, na, wrap=True):
    i = np.arange((nr - 1) * na).reshape(nr - 1, na); j = np.roll(i, -1, 1) if wrap else i + 1; i, j = (i, j) if wrap else (i[:, :-1], j[:, :-1]); return np.stack([i, j, j + na, i + na], -1).reshape(-1, 4)


def vnoise(x, y, seed=0):
    G = np.random.default_rng(seed).random((256, 256)).astype(np.float32); xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - xi, y - yi; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); a = lambda i, j: G[(yi + j) & 255, (xi + i) & 255]; return (a(0, 0) * (1 - u) + a(1, 0) * u) * (1 - v) + (a(0, 1) * (1 - u) + a(1, 1) * u) * v


def fbm(x, y, seed=0, oct=5, gain=.5):
    s = t = 0.; g = 1.
    for o in range(oct): s = s + g * vnoise(x * 2 ** o + 13.7 * o, y * 2 ** o + 7.3 * o, seed + 11 * o); t += g; g *= gain
    return s / t


def height(x, y):
    """ground with the small bumps of a forest floor on top of the scan"""
    r = np.hypot(x, y); return ground.height(x, y) + (.10 * (fbm(x / 1.9, y / 1.9, 3, 4) - .5) + .028 * (fbm(x / .33, y / .33, 5, 3) - .5)) * np.clip(1.6 - r / 200., .3, 1)


def node(nt, kind, inputs=None, **k):
    n = nt.nodes.new(kind)
    for a, v in k.items(): setattr(n, a, v)
    for a, v in (inputs or {}).items():
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, n.inputs[a])
        else: n.inputs[a].default_value = v
    return n


def image(path, data=False):
    i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i


def far_mat():
    """forest green high up, oak and brush below, golden grass in the foothills, bare granite above the trees; all broken up by real-looking patches"""
    m = bpy.data.materials.new("lead_far"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; c = node(nt, "ShaderNodeAttribute", attribute_name="tint"); nt.links.new(c.outputs["Color"], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .95; p.inputs["Specular IOR Level"].default_value = .1; return m


def far(az=None, half=60., trees=False):
    """everything from 900 m out. az, half: only this slice (compass, half width in degrees)"""
    d = np.load(S + "far.npz"); X, Y, Z, H = d["X"], d["Y"], d["Z"], d["height"]; n = X.shape[1]
    if az is not None: k = np.arange(int((az - half) * 10), int((az + half) * 10) + 1) % n; X, Y, Z, H = X[:, k], Y[:, k], Z[:, k], H[:, k]
    nr, na = X.shape; q = np.hypot(X, Y); gz = np.gradient(H, axis=0) / np.maximum(np.gradient(q, axis=0), 1); slope = np.abs(gz); a = fbm(X / 420., Y / 420., 1, 5); b = fbm(X / 90., Y / 90., 2, 4); w = lambda lo, hi, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
    con = np.float32([.020, .034, .016]); con2 = np.float32([.034, .046, .021]); brush = np.float32([.060, .062, .030]); oak = np.float32([.042, .050, .022]); grass = np.float32([.235, .175, .080]); rock = np.float32([.30, .285, .265]); crop = np.float32([.13, .13, .075]); L = lambda x, y, t: x * (1 - t[..., None]) + y * t[..., None]
    c = L(np.broadcast_to(con, X.shape + (3,)), np.broadcast_to(con2, X.shape + (3,)), w(.35, .7, b)); e = H + 260 * (a - .5) * 2; low = L(np.broadcast_to(oak, c.shape), np.broadcast_to(brush, c.shape), w(.4, .65, b)); c = L(c, low, 1 - w(1300, 1750, e)); c = L(c, np.broadcast_to(grass, c.shape), (1 - w(500, 1050, e)) * w(.38, .6, a * .6 + b * .4)); c = L(c, np.broadcast_to(crop, c.shape), 1 - w(120, 260, H)); c = L(c, np.broadcast_to(rock, c.shape), np.clip(w(2750, 3150, e) + w(.75, 1.15, slope + .25 * (b - .5)) * w(1200, 1700, H), 0, 1)); c = c * (.75 + .5 * fbm(X / 30., Y / 30., 4, 3))[..., None]
    Z = Z + np.where(H > 1300, 14 * (fbm(X / 24., Y / 24., 9, 2) - .5), 0) * np.clip(q / 3000, 0, 1); m = mesh("lead_far", np.stack([X, Y, Z], -1).reshape(-1, 3), grid(nr, na, az is None), dict(tint=c.reshape(-1, 3))); return add("lead_far", m, far_mat())


KIN = dict(duff=("forrest_ground_03", "forest_leaves_04", (.44, .35, .31), (.72, .78, .95)), soil=("forest_ground_06", "forrest_ground_03", (1.9, 1.75, 2.0), (.50, .42, .42)), dust=("forest_ground_06", "forrest_ground_03", (2.9, 3.5, 4.8), (.85, 1., 1.15)), ash=("burned_ground_01", "forest_ground_06", (.9, .9, .9), (1., 1., 1.)), raked=("forest_ground_06", "forrest_ground_03", (1.36, .90, .84), (.40, .265, .235)))


def _mix(nt, f, x, y, color=True):
    q = node(nt, "ShaderNodeMix", data_type="RGBA" if color else "FLOAT"); i, j, o = (6, 7, 2) if color else (2, 3, 0)
    for k, v in ((0, f), (i, x), (j, y)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, q.inputs[k])
        else: q.inputs[k].default_value = v
    return q.outputs[o]


def _step(nt, x, lo, hi, to=1.):
    r = node(nt, "ShaderNodeMapRange", dict(Value=x), interpolation_type="SMOOTHSTEP"); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; r.inputs[4].default_value = to; return r.outputs[0]


def _surface(nt, g, kind, scale):
    """one kind of forest floor out of two photographed surfaces laid over each other at different sizes and turned, so nothing repeats -> colour, height, roughness"""
    a, b, ta, tb = KIN[kind]; out = []
    for i, (t, s, ang) in enumerate(((a, scale, .3), (b, scale * .77, 1.9), (a, scale * 2.9, 2.7))):
        mp = node(nt, "ShaderNodeMapping", dict(Vector=g.outputs["Position"], Rotation=(0, 0, ang), Scale=(1 / s,) * 3, Location=(i * .37, i * .71, 0))); out.append([node(nt, "ShaderNodeTexImage", dict(Vector=mp.outputs[0]), image=image(f"{TEX}{t}_{k}.jpg", k != "diff_4k"), interpolation="Cubic").outputs[0] for k in ("diff_4k", "disp_4k", "rough_2k")])
    n1 = node(nt, "ShaderNodeTexNoise", dict(Vector=g.outputs["Position"], Scale=.42, Detail=6.)).outputs[0]; n2 = node(nt, "ShaderNodeTexNoise", dict(Vector=g.outputs["Position"], Scale=1.7, Detail=5.)).outputs[0]; r1, r2 = _step(nt, n1, .47, .64, .8), _step(nt, n2, .42, .64, .6)
    def tone(x, t): q = node(nt, "ShaderNodeVectorMath", {0: x}, operation="MULTIPLY"); q.inputs[1].default_value = t; return q.outputs[0]
    return _mix(nt, r2, _mix(nt, r1, tone(out[0][0], ta), tone(out[1][0], tb)), tone(out[2][0], ta)), _mix(nt, r2, _mix(nt, r1, out[0][1], out[1][1], False), out[2][1], False), _mix(nt, r1, out[0][2], out[1][2], False)


def floor_mat(kind="duff", path=None, scale=2.4, bump=.022):
    """path: a second kind that shows where the ground's attribute 'path' is 1 (road, raked soil), with a ragged edge"""
    n = f"lead_floor_{kind}_{path}"
    if bpy.data.materials.get(n): return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; g = node(nt, "ShaderNodeNewGeometry"); c, h, r = _surface(nt, g, kind, scale)
    if path:
        c2, h2, r2 = _surface(nt, g, path, scale * 1.15); at = node(nt, "ShaderNodeAttribute", attribute_name="path"); e = node(nt, "ShaderNodeTexNoise", dict(Vector=g.outputs["Position"], Scale=2.6, Detail=8., Roughness=.65)); q = node(nt, "ShaderNodeMath", {0: at.outputs["Fac"], 1: e.outputs[0]}, operation="ADD"); f = _step(nt, q.outputs[0], .82, 1.12); c, h, r = _mix(nt, f, c, c2), _mix(nt, f, h, h2, False), _mix(nt, f, r, r2, False)
    n3 = node(nt, "ShaderNodeTexNoise", dict(Vector=g.outputs["Position"], Scale=.13, Detail=4.)); r3 = node(nt, "ShaderNodeMapRange", dict(Value=n3.outputs[0])); r3.inputs[1].default_value = .3; r3.inputs[2].default_value = .7; r3.inputs[3].default_value = .74; r3.inputs[4].default_value = 1.2; v = node(nt, "ShaderNodeVectorMath", {0: c}, operation="SCALE"); nt.links.new(r3.outputs[0], v.inputs["Scale"])
    nt.links.new(v.outputs[0], p.inputs["Base Color"]); nt.links.new(r, p.inputs["Roughness"]); p.inputs["Specular IOR Level"].default_value = .22; bu = node(nt, "ShaderNodeBump", dict(Strength=.75, Distance=bump, Height=h)); nt.links.new(bu.outputs[0], p.inputs["Normal"]); return m


def near(kind="duff", eye=(0., 0.), step=.004, r0=.03, r1=1400., half=None, look=None, mat=None, path=None, pmask=None, relief=None):
    """the ground as rings around the place `eye` (x, y), fine close by and coarse far away"""
    r = [r0]
    while r[-1] < r1: r.append(r[-1] * (1 + step * 1.6) + .004)
    r = np.array(r); na = int(2 * np.pi / (step * 1.6)); a = np.linspace(0, 2 * np.pi, na, endpoint=False); wrap = True
    if look is not None: k = np.abs((np.degrees(a) - look + 180) % 360 - 180) < half; a = np.radians(np.sort((np.degrees(a[k]) - look + 180) % 360 - 180) + look); wrap = False
    A, Q = np.meshgrid(a, r); X, Y = eye[0] + np.sin(A) * Q, eye[1] + np.cos(A) * Q; Z = height(X, Y) + (relief(X, Y) if relief else 0.); F = grid(len(r), len(a), wrap)[:, ::-1]; o = add("lead_ground", mesh("lead_ground", np.stack([X, Y, Z], -1).reshape(-1, 3), F, None if pmask is None else dict(path=pmask(X, Y).ravel())), mat or floor_mat(kind, path)); return o


_F = {}


def far_at(x, y):
    """height with the curve of the Earth taken off, true height above the sea and steepness at places 900 m to 170 km away"""
    if not _F: d = np.load(S + "far.npz"); _F.update(Z=d["Z"], H=d["height"], q=np.hypot(d["X"], d["Y"])[:, 0])
    q = _F["q"]; r = np.hypot(x, y); i = np.interp(r, q, np.arange(len(q))); a = (np.degrees(np.arctan2(x, y)) % 360) * 10; n = _F["Z"].shape[1]; i0 = np.clip(i.astype(int), 0, len(q) - 2); u = i - i0; j0 = np.floor(a).astype(int) % n; v = a - np.floor(a); j1 = (j0 + 1) % n; g = lambda A: (A[i0, j0] * (1 - v) + A[i0, j1] * v) * (1 - u) + (A[i0 + 1, j0] * (1 - v) + A[i0 + 1, j1] * v) * u
    return g(_F["Z"]), g(_F["H"]), np.abs(A_slope(i0, j0))


def A_slope(i, j):
    q = _F["q"]; return (_F["H"][i + 1, j] - _F["H"][i, j]) / (q[i + 1] - q[i])


def woods(az, half=42., r0=1400., r1=9500., seed=11, dens=(95., 40.)):
    """single trees on the far slopes (light models of green, needs green.place or green.library first). dens: trees per hectare near and far"""
    import green, green_bpy as B; g = np.random.default_rng(seed); w = math.radians(2 * half); rm = min(max(4000., r0), r1); P = []
    for a, b, d in ((r0, rm, dens[0]), (rm, r1, dens[1])):
        if b <= a: continue
        n = int(w * (b * b - a * a) / 2 / 1e4 * d); r = np.sqrt(g.uniform(a * a, b * b, n)); c = np.radians(az) + g.uniform(-w / 2, w / 2, n); P.append(np.stack([np.sin(c) * r, np.cos(c) * r], 1))
    P = np.concatenate(P); x, y = P.T; z, h, sl = far_at(x, y); a = fbm(x / 420., y / 420., 1, 5); b = fbm(x / 130., y / 130., 21, 4); e = h + 520 * (a - .5); s = lambda lo, hi, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
    p = s(1150, 1600, e) * (1 - s(2800, 3250, e)) * (1 - .92 * s(.95, 1.35, sl)) * (.25 + .75 * s(.33, .5, b)); low = (1 - s(1150, 1600, e)) * s(500, 900, e) * .5; k = g.random(len(x)); con = k < p; oak = (~con) & (k < p + low); m = con | oak; x, y, z, h, oak, a = x[m], y[m], z[m], h[m], oak[m], a[m]; n = len(x)
    K = green.KINDS; kind = g.choice(9, n, p=[.41, .20, .015, .07, .11, .15, 0, .010, .035]); mod = np.zeros(n, int)
    for j, nm in enumerate(K[:9]): q = kind == j; mod[q] = g.integers(0 if nm != "youngfir" else 4, len(green.MODELS[nm]), q.sum())
    stand = .58 + .72 * s(.28, .72, fbm(x / 210., y / 210., 31, 4)); sc = stand * np.clip(np.exp(g.normal(0., .27, n)), .42, 1.55) * (1 - .45 * s(2500, 3100, h)); wide = np.where(oak, g.uniform(.9, 1.6, n), np.clip(np.exp(g.normal(.04, .22, n)), .62, 1.55)) * np.where((kind == 5) & ~oak, .62, 1.); sc = sc * np.where((kind == 5) & ~oak, 1.55, 1.)      # stands of different age, trees of different build: no two alike in a row
    tall = np.where(oak, .28, 1.); sc = sc * np.where(oak, .8, 1); scl = np.stack([sc * wide * np.where(oak, .55, 1), sc * wide * np.where(oak, .55, 1), sc * tall], 1); ang = g.uniform(0, 2 * np.pi, n) / 2; dl, az_ = np.abs(g.normal(0, .030, n)) / 2, g.uniform(0, 2 * np.pi, n); u, v, ww = np.cos(dl), np.sin(dl) * np.cos(az_), np.sin(dl) * np.sin(az_); quat = np.stack([u * np.cos(ang), v * np.cos(ang) + ww * np.sin(ang), ww * np.cos(ang) - v * np.sin(ang), u * np.sin(ang)], 1); idx = np.array([green.NAMES.index(f"green_{K[i]}_{j}") for i, j in zip(kind, mod)])
    B.instancer("lead_woods", B.coll("green_forest"), bpy.data.collections["green_pick_lo"], np.stack([x, y, z - .8], 1), quat, scl, idx, np.clip((g.random(n) - .5) * .8 + (fbm(x / 160., y / 160., 41, 3) - .5) * .9, -.55, .55)); print("woods", n, "of them oak", int(oak.sum()), flush=True)


def open_line(az, dist, tree_r=16.5, slack=1.2, say=True):
    """the laser scan shows an open line of sight to our tree at this compass; model crowns that reach into it are made as narrow as the real ones. Works on what green.place has just put down."""
    import green
    e = np.array([math.sin(math.radians(az)), math.cos(math.radians(az))]); out = []
    for n in ("green_forest_lo", "green_forest_hi"):
        o = bpy.data.objects.get(n)
        if o is None: continue
        m = o.data; k = len(m.vertices); co = np.empty(k * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3); s = np.empty(k * 3, np.float32); m.attributes["scl"].data.foreach_get("vector", s); s = s.reshape(-1, 3); i = np.empty(k, np.int32); m.attributes["idx"].data.foreach_get("value", i)
        kind = np.array([x.split("_")[1] for x in green.NAMES]); R = np.array([green.WIDE.get(kk, .1) * (green.giant_heights()[int(x[-2:])] if kk == "giant" else green.MODELS[kk][int(x.split("_")[-1])]) for kk, x in zip(kind, green.NAMES)]); cr = R[i] * s[:, 0] * 1.12
        a = co[:, 0] * e[0] + co[:, 1] * e[1]; t = np.abs(co[:, 0] * e[1] - co[:, 1] * e[0]); w = np.clip(tree_r * (1 - a / dist), 0, None) + slack; q = (a > 15) & (a < dist + 7) & (t - cr < w); f = np.clip((t[q] - w[q]) / np.maximum(cr[q], .1), 0, 1); s[q, :2] *= np.maximum(f, .5)[:, None]; gone = np.where(q)[0][f < .5]; co[gone, 2] -= 500.; out += [f"{n[-2:]}:{green.NAMES[i[j]][6:]} {a[j]:.0f}m along {t[j]:.1f}m aside x{g:.2f}" for j, g in zip(np.where(q)[0], f)]; m.vertices.foreach_set("co", co.ravel()); m.attributes["scl"].data.foreach_set("vector", s.ravel()); m.update()
    if say: print("open line:", len(out), "crowns", "; ".join(out[:24]))


def leave_out(places):
    """trees that green.place has put down at these places sink out of sight"""
    for n in ("green_forest_lo", "green_forest_hi"):
        o = bpy.data.objects.get(n)
        if o is None: continue
        m = o.data; k = len(m.vertices); co = np.empty(k * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        for x, y in places: co[np.hypot(co[:, 0] - x, co[:, 1] - y) < .8, 2] -= 500.
        m.vertices.foreach_set("co", co.ravel()); m.update()
