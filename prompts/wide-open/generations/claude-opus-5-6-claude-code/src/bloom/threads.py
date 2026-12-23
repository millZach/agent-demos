"""Bright trails that join us all, 60 to 63.2 s: threads of light from heart to heart, hanging low between people, with sparks and tiny petals that run along them on every beat.
The ten hearts are inputs H0 to H9 of the node groups (keyed from people.chest in api.py), everything else is worked out from the time.
A trail = one bright core, a wide soft glow, four hair-thin strands that wind round it. Colour goes gold, rose, turquoise along it and wanders."""
import math
import numpy as np
import grow, nodes
from nodes import S, geometry
from shapes import Mesh, quads, unit

BEAT = 60 / 137.0; BAR = 4 * BEAT
M = 72                                           # points along a trail
# from, to, beat on which it sets out (137 = 60.0 s), how deep it hangs
TRAILS = [(5, 6, 137, .24), (5, 4, 137, .24), (6, 7, 138, .20), (7, 8, 138, .28), (4, 3, 138, .24), (8, 9, 139, .28), (3, 2, 139, .24), (2, 1, 139, .22), (3, 1, 140, .26), (9, 0, 140, .10), (1, 0, 140, .05), (7, 4, 139, .34), (3, 8, 140, .36), (6, 2, 141, .36)]


def ribbons():
    r = np.random.default_rng(51); out = Mesh(); u = np.linspace(0, 1, M)
    for p, q, beat, deep in TRAILS:
        c = dict(a=float(p), b=float(q), t0=beat * BEAT, ph=r.uniform(0, 6.28), high=-deep, hue=r.random(), swing=.10 if (p, q) == (1, 0) else 0.0, slim=.70 if q == 0 else 0.0)
        def one(kind, thick, wide=0.0, own=0.0, na=2):
            v = np.linspace(-1, 1, na); out.add(np.zeros((M * na, 3)) + r.random(3) * .001, quads(M, na), 0, u=np.repeat(u, na), side=np.tile(v, M), kind_=float(kind), thick=thick, wide=wide, own=own, air_skip=1.0, **c)
        one(0, .0210, na=7); one(1, .00095, na=3)
        for k in range(3): one(2, .00042 * r.uniform(.8, 1.3), r.uniform(.014, .040), k * math.pi * .667 + r.normal(0, .5), 2)
    return out


def _curve(n, i, hs):
    at = n.attr; t = i["t"]

    def heart(x):
        s = n.node("GeometryNodeIndexSwitch", data_type="VECTOR")
        while len(s.index_switch_items) < 10: s.index_switch_items.new()
        n.link(x, s.inputs[0])
        for k in range(10): n.link(i[hs[k]], s.inputs[k + 1])
        return S(n, s.outputs[0], "v")
    A, B = heart(at("a")), heart(at("b")); AB = B - A; X = AB.norm(); Y = X.cross((0, 0, 1)).norm(); Z = Y.cross(X); ph = at("ph"); bar = (t * (2 * math.pi / BAR) + ph * .3).sin()

    def place(u, turn, r):
        """Where the trail is at u; turn and r: winding round it."""
        hump = (u * (1 - u) * 4).max(0); lift = at("high") * hump * (1 + .16 * bar) + (u * 4.6 - t * 1.25 + ph * 2).sin() * .024 * hump; wave = (u * 3.6 - t * 1.7 + ph).sin() * .034 * hump + at("swing") * hump; q = r * hump.sqrt() * (1 + .18 * bar) * (1 - u * at("slim"))
        return A + AB * u + Y * (wave + turn.cos() * q) + Z * (lift + turn.sin() * q)
    return place


