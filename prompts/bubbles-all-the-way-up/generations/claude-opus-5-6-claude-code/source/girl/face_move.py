"""Her face in time: she blows, the bubble comes free, she wonders, grins, blinks once. `face(st)` after the girl has been loaded (assets/girl.blend); st = src/stage.py. Everything is a function of film time.

The faces themselves stand in the asset (made by faces.py, put there by build.py): shape keys of girl_skin and girl_tears, offsets "k_<name>" on every point of brows, lashes and down. Here is only WHEN and HOW MUCH.
Before 22.5 s she is the accepted still, but for a trembling of a tenth of a millimetre.
For the builder of the body: I work in the space of the resting head. Everything of mine hangs on the objects of the head, so an empty that carries them all adds up. Her eyes look at the bubble: if body_move has been imported when face(st) is called (girl/move.py does that), the movement of the head is taken out of the look with body_move.back(t).
  soft   lips let go, open, jaw a little down        squint  lower lids up, cushions under the eyes, small creases      shut1..4  the upper lid on its way down (a quarter each)
  grin   the grin with teeth, cheeks up              lift    upper lids up (1 = 1.5 mm)                                 puff, nose, tight  small things while she blows (1 = 1 mm)
  shy    lips closed, corners up: the grin on its way
  smile  what is left of it                          brow    brows and forehead up (1 = 1 mm)"""
import math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
ROOT = os.environ.get("PLANCK", ".")
sys.path[:0] = [p for p in (f"{ROOT}/src", f"{ROOT}/girl") if p not in sys.path]
from face_time import *


