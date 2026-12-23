"""The gentle creatures of worlds 4 and 6. Round pieces melted into one skin, a small skeleton, twelve steps of a two-beat loop as shape keys, and one more: waiting, head down.
All face +y, feet at z = 0. pip(...) = a big chick of down and feathers, 1.75 m. newt(...) = a smooth water creature of living opal, 1.5 m. keys(...) moves them."""
import math
import numpy as np
import bpy
from kit import *
import things, greet


def R3(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def melt(parts, voxel, smooth=6):
    """parts = [(a, b, ra, rb, squash)] -> points, quads of one closed skin."""
    P = []
    for a, b, ra, rb, sq in parts:
        a, b, sq = np.array(a, float), np.array(b, float), np.array(sq, float); v, f = things.blob(16, 20); v = v / np.linalg.norm(v, axis=1, keepdims=True)
        for q in (np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / (min(ra, rb) * .35)))) if np.linalg.norm(b - a) > 1e-4 else [0.0]):
            P.append((v * (ra + (rb - ra) * q) * sq + a + (b - a) * q, f, None, {}))
    V, F, _, _ = join(P); o = mesh("melt", V, F, into=bpy.context.scene.collection); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m = o.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = smooth
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", V); L = np.empty(len(e.loops), np.int32); e.loops.foreach_get("vertex_index", L); F = L.reshape(-1, 4); bpy.data.objects.remove(o); return V.reshape(-1, 3).astype(float), F


class Rig:
    def __init__(s, J, B):
        s.J = {k: np.array(v, float) for k, v in J.items()}; s.B = B

    def solve(s, R, lift):
        g = {}
        for b, (a, e, par, _) in s.B.items():
            L = R.get(b, np.eye(3)); p = s.J[a]
            if par is None:
                g[b] = (L, p + lift - L @ p)
            else:
                P, t = g[par]; Q = P @ L; g[b] = (Q, P @ p + t - Q @ p)
        return g

    def weights(s, V, only=None, sharp=5.0):
        W = np.zeros((len(V), len(s.B)))
        for k, (b, (a, e, _, r)) in enumerate(s.B.items()):
            if only and b not in only:
                continue
            p, q = s.J[a], s.J[e]; d = q - p; u = np.clip(((V - p) @ d) / (d @ d), 0, 1)[:, None]; W[:, k] = (np.linalg.norm(V - p - u * d, axis=1) / r + .05) ** -sharp
        return W / W.sum(1, keepdims=True)

    def skin(s, V, W, g):
        o = np.zeros_like(V)
        for k, b in enumerate(s.B):
            R, t = g[b]; o += W[:, k:k + 1] * (V @ R.T + t)
        return o

    def pose(s, o, V, W, poses):
        """NP steps of the loop as shape keys p0, p1 ..., and "rest": how it stands before it has seen us (poses(None))."""
        o.shape_key_add(name="Basis")
        for k in [*range(NP), None]:
            q = o.shape_key_add(name="rest" if k is None else f"p{k}"); q.slider_min, q.slider_max = -1, 2; q.data.foreach_set("co", s.skin(V, W, s.solve(*poses(None if k is None else k / NP))).astype(np.float32).ravel())


NP = 12


def keys(objs, root, n, best, f0, f1):
    """objs: the meshes of one creature of world n, root: the empty that carries them; best: seconds after we enter at which it is at the top of its leap. It stands with its head down, turns, looks up, crouches and leaps."""
    fr = np.arange(f0 - 1, f1 + 2); ph = greet.phase(n, fr, best, .25) % 1.0 * NP; i = np.floor(ph).astype(int); u = ph - i; r = np.arange(len(fr)); w = np.zeros((len(fr), NP)); up = greet.awake(n, fr, -.46, .06)
    for d, c in ((-1, (-u + 2 * u ** 2 - u ** 3) / 2), (0, (2 - 5 * u ** 2 + 3 * u ** 3) / 2), (1, (u + 4 * u ** 2 - 3 * u ** 3) / 2), (2, (u ** 3 - u ** 2) / 2)):          # a smooth line through the steps
        w[r, (i + d) % NP] += c * up
    for o in objs:
        K = o.data.shape_keys; look.keys(K, 'key_blocks["rest"].value', f0 - 1, 1 - up)
        for k in range(NP):
            look.keys(K, f'key_blocks["p{k}"].value', f0 - 1, w[:, k])
    z = greet.yaw(n, root.location.x, root.location.y, fr); look.keys(root, "rotation_euler", f0 - 1, np.c_[0 * z, 0 * z, z])


