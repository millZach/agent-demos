"""Rough 3D version of the race. blender -b -P layout.py -- --frames 1-1080 --step 12 --size 640x362 --spp 6 --out DIR [--clay]"""
import bpy, sys, os, math, argparse, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import course as C
ap = argparse.ArgumentParser()
ap.add_argument("--frames", default="1-1080"); ap.add_argument("--step", type=int, default=1); ap.add_argument("--size", default="640x362")
ap.add_argument("--spp", type=int, default=6); ap.add_argument("--out", default="/root/collie/raw/lay"); ap.add_argument("--clay", action="store_true")
ap.add_argument("--save", default=""); ap.add_argument("--cpu", action="store_true")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection

# ------------------------------------------------------------------ helpers
MATS = {}
def mat(name, rgb, rough=.8):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    if A.clay: rgb = [0.42 + 0.16 * (sum(rgb) / 3)] * 3
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    if not A.clay:
        nt = m.node_tree; cd = nt.nodes.new("ShaderNodeCameraData"); ex = nt.nodes.new("ShaderNodeMath"); ex.operation = "MULTIPLY"; ex.inputs[1].default_value = -1 / 190.
        e2 = nt.nodes.new("ShaderNodeMath"); e2.operation = "EXPONENT"; e3 = nt.nodes.new("ShaderNodeMath"); e3.operation = "SUBTRACT"; e3.inputs[0].default_value = 1.0
        fog = nt.nodes.new("ShaderNodeEmission"); fog.inputs[0].default_value = (.50, .56, .55, 1); fog.inputs[1].default_value = .55; mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes["Material Output"]
        nt.links.new(cd.outputs["View Distance"], ex.inputs[0]); nt.links.new(ex.outputs[0], e2.inputs[0]); nt.links.new(e2.outputs[0], e3.inputs[1]); nt.links.new(e3.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(fog.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    MATS[name] = m; return m
def add(name, v, f, m, smooth=False):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); k = f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32))
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    me.update(calc_edges=True); me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def tube(p, q, r0, r1=None, n=10):
    """capped tube between two points; returns verts, quads"""
    p, q = np.array(p, float), np.array(q, float); r1 = r0 if r1 is None else r1
    d = q - p; d /= np.linalg.norm(d); a = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
    w = np.linspace(0, 2 * np.pi, n, endpoint=False); ring = np.cos(w)[:, None] * a + np.sin(w)[:, None] * b
    v = np.concatenate([p + ring * r0, q + ring * r1, [p], [q]]); f = []
    for i in range(n):
        j = (i + 1) % n; f += [[i, j, n + j, n + i], [2 * n, j, i, i], [2 * n + 1, n + i, n + j, n + j]]
    return v, np.array(f)
def join(parts):
    V, F, k = [], [], 0
    for v, f in parts: V.append(v); F.append(f + k); k += len(v)
    return np.concatenate(V), np.concatenate(F)
def box(c, s):
    c, s = np.array(c, float), np.array(s, float) / 2
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s + c
    return v, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
def scatter(proto, pos, yaw, scl, tilt=None):
    """many copies of one shape as a single mesh"""
    v, f = proto; n, m = len(pos), len(v); c, s = np.cos(yaw), np.sin(yaw)
    x = v[None, :, 0] * scl[:, None]; y = v[None, :, 1] * scl[:, None]; z = v[None, :, 2] * scl[:, None]
    out = np.stack([x * c[:, None] - y * s[:, None] + pos[:, 0:1], x * s[:, None] + y * c[:, None] + pos[:, 1:2], z + pos[:, 2:3]], -1)
    if tilt is not None: out[..., 0] += z * tilt[:, 0:1]; out[..., 1] += z * tilt[:, 1:2]
    return out.reshape(-1, 3), (f[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, f.shape[1])

# ------------------------------------------------------------------ ground
s_all = np.arange(0, C.S[-1] - .2, 0.5); line = C.at(s_all)
Apt, Ppt = C.at(C.S_A), C.at(C.S_P)
u = np.linspace(0, 1, 60)[1:-1]; chord = Apt + (Ppt - Apt) * u[:, None]; chord[:, 2] -= 0.55 * np.sin(np.pi * u)
anchors = np.concatenate([line, chord])
def wob(x, y): return .55 * np.sin(x * .13 + 1.7) * np.cos(y * .11) + .28 * np.sin(x * .31 + y * .23) + .12 * np.sin(x * .9 - y * .7)
def ground(P):
    """height of the forest floor and distance to the nearest path"""
    out = np.empty(len(P)); dist = np.empty(len(P))
    for i in range(0, len(P), 20000):
        q = P[i:i + 20000]; d2 = ((q[:, None, :2] - anchors[None, :, :2]) ** 2).sum(-1); dm = np.sqrt(d2.min(1))
        w = np.exp(-d2 / (2 * (2.2 + .35 * dm[:, None]) ** 2)) + 1e-12; h = (w * anchors[None, :, 2]).sum(1) / w.sum(1)
        away = C.smooth((dm - 1.6) / 7); out[i:i + 20000] = h + away * (wob(q[:, 0], q[:, 1]) + .05 * np.clip(dm - 5, 0, 30)); dist[i:i + 20000] = dm
    return out, dist
lo, hi = anchors.min(0) - 42, anchors.max(0) + 42
gx, gy = np.arange(lo[0], hi[0], .6), np.arange(lo[1], hi[1], .6); GX, GY = np.meshgrid(gx, gy, indexing="ij")
GP = np.stack([GX.ravel(), GY.ravel()], 1); gz, gd = ground(GP)
def trail_only(P): return np.sqrt((((P[:, None, :2] - line[None, :, :2]) ** 2).sum(-1)).min(1))
near = np.where(gd < 4)[0]; td = np.full(len(GP), 99.); td[near] = trail_only(GP[near]); gz += -.24 * (1 - C.smooth((td - 1.05) / .35)) + .16 * C.smooth((td - 1.0) / .7) * (1 - C.smooth((td - 3.2) / 3.0))
nx, ny = len(gx), len(gy); idx = np.arange(nx * ny).reshape(nx, ny)
add("Forest floor", np.c_[GP, gz], np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4), mat("moss", (.105, .135, .035)), True)
# trail ribbon with berms, the jump and a puddle dip
ss = np.arange(2, C.S[-1] - 1, .12); ll = np.linspace(-1, 1, 25); wid = 1.15 + .75 * C.smooth((ss - C.S_LIP + 6) / 3) * (1 - C.smooth((ss - C.S_LIP - 9) / 3)) + 1.2 * C.smooth((ss - C.S_P + 6) / 8) + 3.4 * C.smooth((ss - C.S_TAIL + 16) / 8)
SS, LL = np.meshgrid(ss, ll, indexing="ij"); LW = LL * np.interp(ss, ss, wid)[:, None]
P = C.at(SS.ravel(), LW.ravel()); s1, l1 = SS.ravel(), LW.ravel()
pud = C.smooth((s1 - C.S_PUD0) / 1.2) * (1 - C.smooth((s1 - C.S_PUD1 + 1.2) / 1.2))
P[:, 2] += C.kick(s1) * (1 - C.smooth((np.abs(l1) - .55) / 1.05)) + C.bank(s1, l1) - .10 * pud * (1 - (LL.ravel()) ** 4) + .02 * np.sin(s1 * 5 + l1 * 7) * np.sin(s1 * 2.3) + .07 * (np.abs(LL.ravel()) ** 2.2 - .55) * (1 - C.smooth((s1 - C.S_LIP + C.KICK_L + 1) / 1) * (1 - C.smooth((s1 - C.S_LIP - 9) / 2)))
i2 = np.arange(len(ss) * 25).reshape(len(ss), 25)
add("Trail", P, np.stack([i2[:-1, :-1], i2[:-1, 1:], i2[1:, 1:], i2[1:, :-1]], -1).reshape(-1, 4), mat("dirt", (.082, .052, .034), .45), True)
ps = np.arange(C.S_PUD0, C.S_PUD1, .2); pl = np.linspace(-1, 1, 9); PS, PL = np.meshgrid(ps, pl, indexing="ij")
e = np.sin(np.pi * (ps - C.S_PUD0) / (C.S_PUD1 - C.S_PUD0)) ** .35 * 1.05; W = C.at(PS.ravel(), (PL * e[:, None]).ravel()); W[:, 2] = C.at(C.S_PUD1)[2] - .012
i3 = np.arange(len(ps) * 9).reshape(-1, 9); add("Puddle", W, np.stack([i3[:-1, :-1], i3[:-1, 1:], i3[1:, 1:], i3[1:, :-1]], -1).reshape(-1, 4), mat("water", (.05, .04, .03), .03), True)

