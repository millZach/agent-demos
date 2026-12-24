"""How her body moves: she floats, breathes, starts back when the bubble comes free, laughs, and her hand with the wire sinks. Everything is a function of film time.

FOR THE FACE BUILDER
    head(t)     4x4 numpy array, room metres: where the head at rest has gone at time t. A point x of the head at rest (as in assets/girl.blend) stands at head(t) @ x.
    back(t)     its inverse. A point of the room (the bubble) seen from the resting head: back(t) @ p. Use it for her gaze.
    body(st) hangs every object of the head on the empty "girl_head", which carries head(t). So keep working in the space of the resting head (shape keys, eyeball turns, own handlers): both movements add up.
    Everything in the collection "girl" that is not named in BODY below counts as head, also objects you make new. girl_skin and girl_down get one modifier of mine, "neck", at the end of their list.

How it is made (all of it small movements, millimetres and a few degrees):
    torso(t), head(t), fore(t), hand(t), right(t)    rigid movements of chest, head, left forearm, left hand with the wire, right hand
    girl_knit_*, girl_darn, girl_fuzz    follow a soft mixture of them (weights by place, sleeves told apart from the body by their loops of yarn), written once a picture
    the wire stands perfectly still until 22.5 s (WHEN["bubble_free"])"""
import math, os, sys, time
import numpy as np
ROOT = os.environ.get("PLANCK", ".")
sys.path[:0] = [p for p in (f"{ROOT}/src", f"{ROOT}/girl") if p not in sys.path]
import dims
from events import WHEN
FREE, GRIN = WHEN["bubble_free"], WHEN["grin"]; LAUGH = (GRIN + .40, GRIN + .71)                     # the two shakes
BODY = ("girl_knit", "girl_darn", "girl_fuzz", "girl_hand", "girl_wire", "girl_soap")
JOINT, PELVIS = np.array(dims.NECK_A) + (0, .010, 0), np.array([-.022, .225, -.52])                      # where the head turns on the neck; what the chest sways about
ARMS = dict(L=[[.049, .0965, -.1388], [.1017, .0204, -.3217], [.138, .212, -.196]], R=[[-.235, .055, -.275], [-.3276, .2156, -.3625], [-.162, .214, -.200]])         # wrist, elbow, shoulder, as girl/grip.py has solved them
f_ = f"{ROOT}/out/girl/arms.npz"
if os.path.exists(f_): ARMS = {k: v.tolist() for k, v in np.load(f_).items()}
ARMS = {k: np.array(v) for k, v in ARMS.items()}


# ------------------------------------------------------------------ rhythms
def S(t, a, b):
    """from 0 to 1 without any jerk"""
    u = min(max((t - a) / (b - a), 0.), 1.); return u * u * u * (u * (6 * u - 15) + 10)


def drift(seed, period, n=4):
    """a slow wandering round 0, usual size 1"""
    g = np.random.default_rng(seed); f = np.exp(np.linspace(-.36, .36, n)) / period * g.uniform(.95, 1.05, n); a = g.uniform(.7, 1., n) * (f * period) ** -.8; a /= math.sqrt((a ** 2).sum() / 2); p = g.uniform(0, 2 * math.pi, n); return lambda t: float((a * np.sin(2 * math.pi * f * t + p)).sum())


def shake(t, late=0., k=(1., .72), w=.088):
    """the two bursts of a laugh: up quickly, back a little slower"""
    r = 0.
    for q, a in zip(LAUGH, k):
        u = (t - q - late) / w
        if u > 0: r += a * u * u * math.exp(2 - 2 * u)
    return r


D_ = {k: drift(s, p) for k, s, p in (("x", 11, 6.1), ("y", 12, 6.9), ("z", 13, 5.4), ("rx", 14, 6.4), ("ry", 15, 5.7), ("rz", 16, 7.1), ("hx", 21, 5.2), ("hy", 22, 4.7), ("hz", 23, 5.9), ("ax", 31, 5.5), ("ay", 32, 6.3), ("az", 33, 4.9), ("bx", 41, 5.1), ("by", 42, 6.2), ("bz", 43, 4.6), ("bu", 44, 5.8), ("bv", 45, 6.6), ("b", 51, 3.9), ("tr", 61, .42))}
loose = lambda t: .10 + .90 * S(t, FREE - .15, FREE + 3.0)                                           # how freely she floats: while the film hangs on the wire she holds still