def group(W, name, objs, at, face, size):
    e = empty(f"{W.id}_{name}", W.c, at, W.root); e.rotation_euler = (0, 0, math.radians(face)); e.scale = (size,) * 3
    for o in objs:
        W.c.objects.link(o) if o.name not in W.c.objects else None; o.parent = e
    return e


def hop_(ph):
    w = 2 * math.pi * ph; return max(0, math.sin(w)), max(0, -math.sin(w)), w


# ---------------------------------------------------------------- the chick
PIP = Rig(dict(pelvis=(0, 0, .50), mid=(0, 0, .74), chest=(0, 0, 1.0), neck=(0, .01, 1.13), head=(0, .03, 1.22), crown=(0, .03, 1.70), shr=(.25, 0, 1.03), elr=(.60, 0, 1.05), tir=(1.25, 0, 1.02), shl=(-.25, 0, 1.03), ell=(-.60, 0, 1.05), til=(-1.25, 0, 1.02), hir=(.14, 0, .36), anr=(.15, 0, .08), tor=(.16, .2, .03), hil=(-.14, 0, .36), anl=(-.15, 0, .08), tol=(-.16, .2, .03)),
          dict(pelvis=("pelvis", "mid", None, .30), chest=("mid", "chest", "pelvis", .28), neck=("chest", "neck", "chest", .20), head=("head", "crown", "neck", .24), upr=("shr", "elr", "chest", .12), for_=("elr", "tir", "upr", .12), upl=("shl", "ell", "chest", .12), fol=("ell", "til", "upl", .12), ler=("hir", "anr", "pelvis", .10), fer=("anr", "tor", "ler", .06), lel=("hil", "anl", "pelvis", .10), fel=("anl", "tol", "lel", .06)))


def pip_pose(ph, arms=1.0):
    if ph is None:                                          # waiting: wings let down, looking for something at its feet
        R = {"pelvis": R3("x", -6), "chest": R3("x", -9), "neck": R3("x", -8), "head": R3("x", -24) @ R3("y", 9)}
        for s, a, b in ((1, "upr", "for_"), (-1, "upl", "fol")):
            R[a] = R3("y", s * 34) @ R3("z", s * 10); R[b] = R3("y", s * 16)
        return R, np.array([0, 0, -.03])
    h, c, w = hop_(ph); R = {}
    for s, a, b in ((1, "upr", "for_"), (-1, "upl", "fol")):
        R[a] = R3("y", -s * (30 + 24 * h - 14 * c + 5 * math.sin(2 * w + s)) * arms) @ R3("z", s * 14); R[b] = R3("y", -s * (10 + 18 * math.sin(2 * w - .8)) * arms)
    R["pelvis"] = R3("x", -5 * c + 4 * h) @ R3("y", 4 * math.cos(w)); R["chest"] = R3("x", 7 * h - 8 * c); R["neck"] = R3("x", 8); R["head"] = R3("x", 10 + 6 * h - 6 * c) @ R3("y", 7 * math.cos(w)) @ R3("z", 5 * math.sin(w))
    for s, a, b in ((1, "ler", "fer"), (-1, "lel", "fel")):
        R[a] = R3("x", 22 * c - 14 * h) @ R3("y", -s * 10 * h); R[b] = R3("x", -22 * c - 38 * h)
    return R, np.array([0, 0, .36 * h - .10 * c])


_down = {}