# ------------------------------------------------------------------ forest
dog_xy = C.dog[:, :2]
def clear(P, r_trail, r_dog):
    a = trail_only(P); d = np.sqrt((((P[:, None, :2] - dog_xy[None, ::3]) ** 2).sum(-1)).min(1)); return (a > r_trail) & (d > r_dog)
cand = rng.uniform(lo[:2] + 3, hi[:2] - 3, (9000, 2)); keep = []
gap = C.at(163.0)[:2]; truck = C.at(C.S_TAIL)[:2]
ok = clear(cand, 1.75, 1.25); sunny = np.linalg.norm(cand - (gap + [-9, 0]), axis=1) < 11; ok &= ~sunny | (rng.random(len(cand)) < .06); ok &= np.linalg.norm(cand - (truck + [0, 6]), axis=1) > 13
for p in cand[ok]:
    if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 3.3 ** 2 for q in keep[-600:]) and all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 3.3 ** 2 for q in keep[:-600]): keep.append(p)
trees = np.array(keep); ent = C.at(C.S_A); trees = np.concatenate([trees, [[ent[0] - 1.55, ent[1] + 5.5], [ent[0] + 1.5, ent[1] + 5.0]]]); tz, _ = ground(trees)
def trunk():
    z = np.array([-.6, .15, .7, 2, 6, 14, 26, 40]); r = np.array([.50, .47, .36, .31, .28, .23, .14, .02]); n = 14; w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    fl = 1 + .10 * np.sin(w * 5)[None] * (z[:, None] < 1.5); v = np.stack([np.cos(w)[None] * r[:, None] * fl, np.sin(w)[None] * r[:, None] * fl, np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3)
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(z) - 1) for j in range(n)]; return v, np.array(f)
def boughs(z0, z1, L0, layers, per, seed):
    r = np.random.default_rng(seed); V, F = [], []
    for i in range(layers):
        q = i / (layers - 1); z = z0 + (z1 - z0) * q; L = L0 * (1 - q) ** .8 + .25
        for j in range(per):
            a = 2 * np.pi * (j / per + r.random() * .12) + i; l = L * r.uniform(.75, 1.15); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); k = len(V)
            V += [d * .1 + [0, 0, z], d * l * .4 + s * l * .20 + [0, 0, z - l * .05], d * l * .4 - s * l * .20 + [0, 0, z - l * .05], d * l * .8 + s * l * .15 + [0, 0, z - l * .22], d * l * .8 - s * l * .15 + [0, 0, z - l * .22], d * l + [0, 0, z - l * .38]]
            F += [[k, k + 2, k + 1, k + 1], [k + 1, k + 2, k + 4, k + 3], [k + 3, k + 4, k + 5, k + 5]]
    return np.array(V), np.array(F)
ty, ts = rng.uniform(0, 6.28, len(trees)), rng.uniform(.55, 1.5, len(trees)); ts[-2:] = 1.25; tilt = rng.normal(0, .012, (len(trees), 2)); tp = np.c_[trees, tz]
v, f = scatter(trunk(), tp, ty, ts, tilt); add("Trunks", v, f, mat("bark", (.115, .098, .082)), True)
for k in range(3):
    m = np.arange(len(trees)) % 3 == k; v, f = scatter(boughs(8, 39, 3.6, 17, 7, k), tp[m], ty[m], ts[m], tilt[m]); add("Boughs%d" % k, v, f, mat("needles", (.045, .10, .035)))
