"""The great eye, 48.5 to 52.4 s. Iris plane z = 0, iris radius 1, looking up +z at us. Everything stands at OE."""
import math
import bpy
import numpy as np
from lib import *

import mathutils
import look
import lids
import path as way
from path import OE, WELL, WS
RP = .30                 # pupil radius the geometry is built with
CY = -1.73               # middle of the eyeball


def H(r):
    """Height of the iris surface: collarette ridge at .47, a soft bowl outside it, falling into the pupil."""
    r = np.asarray(r, float)
    return .055 * bump(r, .47, .06) + .035 * bump(r, .86, .10) - .03 * bump(r, .63, .09) + .02 - .05 * ss(.34, .28, r)


def field(seed=3, n=30):
    q = np.random.default_rng(seed); C = np.stack([q.uniform(0, TAU, n), q.uniform(.50, .80, n), q.uniform(.022, .05, n), q.uniform(.05, .10, n)], 1); return C


CR = field()


def bend(a, r):
    """Fibres part around the crypts (lens-shaped hollows) and wander a little. a, r arrays of the same shape."""
    a = np.array(a, float); r = np.asarray(r, float); d = .012 * np.sin(9 * r + 5 * np.sin(3 * a)) + .006 * np.sin(31 * r + 11 * a)
    for ac, rc, w, L in CR:
        e = (a - ac + math.pi) % TAU - math.pi; k = np.clip(1 - ((r - rc) / L) ** 2, 0, 1); ww = w * k + 1e-6; d = d + ww * np.tanh(e / (.35 * w)) * np.exp(-(e / (2.4 * w)) ** 2) * (k > 0)
    return a + d


def pit(a, r):
    o = np.zeros(np.broadcast(a, r).shape)
    for ac, rc, w, L in CR:
        e = (a - ac + math.pi) % TAU - math.pi; o = np.maximum(o, np.clip(1 - (e / (w * 1.05)) ** 2 - ((r - rc) / L) ** 2, 0, 1))
    return o


def pol(a, r, z):
    return np.stack([np.cos(a) * r, np.sin(a) * r, np.broadcast_to(z, np.shape(a))], -1)


PAL = [(.26, (.42, .17, .03)), (.33, (1.0, .56, .13)), (.40, (.92, .38, .20)), (.46, (.80, .30, .30)), (.52, (.34, .46, .12)), (.58, (.10, .30, .42)), (.64, (.10, .22, .62)), (.70, (.05, .36, .44)), (.78, (.16, .38, .15)), (.86, (.62, .34, .08)), (.95, (.34, .15, .04)), (1.02, (.07, .03, .015)), (1.1, (.03, .015, .01))]


def pal(r):
    x = [p for p, _ in PAL]; return np.stack([np.interp(r, x, [c[i] for _, c in PAL]) for i in range(3)], -1)


