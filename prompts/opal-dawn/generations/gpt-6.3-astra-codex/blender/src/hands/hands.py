"""A finished human hand and forearm to fit onto a character: mesh, finger bones, poses and paint. Runs inside Blender.

    import sys; sys.path.append("<this folder>"); import hands
    L = hands.add("L", wrist, fingers, palm, length, elbow=elbow, armature=arm, hand_bone="Hand.L", forearm_bone="Forearm.L", shape=.5)
    hands.paint("hand_colour.png", skin=(.94, .76, .64), look="flat")     # one picture serves both hands
    hands.paint_arm("arm_colour.png", skin=(.94, .76, .64), look="flat", sleeve=.8)
    hands.pose(arm, "L", "fist")                                          # names are in hands.POSES
    hands.hang(arm, "L", range(1, 26))                                    # natural hands for a walk or idle, once the arm swing is keyed

About 2,200 triangles a hand and forearm, or 8,200 with smooth=True for hands seen up close. At most 4 bones a vertex. Hand shapes: Blender Studio Human Base Meshes (CC0).
Thumb poses: recordings from handy.js by Stewart Smith (MIT, see LICENSE.handy).
"""
import bpy, os, numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); D = dict(np.load(os.path.join(HERE, "hand.npz")))
BONES = [str(b) for b in D["bones"]]; HELPERS = ["WristHalf", "ArmTurnHalf", "ArmTurn"]; FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little"); POSES = [str(p) for p in D["poses"]]
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def _finer(P, F, uv):
    """One round of Catmull-Clark on points with any number of columns. The open wrist edge keeps its place."""
    n, c = len(P), P[F].mean(1); e = np.sort(np.stack([F, np.roll(F, -1, 1)], 2), 2).reshape(-1, 2); E, at = np.unique(e, axis=0, return_inverse=True); at = at.reshape(-1); use = np.bincount(at)
    mid = P[E].mean(1); fs = np.zeros_like(mid); np.add.at(fs, at, np.repeat(c, 4, 0)); ep = np.where(use[:, None] == 2, (mid * 2 + fs) / 4, mid)
    val = np.bincount(F.ravel(), minlength=n)[:, None]; fa, ra = np.zeros_like(P), np.zeros_like(P); np.add.at(fa, F.ravel(), np.repeat(c, 4, 0))
    for k in (0, 1): np.add.at(ra, E[:, k], mid)
    Q = np.where(np.isin(np.arange(n), E[use == 1])[:, None], P, (fa / val + 2 * ra / val + (val - 3) * P) / val)
    a = at.reshape(-1, 4) + n; m = np.repeat(np.arange(len(F)) + n + len(E), 4).reshape(-1, 4); h = (uv + np.roll(uv, -1, 1)) / 2; u = np.repeat(uv.mean(1)[:, None], 4, 1)
    return np.concatenate([Q, ep, c]), np.stack([F, a, m, np.roll(a, 1, 1)], 2).reshape(-1, 4), np.stack([uv, h, u, np.roll(h, 1, 1)], 2).reshape(-1, 4, 2), {tuple(x): i + n for i, x in enumerate(E.tolist())}


ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


# The skin of a woman's and a man's anatomy model from the heel of the hand to the elbow: distance from the centre line every 5 mm and 7.5 degrees, as multiples of half the wrist's width. Row 6 is the wrist joint
def _skin(s, th, L, u, shape, width, roll):
    """Distance s down the arm from the joint. Near the hand it follows the hand's own shape, further up arm_width. The forearm turns with the palm from the wrist upward, as the two bones do."""
    q = s / L; far = ease(q / .6); k = shape + (np.clip((width - 1.4) / .41, -.6, 2.6) - shape) * ease((s / u - .01) / .07); out = 0
    for g, share, own in (("slim", 1 - k, 95.), ("broad", k, 55.)):
        T = D["skin_" + g]; r, c = T.shape; x = np.clip(((1 - far) * s / u + far * q * D["skin_at_" + g][4] + .03) / .005, 0, r - 1.001); a = np.mod(th - np.radians(roll - own) * ease((q - .15) / .75), 2 * np.pi) / (2 * np.pi) * c
        i, j = x.astype(int), a.astype(int) % c; f, h = x - i, a - np.floor(a); at = lambda i: T[i, j] * (1 - h) + T[i, (j + 1) % c] * h; out = out + share * (at(i) * (1 - f) + at(i + 1) * f)
    return out


