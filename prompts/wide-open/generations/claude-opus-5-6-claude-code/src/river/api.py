"""Everything outside the maloca, and the light of the whole room.

  river = parts.get("river")           (src/parts.py)
  river.light(None, f0, f1)            sun, sky and fill for film frames f0 to f1. Needs no load(). May be called for several stretches
  h = river.load("final")              the river, the jungle, the birds from assets/river.blend. "rough" = fewer trees. Honours look.RANGE
  river.animate(h, f0, f1)             water, mist, plants, birds. May be called for several stretches
Film frames at 60 a second."""
import math, os, sys
_me = os.path.dirname(os.path.abspath(__file__))
for _p in (_me, os.path.join(os.path.dirname(_me), "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import bpy, mathutils
import numpy as np
import look
import env as _env
import sky as _sky


def light(h, f0, f1):
    """Keys the sun lamp, the sky and the fill lamps for film frames f0 to f1 (one more on either side)."""
    s = bpy.context.scene; col = bpy.data.collections.get("river_light")
    if not col:
        col = bpy.data.collections.new("river_light"); s.collection.children.link(col)
    e, w, L = _env.env(), _env.world(), _env.lamps(col)
    if s.world != w:
        s.world = w
    a = f0 - 1; S = [_sky.state(f / 60) for f in range(a, f1 + 2)]; get = lambda n: np.array([x[n] for x in S])
    for n in _env.FLOATS:
        look.keys(e, f'nodes["{n}"].outputs[0].default_value', a, get(n))
    for n in _env.COLORS:
        v = get(n)
        for i in range(3):
            look.keys(e, f'nodes["{n}"].inputs[{i}].default_value', a, v[:, i])
    look.keys(L["river_sun"], "rotation_quaternion", a, [tuple(mathutils.Vector(x["sun"]).to_track_quat("Z", "Y")) for x in S])
    for n in ("river_water", "river_back"):
        P = [_env.place(n, x["t"]) for x in S]; look.keys(L[n], "location", a, [p for p, _ in P]); look.keys(L[n], "rotation_quaternion", a, [q for _, q in P])
    for n, p, c in (("river_sun", get("power"), "scol"), ("river_water", get("water") * _env.LAMPS["river_water"][6], "scol"), ("river_up", get("up") * _env.LAMPS["river_up"][6], "wup"), ("river_ripple", np.minimum(get("power") / 4.5, 1) * _env.LAMPS["river_ripple"][1], "scol"), ("river_top", get("top") * _env.LAMPS["river_top"][6], "wtop"), ("river_heart", get("heart") * _env.LAMPS["river_heart"][1], "wheart"), ("river_back", get("back") * _env.LAMPS["river_back"][6], "wback"), ("river_sky_far", get("back") * _env.LAMPS["river_sky_far"][1], "wfar"), ("river_down", get("down") * _env.LAMPS["river_down"][6], "wdown")):
        look.keys(L[n].data, "energy", a, p); look.keys(L[n].data, "color", a, get(c))
    return L


FLOCKS = {"dusk": (2.0, 14.5), "bat": (13.5, 21.5), "egret": (61.0, 70.5)}      # when each kind of bird is out
RINGS = {1: ((3.2, 8.6, 31), (11.4, -11, 40), (59.5, 17, 38), (66.2, 31, 27)), 2: ((5.4, -4.5, 36), (15.0, -14.5, 33), (63.9, 30, 36), (68.3, 12, 33))}     # fish: film time, place


def load(q="final", **what):
    have = set(bpy.data.node_groups); col = look.append("assets/river.blend", "river"); _env.merge(); lo, hi = look.RANGE or (0, 4199); lo, hi = lo / 60 - .1, hi / 60 + .1; h = dict(col=col, near=[], far=[], birds=[], q=q)
    for o in list(col.objects):
        k = o.get("flock") or (o.parent.get("flock") if o.parent else None)
        if k:
            if FLOCKS[k][0] > hi or FLOCKS[k][1] < lo:
                bpy.data.objects.remove(o); continue
            if o.get("flock"):
                h["birds"].append(o)
        elif "sway" in o:
            h["near"].append(o)
        elif o.get("row", 9) in (0, 1, 2, 3, 6):
            h["far"].append(o)
        if q == "rough" and not k and o.get("row") in (3, 4) and o.get("seed", 0) % 2:
            if o in h["far"]:
                h["far"].remove(o)
            bpy.data.objects.remove(o)
    h["water"] = next(m for m in bpy.data.materials if m.name.startswith("river_water")).node_tree; return h


def _wind(t, x, y):
    """Slow puffs that wander over the place, .35 to 1.2."""
    return .75 + .28 * np.sin(t * .55 - x * .045 + y * .02) + .17 * np.sin(t * .93 + x * .02 + y * .05 + 1.3)


def animate(h, f0, f1):
    a = f0 - 1; t = np.arange(a, f1 + 2) / 60.0
    for k, ev in RINGS.items():
        x, y, age = np.zeros(len(t)), np.full(len(t), -50.0), np.full(len(t), 60.0)
        for t0, ex, ey in ev:
            on = t >= t0; x[on], y[on], age[on] = ex, ey, t[on] - t0
        for n, v in (("x", x), ("y", y), ("age", age)):
            look.keys(h["water"], f'nodes["ring{k}_{n}"].outputs[0].default_value', a, v)
    for o in h["near"]:
        r = np.random.default_rng(o["seed"]); s = o["sway"] * _wind(t, *o.location[:2]); p = r.uniform(0, 6.28, 6); w = r.uniform(.8, 1.25, 6)
        bx = np.radians(1.7) * s * (np.sin(1.75 * w[0] * t + p[0]) * .7 + np.sin(3.1 * w[1] * t + p[1]) * .3 + np.sin(8.3 * w[2] * t + p[2]) * .07); by = np.radians(1.7) * s * (np.sin(1.55 * w[3] * t + p[3]) * .7 + np.sin(2.7 * w[4] * t + p[4]) * .3)
        look.keys(o, "delta_rotation_euler", a, np.stack([bx, by, .5 * bx], 1))
    for o in h["far"]:
        r = np.random.default_rng(o["seed"]); s = _wind(t, *o.location[:2]); p = r.uniform(0, 6.28, 4); w = r.uniform(.8, 1.25, 4); k = np.radians(.42 if o["row"] < 2 else .30)
        look.keys(o, "delta_rotation_euler", a, np.stack([k * s * (np.sin(1.15 * w[0] * t + p[0]) + .4 * np.sin(2.2 * w[1] * t + p[1])), k * s * (np.sin(.95 * w[2] * t + p[2]) + .4 * np.sin(2.0 * w[3] * t + p[3])), 0 * t], 1))
    for o in h["birds"]:
        _fly(o, a, t)


def _fly(o, a, t):
    k, i = o["flock"], o["idx"]; r = np.random.default_rng(100 * len(k) + i); p = r.uniform(0, 6.28, 5); n = np.array
    if k == "dusk":                                                      # a loose line of big birds going home along the river
        az = -46 + 4.35 * (t - 3) - 1.15 * i - .5 * (i % 2); d = 150 + 3 * i; el = 5.1 + .17 * (t - 3) + .16 * np.sin(t * .7 + p[0]) + .22 * (i % 3); hz, up, rest = 2.5, 34, .35
    elif k == "egret":                                                   # white birds low over the water into the sunrise
        az = 76 - 4.7 * (t - 63) + 1.7 * i + .5 * (i % 2); d = 66 + 4 * (i % 2); el = .35 + .13 * (t - 62) + .16 * np.sin(t * .8 + p[0]) + .42 * (i % 3); hz, up, rest = 2.1, 33, .25
    else:                                                                # bats hunting over the river
        q = t * .9 + p[0]; az = -12 + 34 * np.sin(q * .55 + p[1]) + 9 * np.sin(q * 1.9 + p[2]); d = 36 + 9 * np.sin(q * .8 + p[3]); el = 4.4 + 2.0 * np.sin(q * 1.7 + p[4]) + .8 * np.sin(q * 3.7 + p[2]); hz, up, rest = 7.5, 48, 0
    A = np.radians(az); x, y, z = d * np.sin(A), d * np.cos(A), .82 + d * np.tan(np.radians(el)); P = np.stack([x, y, z], 1); lo, hi = FLOCKS[k]; P[(t < lo) | (t > hi)] = (0, -300, -50); vx, vy, vz = (np.gradient(q) if len(t) > 1 else q * 0 for q in (x, y, z))
    head = np.unwrap(np.arctan2(-vx, vy)); look.keys(o, "location", a, P); look.keys(o, "rotation_euler", a, np.stack([np.clip(np.arctan2(vz, np.hypot(vx, vy)), -.6, .6), 0 * t, head], 1))
    ph = 2 * math.pi * hz * r.uniform(.92, 1.08) * t + p[4]; flap = np.sin(ph + .35 * np.sin(ph)) * (1 - rest * (np.sin(t * .9 + p[1]) > .6))
    if rest:                                                             # now and then a short glide, eased in and out
        g = np.clip((np.sin(t * .9 + p[1]) - .45) / .3, 0, 1); g = g * g * (3 - 2 * g); flap = np.sin(ph + .35 * np.sin(ph)) * (1 - g) + .18 * g
    for w in o.children:
        look.keys(w, "rotation_euler", a, np.stack([0 * t, -w["side"] * np.radians(up * flap + 6), 0 * t], 1))