# ------------------------------------------------------------------ the pupil opens: one node tree shared by everything in the iris
def widen_tree(knob, protos=None, name="eye_widen", sway=0.):
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = t.nodes, t.links
    def nd(k, **p):
        n = N.new(k)
        for a, b in p.items():
            setattr(n, a, b)
        return n
    def m(op, a, b=0.):
        n = nd("ShaderNodeMath", operation=op)
        for i, q in enumerate((a, b)):
            if isinstance(q, bpy.types.NodeSocket):
                L.new(q, n.inputs[i])
            else:
                n.inputs[i].default_value = q
        return n.outputs[0]
    i, o = nd("NodeGroupInput"), nd("NodeGroupOutput"); info = nd("GeometryNodeObjectInfo"); info.inputs[0].default_value = knob
    k = nd("ShaderNodeSeparateXYZ"); L.new(info.outputs["Location"], k.inputs[0]); p = nd("GeometryNodeInputPosition"); s = nd("ShaderNodeSeparateXYZ"); L.new(p.outputs[0], s.inputs[0])
    r = m("SQRT", m("ADD", m("MULTIPLY", s.outputs[0], s.outputs[0]), m("MULTIPLY", s.outputs[1], s.outputs[1])))
    f = m("DIVIDE", m("MULTIPLY", m("MAXIMUM", m("SUBTRACT", 1., r), 0.), m("DIVIDE", k.outputs[0], 1 - RP)), m("MAXIMUM", r, .02))
    c = nd("ShaderNodeCombineXYZ"); L.new(m("MULTIPLY", s.outputs[0], f), c.inputs[0]); L.new(m("MULTIPLY", s.outputs[1], f), c.inputs[1])
    sp = nd("GeometryNodeSetPosition"); L.new(i.outputs[0], sp.inputs[0]); L.new(c.outputs[0], sp.inputs["Offset"]); g = sp.outputs[0]
    if protos:
        ci = nd("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = protos; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
        ins = nd("GeometryNodeInstanceOnPoints"); L.new(g, ins.inputs["Points"]); L.new(ci.outputs[0], ins.inputs["Instance"]); ins.inputs["Pick Instance"].default_value = True
        def at(n, kind):
            q = nd("GeometryNodeInputNamedAttribute", data_type=kind); q.inputs[0].default_value = n; return q.outputs[0]
        fi = nd("FunctionNodeFloatToInt"); L.new(at("pick", "FLOAT"), fi.inputs[0]); L.new(fi.outputs[0], ins.inputs["Instance Index"]); L.new(at("sc", "FLOAT"), ins.inputs["Scale"])
        tm = k.outputs[1]; wave = lambda sp, ax, ay, ph: m("MULTIPLY", m("SINE", m("ADD", m("ADD", m("MULTIPLY", tm, sp), m("MULTIPLY", s.outputs[0], ax)), m("ADD", m("MULTIPLY", s.outputs[1], ay), ph))), sway)
        c2 = nd("ShaderNodeCombineXYZ"); L.new(m("ADD", wave(2.1, 9., 7., 0.), wave(4.7, 31., -23., 1.)), c2.inputs[0]); L.new(m("ADD", wave(1.7, -8., 11., 2.), wave(5.3, 27., 33., .5)), c2.inputs[1]); ad = nd("ShaderNodeVectorMath", operation="ADD"); L.new(at("rot", "FLOAT_VECTOR"), ad.inputs[0]); L.new(c2.outputs[0], ad.inputs[1])
        er = nd("FunctionNodeEulerToRotation"); L.new(ad.outputs[0], er.inputs[0]); L.new(er.outputs[0], ins.inputs["Rotation"])
        g = ins.outputs[0]
    L.new(g, o.inputs[0]); return t


def nearest(p, c):
    d, i = np.empty(len(p)), np.empty(len(p), int)
    for a in range(0, len(p), 2000):
        q = np.linalg.norm(p[a:a + 2000, None] - c[None], axis=2); i[a:a + 2000] = q.argmin(1); d[a:a + 2000] = q.min(1)
    return d, i


def euler_z_to(n, spin):
    """Euler angles (xyz) that turn +z to n after a spin about it."""
    n = n / np.linalg.norm(n, axis=1, keepdims=True); import mathutils; out = np.empty((len(n), 3))
    for i, (v, s) in enumerate(zip(n, spin)):
        q = mathutils.Vector(v).to_track_quat("Z", "Y") @ mathutils.Quaternion((0, 0, 1), s); out[i] = q.to_euler("XYZ")[:]
    return out


# ------------------------------------------------------------------ materials
def m_fibre():
    g = G("eye_fibre"); c = g.attr("col", True); al = g.attr("along"); v = g.noise(g.obj(), 90, 3, .6); c = g.hsv(c, .5, 1.05, g.map(v, .25, .75, .55, 1.5))
    q = g.obj(); ring = g.value("pulse", -1.); r_ = g.length(q * g.xyz(1, 1, 0)); glow = g.map(g.abs(r_ - ring), .0, .13, 1, 0) ** 1.5
    return g.out(g.add(g.add(g.bsdf(c, .38, spec=.6, sss=.0, coat=.25, coat_r=.15), g.translucent(g.hsv(c, .5, 1.1, .55))), g.emission(g.hsv(c, .5, 1.1, 1.6), glow * .8)), show_only=True)


def m_base():
    g = G("eye_base"); c = g.attr("col", True); p = g.obj(); n = g.noise(p, 60, 5, .65); return g.out(g.bsdf(g.hsv(c, .5, 1.1, g.map(n, .3, .75, .25, .9)), .6, normal=g.bump(n, .01, .8)))


def m_wood():
    g = G("eye_wood"); al = g.attr("al"); ar = g.attr("ar"); s = g.attr("seed"); n = g.noise(g.xyz(al * 3, ar * 18, s * 9), 1.6, 5, .65); c = g.ramp(n, [(.28, (.05, .017, .005)), (.5, (.26, .11, .032)), (.75, (.62, .31, .10))])
    return g.out(g.bsdf(c, .48, coat=.2, coat_r=.3, normal=g.bump(n, .0022, .8)))


def m_leafy():
    g = G("eye_canopy"); p = g.obj(); r = g.rand(); n = g.voronoi(p, 5.5, out="Distance"); n2 = g.noise(p, 9, 4, .7); h = g.map(n, 0, .6, 1, 0) + n2 * .8
    c = g.mixc(r, (.030, .11, .018), (.17, .26, .03)); c = g.mixc(g.map(h, .5, 1.5, 0, 1), g.hsv(c, .5, 1, .35), g.hsv(c, .49, 1.05, 1.9)); return g.out(g.bsdf(c, .5, normal=g.bump(h, .22, 1.), sheen=.2))


def m_water():
    g = G("eye_river"); p = g.obj(); w = g.value("time", 0.); al = g.attr("al"); ac = g.attr("ar"); n = g.noise(g.xyz(al * 60 - w * 9, ac * 5, g.attr("seed") * 7), 1.0, 4, .6); n2 = g.noise(p, 260, 2, .5, w=w * 2)
    b = g.bump(n + n2 * .5, .0035, .55); edge = g.map(g.abs(ac - .5), .28, .5, 0, 1); run = g.map(g.noise(g.xyz(al * 8 - w * 3.2, ac * 2.2, g.attr("seed") * 17), 1.5, 3, .6), .54, .70)
    return g.out(g.bsdf(g.mixc(edge, (.012, .11, .15), (.10, .20, .10)), .06, ior=1.33, spec=1., coat=1., coat_r=.03, normal=b, emit=g.mixc(run, g.mixc(edge, (.05, .30, .42), (.55, .42, .14)), (1., .80, .42)), emit_s=run * .75 + .22))


def m_star():
    g = G("eye_star"); c = g.attr("col", True); f = g.facing(.4); s = g.attr("lum") * g.map(g.noise(g.obj(), 21, 2, .5, w=g.value("time", 0.) * 1.5), .34, .62, .35, 1.7); return g.out(g.emission(g.mixc(g.map(f, 0, .8, 1, 0), c, (1, .96, .88)), s), show_only=True)


def m_vine():
    g = G("eye_vine"); al = g.attr("al"); ar = g.attr("ar"); s = g.attr("seed"); n = g.noise(g.xyz(al * 22, g.sin(ar * TAU) * 1.4, g.cos(ar * TAU) * 1.4 + s * 5), 1.7, 5, .68); c = g.ramp(n, [(.3, (.035, .02, .010)), (.5, (.20, .13, .05)), (.72, (.42, .36, .15))])
    return g.out(g.bsdf(c, .6, normal=g.bump(n, .004, 1.)))


def m_leaf():
    g = G("eye_leaf"); u = g.attr("u"); v = g.attr("v"); r = g.rand(); vein = g.max(g.map(g.abs(u), 0, .10, 1, 0), g.map(g.abs(g.frac(v * 7 - g.abs(u) * 2.2) - .5), 0, .12, .7, 0)); c = g.mixc(r, (.035, .17, .025), (.20, .34, .04)); c = g.mixc(vein, c, (.42, .50, .14))
    return g.out(g.mix(.42, g.bsdf(c, .32, coat=.35, coat_r=.2, normal=g.bump(vein, .02, .5)), g.translucent(g.hsv(c, .49, 1.1, 2.0))))


def m_flower():
    g = G("eye_flower"); u = g.attr("u"); v = g.attr("v"); r = g.rand(); c = g.ramp(r, [(0, (.88, .16, .32)), (.3, (.98, .52, .42)), (.5, (.52, .16, .72)), (.75, (1., .72, .22)), (1, (.95, .80, .82))], "LINEAR"); vein = g.map(g.abs(g.sin(u * 14 + g.sin(v * 5))), 0, .25, 1, 0) * g.map(v, .1, .9, 1, 0)
    c = g.mixc(g.map(v, 0, .35, 1, 0), g.mixc(vein * .5, c, g.hsv(c, .52, 1.3, .5)), (1., .62, .08)); return g.out(g.mix(.45, g.bsdf(c, .45, sheen=.3), g.translucent(g.hsv(c, .5, 1.1, 1.3))))


def m_petal():
    g = G("eye_petal"); u = g.attr("u"); v = g.attr("v"); s = g.attr("seed"); n = g.noise(g.xyz(u * 5, v * 2.4, s * 11), 2.4, 4, .6); vein = g.map(g.abs(g.sin(u * 20 + n * 3 + g.sin(v * 4) * u * 3)), 0, .3, 1, 0)
    a = g.mixc(s, (.62, .06, .14), (.92, .42, .07)); c = g.ramp(v, [(0, (.20, .055, .006)), (.22, (.80, .34, .035)), (.5, (.86, .30, .10)), (.8, (.72, .10, .12)), (1, (.50, .035, .10))]); c = g.mixc(.35, c, a); c = g.mixc(vein * .7, c, g.hsv(c, .49, 1.25, .38))
    return g.out(g.mix(.5, g.bsdf(c, .36, sheen=.5, coat=.2, coat_r=.25, normal=g.bump(vein * .6 + n, .003, .6)), g.translucent(g.hsv(c, .5, 1.05, .9))))


def m_world():
    """A drop with a small world inside: sea, islands, a sky and a sun, under a wet skin."""
    g = G("eye_world"); r = g.rand(); p = g.obj(); n = g.geo("Normal"); i = g.geo("Incoming"); q = p + i * -.55; y = q.y + g.noise(q + g.xyz(r * 40, 0, 0), 1.4, 2) * .3 - .15
    sky = g.mixc(g.map(y, 0, .9), g.mixc(r, (1., .55, .20), (1., .45, .42)), g.mixc(r, (.10, .34, .80), (.30, .16, .62))); hill = g.noise(q * 2.2 + g.xyz(0, 0, r * 90), 1.2, 5, .55) * .75 - .30; land = g.map(hill - y, -.02, .02)
    sea = g.mixc(g.noise(g.xyz(q.x * 3, q.y * 26, r * 9), 1., 3), (.02, .22, .34), (.5, .75, .72)); c = g.mixc(g.map(y, -.10, -.08, 1, 0), sky, sea); c = g.mixc(land * g.map(y, -.12, -.09), c, g.mixc(g.noise(q, 9, 4), (.03, .13, .03), (.42, .40, .10)))
    sun = g.map(g.length(q - g.xyz(.22, .30, 0) * g.xyz(1, 1, 0) - g.xyz(0, 0, q.z)), .07, .13, 1, 0); f = g.fresnel(1.45)
    return g.out(g.mix(f, g.add(g.emission(g.mixc(sun, c, (1, .9, .6)), .75 + sun * 4), g.bsdf(g.hsv(c, .5, 1, .3), .2)), g.glossy((1, 1, 1), .02)), show_only=True)


def m_sclera():
    g = G("eye_white"); p = g.obj(); r = g.length(p * g.xyz(1, 1, 0)); n = g.noise(p, 2.2, 4, .6); c = g.mixc(g.map(n, .3, .7), (.60, .50, .41), (.70, .62, .54)); edge = g.map(r, 1.25, 2.6); c = g.mixc(edge * .6, c, (.50, .24, .17)); c = g.mixc(g.map(r, 1.0, 1.10, .8, 0), c, (.32, .20, .12))
    b = g.bsdf(c, .28, sss=.5, sss_r=(1, .45, .25), sss_s=.08, coat=1., coat_r=.05, normal=g.bump(g.noise(p, 7, 3), .012, .4)); return g.out(g.mix(g.map(r, .985 + 0., 1.075), g.transparent(), b))


def m_cornea():
    g = G("eye_cornea"); on = g.value("wet", 1.); f = g.fresnel(1.38) * on; return g.out(g.mix(g.min(f * 1.15, .6), g.transparent(), g.glossy((1, .97, .93), .012)))


def m_skin():
    g = G("eye_skin"); p = g.obj(); big = g.noise(p, 1.3, 4, .6); fine = g.voronoi(p * g.xyz(1, 1.6, 1), 22, "F1"); wr = g.noise(p * g.xyz(1.2, 7, 7), 3.2, 4, .6); pores = g.map(g.voronoi(p, 46), 0, .35, 0, 1)
    c = g.ramp(big, [(.25, (.20, .085, .040)), (.5, (.30, .135, .066)), (.8, (.38, .185, .095))]); c = g.mixc(g.attr("rim"), c, (.46, .18, .12)); c = g.hsv(c, .5, 1, g.map(pores, 0, 1, .82, 1.04)); h = pores * .45 + fine * .55 + wr * .35
    return g.out(g.bsdf(c, .46, sss=.35, sss_r=(1, .35, .18), sss_s=.06, spec=.45, coat=.10, coat_r=.35, normal=g.bump(h, .018, .55)))


def m_lash():
    g = G("eye_lash"); return g.out(g.bsdf((.022, .011, .007), .35, coat=.3, coat_r=.3))


def opening(g, d):
    """The maloca's opening as the wet eye mirrors it: a tall doorway with a round top, two thin posts, soft edges, brighter low down where the sun stands."""
    n = np.array(SUN) / np.linalg.norm(SUN); e1 = np.cross((0, 1, 0), n); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1); z = g.max(g.dot(d, tuple(n)), .05); x = g.dot(d, tuple(e1)) / z; y = g.dot(d, tuple(e2)) / z
    top = g.map(g.length(g.xyz(x, g.max(y - .06, 0.) * .85, 0)), .125, .165, 1, 0); low = g.map(y, -.215, -.165, 0, 1); posts = g.map(g.abs(g.abs(x) - .052), .003, .012, .12, 1); front = g.map(g.dot(d, tuple(n)), .5, .7, 0, 1); return top * low * posts * front * g.map(y, -.2, .2, 1.25, .60)