def _arc(root, elbow, y1, S, n=240):
    """Centre line from the heel of the hand to the elbow. It runs straight down the hand, turns evenly over length S, then goes straight to the elbow, so a bent wrist has no kink.
    Returns a function giving centre and rotation at any distance below y1, the whole length, and the bend in degrees."""
    down = np.array([0, -1., 0]); top = np.array([root[0], y1, root[2]]); d = unit(elbow - top); u = np.linspace(0, 1, n); turn = u * u * (3 - 2 * u)
    for _ in range(12):
        k = np.cross(down, d); sn = np.linalg.norm(k); th = np.arctan2(sn, down @ d); k = k / sn if sn > 1e-9 else np.array([1., 0, 0]); side = np.cross(k, down)
        way = np.cos(turn * th)[:, None] * down + np.sin(turn * th)[:, None] * side; C = top + np.r_[[np.zeros(3)], np.cumsum((way[1:] + way[:-1]) / 2, 0) * S / (n - 1)]; d = unit(elbow - C[-1])
    def at(s):
        s = np.asarray(s, float); q = np.clip(s / S, 0, 1); c = np.stack([np.interp(q, u, C[:, i]) for i in range(3)], -1) + np.clip(s - S, 0, None)[..., None] * d
        return c, np.interp(q, u, turn) * th, k
    return at, S + np.linalg.norm(elbow - C[-1]), np.degrees(th)


def _spin(p, k, a):
    c, s = np.cos(a)[..., None], np.sin(a)[..., None]; return p * c + np.cross(k, p) * s + k * (p @ k)[..., None] * (1 - c)


SPAN = .1, 1.3         # the stretch of arm the picture covers, as shares of wrist to elbow. Past its end a picture starts again, and shows as a hard line round the arm


def _forearm(V, F, uv, W, ring, elbow, to, width, box, shape, roll, helpers):
    """Carry the skin on from the wrist ring to the elbow, in the hand's own space. Works on either mesh density."""
    u = V[:, 1].max() / .19; V = V.copy(); fine = len(ring) > 20; at = (D["skin_at_slim"] * (1 - shape) + D["skin_at_broad"] * shape) * u; root, size = at[:3], at[3]
    y1 = .024 * u; line, S, bend = _arc(root, elbow, y1, .065 * u); L = S - y1; y0 = V[ring, 1].mean(); s0 = -y0 / L      # the forearm stays straight: only the joint bends
    if to <= s0 + .05: raise ValueError("arm_to %.2f ends at the wrist ring, which is %.2f of the way to the elbow" % (to, s0))
    if to > SPAN[1]: raise ValueError("arm_to %.2f is past the elbow: the arm's picture ends at %.1f. Start your own upper arm at `ring`" % (to, SPAN[1]))
    around = lambda p: (np.arctan2(p[:, 2] - root[2], p[:, 0] - root[0]), np.hypot(p[:, 0] - root[0], p[:, 2] - root[2])); place = lambda th, r, y: np.stack([root[0] + np.cos(th) * r, y, root[2] + np.sin(th) * r], 1); skin = lambda y, th: size * _skin(-y, th, L, u, shape, width, roll)
    low = np.nonzero(V[:, 1] < .030 * u)[0]; y = V[low, 1]; th, r = around(V[low]); b = ease((.030 * u - y) / (.024 * u)); V[low] = place(th, r * (1 - b) + skin(y, th) * b, y)      # the heel of the hand runs into the wrist without a seam
    th, _ = around(V[ring]); lift = V[ring, 1] - y0; N = len(ring); at = [-y0]
    while at[-1] < to * L: at.append(at[-1] + (.009 if fine else .013) * u + max(0, at[-1] - .05 * u) * .07)
    at = np.array(at) * 1.; at = at[0] + (at - at[0]) * (to * L - at[0]) / (at[-1] - at[0]); n = len(at) - 1; T = at / L; row, rows = [ring], []
    for s in at[1:]: y = -s + lift * (1 - ease((s - at[0]) / (.06 * u))); rows.append(place(th, skin(y, th), y)); row.append(np.arange(N) + len(V) + (len(rows) - 1) * N)
    V = np.concatenate([V, *rows]); A = np.concatenate([F, *[np.stack([a, np.roll(a, -1), np.roll(b, -1), b], 1) for a, b in zip(row, row[1:])]]); e = np.concatenate([A, np.roll(A, -1, 1)]).reshape(2, -1); e = np.hstack([e, e[::-1]]); num = np.maximum(np.bincount(e[0], minlength=len(V)), 1)[:, None]; soft = .5 * (ease((V[:, 1] / u + .035) / .025) * ease((.046 - V[:, 1] / u) / .022) * (.25 + .75 * ease(V[:, 0] / u / .02)))[:, None]
    for _ in range(24 if fine else 6): V = V + soft * (np.stack([np.bincount(e[0], V[e[1], k], len(V)) for k in range(3)], 1) / num - V)      # the thumb starts from the arm in one curve
    W = np.concatenate([W, np.repeat(np.eye(W.shape[1])[[BONES.index("Forearm")]], n * N, 0)]); s = -V[:, 1]
    i = np.nonzero(V[:, 1] < y1)[0]; c, a, k = line(y1 - V[i, 1]); V[i] = c + _spin((V[i] - root) * [1, 0, 1], k, a)
    first = int(np.argmin(abs(abs(th) - np.pi))); o = np.roll(np.arange(N), -first); w = (th[o] + np.pi) / (2 * np.pi); sg = np.median(np.diff(w)) > 0; w = np.r_[0 if sg else 1, w[1:], 1 if sg else 0]; at = lambda i, t: (box[0] + w[i] * box[2], box[1] + (min(max(t, SPAN[0]), SPAN[1]) - SPAN[0]) / (SPAN[1] - SPAN[0]) * box[3]); A, B = [], []
    for j in range(n):
        for i in range(N): i0, i1 = o[i], o[(i + 1) % N]; A.append((row[j][i0], row[j][i1], row[j + 1][i1], row[j + 1][i0])); B.append((at(i, T[j]), at(i + 1, T[j]), at(i + 1, T[j + 1]), at(i, T[j + 1])))
    return V, np.concatenate([F, np.array(A)]), np.concatenate([uv, np.array(B)]), _share(W, s / u, s / L, helpers), row[-1], len(A)


