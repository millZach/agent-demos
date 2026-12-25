"""Hold Still: what lies on the forest floor. Changed only by the lead.
    litter.scatter(eye, look, half, far, density, ...)  copies of finished patches (each about a square metre of needles, dropped sequoia twigs, bark flakes, crumbs, sticks, cones) laid on the ground, plus scanned branches and bark"""
import bpy, numpy as np, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import land, ground
PH = "/root/work/holdstill/share/ph/"
PAL = dict(needle=[(.30, .165, .075), (.22, .115, .055), (.36, .235, .125), (.15, .085, .045)], spray=[(.21, .095, .045), (.27, .125, .055), (.155, .075, .040), (.12, .105, .045)], bark=[(.20, .075, .040), (.26, .105, .055), (.14, .060, .036), (.30, .16, .095)], stick=[(.17, .125, .090), (.25, .20, .155), (.115, .080, .058)], cone=[(.105, .062, .036), (.14, .082, .044), (.085, .080, .045)], crumb=[(.10, .055, .034), (.16, .080, .045), (.22, .125, .072), (.07, .045, .032)])


class Bag:
    def __init__(s): s.v, s.f, s.c, s.n = [], [], [], 0
    def add(s, v, f, c):                                                       # v: (m, k, 3) m equal pieces, f: (q, 4) of one piece, c: (m, 3)
        m, k = v.shape[:2]; s.v.append(v.reshape(-1, 3)); s.f.append((f[None] + (np.arange(m) * k)[:, None, None]).reshape(-1, 4) + s.n); s.c.append(np.repeat(c, k, 0)); s.n += m * k
    def out(s): return np.concatenate(s.v), np.concatenate(s.f), np.concatenate(s.c)


def tubes(P, R, sides):
    """P (m, k, 3) centre lines, R (m, k) radii -> closed-looking tubes"""
    m, k = P.shape[:2]; T = np.gradient(P, axis=1); T /= np.maximum(np.linalg.norm(T, axis=2, keepdims=True), 1e-9); up = np.tile([0, 0, 1.], (m, k, 1)); A = np.cross(T, up); A /= np.maximum(np.linalg.norm(A, axis=2, keepdims=True), 1e-6); B = np.cross(A, T); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); v = P[:, :, None] + R[:, :, None, None] * (np.cos(a)[None, None, :, None] * A[:, :, None] + np.sin(a)[None, None, :, None] * B[:, :, None]); i = np.arange((k - 1) * sides).reshape(k - 1, sides); j = np.roll(i, -1, 1); return v.reshape(m, -1, 3), np.stack([i, j, j + sides, i + sides], -1).reshape(-1, 4)