def down_tree(W):
    """Down on a moving skin: one soft feather at every point of it, lying along `fl`."""
    if W.id in _down:
        return _down[W.id]
    t = bpy.data.node_groups.new(W.id + "_down", "GeometryNodeTree"); t.is_modifier = True; t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g = G(t); i = g.n("NodeGroupInput"); o = g.n("NodeGroupOutput")
    at = lambda k, kind="FLOAT": g.n("GeometryNodeInputNamedAttribute", {"Name": k}, data_type=kind)[0]
    r = g.n("FunctionNodeAxesToRotation", {0: g.n("GeometryNodeInputNormal")[0], 1: at("fl", "FLOAT_VECTOR")}, primary_axis="Z", secondary_axis="Y")[0]; q = g.n("FunctionNodeAxisAngleToRotation", {"Axis": (1.0, 0, 0), "Angle": at("li")})[0]; r = g.n("FunctionNodeRotateRotation", {"Rotation": r, "Rotate By": q}, rotation_space="LOCAL")[0]
    c = g.n("GeometryNodeCollectionInfo", {"Collection": bpy.data.collections[W.id + "_fluff"], "Separate Children": True, "Reset Children": True}); n = g.n("GeometryNodeInstanceOnPoints", {"Points": i[0], "Instance": c[0], "Pick Instance": True, "Instance Index": at("idx", "INT"), "Rotation": r, "Scale": at("ds")}); j = g.n("GeometryNodeJoinGeometry"); t.links.new(n[0].k, j.n.inputs[0]); t.links.new(i[0].k, j.n.inputs[0]); t.links.new(j[0].k, o.n.inputs[0]); _down[W.id] = t; return t


def pip_parts(W, fluffmat):
    for i in range(4):
        v, f, u, a = things.feather(300 + i, 1, .62, 30, 4, .22, .05 * (i - 1.5), .14, (.55, .95)[i % 2], .0, .7, (64, 30), (-.10, -.22)[i % 2], .006, 2); W.part(mesh(f"{W.id}_fluff{i}", v, f, fluffmat, u, a), "fluff")


