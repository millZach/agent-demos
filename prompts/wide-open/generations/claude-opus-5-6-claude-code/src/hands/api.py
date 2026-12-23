"""Hands, cup and brew for the other builders. Use:  import parts; hands = parts.get("hands"); h = hands.load(q, parts=("room",)); hands.animate(h, f0, f1)
parts: "room" = cup, brew, our head for reflections, both hands, and the stranger's hand when look.RANGE touches 64 to 69.9 s. Single ones: "R", "L", "S", "cup", "head", "reach" (= R), "rim" (= R, L).
h.arm["R"|"L"|"S"] armature objects, h.skin[...] skin meshes, h.sleeve[...], h.cup (empty that carries cup, brew, bubbles), h.wood, h.brew, h.head, h.mat[name] materials."""
import math, os, sys, types
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")]
import bpy, mathutils
import numpy as np
import clock, cupshape, dress, eyes, look, moves, skel

SIZE = {"R": (1.0, 1.0), "L": (1.0, .985), "S": (1.065, 1.12)}
FILE = "/root/work/wideopen/assets/hands.blend"


def load(q="final", parts=("room",), collection=None):
    want = []; tee = "tee" in parts                                       # "tee": a stand-in shirt sleeve on the stranger, only for pictures without his body
    parts = [p for p in ((parts,) if isinstance(parts, str) else parts) if p != "tee"]
    for p in (parts,) if isinstance(parts, str) else parts:
        r = getattr(look, "RANGE", None); want += {"room": ["R", "L", "cup", "head", "lap"] + (["S"] if r is None or (r[1] > 64 * 60 and r[0] < 69.9 * 60) else []), "reach": ["R"], "rim": ["R", "L"]}.get(p, [p])
    want = list(dict.fromkeys(want)); before = set(bpy.data.materials)
    with bpy.data.libraries.load(FILE, link=False) as (a, b):
        want = [w for w in want if f"hands_{w}" in a.collections]; b.collections = [f"hands_{w}" for w in want]
    h = types.SimpleNamespace(arm={}, skin={}, sleeve={}, hair={}, rest={}, H={}, cup=None, wood=None, brew=None, bubbles=None, head=None, bounce=None, mote=None, mat={}, q=q, parts=want, keysmade={}); home = collection or bpy.context.scene.collection
    for w, c in zip(want, b.collections):
        home.children.link(c)
        for o in list(c.all_objects):
            if o.name.startswith("hands_S_sleeve") and not tee:
                bpy.data.objects.remove(o); continue
            n = o.name.split(".")[0]
            if n.endswith("_bones"):
                h.arm[w] = o; h.H[w] = skel.Hand(*SIZE[w]); h.rest[w] = {k: (m if w == "R" else skel.mirror(m)) for k, m in h.H[w].rest().items()}
            for k, d in (("_skin", h.skin), ("_sleeve", h.sleeve), ("_hair", h.hair)):
                if n.endswith(k):
                    d[w] = o
            for k, d in (("hands_cup_root", "cup"), ("hands_cup_wood", "wood"), ("hands_brew", "brew"), ("hands_bubbles", "bubbles"), ("hands_head_shape", "head"), ("hands_bounce", "bounce"), ("hands_mote", "mote")):
                if n == k:
                    setattr(h, d, o)
    h.mat = {m.name.split(".")[0].replace("hands_", ""): m for m in bpy.data.materials if m not in before}
    if h.brew:
        for o in (h.brew, h.bubbles):
            o.shape_key_add(name="Basis")
    if h.head:
        h.head.rotation_mode = "QUATERNION"
    if h.cup:
        h.cup.rotation_mode = "QUATERNION"
    return h


# ---------------------------------------------------------------- setting bones
def _basis(h, w, world):
    """Bone rotations (and the place of the first bone) that bring the bones into these frames."""
    R = h.rest[w]; q = {}; loc = None
    for b in skel.BONES:
        p = skel.PARENT[b]
        if p is None:
            m = np.linalg.inv(R[b]) @ world[b]; loc = m[:3, 3]
        else:
            m = np.linalg.inv(np.linalg.inv(R[p]) @ R[b]) @ (np.linalg.inv(world[p]) @ world[b])
        q[b] = skel.quat(m)
    return q, loc


def _world(h, w, d):
    H = h.H[w]
    if w == "R":
        return H.all(d["hand"], d["pose"], d["shoulder"], d["pole"])
    r = H.all(skel.mirror(d["hand"]), d["pose"], np.asarray(d["shoulder"]) * [-1, 1, 1], np.asarray(d["pole"]) * [-1, 1, 1]); return {b: skel.mirror(m) for b, m in r.items()}


