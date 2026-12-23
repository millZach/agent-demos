"""Everything that flies: petals, leaves, pollen and seeds that drift up to the opening roof (20.6 to 28.6 s), the gold that comes down through it (27.5 on), and the burst of joy
(58.3 s on: petals, seeds like dandelion parachutes, blue scales, gold drops) that hangs, rains slowly, and lies on the floor in the end. Points with their whole flight in attributes; the node groups work out place and turn from the time."""
import math, os
import bpy
import numpy as np
import grow, nodes, plant
from nodes import S, geometry
from shapes import KINDS, Mesh, _petal, bezier, blade, orchid, quads, tube, unit

E0 = np.array([0, .05, .835])


# ---- the things themselves, each a small mesh at real size, lying in its xy plane, middle at the origin
def curl(M, V, f, sts, mat=0, tint=(0, 1, 1), size=.03):
    V = V.reshape(-1, 3); V = V - V.mean(0); M.add(V * size, f, mat, st_=sts, tint=np.asarray(tint, float))


def things(mats, hide):
    """-> list of (name, object); order = index used by the points"""
    r = np.random.default_rng(11); out = []

    def done(M, name, ms): o = M.obj(f"bloom_bit_{len(out):02d}_{name}", ms, hide); out.append(o)
    for k in (0, 1, 2, 3, 4, 5, 0, 1, 4, 5, 2, 0):                                   # 0 to 11 petals, curled in different ways
        M = Mesh(); L, W, form = KINDS[k]["pet"]; W *= r.uniform(.85, 1.05); P, f, u, v = _petal(0, L, W, form, np.array([62, 84, 106]) + r.normal(0, 16, 3), (30, 50, 60), (r.uniform(.2, 1.6), r.uniform(-.6, 1.4)), .06, r, 13, 9, ph=r.uniform(0, 6), twist=r.normal(0, .5)); V = P[2].reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, 1]
        V = P[2].reshape(-1, 3); a = unit(V.reshape(13, 9, 3)[-2, 4] - V.reshape(13, 9, 3)[0, 4]); c = np.cross([0, 1, 0], a); V = np.stack([V @ a, V[:, 1], V @ c], 1); curl(M, V, f, np.stack([(k + .5 + .47 * v) / 6, (.02 + .96 * u) / 4, 0 * u], 1), 0, (r.normal(0, .012), r.uniform(.95, 1.15), r.uniform(.95, 1.15) * (.66 if k == 1 else 1)), r.uniform(.030, .046) * (.8 if k == 1 else 1)); done(M, "petal", [mats["petal"]])
    for k in range(3):                                                               # 12 to 14 leaves
        M = Mesh(); L = .085; G, f, uv = blade(11, 5, L, L * .42, 1 if k == 1 else 0, r); x = G["s"]; V = np.stack([x, G["side"], G["off"] + (x / L) ** 2 * L * r.uniform(-.3, .3)], 1); curl(M, V, f, uv, 0, (0, 1, 1.1), 1.0); done(M, "leaf", [mats["leaf"]])
    for k in (0, 1, 4):                                                              # 15 to 17 whole flowers
        M = Mesh(); P, f, uv, _ = orchid(k, r, .8); curl(M, P[2], f, uv, 0, (0, 1.05, .70 if k == 1 else 1.05), .040); done(M, "flower", [mats["petal"]])
    M = Mesh(); u = np.linspace(0, np.pi, 6); a = np.linspace(0, 2 * np.pi, 8, endpoint=False); V = np.stack([np.sin(u)[:, None] * np.cos(a), np.sin(u)[:, None] * np.sin(a), np.cos(u)[:, None] * np.ones(8)], -1); M.add(V, quads(6, 8, True)); done(M, "pollen", [mats["pollen"]])      # 18: radius 1
    M = Mesh()                                                                       # 19 the seed: a grain on a stem under a wheel of fine hairs, 3 cm across
    P = bezier(np.array([0, 0, -.016]), np.array([.001, 0, -.010]), np.array([-.001, 0, -.004]), np.zeros(3), 5); V, f, *_ = tube(P, np.full(5, .00016), 4); M.add(V, f, 0, tip=.35); P = np.array([[0, 0, -.022], [0, 0, -.0205], [0, 0, -.0185], [0, 0, -.0165], [0, 0, -.0158]]); V, f, *_ = tube(P, np.array([.0001, .0007, .0010, .0006, .0002]), 6); M.add(V, f, 0, tip=0)
    for i in range(34):
        a = i * 2.39996; e = .15 + .85 * ((i + .5) / 34) ** .5; d = unit([math.cos(a) * e, math.sin(a) * e, .55 - .45 * e + r.normal(0, .06)]); l = .0155 * r.uniform(.88, 1.08); P = np.stack([d * l * x + np.array([0, 0, -.002]) * x * x for x in (0, .4, .75, 1)]); w = unit(np.cross(d, r.normal(size=3))) * .00009; M.add(np.stack([P - w, P + w], 1), quads(4, 2), 0, tip=np.repeat([.5, .8, 1, 1], 2))
        for x in (.55, .75, .93):
            q = d * l * x; g = unit(np.cross(d, r.normal(size=3)) + d * .5) * l * .22; M.add(np.stack([[q - w * .7, q + w * .7], [q + g - w * .3, q + g + w * .3]]), quads(2, 2), 0, tip=1.0)
    done(M, "seed", [mats["seed"]])
    M = Mesh(); x, y = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 6), indexing="ij"); w = np.sin(np.pi * np.clip(y * .84 + .09, 0, 1)) ** .5; V = np.stack([x * w * .34, y - .5 + (y > .95) * .06 * np.cos(x * 9), .10 * x * x + .06 * np.sin(y * 3)], -1); M.add(V, quads(7, 6), 0, st_=np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], 1)); done(M, "scale", [mats["scale"]])      # 20: length 1
    M = Mesh(); u = np.linspace(0, np.pi, 12); a = np.linspace(0, 2 * np.pi, 14, endpoint=False); rr = np.sin(u) * (1 - .22 * np.cos(u)); V = np.stack([rr[:, None] * np.cos(a), rr[:, None] * np.sin(a), (np.cos(u) * 1.12)[:, None] * np.ones(14)], -1); M.add(V, quads(12, 14, True)); done(M, "drop", [mats["gold"]])                     # 21: radius 1
    return out