def m_sky():
    """What stands round the eye: an evening sky. It lights the scene and shows in the wet cornea."""
    g = G("eye_sky"); p = g.obj(); d = g.math("NORMALIZE", p); up = d.y; tow = d.z; cl = g.noise(d * g.xyz(1.2, 3.2, 1.2), 1.7, 6, .58, .3); cl2 = g.noise(d * g.xyz(1.5, 4.5, 1.5) + g.xyz(4, 0, 1), 3., 5, .6)
    base = g.ramp(g.map(up, -1, 1, smooth=False), [(0, (.32, .13, .05)), (.42, (1.0, .42, .10)), (.55, (1.0, .60, .22)), (.72, (.95, .42, .34)), (1, (.28, .26, .60))], "LINEAR"); c = g.mixc(g.map(cl, .45, .72), base, (1., .74, .42)); c = g.mixc(g.map(cl2, .52, .75, 0, .6), c, (.62, .22, .20))
    s = g.dot(d, tuple(np.array(SUN) / np.linalg.norm(SUN))); sun = opening(g, d); halo = g.map(s, .45, 1.) ** 4; back = g.map(tow, -.35, .15, .8, 1)
    return g.out(g.emission(g.mixc(halo * .75, c, (1., .72, .34)), (.30 + halo * .75 + sun * 26) * back))


