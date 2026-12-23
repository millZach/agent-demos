"""The air of the room and the first wave of the trip.
  h = api.load("final")                 the lit air, dust, jewels, lace; parents itself to the scene's camera
  api.infect(objects)                   the blue: works our pattern layer into the materials of other builders' objects (call once, only if the frames touch 6.9 to 30.2 s or 58.1 to 66.7 s)
  api.breathe(objects, f0, f1)          floor, mats and posts swell with the room's breath, 9 to 21 s
  api.animate(h, f0, f1)                keyframes for everything above
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
if os.path.basename(ROOT) == "air":                   # tried out in air/next
    ROOT = os.path.dirname(ROOT)
for p in (HERE, os.path.join(ROOT, "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np
import clock, eyes


_sky = None


def _state(t):
    """The room's sun, from the river builder's tables, so that shafts and lamp always agree."""
    global _sky
    if _sky is None:
        import importlib.util
        q = importlib.util.spec_from_file_location("air_river_sky", os.path.join(ROOT, "river", "sky.py")); _sky = importlib.util.module_from_spec(q); q.loader.exec_module(_sky)
    return _sky.state(t)


def sun_dir(t):
    """Unit vector from the room to the sun at film time t."""
    return np.array(_state(t)["sun"])


def _mix(keys, t):
    k = np.array([x[0] for x in keys], float); return np.array([np.interp(t, k, [x[1][j] for x in keys]) for j in range(len(keys[0][1]))])


AMB = [(0, (.10, .12, .16)), (10, (.10, .10, .16)), (14, (.11, .07, .14)), (21, (.05, .035, .11)), (28, (.02, .02, .07)), (45, (.02, .02, .07)), (58, (.10, .09, .15)), (64, (.12, .13, .17)), (70, (.13, .15, .19))]


def values(t):
    """Every number the air needs at film time t."""
    st = _state(t); d, a = st["sun"], _mix(AMB, t); e = eyes.eye(t); s = np.array(st["scol"]) * st["power"] * (1 - clock.smooth(10.5, 14.6, t) if t < 45 else clock.smooth(61.5, 63.6, t)); m = e["m"]; tanw = math.tan(math.radians(e["hfov"] / 2)); lens = 18 / tanw / 1000
    v = dict(time=t, sun_x=d[0], sun_y=d[1], sun_z=d[2], sun_r=s[0], sun_g=s[1], sun_b=s[2], amb_r=a[0], amb_g=a[1], amb_b=a[2])
    for n, c in (("lsun", np.array(st["scol"]) * st["power"]), ("lsky", np.array(st["zen"]) * .6 + np.array(st["mid"]) * .4), ("llow", np.array(st["hsun"]))):
        v.update({f"{n}_{x}": float(y) for x, y in zip("rgb", c)})
    v["haze"] = float(np.interp(t, [0, 3, 12, 16, 26, 28.5, 50, 58, 64, 70], [.0020, .0020, .0020, .0016, .0005, 0, 0, .0014, .0020, .0020])); v["smoke"] = float(np.interp(t, [0, 9, 13, 20, 28, 50, 58, 63, 65, 70], [.055, .070, .055, .025, .0, .0, .012, .05, .065, .04]))
    v.update(cam_x=m[0, 3], cam_y=m[1, 3], cam_z=m[2, 3], rx=m[0, 0], ry=m[1, 0], rz=m[2, 0], ux=m[0, 1], uy=m[1, 1], uz=m[2, 1], focus=e["focus"], lens=lens / (2 * e["fstop"]), pixel=tanw / 1280)
    v["dust"] = 1 - .6 * clock.smooth(9.5, 12.5, t) if t < 45 else .4 + .6 * clock.smooth(62.9, 64.4, t); v["jewels"] = 1.0
    v["threads"] = float(np.interp(t, [0, 9, 12, 14, 16, 19, 58, 63, 65, 70], [.9, .9, .6, .45, .2, 0, 0, .3, .9, .7])); v["amount"] = 1.0; v["rich"] = float(np.interp(t, [8.8, 14, 20, 28, 58, 63, 66], [0, .62, .85, 1, 1, .9, .5]))
    # the pattern runs on all the time, with a push on every beat: the sum of pulses up to now
    b = clock.beats(t); n = math.floor(b); x = b - n; v["beat"] = n + .35 * x + .65 * clock.smoother(0, .55, x); v["pulse"] = clock.pulse(t); v["flow"] = .045 * (v["beat"] - 16)
    # lace: grows out of her mouth from 10.2 s, a step on the bars at 10.51 and 12.26 s, full at 13.6; comes apart from 14.015 s, gone by 16; a little of it high up at 58 to 64 s
    S = clock.smooth; ss = clock.smoother; v["lace"] = S(10.0, 10.25, t) * (1 - S(15.9, 16.6, t)) if t < 45 else .30 * S(57.8, 58.3, t) * (1 - S(64.2, 65.2, t)); v["lace_high"] = float(t > 45)
    v["lace_step"] = .74 + .08 * ss(10.45, 10.95, t) + .13 * ss(12.20, 12.72, t) + .05 * ss(13.08, 13.5, t) + .04 * ss(13.5, 14.4, t) + .012 * v["pulse"] if t < 45 else 1.0
    v["pulse_wave"] = v["beat"] * .5; v["lace_gain"] = 1.0
    # the lips the stems come from and the eyes they keep free (mouth.py asks people/cast.py); outside the first lace nothing moves
    import lace, mouth
    x = min(max(t, 10.0), 16.6); l, f = mouth.lips(x) - lace.MOUTH, mouth.eyes(x); early = float(t < 45); v.update(lip_x=l[0] * early, lip_y=l[1] * early, lip_z=l[2] * early, face_x=f[0], face_y=f[1], face_z=f[2], face_free=early)
    # the smoke is drawn up into the roof hole, from 20.9 s; it never stops, we rise through it at 29.2 s and it stays below us: a spiral that winds up tighter and faster
    v["column"] = S(20.7, 21.4, t) if t < 45 else 0.0; v["column_up"] = S(20.7, 22.0, t) * 1.05; v["tight"] = ss(21.2, 27.5, t); x = max(0.0, min(t, 30.2) - 20.7); v["column_spin"] = .55 * x + .012 * x ** 3; v["raw_beat"] = b % 48.0
    v["breath"] = clock.breath(t) * clock.smooth(9, 11, t) * (1 - clock.smooth(20, 22, t))
    return v


def _trees(h):
    import bpy, blue
    return [x for x in h["trees"]] + blue.keyed()


def load(q="final", lace=None, jewels=None):
    """Only what the run shows is loaded (look.RANGE), if the renderer has set it."""
    import bpy, look, thin
    r = getattr(look, "RANGE", None); t0, t1 = (r[0] / 60, r[1] / 60) if r else (0, 70)
    if lace is None:
        lace = (t1 > 10.0 and t0 < 19.0) or (t1 > 57.9 and t0 < 65.5)
    c = bpy.data.collections.new("air"); bpy.context.scene.collection.children.link(c); h = dict(collection=c, trees=[], q=q)
    o = thin.build(*((6500, 260) if q == "final" else (4000, 200)), with_lace=lace, with_column=t1 > 20.6 and t0 < 30.2, still=t0 > 45); c.objects.link(o); h["thin"] = o
    h["trees"] += [o.modifiers[0].node_group] + [m.node_tree for m in o.data.materials]; _hold(h)
    if t1 > 14.0 and t0 < 19.7:
        import petals
        o = petals.build(420 if q == "final" else 250); c.objects.link(o); h["petals"] = o; h["trees"].append(o.modifiers[0].node_group)
    if t1 > 20.6 and t0 < 30.2:
        import riders
        o, ms = riders.build(); c.objects.link(o); h["riders"] = o; h["trees"] += [o.modifiers[0].node_group] + [m.node_tree for m in ms]
    if jewels is None:
        jewels = (t1 > 9.2 and t0 < 30.2) or (t1 > 57.9 and t0 < 64.8)
    if jewels:
        import jewels as j
        o, ms = j.build(1700 if q == "final" else 900); c.objects.link(o); h["jewels"] = o; h["trees"] += [o.modifiers[0].node_group] + [m.node_tree for m in ms]
    return h


def _hold(h):
    """The pane hangs in front of whatever camera the scene has."""
    import bpy
    n = h["thin"].modifiers[0].node_group.nodes["camera"].inputs["Object"]
    if n.default_value != bpy.context.scene.camera:
        n.default_value = bpy.context.scene.camera


def infect(objects, kind=None, **more):
    """Puts the pattern layer into the materials of these objects. kind: "floor", "post", "mat", "cloth", "skin", "roof", "cup" or None (guessed from names and shape). more: flow, size, motif, relief, hold, most, where, reach."""
    import infect as i
    return i.infect(objects, kind, **more)


def breathe(objects, f0, f1):
    """Boards, mats, posts and what stands on them swell with the room's breath (9 to 21 s)."""
    import breathing
    breathing.breathe(list(objects), f0, f1, lambda t: clock.breath(t) * clock.smooth(9, 11, t) * (1 - clock.smooth(19.8, 21.6, t)) if t < 45 else 0.0)


def set_time(h, t):
    """Without keyframes, for one still."""
    _hold(h); v = values(t)
    for tr in _trees(h):
        for n in tr.nodes:
            if n.type == "VALUE":
                k = n.name.replace(" ", "_")
                if k in v:
                    n.outputs[0].default_value = float(v[k])


def animate(h, f0, f1):
    """Keyframes for film frames f0 to f1. May be called again for other stretches."""
    import look
    _hold(h); vs = [values(x / 60) for x in range(f0 - 1, f1 + 2)]
    for tr in _trees(h):
        for n in tr.nodes:
            if n.type == "VALUE" and n.name.replace(" ", "_") in vs[0]:
                k = n.name.replace(" ", "_"); look.keys(tr, f'nodes["{n.name}"].outputs[0].default_value', f0 - 1, [v[k] for v in vs])
