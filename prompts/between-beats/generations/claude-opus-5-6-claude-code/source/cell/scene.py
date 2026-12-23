"""Inside the white cell. Unit: 10 nanometres. Meshes come from mol.py and big.py (assets/cell)."""
import bpy, math, os, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look, zoom
UNIT = 1e-8
A = "/root/work/beats/assets/cell"; KEY = zoom.KEY
F = lambda t: zoom.distance(t) / UNIT
LATE = 1412          # not earlier: hiding them changes the light on the wall
RN, CN = 300.0, np.array([0, 0, -288.0])
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

STAR = np.array([-6.0, -9.5, 70.0]); AX = np.array([1, .07, .10]); AX /= np.linalg.norm(AX)      # the hero's cable

def focus(t):
    """our own layer's focus: a little in front of the target at first, on the walker from 19.3 s, then the gate until its rim passes"""
    d = zoom.distance(t) / UNIT; far = .62 * d; k = float(sm(18.7, 19.6, t)); g = float(sm(21.0, 21.8, t)); e = float(sm(22.9, 23.4, t)); walk = d - 68; ring = max(d - 13, 3); f = far * (1 - k) + max(walk, 20) * k; f = f * (1 - g) + ring * g; return (f * (1 - e) + d * e) * UNIT

def opening(t):
    """radius / distance to the target: a bit deeper focus than elsewhere, so that the crowd reads"""
    d = zoom.distance(t) / UNIT; return .0065 - .003 * float(sm(21.0, 22.5, t))

# ------------------------------------------------------------------ helpers
def mesh(name, v, f, attrs={}, smooth=True):
    m = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); m.vertices.add(len(v)); m.vertices.foreach_set("co", v.ravel()); k = f.shape[1]
    m.loops.add(f.size); m.loops.foreach_set("vertex_index", f.ravel()); m.polygons.add(len(f)); m.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32))
    m.update(calc_edges=True); m.polygons.foreach_set("use_smooth", np.full(len(f), smooth))
    for n, a in attrs.items():
        a = np.asarray(a); kind = "INT" if a.dtype.kind == "i" else "FLOAT_VECTOR" if a.ndim == 2 else "FLOAT"; at = m.attributes.new(n, kind, "POINT"); at.data.foreach_set("vector" if a.ndim == 2 else "value", a.astype(np.int32 if kind == "INT" else np.float32).ravel())
    return m

def obj(m, mat=None, coll=None):
    o = bpy.data.objects.new(m.name, m); (coll or bpy.context.scene.collection).objects.link(o)
    if mat: m.materials.append(mat)
    return o

def load(n, scale=1.0):
    z = np.load(f"{A}/{n}.npz"); at = {k: z[k] for k in ("cav", "part") if k in z}; m = mesh(n, z["v"] * scale, z["f"], at)
    if "no" in z: m.normals_split_custom_set_from_vertices(z["no"])      # tiles: normals of the uncut surface, so that the joints do not show
    return m

def group_of(name, meshes, mats):
    c = bpy.data.collections.new(name)
    for i, (m, ma) in enumerate(zip(meshes, mats)):
        o = bpy.data.objects.new(f"{name}{i:02d}", m); c.objects.link(o)
        if not m.materials: m.materials.append(ma)
    return c

def euler_from(z, x):
    """rotations (n,3) xyz euler with local z along z and local x near x"""
    z = z / np.linalg.norm(z, axis=1)[:, None]; x = x - z * (x * z).sum(1)[:, None]; x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(z, x)
    return np.stack([np.arctan2(y[:, 2], z[:, 2]), np.arctan2(-x[:, 2], np.hypot(y[:, 2], z[:, 2])), np.arctan2(x[:, 1], x[:, 0])], 1)

def rnd_dirs(r, n):
    v = r.normal(size=(n, 3)); return v / np.linalg.norm(v, axis=1)[:, None]