def _share(W, s, t, helpers):
    """Weights with three helper bones, so the skin curves and turns where two bones alone would kink. WristHalf takes half of each bend. ArmTurn takes the turn of the hand and ArmTurnHalf half of it, because a forearm turns along its whole length and the wrist goes with the hand.
    s is the distance above the joint for a 19 cm hand, t the share of the way to the elbow."""
    h, f = BONES.index("Hand"), BONES.index("Forearm"); both = W[:, h] + W[:, f]; hand = np.where(s > -.036, 1 - ease((s + .034) / .076), 1.); turn = 1 - ease((t - .15) / .75); W = np.hstack([W, np.zeros((len(W), 3))])
    if not helpers: W[:, h] = both * hand; W[:, f] = both * (1 - hand); return W[:, :-3]
    arm = both * (1 - hand) ** 2; W[:, h] = both * hand ** 2; W[:, -3] = both * 2 * hand * (1 - hand); W[:, -1] = arm * turn ** 2; W[:, -2] = arm * 2 * turn * (1 - turn); W[:, f] = arm * (1 - turn) ** 2      # curves, not straight lines: a ring that follows one bone alone stands out as a ridge
    W = np.where(W >= np.sort(W, 1)[:, -4:-3], W, 0); return W / W.sum(1, keepdims=True)


def build(side, wrist, fingers, palm, length, shape=.5, finger_length=1., finger_width=1., uv_box=(0, 0, 1), smooth=False,
          elbow=None, arm_to=1., arm_width=1.5, arm_roll=0., wrist_bend=6., helpers=True, arm_box=(0, 0, 1, 1)):
    """The hand as plain arrays in world space, for a mesh you assemble yourself. See add() for the arguments.
    Returns verts, faces (quads), uv (per face corner), weights {bone: per vertex}, bones {name: (head, tail, pad direction)},
    arm_faces (how many of the last faces are forearm) and ring: the vertices of the open edge in order, 20 or 40 with smooth.
    With an elbow, the weights use three helper bones: call add_helpers() once your armature has its hand bones."""
    mix = lambda k: D["slim" + k] * (1. - shape) + D["broad" + k] * float(shape)
    V, head, tail, Z, W = mix(""), mix("_head"), mix("_tail"), mix("_z"), D["weights"]; F, uv, ring = D["faces"], D["uv"], D["ring"]
    if smooth:
        P, F, uv, E = _finer(np.hstack([V, W]).astype(float), F, uv); V, W = P[:, :3], P[:, 3:]; ring = np.array([x for a, b in zip(ring, np.roll(ring, -1)) for x in (a, E[tuple(sorted((int(a), int(b))))])])
        W = np.where(W >= np.sort(W, 1)[:, -4:-3], W, 0); W = W / W.sum(1, keepdims=True)
    if finger_length != 1 or finger_width != 1:                              # each finger grows about its own bones
        out = np.zeros_like(V); h2, t2 = head.copy(), tail.copy()
        for k, n in enumerate(BONES):
            q = V
            if n[-1].isdigit():
                u = unit(tail[k] - head[k]); t = (V - head[k]) @ u; h2[k] = t2[k - 1] if n[-1] != "1" else head[k]
                t2[k] = h2[k] + (tail[k] - head[k]) * finger_length; q = h2[k] + np.outer(t, u) * finger_length + (V - head[k] - np.outer(t, u)) * finger_width
            out += W[:, k:k + 1] * q
        V, head, tail = out, h2, t2
    s = length / V[:, 1].max(); arm = 0; y = unit(fingers)
    if elbow is not None:                                                    # a resting hand carries on the line of the forearm. More bend than this belongs in a pose
        f = unit(np.asarray(wrist, float) - np.asarray(elbow, float)); c = float(np.degrees(np.arccos(np.clip(y @ f, -1, 1))))
        if c > wrist_bend: k = unit(np.cross(y, f)); a = np.radians(c - wrist_bend); y = y * np.cos(a) + np.cross(k, y) * np.sin(a); print("hands: fingers and forearm were %.0f degrees apart, turned to %.0f. Pose the wrist if it should bend more" % (c, wrist_bend))
    z = -np.asarray(palm, float); z = unit(z - y * (y @ z)); M = np.array([np.cross(y, z), y, z]) * s
    uv = uv * uv_box[2] + np.array(uv_box[:2]); flip = np.array([1., 1, 1])
    if side == "R": flip[0] = -1
    if elbow is not None: V, F, uv, W, ring, arm = _forearm(V, F, uv, W, ring, ((np.asarray(elbow, float) - np.asarray(wrist, float)) @ M.T / s ** 2) * flip, arm_to, arm_width, arm_box, float(shape), arm_roll, helpers)
    if side == "R": F, uv = F[:, ::-1], uv[:, ::-1]
    put = lambda p: (p * flip) @ M + np.asarray(wrist, float)
    return dict(verts=put(V), faces=F, uv=uv, ring=ring, arm_faces=arm, weights={n: W[:, k] for k, n in enumerate(BONES + HELPERS) if k < W.shape[1]},
                bones={n: (put(head[k]), put(tail[k]), unit((Z[k] * flip) @ M)) for k, n in enumerate(BONES)})