def key_hand(h, w, fun, f0, f1):
    """fun(t) -> dict(hand, pose, shoulder, pole). Keys hand w for the frames f0 to f1 and one either side."""
    Q = {b: [] for b in skel.BONES}; L = []
    for f in range(f0 - 1, f1 + 2):
        q, loc = _basis(h, w, _world(h, w, fun(f / 60))); L.append(loc)
        for b, v in q.items():
            if Q[b] and np.dot(Q[b][-1], v) < 0:
                v = -v
            Q[b].append(v)
    a = h.arm[w]; look.keys(a, 'pose.bones["upper"].location', f0 - 1, np.array(L))
    for b in skel.BONES:
        look.keys(a, f'pose.bones["{b}"].rotation_quaternion', f0 - 1, np.array(Q[b]))


def set_hand(h, w, d):
    """One pose without keys."""
    q, loc = _basis(h, w, _world(h, w, d)); a = h.arm[w]; a.pose.bones["upper"].location = loc
    for b, v in q.items():
        a.pose.bones[b].rotation_quaternion = v


def _object(o, ms, f0):
    q = [skel.quat(m) for m in ms]
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    look.keys(o, "location", f0, np.array([m[:3, 3] for m in ms])); look.keys(o, "rotation_quaternion", f0, np.array(q))


def value(h, mat, node, f0, vals):
    if mat in h.mat:
        look.keys(h.mat[mat].node_tree, f'nodes["{node}"].outputs[0].default_value', f0, vals)


# ---------------------------------------------------------------- the brew
def _brewkey(h, tip, share):
    """A shape key of the brew (and its bubbles) for this lean and filling; made once."""
    k = (round(tip * 4) / 4, round(share, 2))
    if k == (0.0, 1.0):
        return None
    if k not in h.keysmade:
        name = f"tip {k[0]} share {k[1]}"; P = cupshape.surface(k[0], k[1]); s = h.brew.shape_key_add(name=name, from_mix=False); s.data.foreach_set("co", P.astype(np.float32).ravel()); n = len(h.bubbles.data.vertices); co = np.empty(n * 3, np.float32); h.bubbles.data.vertices.foreach_get("co", co); co = co.reshape(n, 3); seat = np.empty(n * 3, np.float32); h.bubbles.data.attributes["seat"].data.foreach_get("vector", seat); seat = seat.reshape(n, 3)
        g = P.reshape(len(cupshape.RHO), cupshape.NA, 3); r = np.interp(seat[:, 0], cupshape.RHO, np.arange(len(cupshape.RHO))); i = np.clip(r.astype(int), 0, len(cupshape.RHO) - 2); u = (r - i)[:, None]; a = seat[:, 1] / (2 * math.pi) * cupshape.NA; j = a.astype(int) % cupshape.NA; at = g[i, j] * (1 - u) + g[i + 1, j] * u; flat = np.stack([np.cos(seat[:, 1]) * seat[:, 0] * .052, np.sin(seat[:, 1]) * seat[:, 0] * .052, 0 * a], 1); s = h.bubbles.shape_key_add(name=name, from_mix=False); s.data.foreach_set("co", (co - flat + at).astype(np.float32).ravel()); h.keysmade[k] = name
    return h.keysmade[k]