def breath(t):
    """how full her lungs are: 1 = a normal breath in. She blows until the bubble is free, forgets to breathe, laughs, then draws breath"""
    b = 1. - 1.35 * S(t, 18.6, FREE + .12) + .012 * D_["tr"](t) * (1 - S(t, FREE - .3, FREE)); b += .22 * S(t, FREE + .10, FREE + .55); b -= .30 * S(t, LAUGH[0], LAUGH[0] + .22) + .26 * S(t, LAUGH[1], LAUGH[1] + .24); b += 1.45 * S(t, LAUGH[1] + .30, LAUGH[1] + 1.75)
    return b - S(t, LAUGH[1] + 1.9, LAUGH[1] + 3.9) * 1.05 + S(t, LAUGH[1] + 4.1, LAUGH[1] + 5.6) * .95 - S(t, LAUGH[1] + 5.8, LAUGH[1] + 7.8) * .95


def rot(rx, ry, rz):
    """degrees about x (positive: face down), y (positive: crown to our right), z"""
    a, b, c = (math.radians(q) for q in (rx, ry, rz)); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X


def about(R, c, move=(0, 0, 0)):
    """turn by R about the point c, then move (metres)"""
    m = np.eye(4); m[:3, :3] = R; m[:3, 3] = np.asarray(c) - R @ np.asarray(c) + np.asarray(move); return m


def torso(t):
    k = loose(t); q = shake(t); return about(rot(.34 * k * D_["rx"](t) - .22 * q, .40 * k * D_["ry"](t), .45 * k * D_["rz"](t)), PELVIS, np.array([1.5 * k * D_["x"](t), 1.2 * k * D_["y"](t), 1.4 * k * D_["z"](t) + .5 * q]) * 1e-3)


def head(t):
    """where the head at rest has gone: rides on the chest's neck, turns on its own joint"""
    k = loose(t); q = shake(t, .035); back_ = S(t, FREE + .03, FREE + .80); up = S(t, GRIN + .22, GRIN + .60) - .72 * S(t, LAUGH[1] + .22, LAUGH[1] + 1.25); tilt = S(t, GRIN - .10, GRIN + .75)
    T = torso(t); J = (T @ np.r_[JOINT, 1])[:3] - JOINT; m = J + np.array([.2 * tilt, 2.4 * back_ - .8 * up - .3 * q, 1.0 * back_ + .9 * up + .4 * breath(t) * k - .9 * q]) * 1e-3
    return about(rot(.55 * k * D_["hx"](t) - .95 * back_ - 2.3 * up + 1.55 * q, .60 * k * D_["hy"](t) + 1.3 * tilt, .55 * k * D_["hz"](t) - .7 * tilt) @ T[:3, :3], JOINT, m)


back = lambda t: np.linalg.inv(head(t))


# ---- the left arm. Her hand goes SINK (metres, at the wrist) and turns TURN (degrees): down, a little outwards, and it turns partly with the forearm, so that the wrist bends by 19 degrees and not by 27 (body_turn.py). The bones follow and keep their lengths
W_, E_, S_ = ARMS["L"]; SINK, TURN = np.array([.0080, .0050, -.0420]), np.array([-2.0, -4.0, -3.0]); sink = lambda t: S(t, FREE + .50, FREE + 2.50)          # from 23.0 to 25.0 s: the grin begins inside the ring, from 24.2 s on nothing is in front of her mouth


def hand(t):
    """her left hand with the wire. Perfectly still until the bubble is free"""
    s = sink(t); k = S(t, FREE + .05, FREE + 2.4); q = shake(t, .05); return about(rot(*(TURN * s + np.array([-.30 - .25 * D_["ay"](t), .45 * D_["az"](t), .3 * D_["ax"](t)]) * k)), W_, SINK * s + np.array([.8 * D_["ax"](t), .5 + .4 * D_["ay"](t), .8 * D_["az"](t)]) * 1e-3 * k + np.array([0, .3, -.7]) * 1e-3 * q)


