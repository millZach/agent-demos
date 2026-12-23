"""Test pictures.  tools/b light hands/shots.py -- <what> [size] ...
  clay [R|L|S] [pose]    six views of one hand in plain clay (one sheet)"""
import math, os, sys
sys.path[:0] = ["/root/work/wideopen/hands", "/root/work/wideopen/src"]
import bpy, mathutils
import numpy as np
import look, skel, build

A = look.args(); what = A[0] if A else "clay"
OPEN = {j: ((4, a[1] * 2.2, 0) if j[:2] == "pp" else (6, 0, 0) if j[:2] in ("mp", "dp") else a) for j, a in skel.REST.items()}
FIST = {j: ((62, 0, 0) if j[:2] == "pp" else (78, 0, 0) if j[:2] == "mp" else (45, 0, 0) if j[:2] == "dp" else a) for j, a in skel.REST.items()}; FIST.update(mc1=(8, -14, 0), pp1=(30, 0, 0), dp1=(35, 0, 0))
POSES = dict(rest=skel.REST, open=OPEN, fist=FIST)


def light(kind, energy, size, at, to=(0, .09, 0), col=(1, 1, 1)):
    d = bpy.data.lights.new("l", "AREA"); d.energy = energy; d.size = size; d.color = col; o = bpy.data.objects.new("l", d); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (mathutils.Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler(); return o


def world(col=(.35, .4, .5), s=.35):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*col, 1); w.node_tree.nodes["Background"].inputs[1].default_value = s


def look_at(cam, at, to, up=(0, 0, 1), hfov=30, focus=None, fstop=8):
    cam.animation_data_clear(); cam.data.animation_data_clear()             # else the film's own camera path wins
    f = skel.unit(np.array(to, float) - at); r = np.cross(f, up); r = skel.unit(r if np.linalg.norm(r) > 1e-4 else (1, 0, 0)); u = np.cross(r, f); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, at; look.aim(cam, dict(m=m, hfov=hfov, focus=focus, fstop=fstop))


def sheet(paths, out, cols=3):
    ims = []
    for p in paths:
        i = bpy.data.images.load(p); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4)); bpy.data.images.remove(i)
    while len(ims) % cols:
        ims.append(np.zeros_like(ims[0]))
    rows = [np.concatenate(ims[k:k + cols], 1) for k in range(0, len(ims), cols)]; a = np.concatenate(rows[::-1], 0); i = bpy.data.images.new("sheet", a.shape[1], a.shape[0]); i.pixels.foreach_set(a.ravel()); i.filepath_raw = out; i.file_format = "JPEG"; i.save()


VIEWS = [((0, .075, .60), (0, .075, 0), (0, 1, 0)), ((0, .075, -.60), (0, .075, 0), (0, 1, 0)), ((-.60, .075, .02), (0, .075, -.01), (0, 0, 1)), ((.60, .075, .02), (0, .075, -.01), (0, 0, 1)), ((-.28, .55, .22), (0, .07, -.01), (0, 0, 1)), ((-.30, -.32, .40), (0, .08, -.01), (0, 0, 1))]

if what == "clay":
    who = A[1] if len(A) > 1 else "R"; look.empty(); m = bpy.data.materials.new("clay"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.42, .36, .32, 1); b.inputs["Roughness"].default_value = .55
    arm = build.hand(who, [m, m]); H = skel.Hand(*build.SIZE[who]); side = "R" if who == "R" else "L"
    world(); s = look.setup((620, 620), 24); cam = look.camera(); light("a", 7, .12, (-.5, .5, .55)); light("b", 5, .15, (.5, -.1, -.55)); light("c", 2, .3, (.6, .4, .3))
    for pn in A[2:] or ["rest"]:
        w = dict(H.rest()); w.update(H.fingers(POSES[pn])); w = w if side == "R" else {k: skel.mirror(v) for k, v in w.items()}; build.pose(arm, side, w, H); ps = []
        for i, (at, to, up) in enumerate(VIEWS):
            look_at(cam, at, to, up, 24); q = f"/root/work/wideopen/out/hands_clay_{who}_{i}.jpg"; look.shoot(q); ps.append(q)
        sheet(ps, f"/root/work/wideopen/look/hands/clay_{who}_{pn}.jpg")