def picker(n, obs, geo, index, rot, scale):
    """Instances obs[index] on points."""
    j = n.node("GeometryNodeGeometryToInstance")
    for o in reversed(obs): i = n.node("GeometryNodeObjectInfo"); i.inputs["Object"].default_value = o; n.t.links.new(i.outputs["Geometry"], j.inputs[0])
    x = n.node("GeometryNodeInstanceOnPoints"); n.link(geo, x.inputs["Points"]); n.link(S(n, j.outputs[0], "o"), x.inputs["Instance"]); x.inputs["Pick Instance"].default_value = True; n.link(index, x.inputs["Instance Index"]); n.link(rot, x.inputs["Rotation"]); n.link(scale, x.inputs["Scale"]); return S(n, x.outputs[0], "o")


def turned(n, axis, angle, flat=None, ground=None):
    """Tumbling about an axis; ground (0 to 1) lays the thing flat, turned by `flat`."""
    a = n.node("FunctionNodeAxisAngleToRotation"); n.link(axis, a.inputs["Axis"]); n.link(angle, a.inputs["Angle"]); q = S(n, a.outputs[0], "o")
    if flat is None: return q
    e = n.node("FunctionNodeEulerToRotation"); n.link(n.vec((flat * 7.3).sin() * .16, (flat * 5.1).sin() * .16, flat), e.inputs[0]); m = n.node("ShaderNodeMix", data_type="ROTATION"); n.link(ground, m.inputs["Factor"]); rs = [i for i in m.inputs if i.type == "ROTATION"]; n.link(q, rs[0]); n.link(S(n, e.outputs[0], "o"), rs[1]); return S(n, [o for o in m.outputs if o.type == "ROTATION"][0], "o")


def put(n, geo, pos):
    x = n.node("GeometryNodeSetPosition"); n.link(geo, x.inputs["Geometry"]); n.link(pos, x.inputs["Position"]); return S(n, x.outputs[0], "o")


def aside(n, t, z, r, wide=.30):
    """Whoever is close to our height makes way while we shoot up (eyes.LIFT), so that nothing flashes across the lens: r is at least `wide` where our eyes are."""
    import eyes
    up = (t - eyes.LIFT[0]).max(0.0); mine = .85 + up * up * up * eyes.LIFT[1]; c = (1 - n.ramp((z - mine).abs(), .15, 2.4)) * n.ramp(t, 27.9, 28.6) * wide; return (r * r + c * c).sqrt()