def add(side, wrist, fingers, palm, length, armature=None, hand_bone="Hand.L", forearm_bone="Forearm.L",
        finger_bone="{finger}{n}.{side}", shape=.5, finger_length=1., finger_width=1., uv_box=(0, 0, 1), smooth=False,
        elbow=None, arm_to=1., arm_width=1.5, arm_roll=0., wrist_bend=6., helpers=True, arm_box=(0, 0, 1, 1), name=None):
    """Make one hand object, weighted, with its 15 finger bones added under hand_bone.
    side           "L" or "R", the character's own left or right
    wrist          world position of the wrist joint, where hand_bone starts
    fingers, palm  world directions: along the straight fingers, and out of the palm
    length         wrist joint to middle fingertip, in scene units
    shape          0 slim to 1 broad
    uv_box         (x, y, size): the square of your texture that holds the hand
    smooth         four times the faces: rounder fingertips and knuckles, for hands seen up close
    elbow          world position of the elbow joint. Given, the forearm comes with the hand as one skin. Without it the hand ends above the wrist
    arm_to         where the forearm stops, as a share of wrist to elbow: 1 at the elbow, less when a sleeve hides the rest, up to 1.3 when the sleeve ends above the elbow
    arm_width      widest part of the forearm as a multiple of the wrist: 1.4 is a slim woman, 1.75 a strong man, 2 or more a brute
    arm_roll       degrees the hand is turned against the elbow: 0 with the palm forward and the elbow pointing back, about 80 with the palm to the thigh, 150 with the palm back
    wrist_bend     the most the modelled hand may turn away from the line of the forearm, in degrees
    helpers        three extra bones that follow the hand bone, so the wrist curves and the forearm turns along its length instead of kinking. Leave them alone when you animate. glTF export bakes them into every clip
    arm_box        (x, y, width, height) of your texture for the forearm. Left at the default, the forearm faces use a second material with its own picture"""
    H = build(side, wrist, fingers, palm, length, shape, finger_length, finger_width, uv_box, smooth, elbow, arm_to, arm_width, arm_roll, wrist_bend, helpers, arm_box)
    call = lambda n: {"Hand": hand_bone, "Forearm": forearm_bone, **{k: k + "." + side for k in HELPERS}}.get(n) or finger_bone.format(finger=n[:-1], n=n[-1], side=side)
    me = bpy.data.meshes.new(name or "Hand_" + side); me.from_pydata(H["verts"].tolist(), [], H["faces"].tolist()); me.uv_layers.new(name="UVMap").data.foreach_set("uv", H["uv"].astype("f4").ravel())
    n = len(me.polygons); me.polygons.foreach_set("material_index", [int(tuple(arm_box) == (0, 0, 1, 1) and i >= n - H["arm_faces"]) for i in range(n)])
    me.polygons.foreach_set("use_smooth", [True] * n); ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob)
    for n, w in H["weights"].items():
        g = ob.vertex_groups.new(name=call(n))
        for i in np.nonzero(w > 1e-4)[0]: g.add([int(i)], float(w[i]), "REPLACE")
    if armature:
        missing = [b for b in (hand_bone, forearm_bone) if b not in armature.data.bones]
        if missing: raise KeyError("make these bones before adding the hand: %s" % missing)
        old = bpy.context.view_layer.objects.active; bpy.context.view_layer.objects.active = armature; bpy.ops.object.mode_set(mode="EDIT"); I = armature.matrix_world.inverted(); eb = armature.data.edit_bones
        for n in BONES:
            if not n[-1].isdigit(): continue
            b = eb.get(call(n)) or eb.new(call(n)); h, t, z = H["bones"][n]; b.use_connect = False; b.head, b.tail = I @ Vector(h), I @ Vector(t); b.align_roll(I.to_3x3() @ Vector(z))
            b.parent = eb[hand_bone if n[-1] == "1" else call(n[:-1] + str(int(n[-1]) - 1))]
        bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.objects.active = old
        if HELPERS[0] in H["weights"]: add_helpers(armature, side, hand_bone, forearm_bone)
        ob.parent = armature; ob.matrix_parent_inverse = armature.matrix_world.inverted(); ob.modifiers.new("Armature", "ARMATURE").object = armature; armature["hand_shape_" + side] = float(shape)
    return ob


