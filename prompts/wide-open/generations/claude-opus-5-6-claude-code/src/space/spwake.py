"""The lift (29.0 to 31 s): petals, leaves, blossoms, seeds and golden sparks come up from behind us in the wake of the butterfly, pass us, curl a little and grow small ahead of us. They take over from `bloom`'s own
petals, which we leave below us at 29.3 s; those are loaded here too, so that room and space show the same picture where they meet (1740 to 1752).
  load(q) -> S      animate(S, f0, f1)      python space/spwake.py : numbers only (how many are in the picture, how near, does any come in from inside the picture)
Every one keeps its own straight way seen from us: rel(t) = offset turned about the way + way * distance - lag * (how far we have gone since it passed us). All ways are worked out in numpy, the node group does the same sum.
Nothing is chosen or deleted while the film runs: whoever would pop up inside the picture, or come too near, is left out before."""
import math, sys
import numpy as np
import sppath as P
from clock import smooth

FIRST, LAST = 1740, 1912                      # film frames in which any of this may be seen
BELOW = 1786                                  # from here on the petals of the room all lie below us, out of the picture; scene.animate shrinks them to nothing, so that they do not lie round the house when we look down on it
START = 29.215                                # none of the new ones is in the picture before this moment: until then the room shows the same as we do
T0 = 29.0
FAR = (20.0, 40.0)                            # metres over which they shrink to nothing (4 cm are a point there)
END = (30.7, 31.45)                           # whoever is left then, small and far away
_c = {}


def eye_at(t):
    if "g" not in _c: g = np.arange(28.0, 32.6, 1 / 240); _c["g"] = g; _c["p"] = np.array([P.eye(x)["pos"] for x in g]); _c["m"] = np.array([P.eye(x)["m"][:3, :3] for x in g])
    t = np.asarray(t, float); return np.stack([np.interp(t, _c["g"], _c["p"][:, j]) for j in range(3)], -1)


def axes_at(t):
    eye_at(29.0); return _c["m"][np.clip(np.round((np.asarray(t) - 28.0) * 240).astype(int), 0, len(_c["g"]) - 1)]


def rel(q, t):
    """Places seen from our eyes, metres along the scene's axes."""
    s = np.maximum(t - q["t0"], 0); x = q["x0"] + q["u"] * s + .5 * q["acc"] * s * s; a = q["swirl"] * np.maximum(x, 0) / (1 + np.maximum(x, 0) * .06); o, d = q["off"], q["way"]
    turned = o * np.cos(a)[:, None] + np.cross(d, o) * np.sin(a)[:, None] + d * ((o * d).sum(1) * (1 - np.cos(a)))[:, None]; return turned * (1 - .22 * np.clip(x / 40, 0, 1))[:, None] + d * x[:, None] - q["lag"][:, None] * (eye_at(t) - q["e0"])


def picture(r, t):
    """x, y (0 to 1, y down) and distance; behind us: x = 9."""
    e = P.eye(t); h = math.tan(math.radians(e["hfov"]) / 2); c = r @ e["m"][:3, :3]; z = np.maximum(-c[:, 2], 1e-3); f = c[:, 2] < -.05; return np.where(f, .5 + c[:, 0] / z / 2 / h, 9.), np.where(f, .5 - c[:, 1] / z / 2 / h * 16 / 9, 9.), np.linalg.norm(r, axis=1)


def _make(r, k, near, wide, kinds, size, when):
    """when: (first, last, how much sooner more of them come)"""
    te = when[0] + (when[1] - when[0]) * r.random(k) ** when[2]; e = axes_at(te); a = r.uniform(0, 2 * np.pi, k); close = r.random(k) < near; rad = np.where(close, r.uniform(1.35, 2.9, k), 2.6 + wide * r.random(k) ** .8)
    way = -e[:, :, 2] + e[:, :, 0] * r.normal(0, .10, k)[:, None] + e[:, :, 1] * (r.normal(0, .10, k) - .06)[:, None]; way = P.unit(way); right = P.unit(np.cross(way, e[:, :, 1])); up = np.cross(right, way); off = (right * np.cos(a)[:, None] + up * np.sin(a)[:, None]) * rad[:, None]
    edge = np.minimum(.78 / np.maximum(np.abs(np.cos(a)), 1e-3), .44 / np.maximum(np.abs(np.sin(a)), 1e-3)); xe = rad / edge; u = r.uniform(7.0, 15.0, k) * (.72 + .09 * rad) * np.where(close, .62, 1.0); acc = r.uniform(2, 6, k); x0 = np.full(k, -1.2); s = (-u + np.sqrt(u * u + 2 * acc * (xe - x0))) / acc
    kind = r.choice(kinds[0], k, p=np.array(kinds[1], float) / sum(kinds[1])); kind = np.where(close & np.isin(kind, (1, 7, 16)), 0, kind); ax = r.normal(size=(k, 3))
    return dict(t0=te - s, x0=x0, u=u, acc=acc, off=off, way=way, lag=.06 + .40 * r.random(k) ** 1.2, e0=eye_at(te), swirl=np.where(np.cos(a) > 0, 1, -1) * r.uniform(.012, .05, k), size=size(r, k) * np.where(close, .8, 1.0), kind=kind, on=(np.floor((te - s) * 60) + .5) / 60, ph=r.uniform(0, 6.283, k), spin=r.normal(0, 2.4, k), axis=P.unit(ax))