def rise(obs):
    """Up past us and out through the roof. a0 r0 z0: start; t0; v speed; swirl; turns; size; kind; ph"""
    g, n, i, geo, out = geometry("bloom rise", ("T", "t")); at = n.attr; t = i["t"]; s = (t - at("t0")).max(0.0); v = at("v"); ph = at("ph")
    z = at("z0") + v * s + s * s * v * .16 + (s * 2.1 + ph).sin() * .05; k = n.ramp(z, .6, 8.6); r = at("r0") * (1 - k * .80) + (s * 1.7 + ph * 2).sin() * .05 * (1 - k * .5); a = at("a0") + at("swirl") * s * (.35 + k * 1.6) + (s * 1.1 + ph).sin() * .06
    r = aside(n, t, z, r * (1 + k * n.ramp(t, 28.6, 29.4) * .35))                       # the column widens a little with the opening; more, and the golden heart in the sky dissolves
    size = at("size") * n.ramp(s, 0, .5) * (1 - n.ramp(z, 10.6, 14.6)); p = n.vec(a.cos() * r, a.sin() * r, z); rot = turned(n, at("axis", "v"), ph + at("spin") * s + (s * 2.6 + ph).sin() * .5); out(picker(n, obs, put(n, geo, p), at("kind"), rot, n.vec(size, size, size))); return g


def fall(obs):
    """Down through the opening, then slower and slower round us. For the gold from 27.45 s on."""
    g, n, i, geo, out = geometry("bloom fall", ("T", "t")); at = n.attr; t = i["t"]; s = (t - at("t0")).max(0.0); v, ph = at("v"), at("ph")
    z = (at("z0") - v * (1 - (s * -.9).exp()) / .9); k = n.ramp(z, 9.0, 2.2); r = at("r0") * (1 + k * 1.3); a = at("a0") + at("swirl") * s * 1.4; r = aside(n, t, z, r); w = (s * 3 + ph).sin() * .05; p = n.vec(a.cos() * r + w, a.sin() * r + (s * 2.3 + ph * 3).sin() * .05, z); size = at("size") * n.ramp(s, 0, .22)
    out(picker(n, obs, put(n, geo, p), at("kind"), turned(n, at("axis", "v"), ph + at("spin") * s), n.vec(size, size, size))); return g


def burst(obs):
    """Out through our eyes. dir: way it flies; far: how far it gets; drag; t0; then it hangs, sways and sinks, faster from 63 s; low: height at which it lies. late: seeds shrink to dust"""
    g, n, i, geo, out = geometry("bloom burst", ("T", "t")); at = n.attr; t = i["t"]; s = (t - at("t0")).max(0.0); d, far, ph, sink = at("dir", "v"), at("far"), at("ph"), at("sink")
    f = 1 - (s * at("drag") * -1).exp(); hang = n.ramp(s, .5, 2.2); set_ = (t - 62.7 - (ph.sin() * .5 + .5) * 1.1).max(0.0); drop = sink * hang * (s - .5).max(0.0) * .33 + sink * (set_ * set_ / (set_ + .8)) * 2.1
    free = at("from", "v") + d * (at("near") + far * f); sway = n.vec((t * at("hz") + ph).sin() * .085 + (t * .7 + ph * 2).sin() * .05, (t * at("hz") * .83 + ph * 1.7).cos() * .085, (t * at("hz") * 2 + ph).sin() * .022) * hang
    x, y, z = (free + sway).xyz; z = z - drop; low = at("low"); above = (z - low).max(0.0); lie = 1 - n.ramp(above, .0, .22); x0, y0, _ = free.xyz; x, y = x + (x0 + ph.sin() * .06 - x) * lie, y + (y0 + ph.cos() * .06 - y) * lie
    here = n.vmath("DISTANCE", n.vec(x, y, low + above), tuple(E0), out=1, kind="f"); size = at("size") * n.ramp(s, 0, .16) * n.ramp(here, .28, 1.0, .10, 1.0) * (1 - at("late") * n.ramp(t, 63.0, 66.0) * .86); spin = ph + at("spin") * (s - (s - 1.2).max(0.0) * .55) + (t * at("hz") * 1.3 + ph).sin() * .7
    out(picker(n, obs, put(n, geo, n.vec(x, y, low + above)), at("kind"), turned(n, at("axis", "v"), spin, ph * 4, lie), n.vec(size, size, size))); return g