def pip(W, name, seed, coat_a, coat_b, throat, wingmat, at, face, size=1.0, arms=1.0, laugh=0.0):
    """laugh 0..1: how far the beak stands open. -> (root, moving objects)"""
    r = rng(seed); one = (1, 1, 1); J = PIP.J; H = np.array([0, .03, 1.42])
    P = [((0, -.02, .56), (0, -.02, .72), .34, .345, (1.05, .96, 1.0)), ((0, 0, .72), (0, .01, 1.02), .335, .25, (1.04, .95, 1)), ((0, 0, 1.0), H, .235, .24, (1.02, .96, 1)), (H, H, .275, .275, (1.06, .94, .98)), (H + [0, .06, -.07], H + [0, .06, -.07], .225, .225, (1.12, .92, .8)), ((0, -.30, .52), (0, -.44, .44), .15, .07, (1.2, 1, .6))]
    for s in (-1, 1):
        P += [((s * .14, 0, .40), (s * .15, .01, .20), .15, .085, one), ((s * .22, 0, 1.0), (s * .40, .01, 1.12), .13, .095, one), ((s * .40, .01, 1.12), (s * .86, .015, 1.20), .095, .070, (1, .75, 1)), ((s * .86, .015, 1.20), (s * 1.26, .015, 1.17), .070, .038, (1, .75, 1))]
    V, F = melt(P, .0235); n = len(V); d = V - H; onh = ss(1.12, 1.24, V[:, 2]); eyes = [H + [s * .104, .212, .040] for s in (-1, 1)]
    # which way the down lies: down the body; on the face it fans out from the eyes and the beak
    fl = np.tile([0, -.15, -1.0], (n, 1)) + np.c_[V[:, 0] * .3, np.zeros(n), np.zeros(n)]; de = np.min([np.linalg.norm(V - e, axis=1) for e in eyes], 0); ne = np.argmin([np.linalg.norm(V - e, axis=1) for e in eyes], 0); fan = unit(V - np.array(eyes)[ne]); facew = ss(.30, .10, de)[:, None] * (d[:, 1] > 0)[:, None]; bk = H + [0, .26, -.045]; db = np.linalg.norm(V - bk, axis=1); fan2 = unit(V - bk); w2 = ss(.20, .09, db)[:, None]
    crest = ss(.16, .26, d[:, 2])[:, None]; fl = fl * (1 - facew) + fan * facew; fl = fl * (1 - w2) + fan2 * w2; fl = fl * (1 - crest) + (np.array([0, -.9, .2]) + r.normal(0, .3, (n, 3))) * crest; fl += r.normal(0, .16, (n, 3))
    ds = (.088 + .055 * ss(1.0, .5, V[:, 2])) * r.gamma(12, 1 / 12, n) * (1 - .62 * np.maximum(facew[:, 0], w2[:, 0])) * (1 + .5 * crest[:, 0]); li = np.radians(r.uniform(12, 40, n)) + (r.random(n) < .12) * .5 * (1 - .4 * facew[:, 0]); ds = np.where(de < .064, 0, ds); ds = np.where(db < .082 + .018 * laugh, 0, ds)
    bib = ss(.24, .10, np.hypot(V[:, 0] * .85, (V[:, 2] - 1.08) * 1.25)) * (V[:, 1] > .05); belly = ss(-.05, .25, V[:, 1]) * ss(1.0, .75, V[:, 2]); a, b, t = map(np.array, (coat_a, coat_b, throat)); c = a + (b - a) * np.clip(belly * .85 + facew[:, 0] * .9 + r.normal(0, .08, n), 0, 1)[:, None]; c = c * (1 - bib[:, None]) + t * bib[:, None]; c = c * r.uniform(.88, 1.1, (n, 1))
    o = mesh(f"{W.id}_{name}_down", V, F, bpy.data.materials[W.id + "_skin"], attrs=dict(fl=fl, ds=ds, li=li, idx=r.integers(0, 4, n), col=np.c_[c, bib])); wt = PIP.weights(V, ("pelvis", "chest", "neck", "head", "ler", "lel"), 4.0); nm = list(PIP.B)
    for s_, a_, b_ in ((1, "upr", "for_"), (-1, "upl", "fol")):                 # the arms turn stiffly with the wings
        k1, k2 = ss(.24, .40, V[:, 0] * s_)[:, None], ss(.42, .74, V[:, 0] * s_)[:, None]; w_ = np.zeros_like(wt); w_[:, nm.index(a_)] = 1 - k2[:, 0]; w_[:, nm.index(b_)] = k2[:, 0]; wt = wt * (1 - k1) + w_ * k1
    fl = np.where(np.abs(V[:, :1]) > .42, np.c_[np.sign(V[:, 0]) * .55, np.zeros(n), np.full(n, -.8)], fl); o.data.attributes["fl"].data.foreach_set("vector", fl.astype(np.float32).ravel()); wt = wt / wt.sum(1, keepdims=True); PIP.pose(o, V, wt, lambda ph: pip_pose(ph, arms)); m = o.modifiers.new("down", "NODES"); m.node_group = down_tree(W)
    # wings of real feathers, hanging from the raised arms
    WV = []; ww = []
    for s in (1, -1):
        v, f, u, at_ = things.wing(410 + seed % 3, 1.55, 12, 44); q = np.stack([s * (v[:, 0] * .98 + .20), v[:, 2] * -1 + .015, v[:, 1] * .95 + 1.03], 1); f = f if s > 0 else f[:, ::-1]; WV.append((q, f, u, at_)); k = ss(.42, .74, np.abs(q[:, 0])); w = np.zeros((len(q), len(PIP.B))); names = list(PIP.B); w[:, names.index("upr" if s > 0 else "upl")] = 1 - k; w[:, names.index("for_" if s > 0 else "fol")] = k; ww.append(w)
    v, f, u, at_ = join(WV); w = mesh(f"{W.id}_{name}_wings", v, f, wingmat, u, at_); PIP.pose(w, v, np.concatenate(ww), lambda ph: pip_pose(ph, arms))
    # eyes, beak, feet
    parts, mi, only = [], [], []

    def put(v, f, k, bone, gaze=None):
        parts.append((v, f, None, dict(gaze=np.zeros(len(v)) if gaze is None else gaze))); mi.append(np.full(len(f), k)); q = np.zeros((len(v), len(PIP.B))); q[:, list(PIP.B).index(bone)] = 1; only.append(q)
    bv, bf = things.blob(40, 48)                                             # the ball's pole points ahead, so the rings of the iris stay round
    for s, e in zip((-1, 1), eyes):                                          # both pupils are turned in a little and up: they look at us
        put(bv * [.078, .056, .082] + e, bf, 0, "head", bv @ unit([-s * .13, 1.0, .10]))
    bv, bf = things.blob(16, 20)
    U = np.linspace(0, 1, 9); A = np.linspace(-1, 1, 13)
    hinge = np.array([0, .232, -.004]); at_beak = H + [0, 0, -.035]
    turn = lambda p, up: (p - hinge) @ R3("x", (16 if up > 0 else -46) * laugh).T + hinge + at_beak
    for up in (1, -1):
        L = .150 if up > 0 else .118; shut = 0 if up > 0 else -.062 * (1 - laugh) - .010 * laugh
        z = up * (.052 * (1 - A[None] ** 2) * (1 - U[:, None] ** 1.5)) - (.035 * U[:, None] ** 2 if up > 0 else -.0105 * U[:, None]) + shut * (.5 + .7 * U[:, None]) * (1 - .55 * A[None] ** 2) + .034 * A[None] ** 2 * (1 - .6 * laugh)
        gx = np.stack([A[None] * (.098 + .012 * laugh) * (1 - U[:, None] ** (1.9 + .5 * laugh)), np.broadcast_to(U[:, None], (9, 13)) * L + .225 - .05 * A[None] ** 2, z], -1).reshape(-1, 3); f = grid_faces(9, 13); put(turn(gx, up), f if up > 0 else f[:, ::-1], 1, "head")
    if laugh > .5:                                                           # the open throat, and a tongue lying in the lower half
        put(bv * [.084, .030, .044] + at_beak + [0, .252, -.030], bf, 2, "head"); put(turn(bv * [.046, .050, .013] + [0, .278, .006], -1), bf, 3, "head")
    else:
        put(bv * [.074, .075, .040] + H + [0, .235, -.064], bf, 2, "head")
    for s, a in ((1, "r"), (-1, "l")):
        an = J["an" + a]; put(*tube([an + [0, -.01, .16], an + [0, -.012, .06], an + [0, .0, .015]], [.030, .026, .034], 8)[:2], 1, "le" + a)
        for q in (-30, 0, 30, 180):
            d2 = R3("z", q) @ np.array([0, 1.0, 0]); l = .17 if q != 180 else .09; tt = np.linspace(0, 1, 6)[:, None]; pp = an + [0, .01, -.055] + d2 * l * tt + np.array([0, 0, .020]) * np.sin(tt * math.pi); v, f, _ = tube(pp, [.027, .024, .026, .022, .020, .007], 8); put(v, f, 1, "fe" + a)
    v, f, _, at_ = join(parts); h = mesh(f"{W.id}_{name}_hard", v, f, [bpy.data.materials[W.id + "_" + k] for k in ("eyeball", "beak", "mouth", "lid")], attrs=at_, mi=np.concatenate(mi)); PIP.pose(h, v, np.concatenate(only), lambda ph: pip_pose(ph, arms))
    e = group(W, name, [o, w, h], at, face, size); return e, [o, w, h]