SUN = (-.62, .58, .62)       # the low sun, behind our left shoulder


# ------------------------------------------------------------------ build
def petal_proto(nu=9, nv=13, width=.42, cup=.18, curl=.35):
    u = np.linspace(-1, 1, nu); v = np.linspace(0, 1, nv); U, V = np.meshgrid(u, v, indexing="ij"); w = width * np.sin(np.pi * np.clip(V * .93 + .05, 0, 1) ** .8) ** .8; x = U * w; y = V; z = cup * (U ** 2) * w * 1.4 + curl * V ** 2 * .6 + .02 * np.sin(U * 9 + V * 7) * V
    return np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(nu, nv), U.ravel(), V.ravel()


def protos(name, items):
    """A collection of small shapes to copy, parked far away."""
    c = bpy.data.collections.new(name)
    for i, (v, f, mat, at) in enumerate(items):
        mesh(f"{name}_{i:02d}", v, f, mat, attrs=at, col=c)
    return c


def build(q="final"):
    k = 1.0 if q == "final" else .5; Q = np.random.default_rng(11); col = collection("eye_great"); loc = tuple(OE); knob = bpy.data.objects.new("eye_open", None); link(knob, col)
    wid = widen_tree(knob); made = []
    def reg(o, tree=wid):
        m = o.modifiers.new("widen", "NODES"); m.node_group = tree; made.append(o); return o
    # ---- deep layer
    nr, na = 110, 900; r = np.linspace(RP - .015, 1.09, nr); a = np.linspace(0, TAU, na, endpoint=False); A, R = np.meshgrid(a, r, indexing="ij"); pt = pit(A, R); wav = np.sin(A * 170 + 9 * np.sin(R * 14 + A * 3)) * .5 + .5
    Z = H(R) - .035 - .05 * pt + .008 * wav; c = pal(R) * (.32 - .2 * pt + .25 * wav)[..., None]; reg(mesh("eye_deep", pol(A, R, Z).reshape(-1, 3), grid_faces(na, nr, wrap_u=True), m_base(), attrs=dict(col=c.reshape(-1, 3)), col=col, loc=loc))
    # ---- thousands of fibres
    fm = m_fibre(); n = int(30000 * k); kk = 12; a0 = Q.uniform(0, TAU, n); L = Q.uniform(.10, .42, n); r0 = Q.uniform(RP - .01, 1.02 - L * .6, n); r1 = np.minimum(r0 + L, 1.05); s = np.linspace(0, 1, kk); R = r0[:, None] + (r1 - r0)[:, None] * s
    A = bend(a0[:, None] + .02 * np.sin(R * 17 + a0[:, None] * 40) * Q.uniform(0, 1, (n, 1)), R); lay = Q.beta(1.4, 1.6, n)[:, None]; arch = np.sin(np.pi * s)[None]; Z = H(R) - .03 + .05 * lay * (.4 + .6 * arch) - .03 * pit(A, R)
    thin = 1 - .85 * bump(R, .725, .062) - .55 * bump(R, .92, .07); w = thin * (Q.uniform(.0006, .0019, n) * (1 + 1.2 * (Q.random(n) < .08)))[:, None] * (.25 + .75 * arch ** .6); c = pal(R + Q.normal(0, .025, (n, 1))); c = c * Q.uniform(.45, 1.55, (n, 1, 1)) * (.35 + .9 * lay[..., None]); c = c * (1 + Q.normal(0, .10, (n, 1, 3)))
    reg(hairs("eye_fibres", pol(A, R, Z), w, fm, dict(col=np.clip(c, 0, 1)), col, loc))
    # thick cords that catch the light
    n = int(1500 * k); kk = 16; s = np.linspace(0, 1, kk); a0 = Q.uniform(0, TAU, n); r0 = Q.uniform(.34, .72, n); R = r0[:, None] + Q.uniform(.12, .34, n)[:, None] * s; R = np.minimum(R, 1.0); A = bend(a0[:, None] + .035 * np.sin(R * 13 + a0[:, None] * 23), R); arch = np.sin(np.pi * s)[None]
    Z = H(R) + .016 * arch; c = pal(R) * Q.uniform(.9, 1.9, (n, 1, 1)) + .04; reg(hairs("eye_cords", pol(A, R, Z), Q.uniform(.0014, .0034, n)[:, None] * (.2 + .8 * arch) * (1 - .9 * bump(R, .725, .062) - .7 * bump(R, .92, .07)), fm, dict(col=np.clip(c, 0, 1)), col, loc))

    # ---- ring 1, the roof: rafters, purlins, thatch
    wood = m_wood(); n = 112; kk = 14; a0 = np.arange(n) * TAU / n + Q.normal(0, .004, n); R = np.linspace(.785, 1.045, kk)[None].repeat(n, 0) + Q.uniform(-.02, .02, (n, 1)); A = a0[:, None] + .006 * np.sin(R * 20 + a0[:, None] * 9); P = pol(A, R, H(R) + .020 + .006 * np.sin(R * 30 + a0[:, None] * 5))
    v, f, i, al, ar = tubes(P, np.broadcast_to(np.linspace(.0055, .0095, kk), (n, kk)) * Q.uniform(.85, 1.15, (n, 1)), 10); reg(mesh("eye_rafters", v, f, wood, attrs=dict(al=al, ar=ar, seed=Q.random(n)[i]), col=col, loc=loc))
    rr = np.array([.805, .84, .875, .91, .945, .98, 1.012]); a = np.linspace(0, TAU, 700, endpoint=False); a = np.append(a, TAU); P = np.stack([pol(a, x + .0022 * np.sin(a * 56 + j) + .001 * np.sin(a * 131), H(x) + .0285 + .002 * np.sin(a * 56 + j)) for j, x in enumerate(rr)])
    v, f, i, al, ar = tubes(P, np.full(P.shape[:2], .0032), 7); reg(mesh("eye_purlins", v, f, wood, attrs=dict(al=al * 200, ar=ar, seed=i * .37 % 1), col=col, loc=loc))
    rows = np.linspace(.80, 1.03, 15); n = int(1700 * k); kk = 5; s = np.linspace(0, 1, kk); a0 = Q.uniform(0, TAU, (len(rows), n)); R = rows[:, None, None] + (Q.uniform(-.004, .004, (len(rows), n, 1)) + .034 * s); A = a0[..., None] + Q.normal(0, .010, (len(rows), n, 1)) * s; Z = H(R) - .004 + .012 * s[None, None] + Q.uniform(0, .004, (len(rows), n, 1))
    c = np.array([.60, .40, .15]) * Q.uniform(.35, 1.5, (len(rows), n, 1)) * (1 + Q.normal(0, .08, (len(rows), n, 3))); reg(hairs("eye_thatch", pol(A, R, Z).reshape(-1, kk, 3), Q.uniform(.0007, .0014, (len(rows) * n, 1)) * np.array([.8, 1, 1, .9, .3]), fm, dict(col=np.clip(c, 0, 1).reshape(-1, 3)), col, loc))

    # ---- ring 2, the river between trees
    n = 26; kk = 40; s = np.linspace(0, 1, kk); a0 = np.arange(n) * TAU / n + Q.normal(0, .03, n); R = .645 + .165 * s[None] + 0 * a0[:, None]; ph = Q.uniform(0, TAU, (n, 1)); A = a0[:, None] + .05 * np.sin(s * 9 + ph) * (.4 + s) + .018 * np.sin(s * 23 + ph * 3); A = bend(A, R); half = (.0065 + .009 * s + .002 * np.sin(s * 17 + ph))
    T = np.gradient(pol(A, R, 0), axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True); side = np.stack([-T[..., 1], T[..., 0], 0 * T[..., 0]], -1); C = pol(A, R, H(R) + .004); m = 7; o = np.linspace(-1, 1, m); v = C[:, :, None] + side[:, :, None] * (half[..., None] * o)[..., None]; base = grid_faces(kk, m); f = (base[None] + (np.arange(n) * kk * m)[:, None, None]).reshape(-1, 4)
    al = np.broadcast_to(s[None, :, None], v.shape[:3]).ravel(); ar = np.broadcast_to(o * .5 + .5, v.shape[:3]).ravel(); sd = np.broadcast_to(Q.random(n)[:, None, None], v.shape[:3]).ravel(); reg(mesh("eye_rivers", v.reshape(-1, 3), f, m_water(), attrs=dict(al=al, ar=ar, seed=sd), col=col, loc=loc))
    # tree crowns
    canopy = m_leafy(); vi, fi = ico(3); items = []
    import look
    for j in range(6):
        d = look.noise(vi * 2.1 + j * 7.7, j); d2 = look.noise(vi * 5.0 + j * 3.1, j + 9); vv = vi * (1 + .28 * d + .12 * d2)[:, None] * np.array([1, 1, .85]); items.append((vv, fi, canopy, None))
    crowns = protos("eye_p_crowns", items); n = int(17000 * k); r = np.sqrt(Q.uniform(.635 ** 2, .815 ** 2, n)); a = Q.uniform(0, TAU, n); keep = Q.random(n) < ss(.63, .665, r) * ss(.82, .79, r); r, a = r[keep], a[keep]; p = pol(a, r, H(r) + .001)
    d, near = nearest(p[:, :2], C.reshape(-1, 3)[:, :2]); hw = np.broadcast_to(half, (26, kk)).ravel()[near]; sc = Q.uniform(.0035, .0088, len(p)); keep = d > hw + sc * .55; p, sc, d = p[keep], sc[keep], d[keep]
    o = mesh("eye_forest", p, np.zeros((0, 3), int) if False else np.array([[0, 1, 2]]), None, attrs=dict(sc=sc, pick=Q.integers(0, 6, len(p)).astype(float), rot=np.stack([Q.normal(0, .25, len(p)), Q.normal(0, .25, len(p)), Q.uniform(0, TAU, len(p))], 1)), col=col, loc=loc); reg(o, widen_tree(knob, crowns, "eye_w_crowns", .11))

    # ---- ring 3, streams of stars
    n = int(24000 * k); ns = 46; st = Q.integers(0, ns, n); s = Q.random(n); a0 = st * TAU / ns; r = .545 + .125 * s; spread = Q.normal(0, 1, n) * .018 * (.35 + np.abs(np.sin(s * 5 + st))); a = bend(a0 + .05 * np.sin(s * 6 + st * 2.4) + spread, r); z = H(r) + .012 + Q.normal(0, .010, n) + .012 * np.sin(s * np.pi)
    sz = .00035 * np.exp(Q.normal(.1, .62, n)); sz = np.minimum(sz, .0032); tint = np.array([(1, .78, .42), (.62, .80, 1), (.40, .58, 1), (1, .62, .66), (1, .95, .85)])[Q.choice(5, n, p=[.22, .28, .24, .10, .16])]
    reg(points("eye_stars", pol(a, r, z), sz, m_star(), dict(col=tint, lum=Q.uniform(1.2, 5, n) * (sz / .0006) ** .3), col, loc))
    n = int(9000 * k); kk = 10; s = np.linspace(0, 1, kk); st = Q.integers(0, ns, n); r0 = Q.uniform(.53, .62, n); R = r0[:, None] + Q.uniform(.03, .09, n)[:, None] * s; q1 = (R - .545) / .125; A = bend((st * TAU / ns)[:, None] + .05 * np.sin(q1 * 6 + st[:, None] * 2.4) + Q.normal(0, .022, (n, 1)), R); Z = H(R) + .004 + Q.normal(0, .007, (n, 1))
    c = np.array([(.10, .20, .75), (.05, .42, .72), (.30, .14, .66), (.10, .55, .60)])[Q.integers(0, 4, n)] * Q.uniform(.5, 1.5, (n, 1)); reg(hairs("eye_milky", pol(A, R, Z), Q.uniform(.0005, .0014, n)[:, None] * np.sin(np.pi * (s * .9 + .05)), fm, dict(col=np.clip(c, 0, 1)), col, loc))

    # ---- ring 4, the flowering vine: the raised collar of the iris
    vine = m_vine(); Ps, Rs = [], []; kk = 240
    for j in range(4):
        a = np.linspace(0, TAU, kk * 3); rr = .470 + .020 * np.sin(23 * a + j * 1.6 + 2 * np.sin(3 * a)) + .010 * np.sin(61 * a + j * 2.1) ; z = H(rr) + .012 + .009 * np.cos(23 * a * 1.0 + j * 1.6) + .004 * np.sin(47 * a + j); rr[-1], z[-1] = rr[0], z[0]; Ps.append(pol(a, rr, z)); Rs.append(.0062 * (1 + .25 * np.sin(a * 37 + j)) * [1, .8, .6, .7][j])
    v, f, i, al, ar = tubes(np.array(Ps), np.array(Rs), 10); reg(mesh("eye_vine_ring", v, f, vine, attrs=dict(al=al * 40, ar=ar, seed=i * .23), col=col, loc=loc))
    n = 74; kk = 46; s = np.linspace(0, 1, kk); a0 = Q.uniform(0, TAU, n); out = Q.random(n) < .72; R = np.where(out[:, None], .465 + s * Q.uniform(.06, .13, (n, 1)), .475 - s * Q.uniform(.03, .08, (n, 1))); A = a0[:, None] + Q.uniform(-.10, .10, (n, 1)) * s + .035 * np.sin(s * 11 + a0[:, None] * 7) * s; Z = H(R) + .012 + .012 * np.sin(s * 14 + a0[:, None] * 5) * (1 - s * .5) + .01
    RV = np.linspace(1, .22, kk) * Q.uniform(.0026, .0048, (n, 1)); PV = pol(A, R, Z); v, f, i, al, ar = tubes(PV, RV, 8); reg(mesh("eye_vines", v, f, vine, attrs=dict(al=al * 5, ar=ar, seed=Q.random(n)[i]), col=col, loc=loc))
    leaf = m_leaf(); items = []
    for w, cu in ((.36, .3), (.30, .55), (.44, .15)):
        v, f, U, V = petal_proto(7, 11, w, .25, cu); items.append((v, f, leaf, dict(u=U, v=V)))
    leaves = protos("eye_p_leaves", items); allp = np.concatenate([PV.reshape(-1, 3)] + [p.reshape(-1, 3)[::2] for p in Ps]); n = int(7500 * k); p = allp[Q.integers(0, len(allp), n)] + Q.normal(0, .0035, (n, 3)); nr_ = Q.normal(0, .55, (n, 3)) + [0, 0, 1.0]
    o = mesh("eye_leaves", p, np.array([[0, 1, 2]]), None, attrs=dict(sc=Q.uniform(.007, .017, n), pick=Q.integers(0, 3, n).astype(float), rot=euler_z_to(nr_, Q.uniform(0, TAU, n))), col=col, loc=loc); reg(o, widen_tree(knob, leaves, "eye_w_leaves", .13))
    flower = m_flower(); items = []
    for j, (np_, w) in enumerate(((5, .40), (6, .32), (5, .46))):
        VV, FF, UU, WW, off = [], [], [], [], 0
        for e in range(np_):
            v, f, U, V = petal_proto(7, 9, w, .3, .55 + .1 * (e % 2)); M = rot([[0, 0, 1]], np.array([e * TAU / np_]))[0]; VV.append(v @ M.T); FF.append(f + off); off += len(v); UU.append(U); WW.append(V)
        vs, fs = ico(2); VV.append(vs * .10 + [0, 0, .07]); UU.append(np.zeros(len(vs))); WW.append(np.zeros(len(vs))); items.append((np.concatenate(VV), [np.concatenate(FF), fs + off], flower, dict(u=np.concatenate(UU), v=np.concatenate(WW))))
    flowers = protos("eye_p_flowers", items); n = int(760 * (.6 + .4 * k)); p = allp[Q.integers(0, len(allp), n)] + np.stack([Q.normal(0, .005, n), Q.normal(0, .005, n), Q.uniform(.004, .013, n)], 1); nr_ = Q.normal(0, .35, (n, 3)) + [0, 0, 1.0]
    o = mesh("eye_blooms", p, np.array([[0, 1, 2]]), None, attrs=dict(sc=Q.uniform(.008, .0185, n), pick=Q.integers(0, 3, n).astype(float), rot=euler_z_to(nr_, Q.uniform(0, TAU, n))), col=col, loc=loc); reg(o, widen_tree(knob, flowers, "eye_w_flowers", .10))

    # ---- ring 5, petals round the pupil, each with a drop that holds a world
    VV, FF, UU, WW, SD, off, drops = [], [], [], [], [], 0, []
    for wh, (n, r0, ln, lift, z0) in enumerate(((44, .300, .135, .10, .004), (44, .297, .105, .32, .012), (44, .293, .072, .62, .018))):
        for e in range(n):
            v, f, U, V = petal_proto(13, 19, .235 if wh < 2 else .30, .5, .15 + .3 * Q.random()); ln_ = ln * Q.uniform(.9, 1.1); a = (e + .5 * (wh % 2) + Q.normal(0, .06)) * TAU / n; x, y, z = (v * ln_).T; ang = lift + Q.normal(0, .06); y, z = y * math.cos(ang) - z * math.sin(ang), y * math.sin(ang) + z * math.cos(ang)
            rr = r0 + y; X, Y = rr * math.cos(a) - x * math.sin(a), rr * math.sin(a) + x * math.cos(a); VV.append(np.stack([X, Y, z + z0 + .02], 1)); FF.append(f + off); off += len(v); UU.append(U); WW.append(V); SD.append(np.full(len(v), Q.random()))
            if Q.random() < (.85, .6, .3)[wh]:
                c = VV[-1].reshape(13, 19, 3)[6, int(Q.integers(8, 15))]; s = ln_ * Q.uniform(.045, .085); drops.append((*(c + [0, 0, s * .82]), s))
    reg(mesh("eye_petals", np.concatenate(VV), np.concatenate(FF), m_petal(), attrs=dict(u=np.concatenate(UU), v=np.concatenate(WW), seed=np.concatenate(SD)), col=col, loc=loc))
    drops = np.array(drops); vs, fs = ico(4); dp = protos("eye_p_drops", [(vs, fs, m_world(), None)]); o = mesh("eye_drops", drops[:, :3], np.array([[0, 1, 2]]), None, attrs=dict(sc=drops[:, 3], pick=np.zeros(len(drops)), rot=np.zeros((len(drops), 3)) + np.stack([Q.normal(0, .2, len(drops)), Q.normal(0, .2, len(drops)), Q.normal(0, .3, len(drops))], 1)), col=col, loc=loc); reg(o, widen_tree(knob, dp, "eye_w_drops"))

    # ---- white of the eye, veins, wet dome
    na, nr = 256, 60; a = np.linspace(0, TAU, na, endpoint=False); r = np.linspace(.965, 2.0, nr); A, R = np.meshgrid(a, r, indexing="ij"); X = np.cos(A) * R * (1 + .36 * ss(1.0, 2.0, R)); Y = np.sin(A) * R
    def ball(x, y):
        return CY + np.sqrt(np.maximum(4.0 - (np.sign(x) * np.maximum(np.abs(x) - .0, 0) * np.where(np.abs(x) > 1, 1 - .26 * ss(1, 2.7, np.abs(x)), 1)) ** 2 - y ** 2, .0025))
    Z = ball(X, Y) + .03; mesh("eye_sclera", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(na, nr, wrap_u=True), m_sclera(), col=col, loc=loc)
    # the veins are not see-through on purpose: see-through strands crash the graphics card (frames 3054 to 3062, every time)
    g = G("eye_veins"); red = g.out(g.bsdf((.58, .27, .21), .4)); n = 150; kk = 30; s = np.linspace(0, 1, kk); a0 = np.where(Q.random(n) < .5, 0, np.pi) + Q.normal(0, .42, n); R = 2.35 - s[None] * Q.uniform(.4, 1.15, (n, 1)); A = a0[:, None] + np.cumsum(Q.normal(0, .016, (n, kk)), 1) + .03 * np.sin(s * 9 + a0[:, None] * 30); X, Y = np.cos(A) * R, np.sin(A) * R * .9
    hairs("eye_veins", np.stack([X, Y, ball(X, Y) + .029], -1), Q.uniform(.0018, .0052, (n, 1)) * np.linspace(1, .25, kk), red, None, col, loc)
    na, nr = 200, 70; a = np.linspace(0, TAU, na, endpoint=False); r = np.linspace(.0005, 1.10, nr); A, R = np.meshgrid(a, r, indexing="ij"); Z = .06 + .47 * np.sqrt(np.clip(1 - (R / 1.13) ** 2, 0, 1)) ** 1.15; mesh("eye_dome", pol(A, R, Z).reshape(-1, 3), grid_faces(na, nr, wrap_u=True), m_cornea(), col=col, loc=loc)

    # ---- the depth of the pupil: the inside of the cup, bigger, so that the jump into it does not show
    import cup as cup_; cup_.well_copy(col, WELL, WS)
    # ---- everything so far turns with the gaze, about the middle of the eyeball
    gz = bpy.data.objects.new("eye_gaze", None); link(gz, col); mid = mathutils.Vector(tuple(np.array(OE, float) + [0, 0, CY])); gz.location = mid
    for o in list(col.objects):
        if o not in (gz, knob) and o.parent is None:
            o.parent = gz; o.matrix_parent_inverse = mathutils.Matrix.Translation(-mid)
    lid = lids.build(col, loc, q)
    # ---- golden dust between us and the eye
    n = int(620 * k); p = np.stack([Q.uniform(-2.6, 2.8, n), Q.uniform(-1.7, 1.8, n), Q.uniform(.85, 5.2, n)], 1); g = G("eye_dust"); m = g.out(g.emission((1., .43, .060), g.attr("lum")), show_only=True)
    way_ = np.array([way.great(t)["m"][:3, 3] - np.array(OE, float) for t in np.linspace(48.5, 52.35, 90)]); near = np.min(np.linalg.norm(p[:, None] - way_[None], axis=2), axis=1); size = np.minimum(np.exp(Q.normal(math.log(.0024), .5, n)), .0013 * near); ok = near > .35        # never bigger than about 3 pixels, never in our face
    dust = points("eye_dust", p[ok], size[ok], m, dict(lum=Q.uniform(.30, .85, n)[ok]), col, loc)
    # ---- the sky round it, the sun
    vs, fs = ico(4); mesh("eye_dome_sky", vs * 13, fs[:, ::-1], m_sky(), col=col, loc=loc)
    s = np.array(SUN) / np.linalg.norm(SUN); area("eye_sun", OE + s * 9, OE, 1.3, 1500, (1, .76, .46), col).visible_glossy = False
    rk = np.array([.95, -.45, .30]); area("eye_rake", OE + rk * 5, OE, 1.6, 70, (1, .55, .30), col).visible_glossy = False
    return dict(knob=knob, col=col, gaze=gz, lids=lid, dust=dust)


