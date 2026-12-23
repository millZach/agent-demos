"""Grass Stains: the robot. build() makes it once, pose() sets a frame. Modelled in the rest pose of skeleton.py, every part in its own local frame."""
import bpy, numpy as np
from mathutils import Matrix
from geo import MB, spline, unit
import skeleton as S

WOOD, ALU, SOLE, TIP, CORD, DARK, LEATHER, SKIN, FELT, GLASS, BLADE, LENS, STEEL, WOOD2 = range(14)
rng = np.random.default_rng(11)

# ---------------------------------------------------------------- materials
class N:
    def __init__(s, name):
        s.m = bpy.data.materials.get(name) or bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def __call__(s, kind, **kw):
        n = s.t.nodes.new(kind if kind.startswith("ShaderNode") else "ShaderNode" + kind)
        for k, v in kw.items():
            if k.startswith("_"): setattr(n, k[1:], v)
            else: s.set(n, k.replace("__", " "), v)
        return n
    def set(s, n, key, v):
        i = n.inputs[int(key[1:])] if key[0] == "i" and key[1:].isdigit() else n.inputs[key]
        if isinstance(v, tuple) and len(v) == 2 and hasattr(v[0], "outputs"): s.t.links.new(v[0].outputs[v[1]], i)
        elif hasattr(v, "outputs"): s.t.links.new(v.outputs[0], i)
        else: i.default_value = v
    def math(s, op, a, b=0.0, c=None, clamp=False):
        n = s("Math", _operation=op, _use_clamp=clamp); s.set(n, "i0", a); s.set(n, "i1", b)
        if c is not None: s.set(n, "i2", c)
        return n
    def mix(s, f, a, b, mode="MIX"):
        n = s("Mix", _data_type="RGBA", _blend_type=mode); s.set(n, "i0", f); s.set(n, "i6", a); s.set(n, "i7", b); return (n, 2)
    def ramp(s, f, stops):
        n = s("ValToRGB"); s.set(n, "i0", f); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1) if len(c) == 3 else c
        return n
    def wc(s, scale=(1, 1, 1)):
        a = s("Attribute", _attribute_name="wc"); m = s("Mapping", Scale=scale); s.set(m, "Vector", (a, "Vector")); return m
    def noise(s, scale, detail=3, rough=0.55, dist=0.0): return s("TexNoise", Vector=s.wc(scale), Scale=1.0, Detail=detail, Roughness=rough, Distortion=dist)
    def bump(s, h, dist, strength=1.0): return s("Bump", Height=h, Distance=dist, Strength=strength)
    def done(s, sh, i="Surface"): s.set(s.out, i, sh); return s.m

def rgb(r, g, b): return (r, g, b, 1.0)
GLOBALS = {}                                                   # value nodes set per frame: dirt, sole

def dirty(n, col, rough, amount=1.0):
    """Mix a grass-green and soil smear over a colour. The amount follows the 'dirt' value (0 before the fall)."""
    v = n("Value"); v.label = "dirt"; v.outputs[0].default_value = 0; GLOBALS.setdefault("dirt", []).append(v)
    g = n("NewGeometry"); a = n("Attribute", _attribute_name="wc")
    big = n("TexNoise", Vector=n("Mapping", Vector=(a, "Vector"), Scale=(26, 26, 9)), Scale=1.0, Detail=5, Roughness=0.68)
    fine = n("TexNoise", Vector=n("Mapping", Vector=(a, "Vector"), Scale=(420, 420, 160)), Scale=1.0, Detail=2)
    mask = n.math("SUBTRACT", n.math("ADD", big, n.math("MULTIPLY", fine, 0.22)), 0.67)
    mask = n.math("MULTIPLY", n.math("MULTIPLY", mask, 7.0, clamp=True), n.math("MULTIPLY", v, amount), clamp=True)
    kind = n("TexNoise", Vector=n("Mapping", Vector=(a, "Vector"), Scale=(14, 14, 14)), Scale=1.0, Detail=2)
    mud = n.mix(n.math("GREATER_THAN", kind, 0.5), rgb(0.10, 0.145, 0.03), rgb(0.075, 0.045, 0.025))
    return n.mix(mask, col, mud), n.math("ADD", rough, n.math("MULTIPLY", mask, 0.4), clamp=True)

def smear(n, col, rough):
    """The long green smear with mud in it, down the front of one knee. Object values: smear 0..1, rub 0..1 (the finger has been there)."""
    a = n("Attribute", _attribute_type="OBJECT", _attribute_name="smear"); b = n("Attribute", _attribute_type="OBJECT", _attribute_name="rub"); o = n("TexCoord"); q = n("SeparateXYZ", Vector=(o, "Object")); x, y, z = (q, 0), (q, 1), (q, 2)
    tx = lambda sc, d=3: n("TexNoise", Vector=n("Mapping", Vector=(o, "Object"), Scale=sc), Scale=1.0, Detail=d, Roughness=0.62)
    line = n.math("ADD", n.math("MULTIPLY", z, 0.16), 0.0105); wob = n.math("MULTIPLY", n.math("SUBTRACT", tx((30, 30, 30), 2), 0.5), 0.016); dx = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", x, line), wob))
    across = n.math("SUBTRACT", 1.0, n.math("DIVIDE", dx, 0.0195)); top = n.math("MULTIPLY", n.math("SUBTRACT", 0.012, z), 90.0, clamp=True); end = n.math("MULTIPLY", n.math("ADD", z, 0.150), 16.0, clamp=True); front = n.math("MULTIPLY", n.math("SUBTRACT", y, 0.004), 160.0, clamp=True)
    streak = tx((620, 620, 34), 4); body = n.math("ADD", n.math("MULTIPLY", across, 1.25), n.math("MULTIPLY", n.math("SUBTRACT", streak, 0.52), 3.0)); m = n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", body, 1.0, clamp=True), n.math("MULTIPLY", top, end)), n.math("MULTIPLY", front, (a, "Fac")), clamp=True)
    d = n("VectorMath", _operation="DISTANCE"); n.set(d, "i0", (o, "Object")); n.set(d, "i1", (0.006, 0.042, -0.030)); fing = n.math("MULTIPLY", n.math("SUBTRACT", 0.0125, (d, "Value")), 160.0, clamp=True); m = n.math("MULTIPLY", m, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.math("MULTIPLY", fing, (b, "Fac")), 0.62)))
    clod = n.math("MULTIPLY", n.math("SUBTRACT", tx((330, 330, 120), 4), 0.575), 16.0, clamp=True); mud = n.math("MULTIPLY", clod, n.math("MULTIPLY", m, 1.6, clamp=True))
    c = n.mix(n.math("MULTIPLY", m, 0.94), col, n.mix(streak, rgb(0.064, 0.094, 0.008), rgb(0.172, 0.205, 0.022))); c = n.mix(mud, c, rgb(0.050, 0.030, 0.016)); return c, n.math("ADD", rough, n.math("MULTIPLY", m, 0.22), clamp=True), mud

def wood(name, base, dark, k=1.0):
    n = N(name); a = n("Attribute", _attribute_name="wc"); x = n("SeparateXYZ", Vector=(a, "Vector"))
    warp = n.noise((22, 22, 2.2), 3); slow = n.noise((60, 60, 1.2), 2)
    d = n.math("ADD", n.math("ADD", (x, 0), n.math("MULTIPLY", (x, 1), 0.42)), n.math("MULTIPLY", warp, 0.020))
    fr = n.math("FRACT", n.math("MULTIPLY", n.math("ADD", d, n.math("MULTIPLY", slow, 0.012)), 1 / 0.0041)); ring = n.ramp(fr, [(0, (1, 1, 1)), (0.16, (0.55, 0.55, 0.55)), (0.42, (0.06,) * 3), (0.9, (0.0,) * 3), (1, (0.9,) * 3)])
    pores = n.ramp(n.noise((1500, 1500, 26), 2, 0.6), [(0.42, (1, 1, 1)), (0.56, (0, 0, 0))])
    pore = n.math("MULTIPLY", pores, n.math("ADD", n.math("MULTIPLY", ring, 0.85), 0.15)); fib = n.noise((420, 420, 7), 3, 0.6)
    c = n.mix(n.math("MULTIPLY", ring, 0.32), base, dark); c = n.mix(n.math("MULTIPLY", pore, 0.55), c, tuple(np.array(dark) * (0.45, 0.42, 0.38, 1)))
    c = n.mix(0.55, c, n.ramp(fib, [(0.3, (0.80, 0.78, 0.75)), (0.7, (1.12, 1.12, 1.12))]), "MULTIPLY"); c = n.mix(0.5, c, n.ramp(slow, [(0.3, (0.88, 0.85, 0.80)), (0.7, (1.08, 1.08, 1.06))]), "MULTIPLY")
    c, r = dirty(n, c, n.math("ADD", 0.36, n.math("MULTIPLY", pore, 0.28)))
    h = n.math("ADD", n.math("MULTIPLY", pore, -1.0), n.math("MULTIPLY", fib, 0.45))
    if name == "ash": c, r, mud = smear(n, c, r); h = n.math("ADD", h, n.math("MULTIPLY", mud, 5.0))
    return n.done(n("BsdfPrincipled", Base__Color=c, Roughness=r, Normal=n.bump(h, 0.00012), Coat__Weight=0.12, Coat__Roughness=0.32, **{"Specular__IOR__Level": 0.45}))