def pip_mats(W):
    """Skin under the down, eyes, beak."""
    m, g, f = W.mat("skin"); f(g.pbr(g.attr("col", 0), .9))
    m, g, f = W.mat("eyeball"); q = g.attr("gaze"); p = g.own(); ray = g.noise(p, 60.0, 3); c = g.ramp(q + (ray - .5) * .05, [(0, lin("#fff4e6")), (.60, lin("#fff1e0")), (.66, lin("#3a1a08")), (.74, lin("#a3560f")), (.86, lin("#e79a2c")), (.895, lin("#120806")), (1, lin("#0a0505"))]); f(g.pbr(c, .05, Coat_Weight=1.0, Coat_Roughness=.01, Specular_IOR_Level=.7))
    m, g, f = W.mat("beak"); p = g.own(); n = g.noise(p, 30.0, 5); f(g.pbr(g.mix(lin("#ff9a2e"), lin("#ffc46a"), n), .34, g.bump(n, .15, .004), Subsurface_Weight=.25, Subsurface_Radius=(.03, .012, .006), Coat_Weight=.3))
    m, g, f = W.mat("mouth"); f(g.pbr(lin("#5a0f1c"), .35, Subsurface_Weight=.2, Subsurface_Radius=(.02, .006, .004), Coat_Weight=.3)); m, g, f = W.mat("lid"); f(g.pbr(lin("#ff8f98"), .32, Subsurface_Weight=.3, Subsurface_Radius=(.02, .006, .004), Coat_Weight=.6))


CREAMY = lin("#ffe2cc")