def patch(seed, needles=900, sprays=70, flakes=80, sticks=11, cones=2, crumbs=520, R=.78):
    g = np.random.default_rng(seed); b = Bag(); pick = lambda k, n: np.array(PAL[k])[g.integers(0, len(PAL[k]), n)] * g.uniform(.72, 1.3, (n, 1))
    def spot(n, z0, z1): r = R * np.sqrt(g.random(n)) * (1 + .22 * g.normal(size=n)); a = g.uniform(0, 2 * np.pi, n); return np.stack([np.cos(a) * r, np.sin(a) * r, g.uniform(z0, z1, n)], 1)
    if needles:                                                               # dry fir and pine needles, a little bent
        n = needles; c = spot(n, .001, .011); L = np.where(g.random(n) < .22, g.uniform(.06, .13, n), g.uniform(.018, .034, n)); a = g.uniform(0, 2 * np.pi, n); t = g.normal(0, .16, n); d = np.stack([np.cos(a) * np.cos(t), np.sin(a) * np.cos(t), np.sin(t)], 1); s = np.stack([-np.sin(a), np.cos(a), 0 * a], 1); w = g.uniform(.0007, .0011, n)[:, None]; k = [c - d * L[:, None] / 2, c + np.stack([0 * a, 0 * a, L * .06], 1) + s * (L * g.normal(0, .06, n))[:, None], c + d * L[:, None] / 2]; v = np.stack([q + e * s * w for q in k for e in (-1, 1)], 1); b.add(v, np.array([[0, 1, 3, 2], [2, 3, 5, 4]]), pick("needle", n))
    if sprays:                                                                # dropped sequoia twigs: cords with side cords
        n = sprays; c = spot(n, .003, .014); L = g.uniform(.05, .20, n); a = g.uniform(0, 2 * np.pi, n); cu = g.normal(0, .9, n); k = 7; s = np.linspace(-.5, .5, k); th = a[:, None] + cu[:, None] * s[None]; st = np.stack([np.cos(th), np.sin(th)], -1) * (L / (k - 1))[:, None, None]; P = np.zeros((n, k, 3)); P[:, :, :2] = np.cumsum(st, 1); P -= P.mean(1, keepdims=True); P[:, :, 2] = np.abs(np.sin(s[None] * 3 + g.uniform(0, 3, (n, 1)))) * .010 * g.uniform(.3, 1.6, (n, 1)); P += c[:, None]; col = pick("spray", n); q, f = tubes(P, np.linspace(1, .55, k)[None] * g.uniform(.0012, .0021, (n, 1)), 4); b.add(q, f, col)
        for z in range(6): i = g.integers(1, k - 1, n); o = P[np.arange(n), i]; e = th[np.arange(n), i] + np.where(z % 2, 1, -1) * g.uniform(.35, .85, n); l = L * g.uniform(.16, .42, n); u = np.linspace(0, 1, 4); Q = o[:, None] + np.stack([np.cos(e)[:, None] * u * l[:, None], np.sin(e)[:, None] * u * l[:, None], (u ** 2) * g.uniform(-.003, .012, (n, 1))], -1); q, f = tubes(Q, np.linspace(1, .5, 4)[None] * g.uniform(.0010, .0016, (n, 1)), 3); b.add(q, f, col * g.uniform(.8, 1.2, (n, 1)))
    def chunk(n, size, flat, kind, z):                                        # bent splinters and crumbs: a deformed box
        c = spot(n, z, z + .006); L = size[0] * (size[1] / size[0]) ** (g.random(n) ** 1.7); W = L * g.uniform(.18, .55, n); H = L * g.uniform(*flat, n); x = np.array([-1, -1, -1, -1, 0, 0, 0, 0, 1, 1, 1, 1.]); y = np.array([-1, 1, 1, -1, -1, 1, 1, -1, -1, 1, 1, -1.]); h = np.array([-1, -1, 1, 1.] * 3); p = np.stack([x * L[:, None] / 2, y * W[:, None] / 2, h * H[:, None] / 2], -1); p *= g.uniform(.55, 1.25, p.shape); p[:, 4:8, 2] += (L * g.normal(0, .07, n))[:, None]; a = g.uniform(0, 2 * np.pi, n); t = g.normal(0, .28, n); ca, sa, ct, stt = np.cos(a), np.sin(a), np.cos(t), np.sin(t); X = p[..., 0] * ct[:, None] + p[..., 2] * stt[:, None]; Z = -p[..., 0] * stt[:, None] + p[..., 2] * ct[:, None]; v = np.stack([X * ca[:, None] - p[..., 1] * sa[:, None], X * sa[:, None] + p[..., 1] * ca[:, None], Z], -1) + c[:, None]
        f = [[0, 1, 2, 3], [11, 10, 9, 8]] + [[o + i, o + (i + 1) % 4, o + 4 + (i + 1) % 4, o + 4 + i][::-1] for o in (0, 4) for i in range(4)]; b.add(v, np.array(f), pick(kind, n))
    if flakes: chunk(flakes, (.014, .085), (.06, .20), "bark", .004)
    if crumbs: chunk(crumbs, (.003, .014), (.35, .9), "crumb", .001)
    if sticks:
        n = sticks; k = 9; c = spot(n, .004, .016); L = .045 * (8. ** (g.random(n) ** 1.6)); a = g.uniform(0, 2 * np.pi, n); s = np.linspace(-.5, .5, k); wig = np.cumsum(g.normal(0, .10, (n, k)), 1) + a[:, None]; st = np.stack([np.cos(wig), np.sin(wig)], -1) * (L / (k - 1))[:, None, None]; P = np.zeros((n, k, 3)); P[:, :, :2] = np.cumsum(st, 1); P -= P.mean(1, keepdims=True); P += c[:, None]; P[:, :, 2] += .004 + np.abs(g.normal(0, .004, (n, 1))) + s[None] * g.normal(0, .04, (n, 1)) * L[:, None]; q, f = tubes(P, np.linspace(1, .6, k)[None] * (.0018 + .0075 * (L / .6)[:, None]) * g.uniform(.7, 1.2, (n, k)), 6); b.add(q, f, pick("stick", n))
    if cones:
        n = cones; u, w = 26, 18; th, ph = np.meshgrid(np.linspace(0, 2 * np.pi, u, endpoint=False), np.linspace(.12, np.pi - .10, w)); sc = np.abs(np.sin(th * 4 + ph * 5.5)) * np.abs(np.sin(ph * 5.5 - th * 4 + .6)); r = .0205 * (1 - .32 * (1 - np.minimum(sc * 1.6, 1)) ** 2); e = np.stack([r * np.sin(ph) * np.cos(th), r * np.sin(ph) * np.sin(th), .0285 * np.cos(ph)], -1).reshape(-1, 3); i = np.arange((w - 1) * u).reshape(w - 1, u); j = np.roll(i, -1, 1); f = np.stack([i, i + u, j + u, j], -1).reshape(-1, 4); V = []
        for q in range(n): a = g.uniform(0, 2 * np.pi); t = np.pi / 2 + g.normal(0, .2); Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); Rx = np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]]); V.append(e * g.uniform(.8, 1.25) @ (Rz @ Rx).T + spot(1, .017, .021)[0])
        b.add(np.array(V), f, pick("cone", n))
    return b.out()