def scatter(name, coll, P, rot, idx, scale, tint, amp=.3, freq=1.7, speed=.5, spin=.25, sway=0.0):
    """copies on points, each with its own quiet restlessness. sway: a slow common movement of neighbours"""
    n = len(P); scale = np.broadcast_to(scale, n); amp = np.broadcast_to(amp, n)
    me = mesh(name, P, np.zeros((0, 3), int), dict(rot=np.asarray(rot, np.float32), pick=np.asarray(idx).astype(np.int32), size=np.array(scale, np.float32), tint=np.asarray(tint, np.float32), amp=np.array(amp, np.float32), id=np.arange(n, dtype=np.int32)))
    o = obj(me); g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = g.nodes, g.links; a = N.new("NodeGroupInput"); z = N.new("NodeGroupOutput")
    def att(n, t="FLOAT"):
        q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = t; q.inputs[0].default_value = n; return q.outputs[0]
    T = N.new("GeometryNodeInputSceneTime").outputs["Seconds"]; pos = N.new("GeometryNodeInputPosition").outputs[0]
    def noise(fr, sp, w0):
        q = N.new("ShaderNodeTexNoise"); q.noise_dimensions = "4D"; q.inputs["Scale"].default_value = fr; q.inputs["Detail"].default_value = 1.0; m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY_ADD"; m.inputs[1].default_value = sp; m.inputs[2].default_value = w0
        L.new(T, m.inputs[0]); L.new(m.outputs[0], q.inputs["W"]); L.new(pos, q.inputs["Vector"]); s = N.new("ShaderNodeVectorMath"); s.operation = "SUBTRACT"; s.inputs[1].default_value = (.5, .5, .5); L.new(q.outputs["Color"], s.inputs[0]); return s.outputs[0]
    def mul(v, k):
        s = N.new("ShaderNodeVectorMath"); s.operation = "SCALE"; L.new(v, s.inputs[0])
        if isinstance(k, float): s.inputs["Scale"].default_value = k
        else: L.new(k, s.inputs["Scale"])
        return s.outputs[0]
    def add(x, y):
        s = N.new("ShaderNodeVectorMath"); L.new(x, s.inputs[0]); L.new(y, s.inputs[1]); return s.outputs[0]
    off = mul(mul(noise(freq, speed, 3.0), 4.0), att("amp"))
    if sway: off = add(off, mul(noise(.0032, .16, 40.0), sway * 4.0))
    sp = N.new("GeometryNodeSetPosition"); L.new(a.outputs[0], sp.inputs[0]); L.new(off, sp.inputs["Offset"])
    ip = N.new("GeometryNodeInstanceOnPoints"); ci = N.new("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = coll; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True
    L.new(sp.outputs[0], ip.inputs["Points"]); L.new(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True; L.new(att("pick", "INT"), ip.inputs["Instance Index"])
    e = N.new("FunctionNodeEulerToRotation"); L.new(add(att("rot", "FLOAT_VECTOR"), mul(noise(freq * 1.3, speed * .8, 90.0), spin * 4.0)), e.inputs[0]); L.new(e.outputs[0], ip.inputs["Rotation"]); L.new(att("size"), ip.inputs["Scale"]); L.new(ip.outputs[0], z.inputs[0])
    o.modifiers.new("copies", "NODES").node_group = g; return o

_path = None
def seen(P, size, least=1.3):
    """which copies are ever in the picture on our stretch and bigger than `least` pixels there (2560 wide). The same answer for every run"""
    global _path
    if _path is None: _path = [np.linalg.inv(zoom.matrix(f / 60, UNIT)) for f in range(978, 1409, 6)]
    P = np.asarray(P, float); size = np.broadcast_to(size, len(P)); ok = np.zeros(len(P), bool); big = np.zeros(len(P))
    for m in _path:
        q = P @ m[:3, :3].T + m[:3, 3]; d = -q[:, 2]; pad = size + .02 * np.abs(d); i = (d > .5) & (np.abs(q[:, 0]) < .5625 * d + pad) & (np.abs(q[:, 1]) < .3165 * d + pad); px = np.where(i, 2 * size / (1.125 * np.maximum(d, 1)) * 2560, 0); big = np.maximum(big, px)
    return big > least, big

def behind_skin(q, pad=4):
    """not inside the sac we came in"""
    return q[:, 2] < 292 + (q[:, 0] ** 2 + q[:, 1] ** 2) / 330 - pad

_still = {}
def place(coll):
    """copies that never change against their own object: only the object moves"""
    if coll.name in _still: return _still[coll.name]
    g = bpy.data.node_groups.new("still " + coll.name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = g.nodes, g.links; a = N.new("NodeGroupInput"); z = N.new("NodeGroupOutput")
    def att(n, t="FLOAT"):
        q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = t; q.inputs[0].default_value = n; return q.outputs[0]
    ip = N.new("GeometryNodeInstanceOnPoints"); ci = N.new("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = coll; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True; e = N.new("FunctionNodeEulerToRotation"); L.new(att("rot", "FLOAT_VECTOR"), e.inputs[0]); L.new(a.outputs[0], ip.inputs["Points"]); L.new(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True
    L.new(att("pick", "INT"), ip.inputs["Instance Index"]); L.new(e.outputs[0], ip.inputs["Rotation"]); L.new(att("size"), ip.inputs["Scale"]); L.new(ip.outputs[0], z.inputs[0]); _still[coll.name] = g; return g

COUNT, MOVE = {}, []
def clumps(name, coll, P, rot, idx, scale, tint, group=None, centre=None, amp=0.0, spin=0.0, key=None, size=1.4, cull=True):
    """copies in bundles: every bundle is one object that drifts and turns slowly as a whole (keys in animate). group: bundle of each copy, None = one that stands still.
    key: bundles with the same key and number move together (a sac, its load and its studs)"""
    P = np.asarray(P, float); n = len(P); rot = np.asarray(rot, float); idx = np.asarray(idx).astype(np.int32); scale = np.broadcast_to(scale, n); tint = np.asarray(tint, float); group = np.zeros(n, int) if group is None else np.asarray(group, int)
    if cull: k = seen(P, size * scale)[0]; P, rot, idx, scale, tint, group = P[k], rot[k], idx[k], scale[k], tint[k], group[k]
    COUNT[name] = (n, len(P), len(np.unique(group))); g = place(coll); out = []
    for b in np.unique(group):
        i = np.flatnonzero(group == b); c = np.asarray(centre[b], float) if centre is not None else P[i].mean(0) if amp or spin else np.zeros(3)
        o = obj(mesh(f"{name} {b}", P[i] - c, np.zeros((0, 3), int), dict(rot=rot[i].astype(np.float32), pick=idx[i], size=scale[i].astype(np.float32), tint=tint[i].astype(np.float32), id=np.arange(len(i), dtype=np.int32)))); o.location = c; o.modifiers.new("copies", "NODES").node_group = g; out.append(o)
        if amp or spin: MOVE.append((o, c, amp, spin if key else min(spin, 1.6 / max(np.linalg.norm(P[i] - c, axis=1).max(), 1)), f"{key or name} {b}"))     # wide bundles turn less, so that their edges stay calm
    return out

def bundles(P, k, seed):
    """k neighbourhoods, small ones near the wall and large ones far out"""
    r = np.random.default_rng(seed)
    q = np.asarray(P, float); q = q / (np.abs(q[:, 2:3]) + 50); q = np.c_[q[:, :2], 1.2 * np.log(np.abs(P[:, 2]) + 50)]; h = q[r.choice(len(q), min(k, len(q)), replace=False)]; return ((q[:, None] - h[None]) ** 2).sum(2).argmin(1)

def wander(key, t):
    """slow restless path, always the same for the same name: place (n,3) and turn (n,3), about -1..1"""
    r = np.random.default_rng(zlib.crc32(key.encode())); p = r.uniform(0, 6.283, (2, 6)); w = np.stack([r.uniform(.45, .95, 6), r.uniform(1.1, 2.1, 6)]); return (np.sin(t[:, None] * w[0] + p[0]) * .68 + np.sin(t[:, None] * w[1] + p[1]) * .32)

# ------------------------------------------------------------------ materials
def air():
    """goes last in every material: distance melts into lit haze; part of the light falls through things"""
    g = bpy.data.node_groups.new("Air", "ShaderNodeTree"); g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader"); s = g.interface.new_socket("Pass", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = .5; s = g.interface.new_socket("Flat", in_out="INPUT", socket_type="NodeSocketColor"); s = g.interface.new_socket("Cover", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = 1; g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N, L = g.nodes, g.links; a = N.new("NodeGroupInput"); z = N.new("NodeGroupOutput"); cd = N.new("ShaderNodeCameraData"); lp = N.new("ShaderNodeLightPath"); ln = N.new("ShaderNodeValue"); ln.name = "Reach"; ln.outputs[0].default_value = 400
    def M(op, x, y=None, c=False):
        m = N.new("ShaderNodeMath"); m.operation = op; m.use_clamp = c
        for i, q in enumerate((x, y)):
            if q is None: continue
            if isinstance(q, (int, float)): m.inputs[i].default_value = q
            else: L.new(q, m.inputs[i])
        return m.outputs[0]
    h = M("SUBTRACT", 1.0, M("EXPONENT", M("MULTIPLY", M("DIVIDE", cd.outputs["View Distance"], ln.outputs[0]), -1.0))); h = M("MULTIPLY", h, lp.outputs["Is Camera Ray"])
    geo = N.new("ShaderNodeNewGeometry"); dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; dt.inputs[1].default_value = (1.05, -.62, 0); L.new(geo.outputs["Incoming"], dt.inputs[0]); k = M("ADD", dt.outputs["Value"], .47, True)
    c = N.new("ShaderNodeValToRGB"); c.name = "Haze"; e = c.color_ramp.elements; e[0].position = 0; e[0].color = (.027, .024, .031, 1); e[1].position = 1; e[1].color = (.72, .63, .54, 1); q = e.new(.5); q.color = (.185, .143, .135, 1); L.new(k, c.inputs[0])
    em = N.new("ShaderNodeEmission"); em.name = "Glow"; em.inputs[1].default_value = .74; L.new(c.outputs[0], em.inputs[0]); m = N.new("ShaderNodeMixShader"); L.new(h, m.inputs[0]); L.new(a.outputs[0], m.inputs[1]); L.new(em.outputs[0], m.inputs[2])
    # shadow rays and bounced rays take short branches (a mix whose factor is exactly 0 or 1 skips the other side): without this every shadow ray works out the whole material at every skin it meets
    far = M("MULTIPLY", M("DIVIDE", lp.outputs["Ray Length"], ln.outputs[0]), 2.6, True); thru = M("MAXIMUM", a.outputs[1], far); tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.inputs[6].default_value = (0, 0, 0, 1); tint.inputs[7].default_value = (1, .95, .91, 1); L.new(thru, tint.inputs[0]); tr = N.new("ShaderNodeBsdfTransparent"); L.new(tint.outputs[2], tr.inputs[0])
    di = N.new("ShaderNodeBsdfDiffuse"); L.new(a.outputs[2], di.inputs[0]); cl = N.new("ShaderNodeBsdfTransparent"); mc = N.new("ShaderNodeMixShader"); L.new(a.outputs[3], mc.inputs[0]); L.new(cl.outputs[0], mc.inputs[1]); L.new(di.outputs[0], mc.inputs[2])
    m1 = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Camera Ray"], m1.inputs[0]); L.new(mc.outputs[0], m1.inputs[1]); L.new(m.outputs[0], m1.inputs[2]); m2 = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Shadow Ray"], m2.inputs[0]); L.new(m1.outputs[0], m2.inputs[1]); L.new(tr.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], z.inputs[0]); return g

def mat(name, cols, dark=(.27, .135, .115), rough=.37, sss=.36, rad=1.0, coat=.6, passing=.2, shell=None, grain=None, bump=0.0, tint="INSTANCER", spec=.5, fine=0.0, thru=.24, gloss=0.0, clear=(.98, .88, .82)):
    """cols: colours chosen by the copy's tint. shell: (face-on opacity, edge power) = a thin see-through skin. grain: size of the fine lumps on it"""
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; N, L = T.nodes, T.links; b = N["Principled BSDF"]; out = N["Material Output"]
    at = N.new("ShaderNodeAttribute"); at.attribute_type = tint; at.attribute_name = "tint"; r = N.new("ShaderNodeValToRGB"); el = r.color_ramp.elements
    while len(el) < len(cols): el.new(.5)
    for i, c in enumerate(cols): el[i].position = i / max(len(cols) - 1, 1); el[i].color = (*c, 1)
    L.new(at.outputs["Fac"], r.inputs[0]); col = r.outputs[0]
    def mix(f, x, y, mode="MIX"):
        q = N.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = mode
        for s, v in ((0, f), (6, x), (7, y)):
            if isinstance(v, tuple): q.inputs[s].default_value = (*v, 1)
            elif isinstance(v, float): q.inputs[s].default_value = v
            else: L.new(v, q.inputs[s])
        return q.outputs[2]
    pa = N.new("ShaderNodeAttribute"); pa.attribute_name = "part"; mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value = .74; mr.inputs[4].default_value = 1.12; L.new(pa.outputs["Fac"], mr.inputs[0]); col = mix(1.0, col, mr.outputs[0], "MULTIPLY")
    ca = N.new("ShaderNodeAttribute"); ca.attribute_name = "cav"; mc = N.new("ShaderNodeMath"); mc.operation = "MULTIPLY"; mc.inputs[1].default_value = .72; sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[0].default_value = 1.0; L.new(ca.outputs["Fac"], sub.inputs[1]); L.new(sub.outputs[0], mc.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1 / (grain or 1.0); no.inputs["Detail"].default_value = 4; L.new(tc.outputs["Object"], no.inputs["Vector"])
    if shell is None and grain is None: col = mix(mc.outputs[0], col, dark)
    else:
        big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = .07 / (grain or 1) ; big.inputs["Detail"].default_value = 3; L.new(tc.outputs["Object"], big.inputs["Vector"]); mb = N.new("ShaderNodeMapRange"); mb.inputs[1].default_value = .35; mb.inputs[2].default_value = .7; mb.inputs[4].default_value = .6; L.new(big.outputs["Fac"], mb.inputs[0]); col = mix(mb.outputs[0], col, dark)
        if grain and shell is None and "in" == name[-2:]: col = mix(mc.outputs[0], col, dark)
    L.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (1.0, .74, .60); b.inputs["Subsurface Scale"].default_value = rad; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .13; b.inputs["Specular IOR Level"].default_value = spec
    if fine:
        fn = N.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 1 / fine; fn.inputs["Detail"].default_value = 3; fn.inputs["Roughness"].default_value = .6; L.new(tc.outputs["Object"], fn.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = fine * .6; L.new(fn.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"]); L.new(bp.outputs[0], b.inputs["Coat Normal"])
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = (grain or 1) * .6; L.new(no.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"]); L.new(bp.outputs[0], b.inputs["Coat Normal"])
    sh = b.outputs[0]
    if shell:
        tl = N.new("ShaderNodeBsdfTranslucent"); L.new(col, tl.inputs[0]); m1 = N.new("ShaderNodeMixShader"); m1.inputs[0].default_value = thru; L.new(sh, m1.inputs[1]); L.new(tl.outputs[0], m1.inputs[2])
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = shell[1]; L.new(lw.outputs["Facing"], pw.inputs[0])
        rg = N.new("ShaderNodeMapRange"); rg.inputs[3].default_value = shell[0]; rg.inputs[4].default_value = .97; L.new(pw.outputs[0], rg.inputs[0]); gr = N.new("ShaderNodeMath"); gr.operation = "MULTIPLY_ADD"; gr.use_clamp = True; gr.inputs[1].default_value = .55; ad = N.new("ShaderNodeMath"); ad.inputs[1].default_value = -.27; L.new(rg.outputs[0], ad.inputs[0]); L.new(no.outputs["Fac"], gr.inputs[0]); L.new(ad.outputs[0], gr.inputs[2])
        tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (*clear, 1); m3 = N.new("ShaderNodeMixShader"); m3.name = "Skin"; L.new(gr.outputs[0], m3.inputs[0]); L.new(tr.outputs[0], m3.inputs[1]); L.new(m1.outputs[0], m3.inputs[2]); sh = m3.outputs[0]
        if gloss:                                                    # the wet film lies over the clear parts too: one soft reflection of the window
            fr = N.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.38; gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .16; ge = N.new("ShaderNodeNewGeometry"); fm = N.new("ShaderNodeMath"); fm.operation = "SUBTRACT"; fm.inputs[0].default_value = gloss; L.new(ge.outputs["Backfacing"], fm.inputs[1]); fk = N.new("ShaderNodeMath"); fk.operation = "MULTIPLY"; fk.use_clamp = True; L.new(fr.outputs[0], fk.inputs[0]); L.new(fm.outputs[0], fk.inputs[1]); m4 = N.new("ShaderNodeMixShader"); L.new(fk.outputs[0], m4.inputs[0]); L.new(sh, m4.inputs[1]); L.new(gl.outputs[0], m4.inputs[2]); sh = m4.outputs[0]
    ag = N.new("ShaderNodeGroup"); ag.node_tree = bpy.data.node_groups["Air"]; ag.inputs[1].default_value = passing; f_ = np.array(cols).mean(0) * .75 + np.array(dark) * .25; ag.inputs[2].default_value = (*[float(x) for x in f_], 1); ag.inputs[3].default_value = min(shell[0] + .25, 1) if shell else 1.0; L.new(sh, ag.inputs[0]); L.new(ag.outputs[0], out.inputs[0]); m.cycles.use_bump_map_correction = False; m.cycles.emission_sampling = 'NONE'; return m     # the haze is no lamp: otherwise every face of every copy joins the list of lights

# ------------------------------------------------------------------ the parts
def curve_tiles(r, p, d, L, step, wander, avoid=True):
    """a gently wandering line through p, cut in tiles: positions, directions"""
    fine = 24; n = int(L / step) * fine; s = (np.arange(n) - n // 2) * step / fine; e1 = np.cross(d, rnd_dirs(r, 1)[0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); a, b, f1, f2 = r.uniform(-1, 1, 4)
    w1 = wander * L * .05 * np.sin(s / L * 5 + 6 * a); w2 = wander * L * .04 * np.sin(s / L * 7 + 6 * b); w1 -= w1[n // 2]; w2 -= w2[n // 2]; q = p + s[:, None] * d + w1[:, None] * e1 + w2[:, None] * e2; g = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; at = np.arange(0, g[-1] - step, step); on = lambda x: np.stack([np.interp(x, g, q[:, i]) for i in range(3)], 1); q, t = on(at), on(at + step) - on(at)          # every tile spans from joint to joint
    t /= np.linalg.norm(t, axis=1)[:, None]; return q, t

def outside(q, pad): return np.linalg.norm(q - CN, axis=1) > RN + pad
def off_axis(q, k, m): return np.hypot(q[:, 0] + .066 * np.maximum(q[:, 2], 0), q[:, 1] - .035 * np.maximum(q[:, 2], 0)) > np.maximum(m, k * q[:, 2])      # the camera's line leans a little

def whole(ok, least):
    """keeps only the longest unbroken stretch, and none if it is a stump"""
    e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])); a, b = e[::2], e[1::2]; out = np.zeros(len(ok), bool)
    if len(a) and (b - a).max() >= least: i = np.argmax(b - a); out[a[i]:b[i]] = True
    return out

def build(q):
    r = np.random.default_rng(3); S = {}; air(); S["air"] = bpy.data.node_groups["Air"]
    IV, RO, OC, UM = (.80, .66, .50), (.70, .36, .28), (.66, .43, .22), (.36, .17, .12)
    prot = mat("protein", [(.80, .70, .57), (.72, .52, .45), (.70, .60, .42), (.84, .78, .69), (.60, .42, .40), (.58, .59, .58)], rad=.2, fine=.13)
    ribo = mat("ribosome", [(.64, .645, .66), (.75, .725, .69), (.55, .565, .61)], rad=.4, dark=(.20, .165, .185), fine=.16); tubu = mat("tubulin", [(.89, .85, .77), (.85, .80, .71), (.88, .84, .79)], rad=.35, dark=(.36, .27, .235), coat=.6, fine=.12)
    acti = mat("actin", [(.76, .56, .53), (.80, .66, .62)], rad=.2, fine=.12); gate = mat("gate", [(.85, .79, .70), (.80, .71, .64), (.86, .81, .74)], rad=.4, dark=(.27, .165, .15), coat=.8, fine=.20)
    mskin = mat("mito skin", [(.82, .54, .47), (.80, .47, .41)], dark=(.68, .35, .30), thru=.5, gloss=.8, shell=(.16, 1.35), grain=1.0, bump=.9, rough=.36, rad=3, coat=.5, passing=.75); min_ = mat("mito in", [(.78, .40, .27), (.74, .33, .26)], dark=(.24, .075, .055), grain=1.3, bump=.5, rough=.42, rad=2.5, passing=.35)
    erm = mat("er skin", [(.78, .50, .47)] * 2, dark=(.62, .34, .335), thru=.45, gloss=.5, shell=(.50, 1.0), grain=1.2, bump=.45, rough=.38, rad=2, coat=.4, passing=.6, tint="GEOMETRY"); wal = mat("wall skin", [(.60, .45, .40)] * 2, dark=(.46, .30, .275), grain=.9, bump=.5, rough=.38, rad=1.2, coat=.4, passing=.2, tint="GEOMETRY")
    sac = mat("sac skin", [(.92, .72, .42), (.86, .53, .46), (.90, .66, .50)], dark=(.82, .54, .38), thru=.4, gloss=1.0, shell=(.05, 2.1), grain=.55, bump=.45, rough=.3, rad=1, coat=.6, passing=.8)
    S["mats"] = dict(sac=sac, wal=wal)
    # the wall of the nucleus and its gates
    obj(load("wall_out"), wal); obj(load("wall_in"), wal); G = np.load(f"{A}/gates.npz"); gp, gn = G["p"], G["n"]
    # gate meshes: hero with clear middle, others with a plug
    hero = load("npc"); mid_ = load("npc"); hero = load("npc_hi"); lo = load("npc_lo"); th = np.linspace(0, 6.2832, 25)[:-1]; pv = np.vstack([[0, 0, 0], np.stack([3.4 * np.cos(th), 3.4 * np.sin(th), 0 * th], 1)]); plug = bpy.data.materials.new("depth"); plug.use_nodes = True
    plug.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.10, .04, .035, 1); ag = plug.node_tree.nodes.new("ShaderNodeGroup"); ag.node_tree = S["air"]; ag.inputs[2].default_value = (.10, .04, .035, 1); plug.node_tree.links.new(plug.node_tree.nodes["Principled BSDF"].outputs[0], ag.inputs[0]); tr = plug.node_tree.nodes.new("ShaderNodeBsdfTransparent"); mx = plug.node_tree.nodes.new("ShaderNodeMixShader"); mx.name = "Gone"; mx.inputs[0].default_value = 0
    ln = plug.node_tree.links; ln.new(ag.outputs[0], mx.inputs[1]); ln.new(tr.outputs[0], mx.inputs[2]); ln.new(mx.outputs[0], plug.node_tree.nodes["Material Output"].inputs[0]); S["plug"] = plug; plug.cycles.emission_sampling = 'NONE'; plug2 = plug.copy(); plug2.name = "depth others"
    fan = np.stack([np.zeros(24, int), np.arange(24) + 1, (np.arange(24) + 1) % 24 + 1], 1)
    near = np.linalg.norm(gp - gp[0], axis=1); rot = euler_from(gn, rnd_dirs(r, len(gn))); gc = group_of("gates", [hero, mid_, lo], [gate] * 3); clumps("gate rings", gc, gp, rot, (near > 28).astype(int) + (near > 95), 1.0, r.random(len(gp)), size=7.5)
    pm = mesh("plug", pv * [2.2, 2.2, 1] + [0, 0, -3.0], fan); pc = group_of("plugs", [pm], [plug2]); clumps("plugs of the others", pc, gp[1:], rot[1:], np.zeros(len(gp) - 1), 1.0, r.random(len(gp) - 1), size=7.5); S["plugob"] = obj(mesh("axis plug", pv * .9 + [0, 0, 8.2], fan), plug)
    tb = np.linspace(0, 6.2832, 121)[:-1]; n_ = 120; an = np.concatenate([np.stack([R_ * np.cos(tb), R_ * np.sin(tb), 0 * tb + 8.4 - .1 * R_], 1) for R_ in (3.3, 7.6)]); i = np.arange(n_); obj(mesh('axis bed', an, np.stack([i, (i + 1) % n_, (i + 1) % n_ + n_, i + n_], 1)), plug2)      # 120 sides: its edge is seen from very near at 1395
    threads(S, r, gp, gn, rot, gate)
    # ribosomes on the wall and on the folded sheets
    rc = group_of("ribos", [load("ribo"), load("ribo_lo")], [ribo, ribo]); W = np.load(f"{A}/wall_ribo.npz"); E = np.load(f"{A}/er_ribo.npz")
    for nm, D in (("wall ribos", W), ("er ribos", E)):
        p = D["p"]; q = euler_from(D["n"], rnd_dirs(r, len(p))); face = np.max([((zoom.matrix(f / 60, UNIT)[:3, 3] - p) * D["n"]).sum(1) for f in (978, 1080, 1170, 1260, 1330)], axis=0) > 0; clumps(nm, rc, p[face], q[face], (np.linalg.norm(p - [0, 0, 60], axis=1) > 170).astype(int)[face], 1.0, r.random(len(p))[face], None, **(dict(amp=.7, spin=.002, centre=[[0, 0, 0]], key="folds") if nm[0] == "e" else {}))
    late = look.RANGE and look.RANGE[0] >= LATE; S["big"] = []                           # near the wall the large bodies are out of the picture: hidden from the same frame on in every run
    if not late: o = obj(load("er"), erm); S["big"].append(o); MOVE.append((o, np.zeros(3), .7, .002, "folds 0"))
    # mitochondria
    mc = bpy.data.collections.new("mitos")
    for k in range(0 if late else 4):
        o = obj(load(f"mito{k}_in"), min_, mc); o.name = f"m{k * 2}"; o = obj(load(f"mito{k}_skin"), mskin, mc); o.name = f"m{k * 2 + 1}"
    import layout; p, d = layout.C, layout.U; ro = euler_from(d, rnd_dirs(r, len(p))); k = layout.K; ti = r.random(len(p))
    for i in range(0 if late else len(p)):                       # each one drifts as a whole
        for part in (0, 1):
            m = bpy.data.objects[f"m{k[i] * 2 + part}"].data; o = bpy.data.objects.new(f"mito {i} {part}", m); bpy.context.scene.collection.objects.link(o); o.location = p[i]; o.rotation_euler = ro[i]; S["big"].append(o); MOVE.append((o, p[i], .9, .012, f"mito {i}", ro[i]))
    free_of_mitos = lambda x, pad: layout.dist(x) > pad
    # microtubules: tiles of 16.2 units, each cable one object
    TL, AL = 16.2, 7.15; Q, Tn, Gr = [], [], []; q0, t0 = curve_tiles(r, STAR, AX, 700, TL, .0); S["star"] = (STAR, AX); r2 = np.random.default_rng(91)
    def cable(c, d, L, w, g, rr, inward=False):
        qq, tt = curve_tiles(rr, c, d, L, TL, w); mid = qq + tt * TL / 2; ok = whole(outside(mid, 13) & off_axis(mid, .15 if inward else .17, 14) & free_of_mitos(mid, 6) & behind_skin(mid, 9), 5 if inward else 8); Q.append(qq[ok]); Tn.append(tt[ok]); Gr.append(np.full(ok.sum(), g))
    for i in range(84):
        z0 = math.exp(r.uniform(math.log(45), math.log(560))); a = r.uniform(0, 6.283); rad = r.uniform(.24, .62) * z0 + 10; rad = rad if z0 < 285 else max(rad, math.sqrt(330 * (z0 - 270))); c = np.array([rad * math.cos(a), rad * math.sin(a), z0]); d = np.array([-math.sin(a), math.cos(a), r.uniform(-.7, .7)]) + r.normal(size=3) * .35; d /= np.linalg.norm(d); cable(c, d, 260 + 2.6 * z0, r.uniform(.4, 1.2), i, r)
    for i in range(11):                                          # these lead the eye inwards, towards the gate
        a = i * 2.39996 + .6; R1 = r2.uniform(95, 150); R0 = r2.uniform(30, 52); p1 = np.array([R1 * math.cos(a), R1 * math.sin(a), 300.0]); p0 = np.array([R0 * math.cos(a + .3), R0 * math.sin(a + .3), r2.uniform(35, 75)]); d = p0 - p1; L = np.linalg.norm(d); cable((p0 + p1) / 2, d / L, L * 1.15, r2.uniform(.3, .8), 200 + i, r2, True)
    Q = np.vstack(Q); Tn = np.vstack(Tn); Gr = np.concatenate(Gr); near = np.linalg.norm(Q - [0, 0, 70], axis=1) < 190; tc = group_of("tubes", [load("mt"), load("mt_lo")], [tubu, tubu]); up = lambda v: euler_from(v, np.tile([0., 1, .25], (len(v), 1)))
    clumps("star cable", tc, q0, up(t0), np.zeros(len(q0)), 1.0, np.full(len(q0), r.random(len(q0))[0] * .3), size=9); clumps("cables", tc, Q, up(Tn), (~near).astype(int), 1.0, r.random(len(Q))[np.unique(Gr, return_index=True)[1]][np.unique(Gr, return_inverse=True)[1].ravel()], group=Gr, amp=1.3, spin=.006, size=9)
    # actin: a filament belongs to one bundle
    Q, Tn, Gr, C0 = [], [], [], []
    for i in range(520):
        z0 = r.uniform(250, 520) if i < 200 else math.exp(r.uniform(math.log(60), math.log(400))); a = r.uniform(0, 6.283); rad = r.uniform(.2, .75) * z0 + 12; c = np.array([rad * math.cos(a), rad * math.sin(a), z0]); d = rnd_dirs(r, 1)[0]; qq, tt = curve_tiles(r, c, d, r.uniform(50, 170), AL, 1.0); ok = whole(outside(qq, 6) & off_axis(qq, .15, 13) & free_of_mitos(qq, 1) & behind_skin(qq, 6), 5); Q.append(qq[ok]); Tn.append(tt[ok]); C0.append(c); Gr.append(np.full(ok.sum(), i))
    Q = np.vstack(Q); Tn = np.vstack(Tn); Gr = bundles(np.array(C0), 60, 1)[np.concatenate(Gr)]; clumps("threads", group_of("actins", [load("actin")], [acti]), Q, up(Tn), np.zeros(len(Q)), 1.0, r.random(len(Q)), group=Gr, amp=1.3, spin=.02, size=3.7)
    # free ribosomes in curls
    P, Gr, C0 = [], [], []
    for i in range(420):
        z0 = math.exp(r.uniform(math.log(22), math.log(560))); a = r.uniform(0, 6.283); rad = math.sqrt(r.uniform(.03, .6)) * z0 + 9; c = np.array([rad * math.cos(a), rad * math.sin(a), z0]); n = r.integers(3, 13); s = np.arange(n) * 3.1; e = rnd_dirs(r, 2); R0 = r.uniform(4, 11); P.append(c + np.cos(s / R0)[:, None] * e[0] * R0 + np.sin(s / R0)[:, None] * e[1] * R0 + s[:, None] * np.cross(e[0], e[1]) * .3); Gr.append(np.full(n, i)); C0.append(c)
    P = np.vstack(P); Gr = bundles(np.array(C0), 110, 2)[np.concatenate(Gr)]; w = P - (STAR + [-10, 6, 0]); ok = ~((np.hypot(w[:, 0], w[:, 1] * 1.2) < 27) & (P[:, 2] > 56) & (P[:, 2] < 150)) & outside(P, 5) & off_axis(P, .13, 8) & free_of_mitos(P, 2) & behind_skin(P, 5); P, Gr = P[ok], Gr[ok]
    clumps("free ribos", rc, P, r.uniform(0, 6.283, (len(P), 3)), (P[:, 2] > 230).astype(int), 1.0, r.random(len(P)), group=Gr, amp=1.1, spin=.10)
    # the crowd: as many in every span of distance, so that each depth has its own grain
    n = 7000; z = np.exp(r.uniform(math.log(16), math.log(760), n)); a = r.uniform(0, 6.283, n); rad = np.sqrt(r.uniform(0, .75, n)) * z; P = np.stack([rad * np.cos(a), rad * np.sin(a), z * r.uniform(.15, 1.0, n) + 12], 1); P = P[(P[:, 2] > 130) | (r.random(len(P)) < .38)]; w = P - (STAR + [-12, 9, 0]); sight = np.hypot(w[:, 0], w[:, 1] * 1.3) < 24; P = P[~(sight & (P[:, 2] > 50) & (P[:, 2] < 135))]; P = P[outside(P, 2.0) & off_axis(P, .11, 3.6) & free_of_mitos(P, 1) & behind_skin(P, 5)]
    idx = r.choice(10, len(P), p=[.02, .03, .05, .15, .12, .14, .12, .13, .14, .10]); cc = group_of("crowd", [load(f"c{i}") for i in range(10)], [prot] * 10); sz = r.uniform(.85, 1.2, len(P)) * (1 + P[:, 2] / 420); ro_ = r.uniform(0, 6.283, (len(P), 3)); ti = r.random(len(P)); ok, px = seen(P, .5 * sz); lone = np.zeros(len(P), bool); lone[np.argsort(-px)[:420]] = True; rest = ok & ~lone
    scatter("lone ones", cc, P[lone], ro_[lone], idx[lone], sz[lone], ti[lone], amp=.35 + P[lone, 2] * .002, speed=.7, spin=.7); COUNT["lone ones"] = (420, 420, 420)            # those that come closest keep their own movement
    clumps("the crowd", cc, P[rest], ro_[rest], idx[rest], sz[rest], ti[rest], group=bundles(P[rest], 110, 3), amp=1.2, spin=.16, size=.6)
    sacs(S, r, sac, cc, rc, free_of_mitos)
    if look.RANGE is None or look.RANGE[0] <= 1130: curtain(S, r)
    walker(S, r, tubu, sac, cc); backdrop(S); li = bpy.data.lights.new('From inside', 'POINT'); li.shadow_soft_size = 1.2; li.color = (.86, .95, 1.0); li.energy = 0; lo_ = bpy.data.objects.new('From inside', li); bpy.context.scene.collection.objects.link(lo_); lo_.location = (0, 0, 7.6); lo_.visible_camera = False; S['inside'] = li      # dna's pale light falls out through the gate
    print('COPIES', sum(c[1] for c in COUNT.values()), 'in', sum(c[2] for c in COUNT.values()), 'bundles'); print({k: v for k, v in COUNT.items()})
    look.window(2200, strength=2.4, fill=.072, warm=(.78, .82, 1.0)); d = bpy.data.lights.new("Behind", "AREA"); d.size = 1500; d.color = (1, .88, .76); d.energy = .9 * math.pi ** 2 * 1800 ** 2; o = bpy.data.objects.new("Behind", d); bpy.context.scene.collection.objects.link(o); import mathutils
    pane = bpy.data.lights.new('Pane', 'AREA'); pane.size = 520; pane.size_y = 760; pane.shape = 'RECTANGLE'; pane.color = (.95, .97, 1); pane.energy = 1.6 * math.pi ** 2 * 2200 ** 2; pane.diffuse_factor = .8; po = bpy.data.objects.new('Pane', pane); bpy.context.scene.collection.objects.link(po); kk = mathutils.Vector((-.74, .52, .46)).normalized(); po.location = kk * 2200; po.rotation_euler = kk.to_track_quat('Z', 'Y').to_euler()
    k = mathutils.Vector((-.72, .62, -.12)).normalized(); o.location = k * 1800; o.rotation_euler = k.to_track_quat("Z", "Y").to_euler(); return S

def tube_mesh(paths, radii, sides=6):
    """many threads as one mesh: paths (m, k, 3), radii (k,). Extra: along (0 at the root)"""
    m, k, _ = paths.shape; t = np.gradient(paths, axis=1); t /= np.linalg.norm(t, axis=2)[..., None] + 1e-9; e = np.cross(t, [.31, .2, .93]); e /= np.linalg.norm(e, axis=2)[..., None] + 1e-9; g = np.cross(t, e); a = np.arange(sides) / sides * 6.2832
    v = paths[:, :, None] + (e[:, :, None] * np.cos(a)[:, None] + g[:, :, None] * np.sin(a)[:, None]) * np.asarray(radii).reshape(1, k, 1, 1) if np.ndim(radii) == 1 else paths[:, :, None] + (e[:, :, None] * np.cos(a)[:, None] + g[:, :, None] * np.sin(a)[:, None]) * radii[:, :, None, None]
    i = np.arange(m * k * sides).reshape(m, k, sides); A_ = i[:, :-1]; B = i[:, 1:]; f = np.stack([A_, np.roll(A_, -1, 2), np.roll(B, -1, 2), B], -1).reshape(-1, 4); al = np.broadcast_to(np.linspace(0, 1, k)[None, :, None], (m, k, sides)); return v.reshape(-1, 3), f, al.ravel()

def wave(o, amp, freq, speed):
    """tips move, roots stay"""
    g = bpy.data.node_groups.new("wave " + o.name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = g.nodes, g.links; a = N.new("NodeGroupInput"); z = N.new("NodeGroupOutput"); sp = N.new("GeometryNodeSetPosition"); T = N.new("GeometryNodeInputSceneTime")
    q = N.new("ShaderNodeTexNoise"); q.noise_dimensions = "4D"; q.inputs["Scale"].default_value = freq; q.inputs["Detail"].default_value = 1; m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = speed; L.new(T.outputs["Seconds"], m.inputs[0]); L.new(m.outputs[0], q.inputs["W"]); s = N.new("ShaderNodeVectorMath"); s.operation = "SUBTRACT"; s.inputs[1].default_value = (.5, .5, .5); L.new(q.outputs["Color"], s.inputs[0])
    at = N.new("GeometryNodeInputNamedAttribute"); at.data_type = "FLOAT"; at.inputs[0].default_value = "along"; k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = amp * 4; L.new(at.outputs[0], k.inputs[0]); v = N.new("ShaderNodeVectorMath"); v.operation = "SCALE"; L.new(s.outputs[0], v.inputs[0]); L.new(k.outputs[0], v.inputs["Scale"]); L.new(v.outputs[0], sp.inputs["Offset"]); L.new(a.outputs[0], sp.inputs[0]); L.new(sp.outputs[0], z.inputs[0]); o.modifiers.new("wave", "NODES").node_group = g

def threads(S, r, gp, gn, rot, ma):
    k = 44; u = np.linspace(0, 1, k)
    def fringe(m, part, seed):
        q = np.random.default_rng(seed); a = q.uniform(0, 6.283, m); z0 = q.uniform(-1.6, 1.9, m); L_ = q.uniform(.9, 2.9, m); out = np.empty((m, k, 3)); inn = q.uniform(.55, 1.0, m); tw = q.uniform(-.45, .45, m); up = q.uniform(.1, 1.15, m)
        for i in range(m):
            R0 = 2.95; rad = R0 - (1 - part) * inn[i] * 2.5 * np.sin(u * 1.75) * min(1, L_[i] / 2.6) + part * (1.25 * inn[i] * u ** 1.8 - .12 * np.sin(u * 3)); an = a[i] + tw[i] * .55 * u * (.4 + u) + .10 * np.sin(u * 8 + i); z = z0[i] + up[i] * L_[i] * u ** 1.2 * (.55 + .75 * part) + .12 * np.sin(u * 11 + 2 * i); out[i] = np.stack([rad * np.cos(an), rad * np.sin(an), z], 1)
        return out
    rd = .06 * (1 - .3 * u) * (1 + .35 * np.sin(u * 40)) * np.sqrt(1 - .985 * u ** 14); c = np.array([0, 0, 10.4])
    v0, f, al = tube_mesh(fringe(170, 0, 5) + c, rd); v1, _, _ = tube_mesh(fringe(170, 1, 5) + c, rd); me = mesh("fringe", v0, f, dict(along=al, cav=.4 + .6 * al, tint=al * 0)); o = obj(me, ma); o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="part"); sk.data.foreach_set("co", v1.astype(np.float32).ravel()); S["fringe"] = o; wave(o, .16, .8, .9)
    # eight long feelers on every gate, standing out towards us
    def feel(seed):
        q = np.random.default_rng(seed); out = np.empty((16, k, 3))
        for i in range(16):
            a = i / 16 * 6.283 + q.uniform(-.12, .12); L_ = q.uniform(3.2, 6.0); r0 = q.uniform(4.3, 5.4); s = u * L_; b = q.uniform(-.7, .9); out[i] = np.stack([(r0 + b * u ** 2 * 1.6 + .25 * np.sin(u * 7 + i)) * np.cos(a + .25 * np.sin(u * 5 + i)), (r0 + b * u ** 2 * 1.6 + .25 * np.sin(u * 7 + i)) * np.sin(a + .25 * np.sin(u * 5 + i)), 1.8 + s], 1)
        return out
    rf = .17 * (1 - .3 * u) * (.75 + .6 * np.abs(np.sin(u * 17 + 1))) * np.sqrt(1 - .985 * u ** 16); ms = []
    for q in range(3):
        v, f, al = tube_mesh(feel(20 + q), rf, 7); ms.append(mesh(f"feelers{q}", v, f, dict(along=al, cav=.35 + .65 * al)))
    c = bpy.data.collections.new("feelers")
    for i, m in enumerate(ms): o = obj(m, ma, c); wave(o, .35, .35, .6)
    near = np.linalg.norm(gp - gp[0], axis=1) < 200; clumps("feelers", c, gp[near], rot[near], r.integers(0, 3, near.sum()), 1.0, r.random(near.sum()), size=7.5)
    # a loose tangle in the other gates
    v, f, al = tube_mesh(fringe(40, .15, 8), rd * 1.3); tm = mesh("tangle", v, f, dict(along=al, cav=.3 + .6 * al)); c = group_of("tangles", [tm], [ma]); clumps("tangles", c, gp[1:][near[1:]], rot[1:][near[1:]], np.zeros(near.sum() - 1), 1.0, r.random(near.sum() - 1), size=3)

def ball(n, name):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=n, radius=1); o = bpy.context.object; m = o.data; m.name = name; bpy.data.objects.remove(o); m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool)); return m