# ---------------------------------------------------------------- the water creature
NEWT = Rig(dict(pelvis=(0, 0, .42), mid=(0, 0, .62), chest=(0, 0, .86), neck=(0, 0, 1.0), head=(0, .02, 1.06), crown=(0, .06, 1.45), shr=(.15, 0, .93), elr=(.36, 0, .90), wrr=(.56, .01, .88), har=(.70, .02, .87), shl=(-.15, 0, .93), ell=(-.36, 0, .90), wrl=(-.56, .01, .88), hal=(-.70, .02, .87), hir=(.12, 0, .38), knr=(.19, .07, .21), anr=(.18, 0, .06), tor=(.21, .17, .02), hil=(-.12, 0, .38), knl=(-.19, .07, .21), anl=(-.18, 0, .06), tol=(-.21, .17, .02), t1=(0, -.14, .34), t2=(0, -.46, .17), t3=(0, -.86, .12), t4=(0, -1.25, .22)),
           dict(pelvis=("pelvis", "mid", None, .20), chest=("mid", "chest", "pelvis", .19), neck=("chest", "neck", "chest", .14), head=("head", "crown", "neck", .22), upr=("shr", "elr", "chest", .055), for_=("elr", "wrr", "upr", .05), har=("wrr", "har", "for_", .05), upl=("shl", "ell", "chest", .055), fol=("ell", "wrl", "upl", .05), hal=("wrl", "hal", "fol", .05), thr=("hir", "knr", "pelvis", .08), shr=("knr", "anr", "thr", .055), fer=("anr", "tor", "shr", .05), thl=("hil", "knl", "pelvis", .08), shl=("knl", "anl", "thl", .055), fel=("anl", "tol", "shl", .05), ta1=("t1", "t2", "pelvis", .13), ta2=("t2", "t3", "ta1", .10), ta3=("t3", "t4", "ta2", .07)))


def newt_pose(ph, kind="jump"):
    if ph is None:                                          # waiting: arms low, head down over the water, the tail hangs
        R = {"pelvis": R3("x", -7), "chest": R3("x", -10), "neck": R3("x", -7), "head": R3("x", -20) @ R3("y", 8), "ta1": R3("z", 8), "ta2": R3("z", 10)}
        for s, a in ((1, "r"), (-1, "l")):
            R["up" + a] = R3("y", s * 40) @ R3("z", s * 12); R["for_" if a == "r" else "fol"] = R3("y", s * 14) @ R3("z", s * 20); R["th" + a] = R3("x", 14); R["sh" + a] = R3("x", -26); R["fe" + a] = R3("x", 12)
        return R, np.array([0, 0, -.03])
    h, c, w = hop_(ph); R = {}
    for s, a in ((1, "r"), (-1, "l")):
        up = (34 + 20 * h - 12 * c + 6 * math.sin(2 * w + s)) if kind == "jump" else 80 + 5 * h; R["up" + a] = R3("y", -s * up) @ R3("z", s * 8); R["for_" if a == "r" else "fol"] = R3("y", -s * ((16 + 16 * math.sin(2 * w + 1.4 * s)) if kind == "jump" else 6)); R["ha" + a] = R3("y", -s * ((6 + 20 * math.sin(2 * w + .5 * s)) if kind == "jump" else -10))
        R["th" + a] = R3("x", 34 * c - 6 * h) @ R3("y", -s * 8 * h); R["sh" + a] = R3("x", -58 * c - 10 * h); R["fe" + a] = R3("x", 24 * c - 34 * h)
    R["pelvis"] = R3("x", -7 * c + 5 * h) @ R3("y", 5 * math.cos(w)); R["chest"] = R3("x", 8 * h - 4 * c) @ R3("y", 4 * math.sin(w)); R["neck"] = R3("x", 7); R["head"] = R3("x", 8 + 5 * h - 4 * c) @ R3("y", 8 * math.cos(w))
    R["ta1"] = R3("z", 16 * math.sin(w)) @ R3("x", -10 * h); R["ta2"] = R3("z", 22 * math.sin(w - .9)); R["ta3"] = R3("z", 26 * math.sin(w - 1.8)); return R, np.array([0, 0, .30 * h - .09 * c])


_newt = {}