young = rng.uniform(lo[:2] + 3, hi[:2] - 3, (2600, 2)); young = young[clear(young, 2.2, 1.9) & (np.linalg.norm(young - (truck + [0, 4]), axis=1) > 10)][:900]; yz, yd = ground(young); m = yd < 30; young, yz = young[m], yz[m]
v, f = scatter(boughs(.35, 4.2, 1.15, 11, 7, 9), np.c_[young, yz], rng.uniform(0, 6.28, len(young)), rng.uniform(.4, 1.25, len(young))); add("Young hemlock", v, f, mat("needles2", (.07, .15, .05)))
def fern(seed):
    r = np.random.default_rng(seed); V, F = [], []
    for j in range(15):
        a = 2 * np.pi * j / 15 + r.normal(0, .15); L = r.uniform(.7, 1.0); up = r.uniform(.55, .85); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); pr = None
        for i in range(8):
            q = i / 7; c = d * L * (q * .95) + np.array([0, 0, up * math.sin(min(q * 2.0, 2.35)) * .8]); w = .105 * math.sin(math.pi * min(q * .9 + .12, 1)) * L
            if pr is not None:
                k = len(V); mid = (pr + c) / 2; V += [pr, c, mid + s * w + d * .035, mid - s * w + d * .035]; F += [[k, k + 1, k + 2, k + 2], [k, k + 3, k + 1, k + 1]]
            pr = c
    return np.array(V), np.array(F)
# ferns: thick beside the paths, some right in the way of the shortcut
fp = []
for s0, s1_, n, l0, l1_ in ((2, C.S_P, 3000, 1.15, 7.5), (C.S_P, C.S_TAIL - 8, 350, 2.7, 8)):
    a = rng.uniform(s0, s1_, n); b = (l0 + (l1_ - l0) * rng.random(n) ** 1.6) * rng.choice([-1, 1], n); fp.append(C.at(a, b)[:, :2])
q = rng.random(1500); cx = Apt[:2] + (Ppt - Apt)[:2] * (.06 + .9 * q[:, None]); cx[:, 0] += rng.normal(0, 4.2, 1500); fp.append(cx)
fp = np.concatenate(fp); keepf = trail_only(fp) > 1.1; dcam = np.sqrt((((fp[:, None] - dog_xy[None, ::3]) ** 2).sum(-1)).min(1)); cutz = (np.abs(fp[:, 1] - (Apt[1] + Ppt[1]) / 2) < abs(Ppt[1] - Apt[1]) / 2 - 3) & (trail_only(fp) > 3); keepf &= np.where(cutz, (dcam > .62) | (rng.random(len(fp)) < .16), dcam > 1.15); fp = fp[keepf]
far = rng.uniform(lo[:2] + 6, hi[:2] - 6, (5000, 2)); fz, fd = ground(far); far = far[(fd > 5) & (fd < 24)]; fp = np.concatenate([fp, far]); fz, _ = ground(fp)
for k in range(4):
    m = np.arange(len(fp)) % 4 == k; v, f = scatter(fern(k), np.c_[fp[m], fz[m] - .03], rng.uniform(0, 6.28, m.sum()), rng.uniform(.6, 1.25, m.sum())); add("Ferns%d" % k, v, f, mat("fern", (.065, .15, .035)))
# stones, roots, logs
n = 2600; a = rng.uniform(2, C.S_TAIL, n); b = rng.normal(0, .75, n) * np.interp(a, ss, wid) / 1.1; ico = np.array([[0, 0, 1], [.9, 0, .1], [-.5, .8, .1], [-.5, -.8, .1], [0, 0, -.6]]); icf = np.array([[0, 1, 2, 2], [0, 2, 3, 3], [0, 3, 1, 1], [4, 2, 1, 1], [4, 3, 2, 2], [4, 1, 3, 3]])
pp = C.at(a, b); pp[:, 2] += C.bank(a, b) + C.kick(a); m = ~((a > 107) & (a < 117)) & ~((a > 150) & (a < 157)); v, f = scatter((ico, icf), pp[m], rng.uniform(0, 6.28, m.sum()), rng.uniform(.010, .042, m.sum())); add("Stones", v, f, mat("stone", (.16, .15, .14)))
parts = []
for s0 in np.concatenate([rng.uniform(20, 100, 26), rng.uniform(120, 148, 8), rng.uniform(170, 184, 6)]):
    c = C.at(s0 + rng.normal(0, .18, 5), np.linspace(-1.4, 1.4, 5)); c[:, 2] += np.array([-.05, .015, .03, .015, -.05])
    for i in range(4): parts.append(tube(c[i], c[i + 1], .022, .022, 6))
v, f = join(parts); add("Roots", v, f, mat("root", (.15, .11, .08), .4), True)
LOG_U = .40; lc = Apt + (Ppt - Apt) * LOG_U; lz = lc[2] - .55 * math.sin(math.pi * LOG_U)
v, f = join([tube([lc[0] - 5.5, lc[1] - 1.0, lz + .95], [lc[0] + 6.5, lc[1] + 1.3, lz + 1.55], .50, .40, 20)]); add("Fallen log", v, f, mat("log", (.11, .13, .05)), True)
parts = []
for j in range(26):
    q = rng.uniform(.1, .9); c = np.array([lc[0] - 5.5 + 12 * q, lc[1] - 1.0 + 2.3 * q, lz + .95 + .6 * q - .42]); parts.append(tube(c, c + [rng.normal(0, .02), rng.normal(0, .02), -rng.uniform(.08, .24)], .02, .004, 5))
v, f = join(parts); add("Hanging moss", v, f, mat("moss2", (.14, .20, .06)))
parts = []
for j in range(46):
    a = rng.uniform(5, C.S_P); b = rng.choice([-1, 1]) * rng.uniform(3, 11); c = C.at(a, b); c[2] = ground(c[None])[0][0] + .12; d = rng.uniform(0, 3.14); L = rng.uniform(3, 9); e_ = c + np.array([math.cos(d) * L, math.sin(d) * L, 0]); e_[2] = ground(e_[None])[0][0] + .15
    q = c + (e_ - c) * np.linspace(0, 1, 12)[:, None]
    if clear(q, 1.7, 1.5).all(): parts.append(tube(c, e_, rng.uniform(.12, .38), rng.uniform(.10, .3), 12))