# ---- the faces stay free
_seen = {}


def heads(t):
    """Middle of every head at film time t, from the real head bones, dancing and all: (9, 3). Seats 2 to 9 from people/cast.py, then the stranger from face/manbody.py. Whoever cannot be asked stands still where lead/heads.py has them."""
    t = round(float(t), 3)
    if t in _seen: return _seen[t]
    import parts
    still = dict(zip((5, 4, 3, 2, 6, 7, 8, 9), ((0, 3.55, 1.49), (1.10, 3.30, 1.59), (1.86, 2.50, 1.59), (2.02, 1.42, 1.59), (-.98, 3.30, 1.59), (-1.48, 2.92, 1.59), (-1.90, 1.55, 1.59), (-1.30, .20, 1.59)))); out = []
    for k in range(2, 10):
        try: c = parts.get("people").cast; p = c.person(k); W = c.world(k, t)[c.IX["head"]]; out.append(W[:3, :3] @ np.array([0, .02, p.H - .118 * p.hs]) + W[:3, 3])
        except Exception as e: out.append(np.array(still[k])); print("bloom: head of seat", k, "stands still:", type(e).__name__, e) if t < 58.5 else None
    try: M = parts.get("face", "manbody").frame(t, "head"); out.append(M[:3, :3] @ np.array([0, -.05, -.015]) + M[:3, 3])
    except Exception as e: q = min(1, max(0, (t - 63.05) / 1.2)); q = q ** 3 * (q * (q * 6 - 15) + 10); out.append(np.array((.80 + .257 * q, 1.42 - 1.018 * q, 1.66 - .87 * q))); print("bloom: the stranger's head from the list:", type(e).__name__, e) if t < 58.5 else None
    _seen[t] = np.array(out, float); return _seen[t]


def hides(a, reach, t0=58.45, t1=64.4, face=.125):
    """Which points of a burst come between our eyes and a head? The same flight as the node group burst(), in numpy. reach: how far a piece of each kind goes from its middle, size 1."""
    import eyes
    ss = lambda x, p, q: (lambda y: y * y * (3 - 2 * y))(np.clip((x - p) / (q - p), 0, 1)); bad = np.zeros(len(a["t0"]), bool); ph, hz = a["ph"], a["hz"]; own = np.asarray(reach)[a["kind"]] * a["size"]
    for t in np.arange(t0, t1, .05):
        s = np.maximum(t - a["t0"], 0); hang = ss(s, .5, 2.2); set_ = np.maximum(t - 62.7 - (np.sin(ph) * .5 + .5) * 1.1, 0); drop = a["sink"] * hang * np.maximum(s - .5, 0) * .33 + a["sink"] * (set_ * set_ / (set_ + .8)) * 2.1
        P = a["from"] + a["dir"] * (a["near"] + a["far"] * (1 - np.exp(-s * a["drag"])))[:, None] + np.stack([np.sin(t * hz + ph) * .085 + np.sin(t * .7 + ph * 2) * .05, np.cos(t * hz * .83 + ph * 1.7) * .085, np.sin(t * hz * 2 + ph) * .022 - drop], 1) * np.stack([hang, hang, 1 + 0 * hang], 1)
        E = np.array([eyes.eye(t)["m"][i][3] for i in range(3)], float); v = P - E; d = np.linalg.norm(v, axis=1)
        for H in heads(t):
            w = H - E; D = np.linalg.norm(w); bad |= (s > .02) & (d < D + .1) & (np.arccos(np.clip(v @ w / (d * D), -1, 1)) < math.atan2(face, D) + own / np.maximum(d, .15))
    return bad