def swing(a, b):
    """the smallest turn that takes direction a to direction b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + X + X @ X / (1 + a @ b)


def fore(t):
    """forearm: from the wrist, which goes with the hand, to the elbow, which stays as near to its place as the length of both bones allows"""
    w, s = (hand(t) @ np.r_[W_, 1])[:3], (torso(t) @ np.r_[S_, 1])[:3]; l1, l2 = np.linalg.norm(E_ - S_), np.linalg.norm(W_ - E_); d = np.linalg.norm(w - s); n = (w - s) / d; a = (l1 ** 2 - l2 ** 2 + d * d) / (2 * d); p = E_ - s; p = p - n * (p @ n); e = s + n * a + p / np.linalg.norm(p) * math.sqrt(max(l1 ** 2 - a * a, 1e-9)); return about(swing(W_ - E_, w - e), E_, e - E_)


def upper(t):
    """upper arm: turns in the shoulder until its end is where the forearm begins"""
    s, e = (torso(t) @ np.r_[S_, 1])[:3], (fore(t) @ np.r_[E_, 1])[:3]; return about(swing(E_ - S_, e - s), S_, s - S_)


def wrist(X):
    """0 = hand, 1 = forearm, for points of the left hand's skin at rest (room metres): the hand stays one piece, all bending happens in the 5 cm behind it"""
    d = E_ - W_; return sm((X - W_) @ d / np.linalg.norm(d), -.012, .042)


def left(X, t):
    """for the tools without Blender: where the points X of the left hand's skin are at time t"""
    w = wrist(X)[:, None]; go = lambda m: X @ m[:3, :3].T + m[:3, 3]; return go(hand(t)) * (1 - w) + go(fore(t)) * w


def right(t):
    """the other hand floats beside her with a slow way of its own"""
    k = .35 + .65 * loose(t); w, e, _ = ARMS["R"]; return torso(t) @ about(rot(1.6 * k * D_["bu"](t), 1.4 * k * D_["bv"](t), 1.8 * k * D_["bx"](t)), e, np.array([1.6 * k * D_["bx"](t), 1.8 * k * D_["by"](t), 2.6 * k * D_["bz"](t) + .9 * shake(t, .06)]) * 1e-3)


# ------------------------------------------------------------------ the sweater
sm = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))


def along(X, arm):
    """how far down the arm (metres from the shoulder) the nearest point of its bones is, and how far away"""
    w, e, s = ARMS[arm]; l1 = np.linalg.norm(e - s); q = []
    for a, b, off in ((s, e, 0.), (e, w, l1)): d = b - a; u = np.clip((X - a) @ d / (d @ d), 0, 1); q.append((np.linalg.norm(X - a - u[:, None] * d, axis=1), off + u * np.linalg.norm(d)))
    k = q[1][0] < q[0][0]; return np.where(k, q[1][1], q[0][1]), np.where(k, q[1][0], q[0][0])


def loops(nv, f):
    """number of the loop of yarn each point belongs to (loops lie one after the other in the mesh)"""
    d = np.zeros(nv + 1, np.int64); np.add.at(d, f.min(1), 1); np.add.at(d, f.max(1), -1); return np.r_[0, np.cumsum(np.cumsum(d[:-1])[:-1] == 0)]


def sleeve(X, lab):
    """-> for each point: 0 body and collar, 1 left sleeve, 2 right sleeve; and how far down the arm its whole loop sits, so that no loop is stretched"""
    n = np.bincount(lab); c = np.stack([np.bincount(lab, X[:, i]) for i in range(3)], 1) / n[:, None]; r = np.sqrt(np.bincount(lab, ((X - c[lab]) ** 2).sum(1)) / n); out = np.zeros((len(n), 2), "f4")
    for i, a in ((1, "L"), (2, "R")): u, d = along(c, a); k = (d < .042) & (r < .095) & (u > .012); out[k, 0], out[k, 1] = i, u[k]
    out = out[lab]
    for i, a in ((1, "L"), (2, "R")): k = (out[:, 0] == i) & (r > .050)[lab]; out[k, 1] = along(X[k], a)[0]                # the few yarns that run along the sleeve
    return out


