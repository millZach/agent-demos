"""The two faces seen close. See NOTES.md.
  h = load(q, who="us")          "us" or "stranger"; q "rough" = fewer hairs
  place(h, M)                    puts the head: M = 4x4 matrix in the parent's or world space. Origin = middle between the eyes, x = the person's right, y = where the face looks, z = up
  place_keys(h, f0, Ms)          the same for many frames, one matrix a frame from f0 on
  animate(h, f0, f1)             writes the acting for film frames f0 to f1. Faces are a pure function of film time
  h["target"]                    None, or a function of t that gives the world point the eyes look at (needs the head's own matrix: h["matrix"] = function of t)
  h["face"]                      None, or a function of t that gives {muscle: strength}, instead of the film's own acting
For the stranger load() also brings his body, clothes and blanket for the frames of look.RANGE, and animate() puts head and body in the room by itself: no place() needed.
  chest(t)                       where the light of the stranger's heart comes out of his shirt, metres in the room
  load(q, "stranger", body=False)   only the head, to be placed by hand (tests)"""
import math, os, sys
sys.path[:0] = [p for p in ("/root/work/wideopen/src", "/root/work/wideopen/face") if p not in sys.path]
import bpy, mathutils
import numpy as np
import look
import acting

HERE = "/root/work/wideopen"


def _isfar():
    """from 57.6 to 63.3 s he stands 1.6 m away: the light version. A run that goes on after that takes the full one"""
    return look.RANGE is not None and look.RANGE[0] / 60 > 45 and look.RANGE[1] / 60 <= 63.3 and os.path.exists(f"{HERE}/assets/face_stranger_far.blend")


def chest(t, out=.083):
    """the stranger's heart in the room at film time t (metres), on the front of his shirt. Needs no asset. out = metres in front of its middle"""
    import manbody
    return manbody.heartplace(t, out)


def load(q="final", who="us", **what):
    far = "_far" if who == "stranger" and what.get("far", _isfar()) else ""; c = look.append(f"assets/face_{who}{far}{os.environ.get('FACE_TRY', '')}.blend", f"face_{who}"); o = {k.name.split(".")[0].replace(f"face_{who}_", ""): k for k in c.all_objects}; h = dict(who=who, col=c, o=o, root=o["root"], skin=o["skin"], target=None, matrix=None, face=None); h["root"].rotation_mode = "QUATERNION"
    if q == "rough" and "down" in o:
        bpy.data.objects.remove(o.pop("down"))
    if who == "stranger" and what.get("body", True):
        import manbody
        h["body"] = manbody.load(c); manbody.heartskin(h); h["neck"] = _neckrig(h); h["matrix"] = manbody.frame; h["target"] = acting.target
    return h


def _neckrig(h):
    """the head hangs on the head bone; the lower neck stays with neck and chest"""
    a = bpy.data.armatures.new("face_stranger_neck"); r = bpy.data.objects.new("face_stranger_neck", a); bpy.context.scene.collection.objects.link(r); bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT")
    for b in ("head", "neck", "chest"):
        e = a.edit_bones.new(b); e.head = (0, 0, 0); e.tail = (0, .05, 0); e.roll = 0
    bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.scene.collection.objects.unlink(r); h["col"].objects.link(r); r.parent = h["root"]; r.hide_render = True; s = h["skin"]; n = len(s.data.vertices); V = np.empty(n * 3, "f4"); s.data.attributes["rest"].data.foreach_get("vector", V); V = V.reshape(-1, 3); z = V[:, 2] + .30 * np.minimum(0, V[:, 1] + 40); ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); dn = ss((-62 - z) / 62); ch = ss((-122 - z) / 55); W = dict(neck=dn * (1 - ch), chest=dn * ch); W["head"] = 1 - W["neck"] - W["chest"]
    for b, w in W.items():
        g = s.vertex_groups.new(name=b); q = np.round(w * 100).astype(int); order = np.argsort(q, kind="stable"); cut = np.flatnonzero(np.diff(q[order])) + 1
        for ix in np.split(order, cut):
            if q[ix[0]]:
                g.add(ix.tolist(), q[ix[0]] / 100, "REPLACE")
    m = s.modifiers.new("neck", "ARMATURE"); m.object = r
    for b in r.pose.bones:
        b.rotation_mode = "QUATERNION"
    return r


def _bend(h, f0, T):
    """root and neck bones for these times"""
    import manbody
    M = [manbody.frame(t) for t in T]; place_keys(h, f0, M)
    for b in ("neck", "chest"):
        L, Q, last = [], [], None
        for t, m in zip(T, M):
            r = mathutils.Matrix((np.linalg.inv(m) @ manbody.frame(t, b)).tolist()); q = r.to_quaternion(); q = -q if last is not None and last.dot(q) < 0 else q; last = q; L.append(r.to_translation()[:]); Q.append(q[:])
        look.keys(h["neck"], f'pose.bones["{b}"].location', f0, L); look.keys(h["neck"], f'pose.bones["{b}"].rotation_quaternion', f0, Q)