# ---- where each one starts
def cloud(name, group, coll, **a):
    k = len(a["t0"]); me = bpy.data.meshes.new(name); me.vertices.add(k); me.vertices.foreach_set("co", np.zeros(k * 3, np.float32))
    for q, x in a.items():
        x = np.broadcast_to(np.asarray(x, np.float32), (k, 3) if np.ndim(x) == 2 else (k,)); at = me.attributes.new(q, "FLOAT_VECTOR" if x.ndim == 2 else "INT" if q == "kind" else "FLOAT", "POINT"); at.data.foreach_set("vector" if x.ndim == 2 else "value", np.ascontiguousarray(x if q != "kind" else x.astype(np.int32)).ravel())
    o = bpy.data.objects.new(name, me); coll.objects.link(o); nodes.give(o, group); return o


def common(r, k): return dict(ph=r.uniform(0, 6.283, k), axis=unit(r.normal(size=(k, 3))))


def lift(t):
    """How far we have risen at time t."""
    import eyes
    return eyes.LIFT[1] * np.maximum(np.asarray(t) - eyes.LIFT[0], 0) ** 3


def through(t0, r0, z0, v, fill=.86):
    """Start radius of what falls, so small that it comes through the part of the roof that is open when it gets there. The roof is a cone, 9.2 m high in the middle, 1.2 m lower for every metre outwards."""
    import eyes
    s = np.linspace(0, 2.2, 221)[:, None]; z = z0 - v * (1 - np.exp(-.9 * s)) / .9; k = np.clip((9.0 - z) / 6.8, 0, 1); k = k * k * (3 - 2 * k); R = r0 * (1 + k * 1.3); i = np.where(z < 9.2 - 1.2 * R, 1, 0).argmax(0); t = t0 + s[i, 0]
    q = np.arange(27.4, 29.6, .01); a = np.tan(np.radians(np.minimum(np.exp(np.interp(q, eyes.HOLE_T, np.log(eyes.HOLE_A))), 80))); rim = np.maximum.accumulate(a * np.maximum(9.2 - .85 - lift(q), .3) / (1 + 1.2 * a))          # it only ever grows
    return np.minimum(r0, fill * np.interp(t, q, rim) * r0 / np.maximum(R[i, np.arange(len(t0))], .05))


def make_rise(obs, coll):
    r = np.random.default_rng(21); g = rise(obs); k = 1250; t0 = 28.9 - 9.1 * r.random(k) ** 1.45; near = r.random(k) < .22; r0 = np.where(near, r.uniform(.16, .55, k), .5 + 2.6 * r.random(k) ** .75); kind = r.choice(18, k, p=(lambda q: q / q.sum())(np.array([6, 2, 5, 3, 6, 5, 6, 2, 6, 5, 5, 6, 6, 3, 5, 1.6, 1.0, 1.6])))
    kind = np.where(near & np.isin(kind, (1, 7, 16)), 0, kind)                                                                                              # no white discs close to our eyes
    cloud("bloom_rise_petals", g, coll, t0=t0, a0=r.uniform(0, 6.283, k), r0=r0, z0=np.where(near, r.uniform(-.1, .5, k), r.uniform(.0, 2.4, k)) + lift(t0 + .5) * .65, v=r.uniform(.75, 1.75, k), swirl=r.uniform(.15, .60, k), spin=r.normal(0, 2.6, k), size=r.uniform(.8, 1.35, k) * np.where(near, .70, 1), kind=kind, **common(r, k))
    k = 480; t0 = 28.9 - 8.1 * r.random(k) ** 1.3; cloud("bloom_rise_seeds", g, coll, t0=t0, a0=r.uniform(0, 6.283, k), r0=.2 + 2.2 * r.random(k) ** .8, z0=r.uniform(.0, 2.0, k) + lift(t0 + .5) * .65, v=r.uniform(.6, 1.3, k), swirl=r.uniform(.15, .55, k), spin=r.normal(0, .7, k), size=r.uniform(.8, 1.4, k), kind=np.full(k, 19), ph=r.uniform(0, 6.283, k), axis=unit(r.normal(size=(k, 3)) * [.4, .4, 1.5]))
    k = 4300; t0 = 28.9 - 8.2 * r.random(k) ** 1.3; cloud("bloom_rise_pollen", g, coll, t0=t0, a0=r.uniform(0, 6.283, k), r0=.34 + 2.4 * r.random(k) ** .7, z0=r.uniform(.9, 4.0, k) + lift(t0 + .5) * .65, v=r.uniform(.45, 1.5, k), swirl=r.uniform(.1, .7, k), spin=0, size=r.uniform(.0009, .0024, k), kind=np.full(k, 18), **common(r, k))