def _sorted(q, name):
    """Leaves out whoever would come into the picture from inside, or before START, or too near, or through the middle of the lens."""
    k = len(q["t0"]); ok = np.ones(k, bool); seen = np.zeros(k, bool); lastx = np.full(k, 9.); lasty = np.full(k, 9.)
    for f in np.arange(FIRST - 6, LAST, 1.0):
        t = f / 60; x, y, d = picture(rel(q, t), t); m = .02 + .05 / np.maximum(d, .5); on = (x > -m) & (x < 1 + m) & (y > -m * 1.8) & (y < 1 + m * 1.8) & (t > q["on"]); new = on & ~seen
        inside = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y) * .6); ok &= ~(new & ((inside > .10) | (t < START))); ok &= ~(on & (d < 1.25)); ok &= ~(on & (d < 4.5) & (np.abs(x - .5) < .17) & (np.abs(y - .5) < .24)); seen |= on
    print(f"space wake {name}: {int((ok & seen).sum())} of {k}", flush=True) if __name__ != "__main__" else None; ok &= seen; return {a: v[ok] for a, v in q.items()}


PETALS = (list(range(18)), [6, 2, 5, 3, 6, 5, 6, 2, 6, 5, 5, 6, 6, 3, 5, 2.4, 1.6, 2.4])


def numbers():
    if "q" in _c: return _c["q"]
    r = np.random.default_rng(909); W = (29.20, 30.66, 1.2)
    _c["q"] = dict(petals=_sorted(_make(r, 7000, .55, 6.0, PETALS, lambda r, k: r.uniform(1.05, 2.1, k), W), "petals"), seeds=_sorted(_make(r, 1200, .45, 5.5, ([19], [1]), lambda r, k: r.uniform(1.0, 1.8, k), W), "seeds"), sparks=_sorted(_make(r, 18000, .45, 6.5, ([18], [1]), lambda r, k: r.uniform(.0020, .0062, k), (29.20, 30.70, 1.2)), "sparks")); return _c["q"]


