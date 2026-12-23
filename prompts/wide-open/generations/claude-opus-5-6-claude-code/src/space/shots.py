"""Pictures of single assets.  tools/b light space/shots.py -- flower [size]"""
import math, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/space"]
import bpy, mathutils
import numpy as np
import look
import spkit as kit
A = look.args(); what = A[0]; size = int(A[1]) if len(A) > 1 else 640
look.empty(); W = bpy.data.worlds.new("w"); bpy.context.scene.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (.010, .016, .045, 1)
cam = look.camera()


def view(p, to, hfov=40, focus=None):
    p, to = mathutils.Vector(p), mathutils.Vector(to); cam.location = p; cam.rotation_quaternion = (to - p).to_track_quat("-Z", "Y"); cam.data.lens = 18 / math.tan(math.radians(hfov) / 2)


if what == "flower":
    import spflower as flower
    look.setup((size, size * 9 // 16), 48); L = bpy.data.lights.new("a", "AREA"); L.energy = 60; L.size = 3; L.color = (.6, .75, 1); l = bpy.data.objects.new("a", L); l.location = (-2, -3, 3); l.rotation_euler = (.8, 0, -.6); kit.put(l, None)
    for i, op in enumerate((0, .2, .4, .6, .8, 1.0)):
        o = flower.star_flower(op, i, "near"); o.location = ((i % 3 - 1) * 2.0, 0, (.5 - i // 3) * 2.0); o.rotation_euler = (math.radians(58), 0, .3 * i)
    view((0, -7.6, .3), (0, 0, 0), 46); look.shoot("look/space/flower_row.jpg")
if what == "hero":
    import spflower as flower
    look.setup((size, size * 9 // 16), 48); o = flower.star_flower(.4, 5, "hero"); 
    for i, (op, d) in enumerate(((.45, 3.2), (.8, 2.0), (1.0, 1.0), (1.1, .5))):
        flower.set_open(o, op); view((.08, .1, d), (0, 0, 0), 77); look.shoot(f"look/space/hero_{i}.jpg")
if what == "points":
    import spsky
    look.setup((900, 300), 32); view((0, -6, 0), (0, 0, 0), 60); g = np.random.default_rng(1); m = spsky.star_material(); bpy.context.scene.cycles.transparent_max_bounces = 96
    def simple(n): return n.shadd(n.clear(), n.emit(n.attr("col", "Color"), 2.0))
    def face(n): return n.emit(n("ShaderNodeNewGeometry", out="Normal"), 1.0)
    def pw(n): return n.emit(n.attr("col", "Color"), n.attr("pow"))
    ms = [kit.material("a", simple), kit.material("b", pw), m, kit.material("c", face)]
    for i, mm in enumerate(ms):
        p = g.uniform(-.6, .6, (60, 3)) + np.array([-3 + i * 2, 0, 0]); o = kit.points(f"p{i}", p, .06, mm, None, col=spsky.star_colors(g, 60), lum=np.full(60, .02), size=np.full(60, .06))
        if i in (1, 2): spsky.star_nodes(o, f"n{i}", cam)
    look.shoot("look/space/points.jpg")
if what == "points2":
    import spsky
    look.setup((900, 300), 32); W.node_tree.nodes["Background"].inputs[0].default_value = (.3, .2, .2, 1); g = np.random.default_rng(1); m = spsky.star_material(); bpy.context.scene.cycles.transparent_max_bounces = 96
    m2 = kit.material("only clear", lambda n: n.clear()); m3 = kit.material("clear and light", lambda n: n.shadd(n.clear(), n.emit((1, .5, .2), .2)))
    for j, off in enumerate((0, 1500.)):
        c0 = np.array([off, 0, off]); view(c0 + (0, -6, 0), c0, 60)
        for i, (mm, lum) in enumerate(((m, .02), (m, .0004), (m2, .02), (m3, .02))):
            p = g.uniform(-.6, .6, (60, 3)) + np.array([-3 + i * 2, 0, 0]) + c0; o = kit.points(f"p{i}{j}", p, .06, mm, None, col=spsky.star_colors(g, 60), lum=np.full(60, lum), size=np.full(60, .06))
            if i < 2: spsky.star_nodes(o, f"n{i}{j}", cam)
        look.shoot(f"look/space/points{j}.jpg")
if what == "trees":
    import spearth, spsky, sppath as P
    s = look.setup((size, size * 9 // 16), 40); spsky.world(); spsky.set_clock([0, 1, 2]); c = kit.coll("t"); src = kit.hidden("space trees"); m = spearth.leaf_material(); off = P.EARTH + np.array([300., 300, 0])
    for o in spsky.lamps(c, None): o.data.energy = o["full"]
    for i, k in enumerate(spearth.KINDS):
        rng = np.random.default_rng(60 + i); v, f, u, sh = spearth.palm(rng, "final") if k == "palm" else spearth.crown(rng, k, "final"); print(k, len(v)); kit.mesh(f"space tree {i:02d} {k}", v, f, m, c=src, smooth=False, up=u, leaf=sh)
    p = np.array([((i % 3 - 1) * 17., (i // 3 - 1) * 15., 0) for i in range(9)]) + off; tint = np.array([(.050, .098, .026), (.040, .085, .034), (.030, .070, .030), (.070, .110, .030), (.085, .125, .045), (.78, .50, .06), (.045, .080, .028), (.075, .120, .034), (.060, .105, .040)]); kit.scatter("forest", src, p, np.zeros((9, 3)), np.ones(9), np.arange(9), c=c, tint=np.c_[tint, np.ones(9)], glow=np.zeros(9))
    cam.data.clip_end = 9000; view(off + (0, -48, 30), off + (0, -2, 0), 46); look.shoot("look/space/trees_a.jpg"); view(off + (-6, -26, 20), off + (0, 0, 2), 40); look.shoot("look/space/trees_b.jpg")