def materials():
    M = [None] * 14
    M[WOOD] = wood("ash", rgb(0.62, 0.465, 0.295), rgb(0.38, 0.235, 0.115)); M[WOOD2] = wood("ash dark", rgb(0.40, 0.255, 0.135), rgb(0.20, 0.11, 0.05))
    n = N("aluminium"); t = n.noise((1, 1, 5200), 2); w = n.noise((90, 90, 90), 4, 0.65); sc = n.noise((900, 900, 60), 2)
    c, r = dirty(n, n.mix(w, rgb(0.56, 0.565, 0.57), rgb(0.70, 0.70, 0.705)), n.math("ADD", 0.24, n.math("MULTIPLY", w, 0.22)), 0.8)
    M[ALU] = n.done(n("BsdfPrincipled", Base__Color=c, Metallic=1.0, Roughness=r, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", t, 0.7), sc), 0.000035)))
    n = N("steel"); M[STEEL] = n.done(n("BsdfPrincipled", Base__Color=rgb(0.33, 0.325, 0.32), Metallic=1.0, Roughness=0.3))
    for i, name, per in ((SOLE, "rubber sole", 0), (TIP, "rubber fingertip", 0.00115)):
        n = N(name); v = n("Value"); v.label = "sole"; v.outputs[0].default_value = 0; GLOBALS.setdefault("sole" if i == SOLE else "tip", []).append(v)
        g = n.noise((160, 160, 160), 4, 0.6); f = n.noise((2600, 2600, 2600), 2); mask = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", g, 2.6), -0.75), v, clamp=True)
        c = n.mix(mask, n.mix(g, rgb(0.47, 0.405, 0.295), rgb(0.58, 0.505, 0.375)), n.mix(n.noise((70, 70, 70), 2), rgb(0.09, 0.15, 0.025), rgb(0.10, 0.07, 0.035)))
        h = n.math("MULTIPLY", f, 0.35)
        if per:
            q = n("Attribute", _attribute_type="OBJECT", _attribute_name="smear"); b_ = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", n.noise((300, 300, 300), 4), 3.2), -1.05), (q, "Fac"), clamp=True); c = n.mix(n.math("MULTIPLY", b_, 0.85), c, n.mix(n.noise((500, 500, 500), 2), rgb(0.06, 0.11, 0.012), rgb(0.085, 0.06, 0.028)))
        if per:
            a = n("Attribute", _attribute_name="wc"); x = n("SeparateXYZ", Vector=(a, "Vector")); q = n.noise((240, 240, 240), 1)
            rad = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("MULTIPLY", n.math("SUBTRACT", n.math("FRACT", (x, 0)), 0.5), 1.0), 2.0), n.math("POWER", (x, 2), 2.0)))
            h = n.math("ADD", h, n.math("MULTIPLY", 0.42, n.math("SINE", n.math("MULTIPLY", n.math("ADD", (x, 2), n.math("MULTIPLY", q, 0.0030)), 2 * np.pi / per))))
        M[i] = n.done(n("BsdfPrincipled", Base__Color=c, Roughness=0.52, Subsurface__Weight=0.12, Subsurface__Scale=0.002, Normal=n.bump(h, 0.00016), **{"Specular__IOR__Level": 0.4}))
    n = N("cord"); a = n("Attribute", _attribute_name="wc"); x = n("SeparateXYZ", Vector=(a, "Vector")); u, l = (x, 0), n.math("MULTIPLY", (x, 2), 1 / 0.0085)
    p1 = n.math("SINE", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", u, 4.0), l), 2 * np.pi)); p2 = n.math("SINE", n.math("MULTIPLY", n.math("SUBTRACT", n.math("MULTIPLY", u, 4.0), l), 2 * np.pi))
    h = n.math("MAXIMUM", p1, p2); tr = n.math("LESS_THAN", n.math("FRACT", n.math("ADD", u, n.math("MULTIPLY", l, 0.25))), 0.16)
    c = n.mix(n.math("MULTIPLY", tr, n.math("GREATER_THAN", p1, p2)), n.mix(n.math("MULTIPLY", h, 0.5), rgb(0.26, 0.20, 0.13), rgb(0.62, 0.52, 0.38)), rgb(0.36, 0.055, 0.035))
    M[CORD] = n.done(n("BsdfPrincipled", Base__Color=c, Roughness=0.75, Normal=n.bump(h, 0.0004), Sheen__Weight=0.2))
    n = N("dark"); M[DARK] = n.done(n("BsdfPrincipled", Base__Color=rgb(0.012, 0.012, 0.013), Roughness=0.55))
    n = N("leather"); g = n.noise((900, 900, 900), 3, 0.6); w = n.noise((60, 60, 60), 3)
    c, r = dirty(n, n.mix(w, rgb(0.20, 0.095, 0.045), rgb(0.34, 0.175, 0.085)), 0.5)
    M[LEATHER] = n.done(n("BsdfPrincipled", Base__Color=c, Roughness=r, Normal=n.bump(g, 0.00022)))
    n = N("coat skin"); M[SKIN] = n.done(n("BsdfPrincipled", Base__Color=rgb(0.40, 0.30, 0.195), Roughness=0.95, Normal=n.bump(n.noise((1200, 1200, 1200), 2), 0.0004)))
    n = N("ear felt"); w = n.noise((120, 120, 60), 4); c = n.mix(w, rgb(0.44, 0.315, 0.205), rgb(0.56, 0.42, 0.29)); b = n.bump(n.noise((1800, 1800, 700), 3), 0.0003)
    M[FELT] = n.done(n("MixShader", i0=0.30, i1=n("BsdfPrincipled", Base__Color=c, Roughness=0.9, Normal=b, Sheen__Weight=0.3), i2=n("BsdfTranslucent", Color=rgb(0.62, 0.40, 0.235))))
    n = N("eye glass"); fr = n("Fresnel", IOR=1.85); M[GLASS] = n.done(n("MixShader", i0=fr, i1=n("BsdfTransparent", Color=rgb(0.86, 0.87, 0.86)), i2=n("BsdfGlossy", Color=rgb(1, 1, 1), Roughness=0.004)))
    n = N("iris blade"); w = n.noise((40, 2600, 40), 2); M[BLADE] = n.done(n("BsdfPrincipled", Base__Color=rgb(0.16, 0.145, 0.13), Metallic=0.35, Roughness=n.math("ADD", 0.34, n.math("MULTIPLY", w, 0.2)), Normal=n.bump(w, 0.00003)))
    n = N("inner lens"); M[LENS] = n.done(n("BsdfPrincipled", Base__Color=rgb(0.004, 0.004, 0.007), Roughness=0.03, Coat__Weight=1.0, Coat__Roughness=0.02, **{"Thin__Film__Thickness": 420.0, "Thin__Film__IOR": 1.38}))
    return M

def hair_material():
    n = N("coat"); r = n("Attribute", _attribute_name="shade"); t = n("Attribute", _attribute_name="tint")
    c = n.mix((r, "Fac"), rgb(0.50, 0.375, 0.235), rgb(0.80, 0.675, 0.505)); c = n.mix((t, "Alpha"), c, (t, "Color"))
    h = n("BsdfHairPrincipled", _parametrization="COLOR", Color=c, Roughness=0.42, IOR=1.55); n.set(h, "Radial Roughness", 0.55)
    if "Random Roughness" in h.inputs: n.set(h, "Random Roughness", 0.2)
    return n.done(h)

# ---------------------------------------------------------------- coated surfaces: grids (a = along the lie of the hair, b = around)
def tube_grid(path, w, d, ref, e=2.2, na=60, nb=72, round_=0.012):
    m = MB(); m.loft(path, w, d, 0, ref=ref, e=e, n=nb, k=na, r=round_, caps=False); P = m.v[0].reshape(-1, nb, 3); return np.concatenate([P, P[:, :1]], 1)
def chest_r(z):
    q = np.interp(z, [0.018, 0.045, 0.085, 0.13, 0.175, 0.205, 0.226, 0.240], np.arange(8)); k = spline(np.column_stack([np.arange(8) * 1.0, np.zeros(8), np.zeros(8), [0.083, 0.099, 0.115, 0.126, 0.127, 0.116, 0.088, 0.052], [0.060, 0.071, 0.081, 0.087, 0.084, 0.075, 0.060, 0.040]]), 200)
    return np.interp(q, k[:, 0], k[:, 3]), np.interp(q, k[:, 0], k[:, 4])
def chest_pt(th, z, s=1.0, off=0.0):
    """th = 0 at the front (+Y), positive towards +X."""
    a, b = chest_r(z); e = 2.25; c, n = np.cos(th), np.sin(th)
    return np.stack(np.broadcast_arrays((a * s + off) * np.sign(n) * np.abs(n) ** (2 / e), (b * s + off) * np.sign(c) * np.abs(c) ** (2 / e) - 0.004, z), -1)
def window(z): return 0.60 * np.sqrt(np.clip(np.sin(np.pi * np.clip((z - 0.028) / 0.158, 0, 1)), 0, 1)) + 1e-3
def chest_grid():
    z = np.linspace(0.238, 0.020, 84)[:, None]; v = np.linspace(0, 1, 220)[None]; w = window(z); return chest_pt(w + (2 * np.pi - 2 * w) * v, z)

HC = np.array([0, 0.018, 0.080])                                # head centre in the head's frame
def head_pt(d, off=0.0):
    d = unit(d); x, y, z = d[..., 0], d[..., 1], d[..., 2]
    ax = 0.0735 * (1 + 0.06 * z) * (1 - 0.24 * np.clip(-z, 0, 1) ** 1.4); ay = np.where(y > 0, 0.080 + 0.006 * np.clip(-z, 0, 1), 0.079); az = np.where(z > 0, 0.078, 0.084); e = 2.25
    r = (np.abs(x / ax) ** e + np.abs(y / ay) ** e + np.abs(z / az) ** e) ** (-1 / e)
    f = np.clip(y, 0, 1)
    r = r + 0.0045 * np.exp(-((z - 0.42) / 0.16) ** 2) * f * np.exp(-(np.abs(x) - 0.45) ** 2 / 0.07) - 0.0030 * np.exp(-(x / 0.30) ** 2 - ((z - 0.02) / 0.30) ** 2) * f + 0.0050 * np.exp(-(x / 0.42) ** 2 - ((z + 0.55) / 0.30) ** 2) * f
    return HC + d * (r + off)[..., None]
CAP_AXIS = unit(np.array([0, -0.90, 0.44])); CAP_U = np.array([1.0, 0, 0]); CAP_V = np.cross(CAP_AXIS, CAP_U)
def cap_edge(az):
    """Half opening of the coat on the back of the head, by angle around its axis (pi/2 = towards the forehead)."""
    return np.radians(94) + np.radians(9) * np.sin(az) - np.radians(13) * np.exp(-((np.angle(np.exp(1j * (az - np.pi / 2)))) / 0.42) ** 2) - np.radians(7) * np.cos(2 * az)
def cap_grid(na=60, nb=160, off=0.0015):
    az = np.linspace(0, 2 * np.pi, nb)[None]; a = np.linspace(0.015, 1, na)[:, None] * cap_edge(az)
    d = np.cos(a)[..., None] * CAP_AXIS + np.sin(a)[..., None] * (np.cos(az)[..., None] * CAP_U - np.sin(az)[..., None] * CAP_V); return head_pt(d, off)

EYES = []
for s, k in S.SIDES:
    d = unit(np.array([k * 0.545, 0.81, 0.13])); EYES.append((s, k, d))
EYE_R, DOME = 0.0262, 0.0305
def eye_frame(k, d):
    z = unit(d * np.array([1, 1, 0.55])); x = unit(np.cross([0, 0, 1.0], z)); y = np.cross(z, x); M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = x, y, z; M[:3, 3] = head_pt(d) - z * 0.0045; return M        # z looks out of the eye

EAR_L = 0.246
EAR_BASE = {1.0: np.array([0.043, -0.006, 0.148]), -1.0: np.array([-0.043, -0.006, 0.148])}
def ear_pt(u, v, k, swivel, lift, curl, off=0.0):
    """Point on an ear in the head's frame. u 0..1 along it, v -1..1 across it."""
    half = 0.0430 * np.sin(np.pi * np.clip(u * 0.962 + 0.038, 0, 1) ** 0.86) ** 0.62 * (1 - 0.16 * u) + 0.003 * (1 - u) + 1e-4
    phi = np.interp(u, [0, 0.12, 0.3, 0.6, 0.85, 1], [2.55, 2.25, 1.72, 1.22, 0.95, 0.75]); r = half * 1.12 / phi; a = phi * v
    U = np.linspace(0, 1, 40); ang = lift + curl * U ** 1.6 - 0.16 * np.sin(np.pi * U) + 0.10 * U ** 3; cy, cz = np.r_[0, np.cumsum(-np.sin(ang[1:]))] / 39 * EAR_L, np.r_[0, np.cumsum(np.cos(ang[1:]))] / 39 * EAR_L
    g = np.interp(u, U, ang); py, pz = np.interp(u, U, cy), np.interp(u, U, cz)
    x = (r + off) * np.sin(a); q = r - (r + off) * np.cos(a)                                      # q: towards the opening
    y, z = py + q * np.cos(g), pz + q * np.sin(g)
    sp = k * (0.27 + 0.16 * u ** 2); x, z = x * np.cos(sp) + z * np.sin(sp), -x * np.sin(sp) + z * np.cos(sp)
    c, n = np.cos(-swivel), np.sin(-swivel); return np.stack([c * x - n * y, n * x + c * y, z], -1) + EAR_BASE[k]

class Coat:
    """Short hair on one part, rooted in a grid."""
    def __init__(s, name, P, density, length, mat, seed, lay=1.0, flow=None, uv=False):
        r = np.random.default_rng(seed); a, b = P.shape[:2]
        A, B, C, D = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]; nr = np.cross(B - A, D - A) + np.cross(D - C, B - C); area = np.linalg.norm(nr, axis=-1) / 2
        N_ = int(area.sum() * 1e4 * density); s.n = N_; pick = r.choice(area.size, N_, p=(area / area.sum()).ravel()); i, j = np.unravel_index(pick, area.shape); u, v = r.random((2, N_))[..., None]
        s.root = A[i, j] * (1 - u) * (1 - v) + B[i, j] * u * (1 - v) + C[i, j] * u * v + D[i, j] * (1 - u) * v
        s.uv = np.column_stack([(i + u[:, 0]) / (a - 1), (j + v[:, 0]) / (b - 1)])
        n = unit(nr[i, j]); c = P.reshape(-1, 3).mean(0); n = n * np.sign((n * (s.root - c)).sum(-1))[:, None] if not uv else n; s.nor = n
        f = unit(B - A)[i, j] if flow is None else np.broadcast_to(flow, n.shape); f = unit(f - (f * n).sum(-1, keepdims=True) * n); side = np.cross(n, f)
        q = s.root * 1.0; w = np.zeros(N_); w2 = np.zeros(N_)
        for m in range(10):
            kk = r.normal(0, 1, 3); kk *= r.uniform(35, 170) / np.linalg.norm(kk); w += np.sin(q @ kk + r.uniform(0, 6.3)) / 3.2; w2 += np.sin(q @ kk * 2.3 + r.uniform(0, 6.3)) / 3.2
        cell = np.floor(q / 0.0052 + 0.35 * np.sin(q[:, [1, 2, 0]] * 900)).astype(int); h = (cell * (73856093, 19349663, 83492791)).sum(1) % 9973; tuft = np.random.default_rng(5).normal(0, 1, (9973, 3))[h]
        turn = 0.40 * w + 0.22 * r.normal(0, 1, N_) + 0.20 * tuft[:, 0]; d = f * np.cos(turn)[:, None] + side * np.sin(turn)[:, None]
        L = length * (0.86 + 0.14 * w2 + 0.10 * tuft[:, 1]) * np.where(r.random(N_) < 0.22, r.uniform(0.45, 0.8, N_), 1) * r.uniform(0.9, 1.1, N_); s.len = L
        lay_ = np.clip(lay * (0.62 + 0.13 * w2 + 0.10 * tuft[:, 2] + 0.07 * r.normal(0, 1, N_)), 0.05, 0.93); T = np.array([0, 0.22, 0.48, 0.75, 1.0])
        o = np.zeros((N_, 5, 3)); curl = r.normal(0, 0.10, (N_, 3))
        for k in range(1, 5):
            tm = (T[k] + T[k - 1]) / 2; bend = np.clip(lay_ * (0.25 + 1.15 * tm), 0, 0.985)[:, None]; g = unit(n * np.sqrt(1 - bend ** 2) + d * bend + curl * tm); o[:, k] = o[:, k - 1] + g * (L * (T[k] - T[k - 1]))[:, None]
        s.off = o; s.T = T; s.cur = None
        cu = bpy.data.hair_curves.new(name); cu.add_curves([5] * N_); s.data = cu; rad = np.tile(np.array([1.0, 0.98, 0.88, 0.62, 0.16]), N_) * np.repeat(r.uniform(0.75, 1.2, N_), 5); s.rad0 = rad
        s.radius(0.000105)
        at = cu.attributes.new("shade", "FLOAT", "CURVE"); at.data.foreach_set("value", np.clip(0.55 + 0.20 * r.normal(0, 1, N_) + 0.10 * w, 0, 1).astype("f4"))
        s.tint = np.zeros((N_, 4), "f4"); at = cu.attributes.new("tint", "FLOAT_COLOR", "CURVE"); s.set_tint()
        cu.materials.append(mat); s.obj = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(s.obj); s.write(s.root[:, None] + o)
    def radius(s, r):
        at = s.data.attributes.get("radius") or s.data.attributes.new("radius", "FLOAT", "POINT"); at.data.foreach_set("value", (s.rad0 * r).astype("f4"))
    def set_tint(s): s.data.attributes["tint"].data.foreach_set("color", s.tint.ravel())
    def write(s, P): s.data.attributes["position"].data.foreach_set("vector", P.astype("f4").ravel()); s.data.update_tag()
    def lean(s, v):
        """v (n, 3): push on every hair in the part's frame, in units of its length at the tip."""
        o = s.off + v[:, None] * (s.len[:, None] * s.T ** 1.7)[..., None]
        o = o * (np.linalg.norm(s.off, axis=-1) / np.maximum(np.linalg.norm(o, axis=-1), 1e-9))[..., None]
        low = (o * s.nor[:, None]).sum(-1); need = 0.13 * s.len[:, None] * s.T; o += np.maximum(need - low, 0)[..., None] * s.nor[:, None]; s.write(s.root[:, None] + o)