def make_fall(obs, coll):
    r = np.random.default_rng(22); g = fall(obs)
    def one(name, k, t0, wide, high, v, **a):
        z0 = r.uniform(9.5, high, k) + np.minimum(lift(t0 + .3) * .5, 1.5); r0 = through(t0, .30 + wide * r.random(k) ** .7, z0, v); cloud(name, g, coll, t0=t0, a0=r.uniform(0, 6.283, k), r0=r0, z0=z0, v=v, **a, **common(r, k))
    k = 6600; one("bloom_fall_pollen", k, 27.42 + 1.55 * r.random(k) ** .8, 1.5, 13, r.uniform(5, 12, k), swirl=r.uniform(-.1, .9, k), spin=0, size=r.uniform(.0018, .0048, k), kind=np.full(k, 18))
    k = 560; one("bloom_fall_petals", k, 27.5 + 1.45 * r.random(k), 1.5, 12, r.uniform(3.5, 8.5, k), swirl=r.uniform(.1, .9, k), spin=r.normal(0, 3.5, k), size=r.uniform(.8, 1.4, k), kind=r.choice([2, 5, 1, 9, 10, 0], k))


def make_burst(obs, coll):
    r = np.random.default_rng(23); g = burst(obs)
    reach = []
    for o in obs: q = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", q); reach.append(float(np.linalg.norm(q.reshape(-1, 3), axis=1).max()))
    print("  reach of the pieces, mm:", [round(x * 1000) for x in reach], flush=True)

    WP = np.array([1.5, .45, 1.3, .8, 1.4, 1.2, 1.5, .45, 1.4, 1.2, 1.2, 1.4, .9, .5, .9]); WP = WP / WP.sum()

    def one(name, k, kind, t1, size, far, sink, late=0.0, spin=3.0, low=.004, stay=1.0, drag=(1.7, 3.0), free=True):
        want, k = k, int(k * 1.6) if free else k
        t0 = 58.28 + t1 * r.random(k) ** 1.5; yaw = r.normal(0, 1, k) * 1.0; yaw = np.where(np.abs(yaw) > 2.6, r.uniform(-1, 1, k), yaw); pit = r.uniform(-.55, 1.0, k) ** 1; d = np.stack([np.sin(yaw) * np.cos(pit), np.cos(yaw) * np.cos(pit), np.sin(pit)], 1)
        f = r.uniform(*far, k) * r.random(k) ** .35; near = r.uniform(.34, .60, k); end = E0 + d * (near + f)[:, None]; hit = end[:, 2] < low + .15; f = np.where(hit, np.maximum((E0[2] - low - .15) / np.maximum(-d[:, 2], 1e-3) - near, .2), f); end = E0 + d * (near + f)[:, None]; seat = np.vstack([plant.SEATS, [[0, .34]]])                       # keep the places where people are free: push the end away from the seats
        for _ in range(3):
            v = end[:, None, :2] - seat[None]; m = np.linalg.norm(v, axis=2); j = m.argmin(1); q = m[np.arange(k), j]; push = np.where(q < .46, .46 - q, 0); end[:, :2] += unit(v[np.arange(k), j]) * push[:, None]
        w = end - E0; ln = np.linalg.norm(w, axis=1); d = w / ln[:, None]; sidew = unit(np.cross(d, r.normal(size=(k, 3)))) * r.uniform(.0, .22, k)[:, None]
        a = dict(t0=t0, dir=d, near=near, far=ln - near, drag=r.uniform(*drag, k), sink=r.uniform(*sink, k), hz=r.uniform(.9, 2.1, k), spin=r.normal(0, spin, k), size=r.uniform(*size, k), kind=np.asarray(r.choice(kind, k, p=WP if len(kind) == 15 else None)), low=low + r.uniform(0, .006, k), **{"from": E0 + sidew}, **common(r, k))
        if free: bad = hides(a, reach); ok = np.flatnonzero(~bad)[:want]; a = {q: x[ok] for q, x in a.items()}; print(f"  {name}: {bad.mean():.0%} would cross a face, {len(ok)} stay", flush=True)
        cloud(name, g, coll, late=late, **a)
    one("bloom_burst_petals", 5200, list(range(15)), 2.5, (.75, 1.35), (1.0, 5.4), (.14, .34)); one("bloom_burst_flowers", 260, [15, 16, 17], 2.2, (.9, 1.4), (1.6, 4.8), (.2, .4), low=.018); one("bloom_burst_seeds", 1900, [19], 2.6, (.7, 1.5), (.7, 4.6), (.05, .14), late=1.0, spin=.8)
    one("bloom_burst_scales", 6500, [20], 2.4, (.004, .011), (.5, 4.2), (.10, .30), late=.55, spin=7.0); one("bloom_burst_gold", 1100, [21], 1.7, (.0016, .0058), (.8, 5.0), (.45, .9), late=.7, spin=1.0, drag=(1.2, 2.0))