# ------------------------------------------------------------------ in Blender
def group(fl, obs):
    g, n, i, geo, out = fl.geometry("space wake", ("t", "big"), ("E",)); at = n.attr; s = (i["t"] - at("t0")).max(0.0); x = at("x0") + at("u") * s + at("acc") * s * s * .5; a = at("swirl") * x.max(0.0) / (1 + x.max(0.0) * .06)
    v = n.node("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); n.link(at("off", "v"), v.inputs["Vector"]); n.link(at("way", "v"), v.inputs["Axis"]); n.link(a, v.inputs["Angle"]); S = type(x)
    p = S(n, v.outputs[0], "v") * (1 - (x / 40).clamp() * .22) + at("way", "v") * x - (i["E"] - at("e0", "v")) * at("lag"); far = 1 - n.ramp(p.len(), *FAR); size = at("size") * far * i["big"] * n.ramp(i["t"] - at("on"), 0.0, .001, how="LINEAR")          # nothing before its time, still behind us; it changes while the shutter is shut
    out(fl.picker(n, obs, fl.put(n, geo, p), at("kind"), fl.turned(n, at("axis", "v"), at("ph") + at("spin") * s + (s * 2.6 + at("ph")).sin() * .5), n.vec(size, size, size))); return g


def load(q):
    import bpy, look, parts
    import spkit as kit
    bl = parts.get("bloom"); fl = parts.get("bloom", "flight"); S = dict(bl=bl, h=bl.load("final" if q != "rough" else q, trees=(), sky=True, joy=False, mats=False, trails=False)); root = S["h"]["root"]; top = S["top"] = bpy.data.objects.new("space room petals", None); kit.put(top, root); top.location = P.EARTH
    S["air"] = None
    if look.RANGE is None or look.RANGE[0] < BELOW:          # the last stones and shining petals on the smoke of `air`, in the frames that room and we both show; until all this is shrunk to nothing, so that no picture depends on where its run begins
        S["air"] = parts.get("air").load(q)
        for o in S["air"]["collection"].all_objects:
            if o.parent is None: o.parent = top
        S["air"]["thin"].hide_render = True          # not its smoke: that fades by places in the room, and there nothing is left of it from 1742 on
    for o in S["h"]["obs"]:
        if o.parent is None: o.parent = top
    obs = [o for o in sorted(bpy.data.objects, key=lambda o: o.name) if o.name.startswith("bloom_bit_")]; assert len(obs) == 22, len(obs); c = S["coll"] = kit.coll("space wake", root); g = group(fl, obs); S["new"] = []
    for name, a in numbers().items():
        o = fl.cloud(f"space wake {name}", g, c, **a); i = o.data.attributes.new("id", "INT", "POINT"); i.data.foreach_set("value", np.arange(len(a["t0"]), dtype=np.int32)); S["new"].append(o)
    S["lamp"] = bpy.data.objects.get("bloom_gold"); S["lamp"].parent = None; S["lamp"].light_linking.receiver_collection = root; return S


def animate(S, f0, f1):
    import look, parts
    bl = S["bl"]; F = np.arange(f0 - 1, f1 + 2); t = F / 60; key = lambda o, n, v: bl.key(o, n, f0 - 1, v)
    for o in S["h"]["obs"]:
        key(o, "T", np.array([bl.growth(x) for x in t])); key(o, "t", t)
    bl.value("bloom_ray", "front", f0 - 1, np.full(len(t), 1.35)); bl.value("bloom_ray", "hole", f0 - 1, [bl.hole(x) for x in t]); bl.value("bloom_ray", "power", f0 - 1, np.full(len(t), 2.3)); bl.pollen(f0 - 1, np.full(len(t), 5.35), [bl.fine(x) for x in t]); bl.value("bloom_seed", "glow", f0 - 1, np.full(len(t), 1.05))
    if S["air"]: parts.get("air").animate(S["air"], f0, f1)
    import bpy
    u = bpy.data.objects.get("bloom_up")
    if u: look.keys(u.data, "energy", f0 - 1, [74 if f < 1786 else 0 for f in F])
    E = np.array([P.eye(x)["pos"] for x in t]); M = np.array([P.eye(x)["m"][:3, :3] for x in t])
    for o in S["new"]:
        look.keys(o, "location", f0 - 1, E); key(o, "t", t); key(o, "big", [1 - smooth(*END, x) for x in t]); key_vector(o, "E", f0 - 1, E)
    # the golden lamp of the room stays ahead of us and shines through them
    import mathutils
    l = S["lamp"]; l.rotation_mode = "QUATERNION"; Q = []
    for m in M:
        x = mathutils.Matrix(np.asarray(m).tolist()) @ mathutils.Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))); x = x.to_quaternion(); Q.append(x if not Q or Q[-1].dot(x) >= 0 else -x)
    look.keys(l, "location", f0 - 1, [e - m[:, 2] * 9.64 for e, m in zip(E, M)]); look.keys(l, "rotation_quaternion", f0 - 1, [q[:] for q in Q]); look.keys(l.data, "energy", f0 - 1, [(3420 - 1500 * smooth(29.3, 30.2, x)) * (x < END[1]) for x in t])


def key_vector(o, name, f0, values):
    import look
    m = o.modifiers["Bloom"]; k = next(i.identifier for i in m.node_group.interface.items_tree if getattr(i, "in_out", "") == "INPUT" and i.name == name); look.keys(o, f'modifiers["Bloom"].properties.inputs.{k}.value', f0, values)


if __name__ == "__main__":
    N = numbers(); print({k: len(v["t0"]) for k, v in N.items()})
    for f in range(1746, 1908, 6):
        t = f / 60; row = []
        for k, q in N.items():
            r = rel(q, t); x, y, d = picture(r, t); on = (x > 0) & (x < 1) & (y > 0) & (y < 1) & (t > q["on"]); r2 = rel(q, t + 1 / 60); x2, y2, _ = picture(r2, t + 1 / 60); v = np.hypot(x2 - x, (y2 - y) * 9 / 16)[on] * 60; row.append(f"{k} {int(on.sum()):4d} near {int((on & (d < 4)).sum()):3d} <15 {int((on & (d < 15)).sum()):4d} least {d[on].min() if on.any() else 0:4.1f} speed {np.median(v) if on.any() else 0:.2f}")
        print(f, f"{t:.2f}", " | ".join(row))