def roof():
    """Stand-in for the maloca: right places and sizes, rough shapes. 28 rafters, purlins, thatch, floor, posts."""
    def stuff(n, c, r=.8):
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
    beam, thatch, plank = stuff("beam", (.36, .20, .10)), stuff("thatch", (.115, .072, .036), .95), stuff("plank", (.17, .10, .055), .6)
    def rod(a, b, r, m, n=10):
        a, b = np.array(a, float), np.array(b, float); d = skel.unit(b - a); u = skel.unit(np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))); w = np.cross(d, u); t = np.arange(n) / n * 2 * math.pi; c = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w; v = np.concatenate([a + c * r, b + c * r * .8]); i = np.arange(n); j = (i + 1) % n; return v, np.stack([i, j, j + n, i + n], 1)
    def many(rods, m, name):
        V, F, k = [], [], 0
        for v, f in rods:
            V.append(v); F.append(f + k); k += len(v)
        build.mesh(name, np.concatenate(V), np.concatenate(F), [m])
    P = lambda a, r, z: (r * math.sin(a), r * math.cos(a), z); hz = lambda r: 8.4 - (r - .75) * (6.2 / 7.45); A = [2 * math.pi * k / 28 for k in range(28)]
    many([rod(P(a, .75, 8.4), P(a, 8.2, 2.2), .075, beam) for a in A], beam, "rafters"); many([rod(P(a, r, hz(r) + .10), P(a + 2 * math.pi / 56, r, hz(r) + .10), .028, beam, 6) for r in np.arange(1.3, 8.2, .62) for a in np.arange(56) * 2 * math.pi / 56], beam, "purlins")
    many([rod(P(math.radians(22.5 + 45 * k), 4.4, 0), P(math.radians(22.5 + 45 * k), 4.4, 5.3), .13, beam) for k in range(8)] + [rod(P(2 * math.pi * k / 14, 6.8, 0), P(2 * math.pi * k / 14, 6.8, 3.3), .10, beam) for k in range(14)], beam, "posts")
    n, rr = 280, np.linspace(.85, 8.5, 90); a = np.arange(n) / n * 2 * math.pi; r = np.random.default_rng(2); V = np.concatenate([np.stack([q * np.sin(a), q * np.cos(a), hz(q) + .17 + r.uniform(-.05, .05, n)], 1) for q in rr]); i = np.arange(len(rr) * n).reshape(len(rr), n); j = np.roll(i, -1, 1); build.mesh("thatch", V, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), [thatch])
    build.mesh("floor", np.array([[-7, -7, 0], [7, -7, 0], [7, 7, 0], [-7, 7, 0]], float), np.array([[0, 1, 2, 3]]), [plank])


def evening(sun=5.5):
    """Low gold sun from the front left, soft sky all round, some bounce from the floor."""
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; g = t.nodes.new("ShaderNodeTexCoord"); s = t.nodes.new("ShaderNodeSeparateXYZ"); r = t.nodes.new("ShaderNodeValToRGB"); t.links.new(g.outputs["Generated"], s.inputs[0]); t.links.new(s.outputs[2], r.inputs[0]); e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.10, .09, .05, 1); e[1].position = .6; e[1].color = (.22, .36, .62, 1); q = e.new(.03); q.color = (1.5, .78, .32, 1); q = e.new(.18); q.color = (.95, .72, .48, 1); t.links.new(r.outputs[0], t.nodes["Background"].inputs[0]); t.nodes["Background"].inputs[1].default_value = 1.0
    d = bpy.data.lights.new("sun", "SUN"); d.energy = sun; d.angle = .012; d.color = (1, .66, .34); o = bpy.data.objects.new("sun", d); bpy.context.scene.collection.objects.link(o); a, b = math.radians(-14), math.radians(7); v = -mathutils.Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))); o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()


def seen(t):
    import eyes
    return eyes.eye(t)


def look_smooth(a, b, t):
    x = min(1, max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x)


def ring(h, t, n=620, spp=32, c=None, tag="around"):
    """The cup and the hands at film time t from outside, six sides, on one sheet."""
    import api, eyes, moves
    s = bpy.context.scene; cam = s.camera; cam.animation_data_clear(); cam.data.animation_data_clear(); f = round(t * 60); api.animate(h, f, f); s.frame_set(f); grab = 64.9 < t < 69.0; c = np.array(c if c is not None else (moves.grabbed(t)[0] @ np.array([0, .085, 0, 1]))[:3] if grab else moves.cup(t)[:3, 3]); ls = [light("key", 4, .25, c + np.array([-.5, -.4, .6]), c), light("rim", 5, .3, c + np.array([.7, .5, .1]), c), light("low", 2, .4, c + np.array([-.3, .5, -.4]), c)]; ps = []
    for i, d in enumerate(((0, .04, .55), (0, -.50, .28), (.55, .05, .10), (0, .55, .05), (-.40, .40, .05), (0, -.05, -.55))):
        if grab and i == 0:
            look.aim(cam, dict(eyes.eye(t), fstop=11))
        else:
            look_at(cam, c + np.array(d, float), c + np.array([0, 0, -.02]), (0, 1, 0) if abs(d[2]) > .5 else (0, 0, 1), 32)
        q = f"/root/work/wideopen/out/hands_{tag}_{i}.jpg"; look.shoot(q, f); ps.append(q)
    sheet(ps, f"/root/work/wideopen/look/hands/{tag}_{t:05.2f}.jpg")
    for o in ls:
        bpy.data.objects.remove(o)