def add_helpers(armature, side, hand_bone="Hand.L", forearm_bone="Forearm.L"):
    """Three bones that follow the hand bone and carry its bend and turn into the wrist and up the forearm. add() calls this. Call it yourself after build(). They turn about the line of the forearm, whichever way hand_bone points."""
    old = bpy.context.view_layer.objects.active; bpy.context.view_layer.objects.active = armature; bpy.ops.object.mode_set(mode="EDIT"); eb = armature.data.edit_bones; hb, fb = eb[hand_bone], eb[forearm_bone]; up = fb.head - hb.head
    for n, k in zip(HELPERS, (.06, .6, .3)): b = eb.get(n + "." + side) or eb.new(n + "." + side); b.head, b.tail, b.roll, b.use_connect, b.parent = hb.head + up * k, hb.head + up * (k - .25), 0, False, hb.parent or fb
    bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.objects.active = old
    for n, steps in zip(HELPERS, (((1., False), (.5, True)), ((.5, False),), ((1., False),))):      # the turn about the arm first, then half of the whole pose
        b = armature.pose.bones[n + "." + side]; [b.constraints.remove(c) for c in list(b.constraints)]
        for much, whole in steps: c = b.constraints.new("COPY_ROTATION"); c.target, c.subtarget, c.owner_space, c.target_space, c.influence, c.euler_order, c.use_x, c.use_z = armature, hand_bone, "LOCAL", "LOCAL_OWNER_ORIENT", much, "YXZ", whole, whole


def pose(armature, side, name, amount=1., frame=None, finger_bone="{finger}{n}.{side}"):
    """Set the finger bones to a pose. amount 0 is the modelled hand, 1 the full pose. Give a frame to key it."""
    s = armature.get("hand_shape_" + side, .5); i = POSES.index(name)
    for k, n in enumerate(BONES):
        if not n[-1].isdigit(): continue
        a, b = (Euler([float(v) for v in np.radians(D[h + "_poses"][i, k])]).to_quaternion() for h in ("slim", "broad")); q = Quaternion().slerp(a.slerp(b, s), amount)
        if side == "R": q = Quaternion((q.w, q.x, -q.y, -q.z))
        p = armature.pose.bones[finger_bone.format(finger=n[:-1], n=n[-1], side=side)]; p.rotation_mode = "QUATERNION"; p.rotation_quaternion = q
        if frame is not None: p.keyframe_insert("rotation_quaternion", frame=frame)