v, f = join(parts); add("Old logs", v, f, mat("log", (.11, .13, .05)), True)

# ------------------------------------------------------------------ pickup, tailgate towards the trail
Tm = C.at(C.S_TAIL); Th = float(C.head(C.S_TAIL)); T = Matrix.Translation(Vector(Tm)) @ Matrix.Rotation(Th, 4, "Z")
tb = join([box([0, .275, .83], [1.5, .55, .06]), box([0, 1.55, .80], [1.62, 2.0, .10]), box([-.88, 1.55, 1.05], [.14, 2.0, .52]), box([.88, 1.55, 1.05], [.14, 2.0, .52]), box([0, 2.58, 1.05], [1.75, .10, .52]), box([0, 3.0, .60], [1.7, 4.4, .24]), box([0, 5.0, .95], [1.85, 1.5, .55]), box([-.9, 1.55, .72], [.12, 2.0, .30]), box([.9, 1.55, .72], [.12, 2.0, .30])])
o = add("Pickup body", *tb, mat("truck", (.33, .035, .025), .3)); o.matrix_world = T
o = add("Pickup liner", *join([box([0, .275, .868], [1.46, .54, .02]), box([0, 1.55, .860], [1.62, 2.0, .03]), box([-.803, 1.55, 1.06], [.02, 2.0, .53]), box([.803, 1.55, 1.06], [.02, 2.0, .53]), box([-.88, 1.55, 1.322], [.17, 2.02, .03]), box([.88, 1.55, 1.322], [.17, 2.02, .03]), box([0, 2.522, 1.06], [1.62, .02, .53]), box([0, 2.58, 1.322], [1.76, .13, .03])] + [box([x, 1.40, .880], [.035, 2.2, .014]) for x in np.arange(-.70, .71, .14)] + [box([x, .275, .882], [.035, .50, .010]) for x in np.arange(-.63, .64, .14)]), mat("liner", (.018, .018, .020), .55)); o.matrix_world = T
o = add("Pickup cab", *join([box([0, 3.5, 1.25], [1.72, 1.7, .9]), box([0, 3.45, 1.70], [1.52, 1.4, .14])]), mat("truck", (.33, .035, .025), .3)); o.matrix_world = T
o = add("Pickup window", *join([box([0, 2.64, 1.47], [1.36, .03, .34]), box([-.865, 3.4, 1.47], [.02, 1.1, .32]), box([.865, 3.4, 1.47], [.02, 1.1, .32])]), mat("glass", (.03, .035, .04), .08)); o.matrix_world = T
o = add("Pickup lamps", *join([box([-.955, .565, 1.05], [.10, .05, .40]), box([.955, .565, 1.05], [.10, .05, .40])]), mat("lamp", (.45, .01, .01), .2)); o.matrix_world = T
o = add("Pickup bumper", *join([box([0, .50, .56], [1.86, .10, .17])]), mat("chrome", (.30, .30, .31), .25)); o.matrix_world = T
o = add("Pickup wheels", *join([tube([x, y, .38], [x + .24 * np.sign(x), y, .38], .38, .38, 22) for x in (-.72, .72) for y in (1.35, 4.75)]), mat("rubber", (.02, .02, .02)), True); o.matrix_world = T

# ------------------------------------------------------------------ figures
def ik(a, b, l1, l2, pole):
    """middle joint of a two-part limb"""
    a, b, pole = map(np.asarray, (a, b, pole)); d = b - a; L = np.linalg.norm(d); D = min(L, (l1 + l2) * .999); n = d / L
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = math.sqrt(max(l1 * l1 - x * x, 0)); p = pole - n * (pole @ n); p = p / (np.linalg.norm(p) + 1e-9); return a + n * x + p * h
class Meta:
    def __init__(s, name, m, res):
        s.mb = bpy.data.metaballs.new(name); s.mb.resolution = res; s.mb.render_resolution = res; s.mb.threshold = .6; s.ob = bpy.data.objects.new(name, s.mb); col.objects.link(s.ob); s.mb.materials.append(m); s.i = 0
    def begin(s): s.i = 0
    def el(s):
        if s.i >= len(s.mb.elements): s.mb.elements.new()
        e = s.mb.elements[s.i]; s.i += 1; e.stiffness = 10; return e
    def cap(s, p, q, r):
        p, q = Vector(p), Vector(q); e = s.el(); e.type = "CAPSULE"; d = q - p; e.co = (p + q) / 2; e.size_x = max(d.length / 2, 1e-3); e.radius = r / .78; e.rotation = Vector((1, 0, 0)).rotation_difference(d) if d.length > 1e-6 else Quaternion()
    def ell(s, p, rx, ry, rz, rot=None):
        e = s.el(); e.type = "ELLIPSOID"; e.co = Vector(p); m = max(rx, ry, rz); e.radius = m / .78; e.size_x, e.size_y, e.size_z = rx / m, ry / m, rz / m; e.rotation = rot if rot else Quaternion()
def wheel():
    n, k = 40, 8; a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.linspace(0, 2 * np.pi, k, endpoint=False); R, r = .335, .030
    v = np.stack([(r * np.sin(b))[None].repeat(n, 0), np.cos(a)[:, None] * (R + r * np.cos(b))[None], np.sin(a)[:, None] * (R + r * np.cos(b))[None]], -1).reshape(-1, 3)
    f = np.array([[i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k] for i in range(n) for j in range(k)])
    sp = [(v, f), tube([-.035, 0, 0], [.035, 0, 0], .03, .03, 10)]
    for i in range(14): w = 2 * np.pi * i / 14; sp.append(tube([.02 * (-1) ** i, 0, 0], [0, math.cos(w) * .32, math.sin(w) * .32], .0035, .0035, 4))
    return join(sp)