# ---- soft gold rays that come down through the opening: long curved sheets round our line of sight, seen from inside
def rays(mat, coll):
    """Straight thin shafts from the opening down past us, seen from inside: each a narrow strip that looks at our line of sight."""
    r = np.random.default_rng(31); M = Mesh(); n = 170
    for i in range(n):
        a = i * 2.39996 + r.normal(0, .25); broad = i % 5 == 0; w = r.uniform(.05, .13) if broad else r.uniform(.006, .026); rt = r.uniform(.55, 1.9); rb = rt * r.uniform(1.0, 1.7); nz, na = 12, 5; u, v = np.meshgrid(np.linspace(0, 1, nz), np.linspace(-1, 1, na), indexing="ij"); rad = rt + (rb - rt) * u; h = 9.2 - 7.4 * u; an = a + v * w
        M.add(np.stack([rad * np.cos(an), rad * np.sin(an), h], -1), quads(nz, na), 0, st_=np.stack([v.ravel(), u.ravel(), np.full(u.size, r.random() * 40)], 1), amp=r.uniform(.18, .42) if broad else r.uniform(.25, 1.0) ** 1.5, air_skip=1.0)
    o = M.obj("bloom_rays", [mat], coll)
    for k in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"): setattr(o, k, False)
    return o


def lamp(coll):
    d = bpy.data.lights.new("bloom_gold", "AREA"); d.shape = "DISK"; d.size = 2.6; d.color = (1.0, .74, .36); d.energy = 0; o = bpy.data.objects.new("bloom_gold", d); o.location = (0, 0, 10.5); coll.objects.link(o); o.visible_camera = False; return o


def joy_lamps(coll):
    """The gold we bring back with us: a big soft light round our head that shines into the room, and one high up in front so that petals glow through."""
    for name, size, loc, look_at, col in (("bloom_joy_near", 1.5, (0, -.75, 1.55), (0, 3.0, .9), (1.0, .80, .52)), ("bloom_joy_far", 3.0, (.6, 5.6, 4.4), (0, 1.2, 1.0), (1.0, .72, .38))):
        d = bpy.data.lights.new(name, "AREA"); d.shape = "DISK"; d.size = size; d.color = col; d.energy = 0; o = bpy.data.objects.new(name, d); o.location = loc; import mathutils; o.rotation_euler = (mathutils.Vector(look_at) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); coll.objects.link(o); o.visible_camera = False


def tree_lamps(coll):
    """Two soft warm lights that only the plants feel (light linking, set in api.load): one behind the front posts, so that leaves and petals glow through, one from our side."""
    import mathutils
    for name, size, loc, look_at, col in (("bloom_tree_back", 2.6, (-1.2, 6.4, 1.7), (-.6, 2.6, 2.6), (1.0, .60, .26)), ("bloom_tree_front", 2.2, (.4, -1.0, 2.3), (-.2, 4.0, 2.2), (1.0, .82, .58)), ("bloom_up", 1.6, (0, -.25, .25), (0, -.2, 5.0), (1.0, .76, .46))):
        d = bpy.data.lights.new(name, "AREA"); d.shape = "DISK"; d.size = size; d.color = col; d.energy = 0; o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = (mathutils.Vector(look_at) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); coll.objects.link(o); o.visible_camera = False


def build(M, C):
    """C: function that makes a collection."""
    hide = C("bloom_bits"); tree_lamps(C("bloom_light")); obs = things(M, hide)
    for o in obs: o.location = (0, 0, -60)
    a = C("bloom_sky"); make_rise(obs, a); make_fall(obs, a); rays(M["ray"], a); lamp(a); b = C("bloom_joy"); make_burst(obs, b); joy_lamps(b)