def face(st, back=None):
    O = bpy.data.objects; skin = O.get("girl_skin")
    if skin is None or skin.data.shape_keys is None: print("face: this girl.blend has no other faces yet", flush=True); return
    if back is None and ("girl_head" in O or "body_move" in sys.modules): from body_move import back
    back = back or (lambda t: np.eye(4)); memo = {}

    def val(t):
        if t not in memo: memo[t] = values(t)
        return memo[t]
    eyes = {}
    for side in "lr":
        ball = O[f"girl_ball_{side}"]; W = ball.matrix_basis.copy(); eyes[side] = (np.array(W.translation), W)
    up = Vector(skin["head_up"]) if "head_up" in skin else Vector((0, 0, 1)); gaze = {}

    def aim(side, t):
        """turn of one eyeball, and how far it looks further up than in the still (radians)"""
        if (side, t) not in gaze:
            c = eyes[side][0]; p = (back(t) @ np.r_[look(t), 1])[:3]; y = Vector(p - c).normalized(); z = (up - y * up.dot(y)).normalized(); x = y.cross(z); y0 = Vector(np.array(GAZE) - c).normalized(); gaze[side, t] = Matrix((x, y, z)).transposed(), math.asin(max(-1, min(1, y.dot(up)))) - math.asin(max(-1, min(1, y0.dot(up))))
        return gaze[side, t]
    follow = lambda t: 12.0 * .82 / 1.5 * .5 * (aim("l", t)[1] + aim("r", t)[1])                                   # the upper lid goes along with the look
    weight = lambda n, t: val(t)[n] + (follow(t) * (1 - blink(t)) if n == "lift" else 0.)
    # ---- skin and tear line
    names = set()
    for o in (skin, O.get("girl_tears")):
        if o is None: continue
        for kb in o.data.shape_keys.key_blocks[1:]: names.add(kb.name); st.key(kb, "value", lambda t, n=kb.name: weight(n, t))
    turn = skin.data.materials[0].node_tree.nodes.get("face_apple")
    if turn: st.key(turn.outputs[0], "default_value", lambda t: min(1., .6 * val(t)["shy"] + val(t)["grin"] + .9 * val(t)["smile"]))                            # the lifted cheeks shine more softly
    # ---- small hairs
    for part in ("brows", "lashes", "down"):
        o = O.get("girl_" + part)
        if o is None: continue
        ks = [a.name[2:] for a in o.data.attributes if a.name.startswith("k_")]; T = bpy.data.node_groups.new("face_" + part, "GeometryNodeTree"); T.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); T.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); add, link = T.nodes.new, T.links.new; total = None
        for k in ks:
            a = add("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT_VECTOR"; a.inputs["Name"].default_value = "k_" + k; m = add("ShaderNodeVectorMath"); m.operation = "SCALE"; link(a.outputs["Attribute"], m.inputs[0]); link(st.value(T, lambda t, n=k: weight(n, t)), m.inputs["Scale"])
            if total is None: total = m.outputs[0]
            else: s = add("ShaderNodeVectorMath"); link(total, s.inputs[0]); link(m.outputs[0], s.inputs[1]); total = s.outputs[0]
        i, p, o_ = add("NodeGroupInput"), add("GeometryNodeSetPosition"), add("NodeGroupOutput"); link(i.outputs[0], p.inputs["Geometry"]); link(total, p.inputs["Offset"]); link(p.outputs[0], o_.inputs[0]); md = o.modifiers.new("face", "NODES"); md.node_group = T; o.modifiers.move(len(o.modifiers) - 1, 0)
    # ---- eyeballs, and the soft shade the lids lay on them
    for side in "lr": q = eyes[side][1].to_quaternion(); print(f"face: eye {side}: at {st.t0:.2f} s turned {math.degrees(q.rotation_difference(aim(side, st.t0)[0].to_quaternion()).angle):.2f} degrees from the still", flush=True)
    F = {n[5:]: np.array(skin[n]).reshape(2, 2, 40, 3) for n in skin.keys() if n.startswith("lids_")}; rest = F.pop("rest", None)
    for i, side in enumerate("rl"):
        c, W = eyes[side]; size = W.to_scale(); last = [None]

        def turn(t, side=side, last=last):
            q = aim(side, t)[0].to_quaternion()
            if last[0] and q.dot(last[0]) < 0: q.negate()
            last[0] = q; return q
        for n in ("ball", "iris", "back"): o = O[f"girl_{n}_{side}"]; o.rotation_mode = "QUATERNION"; last[0] = None; st.key(o, "rotation_quaternion", turn)
        if rest is None: continue
        ball = O[f"girl_ball_{side}"]; fit = {}

        def edge(t, k, j, i=i, side=side, c=c, size=size, fit=fit):
            if t not in fit:
                P = rest[i] + sum(weight(n, t) * F[n][i] for n in F); R = np.array(aim(side, t)[0]); q = (P - c) @ R / np.array(size); fit[t] = [np.polyfit(q[a, :, 0], q[a, :, 2], 2)[::-1] for a in (0, 1)]
            return float(fit[t][k][j])
        for k, u in enumerate("ud"):
            for j in range(3):
                name = f"lid_{u}{j}"
                for f in st.grid: ball[name] = edge(f / st.fps, k, j); ball.keyframe_insert(f'["{name}"]', frame=f)
    # ---- teeth: those of the still sit behind the pursed lips. They go back with the lips, and where the lips have opened the whole row stands ready
    n0 = np.array(skin["head_back"]) if "head_back" in skin else np.array([0, 1., 0]); swap = FREE + .13
    for n in ("girl_teeth", "girl_tongue"):
        o = O.get(n)
        if o: r0 = Vector(o.location); st.key(o, "location", lambda t, r0=r0: r0 + Vector(n0 * .0085 * S(t, FREE - .01, swap))); st.key(o, "hide_render", lambda t: t >= swap)
    for o in list(O):
        if o.name.startswith("girl_m_"): st.key(o, "hide_render", lambda t, a=swap if o.name == "girl_m_mouth" else TEETH: t < a)                            # first only the dark, the teeth when the lips are closed
    print(f"face: {len(names)} faces over {st.t0:.2f} to {st.t1:.2f} s", flush=True)