def lumpy(m, seed, amp):
    n = len(m.vertices); v = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3); v = v * (1 + amp * look.noise(v * 1.05 + 9, seed) + amp * .3 * look.noise(v * 4 + 5, seed + 1))[:, None]; m.vertices.foreach_set("co", v.astype(np.float32).ravel()); m.update(); return v

def sacs(S, r, sac, cc, rc, free):
    ms = []
    for i in range(5):
        m = ball(5, f"sac{i}"); lumpy(m, 30 + i, .11); ms.append(m)
    P, R = [], []
    for i in range(4000):
        if len(P) >= 130: break
        z0 = math.exp(r.uniform(math.log(35), math.log(850))); a = r.uniform(0, 6.283); R0 = min(r.uniform(4, 15), 4 + z0 * .05) if r.random() < .75 else r.uniform(6, 16) * min(1, z0 / 200); rad = r.uniform(.2, .62) * z0 + 9 + R0; p = np.array([rad * math.cos(a), rad * math.sin(a), z0]); c = p[None]
        if not behind_skin(c, R0 * 1.6 + 6)[0] or not outside(c, R0 + 5)[0] or not free(c, R0)[0] or np.hypot(p[0] + .066 * z0, p[1] - .035 * z0) < .16 * z0 + R0 + 5: continue
        if abs(z0 - 70) < 28 and abs(p[1]) < 34 and p[0] < 25: continue
        if P and (np.linalg.norm(np.array(P) - p, axis=1) - np.array(R) - R0).min() < 1: continue
        P.append(p); R.append(R0)
    P, R = np.array(P), np.array(R); n = len(P); own = np.arange(n); clumps("sacs", group_of("sacset", ms, [sac] * 5), P, r.uniform(0, 6.283, (n, 3)), r.integers(0, 5, n), R, r.random(n), group=own, centre=P, amp=1.0, spin=.13, key="sac")
    # what floats inside them, and what sits on their skins
    I, J, Ig, Jg = [], [], [], []
    for u_, (p, R0) in enumerate(zip(P, R)):
        m = int(3 + R0 * 2.2); I.append(p + rnd_dirs(r, m) * (R0 * .78 * r.random(m)[:, None] ** .4)); Ig.append(np.full(m, u_)); m = int(R0 * R0 * .7); Jg.append(np.full(m, u_)); J.append(p + rnd_dirs(r, m) * R0 * 1.03)
    for nm, X, g_ in (("in the sacs", np.vstack(I), np.concatenate(Ig)), ("on the sacs", np.vstack(J), np.concatenate(Jg))): clumps(nm, cc, X, r.uniform(0, 6.283, (len(X), 3)), r.integers(3, 10, len(X)), 1.0, r.random(len(X)), group=g_, centre=P, amp=1.0, spin=.13, key="sac", size=.55)
    # sacs in a woven coat
    co = mat("coat", [(.74, .56, .42), (.66, .44, .33)], rad=.4); K = []
    for i in range(900):
        if len(K) >= 16: break
        z0 = math.exp(r.uniform(math.log(60), math.log(420))); a = r.uniform(0, 6.283); rad = r.uniform(.26, .5) * z0 + 14; p = np.array([rad * math.cos(a), rad * math.sin(a), z0])
        if behind_skin(p[None], 12)[0] and outside(p[None], 10)[0] and free(p[None], 6)[0] and (np.linalg.norm(P - p, axis=1) - R).min() > 6: K.append(p)
    K = np.array(K); ro = r.uniform(0, 6.283, (len(K), 3)); own = np.arange(len(K)); clumps("coats", group_of("cages", [load("cage")], [co]), K, ro, np.zeros(len(K)), 1.25, r.random(len(K)), group=own, centre=K, amp=.9, spin=.2, key="coat", size=4); clumps("coated", group_of("coatedset", [ms[0].copy()], [sac]), K, ro, np.zeros(len(K)), 3.1, r.random(len(K)), group=own, centre=K, amp=.9, spin=.2, key="coat"); print("sacs", n, "coated", len(K))