class Cloth:
    """points that follow chest, head and arms. at(t) -> places and speeds"""
    def __init__(s, X, part):
        s.X = np.c_[X, np.ones(len(X))].astype("f4"); z = X[:, 2]; s.w = []; free = np.ones(len(X)); kind, down = part.T
        l1 = np.linalg.norm(E_ - S_); a, b = sm(down, .012, .085), sm(down, l1 - .045, l1 + .045)
        for w, fn in (((kind == 1) * a * (1 - b), upper), ((kind == 1) * a * b, fore), ((kind == 2) * sm(down, .015, .205), right)):
            free -= w
            if w.any(): s.w.append((w.astype("f4")[:, None], fn))
        n = X - np.array([-.021, .200, 0]); r = np.linalg.norm(n[:, :2], axis=1); w = (kind == 0) * .24 * sm(z, -.090, -.040) * sm(r, .13, .10)            # the soft rim of the collar goes a little with her head
        if w.any(): s.w.append((w.astype("f4")[:, None], head))
        s.up = (sm(z, -.50, -.20) * free).astype("f4"); o = sm(z, -.47, -.30) * (1 - sm(z, -.19, -.10)) * free * (kind == 0) / np.maximum(r, .02); s.out = np.stack([n[:, 0] * o * .55, n[:, 1] * o * np.where(n[:, 1] < 0, 1., .35)], 1).astype("f4")
    def at(s, t, h=1 / 480):
        two = lambda fn: np.concatenate([fn(t)[:3].T, (fn(t + h)[:3].T - fn(t - h)[:3].T) / (2 * h)], 1).astype("f4"); T = two(torso); P = s.X @ T
        for w, fn in s.w: P += w * (s.X @ (two(fn) - T))
        up, out = lambda t: 2.7e-3 * breath(t) + 2.3e-3 * shake(t), lambda t: 2.4e-3 * breath(t) - .9e-3 * shake(t); P[:, 2] += s.up * up(t); P[:, 5] += s.up * (up(t + h) - up(t - h)) / (2 * h); P[:, :2] += s.out * out(t); P[:, 3:5] += s.out * (out(t + h) - out(t - h)) / (2 * h); return P[:, :3], P[:, 3:]


def neck(X):
    """0 = head, 1 = chest, for points of the skin at rest (room metres): skull and jaw stay one piece, all bending happens in the throat"""
    import place
    y, z = place.back(X)[:, 1:].T; hi = np.interp(y, [-125, -20], [-52., -97.]); return sm(z, hi, np.interp(y, [-125, -20], [-140., -158.]))


# ------------------------------------------------------------------ Blender
def read(d, n, name="position"): a = np.empty(n * 3, "f4"); d.attributes[name].data.foreach_get("vector", a); return a.reshape(-1, 3)


def write(d, P, V=None):
    d.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(P, "f4").ravel())
    if V is not None: a = d.attributes.get("velocity") or d.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.ascontiguousarray(V, "f4").ravel())
    d.update_tag()


BLUR = 2 if os.environ.get("BLUR") == "all" else 1                                                     # the sweater without its speed: it moves less than two pixels while the shutter is open, even in the laugh, and the speed costs 800 MB on the card and 2 s a picture
LAST = 30.                                                                                           # from here on she is smaller than ten pixels and keeps her pose: nothing is written any more
JOBS = []                                                                                            # functions of film time that write points, once a picture


def each_frame(st, fn):
    """fn(t) is called once for every new picture (not again when Cycles asks for the moments the shutter opens and closes)"""
    import bpy
    if not JOBS:
        last = [None]

        def go(scene, *_):
            f = scene.frame_current
            t = min(f / st.fps, LAST)
            if scene.frame_subframe > 1e-4 or t == last[0]: return
            last[0] = t; t_ = time.time(); [j(t) for j in JOBS]; print(f"she stands at {t:.2f} s, {time.time() - t_:.2f} s", flush=True)
        bpy.app.handlers.frame_change_pre.append(go)
    JOBS.append(fn)


def carry(st, o, fn):
    """object o goes where the rigid movement fn(t) takes it"""
    from mathutils import Matrix
    M0 = o.matrix_world.copy() if o.parent is None else o.matrix_basis.copy(); o.rotation_mode = "QUATERNION"; last = [None]

    def q(t):
        r = (Matrix(fn(t).tolist()) @ M0).to_quaternion()
        if last[0] and r.dot(last[0]) < 0: r.negate()
        last[0] = r.copy(); return r
    st.key(o, "location", lambda t: (Matrix(fn(min(t, LAST)).tolist()) @ M0).translation); st.key(o, "rotation_quaternion", lambda t: q(min(t, LAST)))