NOTICE = 49.49                 # beat 113: the eye finds us


def spring(x, k=7., w=15.):
    return 0. if x <= 0 else 1 - math.exp(-k * x) * (math.cos(w * x) + k / w * math.sin(w * x))


def OPEN(t):
    """How far the pupil has opened beyond RP. It springs open a little when it knows us."""
    return .135 * float(ss(49.75, 51.9, t)) + .006 * math.sin(t * 5.1) * float(ss(49, 49.5, t)) + .055 * spring(t - NOTICE - .05) * (1 - float(ss(50.2, 51.4, t))) - .014 * (1 - float(ss(48.9, NOTICE, t)))


def gaze(t):
    """Where the eye looks, degrees to our right and up. First past us, a small glance half way, then straight at us with the quick jump real eyes make; after that it stays on us and comes to rest before we go in."""
    c = way.great(t)["m"][:3, 3] - np.array(OE, float) - [0, 0, CY]; us = np.degrees([math.atan2(c[0], c[2]), math.atan2(c[1], c[2])]); jump = lambda a, d: float(ss(a, a + d, t)); past = np.array([-12.5, -1.6]) + np.array([3.6, 1.2]) * jump(49.17, .045); k = jump(NOTICE - .015, .070); over = .045 * math.exp(-((t - NOTICE - .062) / .018) ** 2)
    see = us * (1 - float(ss(49.95, 50.75, t))); g = past * (1 - k) + see * k + (us - past) * over; live = (1 - float(ss(50.4, 51.0, t))); return g + live * np.array([.22 * math.sin(t * 7.7) + .13 * math.sin(t * 17.), .16 * math.sin(t * 6.1 + 1)])