def curtain(S, r):
    """the thin skin of the sac we came in: opens in front of us, its lip rolls back"""
    nu, nv = 192, 70; ph = np.arange(nu) / nu * 6.2832; u = np.linspace(0, 1, nv); T_ = np.arange(1014, 1126, 6); R_ = 1.5 + 175 * sm(1016, 1130, T_) ** 1.5 * 1.35
    m = mat("curtain skin", [(.76, .44, .39)] * 2, dark=(.60, .25, .24), shell=(.13, 1.2), grain=3.2, bump=.5, rough=.34, rad=4, coat=.5, passing=.9, tint="GEOMETRY", thru=.5, clear=(.95, .74, .69)); keys = []
    for j, Rh in enumerate(R_):
        c = np.stack([np.cos(ph), np.sin(ph)], 1); w = 1 + .16 * np.sin(2 * ph + 1.1 + j * .03) + .09 * np.sin(3 * ph + 4 + j * .05) + .04 * np.sin(7 * ph + j * .1); rh = Rh * w; g = 6 * sm(0, 14, Rh)
        rad = rh[:, None] + (330 - rh[:, None]) * u[None] ** 1.7; dist = rad - rh[:, None]; z = 292 + rad ** 2 / 330 + 7 * np.sin(rad / 31 + 1.4 * np.sin(2 * ph)[:, None]) * np.sin(ph * 3 + 1)[:, None] * np.clip(rad / 60, 0, 1); rad = rad + g * .75 * np.exp(-dist / (g + .5)) * 0; z = z + g * 2.2 * np.exp(-(dist / (g * 1.3 + .5)) ** 1.0); xy = c[:, None] * rad[..., None]; keys.append(np.concatenate([xy, z[..., None]], 2).reshape(-1, 3))
    i = np.arange(nu * nv).reshape(nu, nv); a, b = i, np.roll(i, -1, 0); f = np.stack([a[:, :-1], b[:, :-1], b[:, 1:], a[:, 1:]], -1).reshape(-1, 4); o = obj(mesh("curtain", keys[0], f, dict(thin=np.tile(sm(.02, .5, u), nu))), m); T = m.node_tree; sk = T.nodes["Skin"]; ta = T.nodes.new("ShaderNodeAttribute"); ta.attribute_name = "thin"; mu = T.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; T.links.new(sk.inputs[0].links[0].from_socket, mu.inputs[0]); T.links.new(ta.outputs["Fac"], mu.inputs[1]); T.links.new(mu.outputs[0], sk.inputs[0]); o.shape_key_add(name="Basis")
    for j, kv in enumerate(keys[1:], 1): s = o.shape_key_add(name=f"k{j}"); s.data.foreach_set("co", kv.astype(np.float32).ravel())
    S["curtain"] = (o, T_)