# ---------------------------------------------------------------- hard parts
def disc(r, h, c=0.0012): return [(-h / 2, r - c), (-h / 2 + c, r), (h / 2 - c, r), (h / 2, r - c)]
def washer(m, at, ax, r, h, mat=ALU): m.lathe(disc(r, h), mat, at, ax)
def piping(m, P, r=0.0021, mat=LEATHER, closed=True): m.tube(P, r, mat, n=8, closed=closed)

def limb_ends(m, G, axis_ref=(1, 0, 0)):
    for e in (0, -1):
        R = G[e, :-1]; c = R.mean(0); piping(m, c + (R - c) * 1.0 + unit(R - c) * 0.0004)

def build_part(name, k, coats):
    m = MB(); X = (1, 0, 0); Y = (0, 1, 0); Z = (0, 0, 1)
    if name == "pelvis":
        a = np.linspace(-1, 1, 9); m.loft(np.column_stack([a * 0.060, -0.004 + 0 * a, -0.012 - 0.018 * np.abs(a) ** 2.2]), 0.062 - 0.016 * np.abs(a) ** 2, 0.034 - 0.006 * a ** 2, WOOD, ref=Y, e=2.8, n=40, k=40, r=0.005)
        th = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        for z, s, h in ((0.020, 1.0, 0.017), (-0.004, 0.93, 0.010)):
            for j in range(3):                                                       # laminated hoop: three bent strips with a glue line
                c = np.stack([np.sin(th) * (0.083 * s - j * 0.0024), np.cos(th) * (0.056 * s - j * 0.0024) - 0.003, np.full(72, z)], -1); hoop(m, c, 0.0023, h - 0.0008 * j, WOOD if j != 1 else WOOD2)
        for sx in (-1, 1):
            m.lathe([(0.048, 0.012), (0.050, 0.024), (0.0535, 0.0285), (0.066, 0.0315), (0.0685, 0.0305), (0.0685, 0.0275), (0.060, 0.0265)], ALU, (0, 0, -0.030), (sx, 0, 0), 48)
            for y in (-0.030, 0.026): m.loft([(sx * 0.052, y * 0.7, -0.020), (sx * 0.066, y, 0.000), (sx * 0.072, y * 0.95, 0.020)], 0.012, 0.0055, ALU, ref=Y, e=5, r=0.0012); m.bolt((sx * 0.0755, y * 0.95, 0.020), (sx, 0, 0), 0.0036, 0.0022, STEEL, DARK)
        for y in (-0.058, 0.052): m.bolt((0, y, 0.020), (0, np.sign(y), 0), 0.0036, 0.0022, STEEL, DARK)
        m.lathe([(0.004, 0.022), (0.008, 0.0235), (0.020, 0.0235), (0.024, 0.021), (0.026, 0.012)], ALU, (0, -0.004, 0), Z)
        for y in (-0.034, 0.028): m.lathe(disc(0.004, 0.026, 0.0005), ALU, (0, y, 0.006), Z, 20)
    elif name == "chest":
        G = chest_grid(); m.grid(G, SKIN); piping(m, np.concatenate([G[:, 0], G[::-1, -1]]), 0.0022, closed=True)
        th = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        for j in range(3): hoop(m, np.stack([np.sin(th) * (0.0815 - j * 0.0024), np.cos(th) * (0.0585 - j * 0.0024) - 0.004, np.full(72, 0.012)], -1), 0.0023, 0.020 - 0.0008 * j, WOOD if j != 1 else WOOD2)
        a = np.linspace(-1.25, 1.25, 40)
        for i, z in enumerate((0.052, 0.080, 0.108, 0.136, 0.164)):                  # bent ribs seen through the front
            q = chest_pt(a, z + 0.010 * (np.abs(a) / 1.25) ** 1.5, off=-0.0075); m.loft(q, 0.0105, 0.0048, WOOD, ref=Z, e=3.2, n=20, k=60, r=0.0012)
        z = np.linspace(0.030, 0.186, 12); m.loft(chest_pt(0 * z, z, off=-0.0025), 0.013, 0.0052, WOOD2, ref=X, e=3.4, n=24, k=40, r=0.0015)
        for z in (0.052, 0.080, 0.108, 0.136, 0.164): p = chest_pt(np.array(0.0), np.array(z), off=0.0002); m.bolt(p, (0, 1, 0), 0.0027, 0.0016, STEEL, DARK)
        soundbox(m)
        m.loft([(-0.146, 0, 0.199), (-0.118, -0.004, 0.217), (-0.055, -0.011, 0.234), (0, -0.013, 0.238), (0.055, -0.011, 0.234), (0.118, -0.004, 0.217), (0.146, 0, 0.199)], [0.026, 0.030, 0.036, 0.040, 0.036, 0.030, 0.026], [0.013, 0.013, 0.012, 0.012, 0.012, 0.013, 0.013], WOOD, ref=Y, e=3.0, n=32, k=60, r=0.004)
        for sx in (-1, 1):
            m.lathe([(0.100, 0.018), (0.108, 0.0265), (0.120, 0.0285), (0.137, 0.0290), (0.1395, 0.0280), (0.1395, 0.0255), (0.130, 0.0245)], ALU, (0, 0, 0.197), (sx, 0, 0), 48)
            for y in (-0.017, 0.010): m.bolt((sx * 0.110, y, 0.2275), (sx * 0.28, 0, 1), 0.0036, 0.0022, STEEL, DARK)
        th = np.linspace(0, 2 * np.pi, 72, endpoint=False); m.grid(np.stack([chest_pt(th, np.full(72, 0.2372)) * (q, q, 1) + (0, -0.012 * (1 - q), 0.0012 * (1 - q)) for q in (1.0, 0.8, 0.45)]), LEATHER, closed=(False, True))
        m.lathe([(0.236, 0.0225), (0.241, 0.0235), (0.248, 0.0225), (0.250, 0.014)], ALU, (0, -0.012, 0), Z)
        zs = np.array([0.062, 0.096, 0.130, 0.164])                                  # wooden toggles down the back
        for z in zs:
            p = chest_pt(np.array(np.pi), np.array(z), off=0.0125); m.loft(p + np.array([[-0.0125, 0, 0], [0, 0, 0], [0.0125, 0, 0]]), [0.0058, 0.0074, 0.0058], [0.0058, 0.0074, 0.0058], WOOD2, ref=Z, n=20, k=16, r=0.0028)
            for sx in (-1, 1): m.tube([p + (sx * 0.0035, 0.0005, 0), p + (sx * 0.004, -0.0035, 0), p + (sx * 0.0125, 0.0015, 0.001), p + (sx * 0.026, 0.0105, 0.0)], 0.0012, CORD, n=8, k=14)
        z = np.linspace(0.225, 0.030, 40); piping(m, chest_pt(np.full(40, np.pi), z, off=0.0004), 0.0016, closed=False)
    elif name.startswith("thigh"):
        m.ball(0.0262, ALU); m.lathe([(0.012, 0.0265), (0.020, 0.0255), (0.0235, 0.0215), (0.0245, 0.015)], ALU, axis=(k, 0, 0)); m.bolt((k * 0.0245, 0, 0), (k, 0, 0), 0.0062, 0.0036, STEEL, DARK)
        for a in np.arange(6) * np.pi / 3: m.bolt((k * 0.0236, 0.0185 * np.cos(a), 0.0185 * np.sin(a)), (k, 0, 0), 0.0021, 0.0014, STEEL, DARK)
        G = coats["path_" + name]; m.grid(G, SKIN, closed=(False, False)); limb_ends(m, G)
        m.loft([(0, 0, -0.012), (0, 0.001, -0.05), (0, 0.003, -0.09)], [0.030, 0.036, 0.05], [0.034, 0.042, 0.05], WOOD, e=2.5, r=0.003)
        m.loft([(0, 0.006, -0.235), (0, 0.005, -0.275), (0, 0.004, -0.300)], [0.044, 0.036, 0.0315], [0.046, 0.042, 0.036], WOOD, e=2.7, r=0.003)
        m.lathe([(-0.268, 0.0205), (-0.2675, 0.0238), (-0.2735, 0.0238), (-0.274, 0.0205)], ALU, (0, 0.005, 0), Z)
        for sx in (-1, 1):
            fork(m, sx * 0.0152, (0.004, -0.34), (0.005, -0.288), 0.0245, 0.017, 0.0058); m.bolt((sx * 0.0181, 0.004, -0.34), (sx, 0, 0), 0.0082, 0.0044, STEEL, DARK)
            for y in (-0.007, 0.017): m.bolt((sx * 0.0181, y, -0.292), (sx, 0, 0), 0.0026, 0.0016, STEEL, DARK)
    elif name.startswith("shin"):
        m.lathe([(-0.0115, 0.0205), (-0.0105, 0.0222), (-0.005, 0.0222), (-0.0025, 0.0185), (0.0025, 0.0185), (0.005, 0.0222), (0.0105, 0.0222), (0.0115, 0.0205)], ALU)
        m.loft([(0, 0.001, -0.014), (0, 0.000, -0.040), (0, -0.001, -0.058)], [0.018, 0.024, 0.030], [0.030, 0.034, 0.032], WOOD, e=2.8, r=0.003)
        for sx in (-1, 1):
            m.loft([(sx * 0.0085, 0, -0.036), (sx * 0.0145, -0.003, -0.075), (sx * 0.0225, -0.010, -0.135), (sx * 0.0205, -0.014, -0.215), (sx * 0.0135, -0.0145, -0.300), (sx * 0.0080, -0.014, -0.368)], [0.0105, 0.0115, 0.0110, 0.0105, 0.0100, 0.0095], [0.031, 0.032, 0.031, 0.026, 0.021, 0.018], WOOD, e=2.9, n=36, k=70, r=0.003)
            fork(m, sx * 0.0128, (-0.014, -0.40), (-0.014, -0.352), 0.0165, 0.0125, 0.0046); m.bolt((sx * 0.0151, -0.014, -0.40), (sx, 0, 0), 0.0060, 0.0034, STEEL, DARK)
        m.loft([(0, 0.0275, 0.016), (0, 0.0345, -0.004), (0, 0.0370, -0.030), (0, 0.0335, -0.058), (0, 0.0250, -0.086)], [0.030, 0.0465, 0.0510, 0.0440, 0.0240], [0.0065, 0.0095, 0.0105, 0.0090, 0.0060], WOOD, ref=X, e=2.3, n=56, k=60, r=0.0030)     # knee cap
        m.loft([(0, 0.012, -0.046), (0, 0.033, -0.046)], 0.016, 0.010, ALU, ref=X, e=5, r=0.001)
        for z_, y_ in ((-0.066, 0.0352), (0.000, 0.0385)): m.bolt((0, y_, z_), (0, 1, 0.30 if z_ > -0.01 else -0.28), 0.0033, 0.0017, STEEL, DARK)
        for z, y, h in ((-0.115, -0.008, 0.0405), (-0.245, -0.0142, 0.0330)):
            m.lathe(disc(0.0036, h + 0.014, 0.0005), ALU, (0, y, z), X, 24); m.lathe([(-h / 2 + 0.006, 0.0062), (-h / 2 + 0.0085, 0.0072), (0, 0.0052), (h / 2 - 0.0085, 0.0072), (h / 2 - 0.006, 0.0062)], WOOD2, (0, y, z), X, 28)
            for sx in (-1, 1): m.bolt((sx * (h / 2 + 0.0065), y, z), (sx, 0, 0), 0.0046, 0.0024, STEEL, DARK)
        for z in (-0.078, -0.345): q = np.linspace(0, 2 * np.pi, 40, endpoint=False); [m.tube(np.stack([np.cos(q) * w, np.sin(q) * d + y, np.full(40, z + j * 0.0021)], -1), 0.00115, CORD, n=8, closed=True) for j in range(5) for w, d, y in [((0.0215, 0.0175, -0.003) if z > -0.2 else (0.0152, 0.0112, -0.0142))]]
    elif name.startswith("foot"):
        m.lathe(disc(0.0150, 0.0195), ALU)
        m.loft([(0, 0.000, -0.004), (0, 0.030, -0.022), (0, 0.068, -0.037), (0, 0.104, -0.047)], [0.022, 0.036, 0.054, 0.070], [0.024, 0.019, 0.015, 0.012], WOOD, e=2.8, n=40, k=40, r=0.003)
        m.loft([(0, -0.002, -0.006), (0, -0.024, -0.026), (0, -0.040, -0.050)], [0.020, 0.026, 0.034], [0.022, 0.018, 0.018], WOOD, e=2.7, r=0.003)
        y = np.array([-0.0600, -0.050, -0.030, 0.000, 0.040, 0.075, 0.100, 0.1120]); w = np.array([0.040, 0.054, 0.060, 0.054, 0.062, 0.080, 0.087, 0.086])
        zz = np.array([-0.0655, -0.0658, -0.0658, -0.0645, -0.0640, -0.0655, -0.0658, -0.0650]); m.loft(np.column_stack([0 * y, y, zz]), w, [0.017, 0.0184, 0.0184, 0.018, 0.0175, 0.018, 0.0184, 0.017], SOLE, ref=X, e=3.6, n=60, k=70, r=0.006)
        for y_, x_ in ((0.070, 0.017), (0.070, -0.017), (0.092, 0.0), (-0.034, 0.0)): m.bolt((x_, y_, np.interp(y_, [-0.034, 0.070, 0.092], [-0.0325, -0.0305, -0.0375])), (0, 0.30 if y_ > 0 else -0.7, 1), 0.0034, 0.0020, STEEL, DARK)
    elif name.startswith("toes"):
        m.lathe(disc(0.0042, 0.088, 0.0008), ALU, (0, 0.002, 0.004), X, 28)
        for j, (x, L, w, sp) in enumerate(((-0.0315, 0.070, 0.0245, -0.12), (-0.0095, 0.066, 0.0180, -0.03), (0.0075, 0.061, 0.0170, 0.05), (0.0235, 0.054, 0.0165, 0.14), (0.0380, 0.045, 0.0160, 0.25))):
            x, sp = x * k, sp * k; q = np.array([(0, 0.004, -0.0095), (0.35, 0.0, -0.0070), (0.72, 0, -0.0092), (1.0, 0, -0.0105)]); p = np.column_stack([x + sp * q[:, 0] * L, 0.004 + q[:, 0] * L, q[:, 2]])
            m.loft(p, [w * 0.90, w * 0.90, w * 0.98, w * 0.94], [0.0165, 0.0150, 0.0150, 0.0135], SOLE, ref=X, e=4.2, n=48, k=30, r=0.0036)
            for q_ in (0.34, 0.60, 0.84): c_ = p[0] + (p[3] - p[0]) * q_ + np.array([0, 0, -0.0042 + 0.0008]); m.loft([c_ + (-w * 0.50, 0, 0), c_ + (w * 0.50, 0, 0)], 0.0016, 0.0062, DARK, ref=Y, e=3, n=12, k=6, r=0.0006)
            m.loft(p[:3] + np.array([[0, -0.002, 0.0062], [0, 0, 0.0070], [0, -0.004, 0.0074]]), [w * 0.74, w * 0.76, w * 0.66], 0.0072, WOOD, ref=X, e=2.8, n=24, k=20, r=0.0028)
    elif name.startswith("upperarm"):
        m.ball(0.0238, ALU); m.lathe([(0.010, 0.0240), (0.0180, 0.0230), (0.0212, 0.0190), (0.0220, 0.0130)], ALU, axis=(k, 0, 0)); m.bolt((k * 0.0220, 0, 0), (k, 0, 0), 0.0055, 0.0032, STEEL, DARK)
        G = coats["path_" + name]; m.grid(G, SKIN); limb_ends(m, G)
        m.loft([(0, 0, -0.012), (k * 0.004, 0, -0.045), (k * 0.007, 0, -0.08)], [0.024, 0.028, 0.036], [0.026, 0.030, 0.036], WOOD, e=2.5, r=0.003)
        m.loft([(k * 0.014, -0.002, -0.168), (k * 0.0175, -0.003, -0.200), (k * 0.0195, -0.004, -0.218)], [0.030, 0.0265, 0.024], [0.030, 0.027, 0.024], WOOD, e=2.7, r=0.0025)
        for sx in (-1, 1): fork(m, k * 0.020 + sx * 0.0112, (-0.004, -0.25), (-0.004, -0.211), 0.0170, 0.0110, 0.0046); m.bolt((k * 0.020 + sx * 0.0135, -0.004, -0.25), (sx, 0, 0), 0.0058, 0.0032, STEEL, DARK)
    elif name.startswith("forearm"):
        m.lathe([(-0.0085, 0.0145), (-0.0075, 0.0158), (-0.003, 0.0158), (-0.0015, 0.0135), (0.0015, 0.0135), (0.003, 0.0158), (0.0075, 0.0158), (0.0085, 0.0145)], ALU)
        G = coats["path_" + name]; m.grid(G, SKIN); limb_ends(m, G)
        m.loft([(0, 0, -0.010), (k * 0.002, 0.001, -0.032), (k * 0.003, 0.002, -0.055)], [0.014, 0.020, 0.030], [0.021, 0.024, 0.030], WOOD, e=2.7, r=0.0025)
        for sy in (-1, 1): m.loft([(k * 0.009, 0.006 + sy * 0.009, -0.140), (k * 0.0115, 0.0085 + sy * 0.0115, -0.178), (k * 0.0132, 0.010 + sy * 0.0080, -0.214)], [0.0125, 0.0115, 0.0105], [0.0085, 0.0078, 0.0075], WOOD, ref=X, e=2.8, n=28, k=30, r=0.0022)
        m.lathe([(-0.206, 0.0085), (-0.2065, 0.0155), (-0.2085, 0.0165), (-0.2155, 0.0165), (-0.2175, 0.0150), (-0.2180, 0.0085)], ALU, (k * 0.0134, 0.010, 0), Z, 36)
        for a in (0, np.pi): m.bolt((k * 0.0134, 0.010 + 0.0165 * np.cos(a), -0.212), (0, np.cos(a), 0), 0.0026, 0.0014, STEEL, DARK)
    elif name.startswith("hand"):
        m.ball(0.0112, ALU); m.lathe([(-0.008, 0.0085), (-0.0095, 0.0125), (-0.0165, 0.0130), (-0.018, 0.0110)], ALU, axis=Z)
        for i, fn in enumerate(S.FINGERS[1:]):
            b = S.PIVOT[f"{fn}1_{'R' if k > 0 else 'L'}"] - S.PIVOT[f"hand_{'R' if k > 0 else 'L'}"]; w = 0.0135 if i < 3 else 0.0120
            m.loft([(k * 0.0010, b[1] * 0.42, -0.0145), (k * 0.0042, b[1] * 0.78, -0.045), (k * 0.0030, b[1], b[2] + 0.0055)], [w * 0.82, w * 0.95, w], [0.0070, 0.0082, 0.0090], WOOD, ref=Y, e=2.8, n=28, k=30, r=0.0022)
            clevis(m, b, k, w)
        m.loft([(-k * 0.0052, 0.002, -0.018), (-k * 0.0062, 0.001, -0.045), (-k * 0.0056, 0.001, -0.077)], [0.038, 0.056, 0.063], [0.0070, 0.0080, 0.0070], LEATHER, ref=Y, e=3.0, n=44, k=36, r=0.0030)
        m.loft([(-k * 0.0105, 0.016, -0.026), (-k * 0.0122, 0.0165, -0.042), (-k * 0.0100, 0.014, -0.056)], [0.018, 0.023, 0.016], [0.0085, 0.0110, 0.0070], TIP, ref=Y, e=2.4, n=36, k=30, r=0.0040)
        m.loft([(-k * 0.0098, -0.014, -0.028), (-k * 0.0112, -0.0165, -0.045), (-k * 0.0098, -0.018, -0.060)], [0.016, 0.019, 0.015], [0.0080, 0.0095, 0.0070], TIP, ref=Y, e=2.4, n=36, k=30, r=0.0038)
        m.loft([(-k * 0.0098, -0.027, -0.0705), (-k * 0.0108, 0.001, -0.0690), (-k * 0.0098, 0.0285, -0.0725)], [0.0125, 0.0140, 0.0125], [0.0070, 0.0085, 0.0070], TIP, ref=Z, e=2.6, n=32, k=36, r=0.0036)
        b = S.PIVOT[f"thumb1_{'R' if k > 0 else 'L'}"] - S.PIVOT[f"hand_{'R' if k > 0 else 'L'}"]; m.loft([(-k * 0.0005, 0.008, -0.012), (-k * 0.003, 0.018, -0.015), b * 0.97], [0.016, 0.015, 0.014], [0.012, 0.012, 0.0115], WOOD, ref=X, e=2.6, r=0.003)
        for y in (-0.018, 0.0, 0.018): m.bolt((k * 0.0080, y * 0.75, -0.046), (k, 0, 0), 0.0021, 0.0013, STEEL, DARK)
    elif name[:-3] in S.FINGERS: finger(m, name, k)
    elif name == "head": head(m)
    return m