def mat():
    m = bpy.data.materials.get("lead_litter")
    if m: return m
    m = bpy.data.materials.new("lead_litter"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "tint"; i = nt.nodes.new("ShaderNodeObjectInfo"); r = nt.nodes.new("ShaderNodeMapRange"); r.inputs[3].default_value = .78; r.inputs[4].default_value = 1.2; nt.links.new(i.outputs["Random"], r.inputs[0]); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 260.; q = nt.nodes.new("ShaderNodeMapRange"); q.inputs[1].default_value = .3; q.inputs[2].default_value = .7; q.inputs[3].default_value = .7; q.inputs[4].default_value = 1.25; nt.links.new(n.outputs[0], q.inputs[0]); k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; nt.links.new(r.outputs[0], k.inputs[0]); nt.links.new(q.outputs[0], k.inputs[1]); v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "SCALE"; nt.links.new(a.outputs["Color"], v.inputs[0]); nt.links.new(k.outputs[0], v.inputs["Scale"]); nt.links.new(v.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .72; p.inputs["Specular IOR Level"].default_value = .28; return m


KIND = dict(duff=dict(sticks=6, crumbs=900, flakes=110), thin=dict(needles=320, sprays=20, flakes=42, sticks=3, cones=0, crumbs=760), bare=dict(needles=60, sprays=4, flakes=16, sticks=1, cones=0, crumbs=420), sticks=dict(needles=600, sprays=60, flakes=130, sticks=11, cones=3, crumbs=800))


def library(kinds=("duff", "thin", "bare", "sticks"), each=5):
    c = bpy.data.collections.get("lead_litter_lib")
    if c: return c, sorted(o.name for o in c.objects)
    c = bpy.data.collections.new("lead_litter_lib")
    for a, k in enumerate(kinds):
        for j in range(each): v, f, t = patch(100 * a + j, **KIND[k]); m = land.mesh(f"litter_{k}_{j}", v, f, dict(tint=t), smooth=False); m.materials.append(mat()); c.objects.link(bpy.data.objects.new(f"litter_{k}_{j}", m))
    for name, keep in (("bark_debris_01", "_LOD2"), ("dry_branches_medium_01", ""), ("stone_01", "_LOD2")):
        with bpy.data.libraries.load(PH + f"{name}/{name}.blend", link=False) as (a, b): b.objects = [o for o in a.objects if keep in o]
        for o in b.objects:
            if o.type == "MESH": o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.name = "litter_x_" + o.name; c.objects.link(o)
    return c, sorted(o.name for o in c.objects)


def lay(names, x, y, idx, scale, seed, sink=0., spin=None, name="lead_litter"):
    import green_bpy as B
    g = np.random.default_rng(seed); n = len(x); z = land.height(x, y) - sink; N = ground.normal(x, y); a = (g.uniform(0, 2 * np.pi, n) if spin is None else spin) / 2; q1 = np.stack([np.cos(a), 0 * a, 0 * a, np.sin(a)], 1); ax = np.stack([-N[:, 1], N[:, 0], 0 * a], 1); c = np.sqrt((1 + np.clip(N[:, 2], -1, 1)) / 2); q2 = np.concatenate([c[:, None], ax / (2 * c)[:, None]], 1); w1, x1, y1, z1 = q2.T; w2, x2, y2, z2 = q1.T; q = np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], 1); s = np.broadcast_to(np.asarray(scale)[..., None] if np.ndim(scale) else np.float64(scale), (n, 1)); return B.instancer(name, B.coll("lead_floor"), bpy.data.collections["lead_litter_lib"], np.stack([x, y, z], 1), q, np.repeat(s, 3, 1), idx)


