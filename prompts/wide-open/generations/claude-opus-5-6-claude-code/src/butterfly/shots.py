"""Test pictures. Blender on the farm:  tools/b light butterfly/shots.py -- <view> [<view> ...] [res=960x540] [spp=48] [q=final] [blur]
views: room:<t> = our own eyes at film second t with the room's light, a stand-in cup, floor and roof; near:<t>:<deg>:<up>:<dist> = a camera round the body; top, under, side = the model alone; lod:1, lod:2; flock:<t>; giant:<t>"""
import math, os, sys
_me = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_me, os.path.join(os.path.dirname(_me), "src")]
import bpy, mathutils, numpy as np
import look, eyes, clock, parts, api, perform

A = look.args(); opt = dict(a.split("=") for a in A if "=" in a); views = [a for a in A if "=" not in a and a != "blur"]; tag = opt.get("tag", ""); look.empty(); s = look.setup(tuple(int(x) for x in opt.get("res", "960x540").split("x")), int(opt.get("spp", 48)), blur="blur" in A); cam = look.camera()


def mat(name, col, rough=.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = tuple(col) + (1,); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m


def lathe(name, prof, m, n=128):
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m); me.polygons.foreach_set("use_smooth", [True] * len(f)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def room(frames):
    g = []
    for f in sorted(set(frames)):                                       # light for each stretch by itself
        g = g[:-1] + [[g[-1][0], f]] if g and f - g[-1][1] <= 40 else g + [[f, f]]
    for a, b in g:
        parts.get("river").light(None, a, b)
    wood = mat("w", (.20, .11, .055), .5); lathe("floor", [(.001, -.002), (7.4, -.002)], wood); lathe("roof", [(.75, 8.4), (8.2, 2.2)], mat("r", (.17, .12, .07), .9))
    for k in range(28):
        a = 2 * math.pi * k / 28; bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.06, depth=9.7); o = bpy.context.object; p, q = mathutils.Vector((.75 * math.cos(a), .75 * math.sin(a), 8.3)), mathutils.Vector((8.2 * math.cos(a), 8.2 * math.sin(a), 2.1)); o.location = (p + q) / 2; o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler(); o.data.materials.append(wood)
    cup = lathe("cup", [(.001, -.052), (.030, -.052), (.045, -.035), (.054, -.008), (.0563, .0095), (.0563, .0119), (.0553, .0120), (.0543, .0113), (.0537, .0098), (.0525, .001), (.050, -.02)], mat("c", (.16, .075, .032), .35)); brew = lathe("brew", [(.0001, 0), (.0528, 0)], mat("b", (.045, .016, .006), .05))
    for f in sorted({g + d for g in frames for d in (-1, 0, 1)}):
        for o in (cup, brew):
            o.location = eyes.cup(f / 60)["pos"]; o.keyframe_insert("location", frame=f)