class Rider:
    def __init__(s, name, jacket, helmet, hair, tail):
        s.tail = tail; s.slim = .90 if tail else 1.0
        s.body = Meta(name + "Jacket", mat(name + "jacket", jacket), .035); s.legs = Meta(name + "Pants", mat("pants", (.035, .035, .04)), .035); s.hands = Meta(name + "Gloves", mat("glove", (.03, .03, .03)), .03)
        if tail and not A.clay:                      # her rainbow jacket: bands across body and sleeves, red at the shoulders, purple at the hem; the object colour carries where the back lies
            nt = MATS[name + "jacket"].node_tree; N = nt.nodes.new; Lk = nt.links.new; tc = N("ShaderNodeTexCoord"); sx = N("ShaderNodeSeparateXYZ"); oi = N("ShaderNodeObjectInfo"); sc_ = N("ShaderNodeSeparateColor"); Lk(tc.outputs["Object"], sx.inputs[0]); Lk(oi.outputs["Color"], sc_.inputs[0])
            def mt(op, *q):
                k = N("ShaderNodeMath"); k.operation = op
                for i_, v_ in enumerate(q):
                    if isinstance(v_, (int, float)): k.inputs[i_].default_value = v_
                    else: Lk(v_, k.inputs[i_])
                return k.outputs[0]
            u = mt("SUBTRACT", mt("ADD", mt("MULTIPLY", sx.outputs[1], sc_.outputs[0]), mt("MULTIPLY", sx.outputs[2], sc_.outputs[1])), sc_.outputs[2]); u = mt("SUBTRACT", u, mt("MULTIPLY", mt("MAXIMUM", mt("SUBTRACT", mt("ABSOLUTE", sx.outputs[0]), .19), 0.0), 2.1)); rp_ = N("ShaderNodeValToRGB"); cr = rp_.color_ramp; cr.interpolation = "CONSTANT"
            for i_, (p_, c_) in enumerate(((0, (.20, .035, .42)), (.18, (.015, .13, .62)), (.35, (.03, .36, .07)), (.52, (.86, .62, .03)), (.68, (.86, .22, .015)), (.84, (.72, .02, .03)))):
                e_ = cr.elements[i_] if i_ < 2 else cr.elements.new(p_); e_.position = p_; e_.color = (*c_, 1)
            Lk(mt("DIVIDE", mt("ADD", u, .14), 1.24), rp_.inputs[0]); Lk(rp_.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        fr = [tube((0, -.17, .34), (0, .33, .82), .032, .036), tube((0, -.17, .34), (0, -.36, .78), .02), tube((0, -.33, .70), (0, .32, .90), .022), tube((0, .32, .92), (0, .37, .74), .03)]
        for x in (-.065, .065): fr += [tube((x, .39, .72), (x * 1.1, .62, .36), .018), tube((x * .7, -.17, .35), (x * 1.1, -.60, .36), .013), tube((x * .7, -.33, .68), (x * 1.1, -.60, .36), .011)]
        fr += [tube((0, .33, .93), (0, .36, 1.00), .02), tube((-.38, .31, 1.03), (-.10, .37, 1.00), .013), tube((.10, .37, 1.00), (.38, .31, 1.03), .013), tube((-.11, .37, 1.0), (.11, .37, 1.0), .016), tube((-.40, .305, 1.032), (-.27, .335, 1.02), .019), tube((.27, .335, 1.02), (.40, .305, 1.032), .019), tube((0, -.36, .78), (0, -.40, .84), .014), box((0, -.44, .86), (.13, .27, .045))]
        s.frame = add(name + "Bike", *join(fr), mat(name + "bike", (.05, .05, .055), .35), True); s.w = [add(name + "Wheel%d" % i, *wheel(), mat("rubber", (.02, .02, .02)), True) for i in (0, 1)]
        s.crank = add(name + "Crank", *join([tube((-.07, 0, 0), (.07, 0, 0), .02), tube((.06, 0, 0), (.075, .17, 0), .013), tube((-.06, 0, 0), (-.075, -.17, 0), .013), box((.13, .17, 0), (.10, .09, .02)), box((-.13, -.17, 0), (.10, .09, .02)), tube((.045, 0, 0), (.052, 0, 0), .075, .075, 20)]), mat("metal", (.10, .10, .11), .3), True)
        n = 24; a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, 13); V = np.stack([.125 * np.cos(b)[:, None] * np.cos(a)[None], .155 * np.cos(b)[:, None] * np.sin(a)[None], .135 * np.sin(b)[:, None].repeat(n, 1)], -1).reshape(-1, 3)
        F = np.array([[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(12) for j in range(n)])
        V2 = V.copy(); low = np.where(V2[:, 1] > 0, .005, -.050); V2[:, 2] = np.maximum(V2[:, 2], low)
        s.helm = add(name + "Helmet", *join([(V2, F), box((0, .17, .060), (.20, .13, .014))]), mat(name + "helmet", helmet, .3), True)
        ball = lambda c, r: (V / np.array([.125, .155, .135]) * np.array(r) + np.array(c), F)
        s.face = add(name + "Face", *join([ball((0, .030, -.050), (.078, .098, .118)), ball((0, .128, -.055), (.014, .020, .022)), ball((0, -.03, -.16), (.052, .056, .070))]), mat("skin", (.58, .34, .24), .5), True)
        hv = [ball((0, -.050, -.070), (.090, .092, .072))] + ([ball((.080, .010, -.085), (.020, .045, .075)), ball((-.080, .010, -.085), (.020, .045, .075))] if tail else []); s.hair = add(name + "Hair", *join(hv), mat(name + "hair", hair, .5), True); s.gog = None
        if tail: s.tn = (9, 10); s.pony = add(name + "Ponytail", np.zeros((90, 3)), np.array([[a * 10 + b, a * 10 + (b + 1) % 10, (a + 1) * 10 + (b + 1) % 10, (a + 1) * 10 + b] for a in range(8) for b in range(10)]), mat(name + "hair", hair, .5), True)
        s.roll = 0.0; s.ped = 0.0; s.last = None
    def pose(s, i, st, look=0.0, stop=0.0, reach=0.0, target=None, t=0.0, ped=0.0):
        ds = st["s"][i] - 14; roll = -ds / .365; s.ped += 0
        ca = -ds / 2.35 * ped if ped > 0 else 0.0
        ca = st["crank"][i]
        M = Matrix.Translation(Vector(st["p"][i])) @ Matrix.Rotation(float(st["h"][i]), 4, "Z") @ Matrix.Rotation(-float(st["lean"][i]) * (1 - stop) - .10 * stop, 4, "Y") @ Matrix.Rotation(float(st["pitch"][i]), 4, "X")
        s.frame.matrix_world = M
        for w, y in zip(s.w, (-.60, .62)): w.matrix_world = M @ Matrix.Translation((0, y, .365)) @ Matrix.Rotation(roll, 4, "X")
        bb = np.array([0, -.17, .34]); s.crank.matrix_world = M @ Matrix.Translation(Vector(bb)) @ Matrix.Rotation(ca, 4, "X")
        sq = st["squat"][i]; air = float(st["fly"][i]); sway = .035 * math.sin(ca) * ped
        pel = np.array([sway, -.40 - .05 * sq, 1.03 - .13 * sq + .02 * abs(math.sin(ca)) * ped]); ch = np.array([sway * .5, .03 + .02 * stop, 1.42 - .15 * sq - .10 * stop]); nk = ch + [0, .07, .08]
        pel = pel * (1 - stop) + np.array([-.02, -.30, .97]) * stop; tw = look * .7
        cy, sy = math.cos(tw), math.sin(tw); sh = [ch + np.array([x * cy, x * sy, 0]) for x in (.185 * s.slim, -.185 * s.slim)]
        hd = nk + np.array([-.04 * look, .085, .115]); s.body.begin(); s.legs.begin(); s.hands.begin()
        s.body.cap(pel + [0, .03, .04], (pel + ch) / 2 + [0, 0, .035], .135 * s.slim); s.body.cap((pel + ch) / 2 + [0, 0, .035], ch + [0, 0, -.02], .15 * s.slim); s.body.cap(sh[0], sh[1], .085 * s.slim); s.body.cap(ch, nk, .07)
        for k, x in ((0, 1), (1, -1)):
            hand = np.array([x * .335, .32, 1.05]); 
            if x > 0 and reach > 0 and target is not None: hand = hand * (1 - reach) + np.array(M.inverted() @ Vector(target)) * reach
            el = ik(sh[k], hand, .33, .31, np.array([x * .9, -.25, .35]) * (1 - (reach if x > 0 else 0)) + np.array([.25, -.1, 1.2]) * (reach if x > 0 else 0)); s.body.cap(sh[k], el, .062); s.body.cap(el, hand + (el - hand) * .12, .050); s.hands.ell(hand + [0, .015, .012], .050, .055, .038)
            hip = pel + [x * .095, .01, -.02]; ft = bb + np.array([x * .13, .17 * math.cos(ca) * x, .17 * math.sin(ca) * x + .035])
            if stop > 0 and x < 0: ft = ft * (1 - stop) + np.array([-.42, -.05, .05]) * stop
            kn = ik(hip, ft + [0, -.03, .07], .44, .43, np.array([x * .35, 1, .15])); s.legs.cap(hip, kn, .085); s.legs.cap(kn, ft + [0, -.04, .08], .062); s.hands.ell(ft + [0, .045, .02], .048, .125, .042)
        for m in (s.body, s.legs, s.hands): m.ob.matrix_world = M
        d_ = ch - pel; l2 = float(d_[1] ** 2 + d_[2] ** 2); s.body.ob.color = (float(d_[1]) / l2, float(d_[2]) / l2, float(d_[1] * pel[1] + d_[2] * pel[2]) / l2, 1) 
        lk = Matrix.Rotation(look * 1.9, 4, "Z") @ Matrix.Rotation(-float(st["pitch"][i]) * .7 - .12 * stop + .05, 4, "X"); s.helm.matrix_world = M @ Matrix.Translation(Vector(hd)) @ lk; s.face.matrix_world = s.hair.matrix_world = s.helm.matrix_world
        if s.tail:                                   # ponytail: blown back at speed, hangs down when she stops
            R = s.helm.matrix_world; q = np.linspace(0, 1, 9); k5 = [0, .25, .5, .75, 1]; sw = .045 * math.sin(t * 5.1) + .025 * math.sin(t * 8.7 + 1); up = .020 * math.sin(t * 7.3) + .012 * math.sin(t * 12.1)
            pa = np.array([[0, -.118, -.060], [0, -.190, -.050], [0, -.262, -.062], [0, -.345, -.128], [0, -.425, -.215]]); pb = np.array([[.03, -.115, -.075], [.085, -.075, -.085], [.112, .010, -.135], [.112, .050, -.235], [.100, .056, -.345]]); pt = pa * (1 - stop) + pb * stop
            cen = np.stack([np.interp(q, k5, pt[:, a]) for a in range(3)], -1); cen[:, 0] += sw * q ** 1.5 * (1 - .8 * stop); cen[:, 2] += up * q * (1 - stop) + .012 * np.sin(q * 3.14) * (1 - stop); rad = np.interp(q, [0, .12, .45, .85, 1], [.020, .040, .050, .038, .008]); an = np.linspace(0, 2 * np.pi, 10, endpoint=False)
            co = cen[:, None] + np.stack([np.cos(an)[None] * rad[:, None], np.sin(an)[None] * rad[:, None] * .75, np.sin(an)[None] * rad[:, None] * .75], -1); s.pony.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); s.pony.data.update(); s.pony.matrix_world = R
