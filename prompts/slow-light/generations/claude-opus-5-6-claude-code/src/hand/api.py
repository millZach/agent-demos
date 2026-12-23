"""Our hands, for a Blender scene.

    import importlib.util ...; import hand.api as H                    (or sys.path + "hand"; every builder calls the file api.py, so load it by place, see take/film.py load_api)
    hands = H.follow(us)                 both hands on the arms of an alien copy (alien/api.py Listener), in whatever pose its bones have now. Hides the copy's own grey hands, nails and cord
                                         The parts join us.parts (hand_skin_R, hand_coat_R ...), so us.only, us.pose and moments.link([us]) take them along
    hands.update()                       only if the bones were moved without us.pose, as take/film.py does
    hands.only(camera=True, shadow=False, mirror=False, bounce=True)
    us.pose("raise_hand", **H.STILL)     the arm for the opening still
    H.follow(us, stones=True)            at the pool: palms and fingers lie on the real slabs. First put the wrists there: us.pose(H.rim.values(v, at, heading)) for a still,
                                         v = H.rim.reach(v, at, heading, te, amount) for the film (the hands go out as far as the arms reach, land and stay). hand/rim.py is plain numpy
    v = H.raised(v, te)                  the whole gesture: takes the body's pose values at the arm's own time te, with the arm hanging, gives them back with the right arm lifted (hand/gesture.py, no Blender needed)

    h = H.load("R"); H.pose(h, te)       one hand alone in its own movement; H.place(h, camera_matrix) hangs it from the shoulder below that eye
Everything is a pure function of the bones, so the same bones always give the same hand. detail: "fine" all hairs; "half", "mid" (a third), "few" (a sixth), each thicker for it; "bare" no hair."""
import bpy, importlib.util, math, os, pathlib, sys
import numpy as np
from mathutils import Matrix
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; ASSETS = ROOT / "assets"
def _own(name):
    """My modules have everyday names, so they are loaded by place and never mixed up with another builder's."""
    n = "hand_" + name
    if n not in sys.modules: q = importlib.util.spec_from_file_location(n, HERE / f"{name}.py"); m = importlib.util.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m)
    return sys.modules[n]
