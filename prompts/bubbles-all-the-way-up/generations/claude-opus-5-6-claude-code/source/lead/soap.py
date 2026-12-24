"""The soap film: one closed skin of water with air on both sides. Colour only from its thickness (nanometres)."""
from world import *

def mirror(v, n): return v - 2 * v.dot(n) * n
N_HIT = (PLANET_DIR + VIEW).normalized()                       # here the skin of a ball mirrors the giant straight at the camera
_p = PLANET_DIR.cross(Vector((0, 0, 1))).normalized(); _u = _p.cross(PLANET_DIR).normalized(); POLE = (_u * math.cos(math.radians(3)) - PLANET_DIR * math.sin(math.radians(3)) + _p * .17).normalized()
LAT = mirror(POLE, N_HIT); LAT = (LAT - LAT.dot(VIEW) * VIEW).normalized()          # "north" of the mirrored giant, as the camera sees it on the skin

def principled(g, thick, rough=0.):
    b = g.add("ShaderNodeBsdfPrincipled")
    for k, v in (("Base Color", (1, 1, 1, 1)), ("Roughness", rough), ("IOR", 1.0), ("Transmission Weight", 1.), ("Thin Film IOR", 1.33)): b.inputs[k].default_value = v
    g.put(b.inputs["Thin Film Thickness"], thick); return b.outputs[0]

def near(east, north):
    """a point of the unit ball beside the mirror point, in units of p"""
    e = LAT.cross(N_HIT).normalized(); return (N_HIT + e * east + LAT * north).normalized()

EYES = [(near(.016, -.021), .0105, 7.5), (near(-.022, .012), .0075, -6.5), (near(.031, .017), .0065, 6.), (near(-.036, -.024), .009, -6.), (near(.004, .034), .006, 5.5), (near(.058, -.012), .012, 6.5), (near(-.07, .03), .012, 6.)]
#           nanometres: silver 80-120, straw 130-150, copper 160-180, violet 200, slate blue 225-250
TONES = [(0., .06), (.16, .13), (.34, .26), (.50, .40), (.62, .50), (.72, .57), (.80, .66), (.87, .80), (.93, .90), (1., .72)]

def weather(g, p, size=1., along=None, lo=62., hi=255., stretch=3.2, seed=0., storms=False, tones=None):
    """storm bands in the thickness. size = width of a belt in units of p"""
    if storms:
        for c, r, a in EYES: p = spin(g, p, c, r, a)
    ax = Vector(along or LAT).normalized(); q = g.v("SCALE", p, scale=1. / size); q = g.v("ADD", q, (seed, seed * .7, -seed * .4))
    d = g.v("DOT_PRODUCT", q, ax); q = g.v("ADD", q, g.v("SCALE", ax, scale=g.m("MULTIPLY", d, stretch - 1.)))          # long clouds along the belts
    _, a = g.noise(q, .28, 3, .5); q1 = g.v("ADD", q, g.v("SCALE", g.v("SUBTRACT", a, (.5, .5, .5)), scale=2.6))
    _, b = g.noise(q1, .75, 5, .55); q2 = g.v("ADD", q1, g.v("SCALE", g.v("SUBTRACT", b, (.5, .5, .5)), scale=1.25))
    _, c = g.noise(q2, 2.3, 7, .6); q3 = g.v("ADD", q2, g.v("SCALE", g.v("SUBTRACT", c, (.5, .5, .5)), scale=.42))
    lat = g.v("DOT_PRODUCT", q3, ax); s = g.m("MULTIPLY_ADD", g.m("SINE", g.m("MULTIPLY", lat, 1.15)), .5, .5); f, _ = g.noise(q3, .9, 8, .62)
    t = g.m("ADD", g.m("MULTIPLY", s, .55), g.m("MULTIPLY", f, .52)); return g.m("MULTIPLY_ADD", g.ramp(g.m("MULTIPLY_ADD", t, 1.45, -.27), tones or TONES, "EASE"), hi - lo, lo)

#        share of the area -> nanometres: slate (nearly gone), silver, cream, straw, gold, copper, a little violet
QUIET = [(0., 47.), (.09, 58.), (.21, 82.), (.40, 104.), (.60, 119.), (.74, 132.), (.84, 147.), (.91, 163.), (.96, 176.), (.988, 189.), (1., 199.)]

def stormy(g, p, name="a", front=.12, back=.95, turn=(0., 0.), tones=QUIET):
    """thickness from the simulated weather (lead/storm.py), laid round the spot where the giant is mirrored; its belts lie along the giant's ring. front, back = width of the picture in units of p on the near and on the far wall"""
    img = bpy.data.images.load(f"{ROOT}/out/storm_{name}.png", check_existing=True); img.colorspace_settings.name = "Non-Color"; e = LAT.cross(N_HIT).normalized(); n = N_HIT.cross(e).normalized()
    x, y = g.v("DOT_PRODUCT", p, e), g.v("DOT_PRODUCT", p, n); side = g.m("GREATER_THAN", g.v("DOT_PRODUCT", p, N_HIT), 0.); s = g.m("DIVIDE", 1., g.m("ADD", back, g.m("MULTIPLY", side, front - back)))
    u = g.xyz(g.m("ADD", g.m("MULTIPLY", x, s), .5 + turn[0]), g.m("ADD", g.m("MULTIPLY", g.m("MULTIPLY", y, s), 2.), .5 + turn[1]), 0); t = g.add("ShaderNodeTexImage", image=img, interpolation="Cubic", extension="REPEAT"); g.put(t.inputs[0], u)
    lo, hi = tones[0][1], tones[-1][1]; return g.m("MULTIPLY_ADD", g.ramp(t.outputs[0], [(a, (b - lo) / (hi - lo)) for a, b in tones]), hi - lo, lo)

def sphere(R, name, mat, seg=1024):
    """fine ball, built at once (Blender's own operator needs minutes for this)"""
    import numpy as np
    n, m = seg, seg // 2; th = np.linspace(0, np.pi, m + 1)[:, None]; ph = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]; V = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th) * np.ones_like(ph)], -1).reshape(-1, 3); i = np.arange(m)[:, None] * n; j = np.arange(n)[None]; k = (j + 1) % n; F = np.stack([i + j, i + n + j, i + n + k, i + k], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * R).astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def ball(R=BUBBLE_R, name="bubble", pattern=None, seg=1024, **kw):
    m, g = material(name); g.out(principled(g, (pattern or stormy)(g, g.v("SCALE", g.coord(), scale=1. / R), **kw))); return sphere(R, name, m, seg)

def dark_wall():
    """stands in for the cabin wall with the round hole: black"""
    m, g = material("black"); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=(.004, .004, .004))); n = 128
    v = [(r * math.cos(2 * math.pi * i / n), WALL_IN, r * math.sin(2 * math.pi * i / n)) for r in (WIN_R, 6.) for i in range(n)]; me = bpy.data.meshes.new("wall"); me.from_pydata(v, [], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    me.materials.append(m); o = bpy.data.objects.new("wall", me); bpy.context.scene.collection.objects.link(o); return o