def walker(S, r, tubu, sac, cc):
    """the motor: two feet, a twisted stalk, and the sac it hauls. Twice its true size beside the cable, so that the eye finds it"""
    mo = mat("motor", [(.76, .36, .24), (.80, .46, .31)], rad=.35, dark=(.26, .07, .035), coat=.6, fine=.1); z = np.load(f"{A}/foot.npz"); v = z["v"]; v = v - [1.30, 0, v[:, 2].mean()]; v[:, 1] -= v[:, 1].mean(); K = 4.4; S["feet"] = []
    X = np.array([0, 1, .25]); X = X - AX * (X @ AX); X /= np.linalg.norm(X); Y = np.cross(AX, X); M = np.stack([X, Y, AX], 1); S["frame"] = (X, Y)                      # tube frame: out, side, along
    for i in range(2):
        o = obj(mesh(f"foot{i}", v * K @ M.T, z["f"], dict(cav=z["cav"], part=z["part"], tint=np.full(len(v), .2 + .7 * i))), mo); o.rotation_mode = "XYZ"; S["feet"].append(o)
    em = []
    for n in ("neck", "bend", "hold", "footA", "footB"): e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); em.append(e)
    S["ends"] = em; strand(S, "stalk", em[0], em[1], em[2], 64, .58, 12.0, mo); strand(S, "legA", em[3], None, em[0], 14, .46, 2.0, mo); strand(S, "legB", em[4], None, em[0], 14, .46, 2.0, mo)
    m = ball(6, "hero sac"); v = lumpy(m, 71, .05); m.vertices.foreach_set("co", (v * 11.2).astype(np.float32).ravel()); m.attributes.new("along", "FLOAT", "POINT").data.foreach_set("value", np.ones(len(v), np.float32)); o = obj(m, sac); wave(o, .75, .075, .55); S["load"] = o
    m.materials[0] = sac.copy(); m.materials[0].name = "hero skin"; t_ = m.materials[0].node_tree; [setattr(e, "color", c) for e, c in zip(t_.nodes["Color Ramp"].color_ramp.elements, [(.92, .74, .48, 1), (.90, .68, .46, 1), (.92, .74, .50, 1)])]
    n = 90; P = rnd_dirs(r, n) * 9.0 * r.random(n)[:, None] ** .42; a = scatter("cargo", cc, P, r.uniform(0, 6.283, (n, 3)), r.integers(0, 10, n), 1.0, r.random(n), amp=.3, spin=.6); a.parent = o
    n = 130; P = rnd_dirs(r, n); k = 1 + .05 * look.noise(P * 1.05 + 9, 71) + .015 * look.noise(P * 4 + 5, 72); b = clumps("studs", cc, P * (11.2 * k + .22)[:, None], r.uniform(0, 6.283, (n, 3)), r.integers(3, 10, n), r.uniform(.6, 1.15, n), r.random(n), cull=False)[0]; b.parent = o