S = _own("solver"); FL = _own("flesh"); MO = _own("motion"); HO = _own("hold"); SKIN = _own("skin"); FUR = _own("fur"); GL = _own("glue"); A = lambda *v: np.array(v, float); CM = .01
COAT = dict(full=(1, 1.0, 5), fine=(1, 1.0, 3), half=(2, 1.9, 3), mid=(3, 2.7, 3), few=(6, 4.6, 3), light=(1, 4.6, 3))      # every how many hairs, how much thicker they are for it, points in each (a hair is 2 to 3 mm long)
GE = _own("gesture"); raised, values, STILL, rim = GE.raised, MO.alien_values, MO.STILL, _own("rim")
def _mesh(name, v, q, at, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", (np.ascontiguousarray(v, "f4") * np.float32(CM)).ravel()); tri = q[:, 2] == q[:, 3]; n = np.where(tri, 3, 4); loops = q[np.stack([np.ones(len(q), bool)] * 3 + [~tri], 1)]; me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype("i4")); me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype("i4")); me.polygons.foreach_set("use_smooth", np.ones(len(q), bool)); me.update(calc_edges=True)
    for k, x in at.items(): a = me.attributes.new(k, "FLOAT" if x.ndim == 1 else "FLOAT_VECTOR", "POINT"); a.data.foreach_set("value" if x.ndim == 1 else "vector", np.ascontiguousarray(x, "f4").ravel())
    me.materials.append(mat); return bpy.data.objects.new(name, me)
def _hairs(name, p, radius, at, mat):
    n, k = p.shape[:2]; cu = bpy.data.hair_curves.new(name); cu.add_curves([k] * n); cu.attributes["position"].data.foreach_set("vector", (p.astype("f4") * np.float32(CM)).ravel()); r = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", (np.broadcast_to(radius, (n, k)).astype("f4") * np.float32(CM)).ravel())
    for q, x in at.items(): a = cu.attributes.new(q, "FLOAT" if x.ndim == 1 else "FLOAT_VECTOR", "POINT"); a.data.foreach_set("value" if x.ndim == 1 else "vector", np.ascontiguousarray(x, "f4").ravel())
    cu.materials.append(mat); return bpy.data.objects.new(name, cu)
class Hand:
    """One hand: .parts (dict of objects), .info (the joint turns it was last posed with)."""
    def __init__(s, side="R", detail="fine", name=None, collection=None, cord=None, light=False, z_from=None):
        """light: the copy for the water (lite.py), a quarter of the points and 51,000 hairs, for a forearm that also has the long coat of sleeve.py. z_from: no hairs further up the arm than this (cm from the wrist, minus = up the arm), for the part that never comes into the picture."""
        s.side, s.detail = side, detail; s.name = name = name or f"hand_{side}"; full = ASSETS / f"hand_{side}.npz"; small = ASSETS / f"hand_{side}_lite.npz"; light = light and small.exists() and os.environ.get("HAND_LITE") != "0"; z = np.load(small if light else full)
        if light and int(z["made_from"]) != full.stat().st_size: print(f"HAND: assets/hand_{side}_lite.npz BELONGS TO ANOTHER HAND: run  python hand/lite.py {side}", flush=True)
        detail = "light" if light and detail != "bare" else detail; s.flat = not light; s.guard = s.glue = None; s.F = A(1 if side == "R" else -1, 1, 1); flip = side == "L"; Q = lambda q: q[:, ::-1] if False else q; s.parts = {}; s.col = bpy.data.collections.new(name); (collection or bpy.context.scene.collection).children.link(s.col); cord = side == "R" if cord is None else cord
        def turn(q):
            """The left hand is a mirror image in space, so its faces are turned round."""
            if not flip: return q
            tri = q[:, 2] == q[:, 3]; o = q[:, ::-1].copy(); o[tri] = np.stack([q[tri, 1], q[tri, 0], q[tri, 2], q[tri, 2]], 1); return o
        def put(k, o): s.col.objects.link(o); s.parts[k] = o
        digits = [str(d) for d in z["digits"]]; moves = {k[2:]: (z[k], z["a_" + k[2:]].astype("f4")) for k in z.files if k[:2] == "i_"}; wet_ = dict(zip(("k", "to"), map(float, os.environ["HAND_BELLY"].split(":")))) if os.environ.get("HAND_BELLY") else FUR.WET; V0 = FUR.muscle(z["skin/v"], **(wet_ if light else {})); s.flesh = FL.Flesh(side, V0.astype(float), z["skin/n"].astype(float), z["skin/twist"], z["skin/wrist"], z["skin/who"], z["skin/joint"].astype("f4"), moves, digits)
        put("skin", _mesh(f"{name}.skin", s.flesh.V, turn(z["skin/q"]), {k: z[f"skin/at_{k}"] for k in ("rest", "skin", "mark", "own", "prints")}, SKIN.get("skin_wet" if light else "skin"))); s.nail = [(d, np.where(z["nails/who"] == i)[0]) for i, d in enumerate(digits)]; s.nail_v = (S.from_hand(z["nails/v"].astype(float)) * s.F).astype("f4"); put("nails", _mesh(f"{name}.nails", s.nail_v, turn(z["nails/q"]), {k: z[f"nails/at_{k}"] for k in ("rest", "nail")}, SKIN.get("nails")))
        if detail != "bare":
            step, wide, k = COAT[detail]; tri_ = z["coat/tri"]; st = np.arange(0, len(tri_), step); root = z["skin/v"][tri_[st, 0], 2]; st = st[root > z_from + 4 * ((st * .618034) % 1 - .5)] if z_from is not None else st; at = slice(None, None, 4 // (k - 1)); s.coat = FL.Coat(z["coat/tri"][st], z["coat/u"][st][:, at], z["coat/v"][st][:, at], z["coat/h"][st][:, at]); n = len(s.coat.u); put("coat", _hairs(f"{name}.coat", s.coat.points(s.flesh.V, flip), z["coat/radius"][st][:, at].astype("f4") * wide, s._tone(V0[z["coat/tri"][st, 0]], z["coat/pale"][st], z["coat/pick"][st], k), SKIN.get("coat_wet" if light else "coat"))); s.guard = None
            q = FUR.guards(V0, z, z_from) if not light and step < 3 else None
            if q: s.guard = FL.Coat(*q[0]); put("guard", _hairs(f"{name}.guard", s.guard.points(s.flesh.V, flip), q[2], s._tone(q[3], .30 * q[1] ** 2, q[1], 5, 1.12), SKIN.get("coat")))
        s.cord = None
        if cord and side == "R":
            s.cord = {k: z[f"{k}/v"] for k in ("cord", "beads", "ring", "tails", "fuzz")}; s.slide = z["slide"]; s.knot, s.out = z["knot"], z["out"]
            for k in ("cord", "beads", "ring", "tails"): put(k, _mesh(f"{name}.{k}", s.cord[k][1], z[f"{k}/q"], dict(rest=z[f"{k}/at_rest"], thread=z[f"{k}/at_thread"]), SKIN.get(k)))
            f = s.cord["fuzz"][1]; put("fuzz", _hairs(f"{name}.fuzz", f, np.linspace(.0055, .0022, f.shape[1])[None], {}, SKIN.get("fuzz")))
        s.info = None; s.stone = None; s._z = (z["skin/who"], z["skin/joint"].astype("f4"), z["skin/q"]); s.set(MO.info(MO.values(-1.0))[side])
    def _tone(s, root, pale, pick, k, more=1.0):
        """The numbers each hair carries for its colour: tone (pale, root to tip, chance), shade (brightness), dust."""
        b, p, d = FUR.shade(root); n = len(root); r = lambda q: np.repeat(np.asarray(q, "f4"), k); return dict(tone=np.stack([r(np.clip(np.asarray(pale, "f4") + p, 0, 1)), np.tile(np.linspace(0, 1, k, dtype="f4"), n), r(pick)], 1), shade=r(b * more), dust=r(d))
    # ---------------------------------------------------------------- posing
    def set(s, I, world=None, move=True):
        """I: the joint turns (solver.pose info, or bones()). world: matrix of the body the turns are counted in."""
        W = np.eye(4) if world is None else np.array(world, float)
        if s.stone is not None: I = HO.grip(s.touch, I, s.stone, W, s.side, s.start)
        s.info = I; P = s.flesh.points(I)
        if s.glue is not None and "moved" in I: P = s.glue.move(P, I["moved"])         # at the elbow exactly on the alien's own skin, whatever moment each bone is shown at
        if s.stone is not None and s.flat and I["gap"] < 3: P = s._press(P, W)
        s.skin_now = P; s._wet(P, W, s.stone is not None and I["gap"] < 3)
        s._put("skin", P); N = np.empty_like(s.nail_v)
        for d, i in s.nail: N[i] = s.flesh.stiff(s.nail_v[i], I, digit=d)
        s._put("nails", N)
        if "coat" in s.parts: cu = s.parts["coat"].data; cu.attributes["position"].data.foreach_set("vector", (s.coat.points(P, s.side == "L") * np.float32(CM)).ravel()); cu.update_tag()
        if s.guard: cu = s.parts["guard"].data; cu.attributes["position"].data.foreach_set("vector", (s.guard.points(P, s.side == "L") * np.float32(CM)).ravel()); cu.update_tag()
        if s.cord: s._cord(I)
        if world is not None and move:
            for o in s.parts.values(): o.matrix_world = world
        return s
    def hold(s, on=True):
        """Close the fingers round the stone under this hand at the pool in every pose from now on, and flatten the pads where they press."""
        if not on: s.stone = None; return s
        if not hasattr(s, "touch"): s.touch = HO.Touch(s.flesh, s._z[0], s._z[1]); q = s._z[2]; a = q.ravel(); b = np.roll(q, -1, 1).ravel(); m = a != b; s.near = HO.table(a[m], b[m], len(s.flesh.V)) if s.flat else None; s._grip = HO.stone(s.side, HO.which()[0])
        s.stone = s._grip; s.start = _own("rim").table()[s.side]["start"]; return s
    def _press(s, P, W):
        R = W[:3, :3].astype("f4"); Q = P @ R.T + (W[:3, 3] * 100).astype("f4"); out = HO.pressed(Q, s.near, s._z[2], s.stone, -1 if s.side == "L" else 1); return ((out - (W[:3, 3] * 100).astype("f4")) @ R).astype("f4")
    def _wet(s, P, W, near):
        """The stones at the pool are wet: skin shines round every place where it touches them. Only from the pose, so it never flickers."""
        if not near and not getattr(s, "damp", False): return
        if not hasattr(s, "dry"): a = s.parts["skin"].data.attributes["skin"].data; q = np.empty(len(a) * 3, "f4"); a.foreach_get("vector", q); s.dry = q.reshape(-1, 3).copy(); s.low = np.where(s.dry[:, 0] < .6)[0]
        now = s.dry.copy()
        if near: i = s.low; Q = P[i] @ W[:3, :3].T.astype("f4") + (W[:3, 3] * 100).astype("f4"); now[i, 1] = np.maximum(now[i, 1], .85 * FL.smooth(.60, .10, s.stone.at(Q)) * (1 - now[i, 0]))
        me = s.parts["skin"].data; me.attributes["skin"].data.foreach_set("vector", now.ravel()); me.update(); s.damp = bool(near)
    def _put(s, k, P): me = s.parts[k].data; me.vertices.foreach_set("co", (np.ascontiguousarray(P, "f4") * np.float32(CM)).ravel()); me.update()
    def _cord(s, I):
        """The cord slides a little down the arm when the hand is held up, and its loose ends hang."""
        up = float((I["Rf"] @ I["z0"])[2]); z = np.interp(up, [-1, -.2, .5, 1], [-4.6, -5.0, -5.5, -5.9]); h = np.interp(z, s.slide[::-1], np.arange(len(s.slide))[::-1]); a = min(int(h), len(s.slide) - 2); u = np.float32(h - a); at = lambda k: s.cord[k][a] * (1 - u) + s.cord[k][a + 1] * u; ride = lambda v: s.flesh.stiff((S.from_hand(v.reshape(-1, 3).astype(float))).astype("f4"), I, z=z)
        for k in ("cord", "beads", "ring"): s._put(k, ride(at(k)))
        f = at("fuzz"); cu = s.parts["fuzz"].data; cu.attributes["position"].data.foreach_set("vector", (ride(f) * np.float32(CM)).ravel()); cu.update_tag()
        k0, o0 = s.knot[a] * (1 - u) + s.knot[a + 1] * u, s.out[a] * (1 - u) + s.out[a + 1] * u; T = ride(at("tails")); k = ride(k0[None])[0]; n = ride((k0 + o0)[None])[0] - k; dn = ride((k0 + A(0, 0, -1))[None])[0] - k; want = A(0, 0, -1.0); want = want - min(float(want @ n), 0.0) * n + .16 * n; R = S.swing(dn, want)          # they fall straight down but never into the arm
        s._put("tails", ((T - k) @ R.T + k).astype("f4"))
    def only(s, camera=True, shadow=True, mirror=True, bounce=True):
        for o in s.parts.values(): o.visible_camera, o.visible_shadow, o.visible_glossy, o.visible_diffuse, o.visible_transmission = camera, shadow, mirror, bounce, bounce
        return s
def moved(us):
    """m(bone) = how that bone of an alien copy moved from rest (4x4, centimetres, in the rig's own space)."""
    got = {}; pb = us.rig.pose.bones
    def M(b):
        if b not in got: p, r = us.par[b], us.rest[b]; a = r @ pb[b].matrix_basis @ r.inverted(); got[b] = M(p) @ a if p else a
        return got[b]
    def m(b): q = np.array(M(b), float); q[:3, 3] *= 100; R = q[:3, :3]; U, _, V = np.linalg.svd(R); q[:3, :3] = U @ V; return q
    return m
def bones(us, n):
    """The turns of one arm (n = R or L) of an alien copy, read from its rig (glue.turns), centimetres in the rig's own space."""
    return GL.turns(moved(us), n, S)
def near(n, span):
    """What one directly seen hand needs between two moments of the film (hand/_zseen.py): with the opening in it everything; at the pool every second hair, on the right arm up to 28 cm above the wrist, on the left only on the hand."""
    return dict(detail="fine", z_from=None) if span[0] < 7 else dict(detail="half", z_from=-33 if n == "R" else -7)
class Pair:
    """Both hands on one alien copy."""
    def __init__(s, us, sides="RL", detail="fine", cord="R", z_from=None, span=None):
        s.us = us; hide(us, sides); long = detail != "bare" and "fur_body" in us.parts and "body" in us.parts and _own("sleeve").lines_of(us) is not None; wet = long or detail == "bare"; s.hands = {n: Hand(n, near(n, span)["detail"] if span and not wet else detail, f"{us.name}.hand_{n}", cord=cord == n, light=wet, z_from=near(n, span)["z_from"] if span and not wet else z_from) for n in sides}; s.parts = {f"hand_{k}_{n}": o for n, h in s.hands.items() for k, o in h.parts.items()}; s.sleeves = {}
        if detail != "bare" and "fur_body" in us.parts and "body" in us.parts:           # the alien's coat goes on over the elbow and down my forearm
            SL = _own("sleeve")
            if SL.lines_of(us) is not None:
                for n, h in s.hands.items(): q = s.sleeves[n] = SL.Sleeve(us, n, h, S); q.obj.data.materials[0] = SKIN.get("sleeve_wet"); h.col.objects.link(q.obj); s.parts[f"hand_sleeve_{n}"] = q.obj; print(q.say, flush=True)
        if "body" in us.parts: [_own("sleeve").ground(us, n, h, S) for n, h in s.hands.items()]
        if "body" in us.parts and wet:
            for n, h in s.hands.items(): h.glue = GL.Glue(h.flesh.V, *skin_there(us, n), n, S)
        for o in s.parts.values(): o.parent = us.rig
        us.parts.update(s.parts); old = us.pose; s.update()                              # from now on they belong to that copy: us.only, moments.link and us.pose take them along
        def pose(*a, **k): r = old(*a, **k); s.update(); return r
        us.pose = pose
    def update(s):
        bpy.context.view_layer.update()
        for n, h in s.hands.items(): h.set(bones(s.us, n), s.us.rig.matrix_world, move=False)
        if s.sleeves: m = moved(s.us); [q.set(m) for q in s.sleeves.values()]
        return s
    def objects(s): return list(s.parts.values())
    def only(s, **what): [h.only(**what) for h in s.hands.values()]; return s
    def hold(s, on=True): [h.hold(on) for h in s.hands.values()]; return s.update()
def skin_there(us, n):
    """The alien's resting skin round the elbow (cm) and the weights of its points for glue.BONES."""
    o = us.parts["body"]; me = o.data; v = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(float) * 100; k = GL.round_elbow(v, n, S); at = {o.vertex_groups[f"{b}_{n}"].index: i for i, b in enumerate(GL.BONES) if f"{b}_{n}" in o.vertex_groups}; w = np.zeros((len(k), len(GL.BONES)))
    for a, i in enumerate(k):
        for g in me.vertices[int(i)].groups:
            if g.group in at: w[a, at[g.group]] = g.weight
    return v[k], w
def hide(us, sides="RL"):
    """Takes the copy's own hands away: its body ends in the forearm, where mine begins."""
    o = us.parts.get("body")
    if o and "hand cut" not in o.modifiers:
        me = o.data; v = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) * 100.; right = v[:, 0] > 0; v[:, 0] = np.abs(v[:, 0]); q = (v - S.WRIST) @ S.R_H.T; gone = (np.abs(q[:, 0]) < 17) & (np.abs(q[:, 1]) < 15) & (q[:, 2] > -46.6) & (q[:, 2] < 60) & (right if sides == "R" else ~right if sides == "L" else True); g = o.vertex_groups.new(name="hand cut"); g.add(np.where(gone)[0].tolist(), 1.0, "REPLACE"); m = o.modifiers.new("hand cut", "MASK"); m.vertex_group = "hand cut"; m.invert_vertex_group = True; o.modifiers.move(len(o.modifiers) - 1, 0)
    for k, p in us.parts.items():
        if k[:-2] in ("nails", "cord", "beads", "ring") and k[-1] in sides + "R": p.hide_render = p.hide_viewport = True
last = None
def load(side="R", detail="fine", **more): global last; last = Hand(side, detail, **more); return last
def follow(us, detail="fine", sides="RL", cord="R", stones=None, z_from=None, span=None):
    """A copy with a coat, or with detail "bare", is our image in the water and gets the light hands of lite.py. span = (first, last second) of the film that will be rendered with this scene: then the hands we see directly carry only the hairs that come into the picture there (near()).
    stones: None = close on the stones at the pool whenever a hand comes near them, if we have them; False = never."""
    p = Pair(us, sides, detail, cord, z_from, span); have = (HERE / "rim.json").exists() and (HERE.parent / "assets" / f"hand_stones_{HO.which()[0]}.npz").exists(); return p.hold() if stones or (stones is None and have) else p
def pose(handle, te): return handle.set(MO.info(MO.values(te))[handle.side], handle.parts["skin"].matrix_world)
def place(handle, eye_matrix, te=None):
    """Hangs the hand from its own shoulder: the body stands so that its eye is where eye_matrix is, turned the way it looks."""
    M = np.array(eye_matrix, float); f, u = -M[:3, 2], M[:3, 1]; d = f + u * max(0., -f[2]); a = math.atan2(d[0], d[1]); W = Matrix.Translation(M[:3, 3].tolist()) @ Matrix.Rotation(-a, 4, "Z") @ Matrix.Translation((-MO.EYE * CM).tolist())
    for o in handle.parts.values(): o.matrix_world = W
    return handle