for st, tl in ((C.R1, C.T_LIP - 1.15), (C.R2, C.T_LIP - .58)):
    on = np.clip(C.gauss((C.t < 3.2) | ((C.t > 8.2) & (C.t < 10.2)) | ((C.t > 25.2) & (C.t < 27.2)) | ((C.t > 33) & (C.t < 38.6)), 5), 0, 1); st["ped"] = on
    v = np.gradient(st["s"]); st["crank"] = -np.cumsum(v / 1.9 * on) ; k = np.round(st["crank"] / np.pi) * np.pi; lev = C.gauss(1 - on, 6); st["crank"] = st["crank"] * (1 - lev) + k * lev
    near = np.exp(-((C.tau - tl) / .28) ** 2) + np.exp(-((C.tau - tl - .85) / .2) ** 2); st["squat"] = np.clip(near + .25 * np.abs(st["lean"]), 0, 1)

class Dog:
    def __init__(s):
        s.dark = Meta("DogDark", mat("coat", (.03, .03, .032)), .016); s.white = Meta("DogWhite", mat("white", (.75, .73, .70)), .014); s.nose = add("DogNose", *tube((0, 0, 0), (0, .012, 0), .0135, .009, 12), mat("nose", (.01, .01, .01), .2), True)
        e = np.array([[-.030, 0, 0], [.030, 0, 0], [0, -.022, 0], [-.024, .002, .038], [.024, .002, .038], [0, -.014, .040], [.012, .040, .046]]); s.ears = [add("DogEar%d" % i, e * 1.12, np.array([[0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5], [3, 4, 6, 6], [4, 5, 6, 6], [5, 3, 6, 6]]), mat("coat", (.03, .03, .032)), True) for i in (0, 1)]
        s.collar = Meta("DogBandana", mat("bandana", (.86, .20, .02)), .014); s.grey = Meta("DogGrey", mat("speckled", (.30, .30, .31)), .016); s.tag = add("DogTag", *tube((0, 0, 0), (0, .004, 0), .017, .017, 16), mat("tagm", (.7, .6, .3), .2), True)
    def pose(s, i):
        t = C.t[i]; tau = C.tau[i]; fly = bool(C.fly_d[i]); h = float(C.body_h[i]); base = Vector(C.dog[i]); u = np.clip((tau - C.T_LIP) / .707, 0, 1); air = fly and t < 26; rest = C.smooth((t - 40.0) / .6)
        ph = float(C.ph[i]); g = float(C.gal[i]); bp = (.32 - .66 * u) if air else g * .10 * math.sin(ph + .6); base.z += g * .03 * math.sin(ph)
        M = Matrix.Translation(base) @ Matrix.Rotation(h, 4, "Z") @ Matrix.Translation((0, 0, .42)) @ Matrix.Rotation(bp, 4, "X") @ Matrix.Translation((0, 0, -.42))
        Hd = Matrix.Translation(Vector(C.eye[i])) @ Matrix.Rotation(float(C.yaw[i]), 4, "Z") @ Matrix.Rotation(float(C.pit[i]) * .8, 4, "X"); H = M.inverted() @ Hd
        hp = lambda x, y, z: np.array(H @ Vector((x, y, z)))
        D, W = s.dark, s.white; D.begin(); W.begin(); st = g * .05 * math.cos(ph)
        D.ell((0, .13, .43), .112, .18, .145); D.ell((0, -.04, .445), .100, .18, .118); D.ell((0, -.20, .435), .108, .145, .130); W.ell((0, .235 + st * .3, .40), .078, .085, .105)
        W.cap((0, .10, .325), (0, .22, .345), .060); nb = np.array([0, .22, .47]); sk = hp(0, -.062, -.030); D.cap(nb, sk + (nb - sk) * .25, .072); W.cap(nb + [0, .03, -.05], sk + (nb - sk) * .45 + [0, .01, -.045], .058)
        D.ell(sk, .060, .068, .054); D.ell(hp(0, -.10, -.03), .058, .05, .055); W.cap(hp(0, -.012, -.050), hp(0, .072, -.060), .0235); W.cap(hp(0, -.004, -.020), hp(0, -.075, .022), .0095); W.cap(hp(0, .0, -.075), hp(0, .055, -.079), .016)
        s.nose.matrix_world = Hd @ Matrix.Translation((0, .094, -.050))
        for k, x in ((0, -1), (1, 1)): s.ears[k].matrix_world = Hd @ Matrix.Translation((x * .047, -.080, .004)) @ Matrix.Diagonal((x, 1, 1, 1)) @ Matrix.Rotation(-.55, 4, "Y") @ Matrix.Rotation(-.35 if not air else .10, 4, "X")
        nc = nb + (sk - nb) * .45; B, Gy = s.collar, s.grey; B.begin(); Gy.begin()
        B.cap(nb + [-.055, -.015, .045], nb + [.055, -.015, .045], .055); B.cap(nb + [0, -.02, .062], nb + [0, -.145, .052], .040); B.cap(nb + [-.045, -.03, .050], nb + [-.012, -.13, .055], .034); B.cap(nb + [.045, -.03, .050], nb + [.012, -.13, .055], .034)
        B.cap(nb + [-.075, .02, .0], nb + [-.030, .085, -.075], .030); B.cap(nb + [.075, .02, .0], nb + [.030, .085, -.075], .030); B.cap(nb + [-.02, .085, -.075], nb + [.02, .10, -.115], .028)
        Gy.cap(nb + [-.050, .035, -.055], nb + [-.062, .0, -.115], .055); Gy.cap(nb + [.050, .035, -.055], nb + [.062, .0, -.115], .055); Gy.cap(nb + (sk - nb) * .30 + [0, 0, -.02], nb + (sk - nb) * .62 + [0, 0, -.02], .066); B.ob.matrix_world = M; Gy.ob.matrix_world = M
        s.tag.matrix_world = M @ Matrix.Translation(Vector(nc + [0, .045 + .02 * air, -.088 + .035 * air])) @ Matrix.Rotation(.5, 4, "X")
        for k, x in ((0, -1), (1, 1)):
            sh = np.array([x * .070, .175, .40]); hp_ = np.array([x * .072, -.215, .43]); a = ph + (0 if x < 0 else .75); b = ph + math.pi * .95 + (0 if x < 0 else .6)
            if air:
                f = np.array([0, np.interp(u, [0, .2, .45, .8, 1], [.10, .22, .36, .34, .24]), np.interp(u, [0, .2, .45, .8, 1], [-.20, -.16, -.13, -.24, -.33])]) + [0, .03 * x, .02 * x]; r = np.array([0, np.interp(u, [0, .3, .6, 1], [-.33, -.40, -.36, -.05]), np.interp(u, [0, .3, .6, 1], [-.28, -.17, -.12, -.24])]) + [0, .03 * x, -.015 * x]
            else:
                f = np.array([0, .10 + .34 * math.cos(a), -.375 + .235 * max(0, -math.sin(a)) + .06 * max(0, math.cos(a)) ** 2]); r = np.array([0, -.02 + .30 * math.cos(b), -.385 + .16 * max(0, -math.sin(b))]); f = f * g + np.array([0, .03, -.385]) * (1 - g); r = r * g + np.array([0, -.03, -.40]) * (1 - g)
            fp_, rp = sh + f, hp_ + r; e1 = ik(sh, fp_, .20, .20, np.array([0, -1, .2])); D.cap(sh, e1 + (sh - e1) * .35, .054); W.cap(e1 + (sh - e1) * .30, fp_, .036); d = fp_ - e1; d /= np.linalg.norm(d) + 1e-9; toe = fp_ + (d * .025 + np.array([0, .028, -.004])); W.ell((fp_ + toe) / 2, .034, .050, .028)
            kn = ik(hp_, rp, .22, .24, np.array([0, 1, .1])); D.cap(hp_, kn, .078); D.cap(kn, rp + (kn - rp) * .30, .040); W.cap(rp + (kn - rp) * .28, rp, .030); W.ell(rp + [0, .02, 0], .032, .046, .026)
        tl = np.array([0, -.31, .47]); w = .04 * math.sin(ph * .5) + rest * .22 * math.sin(t * 24)
        for k in range(5):
            nx_ = tl + np.array([w * (k + 1) * .5, -.098, (.004 - .010 * k + .012 * max(0, k - 2) ** 2) + rest * .05 - (.0 if air else .02)]); (W if k >= 4 else D).cap(tl, nx_ if k < 4 else nx_ + (nx_ - tl) * .25, [.032, .042, .050, .052, .054][k]); tl = nx_
        D.ob.matrix_world = M; W.ob.matrix_world = M