def strand(S, name, a, b, c, n, rad, twist, ma):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = g.nodes, g.links
    def at(o):
        q = N.new("GeometryNodeObjectInfo"); q.transform_space = "ORIGINAL"; q.inputs[0].default_value = o; return q.outputs["Location"]
    if b is None:
        cu = N.new("GeometryNodeCurvePrimitiveLine"); L.new(at(a), cu.inputs["Start"]); L.new(at(c), cu.inputs["End"]); rs = N.new("GeometryNodeResampleCurve"); L.new(cu.outputs[0], rs.inputs[0]); rs.inputs["Count"].default_value = n; out = rs.outputs[0]
    else:
        cu = N.new("GeometryNodeCurveQuadraticBezier"); cu.inputs["Resolution"].default_value = n
        for k, o in (("Start", a), ("Middle", b), ("End", c)): L.new(at(o), cu.inputs[k])
        out = cu.outputs[0]
    j = N.new("GeometryNodeJoinGeometry")
    for k in range(2):
        # one of two strands: a circle that stands off the middle line and turns round it
        ci = N.new("GeometryNodeCurvePrimitiveCircle"); ci.inputs["Resolution"].default_value = 10; ci.inputs["Radius"].default_value = rad * .62; tf = N.new("GeometryNodeTransform"); L.new(ci.outputs[0], tf.inputs[0]); tf.inputs["Translation"].default_value = ((rad * .55) * (1 - 2 * k), 0, 0)
        sp = N.new("GeometryNodeSplineParameter"); m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = twist; L.new(sp.outputs["Factor"], m.inputs[0]); ti = N.new("GeometryNodeSetCurveTilt"); L.new(out, ti.inputs[0]); L.new(m.outputs[0], ti.inputs["Tilt"]); cm = N.new("GeometryNodeCurveToMesh"); L.new(ti.outputs[0], cm.inputs[0]); L.new(tf.outputs[0], cm.inputs[1]); sn = N.new('ShaderNodeMath'); sn.operation = 'MULTIPLY_ADD'; sn.inputs[1].default_value = n * 1.05; sn.inputs[2].default_value = k * 1.6; L.new(sp.outputs['Factor'], sn.inputs[0]); si = N.new('ShaderNodeMath'); si.operation = 'SINE'; L.new(sn.outputs[0], si.inputs[0]); sc = N.new('ShaderNodeMath'); sc.operation = 'MULTIPLY_ADD'; sc.inputs[1].default_value = .13; sc.inputs[2].default_value = 1.0; L.new(si.outputs[0], sc.inputs[0]); L.new(sc.outputs[0], cm.inputs['Scale']); L.new(cm.outputs[0], j.inputs[0])
    ss = N.new("GeometryNodeSetShadeSmooth"); L.new(j.outputs[0], ss.inputs[0]); sm_ = N.new("GeometryNodeSetMaterial"); sm_.inputs["Material"].default_value = ma; L.new(ss.outputs[0], sm_.inputs[0]); st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT"; st.domain = "POINT"; st.inputs["Name"].default_value = "cav"; st.inputs["Value"].default_value = .8; L.new(sm_.outputs[0], st.inputs[0]); z = N.new("NodeGroupOutput"); L.new(st.outputs[0], z.inputs[0])
    o = obj(bpy.data.meshes.new(name)); o.modifiers.new("strand", "NODES").node_group = g; return o