def hang(armature, side, frames, turn=84., close=0., trail=7., front=(0, -1, 0), fingers="relaxed", hand_bone="Hand.{side}", forearm_bone="Forearm.{side}", upper_bone="UpperArm.{side}",
         twist_bone=None, finger_bone="{finger}{n}.{side}"):
    """Make the hands hang the way a walking person's do: palm to the thigh, thumb in front, fingers curling in, wrist trailing the swing. Run it after the arm swing is keyed.
    frames      every frame to key, such as range(1, 26). Sampling every frame keeps the swing you made
    turn        which way the palm faces: 0 straight ahead, 90 at the thigh
    close       degrees to bring the arm in, when it hangs wide of the body. One number, or one per frame to stay clear of gear on the hip as the hand passes it
    trail       degrees the hand lags behind the swing at its fastest
    front       the way the character faces, in the armature's own space
    fingers     the pose keyed on the fingers, or None to leave them
    twist_bone  a bone that spreads the turn along the forearm, if the rig has one, such as "Twist.{side}"
    The turn is shared from shoulder to wrist, so no single joint wrings. With close=0, elbow and wrist stay where the swing put them."""
    sc, B = bpy.context.scene, armature.pose.bones; frames = list(frames); name = lambda n: n.format(side=side); nm = [name(n) if n else None for n in (upper_bone, forearm_bone, twist_bone, hand_bone)]; gone = [n for n in nm if n and n not in B]
    if gone: raise KeyError("no such bones: %s" % gone)
    call = lambda f: B[finger_bone.format(finger=f, n=1, side=side)].bone.head_local; hb = B[nm[3]].bone; y = (call("Middle") - hb.head_local).normalized(); x = call("Index") - call("Little"); x = (x - y * x.dot(y)).normalized(); sg = 1 if side == "L" else -1
    I = hb.matrix_local.to_3x3().inverted(); palm, along = I @ (y.cross(x) * sg), I @ y; f = Vector(front).normalized(); left = Vector((0, 0, 1)).cross(f); a = np.radians(turn); want = f * np.cos(a) - left * (sg * np.sin(a)); share = (.15, .35, .7, 1.) if HELPERS[0] + "." + side in B else (.2, .6, .85, 1.)
    rot = lambda b: b.matrix.to_3x3().normalized(); rest = lambda b: b.bone.matrix_local.to_3x3(); keep = []; now = sc.frame_current
    for t in frames:
        sc.frame_set(int(t)); bpy.context.view_layer.update(); keep.append(({b.name: rot(b) for b in B}, (B[nm[1]].head - B[nm[0]].head).normalized(), (B[nm[3]].head - B[nm[1]].head).normalized()))
    ang = np.array([np.arctan2(k[2].dot(f), -k[2].z) for k in keep]); loop = len(frames) > 3 and abs(ang[0] - ang[-1]) < .02; c = ang[:-1] if loop else ang; v = (np.roll(c, -1) - np.roll(c, 1)) if loop else np.gradient(c) if len(c) > 1 else c * 0; v = np.r_[v, v[0]] if loop else v; v = v / (abs(v).max() or 1)
    last = {}
    for t, (P, up, fore), k, near in zip(frames, keep, v, np.broadcast_to(close, len(frames))):
        O, C = P, Matrix.Rotation(np.radians(-sg * near), 3, f); P = {n: C @ O[n] for n in nm if n}; up, fore = C @ up, C @ fore; p = P[nm[3]] @ palm; p = p - fore * p.dot(fore); w = want - Vector((0, 0, want.dot(fore) / min(fore.z, -.35))); w = w - fore * w.dot(fore); r = np.arctan2(p.cross(w).dot(fore), p.dot(w)); new = {}
        for n, ax, s in zip(nm, (up, fore, fore, fore), share):
            if n: new[n] = Matrix.Rotation(r * s, 3, ax) @ P[n]
        new[nm[3]] = Matrix.Rotation(np.radians(trail) * k, 3, left) @ Quaternion().slerp((new[nm[3]] @ along).rotation_difference(fore), .8).to_matrix() @ new[nm[3]]      # the hand hangs in line with the forearm
        def at(b): return new[b.name] if b.name in new else O[b.name] if not b.parent else at(b.parent) @ O[b.parent.name].inverted() @ O[b.name]
        for n in filter(None, nm):
            b = B[n]; q = (((at(b.parent) @ rest(b.parent).inverted() if b.parent else Matrix.Identity(3)) @ rest(b)).inverted() @ new[n]).to_quaternion(); b.rotation_mode = "QUATERNION"
            if n in last and last[n].dot(q) < 0: q.negate()
            last[n] = q.copy(); b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=t)
        if fingers: pose(armature, side, fingers, 1., t, finger_bone)
    sc.frame_set(now)


sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)