class Drops:
    def __init__(s, kind, m):
        s.kind = kind; n = len(C.SPRAY[kind][0]); s.v = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]]); f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        s.o = add("Drops " + kind, np.zeros((n * 6, 3)), (f[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 3), m, True)
    def pose(s, i):
        x, r = C.drops(s.kind, C.tau[i]); v = C.drops(s.kind, C.tau[i] - .012)[0]; d = np.where(np.abs(x - v) < 1, x - v, 0); co = x[:, None] + s.v[None] * r[:, None, None]
        co[:, 5] -= d * .9; s.o.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); s.o.data.update()
wet, mud = Drops("water", mat("splash", (.44, .37, .29), .15)), Drops("mud", mat("mud", (.07, .045, .03), .5))
y, b, dg = Rider("Yellow", (.72, .50, .02), (.03, .03, .03), (.085, .042, .018), False), Rider("Blue", (.02, .14, .55), (.75, .75, .75), (.66, .46, .17), True), Dog()

# ------------------------------------------------------------------ light, camera, drawing
for o in bpy.data.objects:
    if o.name.startswith("Boughs"): o.visible_shadow = o.visible_diffuse = False
    if o.name.startswith("Trunks"): o.visible_diffuse = False
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.72, .78, .82, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.15
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 2.6; sun.data.angle = .05; sun.data.color = (1, .93, .82); col.objects.link(sun); sun.rotation_euler = (math.radians(52), 0, math.radians(-68))
cam = bpy.data.objects.new("Eyes", bpy.data.cameras.new("Eyes")); cam.data.lens = 17.5; cam.data.clip_start = .012; cam.data.clip_end = 400; col.objects.link(cam); sc.camera = cam
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = map(int, A.size.split("x")); r.resolution_percentage = 100; r.use_persistent_data = True; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93
c = sc.cycles; c.device = "CPU" if A.cpu else "GPU"; c.samples = A.spp; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = not A.cpu; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.use_animated_seed = True
pf = bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type = "OPTIX"; pf.get_devices()
for d in pf.devices: d.use = d.type == "OPTIX"
sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = .6
def state(i):
    t = C.t[i]
    lk = float(C.smooth((t - .15) / .35) * (1 - C.smooth((t - 1.55) / .45))); stop = float(C.smooth((t - 40.4) / .7)); rc = float(C.smooth((t - 42.5) / .8)); scr = .025 * math.sin((t - 43) * 11) * rc
    tgt = C.eye[i] + np.array([0, 0, .105]) + C.FWD(np.array([C.yaw[i]]))[0] * -.03 + np.array([scr, 0, 0])
    y.pose(i, C.R1, look=lk - .30 * stop, stop=stop, reach=rc, target=tgt, t=t, ped=float(C.R1["ped"][i])); b.pose(i, C.R2, look=.33 * float(C.smooth((t - 40.8) / .7)), stop=float(C.smooth((t - 40.8) / .7)), t=t, ped=float(C.R2["ped"][i])); dg.pose(i); wet.pose(i); mud.pose(i)
    own = bool(np.linalg.norm(np.array(C.cam_pos[i]) - np.array(C.eye[i])) < .012)
    if own != getattr(dg, "own", None):
        dg.own = own
        for o in [dg.dark.ob, dg.white.ob, dg.nose, dg.collar.ob, dg.grey.ob, dg.tag] + dg.ears: o.visible_camera = not own
    m = np.eye(4); m[:3, :3] = C.cam_rot[i]; m[:3, 3] = C.cam_pos[i]; cam.matrix_world = Matrix(m.tolist()); cam.data.lens = float(C.lens[i])
if __name__ == "__main__":
    f0, f1 = (list(map(int, A.frames.split("-"))) * 2)[:2]; os.makedirs(A.out, exist_ok=True); t0 = time.time()
    print("BUILT trees %d ferns %d" % (len(trees), len(fp)), flush=True)
    for f in range(f0, f1 + 1, A.step):
        state(f - 1); r.filepath = "%s/%04d.jpg" % (A.out, f); bpy.ops.render.render(write_still=True)
    n = len(range(f0, f1 + 1, A.step)); print("DRAWN %d pictures, %.2f s each" % (n, (time.time() - t0) / n), flush=True)
    if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