def scatter(eye, look, half=40., far=34., mask=None, dens=1.9, seed=3, big=1., free=None):
    """mask(x, y) -> 0 bare trodden ground .. 1 deep litter. free(x, y) -> True where nothing may lie (under feet, inside trunks, on the path)"""
    c, names = library(); g = np.random.default_rng(seed); w = math.radians(2 * half); n = int(w * far * far / 2 * dens); r = far * np.sqrt(g.random(n)); a = math.radians(look) + g.uniform(-w / 2, w / 2, n); x, y = eye[0] + np.sin(a) * r, eye[1] + np.cos(a) * r; R = np.hypot(x, y); ok = R > 3.2
    if free is not None: ok &= ~free(x, y)
    x, y = x[ok], y[ok]; n = len(x); m = (land.fbm(x / 2.6, y / 2.6, 31, 4) - .5) * 1.1 + (np.ones(n) * .62 if mask is None else mask(x, y)); u = g.random(n); kind = np.where(m > .72, "sticks", np.where(m > .42, "duff", np.where(m > .16, "thin", "bare"))); keep = u < np.clip(.35 + m, .25, 1); x, y, kind = x[keep], y[keep], kind[keep]; idx = np.array([names.index(f"litter_{k}_{j}") for k, j in zip(kind, g.integers(0, 5, len(kind)))]); lay(names, x, y, idx, g.uniform(.85, 1.2, len(x)), seed + 1); print("patches on the ground", len(x))
    X = [i for i, k in enumerate(names) if k.startswith("litter_x_")]; br = [i for i in X if "branches" in names[i]]; bk = [i for i in X if "bark" in names[i]]; st = [i for i in X if "stone" in names[i]]
    for k, L, d, s0, s1 in (("branch", br, .10, .5, 1.5), ("bark", bk, .16, .25, 1.0), ("stone", st, .05, .3, 1.3)):
        n = int(w * far * far / 2 * d * big); r = far * np.sqrt(g.random(n)); a = math.radians(look) + g.uniform(-w / 2, w / 2, n); x, y = eye[0] + np.sin(a) * r, eye[1] + np.cos(a) * r; ok = np.hypot(x, y) > 4.2
        if free is not None: ok &= ~free(x, y)
        if mask is not None: ok &= g.random(n) < np.clip(mask(x, y) * 1.3, .10, 1)
        x, y = x[ok], y[ok]; lay(names, x, y, np.array(L)[g.integers(0, len(L), len(x))], g.uniform(s0, s1, len(x)), seed + 7, sink=.012, name="lead_" + k)