def backdrop(S):
    """far cytoplasm all round, so that no gap is empty; gone once the nucleus fills the picture"""
    m = ball(5, "far"); v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", v); m.vertices.foreach_set("co", (v * 1500).astype(np.float32)); a = mat("far", [(.34, .15, .13)] * 2, dark=(.13, .05, .05), grain=70.0, passing=1.0, sss=0, tint="GEOMETRY"); o = obj(m, a); o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False; S["far"] = o
    N, L = a.node_tree.nodes, a.node_tree.links; em = N.new("ShaderNodeEmission"); em.inputs[1].default_value = .32; L.new(N["Principled BSDF"].inputs["Base Color"].links[0].from_socket, em.inputs[0]); L.new(em.outputs[0], next(n for n in N if n.type == "GROUP").inputs[0])      # its own dim colour: lit by the lamps it showed as a pale patch behind everything

# ------------------------------------------------------------------ movement
def steps(t):
    """the motor's progress along the cable (units) and both feet: (centre, foot 1, lift 1, foot 2, lift 2)"""
    P_, G_ = .62, 3.2; x = (t - 20.6) / P_; n = math.floor(x); u = x - n; mv = float(sm(.18, .74, u)); lift = math.sin(math.pi * mv) ; a = lambda k: k * G_ / 2                       # step n moves one foot from n-1 to n+1
    s = a(n) + mv * G_; o = a(n) + G_ / 2; first = n % 2 == 0; lf = lift; c = (s + o) / 2; return (c, s, lf, o, 0) if first else (c, o, 0, s, lf)

