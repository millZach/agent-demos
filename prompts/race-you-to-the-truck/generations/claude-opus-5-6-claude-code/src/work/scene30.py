"""Rough 3D version of the race: forest, trail, puddle, ramp, truck, riders, dog, camera.
FPS=48 GAPW=8 blender -b -P scene.py -- --frames 1-2160 --size 1280x704 --spp 18 --foge .2 --open --noown --out DIR      (add --cpu without a card, --step 12 for a quick look)"""
import bpy, sys, os, math, argparse, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import course as C0           # the first version's paths: only used to place the trees, so the forest stays the same
import course10 as C
ap = argparse.ArgumentParser()
ap.add_argument("--frames", default="1-1080"); ap.add_argument("--step", type=int, default=1); ap.add_argument("--size", default="640x362")
ap.add_argument("--spp", type=int, default=6); ap.add_argument("--out", default="/root/collie/raw/lay"); ap.add_argument("--clay", action="store_true")
ap.add_argument("--fogl", type=float, default=95.); ap.add_argument("--foge", type=float, default=.30); ap.add_argument("--sky", type=float, default=4.0); ap.add_argument("--ev", type=float, default=.9); ap.add_argument("--nodog", action="store_true"); ap.add_argument("--open", action="store_true"); ap.add_argument("--save", default=""); ap.add_argument("--cpu", action="store_true"); ap.add_argument("--noown", action="store_true"); ap.add_argument("--pupil", type=float, default=.9)
ap.add_argument("--nat", action="store_true"); ap.add_argument("--exr", action="store_true"); ap.add_argument("--can", type=float, default=.35); ap.add_argument("--horizon", type=float, default=.030); ap.add_argument("--noriders", action="store_true"); ap.add_argument("--mblur", type=float, default=0); ap.add_argument("--farf", type=float, default=1.0)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
rng = np.random.default_rng(7); FOG_L, FOG_E = A.fogl, A.foge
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
        nt = m.node_tree; cd = nt.nodes.new("ShaderNodeCameraData"); ex = nt.nodes.new("ShaderNodeMath"); ex.operation = "MULTIPLY"; ex.inputs[1].default_value = -1 / FOG_L
        e2 = nt.nodes.new("ShaderNodeMath"); e2.operation = "EXPONENT"; e3 = nt.nodes.new("ShaderNodeMath"); e3.operation = "SUBTRACT"; e3.inputs[0].default_value = 1.0
        fog = nt.nodes.new("ShaderNodeEmission"); fog.inputs[0].default_value = (.46, .53, .52, 1) if not A.nat else (.86, .92, .90, 1); fog.inputs[1].default_value = FOG_E; mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes["Material Output"]
        nt.links.new(cd.outputs["View Distance"], ex.inputs[0]); nt.links.new(ex.outputs[0], e2.inputs[0]); nt.links.new(e2.outputs[0], e3.inputs[1]); nt.links.new(e3.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(fog.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    MATS[name] = m; return m
def nmat(name, cols, scale=1.2, rough=.8, fine=14., grain=(.35, 1.3), rough2=None, stretch=(1, 1, 1), bump=0):
    """blotches of several colours and fine grain, so that nothing is one flat colour"""
    if name in MATS: return MATS[name]
    m = mat(name, cols[0], rough)
    if A.clay: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes["Principled BSDF"]; g = N("ShaderNodeNewGeometry"); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; L(g.outputs["Position"], mp.inputs["Vector"])
    def noise(s, d):
        t = N("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = s; t.inputs["Detail"].default_value = d; t.inputs["Roughness"].default_value = .62; L(mp.outputs[0], t.inputs["Vector"]); return t.outputs[0]
    a = noise(scale, 4); r = N("ShaderNodeValToRGB"); cr = r.color_ramp; k = len(cols)
    for i, c_ in enumerate(cols):
        p = .34 + .32 * i / max(k - 1, 1); e = cr.elements[i] if i < 2 else cr.elements.new(p); e.position = p; e.color = (*c_, 1)
    L(a, r.inputs[0]); q = N("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = grain[1]; q.inputs[2].default_value = grain[0]; L(noise(fine, 3), q.inputs[0])
    v = N("ShaderNodeVectorMath"); v.operation = "SCALE"; L(r.outputs[0], v.inputs[0]); L(q.outputs[0], v.inputs["Scale"]); L(v.outputs[0], b.inputs["Base Color"])
    if rough2 is not None:
        z = N("ShaderNodeMapRange"); z.inputs["From Min"].default_value = .40; z.inputs["From Max"].default_value = .60; z.inputs["To Min"].default_value = rough2; z.inputs["To Max"].default_value = rough; L(noise(scale * 1.7, 2), z.inputs["Value"]); L(z.outputs[0], b.inputs["Roughness"])
    if bump:
        w = N("ShaderNodeMath"); w.operation = "ADD"; L(noise(fine * .9, 5), w.inputs[0]); w2 = N("ShaderNodeMath"); w2.operation = "MULTIPLY"; w2.inputs[1].default_value = 1.6; L(noise(fine * .28, 3), w2.inputs[0]); L(w2.outputs[0], w.inputs[1])
        bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = .9; bu.inputs["Distance"].default_value = bump; L(w.outputs[0], bu.inputs["Height"]); L(bu.outputs[0], b.inputs["Normal"])
    return m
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

def inst(name, proto, m, pos, yaw, scl, tilt=None):
    """many copies of one shape, kept in memory only once"""
    src_ = add(name + " shape", proto[0], proto[1], m) if isinstance(proto, tuple) else scan_shape(name + " shape", proto); src_.location = (0, 0, -600); me = None
    if getattr(proto, "nw", 0): src_.data.materials.append(nmat("boughwood", [(.020, .016, .012), (.036, .029, .022), (.052, .046, .036)], 3., .8, 30.)); mi_ = np.zeros(len(src_.data.polygons), np.int32); mi_[-proto.nw:] = 1; src_.data.polygons.foreach_set("material_index", mi_)
    me = bpy.data.meshes.new(name + " points"); me.vertices.add(len(pos)); me.vertices.foreach_set("co", np.asarray(pos, np.float32).ravel())
    r_ = np.zeros((len(pos), 3), np.float32); r_[:, 2] = yaw
    if tilt is not None:
        for i_ in range(len(pos)): r_[i_] = (Matrix.Rotation(float(tilt[i_, 0]), 3, "Y") @ Matrix.Rotation(-float(tilt[i_, 1]), 3, "X") @ Matrix.Rotation(float(yaw[i_]), 3, "Z")).to_euler("XYZ")
    me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", r_.ravel()); me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.asarray(scl, np.float32)); me.update(); o = bpy.data.objects.new(name, me); col.objects.link(o)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = ng.nodes.new; L = ng.links.new
    gi, go, ip, oi, na, nb, er = N("NodeGroupInput"), N("NodeGroupOutput"), N("GeometryNodeInstanceOnPoints"), N("GeometryNodeObjectInfo"), N("GeometryNodeInputNamedAttribute"), N("GeometryNodeInputNamedAttribute"), N("FunctionNodeEulerToRotation")
    oi.transform_space = "ORIGINAL"; oi.inputs["Object"].default_value = src_; oi.inputs["As Instance"].default_value = True; na.data_type = "FLOAT_VECTOR"; na.inputs["Name"].default_value = "rot"; nb.data_type = "FLOAT"; nb.inputs["Name"].default_value = "scl"
    L(gi.outputs[0], ip.inputs["Points"]); L(oi.outputs["Geometry"], ip.inputs["Instance"]); L(na.outputs["Attribute"], er.inputs[0]); L(er.outputs[0], ip.inputs["Rotation"]); L(nb.outputs["Attribute"], ip.inputs["Scale"]); L(ip.outputs[0], go.inputs[0]); md = o.modifiers.new("copies", "NODES"); md.node_group = ng; return o
class Two(tuple): nw = 0
def conifer(seed, z0, z1, L0, layers, per, n1, n2, stem=0.0):
    """boughs with side twigs and small sprays of needles, drooping at the tips"""
    r = np.random.default_rng(seed); V = []; B_ = []
    for i in range(layers):
        q = i / (layers - 1); L = L0 * (1 - q) ** .85 + .10 * L0
        for j in range(per):
            a = 2 * math.pi * (j + r.random() * .7) / per + i * 2.4; l = L * r.uniform(.55, 1.15); z = z0 + (z1 - z0) * (q + r.uniform(-.5, .5) / layers); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); u_ = np.array([0, 0, 1.0]); up = r.uniform(.05, .22); dr = r.uniform(.25, .50); at_ = lambda t: d * (l * t) + u_ * (z + l * (up * t - dr * t * t)); B_.append((at_, s, u_, .0042 * l + .004))
            for k in range(n1):
                t = min((k + .6 + r.uniform(-.35, .35)) / n1, .985); w = l * .46 * math.sin(math.pi * min(t * .80 + .17, 1)) * r.uniform(.75, 1.2); b = at_(t); e = at_(min(t + .5 / n1, 1)) - b
                for x in (-1, 1):
                    g = s * x * r.uniform(.50, 1.0) + d * r.uniform(.35, .90) - u_ * r.uniform(.05, .45); g = g / np.linalg.norm(g) * w * r.uniform(.42, 1.22)
                    if n2 and r.random() < .09: continue
                    if n2 == 0: V += [b - e * .32, b + e * .32, b + g]; continue
                    V += [b - e * .08, b + e * .08, b + g]; h = np.cross(g, u_); h = h / (np.linalg.norm(h) + 1e-9) * w * .34
                    for m_ in range(n2):
                        v_ = (m_ + .5) / n2; p = b + g * v_; c_ = g * (.40 / n2); f_ = 1.05 - .75 * v_
                        for y_ in (-1, 1):
                            if r.random() < .10: continue
                            V += [p - c_, p + c_, p + h * y_ * f_ * r.uniform(.50, 1.20) + g * r.uniform(.04, .34) - u_ * r.uniform(-.04, .20) * w]
    if stem > 0:
        c_ = [np.array([math.cos(w_) * stem, math.sin(w_) * stem, 0]) for w_ in (0, 2.09, 4.19)]
        for k in range(3): p, q = c_[k], c_[(k + 1) % 3]; V += [p, q, q * .1 + [0, 0, z1], p, q * .1 + [0, 0, z1], p * .1 + [0, 0, z1]]
    nv = len(V)
    for at_, s, u_, w0 in B_:          # the bough itself: thin, three-sided, bent like the bough
        ring = []
        for t in (0, .22, .45, .70, .97): w = w0 * (1 - .82 * t); c_ = at_(t); ring.append((c_ + s * w - u_ * w * .5, c_ - s * w - u_ * w * .5, c_ + u_ * w))
        for a_, b_ in zip(ring[:-1], ring[1:]):
            for x in range(3): y = (x + 1) % 3; V += [a_[x], a_[y], b_[y], a_[x], b_[y], b_[x]]
    V = np.array(V); o = Two((V, np.arange(len(V)).reshape(-1, 3))); o.nw = (len(V) - nv) // 3; return o
def sprig(seed, ns=15, nl=30):
    """low shrub: arching stems with small leaves left and right"""
    r = np.random.default_rng(seed); V = []
    for j in range(ns):
        a = r.uniform(0, 6.28); d = np.array([math.cos(a), math.sin(a), 0]); L = r.uniform(.45, .95); o = r.uniform(.25, .75); at_ = lambda t: d * (.05 + L * o * t) + np.array([0, 0, L * (1.0 * t - .42 * t * t)]); s_ = np.array([-d[1], d[0], 0])
        for k in range(5): p, q = at_(k / 5), at_((k + 1) / 5); V += [p - s_ * .003, p + s_ * .003, q + s_ * .003, q - s_ * .003]
        for k in range(nl):
            t = .16 + .84 * (k + r.random()) / nl; p = at_(t); g = s_ * (1 if k % 2 else -1) * r.uniform(.6, 1) + d * r.uniform(.1, .8) + np.array([0, 0, r.uniform(-.35, .45)]); g /= np.linalg.norm(g); w = np.cross(g, [r.normal(0, .35), r.normal(0, .35), 1.0]); w /= np.linalg.norm(w); l = r.uniform(.030, .062); V += [p, p + g * l * .5 + w * l * .27, p + g * l, p + g * l * .5 - w * l * .27]
    V = np.array(V); return V, np.arange(len(V)).reshape(-1, 4)
def sprig2(seed, ns=8):
    """small forest plant: thin stems, pairs of oval leaves folded along the middle, each hanging a little differently"""
    r = np.random.default_rng(seed); V, F = [], []
    for j in range(ns):
        a = r.uniform(0, 6.28); d = np.array([math.cos(a), math.sin(a), 0]); L = r.uniform(.40, .95); o = r.uniform(.25, .8); at_ = lambda t: d * (.04 + L * o * t) + np.array([0, 0, L * (1.0 * t - .45 * t * t)]); s_ = np.array([-d[1], d[0], 0])
        for k in range(6): p, q = at_(k / 6), at_((k + 1) / 6); w_ = .0022 * (1 - .1 * k); n = len(V); V += [p - s_ * w_, p + s_ * w_, q + s_ * w_, q - s_ * w_]; F.append([n, n + 1, n + 2, n + 3])
        for k in range(r.integers(9, 15)):
            t = .22 + .78 * (k + r.random()) / 14; p = at_(min(t, 1)); g = s_ * (1 if k % 2 else -1) * r.uniform(.6, 1) + d * r.uniform(.1, .8) + np.array([0, 0, r.uniform(-.45, .35)]); g /= np.linalg.norm(g); w = np.cross(g, [r.normal(0, .3), r.normal(0, .3), 1.0]); w /= np.linalg.norm(w); u_ = np.cross(w, g); l = r.uniform(.040, .085); b_ = l * r.uniform(.20, .30); n = len(V); fo = b_ * r.uniform(.15, .5); dr = l * r.uniform(.0, .22)
            mid = [p, p + g * l * .30 - u_ * 0, p + g * l * .66 - u_ * dr * .4, p + g * l - u_ * dr]; V += mid + [mid[1] + w * b_ * .92 + u_ * fo, mid[2] + w * b_ * .74 + u_ * fo * .8, mid[1] - w * b_ * .92 + u_ * fo, mid[2] - w * b_ * .74 + u_ * fo * .8]
            F += [[n, n + 1, n + 4, n + 4], [n + 1, n + 2, n + 5, n + 4], [n + 2, n + 3, n + 5, n + 5], [n, n + 6, n + 1, n + 1], [n + 1, n + 6, n + 7, n + 2], [n + 2, n + 7, n + 3, n + 3]]
    return np.array(V), np.array(F)
# ------------------------------------------------------------------ ground
s_all = np.arange(0, C.S[-1] - .2, 0.5); line = C.at(s_all)
Apt, Ppt = C.at(C.S_A), C.at(C.S_P)
u = np.linspace(0, 1, 60)[1:-1]; chord = Apt + (Ppt - Apt) * u[:, None]; chord[:, 2] -= 0.55 * np.sin(np.pi * u)
anchors = np.concatenate([line, chord])
def wob(x, y): return .55 * np.sin(x * .13 + 1.7) * np.cos(y * .11) + .28 * np.sin(x * .31 + y * .23) + .12 * np.sin(x * .9 - y * .7)
def hum(x, y):
    """humps, hollows and rotten stumps under the needles"""
    return .10 * np.sin(x * 2.1 + 1.3 * np.sin(y * 1.1)) * np.cos(y * 1.9 + .9 * np.sin(x * .8)) + .05 * np.sin(x * 4.7 + y * 2.9) * np.cos(y * 5.3 - x * 1.7) + .06
def ground(P):
    """height of the forest floor and distance to the nearest path"""
    out = np.empty(len(P)); dist = np.empty(len(P))
    for i in range(0, len(P), 20000):
        q = P[i:i + 20000]; d2 = ((q[:, None, :2] - anchors[None, :, :2]) ** 2).sum(-1); dm = np.sqrt(d2.min(1))
        w = np.exp(-d2 / (2 * (2.2 + .35 * dm[:, None]) ** 2)) + 1e-12; h = (w * anchors[None, :, 2]).sum(1) / w.sum(1)
        away = C.smooth((dm - 1.6) / 7); out[i:i + 20000] = h + away * (wob(q[:, 0], q[:, 1]) + .05 * np.clip(dm - 5, 0, 30)) + C.smooth((dm - .55) / .9) * hum(q[:, 0], q[:, 1]); dist[i:i + 20000] = dm
    return out, dist
# ------------------------------------------------------------------ scanned plants, ground and bark (Poly Haven, CC0)
PH = "/root/collie/dl/ph/"; SCAN = A.open and not A.clay
def ph_img(f, data=False):
    im = bpy.data.images.load(f, check_existing=True)
    if data: im.colorspace_settings.name = "Non-Color"
    return im
def ph_file(asset, k):
    import glob
    f = sorted(glob.glob(PH + asset + "/textures/*_%s_2k.*" % k)); return ([x for x in f if "twigs" in x] or f)[0]
def scan_mat(asset, tint, rough=.60, trans=.22, var=.7, tag="", tint2=None):
    """scanned leaves with their own picture and cut-out, every plant a little lighter or darker"""
    nm = "scan_" + asset + tag
    if nm in MATS: return MATS[nm]
    m = mat(nm, (.03, .05, .02), rough); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes["Principled BSDF"]; mx = [n for n in nt.nodes if n.type == "MIX_SHADER"][0]; out = nt.nodes["Material Output"]
    d, a = N("ShaderNodeTexImage"), N("ShaderNodeTexImage"); d.image = ph_img(ph_file(asset, "diff")); a.image = ph_img(ph_file(asset, "alpha"), True)
    oi = N("ShaderNodeObjectInfo"); q = N("ShaderNodeMapRange"); q.inputs["To Min"].default_value = 1 - var / 2; q.inputs["To Max"].default_value = 1 + var / 2; L(oi.outputs["Random"], q.inputs["Value"])
    t = N("ShaderNodeVectorMath"); t.operation = "MULTIPLY"; t.inputs[1].default_value = tint; L(d.outputs["Color"], t.inputs[0]);
    if tint2:                                        # from fresh green to tired olive brown, another mix for every plant
        w1 = N("ShaderNodeMath"); w1.operation = "MULTIPLY"; w1.inputs[1].default_value = 7.13; L(oi.outputs["Random"], w1.inputs[0]); w2 = N("ShaderNodeMath"); w2.operation = "FRACT"; L(w1.outputs[0], w2.inputs[0]); xm = N("ShaderNodeMix"); xm.data_type = "VECTOR"; L(w2.outputs[0], xm.inputs["Factor"]); xm.inputs[4].default_value = tint; xm.inputs[5].default_value = tint2; L(xm.outputs[1], t.inputs[1])
    v = N("ShaderNodeVectorMath"); v.operation = "SCALE"; L(t.outputs[0], v.inputs[0]); L(q.outputs[0], v.inputs["Scale"]); L(v.outputs[0], b.inputs["Base Color"])
    tl = N("ShaderNodeBsdfTranslucent"); L(v.outputs[0], tl.inputs["Color"]); x1 = N("ShaderNodeMixShader"); x1.inputs[0].default_value = trans; L(b.outputs[0], x1.inputs[1]); L(tl.outputs[0], x1.inputs[2]); L(x1.outputs[0], mx.inputs[1])
    tr = N("ShaderNodeBsdfTransparent"); x2 = N("ShaderNodeMixShader"); L(a.outputs["Color"], x2.inputs[0]); L(tr.outputs[0], x2.inputs[1]); L(mx.outputs[0], x2.inputs[2]); L(x2.outputs[0], out.inputs["Surface"]); return m
def scan_me(asset, name, m, k, kz=1.0):
    with bpy.data.libraries.load(PH + asset + "/" + asset + ".blend", link=False) as (src, dst): dst.objects = [name]
    o = dst.objects[0]; me = o.data.copy(); me.transform(Matrix.Diagonal((k, k, k * kz, 1.0)) @ o.matrix_basis.to_3x3().to_4x4()); me.materials.clear(); me.materials.append(m); me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32)); bpy.data.objects.remove(o); return me
def scan_fir(k):
    with bpy.data.libraries.load(PH + "fir_sapling/fir_sapling.blend", link=False) as (src, dst): dst.objects = ["fir_sapling_" + "abc"[k]]
    o = dst.objects[0]; me = o.data.copy(); me.transform(Matrix.Diagonal((2.2, 2.2, 2.3, 1.0))); me.materials.clear(); me.materials.append(mat("firtwig", (.050, .038, .028), .8)); me.materials.append(scan_mat("fir_sapling", (.27, .72, .55), .6, .12)); bpy.data.objects.remove(o); return me
def scan_shape(name, me): o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def scan_ground(nm, one, two, rough, lo_, hi_, spots=.35, box=False, bump=.012):
    """scanned ground: two pictures (file, tile in metres, tint) in patches"""
    m = mat(nm, (.03, .025, .015), rough); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes["Principled BSDF"]; g = N("ShaderNodeNewGeometry"); cs = []
    for i, (f, tile, tint) in enumerate((one, two)):
        mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3; mp.inputs["Rotation"].default_value = (0, 0, 0 if box else .65 * i); L(g.outputs["Position"], mp.inputs["Vector"]); t = N("ShaderNodeTexImage"); t.image = ph_img(PH + "tex/" + f + "_diff_2k.jpg"); L(mp.outputs[0], t.inputs["Vector"])
        if box: t.projection = "BOX"; t.projection_blend = .3
        w = N("ShaderNodeVectorMath"); w.operation = "MULTIPLY"; w.inputs[1].default_value = tint; L(t.outputs["Color"], w.inputs[0]); cs.append((t, w))
    def noise(s, d):
        z = N("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = s; z.inputs["Detail"].default_value = d; z.inputs["Roughness"].default_value = .62; L(g.outputs["Position"], z.inputs["Vector"]); return z.outputs[0]
    r = N("ShaderNodeMapRange"); r.inputs["From Min"].default_value = lo_; r.inputs["From Max"].default_value = hi_; L(noise(spots, 5), r.inputs["Value"]); x = N("ShaderNodeMix"); x.data_type = "VECTOR"; L(r.outputs[0], x.inputs["Factor"]); L(cs[0][1].outputs[0], x.inputs[4]); L(cs[1][1].outputs[0], x.inputs[5])
    q = N("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = 1.3; q.inputs[2].default_value = .35; L(noise(.9, 4), q.inputs[0]); v = N("ShaderNodeVectorMath"); v.operation = "SCALE"; L(x.outputs[1], v.inputs[0]); L(q.outputs[0], v.inputs["Scale"]); L(v.outputs[0], b.inputs["Base Color"])
    h = N("ShaderNodeVectorMath"); h.operation = "LENGTH"; L(x.outputs[1], h.inputs[0]); bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = .8; bu.inputs["Distance"].default_value = bump * 30; L(h.outputs["Value"], bu.inputs["Height"]); L(bu.outputs[0], b.inputs["Normal"]); return m
if SCAN:
    scan_ground("floor", ("forest_leaves_04", 1.7, (.135, .175, .235)), ("forrest_ground_01", 2.3, (.070, .125, .080)), .78, .50, .60)
    scan_ground("bark", ("bark_brown_02", 1.35, (.29, .30, .37)), ("pine_bark", 1.2, (.215, .33, .46)), .80, .46, .60, spots=.12, box=True)
    SFERN, SDEAD = scan_mat("fern_02", (.33, .42, .70) if not A.nat else (.225, .335, .400), .66 if not A.nat else .46, .20 if not A.nat else .22, .7, "", (.52, .37, .62) if not A.nat else (.330, .345, .360)), scan_mat("fern_02", (.80, .37, 1.35) if not A.nat else (.47, .235, .40), .78, .12, .8, "dead"); SSAL, SHUC = scan_mat("shrub_04", (.110, .215, .125), .58, .16, .7, "", (.175, .200, .110)), scan_mat("shrub_02", (.26, .47, .33), .62, .15)
def ferns_(k, dead=False): return scan_me("fern_02", ("fern_02_b", "fern_02_c", "fern_02_b", "fern_02_a")[k % 4], SDEAD if dead else SFERN, (1.80, 2.05, 1.95, 2.3)[k % 4], .60 if dead else 1.08)

class NT:
    """short way to write shader nodes"""
    def __init__(s, m): s.m = m; s.t = m.node_tree; s.N = s.t.nodes.new; s.L = s.t.links.new; s.g = s.N("ShaderNodeNewGeometry"); s.P = s.g.outputs["Position"]; s.b = s.t.nodes["Principled BSDF"]
    def put(s, k, v): s.L(v, k) if hasattr(v, "links") else setattr(k, "default_value", v)
    def M(s, op, a, b=None, c=None, clamp=False):
        n = s.N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None: s.put(n.inputs[i], v)
        return n.outputs[0]
    def V(s, op, a, b=None, k=None):
        n = s.N("ShaderNodeVectorMath"); n.operation = op; s.put(n.inputs[0], a)
        if b is not None: s.put(n.inputs[1], b)
        if k is not None: s.put(n.inputs["Scale"], k)
        return n.outputs["Value"] if op == "LENGTH" else n.outputs[0]
    def mixv(s, f, a, b): n = s.N("ShaderNodeMix"); n.data_type = "VECTOR"; s.put(n.inputs["Factor"], f); s.put(n.inputs[4], a); s.put(n.inputs[5], b); return n.outputs[1]
    def mix(s, f, a, b): n = s.N("ShaderNodeMix"); n.data_type = "FLOAT"; s.put(n.inputs[0], f); s.put(n.inputs[2], a); s.put(n.inputs[3], b); return n.outputs[0]
    def R(s, v, a, b, c=0.0, d=1.0): n = s.N("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"; s.put(n.inputs["Value"], v); n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b; n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d; return n.outputs[0]
    def noise(s, sc_, dt=3, vec=None, r=.62): z = s.N("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = sc_; z.inputs["Detail"].default_value = dt; z.inputs["Roughness"].default_value = r; s.L(vec if vec is not None else s.P, z.inputs["Vector"]); return z.outputs[0]
    def pic(s, f, tile, turn, data=False): mp = s.N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3; mp.inputs["Rotation"].default_value = (0, 0, turn); s.L(s.P, mp.inputs["Vector"]); t = s.N("ShaderNodeTexImage"); t.image = ph_img(PH + "tex/" + f, data); s.L(mp.outputs[0], t.inputs["Vector"]); return t.outputs["Color"]
    def attr(s, nm): a = s.N("ShaderNodeAttribute"); a.attribute_name = nm; p = s.N("ShaderNodeSeparateXYZ"); s.L(a.outputs["Vector"], p.inputs[0]); return p.outputs[0], p.outputs[1], p.outputs[2]
def floor_nodes(q):
    """needles, twigs and old leaves with moss on the humps: colour, height, slope of the scanned relief"""
    a = q.V("SCALE", q.V("MULTIPLY", q.pic("forrest_ground_03_diff_2k.jpg", 1.35, 0), (.108, .110, .112)), k=q.R(q.pic("forrest_ground_03_disp_2k.jpg", 1.35, 0, True), .16, .38, .42, 1.55)); b = q.V("MULTIPLY", q.pic("forest_leaves_04_diff_2k.jpg", 1.7, .65), (.098, .112, .140)); c = q.mixv(q.R(q.noise(.55, 5), .50, .60), a, b); c = q.mixv(q.R(q.noise(.23, 3), .54, .64), c, q.V("MULTIPLY", q.pic("leaves_forest_ground_diff_2k.jpg", 1.9, .65), (.075, .085, .100))); c = q.V("SCALE", c, k=q.M("MULTIPLY_ADD", q.noise(.8, 4), 1.2, .40))
    f = q.R(q.M("MULTIPLY_ADD", q.noise(8.5, 3), .30, q.noise(1.5, 4)), .690, .790); mo = q.mixv(q.R(q.noise(75, 2), .35, .65), (.0090, .0145, .0036), (.0360, .0480, .0100)); mo = q.V("SCALE", mo, k=q.M("MULTIPLY_ADD", q.noise(2.6, 3), 1.2, .40))
    h = q.M("MULTIPLY", f, q.M("ADD", q.M("MULTIPLY_ADD", q.noise(130, 3), .010, q.M("MULTIPLY", q.noise(17, 3), .022)), q.M("MULTIPLY", q.noise(48, 2), .012))); n = q.V("MULTIPLY", q.V("SUBTRACT", q.V("SCALE", q.pic("forrest_ground_03_nor_gl_2k.jpg", 1.35, 0, True), k=2.0), (1.0, 1.0, 1.0)), (1.0, 1.0, 0.0)); n = q.V("SCALE", n, k=q.M("SUBTRACT", 1.0, f)); return q.V("SCALE", q.mixv(f, c, mo), k=q.R(q.N("ShaderNodeCameraData").outputs["View Distance"], 7.0, 32.0, 1.0, .40)), h, n, f
def finish(q, col_, rough, h, n):
    s_ = q.V("NORMALIZE", q.V("ADD", q.g.outputs["Normal"], n)); bu = q.N("ShaderNodeBump"); bu.inputs["Strength"].default_value = 1.0; bu.inputs["Distance"].default_value = 1.0; q.L(h, bu.inputs["Height"]); q.L(s_, bu.inputs["Normal"]); q.L(bu.outputs[0], q.b.inputs["Normal"]); q.L(col_, q.b.inputs["Base Color"]); q.put(q.b.inputs["Roughness"], rough)
def floor30(nm):
    m = mat(nm, (.03, .022, .015), .7); q = NT(m); c, h, n, f = floor_nodes(q); w = q.R(q.noise(1.1, 3), .42, .62); h = q.M("MULTIPLY_ADD", q.noise(60, 3), .0022, h); finish(q, c, q.M("MULTIPLY_ADD", f, .25, q.mix(w, .62, .42)), h, n); q.put(q.b.inputs["Specular IOR Level"], q.mix(f, q.mix(w, .07, .18), .02)); return m
def ground30(nm, road):
    """wet mud (trail) or wet gravel (road): damp hollows, standing water where the attribute wet.x (depth, metres) is above zero, forest floor beyond the edge"""
    m = mat(nm, (.03, .022, .017), .5); q = NT(m); M, V, R, noise = q.M, q.V, q.R, q.noise; l, s, e = q.attr("sl"); d, gr, _ = q.attr("wet"); cF, hF, nF, moss = floor_nodes(q)
    mud, hm = V("MULTIPLY", q.pic("brown_mud_02_diff_2k.jpg", 1.7, .4), (.330, .308, .322)), M("MULTIPLY_ADD", q.pic("brown_mud_02_disp_2k.jpg", 1.7, .4, True), .020, -.0130)
    if road:
        st, hs = V("MULTIPLY", q.pic("brown_mud_rocks_01_diff_2k.jpg", 1.7, .3), (.430, .435, .520)), M("MULTIPLY_ADD", q.pic("brown_mud_rocks_01_disp_2k.jpg", 1.7, .3, True), .030, -.014); s2, h2 = V("MULTIPLY", q.pic("stony_dirt_path_diff_2k.jpg", 1.55, .3), (.330, .400, .540)), M("MULTIPLY_ADD", q.pic("stony_dirt_path_disp_2k.jpg", 1.55, .3, True), .022, -.011); k2 = R(noise(.8, 5), .46, .56); st, hs = q.mixv(k2, st, s2), q.mix(k2, hs, h2); k = M("ADD", M("MULTIPLY", gr, .85), R(noise(.62, 4), .52, .66), clamp=True); c, h = q.mixv(k, st, mud), q.mix(k, hs, hm)
    else:
        li, hl = V("MULTIPLY", q.pic("mud_forest_diff_2k.jpg", 2.35, 1.1), (.53, .75, 1.44)), M("MULTIPLY_ADD", q.pic("mud_forest_disp_2k.jpg", 2.35, 1.1, True), .018, -.0105); gr2, h2 = V("MULTIPLY", q.pic("forest_ground_06_diff_2k.jpg", 1.9, 2.0), (.240, .298, .420)), M("MULTIPLY_ADD", q.pic("forest_ground_06_disp_2k.jpg", 1.9, 2.0, True), .024, -.0082); k2 = R(noise(.95, 5), .44, .56); mud, hm = q.mixv(k2, mud, gr2), q.mix(k2, hm, h2); k = R(M("MULTIPLY_ADD", noise(2.1, 5), .62, e), -.06, .12); c, h = q.mixv(k, mud, li), q.mix(k, hm, hl)
    c = V("SCALE", c, k=M("MULTIPLY_ADD", noise(.85, 4), .9, .55)); c = q.mixv(R(noise(.37, 3), .40, .62), c, V("MULTIPLY", c, (1.10, .97, .84))); f2 = R(M("MULTIPLY_ADD", noise(3.3, 5), 1.1, M("SUBTRACT", e, .55)), -.03, .07); inn = M("SUBTRACT", 1.0, f2)
    water = R(M("MULTIPLY_ADD", M("SUBTRACT", noise(34, 4), .5), .0050, d), -.0003, .0014); damp = R(d, -.017, -.001); pat = R(noise(1.25, 4), .43, .60); W = M("MULTIPLY", M("MAXIMUM", M("MAXIMUM", damp, M("MULTIPLY", gr, .80)), M("MULTIPLY", pat, .78)), M("MULTIPLY_ADD", f2, -.70, 1.0))
    if not road: W = M("MULTIPLY", W, M("MULTIPLY_ADD", M("MULTIPLY", R(s, 147.5, 150.5), M("SUBTRACT", 1.0, R(s, 168.0, 172.0))), M("MULTIPLY_ADD", damp, .62, -.80), 1.0))
    c = q.mixv(f2, c, cF); c = V("SCALE", c, k=q.mix(W, 1.0, .56)); ro = M("ADD", q.mix(W, .56, .23), M("MULTIPLY", M("SUBTRACT", noise(48, 3), .5), .26)); ro = q.mix(f2, ro, .55)
    if not road: h = M("ADD", h, M("MULTIPLY", M("MULTIPLY", gr, inn), M("MULTIPLY", M("SINE", M("MULTIPLY_ADD", s, 190.0, M("MULTIPLY", noise(5.0, 2), 7.0))), .0012)))          # print of the tyre knobs
    h = q.mix(f2, h, hF); h = M("ADD", h, M("MULTIPLY", M("ADD", M("MULTIPLY_ADD", noise(62, 4), .0034, -.0017), M("MULTIPLY", noise(210, 2), .0008)), M("MULTIPLY_ADD", f2, -.5, 1.0)))
    deep = M("SUBTRACT", 1.0, M("EXPONENT", M("DIVIDE", M("MAXIMUM", d, 0.0), -.0075))); cw = q.mixv(deep, V("SCALE", c, k=.92), V("SCALE", (.0150, .0118, .0082), k=M("MULTIPLY_ADD", noise(1.7, 3), .7, .65))); c = q.mixv(water, c, cw); ro = q.mix(water, ro, .022)
    h = q.mix(water, h, M("MULTIPLY", noise(7.5, 2), .0011)); n = V("SCALE", nF, k=M("MULTIPLY", f2, M("SUBTRACT", 1.0, water))); finish(q, c, ro, h, n); q.put(q.b.inputs["Specular IOR Level"], q.mix(water, q.mix(f2, q.mix(W, .16, .42), q.mix(moss, .10, .02)), .27)); return m
lo, hi = anchors.min(0) - 42, anchors.max(0) + 42
gx, gy = np.arange(lo[0], hi[0], .3), np.arange(lo[1], hi[1], .3); GX, GY = np.meshgrid(gx, gy, indexing="ij")
GP = np.stack([GX.ravel(), GY.ravel()], 1); gz, gd = ground(GP)
def halfw(s):
    """half width of the trail: a narrow rutted track, wider at the puddle and the jump, a forest road at the end"""
    return .60 + .50 * C.smooth((s - C.S_PUD0 + 3) / 3) * (1 - C.smooth((s - C.S_PUD1) / 3)) + (.95 if A.open else 1.30) * C.smooth((s - C.S_LIP + 6) / 3) * (1 - C.smooth((s - C.S_LIP - (16 if A.open else 9)) / (6 if A.open else 3))) + 1.35 * C.smooth((s - C.S_P + 7) / 8) + 3.2 * C.smooth((s - C.S_TAIL + 16) / 8)
def pnoise0(p, k, seed=3):
    r = np.random.default_rng(seed); out = np.zeros(len(p))
    for _ in range(9): w_ = r.normal(0, 1, p.shape[1]); w_ *= k * r.uniform(.5, 1.8) / np.linalg.norm(w_); out += np.sin(p @ w_ + r.uniform(0, 6.28))
    return out / 2.1
def trail_s(P): return s_all[((P[:, None, :2] - line[None, :, :2]) ** 2).sum(-1).argmin(1)]
def trail_only(P): return np.sqrt((((P[:, None, :2] - line[None, :, :2]) ** 2).sum(-1)).min(1))
near = np.where(gd < 4)[0]; td = np.full(len(GP), 99.); td[near] = np.concatenate([trail_only(GP[near][k:k + 30000]) for k in range(0, len(near), 30000)]); sn = np.zeros(len(GP)); sn[near] = np.concatenate([trail_s(GP[near][k:k + 30000]) for k in range(0, len(near), 30000)]); hw = halfw(sn); gz += -.30 * (1 - C.smooth((td - hw + .12) / .34)) + .12 * C.smooth((td - hw) / .6) * (1 - C.smooth((td - 2.6) / 3.0))
nx, ny = len(gx), len(gy); idx = np.arange(nx * ny).reshape(nx, ny)
add("Forest floor", np.c_[GP, gz], np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4), nmat("floor", [(.012, .010, .008), (.026, .019, .013), (.038, .028, .018), (.024, .032, .011)] if A.open else [(.015, .012, .009), (.040, .026, .015), (.058, .036, .019), (.040, .044, .014)], .9 if A.open else .55, .85, 9., (.25, 1.5), bump=.03 if A.open else 0), True)
# trail ribbon with berms, the jump and a puddle dip
ss = np.arange(2, C.S[-1] - 1, .12); ll = np.linspace(-1, 1, 25); wid = halfw(ss); rag = lambda k: 1 + (.13 * np.sin(ss * 1.9 + k) * np.sin(ss * .83 + 2 * k) + .08 * np.sin(ss * 5.3 + 3 * k)) * (1 - C.smooth((ss - C.S_LIP + 8) / 3) * (1 - C.smooth((ss - C.S_LIP - 10) / 3)))
SS, LL = np.meshgrid(ss, ll, indexing="ij"); LW = LL * np.where(LL > 0, (wid * rag(0.))[:, None], (wid * rag(4.))[:, None])
P = C.at(SS.ravel(), LW.ravel()); s1, l1 = SS.ravel(), LW.ravel()
pud = C.smooth((s1 - C.S_PUD0) / 1.2) * (1 - C.smooth((s1 - C.S_PUD1 + 1.2) / 1.2))
P[:, 2] += np.where(s1 > C.S_LIP + .3, C.kick(s1), 0) * (1 - C.smooth((np.abs(l1) - .55) / 1.05)) + C.bank(s1, l1) - .10 * pud * (1 - (LL.ravel()) ** 4) + .02 * np.sin(s1 * 5 + l1 * 7) * np.sin(s1 * 2.3) - .022 * np.exp(-((l1 - .10 * np.sin(s1 * .7)) / .09) ** 2) + .07 * (np.abs(LL.ravel()) ** 2.2 - .55) * (1 - C.smooth((s1 - C.S_LIP + C.KICK_L + 1) / 1) * (1 - C.smooth((s1 - C.S_LIP - 9) / 2)))
i2 = np.arange(len(ss) * 25).reshape(len(ss), 25)
TR_ = add("Trail", P, np.stack([i2[:-1, :-1], i2[:-1, 1:], i2[1:, 1:], i2[1:, :-1]], -1).reshape(-1, 4), nmat("dirt", [(.016, .012, .010), (.030, .022, .017), (.050, .036, .026)], 2.2, .78, 19., (.30, 1.5), rough2=.34, bump=.030), True)
TR_.data.materials.append(nmat("road", [(.020, .016, .013), (.036, .028, .022), (.056, .043, .033)], 2.4, .84, 21., (.30, 1.5), rough2=.40, bump=.028)); TR_.data.polygons.foreach_set("material_index", (np.repeat((ss[:-1] + ss[1:]) / 2, 24) > C.S_P - 5).astype(np.int32))
# ------------------------------------------------------------------ the trail of scanned mud: wheel grooves, wet places, an edge that breaks up into needles and leaves
_TZ = P[:, 2].reshape(len(ss), 25).copy(); _WR, _WL = wid * rag(0.), wid * rag(4.)
def trail_z(s, l):
    """height of the trail's surface"""
    s, l = np.asarray(s, float), np.asarray(l, float); fi = np.clip((s - ss[0]) / .12, 0, len(ss) - 1.001); i = fi.astype(int); u = fi - i; w_ = np.where(l > 0, np.interp(s, ss, _WR), np.interp(s, ss, _WL)); fj = np.clip((l / w_ + 1) * 12, 0, 23.999); j = fj.astype(int); v = fj - j
    return (_TZ[i, j] * (1 - v) + _TZ[i, j + 1] * v) * (1 - u) + (_TZ[i + 1, j] * (1 - v) + _TZ[i + 1, j + 1] * v) * u
def sl_(o, a): q = o.data.attributes.new("sl", "FLOAT_VECTOR", "POINT"); q.data.foreach_set("vector", np.asarray(a, np.float32).ravel()); return o
def trail_mat(nm, one, two, wetness=1.0, groove=1.0):
    m = mat(nm, (.03, .022, .017), .6); nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes["Principled BSDF"]; g = N("ShaderNodeNewGeometry").outputs["Position"]; at = N("ShaderNodeAttribute"); at.attribute_name = "sl"; sp = N("ShaderNodeSeparateXYZ"); L(at.outputs["Vector"], sp.inputs[0]); lx, sx, ex = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    def put(sock, v): L(v, sock) if hasattr(v, "links") else setattr(sock, "default_value", v)
    def M(op, a, b_=None, c_=None, clamp=False):
        n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp; put(n.inputs[0], a)
        if b_ is not None: put(n.inputs[1], b_)
        if c_ is not None: put(n.inputs[2], c_)
        return n.outputs[0]
    def V(op, a, b_=None, k=None):
        n = N("ShaderNodeVectorMath"); n.operation = op; put(n.inputs[0], a)
        if b_ is not None: put(n.inputs[1], b_)
        if k is not None: put(n.inputs["Scale"], k)
        return n.outputs["Value"] if op == "LENGTH" else n.outputs[0]
    def mixv(f, a, b_): n = N("ShaderNodeMix"); n.data_type = "VECTOR"; put(n.inputs["Factor"], f); put(n.inputs[4], a); put(n.inputs[5], b_); return n.outputs[1]
    def mix(f, a, b_): return M("MULTIPLY_ADD", f, M("SUBTRACT", b_, a), a)
    def noise(s, d): z = N("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = s; z.inputs["Detail"].default_value = d; z.inputs["Roughness"].default_value = .62; L(g, z.inputs["Vector"]); return z.outputs[0]
    def pic(f, tile, turn, data=False): mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3; mp.inputs["Rotation"].default_value = (0, 0, turn); L(g, mp.inputs["Vector"]); t = N("ShaderNodeTexImage"); t.image = ph_img(PH + "tex/" + f, data); L(mp.outputs[0], t.inputs["Vector"]); return t.outputs["Color"]
    def scan(q, turn): f, tile, tint, top, deep = q; return V("MINIMUM", V("MULTIPLY", pic(f + "_diff_2k.jpg", tile, turn), tint), top), M("MULTIPLY", pic(f + "_disp_2k.jpg", tile, turn, True), deep)
    (cA, hA), (cB, hB) = scan(one, .3), scan(two, 1.1)
    # the same forest floor as beside the trail, at the same place, so that no seam shows
    x = V("MULTIPLY", pic("forest_leaves_04_diff_2k.jpg", 1.7, 0), (.135, .175, .235)); y_ = V("MULTIPLY", pic("forrest_ground_01_diff_2k.jpg", 2.3, .65), (.070, .125, .080)); r = N("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .50; r.inputs["From Max"].default_value = .60; L(noise(.35, 5), r.inputs["Value"]); xf = mixv(r.outputs[0], x, y_); cF = V("SCALE", xf, k=M("MULTIPLY_ADD", noise(.9, 4), 1.3, .35)); hF = M("MULTIPLY", V("LENGTH", xf), .36)
    f1 = M("DIVIDE", M("ADD", ex, M("MULTIPLY_ADD", noise(2.1, 5), .9, -.45 + .30)), .16, clamp=True); f2 = M("DIVIDE", M("ADD", ex, M("MULTIPLY_ADD", noise(3.3, 5), 1.3, -.65 - .02)), .07, clamp=True); inn = M("SUBTRACT", 1.0, f2)
    G = 0.0
    for a0, a1, w1, p1, a2, w2, p2, wd in ((0, .11, .71, 0, .05, 1.83, 1.0, .034), (-.17, .07, .53, 2.0, .04, 2.3, 0, .030), (.24, .06, .41, .5, .03, 1.47, 2.0, .028)):          # two bikes, four wheels: narrow winding grooves
        c_ = M("ADD", M("MULTIPLY_ADD", M("SINE", M("MULTIPLY_ADD", sx, w1, p1)), a1, a0), M("MULTIPLY", M("SINE", M("MULTIPLY_ADD", sx, w2, p2)), a2)); d_ = M("DIVIDE", M("SUBTRACT", lx, c_), wd); e_ = M("EXPONENT", M("MULTIPLY", M("MULTIPLY", d_, d_), -1.0)); G = e_ if isinstance(G, float) else M("MAXIMUM", G, e_)
    r = N("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .42; r.inputs["From Max"].default_value = .56; r.inputs["To Min"].default_value = .25; L(noise(.55, 2), r.inputs["Value"]); G = M("MULTIPLY", M("MULTIPLY", G, r.outputs[0]), M("MULTIPLY", inn, groove))
    r = N("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .45; r.inputs["From Max"].default_value = .57; L(noise(1.7, 3), r.inputs["Value"]); W = M("MULTIPLY", M("MULTIPLY_ADD", G, .8, r.outputs[0], clamp=True), M("MULTIPLY", M("MULTIPLY_ADD", f2, -.75, 1.0), wetness))
    sz = N("ShaderNodeSeparateXYZ"); L(g, sz.inputs[0]); zw_ = float(C.at(C.S_PUD1)[2] - .012); wb = M("MULTIPLY", M("SUBTRACT", 1.0, M("DIVIDE", M("SUBTRACT", M("MULTIPLY_ADD", noise(6., 4), -.022, sz.outputs[2]), zw_ - .004), .026, clamp=True)), M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", sx, 112.0)), 7.0)); W = M("MINIMUM", M("MULTIPLY_ADD", wb, 1.25, W), 1.35)
    c = mixv(f2, mixv(f1, cA, cB), cF); c = V("SCALE", c, k=M("MULTIPLY", M("MULTIPLY_ADD", W, -.38, 1.0), M("MULTIPLY_ADD", G, -.30, 1.0))); L(c, b.inputs["Base Color"]); L(M("MULTIPLY_ADD", W, -.34, .78), b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = .36
    h = M("ADD", mix(f2, mix(f1, hA, hB), hF), M("MULTIPLY", inn, M("MULTIPLY_ADD", noise(9, 4), .012, M("MULTIPLY", G, -.016)))); bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = .9 if not A.nat else .62; bu.inputs["Distance"].default_value = 1.0; L(h, bu.inputs["Height"]); L(bu.outputs[0], b.inputs["Normal"]); return m
if SCAN:
    MUD = trail_mat("trailmud", ("forest_ground_06", 2.1, (.30, .335, .45), (.115, .085, .062), .020), ("mud_forest", 2.35, (.72, .92, 1.75), (.105, .070, .044), .028)); ROAD = trail_mat("roadmud", ("stony_dirt_path", 2.17, (.50, .52, .66), (.105, .085, .066), .022), ("mud_forest", 2.35, (.80, 1.0, 1.9), (.105, .072, .046), .028), .8, .55)
    TR_.data.materials[0] = MUD; TR_.data.materials[1] = ROAD; _hwe = np.where(l1 > 0, _WR.repeat(25), _WL.repeat(25)); sl_(TR_, np.c_[l1, s1, np.abs(l1) - _hwe])
    _xo = np.array([0, .06, .13, .21, .30, .40, .50]); _n = len(_xo); _i = np.arange(len(ss) * _n).reshape(len(ss), _n)
    for _sg, _w in ((1, _WR), (-1, _WL)):
        _S = ss.repeat(_n); _X = np.tile(_xo, len(ss)); _Lr = _sg * (_w.repeat(_n) + _X); _Q = C.at(_S, _Lr); _pz = _TZ[:, 24 if _sg > 0 else 0].repeat(_n); _g = np.concatenate([ground(_Q[k:k + 8000, :2])[0] for k in range(0, len(_Q), 8000)]); _t = np.concatenate([trail_only(_Q[k:k + 8000, :2]) for k in range(0, len(_Q), 8000)]); _h = np.concatenate([halfw(trail_s(_Q[k:k + 8000, :2])) for k in range(0, len(_Q), 8000)])
        _g = _g + .12 * C.smooth((_t - _h) / .6) * (1 - C.smooth((_t - 2.6) / 3.0)); _u = C.smooth(_X / .24); _Q[:, 2] = _pz * (1 - _u) + (_g + .014) * _u - .07 * (_X > .45)
        _f = np.stack([_i[:-1, :-1], _i[:-1, 1:], _i[1:, 1:], _i[1:, :-1]], -1).reshape(-1, 4); _o = add("Trail edge %d" % _sg, _Q, _f if _sg > 0 else _f[:, ::-1], MUD, True); _o.data.materials.append(ROAD); _o.data.polygons.foreach_set("material_index", (np.repeat((ss[:-1] + ss[1:]) / 2, _n - 1) > C.S_P - 5).astype(np.int32)); sl_(_o, np.c_[_Lr, _S, _X])
if SCAN:
    pass
# ------------------------------------------------------------------ the big puddle: ground that dips below the water line in an uneven outline, water with simulated waves (waves.py), muddy where the wheels stirred it, clear at its rim
PZW = float(C.at(C.S_PUD1)[2] - .012); PSM = (C.S_PUD0 + C.S_PUD1) / 2
def pud_d(s, l):
    """how far a place is from the shore, in half widths of the puddle: below 0 is under water"""
    s, l = np.asarray(s, float), np.asarray(l, float); q = np.c_[s * .55, l * 1.0]; return (np.abs((s - PSM) / 4.15) ** 3 + np.abs((l - .05 * np.sin(s * 1.1)) / .97) ** 3) ** (1 / 3) - 1 + .085 * pnoise0(q, 3.2, 21) + .035 * pnoise0(q, 9.0, 22)
def trail_half(s, l): return np.where(np.asarray(l) > 0, np.interp(s, ss, _WR), np.interp(s, ss, _WL))
_trail_z0 = trail_z
def trail_z(s, l):
    s, l = np.asarray(s, float), np.asarray(l, float); z = _trail_z0(s, l); m = (s > 104) & (s < 120.08)
    if not m.any(): return z
    a, b = s[m], l[m]; d = pud_d(a, b); q = np.c_[a, b]; B = C.smooth((a - 104.1) / 2.2) * (1 - C.smooth((a - 117.6) / 2.4)) * (1 - C.smooth((np.abs(b) / trail_half(a, b) - .82) / .18))
    T = PZW + np.where(d < 0, -.115 * C.smooth(np.clip(-d / .42, 0, 1)) - .012 * np.clip(-d / .1, 0, 1), .034 * C.smooth(np.clip(d / .30, 0, 1)) + .010 * np.clip(d / .1, 0, 1)) + .0045 * pnoise0(q, 14., 23) + .0025 * pnoise0(q, 31., 24); z = z.copy(); z[m] = z[m] * (1 - B) + T * B; return z
_fs = 104 + .03 * np.arange(537); _fl = np.linspace(-1, 1, 73); _FS, _FL = np.meshgrid(_fs, _fl, indexing="ij"); _fl_ = (_FL * trail_half(_FS.ravel(), _FL.ravel()).reshape(_FS.shape)).ravel(); _fs_ = _FS.ravel(); _Q = C.at(_fs_, _fl_); _Q[:, 2] = trail_z(_fs_, _fl_); _i = np.arange(537 * 73).reshape(537, 73)
PATCH_ = add("Trail pud", _Q, np.stack([_i[:-1, :-1], _i[:-1, 1:], _i[1:, 1:], _i[1:, :-1]], -1).reshape(-1, 4), MUD, True); sl_(PATCH_, np.c_[_fl_, _fs_, np.abs(_fl_) - trail_half(_fs_, _fl_)])
import bmesh as _bm; _b = _bm.new(); _b.from_mesh(TR_.data); _b.faces.ensure_lookup_table(); _bm.ops.delete(_b, geom=[f for f in _b.faces if 850 * 24 <= f.index < 984 * 24], context="FACES_ONLY"); _b.to_mesh(TR_.data); _b.free()          # the coarse trail makes room for the fine patch
WS, WLA = 107.2 + .025 * np.arange(385), -1.25 + .025 * np.arange(101); _GS, _GL = np.meshgrid(WS, WLA, indexing="ij"); _ws, _wl = _GS.ravel(), _GL.ravel(); W0 = C.at(_ws, _wl); _gz = trail_z(_ws, _wl); WDEP = PZW - _gz; _wd = pud_d(_ws, _wl).reshape(385, 101) < .24; W0[:, 2] = PZW
_i = np.arange(385 * 101).reshape(385, 101); _k = _wd[:-1, :-1] & _wd[:-1, 1:] & _wd[1:, 1:] & _wd[1:, :-1]; _f = np.stack([_i[:-1, :-1], _i[:-1, 1:], _i[1:, 1:], _i[1:, :-1]], -1)[_k]
if not os.path.exists("/root/collie/cache/pud_ground.npy"): np.save("/root/collie/cache/pud_ground.npy", _gz.reshape(385, 101) - PZW)
def pud_mat():
    m = mat("water", (.05, .04, .03), .03); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; out = N("ShaderNodeOutputMaterial"); at = N("ShaderNodeAttribute"); at.attribute_name = "sl"; sp = N("ShaderNodeSeparateXYZ"); L(at.outputs["Vector"], sp.inputs[0]); lx, sx, dep = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    def M(op, a, b_=None, c_=None, clamp=False):
        n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for k, v in enumerate((a, b_, c_)):
            if v is None: continue
            if hasattr(v, "links"): L(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n.outputs[0]
    def noise(sc_, dt, vec, dim="3D"): z = N("ShaderNodeTexNoise"); z.noise_dimensions = dim; z.inputs["Scale"].default_value = sc_; z.inputs["Detail"].default_value = dt; L(vec, z.inputs["Vector"]); return z
    line_ = lambda c_, w_: M("EXPONENT", M("MULTIPLY", M("POWER", M("DIVIDE", M("SUBTRACT", M("MULTIPLY_ADD", noise(2.4, 3, at.outputs["Vector"]).outputs[0], .5, lx), c_ + .25), w_), 2.0), -1.0))
    stir = M("MULTIPLY", M("MAXIMUM", line_(-.50, .20), line_(.32, .22)), M("MULTIPLY_ADD", noise(5.5, 5, at.outputs["Vector"]).outputs[0], 1.9, -.40, True), clamp=True); g = N("ShaderNodeNewGeometry").outputs["Position"]
    c = N("ShaderNodeMix"); c.data_type = "RGBA"; L(stir, c.inputs["Factor"]); c.inputs[6].default_value = (.0150, .0118, .0082, 1); c.inputs[7].default_value = (.0420, .0325, .0225, 1); h = None
    for sc_, dt, hz, am in ((9.0, 2.0, 3.2, .0060), (24.0, 2.0, 6.0, .0030), (58.0, 1.0, 10.0, .0008)):          # small ripples below the size of the simulated ones
        z = noise(sc_, dt, g, "4D"); WAVES.append((z, hz / sc_)); q = N("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = am; q.inputs[2].default_value = 0; L(z.outputs[0], q.inputs[0])
        if h is not None: L(h, q.inputs[2])
        h = q.outputs[0]
    bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = 1.0; bu.inputs["Distance"].default_value = 1.0; L(h, bu.inputs["Height"]); nrm = bu.outputs[0]
    v = N("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 210; L(at.outputs["Vector"], v.inputs["Vector"]); sv = N("ShaderNodeSeparateColor"); L(v.outputs["Color"], sv.inputs[0]); foam = M("MULTIPLY", M("LESS_THAN", v.outputs["Distance"], M("MULTIPLY_ADD", sv.outputs[1], .26, .06)), M("GREATER_THAN", M("ADD", M("MULTIPLY", stir, .55), M("MULTIPLY", noise(3.1, 4, at.outputs["Vector"]).outputs[0], .75)), M("MULTIPLY_ADD", sv.outputs[0], .80, .66)))          # froth: small bubbles where the wheels went
    cf = N("ShaderNodeMix"); cf.data_type = "RGBA"; L(foam, cf.inputs["Factor"]); L(c.outputs[2], cf.inputs[6]); cf.inputs[7].default_value = (.082, .067, .047, 1)
    di = N("ShaderNodeBsdfDiffuse"); L(cf.outputs[2], di.inputs["Color"]); L(nrm, di.inputs["Normal"]); tr = N("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (.92, .88, .80, 1); op = M("SUBTRACT", 1.0, M("EXPONENT", M("DIVIDE", M("MAXIMUM", dep, 0.0), -.0085))); x1 = N("ShaderNodeMixShader"); L(M("MAXIMUM", op, foam), x1.inputs[0]); L(tr.outputs[0], x1.inputs[1]); L(di.outputs[0], x1.inputs[2])
    gl = N("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .05; L(nrm, gl.inputs["Normal"]); fr = N("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.33; L(nrm, fr.inputs["Normal"]); x2 = N("ShaderNodeMixShader"); L(M("MULTIPLY", fr.outputs[0], M("MULTIPLY_ADD", foam, -.6, 1.0)), x2.inputs[0]); L(x1.outputs[0], x2.inputs[1]); L(gl.outputs[0], x2.inputs[2]); L(x2.outputs[0], out.inputs[0]); return m
WAVES = []; PUD_ = add("Puddle", W0, _f, pud_mat(), True); sl_(PUD_, np.c_[_wl, _ws, WDEP]); PUDW = np.load("/root/collie/cache/pud_waves.npz") if os.path.exists("/root/collie/cache/pud_waves.npz") else None; PUDH = PUDW["h"] if PUDW else None; _soft = np.clip((WDEP + .016) / .030, 0, 1); _nrm = np.zeros(1)
def pud_pose(t):
    """the water's surface at film time t (before the jump film time is world time)"""
    if PUDH is None: return
    x = np.clip((t - float(PUDW["t0"])) * float(PUDW["rate"]), 0, len(PUDH) - 1.001); i = int(x); u = x - i; key = round(x, 3)
    if getattr(pud_pose, "last", None) == key: return
    pud_pose.last = key; q = W0.copy(); q[:, 2] += (PUDH[i].astype(np.float32) * (1 - u) + PUDH[i + 1] * u).ravel() * _soft * .66; PUD_.data.vertices.foreach_set("co", q.astype(np.float32).ravel()); PUD_.data.update()

# ------------------------------------------------------------------ the fine trail (trail30.py, flood30.py): hollows, ruts, rain water standing in them
MUD30, ROAD30, FLOOR30 = ground30("mud30", False), ground30("road30", True), floor30("floor30"); _Z30 = np.load("/root/collie/lib/trail30.npz"); LIFT = float(_Z30["LIFT"]); PZW += LIFT; W0[:, 2] += LIFT; PUD_.data.vertices.foreach_set("co", W0.astype(np.float32).ravel())
for _n in ("Trail", "Trail edge 1", "Trail edge -1", "Trail pud"):
    _o = bpy.data.objects.get(_n)
    if _o: bpy.data.objects.remove(_o)
T30 = {}
for _k in "AB":
    _q = T30[_k] = {a: _Z30[a + _k] for a in ("S", "U", "WR", "WL", "Z", "G", "E", "D")}; _ns, _nc = _q["Z"].shape; _U = _q["U"]; _L = _U[None] * (np.where(_U[None] > 0, _q["WR"][:, None], _q["WL"][:, None]) + .5); _S = np.repeat(_q["S"][:, None], _nc, 1); _P = C.at(_S.ravel().astype(float), _L.ravel().astype(float)); _q["T"] = np.maximum(_q["Z"], _q["Z"] + _q["D"]); _P[:, 2] = _q["T"].ravel(); _i = np.arange(_ns * _nc).reshape(_ns, _nc)
    _o = add("Trail30" + _k, _P, np.stack([_i[:-1, :-1], _i[:-1, 1:], _i[1:, 1:], _i[1:, :-1]], -1).reshape(-1, 4), MUD30 if _k == "A" else ROAD30, True); sl_(_o, np.c_[_L.ravel(), _S.ravel(), _q["E"].ravel()]); _w = _o.data.attributes.new("wet", "FLOAT_VECTOR", "POINT"); _w.data.foreach_set("vector", np.c_[_q["D"].ravel(), _q["G"].ravel(), 0 * _q["G"].ravel()].astype(np.float32).ravel())
def trail_z(s, l, what="T"):
    """height of the finished surface (T: with the water, Z: the ground under it, D: depth of the water)"""
    s, l = np.broadcast_arrays(np.asarray(s, float), np.asarray(l, float)); out = np.empty(s.shape)
    for k, m in (("A", s < 250.0), ("B", s >= 250.0)):
        if not m.any(): continue
        q = T30[k]; a, b = s[m], l[m]; w = np.where(b > 0, np.interp(a, q["S"], q["WR"]), np.interp(a, q["S"], q["WL"])) + .5; z = q[what]; n0, n1 = z.shape; fi = np.clip((a - float(q["S"][0])) / float(q["S"][1] - q["S"][0]), 0, n0 - 1.001); fj = np.clip((b / w + 1) / 2 * (n1 - 1), 0, n1 - 1.001); i, j = fi.astype(int), fj.astype(int); u, v = fi - i, fj - j; out[m] = (z[i, j] * (1 - v) + z[i, j + 1] * v) * (1 - u) + (z[i + 1, j] * (1 - v) + z[i + 1, j + 1] * v) * u
    return out
_F = np.load("/root/collie/lib/floor30.npz"); _fx, _fy, _fg = float(_F["x0"]), float(_F["y0"]), float(_F["g"]); FZ = np.full(tuple(_F["n"]), np.nan, np.float32); FZ[_F["i"], _F["j"]] = _F["z"]; _id = np.full(FZ.shape, -1, np.int32); _id[_F["i"], _F["j"]] = np.arange(len(_F["i"])); _e = np.full(FZ.shape, 9., np.float32); _e[_F["i"], _F["j"]] = _F["e"]
_ok = (_id[:-1, :-1] >= 0) & (_id[1:, :-1] >= 0) & (_id[1:, 1:] >= 0) & (_id[:-1, 1:] >= 0) & (_e[:-1, :-1] > .10); add("Floor30", np.c_[_fx + _F["i"] * _fg, _fy + _F["j"] * _fg, _F["z"]], np.stack([_id[:-1, :-1], _id[1:, :-1], _id[1:, 1:], _id[:-1, 1:]], -1)[_ok], FLOOR30, True); bpy.data.objects["Forest floor"].data.materials[0] = FLOOR30
_ground0 = ground
def ground(P):          # from here on: the fine floor where there is one
    z, d = _ground0(P); fi, fj = (P[:, 0] - _fx) / _fg, (P[:, 1] - _fy) / _fg; i, j = np.floor(fi).astype(int), np.floor(fj).astype(int); m = (i >= 0) & (j >= 0) & (i < FZ.shape[0] - 1) & (j < FZ.shape[1] - 1); i, j = np.where(m, i, 0), np.where(m, j, 0); u, v = fi - i, fj - j; f = (FZ[i, j] * (1 - v) + FZ[i, j + 1] * v) * (1 - u) + (FZ[i + 1, j] * (1 - v) + FZ[i + 1, j + 1] * v) * u; m &= np.isfinite(f); return np.where(m, np.where(m, f, 0), z), d
# ------------------------------------------------------------------ fallen leaves (scans, leaf30.py): many at the edges, some in the ruts, some floating
with bpy.data.libraries.load("/root/collie/lib/leaf30.blend", link=False) as (_s, _d): _d.meshes = [n for n in _s.meshes if n.startswith("leaf30_")]
LEAF = {}
for _m in _d.meshes: LEAF.setdefault(_m.name.split("_")[1], []).append(_m)
def leaves30(tag, P, gx, gy, kinds, seed, lo_, hi_):
    """scanned leaves lying on a sloping place: P places, gx gy slope there"""
    r = np.random.default_rng(seed); ks = [(st, me) for st in kinds for me in LEAF[st]]; w = np.concatenate([[kinds[st] / len(LEAF[st])] * len(LEAF[st]) for st in kinds]); k = r.choice(len(ks), len(P), p=w / w.sum()); yw = r.uniform(0, 6.283, len(P)); sc_ = r.uniform(lo_, hi_, len(P)); tl = np.stack([-gx, -gy], 1) + r.normal(0, .07, (len(P), 2))
    for j in np.unique(k): m = k == j; inst("%s leaf %d" % (tag, j), ks[j][1], None, P[m], yw[m], sc_[m], tl[m])
KIND = {"021": .30, "027": .10, "028": .20, "011": .36, "030": .04}; _r = np.random.default_rng(3177); _n = 9000; _a = np.concatenate([_r.uniform(2.5, C.S_TAIL + 14, _n), _r.uniform(244, C.S_TAIL + 16, 2600)]); _n = len(_a); _u = np.where(_r.random(_n) < .62, 1.06 - np.abs(_r.normal(0, .30, _n)), _r.random(_n)) * _r.choice([-1, 1], _n); _wd = np.where(_a < 250, np.where(_u > 0, np.interp(_a, T30["A"]["S"], T30["A"]["WR"]), np.interp(_a, T30["A"]["S"], T30["A"]["WL"])), np.where(_u > 0, np.interp(_a, T30["B"]["S"], T30["B"]["WR"]), np.interp(_a, T30["B"]["S"], T30["B"]["WL"]))); _l = _u * _wd
_ok = ~((_a > C.S_LIP - C.KICK_L - .2) & (_a < C.S_LIP + .1) & (np.abs(_l) < 1.0)) & ~((_a > 105.5) & (_a < 118.5) & (pud_d(_a, _l) < .10) & (_r.random(_n) < .55)) & (_r.random(_n) < .22 + .78 * C.smooth((pnoise0(np.c_[_a, _l], .9, 55) + .25) / .7)); _a, _l = _a[_ok], _l[_ok]; _p = C.at(_a, _l); _z = trail_z(_a, _l); _in = (_a > 105.5) & (_a < 118.5) & (pud_d(_a, _l) < .02); _z = np.where(_in, PZW + .002, _z); _hs, _hl = (trail_z(_a + .04, _l) - trail_z(_a - .04, _l)) / .08, (trail_z(_a, _l + .04) - trail_z(_a, _l - .04)) / .08; _hs, _hl = np.where(_in, 0, _hs).clip(-.6, .6), np.where(_in, 0, _hl).clip(-.6, .6); _h = C.head(_a); _p[:, 2] = _z + .0025
leaves30("Trail", _p, _hs * -np.sin(_h) + _hl * np.cos(_h), _hs * np.cos(_h) + _hl * np.sin(_h), KIND, 41, .45, 1.10); print("fallen leaves on the trail", len(_p), flush=True)
_n = 15000; _a = _r.uniform(2.5, C.S_TAIL + 10, _n); _wd = halfw(_a); _l = (_wd + .10 + 3.2 * _r.random(_n) ** 1.5) * _r.choice([-1, 1], _n); _p = C.at(_a, _l); _q = np.concatenate([_p[:, :2], C.dog[(C.s_d > C.S_A) & (C.s_d < C.S_P)][:, :2][_r.integers(0, int(((C.s_d > C.S_A) & (C.s_d < C.S_P)).sum()), 3500)] + _r.normal(0, 1.1, (3500, 2))]); _q = _q[np.concatenate([trail_only(_q[k:k + 4000]) - halfw(trail_s(_q[k:k + 4000])) for k in range(0, len(_q), 4000)]) > .06]; _q = _q[_r.random(len(_q)) < .25 + .75 * C.smooth((pnoise0(_q, .8, 56) + .2) / .7)]; _z = ground(_q)[0]; _gx = (ground(_q + [.05, 0])[0] - ground(_q - [.05, 0])[0]) / .10; _gy = (ground(_q + [0, .05])[0] - ground(_q - [0, .05])[0]) / .10
leaves30("Floor", np.c_[_q, _z + .010], _gx.clip(-.8, .8), _gy.clip(-.8, .8), KIND, 42, .45, 1.15); print("fallen leaves on the forest floor", len(_q), flush=True)
if False:
    # wet leaves, needles and bits of twig on the trail, most of them near its edges
    _r = np.random.default_rng(77); _n = 17000; _a = _r.uniform(2.5, C.S_TAIL - 1, _n); _q = np.where(_r.random(_n) < .66, 1.02 - np.abs(_r.normal(0, .26, _n)), _r.random(_n)) * _r.choice([-1, 1], _n); _l = np.clip(_q, -1, 1) * np.where(_q > 0, np.interp(_a, ss, _WR), np.interp(_a, ss, _WL)); _ok = (np.abs(_a - PSM) > 6) | (trail_z(_a, _l) > PZW + .006); _a, _l = _a[_ok], _l[_ok]; _p = C.at(_a, _l); _p[:, 2] = trail_z(_a, _l)
    _lf = [(np.array([[-1, 0, 0], [-.45, -.42, .05], [.35, -.36, .02], [1.05, .02, .10], [.35, .38, .06], [-.45, .44, .0]]), np.array([[0, 1, 2, 5], [2, 3, 4, 5]])), (np.array([[-1, -.05, 0], [1, -.04, .01], [1, .04, .01], [-1, .05, 0]]), np.array([[0, 1, 2, 3]])), (np.array([[-1, -.25, .06], [0, -.60, .0], [1, -.2, .05], [.9, .3, .0], [0, .62, .07], [-.9, .25, .02]]), np.array([[0, 1, 2, 5], [2, 3, 4, 5]]))]
    for _k, (_sh, _lo, _hi, _pt, _cs) in enumerate(((0, .010, .029, .42, [(.030, .018, .010), (.058, .038, .019), (.088, .060, .029)]), (1, .010, .030, .38, [(.026, .018, .012), (.050, .035, .020), (.068, .050, .028)]), (2, .013, .034, .20, [(.026, .018, .009), (.066, .044, .017), (.088, .070, .025)]))):
        _m = np.where((np.arange(len(_a)) * .6180339 % 1 >= [0, .42, .80][_k]) & (np.arange(len(_a)) * .6180339 % 1 < [.42, .80, 1.0][_k]))[0]; v, f = scatter(_lf[_sh], np.c_[_p[_m, :2], _p[_m, 2] + .004], _r.uniform(0, 6.28, len(_m)), _r.uniform(_lo, _hi, len(_m))); add("Trail leaves%d" % _k, v, f, nmat("wetleaf%d" % _k, _cs, 7., .42, 30.))
# water standing in the rut
wn = np.sin(ss * .9) + .7 * np.sin(ss * 2.3 + 1) + .5 * np.sin(ss * .31 + 2); ww = np.clip(.10 + .10 * wn, 0, .24) * (1 - C.smooth((ss - C.S_P + 9) / 2)) * (1 - C.smooth((ss - C.S_LIP + 6) / 2) * (1 - C.smooth((ss - C.S_LIP - (24 if A.open else 9)) / 2))); ww = ww * (0 if A.open else 1)          # no standing water in the rut from his eyes: a flat strip turns into fur or planks in the video model
wl = np.linspace(-1, 1, 5); W2S, W2L = np.meshgrid(ss, wl, indexing="ij"); cen = .10 * np.sin(ss * .7)
wp = C.at(W2S.ravel(), (W2L * ww[:, None] + cen[:, None]).ravel()); wp[:, 2] += C.kick(W2S.ravel()) + C.bank(W2S.ravel(), (W2L * ww[:, None] + cen[:, None]).ravel()) - .040 - .035 * (ww.repeat(5) < .01); iw = np.arange(len(ss) * 5).reshape(len(ss), 5)
add("Rut water", wp, np.stack([iw[:-1, :-1], iw[:-1, 1:], iw[1:, 1:], iw[1:, :-1]], -1).reshape(-1, 4), mat("rutwater", (.030, .023, .017), .34), True)
def kicker():
    r_ = np.random.default_rng(41); L_ = C.KICK_L; pk, lg_ = [], []; k_ = lambda q: float(C.kick(np.array([min(q, C.S_LIP)]))[0]); n_ = int(L_ / .142)
    def plank(c, w, d, th, hd, sl, rl):
        v, f = box([0, 0, 0], [w, d, th]); v = np.asarray(v, float); R = np.array((Matrix.Rotation(hd, 3, "Z") @ Matrix.Rotation(sl, 3, "X") @ Matrix.Rotation(rl, 3, "Y")).to_3x3()); return v @ R.T + c, f
    for j in range(n_):
        q = C.S_LIP - L_ + (j + .5) * L_ / n_; sl = math.atan((k_(q + .05) - k_(q - .05)) / .10) if q < C.S_LIP - .05 else math.atan((k_(q) - k_(q - .1)) / .10); c = C.at(q, r_.normal(0, .022)); c[2] += k_(q) - .018 + r_.normal(0, .003) + .012; pk.append(plank(c, 1.72 + r_.normal(0, .05), L_ / n_ - .012, r_.uniform(.034, .046), float(C.head(q)) + r_.normal(0, .010), sl, r_.normal(0, .010)))
    for x in (-.60, 0.0, .60):
        q = np.linspace(C.S_LIP - 2.9, C.S_LIP - .04, 9); T_ = np.array([C.at(a, x) + [0, 0, k_(a) - .105] for a in q]); lg_ += [tube(T_[i], T_[i + 1], .060, .060, 10) for i in range(8)]
    ends = []
    def log(p, q, r, cap=(1, 1)):
        p, q = np.asarray(p, float), np.asarray(q, float); d = (q - p) / np.linalg.norm(q - p); lg_.append(tube(p, q, r * r_.uniform(.94, 1.05), r * r_.uniform(.94, 1.05), 14))
        for on, e, sg in ((cap[0], p, -1), (cap[1], q, 1)):
            if on: ends.append(tube(e, e + d * sg * .004, r * .90, r * .88, 14))
    R_ = .073; lay = [("L", .06, 2.35), ("C", .205, (.12, 1.15, 2.15)), ("L", .350, 1.22), ("C", .495, (.12, 1.05)), ("C", .655, (.13,))]
    for kd, z, ar in lay:
        if kd == "L":
            for x in (-.60, .60):
                j_ = r_.normal(0, .02, 4); log(C.at(C.S_LIP - ar, x + j_[0]) + [0, 0, z], C.at(C.S_LIP + .015 + j_[2], x + j_[1]) + [0, 0, z], R_)
        else:
            for q in ar: j_ = r_.normal(0, .025, 4); rr = .088 if z > .6 else R_; log(C.at(C.S_LIP - q, -.80 + j_[0]) + [0, 0, z], C.at(C.S_LIP - q + j_[2] * .4, .80 + j_[1]) + [0, 0, z], rr)
    v, f = join(ends); add("Kicker cut ends", v, f, nmat("cutwood", [(.075, .055, .036), (.150, .115, .078), (.235, .190, .135)], 9., .75, 60.), True)
    v, f = join(pk); add("Kicker planks", v, f, nmat("cedar", [(.034, .027, .021), (.070, .055, .041), (.120, .098, .076)], 2.6, .62, 26., (.30, 1.5), rough2=.30, bump=.012)); v, f = join(lg_); add("Kicker logs", v, f, nmat("deadwood", [(.030, .026, .023), (.060, .053, .047), (.105, .098, .090)], .8, .85, 8.), True)
kicker()

MATS['rutwater'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .10          # muddy, hardly any sky in it
# ------------------------------------------------------------------ forest
dog_xy = C0.dog[:, :2]
def clear(P, r_trail, r_dog):
    a = trail_only(P); d = np.sqrt((((P[:, None, :2] - dog_xy[None, ::3]) ** 2).sum(-1)).min(1)); return (a > r_trail) & (d > r_dog)
cand = rng.uniform(lo[:2] + 3, hi[:2] - 3, (26000, 2)); truck = C.at(C.S_TAIL)[:2]; gap = C.at(163.0)[:2]
ca = np.concatenate([trail_only(cand[k:k + 4000]) for k in range(0, len(cand), 4000)]); cs = np.concatenate([trail_s(cand[k:k + 4000]) for k in range(0, len(cand), 4000)]); ok = np.concatenate([clear(cand[k:k + 4000], 1.35, 1.15) for k in range(0, len(cand), 4000)])
ok &= (ca - halfw(cs) > 2.6) | ((rng.random(len(cand)) < .22) & (ca - halfw(cs) > .75)); sunny = np.linalg.norm(cand - (gap + [-7, 0]), axis=1) < 9; ok &= ~sunny | (rng.random(len(cand)) < .10); ok &= np.linalg.norm(cand - (truck + [0, 6]), axis=1) > 9
cell, keep = {}, []
for p, q in zip(cand[ok], ca[ok]):
    g_ = 2.3 if q < 20 else 3.6; i_, j_ = int(p[0] // 3.6), int(p[1] // 3.6)
    if any((p[0] - o_[0]) ** 2 + (p[1] - o_[1]) ** 2 < g_ ** 2 for a_ in (-1, 0, 1) for b_ in (-1, 0, 1) for o_ in cell.get((i_ + a_, j_ + b_), ())): continue
    cell.setdefault((i_, j_), []).append(p); keep.append(p)
trees = np.array(keep); ent = C.at(C.S_A); trees = np.concatenate([trees, [[ent[0] - 1.55, ent[1] + 5.5], [ent[0] + 1.5, ent[1] + 5.0]]]); tz, _ = ground(trees)
# ------------------------------------------------------------------ trunks with real bark (bark30.py: scans of Poly Haven, CC0) and boughs made of flat sprays of short twigs
_B30 = np.load("/root/collie/lib/bark30.npz"); TK30 = {}
def quadmesh(name, V, F, ms, smooth=True):
    me = bpy.data.meshes.new(name); V, F = np.asarray(V, np.float32), np.asarray(F, np.int32); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32))
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True); [me.materials.append(m_) for m_ in ms]; return me
#          colour, share of moss, share of lichen
BK_ = {"bark_brown_02": ((.62, .60, .66), .10, .5), "bark_brown_01": ((.290, .345, .540), .04, .6), "metasequoia_bark": ((.50, .60, .66), -.02, .3), "chinese_cedar_bark": ((.56, .66, .70), .0, .3), "tree_bark_03": ((.150, .150, .165), .03, .8), "pine_bark": ((.25, .30, .37), .05, .6)}
def bark30(a, d_):
    nm = "bark30_" + a
    if nm in MATS: return MATS[nm]
    tint, ms, lc_ = BK_[a.replace("_ck", "")]; m = mat(nm, (.03, .025, .02), .75); q = NT(m); M, V, R, noise = q.M, q.V, q.R, q.noise; w, h, z = q.attr("bk")
    def two(k, data=False):
        o = []
        for u in "ab": n_ = q.N("ShaderNodeUVMap"); n_.uv_map = "bk" + u; t = q.N("ShaderNodeTexImage"); t.image = ph_img(PH + "tex/%s_%s_2k.jpg" % (a, k), data); q.L(n_.outputs[0], t.inputs["Vector"]); o.append(t.outputs["Color"])
        return q.mixv(w, o[1], o[0])
    oi = q.N("ShaderNodeObjectInfo").outputs["Random"]; c = V("MULTIPLY", two("diff"), tint); g_ = V("LENGTH", c); c = q.mixv(.35, c, q.V("SCALE", (.62, .58, .50), k=g_)); c = V("SCALE", c, k=M("MULTIPLY_ADD", oi, .75, .55)); c = q.mixv(M("FRACT", M("MULTIPLY", oi, 7.7)), c, V("MULTIPLY", c, (1.12, .96, .82)))
    c = V("SCALE", c, k=q.R(h, .0, .75, .30, 1.10)); wet = R(noise(5.5, 4, V("MULTIPLY", q.P, (1.0, 1.0, .06))), .44, .60); c = V("SCALE", c, k=q.mix(wet, 1.10, .58))          # rain runs down in streaks
    li = M("MULTIPLY", M("MULTIPLY", R(noise(17, 4), .60, .68), R(noise(1.4, 3), .46, .62)), lc_); c = q.mixv(li, c, V("SCALE", (.120, .135, .105), k=M("MULTIPLY_ADD", noise(60, 2), .9, .5)))
    no = V("DOT_PRODUCT", q.g.outputs["Normal"], (-.55, .83, .0)); no = no.node.outputs["Value"]; ex = M("EXPONENT", M("DIVIDE", M("MAXIMUM", z, 0.0), -1.1)); mo = M("ADD", M("MULTIPLY_ADD", noise(1.25, 5), .95, M("MULTIPLY", noise(8.0, 4), .40)), M("ADD", M("MULTIPLY", ex, .24), M("MULTIPLY_ADD", no, .07, ms))); mo = R(mo, .78, .92)
    cm = q.mixv(R(noise(95, 3), .34, .66), (.0100, .0150, .0042), (.0460, .0610, .0150)); cm = V("SCALE", cm, k=M("MULTIPLY_ADD", noise(3.1, 3), 1.3, .35)); c = q.mixv(mo, c, cm)
    he = M("MULTIPLY", V("LENGTH", two("disp", True)), d_ * .577 * .55); he = q.mix(mo, he, M("ADD", M("MULTIPLY", noise(150, 3), .012), M("MULTIPLY", noise(38, 3), .016))); finish(q, c, q.mix(mo, q.mix(wet, .78, .50), .95), he, (0.0, 0.0, 0.0)); q.put(q.b.inputs["Specular IOR Level"], q.mix(mo, .30, .03)); return m
def trunk30(k):
    if k not in TK30:
        a = str(_B30["s%d" % k]); me = TK30[k] = quadmesh("bark30 %d" % k, _B30["v%d" % k], _B30["f%d" % k], [bark30(a, float(_B30["d%d" % k]))])
        for u in "ab": me.uv_layers.new(name="bk" + u).data.foreach_set("uv", _B30["%s%d" % (u, k)].ravel())
        me.attributes.new("bk", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.c_[_B30["w%d" % k], _B30["h%d" % k], _B30["v%d" % k][:, 2]].astype(np.float32).ravel())
    return TK30[k]
def trunks30(name, seed, pos, yaw, scl, tl, share=(.17, .15, .15, .13, .10, .08, .14, .08)):
    kk = np.random.default_rng(seed).choice(8, len(pos), p=share)
    for k in range(8):
        if (kk == k).any(): inst("%s %d" % (name, k), trunk30(k), None, pos[kk == k], yaw[kk == k], scl[kk == k], tl[kk == k])
def needles30():
    if "needles30" in MATS: return MATS["needles30"]
    m = mat("needles30", (.03, .05, .016), .55); q = NT(m); M, V, R = q.M, q.V, q.R; t, rn, st = q.attr("tw"); oi = q.N("ShaderNodeObjectInfo").outputs["Random"]; k = M("ADD", M("MULTIPLY", q.noise(.35, 4), .8), M("MULTIPLY_ADD", rn, .42, M("MULTIPLY_ADD", oi, .3, -.26)))
    c = q.mixv(R(k, .30, .52), (.0125, .0215, .0085), (.0270, .0420, .0155)); c = q.mixv(R(k, .52, .74), c, (.0480, .0650, .0220)); c = V("SCALE", c, k=M("MULTIPLY_ADD", R(t, .45, 1.0), .45, .80)); c = q.mixv(M("MULTIPLY", M("LESS_THAN", rn, .10), M("LESS_THAN", t, .5)), c, (.055, .035, .017))
    nz = q.N("ShaderNodeSeparateXYZ"); q.L(q.g.outputs["Normal"], nz.inputs[0]); c = q.mixv(M("MULTIPLY", M("LESS_THAN", nz.outputs[2], 0.0), .40), c, (.040, .054, .036)); c = q.mixv(st, c, (.030, .024, .017)); q.L(c, q.b.inputs["Base Color"]); q.b.inputs["Specular IOR Level"].default_value = .22
    mx = [n for n in m.node_tree.nodes if n.type == "MIX_SHADER"][0]; tl = q.N("ShaderNodeBsdfTranslucent"); q.L(V("MULTIPLY", c, (1.05, 1.15, .65)), tl.inputs["Color"]); x1 = q.N("ShaderNodeMixShader"); x1.inputs[0].default_value = .22; q.L(q.b.outputs[0], x1.inputs[1]); q.L(tl.outputs[0], x1.inputs[2]); q.L(x1.outputs[0], mx.inputs[1]); return m
def fir30(seed, z0, z1, L0, layers, per, n1, n2, zf=17.0, nt_=7):
    """boughs that hang at the tips, side twigs, flat sprays of short needled twigs left and right (only below zf metres so fine)"""
    r = np.random.default_rng(seed); B, G, W_, TB, RB, wood = [], [], [], [], [], []; u_ = np.array([0, 0, 1.0]); nz_ = lambda v: v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
    for i in range(layers):
        q = i / (layers - 1); L = L0 * (1 - q) ** .85 + .10 * L0
        for j in range(per):
            a = 2 * math.pi * (j + r.random() * .7) / per + i * 2.4; l = L * r.uniform(.55, 1.15); z = z0 + (z1 - z0) * (q + r.uniform(-.5, .5) / layers); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); up = r.uniform(.05, .22); dr = r.uniform(.25, .50); sw = r.normal(0, .10); at_ = lambda t, d=d, s=s, l=l, z=z, up=up, dr=dr, sw=sw: d * (l * t) + s * (l * sw * t * t) + u_ * (z + l * (up * t - dr * t * t)); wood.append((at_, s, .0042 * l + .004)); rb = r.random()
            for k in range(n1):
                t = min((k + .6 + r.uniform(-.35, .35)) / n1, .985); w = l * .46 * math.sin(math.pi * min(t * .80 + .17, 1)) * r.uniform(.75, 1.2); b = at_(t)
                for x in (-1, 1):
                    if r.random() < .10: continue
                    g = s * x * r.uniform(.50, 1.0) + d * r.uniform(.35, .90) - u_ * r.uniform(.05, .45); g = g / np.linalg.norm(g) * w * r.uniform(.42, 1.22); B.append(b); G.append(g); W_.append(w); TB.append(t); RB.append(rb)
            B.append(at_(.93)); G.append((at_(1.0) - at_(.85)) * 1.3); W_.append(l * .20); TB.append(1.0); RB.append(rb)
    B, G, W_, TB, RB = map(np.array, (B, G, W_, TB, RB)); n = len(B); m_ = np.tile(np.arange(n2), n); I = np.repeat(np.arange(n), n2); T_, A_ = [], []
    def put(tri, t, rn, st): T_.append(tri.reshape(-1, 3)); A_.append(np.repeat(np.c_[t, rn, np.full(len(t), st)], 3, 0))
    e = nz_(np.cross(G, u_)) * .0028; put(np.stack([B - e, B + e, B + G], 1), TB, RB, 1.0); PP, DD, TT = [], [], []
    for y in (-1, 1):
        k = r.random(len(I)) > .10; i_ = I[k]; v = (m_[k] + .5 + r.uniform(-.35, .35, k.sum())) / n2; p = B[i_] + G[i_] * v[:, None]; h = nz_(np.cross(G[i_], u_)) * (W_[i_] * .34)[:, None]; f = 1.05 - .75 * v; D = h * (y * f * r.uniform(.50, 1.20, len(v)))[:, None] + G[i_] * r.uniform(.04, .34, len(v))[:, None]; D[:, 2] -= r.uniform(-.04, .20, len(v)) * W_[i_]; PP.append(p); DD.append(D); TT.append(i_)
    PP.append(B + G * .90); DD.append(G * r.uniform(.16, .30, n)[:, None]); TT.append(np.arange(n)); P, D, I = np.concatenate(PP), np.concatenate(DD), np.concatenate(TT); L = np.linalg.norm(D, axis=1); ok = L > .012; P, D, I, L = P[ok], D[ok], I[ok], L[ok]; rs = np.clip(RB[I] * .5 + r.random(len(I)) * .5, 0, 1); fine = P[:, 2] < zf
    q = ~fine; c_ = G[I[q]] * (.34 / n2); put(np.stack([P[q] - c_, P[q] + c_, P[q] + D[q]], 1), TB[I[q]], rs[q], 0.0)
    P, D, I, L, rs = P[fine], D[fine], I[fine], L[fine], rs[fine]
    if len(P):
        X = nz_(D); N_ = nz_(np.cross(X, G[I]) + r.normal(0, .25, X.shape) * L[:, None] * .5 + 1e-6); N_ = np.where(N_[:, 2:3] < 0, -N_, N_); S_ = nz_(np.cross(N_, X)); put(np.stack([P - S_ * .0014, P + S_ * .0014, P + D], 1), TB[I], rs, 1.0)
        for i in range(nt_):
            for y in (-1, 1):
                k = r.random(len(P)) > .08; m = int(k.sum()); t = (i + .30 + .55 * r.random(m)) / nt_ * .97; al = r.uniform(.70, 1.05, m); ln = L[k] * .42 * (1 - .74 * t) * r.uniform(.55, 1.30, m) + .010; Q = P[k] + D[k] * t[:, None]; E = nz_(X[k] * np.cos(al)[:, None] + S_[k] * (y * np.sin(al))[:, None] + N_[k] * r.normal(0, .16, m)[:, None] - u_ * .10); sd = nz_(np.cross(E, N_[k])) * (np.minimum(.0085, .22 * ln) * r.uniform(.8, 1.25, m))[:, None]; mi = Q + E * (ln * .45)[:, None]; e = Q + E * ln[:, None]
                put(np.stack([Q, mi + sd, e], 1), TB[I[k]], rs[k], 0.0); put(np.stack([Q, e, mi - sd], 1), TB[I[k]], rs[k], 0.0)
    nv = sum(len(x) for x in T_); V = []
    for at_, s, w0 in wood:
        ring = []
        for t in (0, .22, .45, .70, .97): w = w0 * (1 - .82 * t); c_ = at_(t); ring.append((c_ + s * w - u_ * w * .5, c_ - s * w - u_ * w * .5, c_ + u_ * w))
        for a_, b_ in zip(ring[:-1], ring[1:]):
            for x in range(3): y = (x + 1) % 3; V += [a_[x], a_[y], b_[y], a_[x], b_[y], b_[x]]
    V = np.array(V); A = np.concatenate(A_ + [np.zeros((len(V), 3))]); V = np.concatenate(T_ + [V]); me = quadmesh("fir30 %d" % seed, V, np.arange(len(V)).reshape(-1, 3), [needles30(), nmat("boughwood", [(.020, .016, .012), (.036, .029, .022), (.052, .046, .036)], 3., .8, 30.)], False)
    mi = np.zeros(len(V) // 3, np.int32); mi[nv // 3:] = 1; me.polygons.foreach_set("material_index", mi); me.attributes.new("tw", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", A.astype(np.float32).ravel()); print("fir30 %d: %d sprays, %.2f million triangles" % (seed, len(L), len(V) / 3e6), flush=True); return me
def trunk():
    z = np.array([-.6, .15, .7, 2, 6, 14, 26, 40]); r = np.array([.46, .42, .34, .30, .27, .22, .13, .02]); n = 14; w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    fl = 1 + .10 * np.sin(w * 5)[None] * (z[:, None] < 1.5); v = np.stack([np.cos(w)[None] * r[:, None] * fl, np.sin(w)[None] * r[:, None] * fl, np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3)
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(z) - 1) for j in range(n)]; return v, np.array(f)
def boughs(z0, z1, L0, layers, per, seed, wd=1.0):
    r = np.random.default_rng(seed); V, F = [], []
    for i in range(layers):
        q = i / (layers - 1); z = z0 + (z1 - z0) * q; L = L0 * (1 - q) ** .8 + .25
        for j in range(per):
            a = 2 * np.pi * (j / per + r.random() * .12) + i; l = L * r.uniform(.75, 1.15); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); k = len(V)
            V += [d * .1 + [0, 0, z], d * l * .4 + s * l * .20 * wd + [0, 0, z - l * .05], d * l * .4 - s * l * .20 * wd + [0, 0, z - l * .05], d * l * .8 + s * l * .15 * wd + [0, 0, z - l * .22], d * l * .8 - s * l * .15 * wd + [0, 0, z - l * .22], d * l + [0, 0, z - l * .38]]
            F += [[k, k + 2, k + 1, k + 1], [k + 1, k + 2, k + 4, k + 3], [k + 3, k + 4, k + 5, k + 5]]
    return np.array(V), np.array(F)
ta = np.concatenate([trail_only(trees[k:k + 4000]) for k in range(0, len(trees), 4000)]); ty, ts = rng.uniform(0, 6.28, len(trees)), np.exp(rng.normal(-.42, .34, len(trees))).clip(.32, 1.35); ts[-2:] = 1.15; tilt = rng.normal(0, .022, (len(trees), 2)); tp = np.c_[trees, tz]
trunks30("Trunks", 31, tp, ty, ts, tilt); nmat("bark", [(.018, .015, .013), (.040, .032, .027), (.058, .047, .039), (.030, .040, .014)], 1.6, .8, 16., (.35, 1.3), stretch=(1, 1, .22))
hgt = np.where(ta < 7, .0, 1.0); shape = {0: fir30(0, 13, 39, 2.6, 24, 5, 11, 7, 22.0), 1: fir30(1, 9, 39, 3.2, 28, 5, 12, 7, 20.0), 2: fir30(2, 6, 38, 3.3, 30, 5, 12, 7, 18.0)}
for k in range(3):
    m = (np.arange(len(trees)) % 2 == 0) & (hgt > 0) if k == 2 else ((np.arange(len(trees)) % 2 == 1) & (hgt > 0) if k == 1 else hgt == 0); _nd = nmat("needles", [(.012, .024, .012), (.022, .045, .018), (.034, .060, .024)] if not A.nat else [(.011, .019, .007), (.021, .034, .011), (.033, .048, .017)], .35, .7, 5.)
    if not A.nat: inst("Boughs%d" % k, shape[k], _nd, tp[m], ty[m], np.maximum(ts[m], .55), tilt[m])
    else:
        _im = np.nonzero(m)[0]; _sh = np.random.default_rng(900 + k).random(len(_im)) < A.can
        for _w, _tg in ((_sh, ""), (~_sh, " thin")):
            _o = inst("Boughs%d%s" % (k, _tg), shape[k], _nd, tp[_im[_w]], ty[_im[_w]], np.maximum(ts[_im[_w]], .55), tilt[_im[_w]])
            if _tg: _o.visible_shadow = False; _o.visible_diffuse = False
def snags(seed):
    """dead bare branches low on the trunk: bent, drooping, with side twigs"""
    r = np.random.default_rng(seed); out = []
    for _ in range(24):
        z = r.uniform(.9, 12); a = r.uniform(0, 6.28); L = (min(abs(r.normal(.55, .65)), 2.1) + .12) * (1.1 - z / 26); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); t = np.linspace(0, 1, 7); w = np.cumsum(r.normal(0, .045, 7)) * L; v_ = np.cumsum(r.normal(0, .025, 7)) * L; dr = r.uniform(-.05, .55); p = np.array([d[0] * .20, d[1] * .20, z]) + d * (L * t)[:, None] + s * (w * t)[:, None]; p[:, 2] += L * (r.uniform(-.05, .22) * t - dr * t * t) + v_ * t; r0 = .0045 + .0075 * L * r.uniform(.6, 1.1); R_ = r0 * (1 - .86 * t)
        for i in range(6): out.append(tube(p[i], p[i + 1], R_[i], R_[i + 1], 5))
        for _ in range(int(1 + 5 * L * r.random())):
            u = r.uniform(.2, .95); i = min(int(u * 6), 5); q = p[i] + (p[i + 1] - p[i]) * (u * 6 - i); l = L * r.uniform(.10, .38) * (1.15 - u * .6); e = d * r.uniform(.3, .9) + s * r.choice([-1, 1]) * r.uniform(.4, 1) + np.array([0, 0, r.uniform(-.6, .2)]); e /= np.linalg.norm(e); m_ = q + e * l * .5 + r.normal(0, .06 * l, 3); out += [tube(q, m_, R_[i] * .55, R_[i] * .38, 4), tube(m_, q + e * l + [0, 0, -.12 * l], R_[i] * .38, .0009, 4)]
    return join(out)
for k in range(3):
    m = (ta < 16) & (np.arange(len(trees)) % 3 == k); inst("Dead branches%d" % k, snags(k + 40), nmat("deadtwig", [(.018, .015, .012), (.038, .033, .027), (.064, .066, .052)], 5., .72, 40.), tp[m], ty[m], np.maximum(ts[m], .5), tilt[m])
young = rng.uniform(lo[:2] + 3, hi[:2] - 3, (30000, 2)); ya = np.concatenate([trail_only(young[k:k + 4000]) for k in range(0, len(young), 4000)]); m = (ya < 15) & (np.linalg.norm(young - (truck + [0, 4]), axis=1) > 8); young, ya = young[m], ya[m]; ys_ = trail_s(young); m = clear(young, .9, 1.15) & (ya - halfw(ys_) > .75) & (rng.random(len(young)) < np.where(ya < 5, .85, .55)); young, ya = young[m][:3400], ya[m][:3400]; yz, _ = ground(young); yz = np.where(A.open & ((ya < 11) | (np.sqrt((((young[:, None] - dog_xy[None, 650::3]) ** 2).sum(-1)).min(1)) < 9)) & (np.random.default_rng(5).random(len(young)) > .05 * (ya > 5)), -80., yz); yh = np.where(ya - .6 < 1.5, rng.uniform(.18, .50, len(young)), rng.uniform(.25, 1.35, len(young)))
for k in range(3):
    m = np.arange(len(young)) % 3 == k; inst("Young fir%d" % k, scan_fir(k) if SCAN else conifer(9 + k, .15, 4.2, 1.20, 22, 6, 13, 5, .035), nmat("needles2", [(.014, .030, .012), (.028, .056, .020), (.046, .076, .027)], .5, .65, 7.), np.c_[young[m], yz[m]], rng.uniform(0, 6.28, m.sum()), yh[m], rng.normal(0, .03, (m.sum(), 2)))
print("trees %d young %d" % (len(trees), len(young)), flush=True)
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
def frond_fern(seed, nf=13, seg=36):
    r = np.random.default_rng(seed); V = []
    for j in range(nf):
        a = 2 * np.pi * j / nf + r.normal(0, .22); L = r.uniform(.75, 1.05); up = r.uniform(.42, .80); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); q = np.linspace(.06, 1, seg + 1); c = d * (L * q * .95)[:, None] + np.stack([0 * q, 0 * q, up * np.sin(np.minimum(q * 2.0, 2.45)) * .8], -1)
        for i in range(seg):
            e = c[i + 1] - c[i]; m = (c[i] + c[i + 1]) / 2; w = .088 * math.sin(math.pi * min(q[i] * .80 + .20, 1)) ** .8 * L * r.uniform(.88, 1.1)
            for x in (-1, 1): V += [c[i], c[i] + e * .74, m + s * x * w + e * .9 + [0, 0, -.22 * w]]
    V = np.array(V); return V, np.arange(len(V)).reshape(-1, 3)
def bush(seed, n=170):
    r = np.random.default_rng(seed); p = r.normal(0, 1, (n, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p = p * (r.uniform(.35, 1, n) ** .5)[:, None] * [.42, .42, .34] + [0, 0, .34]; a = r.normal(0, 1, (n, 3)); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, r.normal(0, 1, (n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; L = r.uniform(.020, .042, n)[:, None]
    return np.stack([p - a * L, p + b * L * .55, p + a * L, p - b * L * .55], 1).reshape(-1, 3), np.arange(n * 4).reshape(-1, 4)
# ferns: thick beside the paths, some right in the way of the shortcut
fp = []
for s0, s1_, n, l0, l1_ in ((2, C.S_P, 3600, .78, 7.5), (C.S_P - 4, C.S_TAIL - 8, 700, 2.2, 8)):
    a = rng.uniform(s0, s1_, n); b = (l0 + (l1_ - l0) * rng.random(n) ** 1.6) * rng.choice([-1, 1], n); fp.append(C.at(a, b)[:, :2])
q = rng.random(1500); cx = Apt[:2] + (Ppt - Apt)[:2] * (.06 + .9 * q[:, None]); cx[:, 0] += rng.normal(0, 4.2, 1500); fp.append(cx)
fp = np.concatenate(fp); keepf = np.concatenate([trail_only(fp[k:k + 4000]) - halfw(trail_s(fp[k:k + 4000])) for k in range(0, len(fp), 4000)]) > .22; dcam = np.sqrt((((fp[:, None] - dog_xy[None, ::3]) ** 2).sum(-1)).min(1)); cutz = (np.abs(fp[:, 1] - (Apt[1] + Ppt[1]) / 2) < abs(Ppt[1] - Apt[1]) / 2 - 3) & (trail_only(fp) > 3); keepf &= np.where(cutz, (dcam > .62) | (rng.random(len(fp)) < .16), dcam > .85); ap_, sp_ = trail_only(fp), trail_s(fp); keepf &= ~((sp_ > C.S_LIP - 5) & (sp_ < C.S_LIP + 14) & (ap_ < 4.2) & (np.random.default_rng(77).random(len(fp)) > .22 + .45 * C.smooth((ap_ - 2.0) / 2.0))); fp = fp[keepf]
far = rng.uniform(lo[:2] + 6, hi[:2] - 6, (5000, 2)); fz, fd = ground(far); far = far[(fd > 5) & (fd < 24)]; fp = np.concatenate([fp, far]); fz, _ = ground(fp)
FERN = nmat("fern", [(.014, .030, .009), (.030, .066, .016), (.052, .088, .024)], .7, .6, 7.); DEAD = nmat("bracken", [(.028, .020, .012), (.058, .042, .026), (.084, .064, .040)], .9, .8, 8.); close = np.concatenate([np.minimum(trail_only(fp[k:k + 4000]), np.sqrt((((fp[k:k + 4000][:, None] - dog_xy[None, ::3]) ** 2).sum(-1)).min(1))) for k in range(0, len(fp), 4000)]) < 5.5; brown = rng.random(len(fp)) < .34
_fe = np.concatenate([trail_only(fp[k:k + 4000]) - halfw(trail_s(fp[k:k + 4000])) for k in range(0, len(fp), 4000)]); fscl = np.interp(_fe, [.2, .7, 1.6], [.55, .72, 1.0]) if SCAN else np.ones(len(fp))          # small ones at the edge, so that the riders stay in sight
for k in range(4):
    for nm, mt_, w_ in (("Ferns", FERN, ~brown), ("Bracken", DEAD, brown)):
        m = (np.arange(len(fp)) % 4 == k) & close & w_; inst("%s%d" % (nm, k), ferns_(k, nm != "Ferns") if SCAN else frond_fern(k + (0 if nm == "Ferns" else 20)), mt_, np.c_[fp[m], fz[m] - .03], rng.uniform(0, 6.28, m.sum()), rng.uniform(.45, 1.10, m.sum()) * (1 if nm == "Ferns" else .8) * fscl[m])
    if SCAN: _m = np.where((np.arange(len(fp)) % 4 == k) & close & ~brown)[0]; _q = np.random.default_rng(300 + k); _m = _m[_q.random(len(_m)) < .55]; inst("Old fronds%d" % k, ferns_(k + 1, True), None, np.c_[fp[_m] + _q.normal(0, .06, (len(_m), 2)), fz[_m] - .05], _q.uniform(0, 6.28, len(_m)), _q.uniform(.40, .95, len(_m)) * fscl[_m])
    m = (np.arange(len(fp)) % 4 == k) & ~close; _y, _s = rng.uniform(0, 6.28, m.sum()), rng.uniform(.6, 1.15, m.sum())
    if SCAN: inst("Far ferns%d" % k, ferns_(k, k == 0), None, np.c_[fp[m], fz[m] - .03], _y, _s)
    else: v, f = scatter(fern(k), np.c_[fp[m], fz[m] - .03], _y, _s); add("Far ferns%d" % k, v, f, FERN if k else DEAD)
bp = []
for s0, s1_, n in ((2, C.S_P, 3000), (C.S_P - 4, C.S_TAIL - 8, 520)): a = rng.uniform(s0, s1_, n); bp.append(C.at(a, (halfw(a) + .16 + 5.5 * rng.random(n) ** 1.7) * rng.choice([-1, 1], n))[:, :2])
bp.append(Apt[:2] + (Ppt - Apt)[:2] * rng.random((420, 1)) + rng.normal(0, 3.2, (420, 2))); bp = np.concatenate(bp); bp = bp[clear(bp, .75, .72)]; bp = bp[~((trail_s(bp) > C.S_LIP - 5) & (trail_s(bp) < C.S_LIP + 14) & (trail_only(bp) < 4.2))]; bz, _ = ground(bp); hu = rng.random(len(bp)) < .26
SAL = nmat("salal", [(.012, .026, .010), (.026, .050, .015), (.050, .070, .020)], .6, .45, 9.); HUC = nmat("huckleberry", [(.024, .034, .012), (.044, .050, .018), (.062, .060, .024)], .6, .6, 9.)
for k in range(3):
    for nm, mt_, w_ in (("Salal", SAL, ~hu), ("Huckleberry", HUC, hu)): m = (np.arange(len(bp)) % 3 == k) & w_; inst("%s%d" % (nm, k), sprig(k + 60 + 9 * (nm == "Salal")) if not SCAN else scan_me("shrub_04", "shrub_04_%s_LOD1" % "bcd"[k], SSAL, 1.75) if nm == "Salal" else scan_me("shrub_02", "shrub_02_%s_LOD1" % "abd"[k], SHUC, .62), mt_, np.c_[bp[m], bz[m] - .04], rng.uniform(0, 6.28, m.sum()), rng.uniform(.35, 1.25, m.sum()))
n = 24000; a = rng.uniform(2, C.S_TAIL, n); lp = C.at(a, (halfw(a) + .02 + 4.5 * rng.random(n) ** 1.6) * rng.choice([-1, 1], n))[:, :2]; lp = lp[clear(lp, .5, .25)]; lz, _ = ground(lp); inst("Low plants", sprig(90, 9, 12) if not A.nat else sprig2(90), nmat("lowgreen", [(.014, .026, .008), (.028, .044, .012), (.042, .050, .015), (.048, .036, .014)], 1.1, .55, 9.), np.c_[lp, lz - .015], rng.uniform(0, 6.28, len(lp)), rng.uniform(.14, .50, len(lp)))
# needles, leaves and twigs on the floor, dead branches lying about
n = 60000; a = rng.uniform(2, C.S_TAIL + 2, n); b = rng.normal(0, 2.4, n); lp = C.at(a, b)[:, :2]; q = rng.random((9000, 1)); lp = np.concatenate([lp, Apt[:2] + (Ppt - Apt)[:2] * q + rng.normal(0, 2.0, (9000, 2))]); lz, _ = ground(lp); tq = np.concatenate([trail_only(lp[k:k + 4000]) - halfw(trail_s(lp[k:k + 4000])) for k in range(0, len(lp), 4000)]); m = tq > .02; lp, lz = lp[m], lz[m]; leaf = (np.array([[-1, 0, .02], [-.45, -.44, .10], [.35, -.38, .03], [1.05, .04, .16], [.32, .40, .10], [-.48, .42, .0]]), np.array([[0, 1, 2, 5], [2, 3, 4, 5]]))
v, f = scatter(leaf, np.c_[lp, lz + .006], rng.uniform(0, 6.28, len(lp)), rng.uniform(.015, .055, len(lp)) * .34); add("Litter", v, f, nmat("litter", [(.018, .012, .008), (.036, .023, .013), (.060, .040, .020)], 13., .62, 40.))
parts = []
for j in range(1500):
    a = rng.uniform(3, C.S_TAIL - 6); b = (float(halfw(a)) + .12 + 6.5 * rng.random() ** 1.5) * rng.choice([-1, 1]); c = C.at(a, b); d = rng.uniform(0, 6.28); L = min(np.exp(rng.normal(-.1, .6)) * .75, .95); r_ = .005 + .011 * L * rng.random(); e_ = c + np.array([math.cos(d) * L, math.sin(d) * L, 0]); pt = np.stack([c, (c + e_) / 2 + np.r_[rng.normal(0, .06 * L, 2), 0], e_]); pq = np.concatenate([pt[:1] + (pt[1:2] - pt[:1]) * np.linspace(0, 1, 9)[:, None], pt[1:2] + (pt[2:] - pt[1:2]) * np.linspace(0, 1, 9)[:, None]])
    if not clear(pq, float(halfw(a)) + .05, .70).all(): continue
    pt[:, 2] = ground(pt)[0] + .03 + r_ + np.array([0, .03, .05 + .06 * (rng.random() < .3)]) * L; parts += [tube(pt[0], pt[1], r_, r_ * .8, 5), tube(pt[1], pt[2], r_ * .8, r_ * .3, 5)]
_n = 15000; _a = rng.uniform(2, C.S_TAIL - 1, _n); _j = rng.random(_n) < .22; _a[_j] = rng.uniform(C.S_LIP - C.KICK_L - 3, C.S_LIP + 9, _j.sum()); _l = rng.normal(0, .55, _n) * np.maximum(halfw(_a), .6); _ok = (np.abs(_a - PSM) > 6) | (trail_z(_a, _l) > PZW + .008); _a, _l = _a[_ok], _l[_ok]; _p = C.at(_a, _l); _ok = np.random.default_rng(5).random(len(_a)) < (.16 + .60 * C.smooth((pnoise0(np.c_[_a, _l * 2.5], 1.3) - .05) / .5)); _a, _l, _p = _a[_ok], _l[_ok], _p[_ok]; _z = trail_z(_a, _l)
_ico = np.array([[0, 0, 1], [.89, 0, .45], [.28, .85, .45], [-.72, .53, .45], [-.72, -.53, .45], [.28, -.85, .45], [.72, .53, -.45], [-.28, .85, -.45], [-.89, 0, -.45], [-.28, -.85, -.45], [.72, -.53, -.45], [0, 0, -1]]); _if = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5], [0, 5, 1], [1, 6, 2], [2, 7, 3], [3, 8, 4], [4, 9, 5], [5, 10, 1], [2, 6, 7], [3, 7, 8], [4, 8, 9], [5, 9, 10], [1, 10, 6], [6, 11, 7], [7, 11, 8], [8, 11, 9], [9, 11, 10], [10, 11, 6]])
for _k in range(4):
    _m = np.arange(len(_a)) % 4 == _k; _v = _ico * (1 + .28 * np.random.default_rng(_k).normal(0, 1, (12, 1))) * [1, .8, .55]; _r = .004 + .022 * rng.random(_m.sum()) ** 3.6
    v, f = scatter((_v, np.c_[_if, _if[:, 2]]), np.c_[_p[_m, :2], _z[_m] - _r * .12], rng.uniform(0, 6.28, _m.sum()), _r); add("Clods%d" % _k, v, f, nmat("clod", [(.0095, .0076, .0060), (.019, .015, .0115), (.032, .027, .022)], 3., .8, 30.))
v, f = join(parts); add("Sticks", v, f, nmat("deadwood", [(.030, .026, .023), (.060, .053, .047), (.105, .098, .090)], .8, .85, 8.), True); print("sticks %d litter %d ferns near %d bushes %d" % (len(parts) // 2, len(lp), close.sum(), len(bp)), flush=True)
if A.nat:
    _r = np.random.default_rng(8801); _n = 26000; _a = _r.uniform(1.5, C.S_TAIL + 1, _n); _b = (halfw(_a) - .22 + 3.4 * _r.random(_n) ** 1.7) * _r.choice([-1, 1], _n); _p = C.at(_a, _b)[:, :2]; _q = Apt[:2] + (Ppt - Apt)[:2] * _r.random((9000, 1)) + _r.normal(0, 1.7, (9000, 2)); _p = np.concatenate([_p, _q]); _z = ground(_p)[0]; _t = np.concatenate([trail_only(_p[k:k + 4000]) - halfw(trail_s(_p[k:k + 4000])) for k in range(0, len(_p), 4000)]); _on = _t < .02; _z = np.where(_on, trail_z(np.concatenate([trail_s(_p[k:k + 4000]) for k in range(0, len(_p), 4000)]), 0 * _t) + .02, _z); _p, _z = _p[~_on], _z[~_on]
    def bed(seed, n, lo_, hi_, wd, R_, lift):          # one patch of needles or bits of twig, lying criss-cross
        q = np.random.default_rng(seed); c = q.normal(0, R_ / 2, (n, 2)); th = q.uniform(0, 6.28, n); L_ = q.uniform(lo_, hi_, n) / 2; h = q.uniform(.002, lift, (n, 2)); d = np.stack([np.cos(th), np.sin(th)], 1); s_ = np.stack([-d[:, 1], d[:, 0]], 1) * wd / 2
        V = np.stack([np.c_[c - d * L_[:, None] - s_, h[:, 0]], np.c_[c + d * L_[:, None] - s_, h[:, 1]], np.c_[c + d * L_[:, None] + s_, h[:, 1] + wd * .3], np.c_[c - d * L_[:, None] + s_, h[:, 0] + wd * .3]], 1).reshape(-1, 3); return V, np.arange(n * 4).reshape(-1, 4)
    def sticks(seed, n, R_):          # thin dead twigs: bent, forked, round, lying a little above the ground
        q = np.random.default_rng(seed); out = []
        for _ in range(n):
            L_ = float(np.clip(np.exp(q.normal(-2.3, .55)), .04, .34)); th = q.uniform(0, 6.28); c = np.r_[q.normal(0, R_ / 2, 2), .004]; r0 = .0009 + .0075 * L_ * q.uniform(.4, 1.0); a = c - np.array([math.cos(th), math.sin(th), 0]) * L_ / 2; m_ = c + np.r_[q.normal(0, .07 * L_, 2), q.uniform(0, .10) * L_]; e_ = c + np.array([math.cos(th + q.normal(0, .3)), math.sin(th), 0]) * L_ / 2 + [0, 0, q.uniform(0, .08) * L_]; out += [tube(a, m_, r0, r0 * .8, 5), tube(m_, e_, r0 * .8, r0 * .3, 5)]
            if L_ > .11: f_ = a + (m_ - a) * q.uniform(.4, .95); out.append(tube(f_, f_ + np.array([math.cos(th + 1.0), math.sin(th + 1.0), .15]) * L_ * .28, r0 * .5, r0 * .2, 4))
        return join(out)
    _tl = -np.stack([(ground(_p + [.14, 0])[0] - ground(_p - [.14, 0])[0]) / .28, (ground(_p + [0, .14])[0] - ground(_p - [0, .14])[0]) / .28], 1).clip(-.7, .7); _k = _r.integers(0, 9, len(_p)); _y = _r.uniform(0, 6.28, len(_p)); _ss = _r.uniform(.7, 1.35, len(_p)); _P3 = np.c_[_p, _z + .006]
    _nb = [(.140, .083, .040), (.082, .051, .028), (.178, .118, .060)]
    for k in range(6): m = _k == k; inst("Needle bed%d" % k, bed(700 + k, 170, .018, .036, .0016, .34, .012), nmat("needlebed%d" % (k % 3), [tuple(.45 * x_ for x_ in _nb[k % 3]), tuple(.75 * x_ for x_ in _nb[(k + 1) % 3]), _nb[k % 3]], 7., .6, 60.), _P3[m] + [0, 0, .004], _y[m], _ss[m], _tl[m])
    for k in range(6, 9): m = _k == k; inst("Twig bed%d" % k, sticks(700 + k, 9, .55), nmat("twigbed", [(.030, .023, .017), (.055, .042, .031), (.085, .068, .052)], 6., .75, 50.), _P3[m], _y[m], _ss[m], _tl[m])
    _mm = scan_mat("moss_01", (.42, .55, .42), .75, .30, .8)
    with bpy.data.libraries.load(PH + "moss_01/moss_01.blend", link=False) as (src, dst): dst.objects = ["moss_strand_%s_LOD1" % c_ for c_ in "abcdefg"]
    _st = [o_ for o_ in dst.objects if o_]; import bmesh as _bmm
    for k in range(3):
        q = np.random.default_rng(730 + k); bmx = _bmm.new()
        for _ in range(420):
            o_ = _st[q.integers(0, len(_st))]; tmp = o_.data.copy(); e_ = q.normal(0, .085, 2); r2_ = float((e_ ** 2).sum()) / .085 ** 2; tmp.transform(Matrix.Translation((float(e_[0]), float(e_[1]), .030 * math.exp(-r2_ / 2))) @ Matrix.Rotation(q.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(q.normal(0, .35), 4, "X") @ Matrix.Scale(q.uniform(.9, 1.7), 4)); bmx.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        me = bpy.data.meshes.new("Moss clump%d" % k); bmx.to_mesh(me); bmx.free(); me.materials.clear(); me.materials.append(_mm); me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32)); m = (_r.random(len(_p)) < .66) & (np.arange(len(_p)) % 3 == k) & (pnoise0(_p, 1.1, 77) > -.15); inst("Moss%d" % k, me, None, _P3[m] - [0, 0, .010], _y[m], _ss[m] * .78, _tl[m])
    for o_ in _st: bpy.data.objects.remove(o_)
    print("floor patches %d" % len(_p), flush=True)
# stones, roots, logs
n = 2600; a = rng.uniform(2, C.S_TAIL, n); b = rng.normal(0, .55, n) * halfw(a); ico = np.array([[0, 0, 1], [.9, 0, .1], [-.5, .8, .1], [-.5, -.8, .1], [0, 0, -.6]]); icf = np.array([[0, 1, 2, 2], [0, 2, 3, 3], [0, 3, 1, 1], [4, 2, 1, 1], [4, 3, 2, 2], [4, 1, 3, 3]])
pp = C.at(a, b); pp[:, 2] = trail_z(a, b) - .002; m = ~((a > 107) & (a < 117)) & ~((a > 150) & (a < 157)); _sy, _sr = rng.uniform(0, 6.28, m.sum()), rng.uniform(.006, .026, m.sum())
if not A.nat: v, f = scatter((ico, icf), pp[m], _sy, _sr); add("Stones", v, f, mat("stone", (.055, .050, .046), .5))
else:
    _u, _w = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 13)[:-1], indexing="ij"); _pb = pp[m].copy(); _km = np.arange(len(_pb)) % 5
    for k in range(5):
        _rr = np.random.default_rng(610 + k); _q = np.stack([np.sin(_u) * np.cos(_w), np.sin(_u) * np.sin(_w), np.cos(_u)], -1).reshape(-1, 3); _q = _q * (1 + .16 * pnoise0(_q, 1.6, 40 + k) + .05 * pnoise0(_q, 4.0, 50 + k))[:, None] * [1, _rr.uniform(.6, .95), _rr.uniform(.40, .65)]; _j = np.arange(9 * 12).reshape(9, 12); _qf = np.stack([_j[:-1], np.roll(_j, -1, 1)[:-1], np.roll(_j, -1, 1)[1:], _j[1:]], -1).reshape(-1, 4)[:, ::-1]
        _z = _pb[_km == k].copy(); _z[:, 2] += _sr[_km == k] * .05; v, f = scatter((_q, _qf), _z, _sy[_km == k], _sr[_km == k] * .85); add("Stones%d" % k, v, f, nmat("pebble%d" % (k % 3), [[(.016, .015, .014), (.030, .028, .026), (.046, .043, .039)], [(.020, .016, .013), (.034, .028, .023), (.030, .028, .027)], [(.013, .012, .012), (.024, .023, .022), (.052, .049, .045)]][k % 3], 9., .55, 90., (.5, 1.0)), True)
parts = []
for s0 in np.concatenate([rng.uniform(20, 100, 26), rng.uniform(120, 148, 8), rng.uniform(170, 184, 6)])[:26 if A.open else 40]:
    c = C.at(s0 + rng.normal(0, .18, 5), np.linspace(-1.4, 1.4, 5)); c[:, 2] += np.array([-.05, .015, .03, .015, -.05])
# ------------------------------------------------------------------ roots that come out of the ground beside the trail, wind across it, fork, sink into the mud and come up again
def limb(P_, R_, r, n=9):
    """uneven round limb along points; returns verts, quads"""
    P_, R_ = np.asarray(P_, float), np.asarray(R_, float); T = np.gradient(P_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; U = np.cross(T, [0, 0, 1.0]); U /= np.linalg.norm(U, axis=1)[:, None]; W = np.cross(U, T); w = np.linspace(0, 2 * np.pi, n, endpoint=False); k = len(P_)
    q = r.normal(0, 1, (k + 8, n)); q = np.stack([np.convolve(q[:, j], np.hanning(9)[1:-1] / 4, "same") for j in range(n)], 1)[4:-4]; q = 1 + .27 * q + .15 * np.sin(np.arange(k) * r.uniform(.25, .6) + r.uniform(0, 6))[:, None]
    V_ = P_[:, None] + (R_[:, None] * q)[..., None] * (np.cos(w)[None, :, None] * U[:, None] + np.sin(w)[None, :, None] * W[:, None]); i = np.arange(k * n).reshape(k, n); j = np.roll(i, -1, 1); return V_.reshape(-1, 3), np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
def root_path(s, l, a, L, rad, r, up=.55):
    """a root in trail measures: starts at s, l with direction a (0 = straight across to the right), length L; how high it lies out of the mud changes along it"""
    n = max(8, int(L / .035)); w = np.convolve(r.normal(0, 1, n + 12), np.hanning(13)[1:-1] / 6, "same")[6:-6]; w2 = np.convolve(r.normal(0, 1, n + 24), np.hanning(25)[1:-1] / 12, "same")[12:-12]; th = a + np.cumsum(w * .20) * .9; th = a + (th - a) * np.minimum(1, .75 / np.maximum(np.abs(th - a), 1e-6)); x = l + np.cumsum(np.cos(th)) * .035; y = s + np.cumsum(np.sin(th)) * .035; t = np.linspace(0, 1, n)
    R_ = rad * (1 - .62 * t ** 1.3); off = up * (-.14 + 1.9 * w2) ; off = np.clip(off, -1.3, .34); off = off * np.minimum(1, t / .10) * np.minimum(1, (1 - t) / .16) - 1.25 * (1 - np.minimum(1, t / .10)) - 1.25 * (1 - np.minimum(1, (1 - t) / .16)); p = C.at(y, x); p[:, 2] = trail_z(y, x) + off * R_; return p, R_, y, x, th
_r = np.random.default_rng(2031); parts = []; _pl = []
while len(_pl) < 17:
    q = _r.uniform(19.5, 103.5) if len(_pl) < 13 else _r.uniform(119.5, 146)
    if all(abs(q - k) > 3.2 for k in _pl): _pl.append(q)
for s0 in _pl:
    sg = _r.choice([-1, 1]); h_ = float(halfw(s0)); n = _r.integers(1, 4)
    for j in range(n):
        rad = _r.uniform(.011, .025) * (1 if j == 0 else .75); a = _r.normal(0, .42); L = h_ * _r.uniform(.8, 2.3); s, l = s0 + _r.normal(0, .22), sg * (h_ + .10); p, R_, y, x, th = root_path(s, l, a if sg < 0 else np.pi - a, L, rad, _r, _r.uniform(.25, .62)); parts.append(limb(p, R_, _r))
        for b_ in range(_r.integers(1, 4)):          # forks
            k = int(_r.uniform(.18, .72) * len(y)); q, rq, _, _, _ = root_path(y[k], x[k], th[k] + _r.choice([-1, 1]) * _r.uniform(.35, .95), L * _r.uniform(.22, .55), R_[k] * _r.uniform(.45, .72), _r, _r.uniform(.4, .8)); parts.append(limb(q, rq, _r, 7))
v, f = join(parts); add("Roots", v, f, nmat("root", [(.013, .010, .008), (.026, .019, .014), (.044, .033, .025)], 7., .52, 46., rough2=.26, bump=.004), True); print("roots", len(parts), flush=True)

WOOD30 = {}
with bpy.data.libraries.load("/root/collie/lib/tw30_wood.blend", link=False) as (_s, _d): _d.objects = [n for n in _s.objects if n.startswith("tw30_")]
for _o in _d.objects: WOOD30[_o.name] = _o
WL30 = {"tw30_log1": 6.62, "tw30_log2": 5.04, "tw30_log3": 4.03, "tw30_log4": 6.96, "tw30_log5": 3.12, "tw30_log6": 2.86, "tw30_log7": 4.58, "tw30_log8": 5.61, "tw30_log9": 2.49}; _wr = np.random.default_rng(606); print("wood", sorted(WOOD30), flush=True)
def wood30(nm, p, yaw, k, pitch=0.0, roll=0.0):
    o = bpy.data.objects.new("Wood " + nm, WOOD30[nm].data); col.objects.link(o); o.matrix_world = Matrix.Translation(Vector([float(x) for x in p])) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "X") @ Matrix.Rotation(roll, 4, "Y") @ Matrix.Scale(k, 4); return o
def log30(c, e):
    c, e = np.array(c, float), np.array(e, float); L = float(np.linalg.norm((e - c)[:2])); ok = [n for n, l in WL30.items() if .72 < L / l < 1.32] or [min(WL30, key=lambda n: abs(np.log(L / WL30[n])))]; ok = [n for n in ok if n != "tw30_log1" or _wr.random() < .16] or ["tw30_log4"]; nm = ok[_wr.integers(len(ok))]
    if _wr.random() < .5: c, e = e, c
    q = c + (e - c) * np.linspace(.08, .92, 7)[:, None]; g = ground(q)[0]; t = np.linspace(.08, .92, 7) - .5; b = float((t * (g - g.mean())).sum() / (t * t).sum()); wood30(nm, [*((c + e) / 2)[:2], float(g.mean()) - .03], math.atan2(-(e - c)[0], (e - c)[1]), float(np.clip(L / WL30[nm], .75, 1.28)), math.atan2(b, L), 0.0)
def stump30(c, r): wood30("tw30_stump%d" % _wr.integers(1, 7), [c[0], c[1], float(ground(np.array(c, float)[None])[0][0]) - .04], _wr.uniform(0, 6.28), float(np.clip(2.3 * r, .45, .95)))
LOG_U = .40; lc = Apt + (Ppt - Apt) * LOG_U; lz = lc[2] - .55 * math.sin(math.pi * LOG_U)
col.objects.link(WOOD30["tw30_fall"]); wood30("tw30_log6", [lc[0] - 3.9, lc[1] - .9, lz + .02], math.radians(20), 1.1); wood30("tw30_stump3", [lc[0] - 3.6, lc[1] - .5, lz - .08], 1.0, .9)
parts = []
for j in range(130):
    a = rng.uniform(5, C.S_TAIL - 12); b = rng.choice([-1, 1]) * rng.uniform(1.6, 12); c = C.at(a, b); c[2] = ground(c[None])[0][0] + .12; d = rng.uniform(0, 3.14); L = rng.uniform(3, 9); e_ = c + np.array([math.cos(d) * L, math.sin(d) * L, 0]); e_[2] = ground(e_[None])[0][0] + .15
    q = c + (e_ - c) * np.linspace(0, 1, 12)[:, None]
    if clear(q, float(halfw(a)) + .35, 1.3).all(): rng.uniform(size=2); log30(c, e_)

bx0, by0, bx1, by1 = lo[0] + 1.5, lo[1] + 1.5, hi[0] - 1.5, hi[1] - 1.5; per = 2 * (bx1 - bx0 + by1 - by0); qv = np.arange(0, per, 1.1); parts = []
def rim(x):
    x = x % per; a, b = bx1 - bx0, by1 - by0; return np.where(x < a, bx0 + x, np.where(x < a + b, bx1, np.where(x < 2 * a + b, bx1 - (x - a - b), bx0))), np.where(x < a, by0, np.where(x < a + b, by0 + x - a, np.where(x < 2 * a + b, by1, by1 - (x - 2 * a - b))))
for lay in range(3):
    x_, y_ = rim(qv + lay * .4); cx_, cy_ = (bx0 + bx1) / 2, (by0 + by1) / 2; k_ = 1 - .012 * lay; bot = np.c_[cx_ + (x_ - cx_) * k_, cy_ + (y_ - cy_) * k_, np.full(len(qv), anchors[:, 2].min() - 4)]; top = bot.copy(); top[:, 2] = np.interp(y_, [by0, by1], [anchors[0, 2], anchors[-1, 2]]) + rng.uniform(9, 24, len(qv)); nq = len(qv); j_ = np.arange(nq); parts.append((np.concatenate([bot, top]), np.stack([j_, (j_ + 1) % nq, nq + (j_ + 1) % nq, nq + j_], -1)))
v, f = join(parts); _belt = add("Forest belt", v, f, nmat("belt", [(.010, .016, .011), (.020, .030, .018), (.032, .044, .027)], .5, .9, 3., (.2, 1.6), stretch=(1, 1, .12))); _belt.hide_render = A.nat

# ------------------------------------------------------------------ open forest around the jump: slim bare trunks, dead branches, sword ferns, mossy logs and stumps
T9 = list(trees)
def open_zone(tag, seed, s0, s1, nt, nf, nl, ns, cut=False):
    global T9
    q9 = np.random.default_rng(seed); a = q9.uniform(s0, s1, nt); b = (2.7 + 13 * q9.random(nt) ** 1.25) * q9.choice([-1, 1], nt); c9 = C.at(a, b)[:, :2]; camp = np.array(C0.cam_pos)[400:700, :2] if tag == "a" else (np.array(C0.cam_pos)[:430, :2] if tag == "z" else np.array(C0.cam_pos)[560:, :2]); keep9 = []; clr = 1.25
    if cut: u9 = q9.random((nt, 1)); c9 = Apt[:2] + (Ppt - Apt)[:2] * u9 + q9.normal(0, 6.5, (nt, 2)); clr = 1.0
    if tag in "bc": A1_, B1_ = np.array(C0.cam_pos)[754:792:3, :2], np.array(C0.R1["p"])[754:792:3, :2]; A1_, B1_ = np.concatenate([A1_, np.array(C0.cam_pos)[800:890:6, :2]]), np.concatenate([B1_, np.array(C0.R1["p"])[800:890:6, :2]])
    for p_ in c9:
        if np.sqrt(((camp - p_) ** 2).sum(1)).min() < clr or trail_only(p_[None])[0] < 2.6 or trail_only(p_[None])[0] - halfw(trail_s(p_[None]))[0] < 1.1: continue
        if tag in "bc":                              # a free view of the riders where they are seen through the trees
            d_ = B1_ - A1_; u_ = np.clip(((p_ - A1_) * d_).sum(1) / (d_ ** 2).sum(1), 0, 1); near_ = np.sqrt(((A1_ + d_ * u_[:, None] - p_) ** 2).sum(1)) < .55
            if near_.any() and (near_.sum() > 3 or q9.random() < .75): continue
            if np.linalg.norm(p_ - (truck + [0, 5])) < 7: continue
        if np.sqrt(((np.array(T9) - p_) ** 2).sum(1)).min() < 1.45: continue
        T9.append(p_); keep9.append(p_)
    t9 = np.array(keep9); z9, _ = ground(t9); n9 = len(t9); y9 = q9.uniform(0, 6.28, n9); s9 = np.exp(q9.normal(-.95, .35, n9)).clip(.20, .85); l9 = q9.normal(0, .025, (n9, 2)); P9 = np.c_[t9, z9]
    trunks30("Slim trunks" + tag, seed + 5, P9, y9, s9, l9, (.12, .12, .14, .12, .10, .10, .20, .10))
    for k in range(3): m = np.arange(n9) % 3 == k; inst("Slim dead branches%s%d" % (tag, k), snags(k + 70), nmat("deadtwig", [], 1), P9[m], y9[m], np.maximum(s9[m], .5), l9[m])
    m = q9.random(n9) < (.5 if tag == "a" else .22); inst("Slim boughs" + tag, shape[1], nmat("needles", [], 1), P9[m], y9[m], np.maximum(s9[m], .5), l9[m])
    a = q9.uniform(s0 + 2, s1 - 2, nf); b = (halfw(a) + .30 + 9 * q9.random(nf) ** 1.5) * q9.choice([-1, 1], nf); f9 = C.at(a, b)[:, :2]; f9 = Apt[:2] + (Ppt - Apt)[:2] * q9.random((nf, 1)) + q9.normal(0, 4.0, (nf, 2)) if cut else f9; f9 = f9[np.sqrt((((f9[:, None] - camp[None, ::2]) ** 2).sum(-1)).min(1)) > (.75 if tag != 'a' else 0)]; f9 = f9[trail_only(f9) - halfw(trail_s(f9)) > .25]; ap_, sp_ = trail_only(f9), trail_s(f9); f9 = f9[~((sp_ > C.S_LIP - 5) & (sp_ < C.S_LIP + 14) & (ap_ < 4.2) & (np.random.default_rng(78).random(len(f9)) > .22 + .45 * C.smooth((ap_ - 2.0) / 2.0)))]; g9, _ = ground(f9)
    for k in range(4):
        for nm, mt_, w_ in (("Ferns", FERN, .80), ("Bracken", DEAD, .20)):
            q_ = np.random.default_rng(31).random(len(f9)); m = (np.arange(len(f9)) % 4 == k) & ((q_ < .80) if nm == "Ferns" else (q_ >= .80)); inst("Open %s%s%d" % (nm, tag, k), ferns_(k, nm != "Ferns") if SCAN else frond_fern(k + (50 if nm == "Ferns" else 80)), mt_, np.c_[f9[m], g9[m] - .03], q9.uniform(0, 6.28, m.sum()), q9.uniform(.45, 1.05, m.sum()) * (1 if nm == "Ferns" else .8) * (np.interp(trail_only(f9[m]) - halfw(trail_s(f9[m])), [.2, .7, 1.6], [.55, .72, 1.0]) if SCAN else 1))
    parts = []
    for j in range(nl):
        a = q9.uniform(s0 + 2, s1 - 2); b = q9.choice([-1, 1]) * q9.uniform(2.6, 11); c = C.at(a, b); c[2] = ground(c[None])[0][0] + .10; d = q9.uniform(0, 3.14); L = q9.uniform(2, 8); e_ = c + np.array([math.cos(d) * L, math.sin(d) * L, 0]); e_[2] = ground(e_[None])[0][0] + .14; q = c + (e_ - c) * np.linspace(0, 1, 12)[:, None]
        if (trail_only(q) - halfw(trail_s(q)) > .4).all() and (tag == 'a' or np.sqrt((((q[:, None, :2] - camp[None, ::2]) ** 2).sum(-1)).min()) > 1.2): r_ = q9.uniform(.07, .26); log30(c, e_); parts.append(1)
    for j in range(ns):
        c = C.at(q9.uniform(s0 + 6, s1 - 6), q9.choice([-1, 1]) * q9.uniform(3.2, 9)); c[2] = ground(c[None])[0][0] - .1; r_ = q9.uniform(.20, .42)
        if tag != 'a' and (np.sqrt(((camp - c[:2]) ** 2).sum(1)).min() < 1.3 or trail_only(c[None])[0] - halfw(trail_s(c[None]))[0] < .8): continue
        q9.normal(size=2); q9.uniform(); stump30(c, r_); parts.append(1)
    print("open forest " + tag + ": trunks %d ferns %d logs %d" % (n9, len(f9), len(parts)), flush=True)
if A.open:
    open_zone("a", 99, C.S_LIP - 26, C.S_LIP + 34, 900, 1500, 60, 16)
    _L = C.S_TAIL - 3 - (C.S_LIP + 34); open_zone("b", 100, C.S_LIP + 34, C.S_TAIL - 3, int(15 * _L), int(26 * _L), int(_L), int(.27 * _L)); open_zone("c", 101, C.S_LIP + 40, C.S_TAIL - 10, 420, 700, 16, 6, True); _L = C.S_LIP - 28; open_zone("z", 102, 2, C.S_LIP - 26, int(15 * _L), int(26 * _L), int(_L), int(.27 * _L))


# ------------------------------------------------------------------ fallen branches, grass tufts, road side plants, stones
_r = np.random.default_rng(9090)
def free_(p, d): return np.sqrt((((p[:, None, :2] - _way[None]) ** 2).sum(-1)).min(1)) > d
_way = C.dog[::16, :2]
_a = _r.uniform(4, C.S_TAIL + 10, 420); _p = C.at(_a, (halfw(_a) + .25 + 5.5 * _r.random(420) ** 1.4) * _r.choice([-1, 1], 420)); _p = _p[free_(_p, .8)]; _p = _p[np.array([trail_only(q_[None])[0] - halfw(trail_s(q_[None]))[0] > .5 for q_ in _p])]
for q_ in _p: wood30("tw30_branch%d" % _r.integers(1, 11), [q_[0], q_[1], float(ground(q_[None])[0][0]) + .005], _r.uniform(0, 6.28), _r.uniform(.45, 1.05))
def tuft(seed, n, h0, h1, rad):
    q = np.random.default_rng(seed); V, F = [], []
    for _ in range(n):
        a = q.uniform(0, 6.28); b = np.r_[q.normal(0, rad, 2), -.004]; L = q.uniform(h0, h1); d = np.array([math.cos(a), math.sin(a), 0]); s_ = np.array([-d[1], d[0], 0]); le = q.uniform(.30, 1.10); w = q.uniform(.0011, .0024); k0 = len(V)
        for i in range(5): t = i / 4; c_ = b + d * (L * le * t * t) + np.array([0, 0, L * (t - .42 * le * t * t)]); ww = w * (1 - t ** 1.7) + .0002; V += [c_ - s_ * ww, c_ + s_ * ww]
        for i in range(4): k = k0 + 2 * i; F.append([k, k + 1, k + 3, k + 2])
    return np.array(V), np.array(F)
_n = 5200; _a = _r.uniform(244, C.S_TAIL + 30, _n); _l = (halfw(_a) + .08 + 3.4 * _r.random(_n) ** 1.3) * _r.choice([-1, 1], _n); _q = C.at(_a, _l); _q = _q[np.concatenate([trail_only(_q[k:k + 4000]) - halfw(trail_s(_q[k:k + 4000])) for k in range(0, len(_q), 4000)]) > .06]; _q[:, 2] = ground(_q)[0] - .012
for k in range(3): m = np.arange(len(_q)) % 3 == k; inst("Road low plants%d" % k, sprig2(94 + k), nmat("lowgreen", [], 1), _q[m], _r.uniform(0, 6.28, m.sum()), _r.uniform(.16, .52, m.sum()))
GRASS = nmat("grass30", [(.030, .052, .013), (.050, .082, .020), (.072, .092, .030), (.084, .074, .036)], 1.6, .45, 8.)
_n = 4100; _a = np.concatenate([_r.uniform(3, 248, 1500), _r.uniform(246, C.S_TAIL + 26, _n - 1500)]); _w = halfw(_a); _l = (_w + _r.normal(.12, .20, _n) + (_a > 246) * _r.random(_n) ** 2 * 2.2) * _r.choice([-1, 1], _n); _m = _r.random(_n) < .15 + .85 * C.smooth((pnoise0(np.c_[_a, _l * .6], .9, 91) + .1) / .6); _a, _l = _a[_m], _l[_m]
_mid = _r.uniform(252, C.S_TAIL + 26, 1500); _ml = _r.normal(.02, .16, 1500); _m = _r.random(1500) < C.smooth((pnoise0(np.c_[_mid, _ml], .7, 92) + .05) / .5); _mid, _ml = _mid[_m], _ml[_m]
for _tag, _aa, _ll, _hh in (("edge", _a, _l, (.06, .21)), ("mid", _mid, _ml, (.025, .075))):
    _q = C.at(_aa, _ll); _e = np.abs(_ll) - halfw(_aa); _z = np.where(_e < .20, trail_z(_aa, _ll), ground(_q)[0]); _dry = trail_z(_aa, _ll, "D") < .002; _q[:, 2] = _z; _q = _q[_dry | (_e > 0)]
    for k in range(4): m = np.arange(len(_q)) % 4 == k; inst("Grass %s%d" % (_tag, k), tuft(950 + k + 10 * (_tag == "mid"), 34 if _tag == "edge" else 22, *_hh, .035), GRASS, _q[m], _r.uniform(0, 6.28, m.sum()), _r.uniform(.6, 1.3, m.sum()))
_n = 1500; _a = _r.uniform(244, C.S_TAIL + 34, _n); _l = (halfw(_a) + .55 + 8.0 * _r.random(_n) ** 1.35) * _r.choice([-1, 1], _n); _q = C.at(_a, _l); _q = _q[free_(_q, 1.6)]; _q = _q[np.concatenate([trail_only(_q[k:k + 4000]) - halfw(trail_s(_q[k:k + 4000])) for k in range(0, len(_q), 4000)]) > .45]; _q[:, 2] = ground(_q)[0] - .03; _y, _s, _u = _r.uniform(0, 6.28, len(_q)), _r.uniform(.45, 1.05, len(_q)), _r.random(len(_q))
for k in range(4): m = (np.arange(len(_q)) % 4 == k) & (_u < .50); inst("Road ferns%d" % k, ferns_(k), None, _q[m], _y[m], _s[m]); m = (np.arange(len(_q)) % 4 == k) & (_u >= .50) & (_u < .60); inst("Road old ferns%d" % k, ferns_(k, True), None, _q[m], _y[m], _s[m] * .8)
for k in range(3): m = (np.arange(len(_q)) % 3 == k) & (_u >= .60) & (_u < .86); inst("Road salal%d" % k, scan_me("shrub_04", "shrub_04_%s_LOD1" % "bcd"[k], SSAL, 1.75), None, _q[m], _y[m], _s[m]); m = (np.arange(len(_q)) % 3 == k) & (_u >= .86); inst("Road huckleberry%d" % k, scan_me("shrub_02", "shrub_02_%s_LOD1" % "abd"[k], SHUC, .62), None, _q[m], _y[m], _s[m])
def rock(seed):
    u_, w_ = np.meshgrid(np.linspace(0, np.pi, 40), np.linspace(0, 2 * np.pi, 65)[:-1], indexing="ij"); q = np.stack([np.sin(u_) * np.cos(w_), np.sin(u_) * np.sin(w_), np.cos(u_)], -1).reshape(-1, 3); r = np.random.default_rng(seed); k = 1.0
    for _ in range(9): n_ = r.normal(0, 1, 3); n_ /= np.linalg.norm(n_); h_ = r.uniform(.62, .95); t = q @ n_; k = np.minimum(k, np.where(t > h_ * .999, h_ / np.maximum(t, 1e-6), 1.0))          # broken faces
    q = q * np.broadcast_to(k, (len(q),))[:, None]; q = q * (1 + .035 * pnoise0(q, 5., seed + 1) + .018 * pnoise0(q, 11., seed + 2) + .008 * pnoise0(q, 12.0, seed + 3))[:, None] * [1, r.uniform(.6, .9), r.uniform(.45, .7)]; j = np.arange(40 * 64).reshape(40, 64); return q, np.stack([j[:-1], np.roll(j, -1, 1)[:-1], np.roll(j, -1, 1)[1:], j[1:]], -1).reshape(-1, 4)[:, ::-1]
_m = nmat("rock30", [(.030, .029, .026), (.052, .049, .044), (.078, .074, .066)], 6., .62, 70., rough2=.34, bump=.006); _t = NT(_m); _bc = _t.b.inputs["Base Color"].links[0].from_socket; _nz = _t.N("ShaderNodeSeparateXYZ"); _t.L(_t.g.outputs["Normal"], _nz.inputs[0]); _t.L(_t.mixv(_t.R(_t.M("MULTIPLY_ADD", _t.noise(9., 4), .9, _nz.outputs[2]), 1.02, 1.20), _bc, _t.mixv(_t.noise(80., 2), (.018, .028, .007), (.050, .066, .017))), _t.b.inputs["Base Color"])
_n = 330; _a = np.concatenate([_r.uniform(4, 248, 250), _r.uniform(248, C.S_TAIL + 20, 80)]); _l = (halfw(_a) + _r.normal(.06, .22, _n) + 2.5 * _r.random(_n) ** 3) * _r.choice([-1, 1], _n); _ok = ~((_a > 104) & (_a < 120)) & ~((_a > 150) & (_a < 168)); _a, _l = _a[_ok], _l[_ok]; _q = C.at(_a, _l); _k = free_(_q, .45); _a, _l, _q = _a[_k], _l[_k], _q[_k]; _sz = np.exp(_r.normal(-2.75, .45, len(_q))).clip(.025, .20); _q[:, 2] = np.where(np.abs(_l) < halfw(_a) + .2, trail_z(_a, _l, "Z"), ground(_q)[0]) - _sz * .16
for k in range(6): m = np.arange(len(_q)) % 6 == k; inst("Rock%d" % k, rock(300 + 7 * k), _m, _q[m], _r.uniform(0, 6.28, m.sum()), _sz[m], _r.normal(0, .15, (m.sum(), 2)))
print("branches %d, grass %d, rocks %d" % (len(_p), len(_a), len(_q)), flush=True)
# ------------------------------------------------------------------ carpets: wood sorrel, needles washed to the trail's edges, more moss at the jump, undergrowth far away
_c = np.random.default_rng(4711)
def off_(p): return np.concatenate([trail_only(p[k:k + 4000]) - halfw(trail_s(p[k:k + 4000])) for k in range(0, len(p), 4000)]) if len(p) else np.zeros(0)
def slope_(p, h=.10): return -np.stack([(ground(p + [h, 0])[0] - ground(p - [h, 0])[0]) / (2 * h), (ground(p + [0, h])[0] - ground(p - [0, h])[0]) / (2 * h)], 1).clip(-.8, .8)
def leafy(m, share):
    """light comes through thin leaves"""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; mx = [n for n in nt.nodes if n.type == "MIX_SHADER"][0]; tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); x1 = nt.nodes.new("ShaderNodeMixShader"); x1.inputs[0].default_value = share; nt.links.new(b.inputs["Base Color"].links[0].from_socket, tl.inputs["Color"]); nt.links.new(b.outputs[0], x1.inputs[1]); nt.links.new(tl.outputs[0], x1.inputs[2]); nt.links.new(x1.outputs[0], mx.inputs[1]); return m
def sorrel(seed, n=64, R_=.24):
    """three heart-shaped leaflets on a thin stem, folded along the middle and hanging a little"""
    q = np.random.default_rng(seed); V, F = [], []
    for _ in range(n):
        x, y = q.normal(0, R_ / 1.9, 2); h = q.uniform(.030, .090) * math.exp(-(x * x + y * y) / (R_ * R_) * .5); b = np.array([x, y, -.012]); le = q.normal(0, .020, 2); c = np.array([x + le[0], y + le[1], h]); L = q.uniform(.014, .029); t0_ = q.uniform(0, 6.28); nr = np.array([q.normal(0, .26), q.normal(0, .26), 1.0]); nr /= np.linalg.norm(nr); k = len(V); s_ = np.array([.0008, 0, 0]); V += [b - s_, b + s_, c + s_, c - s_]; F.append([k, k + 1, k + 2, k + 3]); e1 = np.cross([0., 1., 0.], nr); e1 /= np.linalg.norm(e1); e2 = np.cross(nr, e1)
        for j in range(3):
            a = t0_ + 2.0944 * j + q.normal(0, .08); u_ = e1 * math.cos(a) + e2 * math.sin(a); w_ = -e1 * math.sin(a) + e2 * math.cos(a); dr, fo = q.uniform(.05, .50), q.uniform(.10, .42); P = lambda r_, z_: c + u_ * (r_ * L) + w_ * (z_ * L) - nr * (dr * L * r_ * r_ + fo * L * abs(z_)); k = len(V)
            V += [P(0, 0), P(.46, 0), P(.86, 0), P(.36, .36), P(.78, .56), P(1.02, .32), P(.36, -.36), P(.78, -.56), P(1.02, -.32)]; F += [[k, k + 3, k + 4, k + 1], [k + 1, k + 4, k + 5, k + 2], [k, k + 1, k + 7, k + 6], [k + 1, k + 2, k + 8, k + 7]]
    return np.array(V), np.array(F)
SOR = leafy(nmat("sorrel", [(.020, .040, .011), (.032, .059, .015), (.046, .076, .020), (.054, .070, .023)], 1.7, .52, 9.), .24); J0, J1 = C.S_LIP - 9, C.S_LIP + 27
_a = np.concatenate([_c.uniform(2, C.S_TAIL + 22, 15000), _c.uniform(J0, J1, 5200)]); _l = np.concatenate([.05 + 3.9 * _c.random(15000) ** 1.5, .05 + 6.5 * _c.random(5200) ** 1.3]); _q = C.at(_a, (halfw(_a) + _l) * _c.choice([-1, 1], len(_a)))[:, :2]; _q = np.concatenate([_q, C.dog[(C.s_d > C.S_A) & (C.s_d < C.S_P)][:, :2][_c.integers(0, int(((C.s_d > C.S_A) & (C.s_d < C.S_P)).sum()), 4200)] + _c.normal(0, 1.5, (4200, 2))])
_q = _q[_c.random(len(_q)) < C.smooth((pnoise0(_q, .75, 61) + .30) / .55)]; _q = _q[off_(_q) > .07]; _z = ground(_q)[0]; _t = slope_(_q)
for k in range(4): m = np.arange(len(_q)) % 4 == k; inst("Sorrel%d" % k, sorrel(800 + k), SOR, np.c_[_q[m], _z[m] - .004], _c.uniform(0, 6.28, m.sum()), _c.uniform(.70, 1.30, m.sum()), _t[m])
_ns = len(_q)
_a = np.concatenate([_c.uniform(2, C.S_TAIL + 6, 11000), _c.uniform(J0, J1, 2600)]); _u = _c.uniform(-1.04, 1.04, len(_a)); _l = _u * halfw(_a); _pr = (.10 + .75 * C.smooth((np.abs(_u) - .40) / .5)) * (.25 + .75 * C.smooth((pnoise0(np.c_[_a, _l * 2], .9, 62) + .2) / .6)); _ok = (_c.random(len(_a)) < _pr) & (trail_z(_a, _l, "D") < -.001) & ~((_a > C.S_LIP - C.KICK_L - .3) & (_a < C.S_LIP + .15) & (np.abs(_l) < 1.0)); _a, _l = _a[_ok], _l[_ok]; _q = C.at(_a, _l); _z = trail_z(_a, _l, "Z")
_hs, _hl = ((trail_z(_a + .06, _l) - trail_z(_a - .06, _l)) / .12).clip(-.6, .6), ((trail_z(_a, _l + .06) - trail_z(_a, _l - .06)) / .12).clip(-.6, .6); _h = C.head(_a); _t = -np.stack([_hs * -np.sin(_h) + _hl * np.cos(_h), _hs * np.cos(_h) + _hl * np.sin(_h)], 1)
for k in range(4): m = np.arange(len(_q)) % 4 == k; inst("Trail needles%d" % k, bed(760 + k, (46, 80, 120, 60)[k], .015, .031, .0015, .30, .007), nmat("needlebed%d" % (k % 3), [], 1), np.c_[_q[m][:, :2], _z[m] + .0035], _c.uniform(0, 6.28, m.sum()), _c.uniform(.7, 1.2, m.sum()), _t[m])
_nt = len(_q); _a = _c.uniform(J0, J1, 5200); _q = C.at(_a, (halfw(_a) + .04 + 6.0 * _c.random(5200) ** 1.3) * _c.choice([-1, 1], 5200))[:, :2]; _q = _q[off_(_q) > .05]; _z = ground(_q)[0]; _t = slope_(_q); _k = _c.integers(0, 8, len(_q))
for k in range(8):
    m = _k == k
    if k < 5: inst("Jump needles%d" % k, bed(770 + k, 190, .018, .036, .0017, .34, .013), nmat("needlebed%d" % (k % 3), [], 1), np.c_[_q[m], _z[m] + .005], _c.uniform(0, 6.28, m.sum()), _c.uniform(.7, 1.3, m.sum()), _t[m])
    else: inst("Jump twigs%d" % k, sticks(770 + k, 8, .50), nmat("twigbed", [], 1), np.c_[_q[m], _z[m] + .004], _c.uniform(0, 6.28, m.sum()), _c.uniform(.7, 1.3, m.sum()), _t[m])
_q = _c.uniform(lo[:2] + 2, hi[:2] - 2, (21000, 2)); _q = _q[_c.random(len(_q)) < .25 + .75 * C.smooth((pnoise0(_q, .22, 63) + .35) / .7)]; _d = np.concatenate([np.minimum(trail_only(_q[k:k + 4000]), np.sqrt((((_q[k:k + 4000][:, None] - _way[None]) ** 2).sum(-1)).min(1))) for k in range(0, len(_q), 4000)]); _q = _q[_d > 6.5]; _z = ground(_q)[0]
for k in range(4): m = np.arange(len(_q)) % 4 == k; inst("Undergrowth%d" % k, ferns_(k), None, np.c_[_q[m], _z[m] - .03], _c.uniform(0, 6.28, m.sum()), _c.uniform(.60, 1.30, m.sum()))
# the strip where the modelled trail or road ends: its last half metre of soil (e = metres beyond the edge) carries the same plants as the floor behind it
_kk = 0
for _q8, _n8, _e0, _e1 in (("A", 60000, -.04, .22), ("B", 34000, -.95, .30)):
    _T = T30[_q8]; _i = _c.integers(0, _T["Z"].shape[0], _n8); _a = _T["S"][_i].astype(float); _wr, _wl = _T["WR"][_i] + .5, _T["WL"][_i] + .5; _l = _c.uniform(-1, 1, _n8) * np.maximum(_wr, _wl); _in = (_l < _wr) & (_l > -_wl); _u = np.where(_l > 0, _l / _wr, _l / _wl); _jf = np.clip(np.searchsorted(_T["U"], _u), 0, len(_T["U"]) - 1); _e = _T["E"][_i, _jf]; _pr = C.smooth((_e - _e0) / (_e1 - _e0)) * (.30 + .70 * C.smooth((pnoise0(np.c_[_a, _l], .8, 64) + .35) / .7)); _ok = _in & (_c.random(_n8) < _pr * (.55 if _q8 == "A" else .60)) & (_T["D"][_i, _jf] < -.004) & ~((_a > C.S_LIP - C.KICK_L - 1) & (_a < C.S_LIP + 1) & (np.abs(_l) < 1.5)) & ~((_a > C.S_TAIL - .6) & (_a < C.S_TAIL + 7) & (np.abs(_l) < 1.35)); _a, _l = _a[_ok], _l[_ok]; _q = C.at(_a, _l); _z = trail_z(_a, _l, "Z"); _hs, _hl = ((trail_z(_a + .06, _l) - trail_z(_a - .06, _l)) / .12).clip(-.7, .7), ((trail_z(_a, _l + .06) - trail_z(_a, _l - .06)) / .12).clip(-.7, .7); _h = C.head(_a); _t = -np.stack([_hs * -np.sin(_h) + _hl * np.cos(_h), _hs * np.cos(_h) + _hl * np.sin(_h)], 1); _k = _c.random(len(_q)); _y = _c.uniform(0, 6.28, len(_q)); _s = _c.uniform(.65, 1.25, len(_q)); _kk += len(_q); _P9 = np.c_[_q[:, :2], _z]
    for k in range(3):
        for _nm, _lo9, _hi9, _pt, _mt, _sc, _dz in (("needles", .00, .42, bed(780 + k, 170, .018, .036, .0016, .34, .012), nmat("needlebed%d" % k, [], 1), 1.0, .004), ("sorrel", .42, .68, sorrel(810 + k, 58, .22), SOR, .95, -.004), ("moss", .68, .90, bpy.data.meshes["Moss clump%d" % k], None, .75, -.010), ("grass", .90, 1.0, tuft(970 + k, 30, .05, .17, .035), GRASS, 1.0, -.004)):
            m = (_k >= _lo9) & (_k < _hi9) & (np.arange(len(_q)) % 3 == k)
            if m.any(): inst("Strip %s %s%d" % (_q8, _nm, k), _pt, _mt, _P9[m] + [0, 0, _dz], _y[m], _s[m] * _sc, _t[m])
print("plants on the strip %d" % _kk)
print("sorrel %d, needles on the trail %d, undergrowth %d" % (_ns, _nt, len(_q)), flush=True)
# ------------------------------------------------------------------ pickup, tailgate towards the trail
Tm = C.at(C.S_TAIL); Th = float(C.head(C.S_TAIL)); T = Matrix.Translation(Vector(Tm)) @ Matrix.Rotation(Th, 4, "Z")
_w = np.array([list(T @ Vector((x_, y_, 0)))[:2] for y_ in (1.5, 4.75) for x_ in (-.8, .8)]); _g = np.array([np.mean([float(trail_z(C.S_TAIL + y_ + a_, x_ + b_, 'Z')) for a_ in (-.12, 0, .12) for b_ in (-.08, 0, .08)]) for y_ in (1.5, 4.75) for x_ in (-.8, .8)]); _z = np.array([(T @ Vector((x_, y_, 0)))[2] for y_ in (1.5, 4.75) for x_ in (-.8, .8)]); print("ground under the tyres against the truck", np.round(_g - _z, 3), flush=True); _dz = _g - _z; T = T @ Matrix.Translation((0, 0, float(_dz.mean() - .015 - (_dz[2:].mean() - _dz[:2].mean()) / 3.25 * 3.125))) @ Matrix.Rotation(math.atan(float(_dz[2:].mean() - _dz[:2].mean()) / 3.25), 4, 'X'); import truck11; TRUCK = truck11.build(globals())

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
        s.body = Meta(name + "Jacket", mat(name + "jacket", jacket), .035); s.legs = Meta(name + "Pants", mat("pants", (.035, .035, .04)), .035); s.hands = Meta(name + "Gloves", mat("glove", (.03, .03, .03)), .03); s.skin = Meta(name + "Calves", mat("calf", (.66, .44, .34), .45), .03)
        if tail and not A.clay:                      # her rainbow jacket: bands across body and sleeves, red at the shoulders, purple at the hem; the object colour carries where the back lies
            nt = MATS[name + "jacket"].node_tree; N = nt.nodes.new; Lk = nt.links.new; tc = N("ShaderNodeTexCoord"); sx = N("ShaderNodeSeparateXYZ"); oi = N("ShaderNodeObjectInfo"); sc_ = N("ShaderNodeSeparateColor"); Lk(tc.outputs["Object"], sx.inputs[0]); Lk(oi.outputs["Color"], sc_.inputs[0])
            def mt(op, *q):
                k = N("ShaderNodeMath"); k.operation = op
                for i_, v_ in enumerate(q):
                    if isinstance(v_, (int, float)): k.inputs[i_].default_value = v_
                    else: Lk(v_, k.inputs[i_])
                return k.outputs[0]
            u = mt("SUBTRACT", mt("ADD", mt("MULTIPLY", sx.outputs[1], sc_.outputs[0]), mt("MULTIPLY", sx.outputs[2], sc_.outputs[1])), sc_.outputs[2]); u = mt("SUBTRACT", u, mt("MULTIPLY", mt("MAXIMUM", mt("SUBTRACT", mt("ABSOLUTE", sx.outputs[0]), .17), 0.0), 1.55)); rp_ = N("ShaderNodeValToRGB"); cr = rp_.color_ramp; cr.interpolation = "CONSTANT"
            for i_, (p_, c_) in enumerate(((0, (.16, .035, .36)), (.22, (.02, .40, .46)), (.41, (.80, .60, .03)), (.59, (.62, .02, .035)), (.80, (.03, .34, .52)))):
                e_ = cr.elements[i_] if i_ < 2 else cr.elements.new(p_); e_.position = p_; e_.color = (*c_, 1)
            Lk(mt("DIVIDE", mt("ADD", u, .14), 1.24), rp_.inputs[0]); Lk(rp_.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        fr = [tube((0, -.17, .34), (0, .33, .82), .032, .036), tube((0, -.17, .34), (0, -.36, .78), .02), tube((0, -.33, .70), (0, .32, .90), .022), tube((0, .32, .92), (0, .37, .74), .03)]
        for x in (-.065, .065): fr += [tube((x, .39, .72), (x * 1.1, .62, .36), .018), tube((x * .7, -.17, .35), (x * 1.1, -.60, .36), .013), tube((x * .7, -.33, .68), (x * 1.1, -.60, .36), .011)]
        fr += [tube((0, .33, .93), (0, .36, 1.00), .02), tube((-.38, .31, 1.03), (-.10, .37, 1.00), .013), tube((.10, .37, 1.00), (.38, .31, 1.03), .013), tube((-.11, .37, 1.0), (.11, .37, 1.0), .016), tube((-.40, .305, 1.032), (-.27, .335, 1.02), .019), tube((.27, .335, 1.02), (.40, .305, 1.032), .019), tube((0, -.36, .78), (0, -.40, .84), .014), box((0, -.44, .86), (.13, .27, .045))]
        s.frame = add(name + "Bike", *join(fr), mat(name + "bike", (.42, .018, .015) if tail else (.035, .035, .04), .35), True); s.w = [add(name + "Wheel%d" % i, *wheel(), mat("rubber", (.02, .02, .02)), True) for i in (0, 1)]
        s.crank = add(name + "Crank", *join([tube((-.07, 0, 0), (.07, 0, 0), .02), tube((.06, 0, 0), (.075, .17, 0), .013), tube((-.06, 0, 0), (-.075, -.17, 0), .013), box((.13, .17, 0), (.10, .09, .02)), box((-.13, -.17, 0), (.10, .09, .02)), tube((.045, 0, 0), (.052, 0, 0), .075, .075, 20)]), mat("metal", (.10, .10, .11), .3), True)
        n = 24; a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, 13); V = np.stack([.125 * np.cos(b)[:, None] * np.cos(a)[None], .155 * np.cos(b)[:, None] * np.sin(a)[None], .135 * np.sin(b)[:, None].repeat(n, 1)], -1).reshape(-1, 3)
        F = np.array([[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(12) for j in range(n)])
        V2 = V.copy(); low = np.where(V2[:, 1] > 0, .005, -.050); V2[:, 2] = np.maximum(V2[:, 2], low)
        s.helm = add(name + "Helmet", *join([(V2, F), box((0, .17, .060), (.20, .13, .014))]), mat(name + "helmet", helmet, .3), True)
        ball = lambda c, r: (V / np.array([.125, .155, .135]) * np.array(r) + np.array(c), F)
        s.face = add(name + "Face", *join([ball((0, .030, -.050), (.078, .098, .118)), ball((0, .128, -.055), (.014, .020, .022)), ball((0, -.03, -.16), (.052, .056, .070))]), mat("skin", (.64, .42, .32), .5), True)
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
        pel = np.array([sway, -.40 - .05 * sq, 1.03 - .13 * sq + .02 * abs(math.sin(ca)) * ped]); ch = np.array([sway * .5, .03 - .03 * stop, 1.42 - .15 * sq * (1 - stop) - .035 * stop]); nk = ch + [0, .07, .08]
        pel = pel * (1 - stop) + np.array([-.02, -.17, .95]) * stop; tw = look * .7
        cy, sy = math.cos(tw), math.sin(tw); sh = [ch + np.array([x * cy, x * sy, 0]) for x in (.185 * s.slim, -.185 * s.slim)]
        hd = nk + np.array([-.04 * look, .085, .115]); s.body.begin(); s.legs.begin(); s.hands.begin(); s.skin.begin()
        s.body.cap(pel + [0, .03, .04], (pel + ch) / 2 + [0, 0, .035], .135 * s.slim); s.body.cap((pel + ch) / 2 + [0, 0, .035], ch + [0, 0, -.02], .15 * s.slim); s.body.cap(sh[0], sh[1], .085 * s.slim); s.body.cap(ch, nk, .07)
        for k, x in ((0, 1), (1, -1)):
            hand = np.array([x * .335, .32, 1.05]); 
            if x > 0 and reach > 0 and target is not None: tg_ = np.array(M.inverted() @ Vector(target)); dr_ = tg_ - sh[k]; dr_ /= np.linalg.norm(dr_); hand = hand * (1 - reach) + (sh[k] + dr_ * .56 + np.array([.02, 0, .022 * math.sin(t * 9.5) - .02])) * reach      # he points straight at the winner and laughs
            el = ik(sh[k], hand, .33, .31, (np.array([x * .9, -.25, .35]) * (1 - stop) + np.array([x * .55, -.50, -.50]) * stop) * (1 - (reach if x > 0 else 0)) + np.array([.8, -.1, -.5]) * (reach if x > 0 else 0)); s.body.cap(sh[k], el, .062); s.body.cap(el, hand + (el - hand) * .12, .050); s.hands.ell(hand + [0, .015, .012], .050, .055, .038)
            hip = pel + [x * .095, .01, -.02]; ft = bb + np.array([x * .13, .17 * math.cos(ca) * x, .17 * math.sin(ca) * x + .035])
            if stop > 0 and x < 0: ft = ft * (1 - stop) + np.array([-.42, -.05, .05]) * stop
            kn = ik(hip, ft + [0, -.03, .07], .44, .43, np.array([x * .35, 1, .15])); s.legs.cap(hip, kn, .085); s.skin.cap(kn + (ft - kn) * .16, ft + [0, -.04, .10], .050); s.hands.ell(ft + [0, .045, .02], .048, .125, .042)
        for m in (s.body, s.legs, s.hands, s.skin): m.ob.matrix_world = M
        d_ = ch - pel; l2 = float(d_[1] ** 2 + d_[2] ** 2); s.body.ob.color = (float(d_[1]) / l2, float(d_[2]) / l2, float(d_[1] * pel[1] + d_[2] * pel[2]) / l2, 1) 
        lk = Matrix.Rotation(look * 1.9, 4, "Z") @ Matrix.Rotation(-float(st["pitch"][i]) * .7 - .12 * stop + .05, 4, "X"); s.helm.matrix_world = M @ Matrix.Translation(Vector(hd)) @ lk; s.face.matrix_world = s.hair.matrix_world = s.helm.matrix_world
        if s.tail:                                   # ponytail: blown back at speed, hangs down when she stops
            R = s.helm.matrix_world; q = np.linspace(0, 1, 9); k5 = [0, .25, .5, .75, 1]; sw = .045 * math.sin(t * 5.1) + .025 * math.sin(t * 8.7 + 1); up = .020 * math.sin(t * 7.3) + .012 * math.sin(t * 12.1)
            pa = np.array([[0, -.118, -.060], [0, -.190, -.050], [0, -.262, -.062], [0, -.345, -.128], [0, -.425, -.215]]); pb = np.array([[.03, -.115, -.075], [.085, -.075, -.085], [.112, .010, -.135], [.112, .050, -.235], [.100, .056, -.345]]); pt = pa * (1 - stop) + pb * stop
            cen = np.stack([np.interp(q, k5, pt[:, a]) for a in range(3)], -1); cen[:, 0] += sw * q ** 1.5 * (1 - .8 * stop); cen[:, 2] += up * q * (1 - stop) + .012 * np.sin(q * 3.14) * (1 - stop); rad = np.interp(q, [0, .12, .45, .85, 1], [.020, .040, .050, .038, .008]); an = np.linspace(0, 2 * np.pi, 10, endpoint=False)
            co = cen[:, None] + np.stack([np.cos(an)[None] * rad[:, None], np.sin(an)[None] * rad[:, None] * .75, np.sin(an)[None] * rad[:, None] * .75], -1); s.pony.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); s.pony.data.update(); s.pony.matrix_world = R
for st, tl in ((C.R1, C.T_LIP - 1.15), (C.R2, C.T_LIP - .58)):
    on = np.clip(C.gauss((C.t < 3.2) | ((C.t > 8.2) & (C.t < 10.2)) | ((C.t > 25.2) & (C.t < 27.2)) | ((C.t > 33) & (C.t < 38.6)), 5 * C.QF), 0, 1); st["ped"] = on
    v = np.gradient(st["s"]); st["crank"] = -np.cumsum(v / 1.9 * on) ; k = np.round(st["crank"] / np.pi) * np.pi; lev = C.gauss(1 - on, 6 * C.QF); st["crank"] = st["crank"] * (1 - lev) + k * lev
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
def cmat(name, rough=.75, bump=0.0, spec=.35):
    """colour comes from the mesh itself"""
    m = mat(name, (.5, .5, .5), rough); nt = m.node_tree; at_ = nt.nodes.new("ShaderNodeAttribute"); at_.attribute_name = "col"; b_ = nt.nodes["Principled BSDF"]; nt.links.new(at_.outputs["Color"], b_.inputs["Base Color"]); b_.inputs["Specular IOR Level"].default_value = spec; return m
def paint(o, rgb):
    c_ = o.data.color_attributes.new("col", "FLOAT_COLOR", "POINT"); c_.data.foreach_set("color", np.c_[np.asarray(rgb, np.float32), np.ones(len(rgb), np.float32)].ravel()); return o
def pnoise(p, k, seed):
    """cheap smooth noise at points"""
    r = np.random.default_rng(seed); out = np.zeros(len(p))
    for _ in range(9): w_ = r.normal(0, 1, 3); w_ *= k * r.uniform(.6, 1.5) / np.linalg.norm(w_); out += np.sin(p @ w_ + r.uniform(0, 6.28))
    return out / 2.1
SY = np.array([-.045, -.030, -.010, .012, .035, .058, .078, .094, .106, .114, .119]); ST = np.array([-.004, -.009, -.0165, -.0250, -.0318, -.0365, -.0398, -.0425, -.0460, -.0510, -.0570]); SW = np.array([.056, .053, .045, .035, .0270, .0230, .0209, .0199, .0182, .0150, .0085]); SH = np.array([.09, .09, .085, .075, .066, .058, .052, .046, .038, .028, .012])
def coat(p, seed):
    """his markings on the head: narrow white blaze, white front of the muzzle with grey freckles, the rest black"""
    n_ = pnoise(p, 330, seed); w_ = np.interp(p[:, 1], [.0, .040, .056, .068, .080, .092], [.0036, .0046, .0072, .0120, .0205, .0320]); e_ = C.smooth((w_ + .0022 * n_ - np.abs(p[:, 0])) / .0028 + .5); fr = C.smooth((pnoise(p, 900, seed + 1) - .55) / .25) * C.smooth((np.abs(p[:, 0]) - .007) / .010) * .30
    white = np.array([.50, .50, .495]) * (1 + .12 * pnoise(p, 160, seed + 2))[:, None]; white = white * (1 - fr)[:, None] + np.array([.10, .10, .105]) * fr[:, None]; dark = np.array([.012, .012, .013]) * (1 + .3 * n_)[:, None]; return np.clip(white * e_[:, None] + dark * (1 - e_)[:, None], .004, 1)
NY = np.array([.0940, .0962, .0990, .1030, .1070, .1110, .1145, .1172, .1188, .1192, .1184]); NZ = np.array([-.0432, -.0432, -.0433, -.0437, -.0443, -.0451, -.0467, -.0495, -.0536, -.0585, -.0640]); NW = np.array([.0030, .0066, .0092, .0113, .0124, .0129, .0126, .0116, .0102, .0088, .0070])
def leather():
    """the hairless black end of the nose as he sees it from behind: wide, low, rounded shoulders, a fine groove in the middle, the wings of the nostrils left and right"""
    m_ = 60; q = np.linspace(0, len(NY) - 1, m_); f_ = lambda A_: np.interp(q, np.arange(len(NY)), A_); k_ = np.hanning(9)[1:-1]; k_ /= k_.sum(); sm_ = lambda a: np.convolve(np.pad(a, 3, mode="edge"), k_, mode="valid"); y, z, w = sm_(f_(NY)), sm_(f_(NZ)), sm_(f_(NW)); u = np.linspace(-1.0, 1.0, 49); rows = []
    for i in range(m_):
        x = w[i] * u; on = float(np.clip((y[i] - .102) / .006, 0, 1)); wing = .0004 * np.exp(-((np.abs(u) - .80) / .16) ** 2) * on; zz = z[i] - .0043 * np.abs(u) ** 2.7 - .0010 * np.exp(-(x / .0011) ** 2) * on + wing
        top = np.stack([x, np.full(49, y[i]) - .0022 * np.abs(u) ** 2.5 * float(np.clip((y[i] - .110) / .006, 0, 1)), zz], 1)
        sk = lambda sg: np.stack([np.array([sg * (w[i] + .0009 * math.sin(math.pi * min(k / 4, 1))) for k in range(1, 6)]), np.full(5, top[-1, 1]), np.array([zz[-1] - .0022 * k for k in range(1, 6)])], 1); rows.append(np.concatenate([sk(-1)[::-1], top, sk(1)]))
    V = np.concatenate(rows); c = 59; F = np.array([[i * c + j, (i + 1) * c + j, (i + 1) * c + j + 1, i * c + j + 1] for i in range(m_ - 1) for j in range(c - 1)]); return add("Nose leather", V, F, mat("nosepad", (.0070, .0068, .0072), .60), True)
class Snout:
    """the bridge of his nose as he sees it: from behind and above, running away from the eyes and down"""
    def __init__(s):
        r = np.random.default_rng(12); y_ = np.linspace(SY[0], SY[-1], 60); an = np.linspace(0, 2 * np.pi, 64, endpoint=False); ip = lambda A_: np.interp(y_, SY, A_)
        pw = lambda v_, e_: np.sign(v_) * np.abs(v_) ** e_; hw, hg, tp_ = ip(SW), ip(SH), ip(ST); X = hw[:, None] * pw(np.cos(an), .85)[None]; Z = (tp_ - hg / 2)[:, None] + (hg / 2)[:, None] * pw(np.sin(an), .9)[None]; V = np.stack([X, np.repeat(y_[:, None], 64, 1), Z], -1).reshape(-1, 3)
        F = np.array([[i * 64 + j, i * 64 + (j + 1) % 64, (i + 1) * 64 + (j + 1) % 64, (i + 1) * 64 + j] for i in range(59) for j in range(64)]); s.skin = paint(add("Snout", V, F[:, ::-1], cmat("snoutskin", .9)), coat(V, 5) * .8)
        # short fur lying backwards, longer towards the cheeks
        n = 60000; k = r.integers(0, len(F), n); up_ = V[F].mean(1)[:, 2] > np.interp(V[F].mean(1)[:, 1], SY, ST - SH * .75); k = r.choice(np.where(up_)[0], n); a_, b_ = r.random(n)[:, None], r.random(n)[:, None]; q = V[F[k]]; p = (q[:, 0] * (1 - a_) + q[:, 1] * a_) * (1 - b_) + (q[:, 3] * (1 - a_) + q[:, 2] * a_) * b_
        nm = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]); nm /= np.linalg.norm(nm, axis=1)[:, None]; c0 = np.stack([0 * p[:, 0], p[:, 1], np.interp(p[:, 1], SY, ST - SH / 2)], 1); nm *= np.sign((nm * (p - c0)).sum(1))[:, None]
        L = np.interp(p[:, 1], [-.04, .02, .06, .117], [.020, .015, .0090, .0050])[:, None] * r.uniform(.7, 1.3, n)[:, None]; d = np.array([0, -1.0, 0]) + nm * r.uniform(.22, .55, n)[:, None] + r.normal(0, .16, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; sd = np.cross(d, nm); sd /= np.linalg.norm(sd, axis=1)[:, None]; w_ = .00028
        nw_ = np.interp(p[:, 1], NY[:9], NW[:9], left=-1.0); L = L * np.where((np.abs(p[:, 0]) < nw_ + .0002) & (p[:, 1] < .1185), 0.0, 1.0)[:, None] * np.interp(p[:, 1], [.070, .096], [1.0, .55])[:, None]          # no hair on the leather, very short hair beside it
        B = np.stack([p - sd * w_, p + sd * w_, p + d * L], 1).reshape(-1, 3); s.fur = paint(add("Snout fur", B, np.arange(3 * n).reshape(-1, 3), cmat("snoutfur", .55)), np.repeat(coat(p, 5) * r.uniform(.75, 1.2, n)[:, None], 3, 0))
        s.pad = leather()
        nt = MATS["nosepad"].node_tree; nt.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .24; tx = nt.nodes.new("ShaderNodeTexVoronoi"); tx.inputs["Scale"].default_value = 900; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], tx.inputs["Vector"]); bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Distance"].default_value = .0004; bu.inputs["Strength"].default_value = .6; nt.links.new(tx.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
        s.obs = [s.skin, s.fur, s.pad]
    def pose(s, i):
        H = Matrix.Translation(Vector(C.eye[i])) @ Matrix(C.cam_rot[i].tolist()).to_4x4() @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Rotation(float(C.nose_y[i]), 4, "Z") @ Matrix.Rotation(float(C.nose_p[i]), 4, "X") @ Matrix.Rotation(float(C.nose_r[i]), 4, "Y")
        for o in s.obs: o.matrix_world = H
def frozen(meta, name, m):
    """a soft body turned into a plain mesh once"""
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(meta.ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.materials.clear(); me.materials.append(m); o = bpy.data.objects.new(name, me); col.objects.link(o); bpy.data.objects.remove(meta.ob); return o
def vco(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float)
def speck(p, seed, black_to=None, mud=0.0, ramp=None):
    """dirty white leg with small dark spots, splashed with wet mud; black_to: the upper part is black down to this place"""
    sp = C.smooth((pnoise(p, 420, seed) - .62) / .16) * .85; c_ = np.array([.200, .192, .176]) * (1 + .16 * pnoise(p, 120, seed + 1))[:, None]; c_ = c_ * (1 - sp)[:, None] + np.array([.035, .034, .035]) * sp[:, None]
    if black_to is not None: k = C.smooth((black_to + .012 * pnoise(p, 160, seed + 4) - p[:, 1]) / .014 + .5)[:, None]; c_ = c_ * (1 - k) + np.array([.013, .013, .014]) * k
    if ramp is not None: q = C.smooth((pnoise(p, 75, seed + 7) + .5 * pnoise(p, 210, seed + 8) + ramp) / .45 + .5)[:, None] * mud; c_ = c_ * (1 - q) + np.array([.066, .048, .034]) * (1 + .25 * pnoise(p, 300, seed + 9))[:, None] * q
    return np.clip(c_, .004, 1)
def pelt(ob, name, n, Lf, cf, seed, clump=.62, wid=.00042, tilt=(.16, .46)):
    """short wet fur on a leg: the hairs lie towards the toes and stick together in small tufts"""
    from mathutils.kdtree import KDTree
    r = np.random.default_rng(seed); me = ob.data; me.calc_loop_triangles(); T_ = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T_); T_ = T_.reshape(-1, 3); v = vco(ob); A_, B_, C_ = v[T_[:, 0]], v[T_[:, 1]], v[T_[:, 2]]; N_ = np.cross(B_ - A_, C_ - A_)
    if (A_ * np.cross(B_, C_)).sum() < 0: N_ = -N_
    ar = np.linalg.norm(N_, axis=1); N_ = N_ / (ar[:, None] + 1e-15); k = r.choice(len(T_), n, p=ar / ar.sum()); a, b = r.random(n), r.random(n); fl = a + b > 1; a[fl], b[fl] = 1 - a[fl], 1 - b[fl]; p = A_[k] + (B_ - A_)[k] * a[:, None] + (C_ - A_)[k] * b[:, None]; nm = N_[k]
    y = np.tile([0, 1.0, -.10], (n, 1)); t = y - nm * (y * nm).sum(1)[:, None]; t += np.array([0, .05, -.25]) * (1 - np.linalg.norm(t, axis=1))[:, None]; t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; d = t + nm * r.uniform(*tilt, n)[:, None] + r.normal(0, .13, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; L = Lf(p, nm) * r.uniform(.65, 1.25, n); tip = p + d * L[:, None]
    m = max(n // 15, 1); kd = KDTree(m)
    for i in range(m): kd.insert(p[i], i)
    kd.balance(); ce = np.array([kd.find(q)[1] for q in p]); w = (clump * r.uniform(.6, 1.0, n))[:, None]; tip = tip * (1 - w) + (p[ce] + d[ce] * L[ce][:, None] * 1.05) * w; e = tip - p; sd = np.cross(e, nm); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-12
    B = np.stack([p - sd * wid, p + sd * wid, tip], 1).reshape(-1, 3); c = cf(p) * r.uniform(.70, 1.22, n)[:, None] * r.uniform(.80, 1.10, m)[ce][:, None]; return paint(add(name, B, np.arange(3 * n).reshape(-1, 3), cmat("legfur2", .50)), np.clip(np.repeat(c, 3, 0), .004, 1))
def ballmesh(c, rad, turn=0.0, nu=22, nv=14):
    u = np.linspace(0, 2 * np.pi, nu, endpoint=False); w = np.linspace(0, np.pi, nv); P = np.stack([np.sin(w)[:, None] * np.cos(u), np.cos(w)[:, None] * np.ones(nu), np.sin(w)[:, None] * np.sin(u)], -1).reshape(-1, 3) * np.array(rad); q = P.copy(); q[:, 0] = P[:, 0] * math.cos(turn) + P[:, 1] * math.sin(turn); q[:, 1] = -P[:, 0] * math.sin(turn) + P[:, 1] * math.cos(turn)
    F = np.array([[i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j] for i in range(nv - 1) for j in range(nu)]); return q + np.array(c), F
TOES = ((-.0212, -.0050, -.16), (-.0078, .0062, -.04), (.0078, .0062, .04), (.0212, -.0050, .16))
def legcoat(p, seed, black_to, mud, ramp):
    """white with small dark flecks, dirty; black_to: the upper part is black down to this place"""
    sp = C.smooth((pnoise(p, 700, seed) - 1.28) / .14) * .82; c_ = np.array([.215, .206, .188]) * (1 + .13 * pnoise(p, 120, seed + 1))[:, None]; c_ = c_ * (1 - sp)[:, None] + np.array([.030, .029, .030]) * sp[:, None]
    if black_to is not None: k = C.smooth((black_to + .010 * pnoise(p, 160, seed + 4) - p[:, 1]) / .018 + .5)[:, None]; c_ = c_ * (1 - k) + np.array([.012, .012, .013]) * k
    q = C.smooth((pnoise(p, 75, seed + 7) + .5 * pnoise(p, 210, seed + 8) + ramp) / .55 + .5)[:, None] * mud; return np.clip(c_ * (1 - q) + np.array([.078, .058, .041]) * (1 + .25 * pnoise(p, 300, seed + 9))[:, None] * q, .004, 1)
class Legs:
    """his own front legs as rigid pieces with fur: forearm, foot with four toes and claws"""
    def __init__(s):
        s.p = {}; J_ = C.LEGS["Left"]; la, lp = float(np.median(np.linalg.norm(J_[:, 2] - J_[:, 1], axis=1))), float(np.median(np.linalg.norm(J_[:, 3] - J_[:, 2], axis=1))); s.la, s.lp = la, lp; print("forearm %.3f foot %.3f" % (la, lp), flush=True)
        for sd in ("Left", "Right"):
            hi = 9 if sd == "Right" else 0; bt = la * .84 if sd == "Right" else None; ca = lambda p, hi=hi, bt=bt: legcoat(p, 21 + hi, bt, .60, -1.10 + 1.0 * p[:, 1] / la); cf_ = lambda p, hi=hi: legcoat(p, 33 + hi, None, .80, -.35 + .95 * np.clip(p[:, 1] / lp, 0, 1.2))
            m = Meta("ArmMeta" + sd, mat("coat", (.03, .03, .032)), .0055); m.begin(); m.cap((0, 0, 0), (0, la * .55, .002), .0255); m.cap((0, la * .45, 0), (0, la, 0), .0165); m.ell((0, la * .30, -.014), .016, .070, .018); a_ = frozen(m, "Forearm" + sd, cmat("legfur", .8)); paint(a_, ca(vco(a_)) * .62)
            ha = pelt(a_, "Forearm hair" + sd, 26000, lambda p, nm: .011 + .026 * C.smooth((-nm[:, 2] + .15) / .8) * C.smooth((p[:, 1] / la - .02) / .2) * C.smooth((1.0 - p[:, 1] / la) / .3), ca, 5 + hi)
            m = Meta("FootMeta" + sd, mat("coat", (.03, .03, .032)), .0040); m.begin(); m.cap((0, 0, 0), (0, lp * .58, .001), .0155); m.ell((0, lp * .76, -.002), .0245, .027, .0150); f0 = frozen(m, "FootBase" + sd, cmat("legfur", .8)); me0 = f0.data; me0.calc_loop_triangles(); tr = np.array([t_.vertices[:] for t_ in me0.loop_triangles]); fq = np.c_[tr, tr[:, 2]]
            v, f = join([(vco(f0), fq)] + [ballmesh((x_, lp * .985 + g_, -.0015), (.0092, .0188, .0112), tn) for x_, g_, tn in TOES]); bpy.data.objects.remove(f0); f_ = add("Foot" + sd, v, f, cmat("legfur", .8)); paint(f_, cf_(v) * .62)
            hf = pelt(f_, "Foot hair" + sd, 22000, lambda p, nm: .0075 + .0045 * C.smooth((lp * .75 - p[:, 1]) / .03), cf_, 6 + hi, wid=.00034, tilt=(.10, .36))
            cl = join([tube((x_ + .3 * tn * .018, lp * .985 + g_ + .0150, .0015), (x_ + tn * .026, lp * .985 + g_ + .0285, -.0070), .0030, .0007, 7) for x_, g_, tn in TOES]); k_ = add("Claws" + sd, *cl, mat("claw", (.018, .016, .015), .32), True)
            for o in (a_, f_):
                for q_ in o.data.polygons: q_.use_smooth = True
            s.p[sd] = ((a_, ha), (f_, k_, hf))
        s.obs = [o for v_ in s.p.values() for w_ in v_ for o in w_]
    def pose(s, i):
        rx = C.RGT(np.array([C.body_h[i]]))[0]
        for sd, (up_, dn_) in s.p.items():
            E, W, T_ = C.LEGS[sd][i, 1:4]
            for obs, p, q, L in ((up_, E, W, s.la), (dn_, W, T_, s.lp)):
                y_ = (q - p); n_ = np.linalg.norm(y_); y_ = y_ / n_; z_ = np.cross(rx, y_); z_ /= np.linalg.norm(z_); x_ = np.cross(y_, z_); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x_, y_ * n_ / L, z_, p
                for o in obs: o.matrix_world = Matrix(m.tolist())
class Drops:
    def __init__(s, kind, m):
        s.kind = kind; n = len(C.SPRAY[kind][0]); s.v = .58 * np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]]); f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        s.o = add("Drops " + kind, np.zeros((n * 6, 3)), (f[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 3), m, True)
    def pose(s, i):
        x, r = C.drops(s.kind, C.tau[i]); v = C.drops(s.kind, C.tau[i] - .012)[0]; d = np.where(np.abs(x - v) < 1, x - v, 0); co = x[:, None] + s.v[None] * r[:, None, None]
        co[:, 5] -= d * np.minimum(.9, 2.2 * r / np.maximum(np.linalg.norm(d, axis=1), 1e-9))[:, None]; s.o.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); s.o.data.update()
y, b = Rider("Yellow", (.72, .50, .02), (.03, .03, .03), (.085, .042, .018), False), Rider("Blue", (.02, .14, .55), (.75, .75, .75), (.66, .46, .17), True)
_had = set(o.name for o in bpy.data.objects)
import dog4; D3 = dog4.Dog3(col); dg = D3; sn = Snout(); lg = Legs(); dp = Drops("paw", mat("muddrop", (.050, .038, .029), .30))
if A.nodog:
    for o in bpy.data.objects:
        if o.name not in _had: o.hide_render = True

if A.nat and A.farf > 0:          # the wood goes on: 70 m more trees around the modelled piece
    _r = np.random.default_rng(4242); _lo, _hi = lo[:2] - 72, hi[:2] + 72; _p = _r.uniform(_lo, _hi, (60000, 2)); _in = ((_p > lo[:2] + 2) & (_p < hi[:2] - 2)).all(1); _p = _p[~_in]; _c, _k = {}, []
    for q_ in _p:
        i_, j_ = int(q_[0] // 3.4), int(q_[1] // 3.4)
        if any((q_[0] - o_[0]) ** 2 + (q_[1] - o_[1]) ** 2 < 3.4 ** 2 for a_ in (-1, 0, 1) for b_ in (-1, 0, 1) for o_ in _c.get((i_ + a_, j_ + b_), ())): continue
        _c.setdefault((i_, j_), []).append(q_); _k.append(q_)
    _p = np.array(_k); _z = ground(_p)[0]; _s = np.exp(_r.normal(-.36, .30, len(_p))).clip(.4, 1.4); _y = _r.uniform(0, 6.28, len(_p)); _t = _r.normal(0, .02, (len(_p), 2)); _P3 = np.c_[_p, _z]
    for k in range(3):
        m = np.arange(len(_p)) % 3 == k; trunks30("Far trunks%d" % k, 60 + k, _P3[m], _y[m], _s[m], _t[m]); o_ = inst("Far boughs%d" % k, fir30(70 + k, 4.5, 38, 3.0, 24, 5, 8, 5, 14.0, 5), MATS["needles"], _P3[m], _y[m], np.maximum(_s[m], .6), _t[m])
    _gx, _gy = np.meshgrid(np.arange(_lo[0], _hi[0], 4.0), np.arange(_lo[1], _hi[1], 4.0), indexing="ij"); _G = np.stack([_gx.ravel(), _gy.ravel()], 1); _gz = ground(_G)[0] - .35; _ix = np.arange(len(_G)).reshape(_gx.shape); add("Far floor", np.c_[_G, _gz], np.stack([_ix[:-1, :-1], _ix[1:, :-1], _ix[1:, 1:], _ix[:-1, 1:]], -1).reshape(-1, 4), MATS["floor"], True)
    _q = _r.uniform(_lo, _hi, (26000, 2)); _in = ((_q > lo[:2] + 4) & (_q < hi[:2] - 4)).all(1); _q = _q[~_in]; _qz = ground(_q)[0]
    for k in range(3):
        m = np.arange(len(_q)) % 3 == k; inst("Far ferns%d" % k, frond_fern(300 + k, 11, 12), nmat("fern", [(.014, .030, .009), (.030, .066, .016), (.052, .088, .024)], .7, .6, 7.), np.c_[_q[m], _qz[m] - .2], _r.uniform(0, 6.28, m.sum()), _r.uniform(.8, 1.7, m.sum()))
    print("far trees %d far ferns %d" % (len(_p), len(_q)), flush=True)
if A.nat:
    def brighter(nm, k_, moss=0.0):
        m = MATS.get(nm)
        if m is None: return
        nt = m.node_tree; b_ = nt.nodes["Principled BSDF"].inputs["Base Color"]
        if not b_.links: b_.default_value = tuple(min(1, x_ * k_) for x_ in b_.default_value[:3]) + (1,); return
        src_ = b_.links[0].from_socket; to = [l_.to_socket for l_ in nt.links if l_.from_socket == src_]; v_ = nt.nodes.new("ShaderNodeVectorMath"); v_.operation = "SCALE"; v_.inputs["Scale"].default_value = k_; nt.links.new(src_, v_.inputs[0]); o_ = v_.outputs[0]
        if moss:
            g_ = nt.nodes.new("ShaderNodeNewGeometry"); n_ = nt.nodes.new("ShaderNodeTexNoise"); n_.inputs["Scale"].default_value = 1.1; n_.inputs["Detail"].default_value = 7; n_.inputs["Roughness"].default_value = .68; nt.links.new(g_.outputs["Position"], n_.inputs["Vector"]); r_ = nt.nodes.new("ShaderNodeMapRange"); r_.inputs["From Min"].default_value = .52; r_.inputs["From Max"].default_value = .66; r_.inputs["To Max"].default_value = moss; nt.links.new(n_.outputs[0], r_.inputs["Value"])
            x_ = nt.nodes.new("ShaderNodeMix"); x_.data_type = "VECTOR"; nt.links.new(r_.outputs[0], x_.inputs["Factor"]); nt.links.new(o_, x_.inputs[4]); x_.inputs[5].default_value = (.045, .068, .018); o_ = x_.outputs[1]
        for t_ in to: nt.links.new(o_, t_)
    KA = float(os.environ.get("ALB", 1.7))
    for nm in list(MATS):
        if nm in ("floor", "needles", "needles2", "litter", "clod", "deadwood", "lowgreen", "root", "trailmud", "roadmud", "firtwig", "log", "mosslog", "fern", "bracken", "cedar", "cutwood") or nm.startswith(("scan_fern", "scan_shrub", "scan_fir", "wetleaf")): brighter(nm, KA)
    brighter("bark", KA * 1.05, .75)
    for nm, m in MATS.items():
        b_ = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
        if b_ and not b_.inputs["Specular IOR Level"].links and abs(b_.inputs["Specular IOR Level"].default_value - .5) < 1e-4 and nm.startswith(("lowgreen", "sorrel", "grass30", "fern", "bracken", "needle", "twigbed", "dead", "litter", "floor", "firtwig", "root", "boughwood", "clod", "scan_", "salal", "huck", "pebble", "rock")): b_.inputs["Specular IOR Level"].default_value = .32 if nm.startswith(("pebble", "rock", "root")) else .24 if nm.startswith("scan_") else .16
# ------------------------------------------------------------------ light, camera, drawing
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.88, .94, 1.0, 1); w.node_tree.nodes["Background"].inputs[1].default_value = A.sky
if A.nat:
    nt = w.node_tree; N = nt.nodes.new; L = nt.links.new; bg = nt.nodes["Background"]; tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sp.inputs[0])
    def ma(op, a_, b_=None, c_=None):
        q = N("ShaderNodeMath"); q.operation = op
        for i_, v_ in enumerate((a_, b_, c_)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): q.inputs[i_].default_value = v_
            else: L(v_, q.inputs[i_])
        return q.outputs[0]
    def noi(s_, d_, st=(1, 1, 1)):
        mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = st; L(tc.outputs["Generated"], mp.inputs["Vector"]); t_ = N("ShaderNodeTexNoise"); t_.inputs["Scale"].default_value = s_; t_.inputs["Detail"].default_value = d_; L(mp.outputs[0], t_.inputs["Vector"]); return t_.outputs[0]
    z_ = sp.outputs[2]; over = ma("MULTIPLY", ma("MULTIPLY_ADD", ma("MAXIMUM", z_, 0.0), 2.0, 1.0), A.sky / 3)          # overcast sky: three times brighter overhead than at the horizon
    edge = ma("MULTIPLY_ADD", noi(5.0, 6), .34, .06); edge = ma("ADD", edge, ma("MULTIPLY", noi(42.0, 3), .10)); mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L(ma("SUBTRACT", z_, edge), mr.inputs["Value"]); mr.inputs["From Min"].default_value = -.035; mr.inputs["From Max"].default_value = .05          # tree tops far away
    fo = ma("MULTIPLY", ma("MULTIPLY_ADD", noi(26.0, 4, (1, 1, .12)), 1.5, .30), A.horizon * A.sky)          # trunks and boughs far away, seen through thin air
    c1 = N("ShaderNodeCombineColor"); c2 = N("ShaderNodeCombineColor")
    for i_, (u1, u2) in enumerate(zip((.90, .95, 1.0), (.80, .98, .78))): L(ma("MULTIPLY", over, u1), c1.inputs[i_]); L(ma("MULTIPLY", fo, u2), c2.inputs[i_])
    mi = N("ShaderNodeMix"); mi.data_type = "RGBA"; L(mr.outputs[0], mi.inputs["Factor"]); L(c2.outputs[0], mi.inputs[6]); L(c1.outputs[0], mi.inputs[7]); L(mi.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.0
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = .0; sun.data.angle = 1.2; col.objects.link(sun); sun.rotation_euler = (math.radians(52), 0, math.radians(-68))
GAP = []; GE = float(os.environ.get("GAPW", 20)) * A.sky
for _j in (732, 740, 748, 756, 764):
    _i = int(_j * C.QF); _e = np.array(C.eye[_i]); _l = bpy.data.lights.new("Gap%d" % _j, "AREA"); _l.shape = "DISK"; _l.size = 5.0; _l.energy = 0; _l.color = (.90, .96, 1.0); _o = bpy.data.objects.new("Gap%d" % _j, _l); col.objects.link(_o); _o.location = (float(_e[0]), float(_e[1]), float(_e[2]) + 6.0); _o.visible_camera = False; _o.visible_glossy = False; GAP.append(_l)
cam = bpy.data.objects.new("Eyes", bpy.data.cameras.new("Eyes")); cam.data.lens = 17.5; cam.data.clip_start = .012; cam.data.clip_end = 400; col.objects.link(cam); sc.camera = cam
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = map(int, A.size.split("x")); r.resolution_percentage = 100; r.use_persistent_data = True; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93
c = sc.cycles; c.device = "CPU" if A.cpu else "GPU"; c.samples = A.spp; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = not A.cpu; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.use_animated_seed = True
pf = bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type = "OPTIX"; pf.get_devices()
for d in pf.devices: d.use = d.type == "OPTIX"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = A.ev
if A.exr: r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "16"; r.image_settings.exr_codec = "DWAA"
if A.nat: c.max_bounces = 7; c.diffuse_bounces = 4; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6
if A.nat and os.environ.get("LIGHT", "sun") != "old": exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "light30.py"), encoding="utf-8").read(), "light30.py", "exec"))          # the light after the rain, room between the trees
def state(i):
    t = C.t[i]; i24 = i / C.QF
    for _z, _k in WAVES: _z.inputs["W"].default_value = float(C.tau[i]) * _k
    pud_pose(float(C.tau[i]))
    if A.open:
        k_ = float(C.smooth((i24 - 412) / 14) * (1 - C.smooth((i24 - 625) / 30)))
        for st, dx in ((C.R1, -.45), (C.R2, .25)):
            if "p0" not in st: st["p0"] = np.array(st["p"], float).copy(); st["p"] = np.array(st["p"], float)
            h_ = float(st["h"][i]); st["p"][i] = st["p0"][i] + np.array([math.cos(h_), math.sin(h_), 0]) * dx * k_
    lk = float(C.smooth((t - .15) / .35) * (1 - C.smooth((t - 1.55) / .45))); stop = float(C.smooth((t - 40.4) / .7)); rc = float(C.smooth((t - 42.5) / .8)); scr = .025 * math.sin((t - 43) * 11) * rc
    tgt = C.eye[i] + np.array([0, 0, .105]) + C.FWD(np.array([C.yaw[i]]))[0] * -.03 + np.array([scr, 0, 0])
    y.pose(i, C.R1, look=lk - .30 * stop, stop=stop, reach=rc, target=tgt, t=t, ped=float(C.R1["ped"][i])); b.pose(i, C.R2, look=.33 * float(C.smooth((t - 40.8) / .7)), stop=float(C.smooth((t - 40.8) / .7)), t=t, ped=float(C.R2["ped"][i]))
    own = bool(np.linalg.norm(np.array(C.cam_pos[i]) - np.array(C.eye[i])) < .060)
    dp.pose(i)
    if own: sn.pose(i); lg.pose(i)
    else: Q_, M_ = D3.air(float(C.PH[i]), float(C.U_AIR[i])); D3.pose(Q_, M_, C.leap_frame(i))
    if own != getattr(dg, "own", None):
        dg.own = own
        for o in D3.obs: o.hide_render = own or A.nodog
        for o in sn.obs + lg.obs: o.hide_render = not own or A.nodog or A.noown
    if A.open: sc.view_settings.exposure = A.ev + (0 if A.nat else 1.0) * float(C.smooth((i24 - 645) / 50) * (1 - C.smooth((i24 - 765) / 40)))      # the eyes get used to the dark of the thicket
    for _l in GAP: _l.energy = (0 if A.nat else GE) * max(1e-4, float(C.smooth((i24 - 727) / 16) * (1 - C.smooth((i24 - 757) / 16))))
    m = np.eye(4); m[:3, :3] = C.cam_rot[i]; m[:3, 3] = C.cam_pos[i]; cam.matrix_world = Matrix(m.tolist()); cam.data.lens = float(C.lens[i]); nr_ = float(np.linalg.norm(np.array(C.cam_pos[i]) - np.array(C.eye[i]))) < .45; cam.data.dof.use_dof = own or nr_; cam.data.dof.focus_distance = 7.0; cam.data.dof.aperture_fstop = cam.data.lens / (2 * (A.pupil if own else .55))          # hairs right in front of the lens are out of focus
if __name__ == "__main__":
    f0, f1 = (list(map(int, A.frames.split("-"))) * 2)[:2]; os.makedirs(A.out, exist_ok=True); t0 = time.time()
    print("BUILT trees %d ferns %d" % (len(trees), len(fp)), flush=True)
    for f in range(f0, f1 + 1, A.step):
        state(f - 1); r.filepath = "%s/%04d.%s" % (A.out, f, "exr" if A.exr else "jpg"); bpy.ops.render.render(write_still=True)
    n = len(range(f0, f1 + 1, A.step)); print("DRAWN %d pictures, %.2f s each" % (n, (time.time() - t0) / n), flush=True)
    if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
