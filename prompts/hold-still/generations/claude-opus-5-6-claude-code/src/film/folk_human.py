"""People for Hold Still, plain numpy. MakeHuman base mesh and targets (CC0) + community clothes (CC0/CC-BY).
h = Human(gender=1, age=.6, muscle=.6, weight=.5, height=1.76, race=(1,0,0), face={...}, seed=3); h.pose({...}); h.v posed body points. Metres, +Z up, rest pose faces -Y, x>0 = the person's left."""
import numpy as np, os, gzip, json, glob, re
R = "/root/work/holdstill/folk/mh"; D = R + "/mpfb/mpfb2-master/src/mpfb/data"; _c = {}


def rot(ax, a):
    c, s = np.cos(a), np.sin(a); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)


def E(x=0, y=0, z=0):
    """degrees; turns about x (nod forward = +), then y, then z"""
    return rot("z", np.radians(z)) @ rot("y", np.radians(y)) @ rot("x", np.radians(x))


def axang(ax, a):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def swing(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b
    if c < -.99999: return axang([0, 0, 1], np.pi)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def logm(R_):
    c = np.clip((np.trace(R_) - 1) / 2, -1, 1); a = np.arccos(c)
    if a < 1e-6: return np.zeros(3)
    return a / (2 * np.sin(a) + 1e-12) * np.array([R_[2, 1] - R_[1, 2], R_[0, 2] - R_[2, 0], R_[1, 0] - R_[0, 1]])


def expm(w):
    a = np.linalg.norm(w); return np.eye(3) if a < 1e-9 else axang(w / a, a)


def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def read_obj(f, groups=None):
    V, VT, F, FT, G, M = [], [], [], [], [], []; g = m = ""
    for l in open(f, encoding="utf8", errors="ignore"):
        if l[:2] == "v ": V.append([float(x) for x in l.split()[1:4]])
        elif l[:3] == "vt ": VT.append([float(x) for x in l.split()[1:3]])
        elif l[:2] == "g ": g = l[2:].strip()
        elif l[:7] == "usemtl ": m = l[7:].strip()
        elif l[:2] == "f ":
            p = [q.split("/") for q in l.split()[1:]]; F.append([int(q[0]) - 1 for q in p]); FT.append([int(q[1]) - 1 if len(q) > 1 and q[1] else 0 for q in p]); G.append(g); M.append(m)
    return np.array(V), np.array(VT) if VT else np.zeros((1, 2)), F, FT, G, M


def base():
    if "base" not in _c:
        V, VT, F, FT, G, _ = read_obj(D + "/3dobjs/base.obj"); vg = json.load(open(D + "/mesh_metadata/basemesh_vertex_groups.json")); rg = json.load(open(D + "/rigs/standard/rig.game_engine.json")); wt = json.load(open(D + "/rigs/standard/weights.game_engine.json"))["weights"]
        names = []; todo = list(rg)
        while todo:
            for n in list(todo):
                if not rg[n]["parent"] or rg[n]["parent"] in names: names.append(n); todo.remove(n)
        par = [names.index(rg[n]["parent"]) if rg[n]["parent"] else -1 for n in names]; W = np.zeros((len(V), len(names)), np.float32)
        for i, n in enumerate(names):
            for a, b in wt.get(n, []): W[a, i] = b
        s = W.sum(1); W[s > 0] /= s[s > 0][:, None]; body = [i for i, g in enumerate(G) if g == "body"]
        J = lambda q: (np.concatenate([np.arange(a, b + 1) for a, b in vg[q["cube_name"]]]) if q["strategy"] == "CUBE" else np.array(q["vertex_indices"] if "vertex_indices" in q else [q["vertex_index"]]))
        _c["base"] = dict(V=V, VT=VT, F=F, FT=FT, G=G, vg=vg, names=names, par=par, W=W, body=body, jh=[J(rg[n]["head"]) for n in names], jt=[J(rg[n]["tail"]) for n in names])
        sc = json.load(gzip.open(D + "/uv_layers/scalp_solid.json.gz")); _c["base"]["scalp"] = np.array(sorted({int(v) for f in sc.values() for v in f}))
    return _c["base"]


def target(p):
    if p not in _c:
        f = D + "/targets/" + p + ".target.gz"; I, X = [], []
        for l in gzip.open(f, "rt"):
            q = l.split()
            if len(q) == 4 and q[0][0] != "#": I.append(int(q[0])); X.append([float(x) for x in q[1:]])
        _c[p] = (np.array(I, int), np.array(X, float).reshape(-1, 3))
    return _c[p]


FACE = {"head": "age-incr fat-decr fat-incr oval rectangular round square triangular invertedtriangular diamond scale-horiz-incr scale-horiz-decr scale-depth-incr scale-vert-incr scale-vert-decr".split(), "nose": "hump-incr hump-decr curve-convex curve-concave width1-incr width2-incr width3-incr width3-decr volume-incr volume-decr point-down point-up scale-vert-incr scale-depth-incr flaring-incr greek-incr".split(),
        "chin": "prominent-incr prominent-decr width-incr width-decr height-incr height-decr cleft-incr bones-incr triangle".split(), "mouth": "scale-horiz-incr scale-horiz-decr angles-down upperlip-volume-decr lowerlip-volume-incr trans-up trans-down laugh-lines-in".split(), "forehead": "scale-vert-incr scale-vert-decr trans-forward trans-backward".split()}


class Human:
    def __init__(s, gender=1., age=.55, muscle=.6, weight=.5, height=1.76, ideal=.6, race=(1, 0, 0), face=None, seed=0, wild=.55, squint=.6):
        """age: .1875 child of 12, .5 = 25 years, 1 = 90 years; weight/muscle 0..1; race = caucasian, african, asian parts"""
        b = base(); s.b = b; v = b["V"].copy(); race = np.array(race, float) / sum(race); s.gender = gender
        A = [("child", "young", (age - .1875) / .3125)] if age < .5 else [("young", "old", (age - .5) * 2)]
        ag = {A[0][0]: 1 - A[0][2], A[0][1]: A[0][2]} if age >= .1875 else {"baby": 1 - age / .1875, "child": age / .1875}
        two = lambda x, n: {("min" + n): 1 - 2 * x, ("average" + n): 2 * x} if x < .5 else {("average" + n): 2 - 2 * x, ("max" + n): 2 * x - 1}
        mu, we, ge = two(muscle, "muscle"), two(weight, "weight"), {"male": gender, "female": 1 - gender}
        def add(p, w):
            if abs(w) > 1e-3: i, x = target(p); v[i] += x * w
        for g, wg in ge.items():
            for a, wa in ag.items():
                for r, wr in zip(("caucasian", "african", "asian"), race): add(f"macrodetails/{r}-{g}-{a}", wg * wa * wr)
                for m, wm in mu.items():
                    for w, ww in we.items():
                        k = wg * wa * wm * ww
                        if k < 1e-3: continue
                        add(f"macrodetails/universal-{g}-{a}-{m}-{w}", k)
                        try: add(f"macrodetails/proportions/{g}-{a}-{m}-{w}-" + ("idealproportions" if ideal >= .5 else "uncommonproportions"), k * abs(ideal - .5) * 2)
                        except FileNotFoundError: pass
        r = np.random.default_rng(seed)
        for part, L in FACE.items():
            for t in r.permutation(L)[:4 if part in ("head", "nose") else 3]: add(f"{part}/{part}-{t}", abs(r.normal()) * wild * (.5 if part == "head" else .75))
        for t, w in (face or {}).items():                                # "part/name", a * stands for both sides, the name of the part may be left out: "cheek/*bones-incr"
            p_, n_ = t.split("/")
            if p_ == "x":                                                # "x/eyebrows-*-down": a movement of the face, * stands for both sides
                for q in (("left", "right") if "*" in n_ else ("",)): add("expression/units/caucasian/" + n_.replace("*", q), w)
                continue
            for q in ("lr" if "*" in n_ else " "): add(f"{p_}/" + (f"{q}-{p_.rstrip('s')}-{n_[1:]}" if "*" in n_ else n_ if n_.startswith((p_, "measure")) else f"{p_}-{n_}"), w)
        for q in "lr":                                                   # narrowed eyes: nobody stares in daylight
            for t in ("height1", "height2", "height3"): add(f"eyes/{q}-eye-{t}-decr", squint)
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); bz = v[:13380]; k = height / (bz[:, 2].max() - bz[:, 2].min()); v = v * k; v[:, 2] -= v[:13380, 2].min(); s.k = k
        s.v0 = v; s.J = np.array([v[i].mean(0) for i in b["jh"]]); s.T = np.array([v[i].mean(0) for i in b["jt"]]); s.N = b["names"]; s.par = b["par"]; s.I = {n: i for i, n in enumerate(s.N)}; s.L = [np.eye(3)] * len(s.N); s.root = np.zeros(3); s.hands = {}; s.fk()

    # ---- posing: every bone gets a turn L (in the rest axes, about its head, relative to its parent) -------------
    def fk(s):
        n = len(s.N); s.G = [None] * n; s.P = np.zeros((n, 3))
        for i in range(n):
            p = s.par[i]
            if p < 0: s.G[i] = s.L[i]; s.P[i] = s.J[i] + s.root
            else: s.G[i] = s.G[p] @ s.L[i]; s.P[i] = s.G[p] @ (s.J[i] - s.J[p]) + s.P[p]
        return s

    def set(s, **kw):
        for n, m in kw.items(): s.L = list(s.L); s.L[s.I[n]] = m if hasattr(m, "shape") else E(*m)
        return s.fk()

    def glob(s, n, G):
        """give bone n this world turn"""
        i = s.I[n]; p = s.par[i]; s.L = list(s.L); s.L[i] = (s.G[p].T if p >= 0 else np.eye(3)) @ G; s.fk()

    def limb(s, up, lo, end, tg, pole, soft=.995):
        """two-bone reach: joint `end` goes to tg, the middle joint points towards pole (a direction)"""
        a, b, c = s.I[up], s.I[lo], s.I[end]; S = s.P[a].copy(); l1, l2 = np.linalg.norm(s.J[b] - s.J[a]), np.linalg.norm(s.J[c] - s.J[b]); d = np.asarray(tg, float) - S; L = np.linalg.norm(d); s.reach = L / (l1 + l2); L = min(L, (l1 + l2) * soft); d = unit(d)
        x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(l1 * l1 - x * x, 0)); p = np.asarray(pole, float); p = unit(p - d * (p @ d)); el = S + d * x + p * h; wr = S + d * L
        def frame(u, w): u = unit(u); w = unit(w - u * (w @ u)); return np.stack([u, w, np.cross(u, w)], 1)
        # bend plane of the rest limb: use rest elbow direction (arms: backwards, legs: forwards)
        r1, r2 = s.J[b] - s.J[a], s.J[c] - s.J[b]; back = np.array([0, 1., 0]) if up.startswith("upper") else np.array([0, -1., 0]); s.glob(up, frame(el - S, p) @ frame(r1, back).T); s.glob(lo, frame(wr - el, p) @ frame(r2, back).T); return s

    def hand(s, side, fingers, palm, twist=.55):
        """hand: direction of the fingers, direction the palm looks. Part of the turn goes into the forearm like the real two bones do"""
        q = "_" + side; w = s.J[s.I["hand" + q]]; f0 = unit(s.J[s.I["middle_01" + q]] - w); n0 = unit(np.cross(s.J[s.I["index_01" + q]] - w, s.J[s.I["pinky_01" + q]] - w)) * (1 if side == "r" else -1)
        s.palm0 = getattr(s, "palm0", {}); s.palm0[side] = n0; fr = lambda f, n: (lambda f, n: np.stack([f, n, np.cross(f, n)], 1))(unit(f), unit(n - unit(f) * (n @ unit(f))))
        G = fr(np.asarray(fingers, float), np.asarray(palm, float)) @ fr(f0, n0).T; lo = s.I["lowerarm" + q]; ax = unit(s.P[s.I["hand" + q]] - s.P[lo]); rel = G @ s.G[lo].T; w_ = logm(rel); tw = (w_ @ ax) * twist; s.glob("lowerarm" + q, axang(ax, tw) @ s.G[lo]); s.glob("hand" + q, G); return s

    def curl(s, side, amt, thumb=.4, spread=0.):
        """amt 0..1 or 4 numbers (index..pinky): 1 = fist"""
        q = "_" + side; amt = np.broadcast_to(np.asarray(amt, float), (4,)); w = s.J[s.I["hand" + q]]; n0 = unit(np.cross(s.J[s.I["index_01" + q]] - w, s.J[s.I["pinky_01" + q]] - w)) * (1 if side == "r" else -1); s.L = list(s.L)
        for f, a in zip(("index", "middle", "ring", "pinky"), amt):
            d = unit(s.J[s.I[f + "_02" + q]] - s.J[s.I[f + "_01" + q]]); ax = np.cross(d, n0)
            for j, k in ((1, 78), (2, 95), (3, 62)): s.L[s.I[f"{f}_0{j}{q}"]] = axang(ax, np.radians(k * a))
        d = unit(s.J[s.I["thumb_02" + q]] - s.J[s.I["thumb_01" + q]]); idx = unit(s.J[s.I["pinky_01" + q]] - s.J[s.I["index_01" + q]]); ax = np.cross(d, unit(n0 * .6 + idx * .8))
        for j, k in ((1, 28), (2, 42), (3, 45)): s.L[s.I[f"thumb_0{j}{q}"]] = axang(ax, np.radians(k * thumb))
        return s.fk()

    def mats(s, t=1.0):
        """bone matrices (n, 3, 4); t < 1: part of the way from the rest pose"""
        if t < 1:
            L, r = s.L, s.root; s.L = [expm(logm(m) * t) for m in L]; s.root = r * t; s.fk(); A = s.mats(); s.L, s.root = L, r; s.fk(); return A
        return np.stack([np.c_[g, p - g @ j] for g, p, j in zip(s.G, s.P, s.J)])

    def skin(s, v, W, t=1.0): A = s.mats(t); q = np.einsum("nb,bij->nij", W, A); return np.einsum("nij,nj->ni", q[..., :3], v) + q[..., 3]

    def body(s, t=1.0): return s.skin(s.v0, s.b["W"], t)