def place(h, matrix):
    m = mathutils.Matrix(np.asarray(matrix).tolist()); r = h["root"]; r.location = m.to_translation(); r.rotation_quaternion = m.to_quaternion(); s = m.to_scale(); r.scale = s


def place_keys(h, f0, matrices):
    L, Q, last = [], [], None
    if h["who"] == "us":                                                # the head tips by itself when it laughs
        matrices = [np.asarray(m, float) @ acting.tip((f0 + i) / 60) for i, m in enumerate(matrices)]
    for m in matrices:
        m = mathutils.Matrix(np.asarray(m).tolist()); q = m.to_quaternion(); q = -q if last is not None and last.dot(q) < 0 else q; last = q; L.append(m.to_translation()[:]); Q.append(q[:])
    look.keys(h["root"], "location", f0, L); look.keys(h["root"], "rotation_quaternion", f0, Q)


def _eyes(point, eye, reach=1.):
    """turn of an eye at `eye` (m, head space) towards a point (m, head space). reach: 1 = up to about 40 degrees, more = further"""
    d = np.asarray(point, float) - eye; soft = lambda a, m: m * math.tanh((a / m) ** 3) ** (1 / 3) if a > 0 else -m * math.tanh((-a / m) ** 3) ** (1 / 3)          # no eye turns further than about 40 degrees; the head has to do the rest
    return soft(math.atan2(d[2], math.hypot(d[0], d[1])), .55 * reach), 0.0, -soft(math.atan2(d[0], d[1]), .70 * reach)


def pose(h, values, gaze=None):
    """one still face, no keys"""
    kb = h["skin"].data.shape_keys.key_blocks
    for o in (h["skin"], h["o"]["tears"]):
        for k in o.data.shape_keys.key_blocks[1:]:
            k.value = values.get(k.name, 0)
    h["o"]["jaw"].rotation_euler = (-math.radians(10 * values.get("jaw", 0)), 0, 0); n = h["skin"].data.materials[0].node_tree.nodes; n["smile_lines"].outputs[0].default_value = lines(values)[0]; n["brow_lines"].outputs[0].default_value = lines(values)[1]
    for s in "rl":
        e = h["o"]["eye_" + s]; e.rotation_euler = _eyes(gaze if gaze is not None else (0, .23, -.02), np.array(e.location))


def lines(v):
    return min(1.2, .5 * (v.get("smile_r", 0) + v.get("smile_l", 0)) + .35 * v.get("squint", 0)), min(1.2, .5 * (v.get("brow_r", 0) + v.get("brow_l", 0)) + .3 * v.get("worry", 0))


def animate(h, f0, f1):
    F = range(f0 - 1, f1 + 2); T = [f / 60 for f in F]; act = h["face"] or (lambda t: acting.face(h["who"], t)); V = [act(t) for t in T]
    if "body" in h:
        import manbody
        manbody.animate(h["body"], f0, f1); manbody.upshine(h["col"]); _bend(h, f0 - 1, T)
    for o in (h["skin"], h["o"]["tears"]):
        kb = o.data.shape_keys
        for k in kb.key_blocks[1:]:
            v = np.array([q.get(k.name, 0) for q in V])                # always a key, also when nothing moves: in a run of single frames the blink of another frame would stay
            look.keys(kb, f'key_blocks["{k.name}"].value', f0 - 1, v)
    look.keys(h["o"]["jaw"], "rotation_euler", f0 - 1, [(-math.radians(10 * q.get("jaw", 0)), 0, 0) for q in V]); t = h["skin"].data.materials[0].node_tree; W = np.array([lines(q) for q in V]); look.keys(t, 'nodes["smile_lines"].outputs[0].default_value', f0 - 1, W[:, 0]); look.keys(t, 'nodes["brow_lines"].outputs[0].default_value', f0 - 1, W[:, 1])
    P = []
    for x in T:
        if h["target"] and h["matrix"]:
            M = np.linalg.inv(np.asarray(h["matrix"](x), float)); p = M[:3, :3] @ np.asarray(h["target"](x), float) + M[:3, 3]
        else:
            p = np.array(acting.gaze(h["who"], x))
        P.append(p + acting.flick(x, h["who"]) * max(.1, np.linalg.norm(p)) * (h["steady"](x) if h.get("steady") else 1))
    for s in "rl":
        e = h["o"]["eye_" + s]; look.keys(e, "rotation_euler", f0 - 1, [_eyes(p, np.array(e.location), h["reach"](x) if h.get("reach") else 1.) for p, x in zip(P, T)])