def newt_shape():
    if _newt:
        return _newt["v"], _newt["f"]
    J = NEWT.J; one = (1, 1, 1); H = np.array([0, .06, 1.235])
    P = [((0, .0, .42), J["mid"], .200, .220, (1.06, 1.0, 1)), (J["mid"], J["chest"], .215, .160, (1.06, .96, 1)), (J["chest"], (0, .01, 1.08), .150, .125, one), (H, H, .20, .20, (1.24, .95, .80)), (H + [0, .10, -.030], H + [0, .10, -.030], .150, .150, (1.26, .90, .72)), (H + [-.12, .07, -.045], H + [.12, .07, -.045], .085, .085, (1, 1, .85)), (H + [0, -.06, .02], H + [0, -.06, .02], .17, .17, (1.1, 1, .9)), ((0, -.10, .36), J["t2"], .135, .078, (.85, 1, 1)), (J["t2"], J["t3"], .078, .048, (.75, 1, 1.15)), (J["t3"], J["t4"], .048, .016, (.6, 1, 1.3))]
    for s, a in ((1, "r"), (-1, "l")):
        P += [(J["sh" + a], J["el" + a], .056, .044, one), (J["el" + a], J["wr" + a], .046, .034, one), (J["wr" + a], J["wr" + a] + [s * .055, .005, 0], .036, .040, (1, .62, 1)), (J["hi" + a], J["kn" + a], .098, .066, one), (J["kn" + a], J["an" + a], .062, .044, one), (J["an" + a], J["to" + a] - [0, .05, 0], .046, .040, (1.25, 1, .62)), (H + [s * .165, .115, .062], H + [s * .165, .115, .062], .046, .046, one)]
        for k in range(4):
            q = math.radians(-46 + 31 * k); p = J["wr" + a] + [s * .062, .005, 0]; d = np.array([s * math.cos(q), .05, math.sin(q)]); P.append((p, p + d * (.095 if k in (1, 2) else .075), .0175, .0185, one))
        for k in range(4):
            q = math.radians(-36 + 24 * k); p = J["to" + a] - [0, .05, 0]; P.append((p, p + np.array([math.sin(q) * .5, math.cos(q), 0]) * .10, .021, .020, (1, 1, .7)))
    V, F = melt(P, .0105, 5); _newt.update(v=V, f=F); return V, F


def newt(W, name, seed, tint, gill, at, face, size=1.0, kind="jump"):
    r = rng(seed); V, F = newt_shape(); V = V.copy(); H = np.array([0, .06, 1.235]); n = len(V)
    # the wide laughing mouth: pushed into the snout
    x = V[:, 0] / .185; front = V[:, 1] > .10; top = 1.196 + .052 * x ** 2; low = top - .086 * np.maximum(1 - x ** 2, 0) - .004; z = V[:, 2]; ins = np.minimum(ss(.0, .016, top - z), ss(.0, .016, z - low)) * (np.abs(x) < 1) * front; lipz = np.exp(-((z - top - .012) / .012) ** 2) * (np.abs(x) < 1.08) * front; V[:, 1] -= ins * .070 * (1 - x ** 2).clip(0) ** .5; V[:, 1] += lipz * .008
    o = mesh(f"{W.id}_{name}_skin", V, F, bpy.data.materials[W.id + "_newt"], attrs=dict(mouth=ins, rest=V, tint=np.tile([*tint, 1.0], (n, 1)))); wt = NEWT.weights(V, None, 5.0); PO = lambda ph: newt_pose(ph, kind); NEWT.pose(o, V, wt, PO)
    parts, mi, ow = [], [], []

    def put(v, f, k, w, u=None, a=None):
        parts.append((v, f, u, dict(t=(a or {}).get("t", np.zeros(len(v))), r=(a or {}).get("r", np.zeros(len(v)))))); mi.append(np.full(len(f), k)); ow.append(w)
    names = list(NEWT.B); hd = lambda m: np.eye(len(names))[np.full(m, names.index("head"))]; bv, bf = things.blob(14, 18)
    for s in (-1, 1):
        put(bv * .040 + H + [s * .180, .138, .070], bf, 0, hd(len(bv)))
        for k in range(3):                                   # feathery gills
            v, f, u, a = things.feather(500 + k + seed, 1, .52, 30, 4, .10, .10, .1, .55, .10, .8, (60, 30), 0, .045, 2); L = (.40, .44, .36)[k] * r.uniform(.92, 1.08); up = np.array([s * (.95 - .25 * k), -.35, .25 + .42 * k]); up /= np.linalg.norm(up); nrm = unit(np.array([0, 1.0, .1]) - up * up[1]); xx = np.cross(up, nrm); q = v[:, :1] * xx + v[:, 1:2] * up + v[:, 2:] * nrm; put(q * L + H + [s * .185, -.055, -.02 + .062 * k], f, 1, hd(len(v)), u, a)
    # the fin along back and tail
    t = np.linspace(0, 1, 40); path = np.array([(0, -.13, 1.0), (0, -.20, .78), (0, -.21, .55), (0, -.24, .40), J_("t2") + [0, 0, .06], J_("t3") + [0, 0, .04], J_("t4")]); q = np.stack([np.interp(t, np.linspace(0, 1, 7), path[:, k]) for k in range(3)], 1); tn = unit(np.gradient(q, axis=0)); out = unit(np.cross(np.broadcast_to([1.0, 0, 0], tn.shape), tn)); out = np.where(out[:, 1:2] * 0 + (out @ np.array([0, -1, .6]))[:, None] < 0, -out, out); hh = .02 + .13 * np.sin(np.clip(t * 1.02, 0, 1) * math.pi) ** .7 * (.6 + .6 * t); rows = np.linspace(-.25, 1, 5); v = (q[:, None] + out[:, None] * (hh[:, None] * rows[None])[..., None] + np.array([1.0, 0, 0]) * (.012 * np.sin(t * 60)[:, None] * rows[None] ** 2)[..., None]).reshape(-1, 3); put(v, grid_faces(40, 5), 1, NEWT.weights(v, ("pelvis", "chest", "ta1", "ta2", "ta3"), 5), np.c_[np.full(len(v), .5), np.tile(rows, 40)], dict(t=np.tile(rows.clip(0), 40), r=np.full(len(v), .5)))
    v, f, u, a = join(parts); a["tint"] = np.tile([*gill, 1.0], (len(v), 1)); a["tint"][-len(parts[-1][0]):, :3] = np.array(tint[:3]) * .7 + np.array(gill[:3]) * .08 + .20; h = mesh(f"{W.id}_{name}_gills", v, f, [bpy.data.materials[W.id + "_eyeball"], bpy.data.materials[W.id + "_gill"]], u, a, mi=np.concatenate(mi)); NEWT.pose(h, v, np.concatenate(ow), PO)
    e = group(W, name, [o, h], at, face, size); return e, [o, h]