def smile(t):
    return .10 + .90 * float(ss(NOTICE + .03, NOTICE + .50, t)) + .03 * math.sin(t * 2.6)


def wide(t):
    return .25 * math.sin(t * 1.9) * .3 + .95 * spring(t - NOTICE - .02, 9, 12) * (1 - .55 * float(ss(49.8, 50.4, t)))


def animate(h, f0, f1):
    k = h["knob"]; fr = range(f0 - 1, f1 + 2); T = [f / 60 for f in fr]
    look.keys(k, "location", f0 - 1, [(OPEN(t), t - 48, 0) for t in T]); g = [gaze(t) for t in T]; look.keys(h["gaze"], "rotation_euler", f0 - 1, [(-math.radians(b), math.radians(a), 0) for a, b in g]); lids.animate(h["lids"], f0, f1, smile, wide)
    look.keys(h["dust"], "location", f0 - 1, [np.array(OE, float) + [.10 * (t - 49.5) + .02 * math.sin(t * 2), .06 * math.sin(t * .9), .05 * (t - 49.5)] for t in T])
    for m, n, f in (("eye_shaft", "time", lambda t: t), ("eye_river", "time", lambda t: t - 48), ("eye_star", "time", lambda t: t - 48), ("eye_window", "time", lambda t: t - 48), ("eye_window", "shake", lambda t: .0012 * (1 - float(ss(52.0, 52.4, t)))), ("eye_cornea", "wet", lambda t: 1 - float(ss(50.55, 51.0, t))), ("eye_fibre", "pulse", lambda t: .22 + 1.35 * (t - NOTICE - .06) if t > NOTICE else -1.)):
        look.keys(bpy.data.materials[m].node_tree, f'nodes["{n}"].outputs[0].default_value', f0 - 1, [f(t) for t in T])