def _brew(h, f0, f1):
    F = range(f0 - 1, f1 + 2); n = len(F); W = {}
    for i, f in enumerate(F):                                              # shapes every 1/30 s, straight lines between them
        a = (f // 2) * 2
        for g, w in ((a, 1 - (f - a) / 2), (a + 2, (f - a) / 2)):
            if w > 0:
                k = _brewkey(h, *moves.brew(g / 60))
                if k:
                    W.setdefault(k, np.zeros(n))[i] += w
    for k in h.keysmade.values():
        for o in (h.brew, h.bubbles):
            look.keys(o.data.shape_keys, f'key_blocks["{k}"].value', f0 - 1, W.get(k, np.zeros(n)))


# ---------------------------------------------------------------- what others call
def animate(h, f0, f1):
    """Everything in the room for film frames f0 to f1."""
    T = [f / 60 for f in range(f0 - 1, f1 + 2)]
    for w, fun in (("R", moves.right), ("L", moves.left), ("S", moves.stranger)):
        if w in h.arm:
            key_hand(h, w, fun, f0, f1)
    if h.cup:
        _object(h.cup, [moves.cup(t) for t in T], f0 - 1); _brew(h, f0, f1); value(h, "brew", "Dish", f0 - 1, [moves.dish(t) for t in T]); value(h, "brew", "Mirror", f0 - 1, [moves.mirror(t) for t in T]); value(h, "halo", "Halo", f0 - 1, [moves.dish(t) for t in T]); value(h, "glint", "Glint", f0 - 1, [moves.glint(t) for t in T]); value(h, "portrait", "Face", f0 - 1, [moves.face(t) for t in T]); value(h, "portrait", "Laugh", f0 - 1, [moves.laugh(t) for t in T]); value(h, "brew", "Time", f0 - 1, T); value(h, "brew", "Beat", f0 - 1, [clock.beats(t) for t in T]); value(h, "brew", "Kick", f0 - 1, [moves.kick(t) for t in T]); value(h, "brew", "Kick2", f0 - 1, [moves.kick(t - clock.BEAT) for t in T]); value(h, "steam", "Time", f0 - 1, T); value(h, "steam", "Steam", f0 - 1, [moves.dish(t) for t in T]); value(h, "brew", "Stir", f0 - 1, [moves.stir(t) for t in T])
    if h.bounce:
        look.keys(h.bounce.data, "energy", f0 - 1, [moves.bounce(t) for t in T]); look.keys(h.bounce, "location", f0 - 1, [np.array([0, eyes.eye(t)["pos"][1] * .4 - .045, moves.cup(t)[2, 3] - .02]) for t in T])
    if h.head:
        ms = []
        for t in T:
            m = np.array(eyes.eye(t)["m"]); ms.append(skel.mat(np.stack([m[:3, 0], -m[:3, 2], m[:3, 1]], 1), m[:3, 3]))
        _object(h.head, ms, f0 - 1); look.keys(h.head, "scale", f0 - 1, [np.ones(3) * (1 + .032 * moves.swell(t)) for t in T])
    if h.mote:
        look.keys(h.mote, "location", f0 - 1, [moves.mote(t) for t in T]); value(h, "mote", "Mote", f0 - 1, [moves.dish(t) for t in T])
    veins(h, f0, f1, lambda t: clock.smooth(17.95, 18.6, t) * (1 - clock.smooth(20.0, 20.6, t)))


def veins(h, f0, f1, amount, strength=.62):
    """Light in the veins of our own hands. amount(t) 0 to 1."""
    T = [f / 60 for f in range(f0 - 1, f1 + 2)]; value(h, "skin_us", "Vein light", f0 - 1, [strength * amount(t) for t in T]); value(h, "skin_us", "Beat", f0 - 1, [clock.beats(t) for t in T])


def reach(h, path, f0, f1, wave=1.0, light=0.0, shoulder=None):
    """Our right hand reaching ahead and trailing its fingers. path(t) -> 4x4 of the wrist in the world: y to the fingertips, z out of the back of the hand, x across to the little finger; no scale.
    wave: how much the fingers play (0 to 1.5, number or function of t). light: glow in the veins (0 to 1, number or function). shoulder(t): place of the shoulder; by default behind the hand, in line with it."""
    w = wave if callable(wave) else lambda t: wave

    def fun(t):
        m = np.array(path(t), float); k = w(t); p = {}
        for j, a in moves.FLOP.items():
            i = int(j[2]); q = 2 * math.pi * (t / 1.9 - .115 * i); b = {"pp": 8.5, "mp": 6.5, "dp": 4.0, "mc": 1.0}[j[:2]] * (.6 if i == 1 else 1); s = moves.SPREAD[j]; p[j] = (a[0] * .45 + s[0] * .55 + k * b * math.sin(q - (.5 if j[:2] == "mp" else .9 if j[:2] == "dp" else 0)), a[1] * .4 + s[1] * .6 + k * 1.6 * math.sin(q * .53 + i), 0)
        d = np.array(shoulder(t)) if shoulder else m[:3, 3] - m[:3, 1] * .49 - m[:3, 2] * .10; return dict(hand=m, pose=moves.living(p, t, 11, .6), shoulder=d, pole=m[:3, 0] * .55 - m[:3, 2] * .80)
    key_hand(h, "R", fun, f0, f1); veins(h, f0, f1, light if callable(light) else lambda t: light)


def around_rim(h, matrix, t=0.0):
    """Both hands round the cup's rim, still, for the view from inside the cup. matrix: 4x4 that takes the cup's frame (origin in the middle of the brew, z up out of the cup, metres, rim radius .058) to your world; scale is allowed.
    Moves the armature objects, so the poses keep their real size inside."""
    M = mathutils.Matrix(np.asarray(matrix, float).tolist())
    for w in ("R", "L"):
        if w in h.arm:
            g, p = moves.grip(w, "rim"); m = g if w == "R" else skel.mirror(g); s = 1 if w == "R" else -1; set_hand(h, w, dict(hand=m, pose=moves.living(p, t, 11 if w == "R" else 57, .55), shoulder=np.array([s * .178, -.165, .02]), pole=np.array([s * .60, -.25, -.70]))); h.arm[w].matrix_world = M
    if h.cup:
        h.cup.matrix_world = M