def J_(k):
    return NEWT.J[k]


def newt_mats(W, fire):
    m, g, f = W.mat("eyeball"); f(g.pbr(lin("#160a10"), .03, Coat_Weight=1.0, Coat_Roughness=.01, Specular_IOR_Level=.8))
    m, g, f = W.mat("newt"); P = g.attr("rest", 1); mo = g.attr("mouth"); ti = g.attr("tint", 0); V, Nn = g.view(), g.normal(); col, amt = fire(g, P * 1.0, V, Nn, ((.02, .22, 1.0), (.06, .6, .8)), (.44, .82)); freck = g.step(.62, .70, g.noise(P, 26.0, 3)) * g.step(.45, .6, g.noise(P, 4.0, 2)); vein = g.step(.05, .0, g.abs(g.noise(P + g.noise3(P, 6.0, 2) * .1, 7.0, 4) - .5)); belly = g.step(.02, .16, P.y) * g.step(1.05, .8, P.z)
    c = g.mix(ti, lin("#fff0e6"), belly * .42); c = g.mix(c, c * (.96, .62, .66), vein * .30 + freck * .45); c = g.mix(c, lin("#c23a52"), mo * .95); nrm = g.bump(g.noise(P, 90.0, 3) + g.noise(P, 18.0, 3) * 1.4, .10, .004); k = amt * .34 * (1.0 - mo)
    f(g.plus(g.pbr(g.mix(c * .86, col * .6, k), .30, nrm, Subsurface_Weight=.55, Subsurface_Radius=(.10, .045, .03), Subsurface_Scale=.8, Coat_Weight=.9, Coat_Roughness=.05), g.glow(g.scale(col, k * .20), 1.0)))
    m, g, f = W.mat("gill"); ti = g.attr("tint", 0); t = g.attr("t"); c = g.mix(ti, lin("#ffd9d0"), t * .5); f(g.blend(g.pbr(c, .35, Coat_Weight=.5, Subsurface_Weight=0.0), g.through(c * 1.3), .5))