def inside(h):
    """The view of still 4: from inside the cup, looking up at both hands."""
    import api
    s = bpy.context.scene; hid = [o for o in (h.wood, h.brew, h.bubbles, h.head) if o]
    for o in hid:
        o.hide_render = True
    for a in h.arm.values():
        a.animation_data_clear()
    api.around_rim(h, np.eye(4)); ls = [light("k", 9, .3, (-.4, .3, .45), (0, 0, 0)), light("k", 5, .3, (.45, -.3, .25), (0, 0, 0)), light("k", 1.2, .25, (0, 0, -.30), (0, 0, 0))]
    look_at(s.camera, np.array([0, 0, -.045]), np.array([0, 0, .1]), (0, -1, 0), 118); look.shoot("look/hands/inside.jpg")
    for o in hid:
        o.hide_render = False
    for o in ls:
        bpy.data.objects.remove(o)


def reaching(h, t=32.0):
    """The hand ahead of us in the dark, cool light from ahead and a warm one from the left, like in space."""
    import api
    s = bpy.context.scene; f = round(t * 60); O = np.array([0, 40.0, 0]); path = lambda u: skel.mat(skel.frame(skel.unit((-.14, 1, -.06)), (-.28, .06, 1)), O + [.13, .27, -.10 + .01 * math.sin(u * 2)]); api.reach(h, path, f, f, wave=1.0, light=.10, shoulder=lambda u: O + [.20, -.10, -.24]); s.frame_set(f); w = s.world; world((.10, .08, .16), .5); ls = [light("k", 9, .5, O + [-.6, .7, .5], O + [.1, .4, -.1], (1, .84, .74)), light("k", 7, .4, O + [.8, .8, .1], O + [.1, .4, -.1], (.5, .75, 1))]
    look_at(s.camera, O, O + [0, 1, -.12], (0, 0, 1), 62, .42, 4); look.shoot("look/hands/reach.jpg", f); s.world = w
    for o in ls:
        bpy.data.objects.remove(o)


if what == "around":                                                       # around [size] t t ...
    import api
    n = int(A[1]); look.empty(); h = api.load("final"); roof(); evening(2.0); look.setup((n, n), 32); look.camera()
    for t in A[2:]:
        ring(h, float(t), n)
    inside(h)

if what == "film":                                                         # film [WxH] [spp] t t t ...   the real thing through our eyes, in the stand-in room and the river's light
    import api, eyes, os, parts, time
    A[3:] = [q for tok in A[3:] for q in ([f"{x:.4f}" for x in np.arange(*[float(v) for v in tok[4:].split(":")])] if tok.startswith("mov:") else [tok])]      # "mov:0:4.2:.1" = many frames
    res = tuple(int(x) for x in A[1].split("x")); spp = int(A[2]); look.empty(); T = [float(t.split("@")[0]) for t in A[3:] if t[0].isdigit()]; t0 = time.time(); h = api.load("final", parts=("room",) + (("tee",) if os.environ.get("TEE", "1") == "1" else ())); real = "real" in os.environ.get("SHOT", ""); mal = parts.get("maloca") if real else None; mh = mal.load("rough", parts=("roof", "frame", "mats")) if real else roof(); s = look.setup(res, spp, blur="blur" in os.environ.get("SHOT", "")); cam = look.camera(); river = parts.get("river")
    if os.environ.get("HIM"):                                              # the real stranger of the face builder, with body and shirt
        look.RANGE = (round(min(T) * 60), round(max(T) * 60)); fa = parts.get("face"); him = fa.load("final", "stranger")
    if mal and mal._m.GLOW[0][1] == 1.25:                                  # maloca's lamp still has the times of the faster head: the new ones, only here
        mal._m.GLOW = (np.array([0, .65, 1.12, 1.90, 70.17, 70.95, 73]), mal._m.GLOW[1])
    for tok in A[3:]:                                                      # "66" a frame, "0@.1,.4,.5,.9" that part of it at 2560x1440, "out:66" six views from outside, "in" from inside the cup
        if tok == "in":
            inside(h); continue
        if tok == "reach":
            reaching(h); continue
        if tok.startswith("out:"):
            s.render.resolution_x = s.render.resolution_y = 480; ring(h, float(tok[4:]), 480); s.render.resolution_x, s.render.resolution_y = res; continue
        t = float(tok.split("@")[0]); crop = tok.split("@")[1] if "@" in tok else os.environ.get("CROP"); s.render.resolution_x, s.render.resolution_y = (2560, 1440) if crop else res
        f = round(t * 60); api.animate(h, f, f); river.light(None, f, f); mal and mal.animate(mh, f, f); os.environ.get("HIM") and fa.animate(him, f, f); look.key_camera(cam, seen, f, f)
        if tok == A[3]:
            print(f"READY {time.time() - t0:.1f} s", flush=True)
        r = s.render; r.use_border = r.use_crop_to_border = bool(crop)     # x0,y0,x1,y1 in shares of the picture (y from the bottom)
        if crop:
            r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = [float(c) for c in crop.split(",")]
        look.shoot(f"{os.environ.get('OUT', 'look/hands')}/{'crop' if crop else 'film'}_{t:05.2f}{'_' + crop.split(',')[0][1:] if crop else ''}.jpg", f)