def animate(S, f0, f1):
    fs = np.arange(f0 - 1, f1 + 2); t = fs / 60
    for o, c, amp, spin, key, *base in MOVE:                     # whole bundles: only their place changes
        w = wander(key, t); look.keys(o, "location", f0 - 1, c + w[:, :3] * amp)
        if spin: look.keys(o, "rotation_euler", f0 - 1, (base[0] if base else 0) + w[:, 3:] * spin)
    D = np.array([F(max(x, 0)) for x in t]); air_ = S["air"]; look.keys(air_, 'nodes["Reach"].outputs[0].default_value', f0 - 1, D * 4.2)
    look.keys(S["plug"].node_tree, 'nodes["Gone"].inputs[0].default_value', f0 - 1, sm(1274, 1312, fs)); look.keys(S["fringe"].data.shape_keys, 'key_blocks["part"].value', f0 - 1, sm(1330, 1392, fs) ** .8)
    # further out the haze is thinner; closer in the light rises a little, so that the brightness on screen stays even
    look.keys(air_, 'nodes["Glow"].inputs[1].default_value', f0 - 1, .74 * (.50 + .50 * sm(1000, 1130, fs))); up_ = 1 + .27 * sm(1050, 1160, fs)
    for n in ("Window", "Behind", "Pane"):
        q = bpy.data.objects[n].data; q["full"] = q.get("full", q.energy); look.keys(q, "energy", f0 - 1, q["full"] * up_)
    look.keys(S['inside'], 'energy', f0 - 1, 340 * sm(1312, 1362, fs) * (1 - .45 * sm(1384, 1404, fs)))
    o, T_ = S.get("curtain", (None, []))
    for j in range(1, len(T_)): look.keys(o.data.shape_keys, f'key_blocks["k{j}"].value', f0 - 1, np.clip(1 - np.abs((np.clip(fs, T_[0], T_[-1]) - T_[j]) / 6), 0, 1))
    X, Y = S["frame"]; base = STAR + AX * -6 + X * 1.32; rows = []
    for x in t:
        c, a, la, b, lb = steps(x); fa = base + AX * a + X * la * 2.4 + Y * 1.25 + Y * la * .5; fb = base + AX * b + X * lb * 2.4 - Y * 1.25 - Y * lb * .5; slow = np.mean([steps(x - .12 * k)[0] for k in range(1, 9)]); w = lambda k, s: math.sin(x * s + k) * .6 + math.sin(x * s * 1.73 + 2 * k) * .4
        neck = base + AX * (c + .5) + X * (4.9 + .25 * max(la, lb)); hold = base + AX * (slow - 5.8 + .35 * w(1, 2.1)) + X * (8.4 + .4 * w(2, 1.7)) + Y * .5 * w(3, 1.3); cen = hold + AX * (-6.2 + .4 * w(5, 1.1)) + X * (9.0 + .4 * w(6, .9)) + Y * (.6 * w(7, .8)); mid = (neck + hold) / 2 + AX * (.9 + .5 * w(8, 2.3)) - X * .6 + Y * .6 * w(9, 1.9)
        rows.append(np.r_[fa, fb, neck, mid, hold, cen, (.14 * w(1, .7), .14 * w(4, .6), .1 * w(6, .8)), (.35 * la, .35 * lb)])
    R = np.array(rows); a, b, e = S["feet"][0], S["feet"][1], S["ends"]
    look.keys(a, "location", f0 - 1, R[:, :3]); look.keys(b, "location", f0 - 1, R[:, 3:6]); look.keys(e[0], "location", f0 - 1, R[:, 6:9]); look.keys(e[1], "location", f0 - 1, R[:, 9:12]); look.keys(e[2], "location", f0 - 1, R[:, 12:15])
    look.keys(e[3], "location", f0 - 1, R[:, :3] + X * 1.9); look.keys(e[4], "location", f0 - 1, R[:, 3:6] + X * 1.9); look.keys(S["load"], "location", f0 - 1, R[:, 15:18]); look.keys(S["load"], "rotation_euler", f0 - 1, R[:, 18:21])

COST = dict(transparent_max_bounces=12, max_bounces=5, diffuse_bounces=2, glossy_bounces=2, transmission_bounces=4, adaptive_threshold=.025, adaptive_min_samples=16)
def update(S, f):
    c = bpy.context.scene.cycles                                 # here, since look.setup() comes after build()
    for k, v in COST.items():
        v = min(v, c.samples) if k == "adaptive_min_samples" else v
        if abs(getattr(c, k) - v) > 1e-6: setattr(c, k, v)
    for o, hide in (*((o, f >= LATE) for o in S["big"]), (S["far"], f >= 1200), *([(S["curtain"][0], f > 1130)] if "curtain" in S else []), (S["plugob"], f > 1313)):
        if o.hide_render != hide: o.hide_render = hide
