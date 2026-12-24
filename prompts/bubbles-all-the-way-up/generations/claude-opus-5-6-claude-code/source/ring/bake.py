"""Turns the giant of src/world.py into flat pictures, exactly as it is there: its clouds as a map (longitude x latitude) and the density of its ring by distance.   tools/b cpu ring/bake.py -- [width]
-> out/ring/clouds.png (linear light, middle = the meridian that still 2 shows, as still 2 shows it: mirrored), out/ring/ring.png (one line, radius 1.22 to 2.34)"""
import bpy, os, sys; bpy.ops.wm.read_factory_settings(use_empty=True)
from world import *
W = int((sys.argv[sys.argv.index("--") + 1:] or [4096])[0]); os.makedirs(f"{ROOT}/out/ring", exist_ok=True)
P = PLANET_DIR; side = P.cross(Vector((0, 0, 1))).normalized(); up = side.cross(P).normalized(); tip = math.radians(3.0); pole = (up * math.cos(tip) - P * math.sin(tip) + side * .17).normalized(); M = pole.to_track_quat("Z", "Y").to_matrix()          # as in giant()
c = M.inverted() @ (-P); lon0 = math.atan2(c.y, c.x); print("meridian in still 2:", math.degrees(lon0), "latitude", math.degrees(math.asin(c.z)))
def flat(name, w, h, fn):
    sc = bpy.context.scene
    for o in list(sc.objects): bpy.data.objects.remove(o)
    setup(w, h, 1, 0.); sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = .01; sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"
    m, g = material(name); u, v, _ = g.sep(g.coord()); g.out(g.shader("ShaderNodeEmission", Color=fn(g, u, v), Strength=1.)); a = w / h
    me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.scale = (a, 1, 1)
    k = bpy.data.cameras.new("c"); k.type = "ORTHO"; k.ortho_scale = max(a, 1); q = bpy.data.objects.new("c", k); sc.collection.objects.link(q); q.location = (a / 2, .5, 1); sc.camera = q
    i = sc.render.image_settings; i.file_format = "PNG"; i.color_depth = "16"; i.color_mode = "RGB"; i.compression = 5; sc.render.filepath = f"{ROOT}/out/ring/{name}.png"; bpy.ops.render.render(write_still=True); print("BAKED", name, w, h, flush=True)
def cl(g, u, v):
    la = g.m("MULTIPLY", g.m("SUBTRACT", v, .5), math.pi); lo = g.m("SUBTRACT", lon0, g.m("MULTIPLY", g.m("SUBTRACT", u, .5), 2 * math.pi)); k = g.m("COSINE", la)          # to the right = towards smaller longitude: the mirror picture
    return clouds(g, g.xyz(g.m("MULTIPLY", k, g.m("COSINE", lo)), g.m("MULTIPLY", k, g.m("SINE", lo)), g.m("SINE", la)))[0]
def rg(g, u, v):
    rad = g.m("MULTIPLY_ADD", u, 2.34 - 1.22, 1.22); n1, _ = g.noise(g.xyz(rad, 0, 0), 11., 9, .72); n2, _ = g.noise(g.xyz(rad, 3, 0), 90., 4, .7)
    den = g.ramp(g.m("ADD", g.m("MULTIPLY", n1, .75), g.m("MULTIPLY", n2, .25)), [(.36, .03), (.46, .55), (.56, .95), (.66, .70)]); gap = g.ramp(g.m("DIVIDE", rad, 2.6), [(.0, 0.), (.478, 0.), (.484, 1.), (.752, 1.), (.757, .02), (.775, .02), (.780, 1.), (.881, 1.), (.885, 0.)])
    return g.mix(1., den, gap, "MULTIPLY")
flat("ring", 16384, 8, rg); flat("clouds", W, W // 2, cl)