def bend(st, o, name, w, fn):
    """one soft change inside a skin that hangs on something rigid: points of weight 1 go where fn(t) takes them, seen from the object itself (throat: from head to chest; wrist: from hand to forearm). The last modifier"""
    import bpy
    from mathutils import Matrix
    a = o.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", w.astype("f4")); N = bpy.data.node_groups.get(name)
    if N is None:
        N = bpy.data.node_groups.new(name, "GeometryNodeTree"); N.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); N.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); add, link = N.nodes.new, N.links.new; rel = {}

        def part(i, t):
            t = min(t, LAST)
            if t not in rel: m = Matrix(fn(t).tolist()); rel[t] = (*m.translation, *m.to_euler("XYZ"))
            return rel[t][i]
        v = [st.value(N, lambda t, i=i: part(i, t)) for i in range(6)]; loc, eu = add("ShaderNodeCombineXYZ"), add("ShaderNodeCombineXYZ")
        for i in range(6): link(v[i], (loc if i < 3 else eu).inputs[i % 3])
        r = add("FunctionNodeEulerToRotation"); link(eu.outputs[0], r.inputs[0]); c = add("FunctionNodeCombineTransform"); link(loc.outputs[0], c.inputs["Translation"]); link(r.outputs[0], c.inputs["Rotation"]); p = add("GeometryNodeInputPosition"); q = add("FunctionNodeTransformPoint"); link(p.outputs[0], q.inputs["Vector"]); link(c.outputs[0], q.inputs["Transform"])
        w = add("GeometryNodeInputNamedAttribute"); w.data_type = "FLOAT"; w.inputs["Name"].default_value = name; m = add("ShaderNodeMix"); m.data_type = "VECTOR"; link(w.outputs["Attribute"], m.inputs[0]); link(p.outputs[0], m.inputs[4]); link(q.outputs[0], m.inputs[5]); s, i, o_ = add("GeometryNodeSetPosition"), add("NodeGroupInput"), add("NodeGroupOutput"); link(i.outputs[0], s.inputs["Geometry"]); link(m.outputs[1], s.inputs["Position"]); link(s.outputs[0], o_.inputs[0])
    o.modifiers.new(name, "NODES").node_group = N


def body(st):
    """everything but the hair's own waves"""
    import bpy
    from mathutils import kdtree
    t_ = time.time(); O = bpy.data.objects; col = bpy.data.collections["girl"]; e = O.new("girl_head", None); st.scene.collection.objects.link(e); carry(st, e, head)
    for o in list(col.objects):
        if not o.name.startswith(BODY) and o.parent is None: o.parent = e
    for n in ("girl_skin", "girl_down"):
        o = O.get(n)
        if o: d = o.data; bend(st, o, "neck", neck(read(d, len(d.vertices) if o.type == "MESH" else len(d.points))), lambda t: back(t) @ torso(t))
    o = O.get("girl_hand_L")
    if o: bend(st, o, "wrist", wrist(read(o.data, len(o.data.vertices))), lambda t: np.linalg.inv(hand(t)) @ fore(t))
    for n, fn in (("girl_hand_L", hand), ("girl_wire", hand), ("girl_soap", hand), ("girl_hand_R", right)):
        if n in O: carry(st, O[n], fn)
    yarn = []
    for n in ("girl_knit_near", "girl_knit_far", "girl_darn"):
        if n not in O: continue
        d = O[n].data; X = read(d, len(d.vertices)); f = np.empty(len(d.loops), "i4"); d.loops.foreach_get("vertex_index", f); part = sleeve(X, loops(len(X), f.reshape(-1, 4))) if n != "girl_darn" else np.zeros((len(X), 2), "f4"); yarn.append((X[::9], part[::9])); c = Cloth(X, part); each_frame(st, lambda t, d=d, c=c: (write(d, *c.at(t)[:BLUR]), d.update()))
    if "girl_fuzz" in O and yarn:                                                                    # each fibre belongs to the yarn it grows from
        d = O["girl_fuzz"].data; X = read(d, len(d.points)); k = len(X) // len(d.curves); A, p = (np.concatenate(q) for q in zip(*yarn)); T = kdtree.KDTree(len(A))
        for i, q in enumerate(A.tolist()): T.insert(q, i)
        T.balance(); near = np.fromiter((T.find(q)[1] for q in X[::k].tolist()), int, len(X) // k); c = Cloth(X, np.repeat(p[near], k, 0)); each_frame(st, lambda t, d=d, c=c: write(d, *c.at(t)[:BLUR]))
    print(f"body: head, neck, sweater, hands ready in {time.time() - t_:.1f} s", flush=True)