def studio():
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .68, .9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
    for loc, e, size in (((-.5, .7, .55), 14, .35), ((.8, -.2, .5), 4, .6)):
        l = bpy.data.lights.new("l", "AREA"); l.energy, l.size = e, size; o = bpy.data.objects.new("l", l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (-mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lathe("ground", [(.001, -.05), (6, -.05)], mat("g", (.20, .19, .17), .7))


def from_(target, deg, up, dist, lens=None):
    a, b = math.radians(deg), math.radians(up); p = np.array(target) + dist * np.array([math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)]); q = (mathutils.Vector(target) - mathutils.Vector(p)).to_track_quat("-Z", "Y"); m = np.eye(4); m[:3, :3] = np.array(q.to_matrix()); m[:3, 3] = p
    return dict(m=m, hfov=lens or 40, focus=dist, fstop=11)


kinds = {v.split(":")[0] for v in views}; T = {}
if kinds & {"room", "near"}:
    fr = [round(float(v.split(":")[1]) * 60) for v in views if v.split(":")[0] in ("room", "near")]; room(fr); h = api.load(opt.get("q", "final"), int(opt.get("lod", 0)))
    for f in fr:
        api.animate(h, f, f)
    for v in views:
        w = v.split(":"); t = float(w[1]); f = round(t * 60)
        if w[0] == "room":
            e = eyes.eye(t)
            for a, b, c, d in ((6.3, 6.6, 8.9, 9.4), (22.9, 22.92, 24.93, 24.95), (67.3, 67.6, 69.1, 69.5)):          # as gaze() in room/scene.py
                if a < t < d:
                    k = clock.smooth(a, b, t) * (1 - clock.smooth(c, d, t)); z, n = perform.focus(t); e["focus"], e["fstop"] = e["focus"] ** (1 - k) * z**k, e["fstop"] ** (1 - k) * n**k
            s.frame_set(f); look.aim(cam, e)
        else:
            s.frame_set(f); look.aim(cam, from_(perform.pose(f / 60)["root"][:3, 3], *[float(x) for x in w[2:5]], *([float(w[5])] if len(w) > 5 else [])))
        look.shoot(f"look/butterfly/{tag}{v.replace(':', '_')}.jpg")
elif kinds & {"top", "under", "side", "model"}:
    studio(); h = api.load("final"); rest = dict(root=np.eye(4), parts={}, keys={}); phi = float(opt.get("phi", 6)); R = np.eye(3)
    for v in views:
        w = v.split(":"); ph = {"side": 89}.get(w[0], phi)
        for sd, m in (("R", 1), ("L", -1)):
            for k in "FH":
                h.parts[f"{k}_{sd}"].rotation_quaternion = perform.quat(perform.ry(-min(ph + (2.4 if k == "F" else 0), 91.6 if k == "F" else 89.4) * m) @ perform.rz((-24 if ph > 60 else -9) * m * (1 if k == "F" else -.25)))
            h.parts[f"antenna_{sd}"].rotation_quaternion = perform.quat(perform.rz(-m * 23) @ perform.rx(27))
            for i, c in enumerate(((3.0, 12, -10.5), (6.5, 1.5, -10.5), (5.5, -11.5, -10.5))):
                for part, M in zip(("femur", "tibia", "foot"), perform.leg(i, sd, np.array(c) * [m, 1, 1], np.array([-.2 * m, (-.5, .1, .6)[i], .7]))):
                    o = h.parts[f"leg{i}_{part}_{sd}"]; o.location = M[:3, 3]; o.rotation_quaternion = perform.quat(M[:3, :3])
        c = {"top": (0, 80, .30, 34), "under": (0, -80, .30, 34), "side": (90, 8, .30, 24)}.get(w[0]) or [float(x) for x in w[1:5]]; at = [float(x) * .001 for x in w[5:8]] if len(w) > 7 else (0, 0, .02 if w[0] == "side" else 0)
        bpy.data.objects["ground"].location.z = -5 if w[0] == "under" else .0395; look.aim(cam, from_(at, *c)); bpy.context.view_layer.update(); look.shoot(f"look/butterfly/{tag}{v.replace(':', '_')}.jpg")
elif "lod" in kinds:
    studio(); bpy.data.objects["ground"].location.z = -1
    for v in views:
        l = int(v.split(":")[1]); P = api.phases(l, 24)
        for i, o in enumerate(P[::3]):
            q = bpy.data.objects.new("x", o.data); s.collection.objects.link(q); q.location = ((i % 4 - 1.5) * .16, (.5 - i // 4) * .15, 0); q.rotation_euler = (.5, 0, 0)
        look.aim(cam, from_((0, 0, 0), 10, 50, 1.1, 36)); look.shoot(f"look/butterfly/{tag}lod_{l}.jpg")
        for o in [o for o in s.collection.objects if o.name.startswith("x")]:
            bpy.data.objects.remove(o)
elif "flock" in kinds:
    fr = [round(float(v.split(":")[1]) * 60) for v in views]; room(fr); api.flock(None, min(fr), max(fr))
    for f in fr:
        look.key_camera(cam, eyes.eye, f, f)
    for v, f in zip(views, fr):
        look.shoot(f"look/butterfly/{tag}{v.replace(':', '_')}.jpg", f)
elif "giant" in kinds:
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.02, .035, .09, 1); l = bpy.data.lights.new("s", "SUN"); l.energy = 3; l.angle = .05; o = bpy.data.objects.new("s", l); s.collection.objects.link(o); o.rotation_euler = (math.radians(35), math.radians(-30), 0)
    for v in views:
        t = float(v.split(":")[1]); g = globals().get("G") or api.giant(opt.get("q", "final")); G = g; f = round(t * 60); api.animate_giant(g, f, f, lambda t: dict(pos=np.array([0, 0, 0]), ahead=np.array([0, 1., 0]), up=np.array([0, 0, 1.]), span=120.)); s.frame_set(f); look.aim(cam, dict(from_((0, 0, 0), 8, 28, 150, 62), focus=150, fstop=8)); look.shoot(f"look/butterfly/{tag}{v.replace(':', '_')}.jpg")
print("DONE", f"memory {look.memory():.1f} GB")