def _read(n, size):
    i = bpy.data.images.load(os.path.join(HERE, n)); i.colorspace_settings.name = "Non-Color"; w = i.size[0]; a = np.empty(w * w * 4, "f4"); i.pixels.foreach_get(a); bpy.data.images.remove(i); a = a.reshape(w, w, 4)[..., :3].astype(float); k = w // size
    return a.reshape(size, k, size, k, 3).mean((1, 3)) if k > 1 else np.repeat(np.repeat(a, size // w, 0), size // w, 1) if w < size else a


def _save(a, path):
    h, w = a.shape[:2]; i = bpy.data.images.new("hand", w, h, alpha=False); i.pixels.foreach_set(np.dstack([a if a.ndim == 3 else np.repeat(a[..., None], 3, 2), np.ones((h, w))]).astype("f4").ravel()); i.filepath_raw = os.path.abspath(path); i.file_format = "PNG"; i.save(); bpy.data.images.remove(i)


# palm lines as points on a 1024 picture, top left first: heart, head and life line, finger roots, middle joints, thumb, then on the back: tendons and middle joints
LINES = [[(572, 785), (635, 763), (680, 745), (712, 718)], [(818, 741), (760, 751), (705, 763), (655, 786)], [(812, 752), (752, 782), (716, 825), (702, 880), (708, 930), (726, 958)],
         [(785, 655), (805, 678), (825, 697)], [(703, 645), (722, 646), (740, 642)], [(620, 665), (638, 663), (655, 657)], [(547, 747), (567, 729), (585, 707)],
         [(822, 611), (840, 622), (857, 637)], [(708, 571), (728, 574), (748, 572)], [(602, 610), (618, 608), (635, 602)], [(526, 702), (538, 690), (547, 674)], [(905, 851), (903, 869), (897, 886)],
         [(232, 322), (262, 368), (286, 418)], [(290, 306), (310, 356), (324, 412)], [(354, 288), (362, 340), (364, 394)], [(424, 296), (414, 336), (404, 372)],
         [(119, 262), (131, 256), (138, 244)], [(224, 176), (238, 176), (250, 170)], [(342, 156), (356, 159), (370, 156)], [(460, 212), (471, 219), (483, 222)],
         [(404, 960), (430, 952), (459, 953)], [(410, 974), (432, 967), (457, 968)], [(254, 288), (260, 304), (262, 322)], [(268, 284), (269, 296), (272, 308)], [(320, 270), (324, 284), (324, 302)], [(334, 268), (333, 280), (333, 292)], [(392, 268), (388, 282), (384, 298)]]
# broader shadows: the edge of the thumb pad and the hollow of the palm beside it
PADS = [([(806, 768), (750, 796), (722, 846), (718, 898), (732, 948)], 26), ([(690, 772), (706, 800), (700, 846)], 20)]


def _lines(size, width, L=None):
    k = np.zeros((size, size)); f = size / 1024
    for l in L or LINES:
        P = np.array(l, float)
        for _ in range(3): P = np.concatenate([P[:1], np.stack([P[:-1] * .75 + P[1:] * .25, P[:-1] * .25 + P[1:] * .75], 1).reshape(-1, 2), P[-1:]])
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(t[-1]); u = np.linspace(0, t[-1], n); P = np.stack([np.interp(u, t, P[:, i]) for i in (0, 1)], 1) * f
        for (x, y), v in zip(P, np.linspace(0, 1, n)):
            r = width * f * np.sin(np.pi * np.clip(v, .02, .98)) ** .6 / 2; x0, y0 = int(x - r - 2), int(y - r - 2); w = int(2 * r + 6); Y, X = np.mgrid[y0:y0 + w, x0:x0 + w]; k[Y, X] = np.maximum(k[Y, X], np.clip(r + .5 - np.hypot(X + .5 - x, Y + .5 - y), 0, 1))
    return k[::-1]


def _soft(a, r):
    for ax in (0, 1): a = sum(np.roll(a, i, ax) for i in range(-r, r + 1)) / (2 * r + 1)
    return a


def paint(path=None, skin=(.94, .76, .64), look="lit", shade=None, nail=None, age=.3, light=(.8, -.15, .25), lines=4., size=1024):
    """Colour picture for the hand, 256, 512 or 1024 wide. It fades to exactly `skin` at the wrist edge, so an arm of that colour meets it with no line.
    skin   sRGB 0-1, the colour of the arm at the wrist. shade, nail: sRGB, or None to work them out
    look   "flat" for anime and cel: skin, one shadow tone, nails and thin palm lines. "lit" for realistic: flush, mottling, creases. Use normal.png with it
    age    lit only, 0 smooth to 1 weathered
    light  flat only: where light comes from, as (thumb side, fingertips, back of the hand). lines: palm line width in pixels at 1024, 0 for no lines and no thumb pad shadow
    Returns (colour, roughness) as arrays, bottom row first like Blender pixels."""
    m1, m2, m3 = (_read("mask%d.png" % k, size) for k in (1, 2, 3)); cav, nl, palm = np.moveaxis(m1, 2, 0); fl, mot, fade = np.moveaxis(m2, 2, 0); s = lin(skin); lum = float(s @ [.2126, .7152, .0722]); odd = s[1] >= s[0] or s[2] > s[0]
    inside = m1.max(-1) > .02; cr = np.clip((cav - .5) * 2, 0, 1); e = 1.5 / size * 100
    if look == "flat":
        sh = lin(shade) if shade is not None else s * np.array([.66, .47, .45] if not odd else [.55] * 3); nc = lin(nail) if nail is not None else s * .55 + .45 * np.maximum(s, np.array([.9, .62, .56]) * min(1, lum * 1.7))
        n = m3 * 2 - 1; fg = _read("mask4.png", size)[..., 0]; k = sm(.62 - .05 * e, .62 + .05 * e, -(n @ unit(light)) - .6 * (1 - fg))     # only finger sides turned from the light: a band along the hand reads as a painted stripe
        if lines: k = np.maximum.reduce([k, _lines(size, lines) * .8, *(_lines(size, w, [p]) * .6 for p, w in PADS)])
        nl = _soft(_soft(nl, max(1, size // 200)), max(1, size // 200)); c = s + (sh - s) * k[..., None]
        c = c + (nc - c) * sm(.5 - .06 * e, .5 + .06 * e, nl)[..., None]; rim = sm(.22, .34, nl) * (1 - sm(.44, .54, nl)); c = c + (sh - c) * (rim * .8)[..., None]; rough = np.full(cav.shape, .7)
    else:
        f3 = np.array([1., .55, .5]); pale = s * .5 + .5 * np.maximum(s, np.array([.52, .27, .19]) * (.55 + .45 * min(1, lum / .3)))
        if odd: pale = np.clip(s * 1.45 + .02, 0, 1); f3 = f3 * .5 + .5                               # skin that is not a human colour keeps its own hue
        c = s + (pale - s) * (palm * .75)[..., None]; c = c * (1 + (mot - .5)[..., None] * np.array([.16, .24, .26]) * (.5 + age)); f = fl[..., None] * (.34 + .16 * age); c = c * (1 - f) + c * f3 * 1.12 * f
        cr = cr * (1 - .6 * sm(.02, .3, nl)); hi = np.clip((.5 - cav) * 2, 0, 1); c = c * (1 - (cr * (.55 + .5 * age))[..., None] * np.array([.62, .82, .85])) * (1 + hi[..., None] * .22); n = sm(.35, .75, nl)[..., None]
        nc = lin(nail) if nail is not None else np.clip(s * .5 + np.array([.18, .168, .12]), 0, .8) if odd else np.clip(s * .55 + np.array([.62, .36, .29]) * (.3 + .5 * min(1, lum / .3)), 0, .8)
        c = c * (1 - n) + nc * (1 - np.clip((cav - .5) * 1.2, -.2, .5))[..., None] * n; rough = (.56 + .07 * (mot - .5) - .05 * palm + .08 * cr) * (1 - n[..., 0]) + .34 * n[..., 0]
    if look != "flat": c = s + (c - s) * fade[..., None]
    c[~inside] = s; c = np.clip(srgb(c), 0, 1); rough = np.where(inside, np.clip(rough, 0, 1), .56)
    if path: _save(c, path)
    return c, rough


# thin lines on a flat forearm: (around, up from wrist to elbow). Around runs 0 little finger side, .25 palm side, .5 thumb side, .75 back
ARM_LINES = [[(.21, .82), (.235, .68), (.25, .54)], [(.33, .86), (.325, .74), (.31, .64)], [(.70, .8), (.72, .64), (.735, .5)], [(.80, .72), (.785, .58), (.775, .46)]]


def paint_arm(path=None, skin=(.94, .76, .64), look="lit", shade=None, sleeve=None, age=.3, size=768):
    """Colour picture for the forearm add() makes. It starts at exactly `skin`, where the hand's picture ends.
    sleeve   where a sleeve ends, as a share of wrist to elbow, to put its shadow on the skin below it. None for a bare arm
    flat     a narrow shadow down the little finger side that runs out to a point before the wrist, and thin tendon lines
    Returns (colour, roughness) as arrays, bottom row first."""
    Y, X = np.mgrid[0:size, 0:size]; u, t = (X + .5) / size, SPAN[0] + (SPAN[1] - SPAN[0]) * (Y + .5) / size; s = lin(skin); odd = s[1] >= s[0] or s[2] > s[0]; e = 1. / size; near = lambda a: abs((u - a + .5) % 1 - .5)
    sh = lin(shade) if shade is not None else s * np.array([.66, .47, .45] if not odd else [.55] * 3)
    if look == "flat":
        k = .75 * (1 - sm(-e, e, near(.035) - .085 * sm(.36, .72, t) * (1 + .12 * np.sin(t * 23)))) * sm(.36, .37, t)
        for P in ARM_LINES:
            P = np.array(P); v = np.linspace(0, 1, 120); c = np.stack([(1 - v) ** 2 * P[0, i] + 2 * v * (1 - v) * P[1, i] + v * v * P[2, i] for i in (0, 1)], 1)
            for (a, b), q in zip(c, v): d = np.hypot(near(a), (t - b) * .8); k = np.maximum(k, .6 * (1 - sm(-e, e, d - .0042 * np.sin(np.pi * np.clip(q, .02, .98)) ** .7)))
        if sleeve: k = np.maximum(k, sm(-e, e, t - sleeve + .035 + .012 * np.sin(u * 2 * np.pi * 3) + .006 * np.sin(u * 2 * np.pi * 7)))
        rough = np.full(k.shape, .7); c = s + (sh - s) * k[..., None]
    else:
        g = np.random.default_rng(7); m = sum(np.sin(2 * np.pi * (g.integers(1, 7) * f * u + g.uniform(2, 7) * f * t + g.random())) / f for f in (1, 2, 3) for _ in range(5)); m = m / abs(m).max(); up = sm(.24, .45, t)
        c = s * (1 + (m * .06 * (.5 + age) * up)[..., None] * np.array([.7, 1, 1.05])); c = c * (1 + (.09 * up * np.clip(1 - near(.25) / .2, 0, 1))[..., None] * np.array([.6, 1, 1.1]))
        if sleeve: c = c * (1 - .35 * sm(-.05, .02, t - sleeve)[..., None])
        rough = .56 + .04 * m * up
    c = np.clip(srgb(c), 0, 1)
    if path: _save(c, path)
    return c, rough