def hoop(m, c, t, h, mat):
    """Flat bent strip: thickness t outwards, height h."""
    c = np.asarray(c); g = np.roll(c, -1, 0) - np.roll(c, 1, 0); o = unit(np.cross(g, (0, 0, 1.0))); o *= np.sign((o * (c - c.mean(0))).sum(-1).mean()); q = min(t, h) * 0.22; z = np.array([0, 0, 1.0])
    prof = [(t/2 - q, h/2), (t/2, h/2 - q), (t/2, -h/2 + q), (t/2 - q, -h/2), (-t/2 + q, -h/2), (-t/2, -h/2 + q), (-t/2, h/2 - q), (-t/2 + q, h/2)]
    P = np.stack([c + o * a + z * b for a, b in prof], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    C = np.stack([np.broadcast_to([b for a, b in prof], P.shape[:2]), np.broadcast_to([a for a, b in prof], P.shape[:2]), np.broadcast_to(L[:, None], P.shape[:2])], -1) + rng.uniform(0, 5, 3); m.grid(P, mat, C, closed=(True, True), flip=True)

def fork(m, x, joint, root, r1, r2, h):
    """Flat side plate between a joint and the wood, in the YZ plane at x."""
    j, q = np.array(joint), np.array(root); d = unit(q - j); n = np.array([-d[1], d[0]]); L = np.linalg.norm(q - j); pts = []
    for a in np.linspace(-1.95, 1.95, 30): pts.append(j - d * r1 * np.cos(a) + n * r1 * np.sin(a))
    for a in np.linspace(1.35, -1.35, 16): pts.append(q + d * r2 * 0.75 * np.cos(a) + n * r2 * np.sin(a))
    pts = np.array(pts); c = pts.mean(0); s = np.sign(x); lay = []
    for dx, k in ((-h / 2, 0.94), (-h / 2 + 0.0008, 1), (h / 2 - 0.0008, 1), (h / 2, 0.955)): lay.append(np.column_stack([np.full(len(pts), x + dx), c + (pts - c) * k]))
    P = np.array(lay); C = P - P.mean((0, 1)) + rng.uniform(0, 5, 3); m.grid(P, ALU, C, closed=(False, True), caps=(True, True), flip=True)

def soundbox(m):
    """The wooden voice box behind the ribs, with a round sound hole."""
    c = np.array([0, 0.012, 0.108]); W, H, D, R = 0.041, 0.056, 0.044, 0.0145; th = np.linspace(0, 2 * np.pi, 96, endpoint=False); e = 5.0
    sx, sz = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** (2 / e), np.sign(np.cos(th)) * np.abs(np.cos(th)) ** (2 / e); rows = []
    for f in np.linspace(0, 1, 8): rows.append(np.stack([(1 - f) * R * np.sin(th) + f * W * sx, np.full(96, D / 2), (1 - f) * R * np.cos(th) + f * H * sz], -1))
    for q in np.linspace(0, np.pi / 2, 5)[1:]: rows.append(np.stack([(W + 0.003 * np.sin(q)) * sx, np.full(96, D / 2 - 0.003 * (1 - np.cos(q))), (H + 0.003 * np.sin(q)) * sz], -1))
    rows.append(np.stack([(W + 0.003) * sx, np.full(96, -D / 2), (H + 0.003) * sz], -1)); P = np.array(rows) + c; m.grid(P, WOOD, (P - c)[..., [0, 1, 2]] + 1.7, closed=(False, True), caps=(False, True), flip=True)
    I = [np.stack([R * np.sin(th), np.full(96, y), R * np.cos(th)], -1) + c for y in (D / 2, D / 2 - 0.0035)] + [np.stack([W * 0.9 * sx, np.full(96, y), H * 0.9 * sz], -1) + c for y in (D / 2 - 0.0036, -D / 2 + 0.004)]
    m.grid(np.array(I), DARK, closed=(False, True), caps=(False, True)); q = np.stack([(R + 0.0032) * np.sin(th), np.full(96, D / 2 + 0.0002), (R + 0.0032) * np.cos(th)], -1) + c; m.tube(q, 0.0010, WOOD2, n=8, closed=True); q = c + (q - c) * (1.18, 1, 1.18); m.tube(q, 0.0006, WOOD2, n=8, closed=True)

def clevis(m, b, k, w):
    for sy in (-1, 1): m.lathe(disc(0.0056, 0.0021, 0.0004), ALU, b + np.array([0, sy * (w / 2 - 0.0012), 0]), (0, 1, 0), 24); m.bolt(b + np.array([0, sy * (w / 2 - 0.0001), 0]), (0, sy, 0), 0.0025, 0.0011, STEEL, DARK)

def finger(m, name, k):
    fn, i, s = name[:-3], int(name[-3]) - 1, name[-1]
    if fn == "thumb": n = [S.PIVOT[f"thumb{j}_{s}"] for j in (1, 2, 3)]; d = [unit(n[1] - n[0]), unit(n[2] - n[1]), unit((n[2] - n[1]) * (1, 0.75, 1))][i]; L = [np.linalg.norm(n[1] - n[0]), np.linalg.norm(n[2] - n[1]), 0.024][i]; w = (0.0150, 0.0148, 0.0150)[i]; side = unit(np.cross(d, (k * 1.0, 0, 0))); side = side * np.sign(side[1] + 1e-9)
    else: L = S.FINGER_LENGTH[fn][i]; d = np.array([0, 0, -1.0]); w = {"index": 0.0130, "middle": 0.0132, "ring": 0.0128, "little": 0.0114}[fn] * (1, 0.95, 0.95)[i]; side = np.array([0, 1.0, 0])
    out = np.array([k * 1.0, 0, 0]); out = unit(out - (out @ d) * d)                       # back of the finger
    p = lambda t, o=0.0: d * t * L + out * o
    m.lathe(disc(0.0050, w - 0.0046, 0.0004), ALU, (0, 0, 0), side, 24)
    if i < 2:
        m.loft([p(0.10, 0.0004), p(0.5, 0.0014), p(1 - 0.0052 / L, 0.0006)], [w * 0.78, w * 0.86, w * 0.94], [0.0092, 0.0098, 0.0096], WOOD, ref=side, e=2.7, n=28, k=24, r=0.0022)
        m.loft([p(0.26, -0.0042), p(0.5, -0.0052), p(0.78, -0.0044)], [w * 0.72, w * 0.82, w * 0.74], [0.0052, 0.0060, 0.0052], TIP, ref=side, e=2.5, n=28, k=24, r=0.0024)
        q = d * L
        for sy in (-1, 1): m.lathe(disc(0.0052, 0.0019, 0.0004), ALU, q + side * sy * (w / 2 - 0.0011), side, 24); m.bolt(q + side * sy * (w / 2 - 0.0002), side * sy, 0.0023, 0.0010, STEEL, DARK)
    else:
        m.loft([p(0.10, 0.0006), p(0.45, 0.0016), p(0.80, 0.0022)], [w * 0.76, w * 0.84, w * 0.62], [0.0090, 0.0092, 0.0060], WOOD, ref=side, e=2.7, n=28, k=20, r=0.0022)
        m.loft([p(0.28, -0.0010), p(0.62, -0.0017), p(1.06, -0.0008)], [w * 0.90, w * 1.03, w * 0.88], [0.0092, 0.0112, 0.0090], TIP, ref=side, e=2.15, n=40, k=36, r=0.0054)

def head(m):
    a = np.linspace(0, np.pi, 170)[:, None]; b = np.linspace(0, 2 * np.pi, 280, endpoint=False)[None]; d = np.stack(np.broadcast_arrays(np.sin(a) * np.sin(b), np.sin(a) * np.cos(b), np.cos(a)), -1); P = head_pt(d)
    t = MB(); C = np.stack([np.abs(P[..., 0]) + 0.31, P[..., 1] * 0.8 + 0.2, P[..., 2] + 0.9], -1); t.grid(P, WOOD, C, closed=(False, True), flip=True); V, C, Q, _, _ = t.arrays()   # book-matched halves
    cen = V[Q].mean(1); keep = np.ones(len(Q), bool)
    for s, k, e in EYES: F = eye_frame(k, e); l = (cen - F[:3, 3]) @ F[:3, :3]; keep &= ~((np.hypot(l[:, 0], l[:, 1]) < EYE_R + 0.0020) & (l[:, 2] > -0.03))
    m.add(V, C, Q[keep], None, WOOD); g = cap_grid(); m.grid(g, SKIN); piping(m, g[-1, :-1], 0.0021)
    for s, k, e in EYES:
        F = eye_frame(k, e); R = EYE_R
        m.lathe([(-0.012, R + 0.0010), (0.0030, R + 0.0008), (0.0052, R + 0.0010), (0.0060, R + 0.0018), (0.0058, R + 0.0032), (0.0040, R + 0.0044), (0.0005, R + 0.0047), (-0.010, R + 0.0047)], ALU, axis=(0, 0, 1), n=96, M=F)
        for q in np.arange(3) * 2 * np.pi / 3 + 0.5: m.bolt((np.cos(q) * (R + 0.0032), np.sin(q) * (R + 0.0032), 0.0046), (np.cos(q) * .35, np.sin(q) * .35, 1), 0.0010, 0.0006, STEEL, DARK, )
    for x in (-0.043, 0.043): m.lathe([(-0.006, 0.0150), (0.002, 0.0165), (0.006, 0.0160), (0.0075, 0.0135)], LEATHER, (x, -0.006, 0.143), (x * 3.5, -0.05, 1), 40)
    m.lathe([(-0.006, 0.0215), (-0.002, 0.0235), (0.006, 0.0240), (0.012, 0.0200)], ALU, (0, 0.002, 0), (0, 0, 1))

def eye_mesh():
    """The moving eye: glass dome, stepped barrel and inner lens. z looks out."""
    m = MB(); R = EYE_R; a = np.linspace(0, np.arcsin(R / DOME), 26); z0 = 0.0030
    q = MB(); q.lathe([(DOME * np.cos(x) - DOME * np.cos(a[-1]) + z0, max(DOME * np.sin(x), 1e-6)) for x in a], GLASS, axis=(0, 0, 1), n=96); V, C, Q, _, _ = q.arrays(); f = np.cross(V[Q[-1][1]] - V[Q[-1][0]], V[Q[-1][3]] - V[Q[-1][0]]); m.add(V, C, Q if f @ (V[Q[-1][0]] - np.array([0, 0, -0.02])) > 0 else Q[:, ::-1], None, GLASS)      # the glass must face outwards
    m.lathe([(z0 + 0.0002, R), (-0.0010, R - 0.0004), (-0.0012, R - 0.0022), (-0.0036, R - 0.0024), (-0.0038, R - 0.0040), (-0.0062, R - 0.0042), (-0.0064, R - 0.0056), (-0.0100, R - 0.0056)], DARK, axis=(0, 0, 1), n=96)
    m.lathe([(-0.0100, R - 0.0056), (-0.022, R - 0.0070), (-0.030, 0.0150)], DARK, axis=(0, 0, 1), n=64); a = np.linspace(0, 0.75, 14)
    m.lathe([(0.0240 * np.cos(x) - 0.0240 - 0.0190, max(0.0240 * np.sin(x), 1e-6)) for x in a], LENS, axis=(0, 0, 1), n=64); m.lathe([(-0.0245, 0.0165), (-0.0235, 0.0172), (-0.0225, 0.0168), (-0.030, 0.0160)], ALU, axis=(0, 0, 1), n=64); return m

NB, IR = 9, EYE_R - 0.0054
def iris_points(o):
    """Aperture of nine overlapping blades. o 0..1."""
    rho = 0.0030 + 0.0150 * o; P = np.zeros((NB, 14, 4, 3)); t = np.linspace(-1, 1, 14)
    for i in range(NB):
        a0 = 2 * np.pi * i / NB + 0.9 * o; L = 0.95 + 0.25 * (1 - o); ang = a0 + t * L; r0 = rho / np.maximum(np.cos(t * L * 0.72), 0.30); r0 = np.minimum(r0 + 0.0008 * t, IR - 0.0003)
        for j, f in enumerate((0, 0.03, 0.5, 1)): r = r0 + (IR - r0) * f; P[i, :, j] = np.stack([r * np.cos(ang), r * np.sin(ang), -0.0094 - 0.00125 * t - 0.0010 * f + (0.00015 if j == 0 else 0)], -1)
    return P

def ear_grids(k, e, na=46, nb=30):
    u, v = np.linspace(0, 1, na)[:, None], np.linspace(-1, 1, nb)[None]; th = 0.00065 * (1 - (np.abs(v) ** 6))
    return ear_pt(u, v, k, *e, off=th + 0.0002), ear_pt(u, v, k, *e, off=-th - 0.0002)

# ---------------------------------------------------------------- cords: (part a, point, part b, point, radius, wrap: (part, y sign, radius) or None, how far it bows when slack)
def cords():
    c = []
    for s, k in S.SIDES:
        c += [("thigh_" + s, (0, 0.027, -0.268), "shin_" + s, (0, 0.0165, -0.050), 0.0024, ("shin_" + s, 1, 0.0205), 0.012), ("thigh_" + s, (0, -0.017, -0.268), "shin_" + s, (0, -0.0175, -0.050), 0.0021, None, 0.016)]
        for q in (-1, 1): c.append(("shin_" + s, (q * 0.0085, -0.0155, -0.122), "foot_" + s, (q * 0.0090, -0.0430, -0.040), 0.0021, None, 0.010)); c.append(("shin_" + s, (q * 0.0060, 0.0005, -0.252), "foot_" + s, (q * 0.0120, 0.0520, -0.0215), 0.0016, None, 0.008))
        c += [("upperarm_" + s, (k * 0.0165, 0.0140, -0.186), "forearm_" + s, (k * 0.002, 0.0140, -0.036), 0.0018, None, 0.012), ("upperarm_" + s, (k * 0.0165, -0.0185, -0.186), "forearm_" + s, (k * 0.002, -0.0125, -0.036), 0.0018, ("forearm_" + s, -1, 0.0148), 0.010)]
        for q in (-1, 1): c.append(("forearm_" + s, (k * (0.0100 + q * 0.0100), 0.008, -0.160), "hand_" + s, (k * q * 0.0095, 0.001, -0.0165), 0.0012, None, 0.006))
        c += [("pelvis", (k * 0.060, 0.034, 0.012), "thigh_" + s, (k * 0.004, 0.037, -0.052), 0.0022, None, 0.012), ("pelvis", (k * 0.060, -0.042, 0.012), "thigh_" + s, (k * 0.004, -0.037, -0.052), 0.0022, None, 0.012)]
        for y, y2 in ((0.040, 0.020), (0.006, -0.026), (-0.036, -0.046)): c.append(("pelvis", (k * 0.082 * np.sqrt(max(0, 1 - (y / 0.056) ** 2)), y - 0.003, 0.029), "chest", (k * 0.0805 * np.sqrt(max(0, 1 - (y2 / 0.0585) ** 2)), y2 - 0.004, 0.002), 0.0021, None, 0.012))
        c += [("chest", (k * 0.030, 0.004, 0.243), "head", (k * 0.0190, 0.0120, 0.000), 0.0017, None, 0.008), ("chest", (k * 0.026, -0.030, 0.243), "head", (k * 0.0160, -0.0140, 0.000), 0.0017, None, 0.008)]
    return c
CK, CN = 26, 8

def cord_path(a, b, r, bow, L0, wrap, out):
    n = CK; d = b - a; L = np.linalg.norm(d); t = np.linspace(0, 1, n)[:, None]
    if wrap is not None:
        c, X, sg, R = wrap; Y = np.cross(X, (b - a)); Y = None                                        # work in the plane across the joint axis
        ax = unit(X); pa, pb = a - c, b - c; ha, hb = pa @ ax, pb @ ax; u = unit(pa - ha * ax); v = np.cross(ax, u); A = np.array([np.linalg.norm(pa - ha * ax), 0.0]); B = np.array([(pb - hb * ax) @ u, (pb - hb * ax) @ v]); da, db = A[0], np.linalg.norm(B)
        if da > R * 1.001 and db > R * 1.001:
            ta = sg * np.arccos(R / da); tb = np.arctan2(B[1], B[0]) - sg * np.arccos(R / db); arc = sg * (tb - ta); arc = (arc + np.pi) % (2 * np.pi) - np.pi
            if arc > 0:
                q = [A] + [R * np.array([np.cos(ta + sg * x), np.sin(ta + sg * x)]) for x in np.linspace(0, arc, 14)] + [B]; q = np.array(q); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
                x = np.linspace(0, s[-1], n); Q = np.column_stack([np.interp(x, s, q[:, 0]), np.interp(x, s, q[:, 1])]); return c + Q[:, :1] * u + Q[:, 1:] * v + (ha + (hb - ha) * t) * ax
    p = a + d * t; slack = max(0.0, L0 - L)
    if slack > 1e-5: h = min(bow, 0.55 * np.sqrt(slack * max(L, 0.01))); p = p + out * (h * np.sin(np.pi * t) ** 1.15)
    return p

class Robot:
    def __init__(s, density=55, ears=70):
        """density: hairs per square centimetre."""
        s.mats = materials(); s.hair = hair_material(); s.parts = {}; s.coats = {}; paths = {}
        for sd, k in S.SIDES:
            paths["path_thigh_" + sd] = tube_grid([(0, -0.001, -0.040), (0, 0.004, -0.085), (0, 0.009, -0.140), (0, 0.009, -0.205), (0, 0.006, -0.262)], [0.064, 0.089, 0.090, 0.068, 0.0470], [0.070, 0.104, 0.108, 0.082, 0.0520], (1, 0, 0), round_=0.016)
            paths["path_upperarm_" + sd] = tube_grid([(k * 0.003, 0, -0.034), (k * 0.007, 0, -0.070), (k * 0.010, -0.001, -0.115), (k * 0.014, -0.002, -0.182)], [0.042, 0.060, 0.055, 0.0355], [0.045, 0.067, 0.060, 0.0370], (1, 0, 0), na=44, nb=60, round_=0.010)
            paths["path_forearm_" + sd] = tube_grid([(k * 0.001, 0.001, -0.032), (k * 0.004, 0.003, -0.065), (k * 0.006, 0.004, -0.105), (k * 0.010, 0.006, -0.158)], [0.031, 0.047, 0.042, 0.0275], [0.034, 0.051, 0.045, 0.0310], (1, 0, 0), na=44, nb=56, round_=0.008)
        for i, p in enumerate(S.PARTS):
            k = 1.0 if p.endswith("_R") else -1.0
            if p == "neck": continue
            s.parts[p] = build_part(p, k, paths).object("part " + p, s.mats)
        def coat(name, part, G, den, L, seed, **kw): c = Coat("coat " + name, G, den, L, s.hair, seed, **kw); c.part = part; s.coats[name] = c
        coat("chest", "chest", chest_grid(), density, 0.0125, 1)
        for i, (sd, k) in enumerate(S.SIDES):
            for j, (q, L) in enumerate((("thigh_", 0.0125), ("upperarm_", 0.0115), ("forearm_", 0.0110))): coat(q + sd, q + sd, paths["path_" + q + sd], density, L, 10 + i * 5 + j)
        coat("head", "head", cap_grid(), density * 1.15, 0.0100, 30, lay=1.12)
        # ears
        s.ears = []
        for i, (sd, k) in enumerate(S.SIDES):
            A, B = ear_grids(k, (0, 0, 0)); m = MB(); u, v = np.meshgrid(np.linspace(0, 1, A.shape[0]) * EAR_L, np.linspace(-1, 1, A.shape[1]) * 0.03, indexing="ij"); C = np.stack([v, 0 * v, u], -1); m.grid(A, FELT, C, flip=k > 0); m.grid(B, FELT, C + 3, flip=k < 0)
            ring = lambda Q: np.concatenate([Q[:, 0], Q[-1, 1:-1], Q[::-1, -1]]); m.grid(np.stack([ring(A), ring(B)]), FELT, np.zeros((2, len(ring(A)), 3))); o = m.object("ear " + sd, s.mats, sharp=0)
            cs = []
            for nm, off, den, L, lay in (("out", 0.0009, ears * 1.7, 0.0078, 1.12), ("in", -0.0009, ears * 0.45, 0.0105, 0.95)):
                G = ear_pt(np.linspace(0.02, 0.985, 60)[:, None], np.linspace(-0.985, 0.985, 40)[None], k, 0, 0, 0, off); c = Coat(f"coat ear {nm} {sd}", G, den, L, s.hair, 40 + i * 2 + (nm == "in"), lay=lay, uv=True)
                c.UV = np.column_stack([0.02 + 0.965 * c.uv[:, 0], -0.985 + 1.97 * c.uv[:, 1]]); c.k, c.offs = k, off; s._ear_frame(c, (0, 0, 0)); sg = np.sign((c.nor * c.fr[1]).sum(-1)); c.flipn = 1.0
                want = c.fr[1] * (1 if nm == "out" else -1); c.loc = np.einsum("nki,nji->nkj", c.off, np.stack([c.fr[0], c.fr[1], c.fr[2]], 1)); c.loc[..., 1] = np.abs(c.loc[..., 1]) * (1 if nm == "out" else -1); cs.append(c)
            s.ears.append((o, cs, k))
        # eyes
        s.eyes = []; E = eye_mesh()
        for sd, k, d in EYES:
            o = E.object("eye " + sd, s.mats); m = MB(); P = iris_points(0.5)
            for b in P: m.grid(b, BLADE, b * 1.0)
            s.eyes.append((o, m.object("iris " + sd, s.mats, sharp=20), eye_frame(k, d)))
        # spine and neck spools
        s.spools = []
        for nm, n, r, h in (("waist", 5, 0.0165, 0.0165), ("neck", 3, 0.0135, 0.0135)):
            for i in range(n):
                m = MB(); m.lathe([(-h / 2, r * 0.55), (-h / 2 + 0.0006, r * 0.93), (-h / 2 + 0.0022, r), (-h * 0.22, r * 0.80), (0, r * 0.70), (h * 0.22, r * 0.80), (h / 2 - 0.0022, r), (h / 2 - 0.0006, r * 0.93), (h / 2, r * 0.55)], WOOD, axis=(0, 0, 1), n=44)
                m.lathe(disc(r * 0.80, 0.0030, 0.0006), ALU, (0, 0, h / 2 + 0.0022), (0, 0, 1), 36); m.ball(r * 0.42, STEEL, (0, 0, h / 2 + 0.0045), 18); s.spools.append((nm, (i + 0.5) / n, m.object(f"{nm} {i}", s.mats)))
        # cords
        s.cl = cords(); R0 = S.rest(); s.L0 = []; m = MB(); fit = {}
        for a, pa, b, pb, r, w, bow in s.cl:
            A, B = S.PIVOT[a] + pa, S.PIVOT[b] + pb; s.L0.append(np.linalg.norm(B - A) * (1.0 if w is None else 1.02)); m.tube(np.linspace(A, B, CK), r, CORD, n=CN)
            for p, q in ((a, pa), (b, pb)): fit.setdefault(p, []).append((q, r))
        s.cord = m.object("cords", s.mats, sharp=0); s.fit = []
        for p, l in fit.items():
            m = MB()
            for q, r in l: m.ball(r * 1.9, ALU, q, 16)
            o = m.object("fittings " + p, s.mats); s.fit.append((p, o))
        s.objects = [*s.parts.values(), *[c.obj for c in s.coats.values()], s.cord, *[o for _, o in s.fit], *[o for *_, o in s.spools], *[x for e in s.eyes for x in e[:2]], *[x for o, cs, _ in s.ears for x in (o, *[c.obj for c in cs])]]
        for o in s.parts.values(): o["smear"], o["rub"] = 0.0, 0.0
        s.pose(R0, np.zeros((2, 3)), np.array([0.5, 0.5]), np.zeros(2))
    def _ear_frame(s, c, e):
        u, v = c.UV.T; h = 1e-3; p = ear_pt(u, v, c.k, *e, c.offs); a = unit(ear_pt(u + h, v, c.k, *e, c.offs) - p); b = unit(ear_pt(u, v + h, c.k, *e, c.offs) - p); n = np.cross(a, b); q = ear_pt(u, v, c.k, *e, c.offs + 0.002) - p; n = unit(n * np.sign((n * q).sum(-1))[:, None]); c.p = p; c.fr = (a, n, np.cross(a, n))
    @staticmethod
    def _set(o, M):
        X = np.eye(4); X[:3] = np.asarray(M)[:3]; o.matrix_world = Matrix(X.tolist())
    def pose(s, M, ear, iris, gaze, lean=None):
        """M (P, 3, 4), ear (2, 3), iris (2,), gaze (2,). lean: function(coat, root_world (n, 3), M_part) -> (n, 3) push in the part's frame, or None."""
        X = {p: M[S.INDEX[p]] for p in S.PARTS}; s.M = M
        for p, o in s.parts.items(): s._set(o, X[p])
        for p, o in s.fit: s._set(o, X[p])
        for nm, c in s.coats.items():
            s._set(c.obj, X[c.part])
            if lean is not None: v = lean(c, c.root @ X[c.part][:, :3].T + X[c.part][:, 3], X[c.part]); (v is not None) and c.lean(v)
        H = np.vstack([X["head"], [0, 0, 0, 1]])
        for (o, ir, F), op in zip(s.eyes, iris):
            cy, sy, cp, sp = np.cos(gaze[0]), np.sin(gaze[0]), np.cos(gaze[1]), np.sin(gaze[1]); R = np.eye(4); R[:3, :3] = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); T = np.eye(4); T[2, 3] = -0.014; Q = H @ F @ T @ R @ np.linalg.inv(T); s._set(o, Q); s._set(ir, Q)
            ir.data.vertices.foreach_set("co", iris_points(float(np.clip(op, 0, 1))).astype("f4").ravel()); ir.data.update()
        for (o, cs, k), e in zip(s.ears, ear):
            e = tuple(float(q) for q in e); A, B = ear_grids(k, e); ring = lambda Q: np.concatenate([Q[:, 0], Q[-1, 1:-1], Q[::-1, -1]]); V = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3), ring(A), ring(B)]); o.data.vertices.foreach_set("co", V.astype("f4").ravel()); o.data.update(); s._set(o, X["head"])
            for c in cs: s._ear_frame(c, e); a, n, b = c.fr; P = c.p[:, None] + c.loc[..., :1] * a[:, None] + c.loc[..., 1:2] * n[:, None] + c.loc[..., 2:] * b[:, None]; c.write(P); s._set(c.obj, X["head"])
        for nm, t, o in s.spools:
            A, B = (X["pelvis"], X["chest"]) if nm == "waist" else (X["chest"], X["head"]); la, lb = (np.array([0, -0.004, 0.022]), np.array([0, -0.004, 0.012])) if nm == "waist" else (np.array([0, -0.012, 0.248]), np.array([0, 0.002, -0.004]))
            a, b = A[:, :3] @ la + A[:, 3], B[:, :3] @ lb + B[:, 3]; L = np.linalg.norm(b - a); ta, tb = A[:, 2] * L, B[:, 2] * L; h = lambda t: (2*t**3 - 3*t**2 + 1) * a + (t**3 - 2*t**2 + t) * ta + (-2*t**3 + 3*t**2) * b + (t**3 - t**2) * tb
            z = unit(h(t + 0.01) - h(t - 0.01)); x = A[:, 0] * (1 - t) + B[:, 0] * t; x = unit(x - (x @ z) * z); s._set(o, np.column_stack([x, np.cross(z, x), z, h(t)]))
        V = []
        for (a, pa, b, pb, r, w, bow), L0 in zip(s.cl, s.L0):
            A, B = X[a][:, :3] @ np.asarray(pa, float) + X[a][:, 3], X[b][:, :3] @ np.asarray(pb, float) + X[b][:, 3]; y = np.sign(pa[1] + pb[1] + 1e-9); out = X[a][:, 1] * y if a not in ("pelvis", "chest") else unit(X[a][:, :3] @ np.array([pa[0], pa[1], 0])); W = None
            if w is not None: c = X[w[0]]; W = (c[:, 3], c[:, 0], w[1] * -1.0, w[2])
            p = cord_path(A, B, r, bow, L0, W, unit(out + np.array([0, 0, -0.35]))); t = unit(np.gradient(p, axis=0)); sd = unit(np.cross(t, X[a][:, 1] + 0.37 * X[a][:, 0])); up = np.cross(t, sd); th = np.linspace(0, 2 * np.pi, CN, endpoint=False)
            P = p[:, None] + r * (np.cos(th)[:, None] * sd[:, None] + np.sin(th)[:, None] * up[:, None]); V.append(np.concatenate([P.reshape(-1, 3), P[0].mean(0)[None], P[-1].mean(0)[None]]))
        s.cord.data.vertices.foreach_set("co", np.concatenate(V).astype("f4").ravel()); s.cord.data.update()
    def marks(s, smear, rub, finger):
        for p, k, v in (("shin_R", "smear", smear), ("shin_R", "rub", rub), ("index3_R", "smear", finger), ("thumb3_R", "smear", finger * 0.8)):
            o = s.parts[p]
            if abs(o.get(k, -1.0) - v) > 1e-3: o[k] = float(v); o.update_tag()
    def dirt(s, v, sole):
        for k, x in (("dirt", v), ("sole", sole), ("tip", sole * 0.28)):
            for n in GLOBALS.get(k, []):
                if abs(n.outputs[0].default_value - x) > 1e-4: n.outputs[0].default_value = x