def group():
    hs = [f"H{k}" for k in range(10)]; g, n, i, geo, out = geometry("bloom threads", ("T", "t"), hs); t = i["t"]; at = n.attr; place = _curve(n, i, hs); s = t - at("t0")
    go = n.ramp(s, 0, 2 * BEAT); gone = n.ramp(t, 62.35 + at("hue") * .3, 63.2 + at("hue") * .15); u = at("u").min(go).max(gone); wind = lambda x: at("own") + x * 8.5 + t * 1.1
    p, q = place(u, wind(u), at("wide")), place(u + .008, wind(u + .008), at("wide")); see = p - n.wrap((0, .05, .835)); w = (q - p).norm().cross(see).norm(); th = at("thick") * see.len().max(.55).min(2.6) * n.ramp(s, 0, .12) * (1 - n.ramp(gone, .97, 1.0))
    x = n.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT"); n.link(geo, x.inputs["Geometry"]); x.inputs["Name"].default_value = "fade"; n.link(n.ramp(go * 1.16 - at("u"), 0, .16) * n.ramp(at("u") - gone, 0, .16), x.inputs["Value"])          # both running ends dissolve
    grow._end(n, S(n, x.outputs[0], "o"), p + w * at("side") * th, out); return g


def riders(obs):
    """Sparks and tiny petals: two swarms on every trail, one leaves the heart on every beat and needs two beats to the other. back: how far behind the front of its swarm."""
    import flight
    hs = [f"H{k}" for k in range(10)]; g, n, i, geo, out = geometry("bloom riders", ("T", "t"), hs); t = i["t"]; at = n.attr; place = _curve(n, i, hs); ph = at("own"); x = ((t / BEAT) * .5 + at("slot") * .5 - at("back")).fract()
    far = n.ramp(t - at("t0"), 0, 2 * BEAT); gone = n.ramp(t, 62.35 + at("hue") * .3, 63.2 + at("hue") * .15); show = n.ramp(x, 0, .10) * (1 - n.ramp(x, .90, 1.0)) * (1 - n.ramp(x, far - .03, far + .001)) * n.ramp(x, gone, gone + .06)
    p = place(x, ph + x * 11 + t * .8, at("wide")); size = at("size") * show; out(flight.picker(n, obs, flight.put(n, geo, p), at("kind"), flight.turned(n, at("axis", "v"), ph + t * at("spin")), n.vec(size, size, size))); return g


def build(M_, C, obs=None):
    import bpy, flight
    c = C("bloom_trails"); o = ribbons().obj("bloom_threads", [M_["silk"]], c, smooth=False); nodes.give(o, group())
    for k in ("visible_shadow", "visible_diffuse", "visible_glossy"): setattr(o, k, False)
    obs = obs or [x for x in bpy.data.objects if x.name.startswith("bloom_bit_")]; obs = sorted(obs, key=lambda x: x.name); r = np.random.default_rng(52); a = {k: [] for k in ("a", "b", "t0", "ph", "high", "hue", "swing", "slim", "slot", "back", "wide", "own", "size", "kind", "spin")}; rt = np.random.default_rng(51)
    me = o.data; pts = {k: np.zeros(len(me.vertices), np.float32) for k in ("a", "b", "t0", "ph", "high", "hue", "swing", "slim")}
    for k, x in pts.items(): me.attributes[k].data.foreach_get("value", x)
    first = [np.flatnonzero((pts["a"] == p) & (pts["b"] == q))[0] for p, q, *_ in TRAILS]
    for j in first:
        for slot in (0, 1):
            for m in range(30):
                petal = m >= 20; back = 0.0 if m == 0 else min(.30, r.exponential(.070)) + .006
                for k in pts: a[k].append(pts[k][j])
                a["slot"].append(slot); a["back"].append(back); a["wide"].append(0.0 if m == 0 else r.uniform(.012, .042) if petal else r.uniform(.002, .026)); a["own"].append(r.uniform(0, 6.28)); a["spin"].append(r.normal(0, 3)); a["kind"].append(int(r.choice([0, 6, 11, 5, 4, 2])) if petal else 18); a["size"].append(r.uniform(.30, .52) if petal else .0066 if m == 0 else r.uniform(.0016, .0042))
    k = len(a["a"]); flight.cloud("bloom_riders", riders(obs), c, axis=unit(r.normal(size=(k, 3))), **{q: np.array(x) for q, x in a.items()})