class Cloth:
    """a MakeHuman garment on one person: rest points, faces, uvs, weights"""
    def __init__(s, name, h, loose=0.0):
        d = [p for p in glob.glob(R + "/*/clothes/" + name) + glob.glob(R + "/*/hair/" + name)][0]; f = [x for x in glob.glob(d + "/*.mhclo")][0]; base_ = base(); B = h.v0 / h.k; mh = np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1)      # back in MakeHuman's own axes and decimetres
        sc = np.ones(3); rows = []; mode = None; s.hide = []; obj = None; s.mat = None
        for l in open(f, encoding="utf8", errors="ignore"):
            q = l.split()
            if not q or q[0][0] == "#": continue
            if q[0] in ("x_scale", "y_scale", "z_scale"): a = "xyz".index(q[0][0]); sc[a] = abs(mh[int(q[1]), a] - mh[int(q[2]), a]) / float(q[3])
            elif q[0] == "obj_file": obj = q[1]
            elif q[0] == "material": s.mat = os.path.join(d, " ".join(q[1:]))
            elif q[0] in ("verts", "vertices"): mode = "v"
            elif q[0] == "delete_verts": mode = "d"
            elif mode == "v" and re.match(r"^-?\d", q[0]):
                if len(q) == 1: rows.append([int(q[0])] * 3 + [1, 0, 0, 0, 0, 0])
                else: rows.append([int(x) for x in q[:3]] + [float(x) for x in q[3:9]])
            elif mode == "d":
                t = l.replace("-", " - ").split(); i = 0
                while i < len(t):
                    if i + 2 < len(t) and t[i + 1] == "-": s.hide += list(range(int(t[i]), int(t[i + 2]) + 1)); i += 3
                    else: s.hide.append(int(t[i])); i += 1
            elif mode == "v": mode = None
        r = np.array(rows, float); I = r[:, :3].astype(int); w = r[:, 3:6]; v = np.einsum("nk,nkd->nd", w, mh[I]) + r[:, 6:9] * sc; s.v0 = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * h.k
        _, s.vt, s.F, s.FT, s.G, s.M = read_obj(os.path.join(d, obj)); s.W = np.einsum("nk,nkb->nb", np.clip(w, 0, None), h.b["W"][I]); x = s.W.sum(1, keepdims=True); s.W = np.where(x > 1e-6, s.W / np.maximum(x, 1e-9), 0); s.name = name; s.dir = d; s.I3 = I


def normals(v, F):
    n = np.zeros_like(v); T = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); c = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]])
    for k in range(3): np.add.at(n, T[:, k], c)
    return unit(n)


def islands(n, F):
    p = np.arange(n)
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for f in F:
        r = find(f[0])
        for x in f[1:]: p[find(x)] = r
    return np.array([find(i) for i in range(n)])
