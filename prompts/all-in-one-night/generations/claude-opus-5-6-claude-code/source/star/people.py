"""parent and child from the CC0 body of Blender Studio (human base meshes 1.4.1), own bones, own cloths, own hair. Moves are baked as absolute shape keys, 10 a second."""
from room import *
BODY = R0 + "dl/hbm/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"; rp = np.random.default_rng(23)
J = dict(pelvis=((0, .02, .90), (0, .02, 1.0), None), spine=((0, .02, 1.0), (0, .02, 1.14), "pelvis"), chest=((0, .02, 1.14), (0, .03, 1.38), "spine"), neck=((0, .03, 1.38), (0, -.01, 1.48), "chest"), head=((0, -.01, 1.48), (0, -.03, 1.69), "neck"))
for s_, x in (("L", 1), ("R", -1)):
    J.update({f"clav.{s_}": ((x * .02, .02, 1.355), (x * .165, .03, 1.335), "chest"), f"uarm.{s_}": ((x * .165, .03, 1.335), (x * .285, .01, 1.08), f"clav.{s_}"), f"farm.{s_}": ((x * .285, .01, 1.08), (x * .375, -.055, .86), f"uarm.{s_}"), f"hand.{s_}": ((x * .375, -.055, .86), (x * .425, -.12, .73), f"farm.{s_}"),
              f"thigh.{s_}": ((x * .095, 0, .88), (x * .145, .015, .47), "pelvis"), f"shin.{s_}": ((x * .145, .015, .47), (x * .165, .055, .08), f"thigh.{s_}"), f"foot.{s_}": ((x * .165, .055, .08), (x * .20, -.08, .02), f"shin.{s_}")})
BN = list(J); HD = {b: np.array(J[b][0], float) for b in BN}; TL = {b: np.array(J[b][1], float) for b in BN}; PAR = {b: J[b][2] for b in BN}
FT = dict(f1=((.421, -.127, .820), (.421, -.169, .743)), f2=((.422, -.106, .807), (.434, -.145, .719)), f3=((.428, -.083, .799), (.428, -.115, .714)), f4=((.419, -.064, .791), (.426, -.064, .722)), th=((.371, -.105, .846), (.372, -.175, .804)))   # knuckle and tip of every finger, left hand
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12); DR = {b: unit(TL[b] - HD[b]) for b in BN}
FB = [f"{f}{p}.{sd}" for sd in "LR" for f in FT for p in "abc"]; PALM = unit((-.901, .118, -.418)); CUTS = dict(th=(0, .40, .70, 1.0)); FLEX = {}
for f, (a, b) in FT.items():
    a, b = np.array(a), np.array(b); c = CUTS.get(f, (0, .45, .73, 1.0))
    for sd, m in (("L", np.array([1, 1, 1.0])), ("R", np.array([-1, 1, 1.0]))):
        d = unit((b - a) * m); pl = PALM * m; pl = pl if f != "th" else unit(np.array([-.35, .10, -.90]) * m)       # the thumb folds across the palm
        for i, p in enumerate("abc"): k = f"{f}{p}.{sd}"; HD[k] = (a + (b - a) * c[i]) * m; TL[k] = (a + (b - a) * c[i + 1]) * m; DR[k] = d; PAR[k] = f"hand.{sd}" if i == 0 else f"{f}{'abc'[i - 1]}.{sd}"; FLEX[k] = unit(np.cross(d, pl))
for sd, m in (("L", 1), ("R", -1)): k = "toe." + sd; HD[k] = np.array([m * .196, -.072, .022]); TL[k] = np.array([m * .205, -.13, .018]); DR[k] = unit(TL[k] - HD[k]); PAR[k] = "foot." + sd; FB.append(k)
def turn(axis, a): x, y, z = unit(axis); c, s_, t = math.cos(a), math.sin(a), 1 - math.cos(a); return np.array([[t*x*x+c, t*x*y-s_*z, t*x*z+s_*y], [t*x*y+s_*z, t*y*y+c, t*y*z-s_*x], [t*x*z-s_*y, t*y*z+s_*x, t*z*z+c]])
def basis(d, p): d = unit(d); p = np.asarray(p, float); p = unit(p - d * (p @ d)); return np.stack([d, p, np.cross(d, p)], 1)
def ax(a, k):
    c, s = math.cos(a), math.sin(a); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[k])
def align(a, b):
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c + 1e-9)
def load_body():
    with bpy.data.libraries.load(BODY, link=False) as (a, b): b.objects = ["GEO-body_male_realistic"]
    o = b.objects[0]; sc = bpy.context.scene; sc.collection.objects.link(o); o.modifiers.clear(); m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); F = np.array([p.vertices[:] for p in me.polygons]); bpy.data.objects.remove(o); return V, F, own_weights(V, F)
def own_weights(V, F):
    """first a clear answer for every point, then softened over the skin"""
    x, y, z = V.T; X = np.abs(x); W = np.zeros((len(V), len(BN))); arm = X > np.interp(z, [.60, .74, .86, .98, 1.04, 1.10, 1.16, 1.22, 1.28, 1.34, 1.40], [.30, .30, .27, .22, .205, .19, .185, .182, .172, .160, .150])
    M = np.stack([X, y, z], 1); el, wr = HD["farm.L"], HD["hand.L"]; be = unit(DR["uarm.L"] + DR["farm.L"]); bw = unit(DR["farm.L"] + DR["hand.L"]); past_e = (M - el) @ be > 0; past_w = (M - wr) @ bw > 0
    part = np.full(len(V), "pelvis", dtype=object); part[z > 1.0] = "spine"; part[z > 1.14] = "chest"; part[(z > 1.30) & (X > .085) & (z < 1.45)] = "clav"; part[(z > 1.385) & (X < .085)] = "neck"; part[(z > 1.485 + .25 * (y + .02)) & (X < .12)] = "head"
    lg = (z < .79 + .85 * X) & (z < .93) & ~arm; part[lg] = "thigh"; part[lg & (z < .47)] = "shin"; part[lg & (z < .085 + .25 * np.clip(y - .03, -.1, .05))] = "foot"; part[arm] = "uarm"; part[arm & past_e] = "farm"; part[arm & past_w] = "hand"
    for i, b in enumerate(BN): q, sd = b.split(".") if "." in b else (b, ""); W[:, i] = (part == q) & ((x > 0) if sd == "L" else (x <= 0) if sd == "R" else True)
    e, d = neigh(F, len(V)); fast = np.isin(part, ["hand", "head", "foot"])
    for k in range(40):
        A = np.zeros_like(W); np.add.at(A, e[:, 0], W[e[:, 1]]); np.add.at(A, e[:, 1], W[e[:, 0]]); W = W + .5 * (A / d[:, None] - W)
    W[W < .004] = 0; print("WEIGHTS", {b: int((W.argmax(1) == i).sum()) for i, b in enumerate(BN)}); return W / W.sum(1, keepdims=True)
def finger_weights(V, F, W):
    """splits the weight of the hand among the fingers; returns the wide table for BN + FB"""
    X = np.concatenate([W, np.zeros((len(V), len(FB)))], 1); ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for sd in "LR":
        hi = BN.index("hand." + sd); m = np.where((W[:, hi] > .3) & ((V[:, 0] > 0) == (sd == "L")))[0]; P = V[m]; D, S_ = [], []
        for f in FT: a, b = HD[f + "a." + sd], TL[f + "c." + sd]; d = b - a; t = ((P - a) @ d) / (d @ d); q = P - a - np.clip(t, -.35 if f != "th" else -.1, 1)[:, None] * d; D.append(np.linalg.norm(q, axis=1)); S_.append(t)
        D, S_ = np.array(D), np.array(S_); D[4] = np.where(S_[4] < .05, D[4] + .01, D[4]); k = D.argmin(0); lim = np.array([.020, .021, .020, .018, .022])[k]
        for j, f in enumerate(FT):
            c = CUTS.get(f, (0, .45, .73, 1.0)); L = np.linalg.norm(TL[f + "c." + sd] - HD[f + "a." + sd]); on = (k == j) & (D[j] < lim); i = m[on]; t = S_[j][on]; w0 = W[i, hi]; r = .0105 / L; a = ss((t - c[0] + r * 1.2) / (2.4 * r)); b = ss((t - c[1] + r) / (2 * r)); g = ss((t - c[2] + r) / (2 * r)); b0 = len(BN) + FB.index(f + "a." + sd); X[i, hi] = w0 * (1 - a); X[i, b0] = w0 * a * (1 - b); X[i, b0 + 1] = w0 * a * b * (1 - g); X[i, b0 + 2] = w0 * a * b * g
        fi, ti = BN.index("foot." + sd), len(BN) + FB.index("toe." + sd); u = ss((-.058 - V[:, 1]) / .03) * (V[:, 2] < .09); X[:, ti] = W[:, fi] * u; X[:, fi] = W[:, fi] * (1 - u)
    e, d = neigh(F, len(V)); hm = X[:, len(BN):len(BN) + 30].sum(1) + X[:, BN.index("hand.L")] + X[:, BN.index("hand.R")] > .5
    for _ in range(3):
        A = np.zeros_like(X); np.add.at(A, e[:, 0], X[e[:, 1]]); np.add.at(A, e[:, 1], X[e[:, 0]]); X[hm] += .4 * (A[hm] / d[hm][:, None] - X[hm])
    return X / X.sum(1, keepdims=True)
def neigh(F, n):
    e = np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]); e = np.unique(np.sort(e, 1), axis=0); return e, np.bincount(e.ravel(), minlength=n)
def smooth(X, F, it, mask=None, lam=.5):
    e, d = neigh(F, len(X)); X = X.copy()
    for _ in range(it):
        A = np.zeros_like(X); np.add.at(A, e[:, 0], X[e[:, 1]]); np.add.at(A, e[:, 1], X[e[:, 0]]); Y = X + lam * (A / np.maximum(d, 1)[:, None] - X); X = Y if mask is None else X + (Y - X) * mask[:, None]
    return X
def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N_ = np.zeros_like(V); [np.add.at(N_, F[:, i], n) for i in range(4)]; return N_ / (np.linalg.norm(N_, axis=1)[:, None] + 1e-12)
def cut(V, F, W, keep):
    F = F[keep[F].all(1)]; u, inv = np.unique(F, return_inverse=True); return V[u], inv.reshape(-1, 4), W[u], u
def edge_mask(F, n):
    """0 on the open border"""
    e = np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1); u, c = np.unique(e, axis=0, return_counts=True); m = np.ones(n); m[u[c == 1].ravel()] = 0; return m
G = lambda W, *names: sum(W[:, i] for i, b in enumerate(BN) if b.split(".")[0] in names)
def uvs(V, F, W):
    """u round the limb, v along it, both in metres, one region per face"""
    lab = np.array([{"clav": 0, "uarm": 1, "farm": 1, "hand": 1, "thigh": 2, "shin": 2, "foot": 2}.get(b.split(".")[0], 0) * (1 if b.endswith("L") else -1) for b in BN] + [(2 if b[:3] == "toe" else 1) * (1 if b.endswith("L") else -1) for b in FB]); fl = lab[np.argmax(W[F].sum(1), 1)]; P = V[F]; UV = np.zeros(P.shape[:2] + (2,))
    for L in np.unique(fl):
        m = fl == L; p = P[m]
        if L == 0: a = np.arctan2(p[..., 0], p[..., 1] - .0); u = a * .15; v = p[..., 2]
        elif abs(L) == 1: s = "L" if L > 0 else "R"; h = HD["uarm." + s]; d = unit(TL["farm." + s] - h); q = p - h; v = 1.36 - q @ d; e1 = unit(np.cross(d, [0, 1, 0])); e2 = np.cross(d, e1); a = np.arctan2(q @ e1, q @ e2); u = a * .055 + 1
        else: s = "L" if L > 0 else "R"; c = np.array([[np.interp(z, [.0, .47, .88], [HD["foot." + s][i], HD["shin." + s][i], HD["thigh." + s][i]]) for i in (0, 1)] for z in p[..., 2].ravel()]).reshape(p.shape[:2] + (2,)); a = np.arctan2(p[..., 0] - c[..., 0], p[..., 1] - c[..., 1]); u = a * .075 + 2; v = p[..., 2]
        r = {0: .15, 1: .055, 2: .075}[abs(int(L))]; u = u - r * 2 * np.pi * np.round((u - u[:, :1]) / (r * 2 * np.pi)); UV[m] = np.stack([u, v], -1)
    vv = np.bincount(F.ravel(), UV[..., 1].ravel(), len(V)) / np.maximum(np.bincount(F.ravel(), minlength=len(V)), 1); vv = smooth(vv[:, None], F, 5)[:, 0]; UV[..., 1] = vv[F]; return UV                      # one height for all: the bands run on from the body into the sleeve
def folds(V, N_, W, amt):
    """hand-shaped creases: rings on the sleeves and at the ankles, slack over the hem, pulls from the armpits"""
    x, y, z = V.T; w = lambda s, k: np.sin(x * 19 * s + k) * np.sin(y * 23 * s + 2 * k) * np.sin(z * 17 * s + 3 * k); h = np.zeros(len(V))
    for sd, X in (("L", x), ("R", -x)):
        hd = HD["uarm." + sd]; d = unit(TL["farm." + sd] - hd); s = (V - hd) @ d; arm = G(W, "uarm", "farm") * (X > 0); ph_ = s * 2 * np.pi / .043 + 5 * w(1, 1.3) + 1.6 * np.sin(y * 60 + 2); h += arm * (np.exp(-((s - .27) / .09) ** 2) * .9 + np.exp(-((s - .47) / .07) ** 2) * 1.1 + .35) * np.sin(ph_) * .0055
        leg = G(W, "thigh", "shin") * (X > 0); pz = z * 2 * np.pi / .05 + 6 * w(1, .4) + 2.2 * np.sin(x * 50 + y * 40); h += leg * (np.exp(-((z - .13) / .08) ** 2) * 1.5 + np.exp(-((z - .47) / .08) ** 2) * .8 + np.exp(-((z - .80) / .06) ** 2) * .8 + .25) * np.sin(pz) * .0065
    t = G(W, "pelvis", "spine", "chest", "clav"); h += t * (np.exp(-((z - .93) / .06) ** 2) * 1.2 * np.sin(z * 2 * np.pi / .055 + 3 * np.sin(x * 14 + y * 9)) + .7 * np.exp(-((z - 1.12) / .12) ** 2) * np.sin(z * 90 - np.abs(x) * 95 + 4 * w(1, .7)) + .4 * np.sin(z * 60 + x * 40 + 4 * w(1.2, 2))) * .0055
    return V + N_ * (h * amt)[:, None]
class Figure:
    def __init__(s, V, F, W, sc): s.V, s.F, s.W, s.sc = V, F, W, sc
    def S(s, b):
        k = b.split(".")[0]
        if k not in s.sc: return np.eye(3) * s.sc["foot" if k == "toe" else "hand"][1]
        l, w = s.sc[k]; d = DR[b]; return w * np.eye(3) + (l - w) * np.outer(d, d)
    def pose(s, root, R):
        H = {"pelvis": np.asarray(root, float)}
        for b in BN[1:] + [f for f in FB if f in R]: p = PAR[b]; H[b] = R[p] @ s.S(p) @ (HD[b] - HD[p]) + H[p]
        return H
    def fingers(s, R, sd, curl, spread=0.0, thumb=(0.2, .2, .2), tspread=0.0):
        """curl: four times three angles; adds the finger bones to R"""
        m = 1 if sd == "L" else -1
        for j, f in enumerate(FT):
            c = thumb if f == "th" else curl[j]; Rp = R["hand." + sd] @ (turn(PALM * (m, 1, 1), m * spread * (j - 1.4)) if f != "th" else turn(np.array([-.35 * m, .10, -.90]), m * tspread))
            for i, p in enumerate("abc"): k = f"{f}{p}.{sd}"; Rp = Rp @ turn(FLEX[k], c[i]); R[k] = Rp
    def tail(s, b, H, R): return R[b] @ s.S(b) @ (TL[b] - HD[b]) + H[b]
    def len(s, b): return np.linalg.norm(TL[b] - HD[b]) * s.sc[b.split(".")[0]][0]
    def skin(s, V, W, H, R):
        out = np.zeros_like(V)
        for i, b in enumerate(BN + FB if W.shape[1] > len(BN) else BN):
            m = W[:, i] > 1e-4
            if m.any(): out[m] += W[m, i:i + 1] * ((V[m] - HD[b]) @ (R[b] @ s.S(b)).T + H[b])
        return out
def ik(a, t, l1, l2, pole, soft=None):
    """soft: a limb that gets nearly straight slows down instead of snapping"""
    d = t - a; L = np.linalg.norm(d); hi, lo_ = (l1 + l2) * .994, (l1 + l2) * (soft or 1); L2 = min(L, (l1 + l2) * .992) if not soft else (L if L < lo_ else lo_ + (hi - lo_) * (1 - math.exp(-(L - lo_) / (hi - lo_)))); d = d / L; x = (l1 ** 2 - l2 ** 2 + L2 ** 2) / (2 * L2); h = math.sqrt(max(l1 ** 2 - x ** 2, 0)); p = pole - d * (pole @ d); return a + d * x + unit(p) * h, a + d * L2
def limb(fig, H, R, base, up, lo, end, target, pole, enddir, palm=None):
    """turn two bones and the hand or foot so that the end reaches target; with palm the hand gets a full direction and the forearm takes half of the roll"""
    e, w = ik(H[up], np.asarray(target, float), fig.len(up), fig.len(lo), np.asarray(pole, float), .93 if fig.sc is CHILD else None); R[up] = align(base @ DR[up], e - H[up]) @ base; R[lo] = align(R[up] @ DR[lo], w - e) @ R[up]
    if palm is None: R[end] = align(R[lo] @ DR[end], enddir) @ R[lo]; return w
    m = 1 if end.endswith("L") else -1; R[end] = basis(enddir, palm) @ np.diag([1, 1, m]) @ (basis(DR[end], PALM * (m, 1, 1)) @ np.diag([1, 1, m])).T; rel = R[lo].T @ R[end]; d = DR[lo]; u = np.cross(d, [0, 0, 1.0]); u = unit(u); v = rel @ u; v = v - d * (v @ d); ro = math.atan2(np.cross(u, v) @ d, u @ v); R[lo] = R[lo] @ turn(d, ro * .55); return w
def track(*k):
    """smooth curve through (second, value ...) with rests at the keys, a little softened"""
    T = np.array([q[0] for q in k], float); X = np.array([q[1:] for q in k], float)
    def f(t):
        t = np.clip(t, T[0], T[-1]); i = min(np.searchsorted(T, t, "right") - 1, len(T) - 2); u = (t - T[i]) / (T[i + 1] - T[i]); u = u * u * u * (u * (6 * u - 15) + 10); v = X[i] * (1 - u) + X[i + 1] * u; return v if len(v) > 1 else float(v[0])
    return f
PA, DC, DT = 1.06, .35, .765                                             # size of the parent; child and trunk in front of the parent
ADULT = {b: (PA, PA) for b in ("pelvis", "spine", "chest", "neck", "head", "clav", "uarm", "farm", "hand", "thigh", "shin", "foot")}
CHILD = dict(pelvis=(.74, .66), spine=(.74, .66), chest=(.74, .64), neck=(.62, .60), head=(.88, .88), clav=(.62, .62), uarm=(.61, .60), farm=(.61, .60), hand=(.60, .62), thigh=(.50, .58), shin=(.50, .58), foot=(.60, .62))
FEET = track((27, .36), (31.0, .38), (32.45, .842), (32.75, .856), (33.45, .770), (33.65, .770), (35.05, 1.008), (35.3, 1.006), (35.5, .986), (40, .986)); TOES = track((27, 0), (33.6, 0), (34.5, .075), (35.3, .080), (36, .078), (37.2, .06), (40, .05))
LEAN = track((27, 4), (31, 5), (32.5, 9), (33.4, 7), (35.1, 11), (40, 11)); CLEAN = track((27, 6), (31, 8), (32.5, 20), (33.4, 15), (35.1, 24), (40, 24)); BEND = track((27, .012), (31.0, .012), (31.35, .035), (32.4, .006), (33.45, .030), (34.6, .0), (40, .0))
REACH = track((27, 0.0), (31.05, 0.0), (32.5, 1.0), (32.7, .97), (32.95, 1.0), (33.45, .80), (33.75, .80), (35.0, 1.0), (40, 1.0)); ASIDE = track((27, .05), (32.4, .085), (32.7, .060), (32.95, .095), (33.5, .08), (35.1, .004), (35.5, 0), (40, 0)); OVER = track((27, .0), (34.4, .02), (35.2, .035), (35.5, 0.0), (40, 0))
PHI = math.radians(-141); RZ = ax(PHI, "z"); P0 = np.array([TIP[0], TIP[1], 0]) - RZ @ np.array([0, -DT, 0])
SR = .088; LS = SR * .78; END = np.array([0, -DT, TIP[2] + LS]); LEG = RZ.T @ np.array([.044, -.004, -.052])   # the little star: radius, centre above the tip, its place, the leg between the fingers
SHIFT = track((27, 0), (31.2, 0), (32.5, .020), (33.45, -.008), (35.0, .014), (40, .014)); OUT = track((27, 0), (30.95, 0), (32.35, 1), (40, 1))
STARP = track((27, -.06, .20, -.30), (31.5, -.06, .20, -.30), (32.45, -.080, .045, -.075), (32.70, -.066, .040, -.060), (32.95, -.092, .050, -.080), (33.45, -.095, .095, -.190), (33.70, -.095, .095, -.190), (34.55, -.050, .050, .000), (35.10, -.010, .016, .050), (35.27, -.002, .004, .036), (35.5, 0, 0, 0), (40, 0, 0, 0))
OPEN = [(.16, .20, .12), (.14, .18, .12), (.18, .22, .14), (.24, .26, .16)]; PINCH = [(.62, .62, .30), (.80, .75, .40), (.95, .85, .45), (1.05, .85, .45)]
GRIP = dict(x={"L": .150, "R": .150}, curl={q: [(.35, .4, .25)] * 4 for q in "LR"}, thumb={q: (.1, .1, .1) for q in "LR"}, tspr={"L": .35, "R": .35}); KEYG = []                                                                        # filled by hold()
def star_turn(t): r = REACH(t); return ax(-PHI + math.radians(-6), "z") @ ax(.30 * (1 - r) + .05 * math.sin(t * 2.1) * (1 if t < 34.6 else 0), "y")
def poses(ad, ch, t, G_=None):
    G_ = G_ or grip_at(t); still = float(np.clip((35.5 - t) / .5, 0, 1)); still = max(still * still * (3 - 2 * still), .12); sway = .005 * math.sin(t * 1.9) * still + SHIFT(t); br = math.sin(t * 2 * math.pi / 3.4) * still; v = (FEET(t + .02) - FEET(t - .16)) / .18      # how fast it goes up
    zf = FEET(t); cl = math.radians(CLEAN(t)); hipz = zf + .438; Rc = {}; re = REACH(t); roll = ax(-.035 * math.sin(t * 1.25) * still - SHIFT(t) * 2.2, "y"); Rc["pelvis"] = roll @ ax(cl * .45 + .05 * v, "x"); Rc["spine"] = roll @ ax(cl * .8, "x"); Rc["chest"] = ax(cl, "x") @ ax(.05 * math.sin(t * 1.3) * still + .10 * re, "z")
    Rc["neck"] = ax(cl - .10 - .30 * re, "x"); Rc["head"] = ax(cl - .22 - .40 * re, "x") @ ax(.06 * math.sin(t * 1.1) * still, "z") @ ax(-.05 * re, "y")
    for q, x in (("L", 1), ("R", -1)): Rc["clav." + q] = Rc["chest"] @ ax(-x * re * (.44 if q == "R" else .28), "y")
    eye = {b: np.eye(3) for b in BN}; root = np.array([sway * .7, -DC - .012 * v, hipz]); Hc = ch.pose(root, eye | Rc); up = OUT(t); full = ch.len("uarm.R") + ch.len("farm.R"); mix = lambda a, b, u: np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u
    # right hand: carries the star between thumb and finger
    d, p = mix((.42, -.80, .42), (.16, -.66, .74), re), mix((.70, -.10, -.70), (.62, -.70, -.40), re); Rh = basis(d, p) @ basis(DR["hand.R"], PALM * (-1, 1, 1)).T; tmp = {"hand.R": Rh}; ch.fingers(tmp, "R", PINCH, 0, (.35, .30, .25), .15); Hh = {"hand.R": np.zeros(3)}
    for b in FB[15:30]: q = PAR[b]; Hh[b] = tmp[q] @ ch.S(q) @ (HD[b] - HD[q]) + Hh[q]
    pinch = (ch.tail("thc.R", Hh, tmp) + ch.tail("f1c.R", Hh, tmp)) / 2; ST = star_turn(t); leg = ST @ np.array([.044, -.004, -.052]); leg = RZ.T @ (RZ @ leg); chest_pt = Hc["uarm.R"] + np.array([.075, -.185, -.03])
    want = mix(chest_pt, END + STARP(t), up); limb(ch, Hc, Rc, Rc["clav.R"], "uarm.R", "farm.R", "hand.R", want + leg - pinch, mix((-.95, -.20, -.05), (-.75, .25, -.55), re), d, p); ch.fingers(Rc, "R", PINCH, 0, (.35, .30, .25), .15)
    # left hand: open, wants to help
    sl = Hc["uarm.L"]; far = END + STARP(t) + np.array([.085, .10, -.125]) - sl; far = far * min(1, full * 1.1 / np.linalg.norm(far)); d2, p2 = mix((-.42, -.75, .35), (-.22, -.62, .76), re), mix((-.6, .05, -.7), (-.62, -.62, -.40), re); limb(ch, Hc, Rc, Rc["clav.L"], "uarm.L", "farm.L", "hand.L", sl + mix((-.045, -.165, -.035), far, up), mix((.95, -.20, -.05), (.8, .2, -.5), re), d2, p2); lo = .5 + .5 * math.sin(t * 1.7) * still; ch.fingers(Rc, "L", [tuple(a * (1.0 + .5 * lo + 1.6 * (1 - re)) for a in c) for c in OPEN], .06, (.15, .15, .1), -.15)
    for q, x, k in (("L", 1, 0.0), ("R", -1, 1.4)):                       # legs hang, trail and swing after the lift
        kick = .030 * math.sin(t * 2.3 + k) * still; bend = .10 * max(-v, 0) + (.045 if q == "R" else .012) * re; a = Hc["thigh." + q] + np.array([x * (.016 + .02 * max(v, 0)), .045 + kick + .11 * v + .04 * re + .5 * bend, -(ch.len("thigh.L") + ch.len("shin.L")) * (.975 - .5 * bend - .2 * abs(kick))]); limb(ch, Hc, Rc, Rc["pelvis"], "thigh." + q, "shin." + q, "foot." + q, a, (0, -1, 0), unit([x * .12, -.50 + .5 * v, -.80])); Rc["toe." + q] = Rc["foot." + q]
    Hc = ch.pose(root, Rc); tipw = (ch.tail("thc.R", Hc, Rc) + ch.tail("f1c.R", Hc, Rc)) / 2 - leg
    # parent
    Ra = {}; ln = math.radians(LEAN(t)); e = TOES(t) + .0015 * math.sin(t * 11) * (TOES(t) / .08) * still; root = np.array([sway, .035 - .16 * ln - .010 * v, PA * .90 - BEND(t) + e * .93 - .004]); Ra["pelvis"] = ax(ln * .35 + .06 * v, "x") @ ax(-SHIFT(t) * 2.5, "y") @ ax(.03, "z"); Ra["spine"] = ax(-ln * .5, "x") @ ax(SHIFT(t) * 1.2, "y"); Ra["chest"] = ax(-ln * 1.0 - .014 * br, "x") @ ax(SHIFT(t) * 1.5, "y"); Ra["neck"] = ax(-ln - .02, "x"); Ra["head"] = ax(-ln - .10 - .24 * re, "x") @ ax(-.16 + .03 * math.sin(t * .9) * still, "z") @ ax(.05 * re, "y")
    for q, x in (("L", 1), ("R", -1)): Ra["clav." + q] = Ra["chest"] @ ax(-x * (.06 + .34 * re + .12 * (e / .08)), "y")
    Ha = ad.pose(root, eye | Ra); cB = Rc["chest"]; gap = 0
    for q, x in (("L", 1), ("R", -1)):
        wt = cB @ np.array([x * G_["x"][q], .078, .012]) + Hc["chest"]; got = limb(ad, Ha, Ra, Ra["clav." + q], "uarm." + q, "farm." + q, "hand." + q, wt, (x * .85, .20, -.75), cB @ np.array([-x * .10, -.96, .16]), cB @ np.array([-x, -.08, .02])); gap = max(gap, np.linalg.norm(got - wt)); ad.fingers(Ra, q, G_["curl"][q], .05, G_["thumb"][q], G_["tspr"][q])
        yb = .05 if q == "L" else -.03; th = math.asin(min(e / .143, .9)); ball_ = np.array([x * .135, yb - .10, .026]); an = ball_ + ax(th, "x") @ np.array([0, .143, .063]); fd = ax(th, "x") @ unit([x * .28, -.95, -.42]); limb(ad, Ha, Ra, Ra["pelvis"], "thigh." + q, "shin." + q, "foot." + q, an, (x * .22, -1, 0), fd); Ra["toe." + q] = ax(-th, "x") @ Ra["foot." + q]
    Ha = ad.pose(root, Ra); poses.gap = max(getattr(poses, "gap", 0), gap); return Ha, Ra, Hc, Rc, tipw
def grip_at(t):
    if not KEYG: return GRIP
    i = max(0, min(np.searchsorted([k[0] for k in KEYG], t, "right") - 1, len(KEYG) - 2)); (a, A), (b, B) = KEYG[i], KEYG[i + 1]; u = float(np.clip((t - a) / (b - a), 0, 1)); u = u * u * (3 - 2 * u); m = lambda p, q: (np.asarray(p) * (1 - u) + np.asarray(q) * u).tolist(); return {k: {q: m(A[k][q], B[k][q]) for q in "LR"} for k in A}
def depth(bvh, P):
    """signed distance of points to a closed-ish cloth: below zero is inside"""
    out = np.empty(len(P))
    for i, p in enumerate(P): c, n, _, d = bvh.find_nearest(Vector(p)); out[i] = d if (Vector(p) - c).dot(n) >= 0 else -d
    return out
def hold(ad, ch, V, X, pj, times=(31.0, 32.5, 33.5, 35.5)):
    """close the parent's hands round the child: palm first, then finger by finger until the skin touches the cloth"""
    from mathutils.bvhtree import BVHTree
    v, f, w = pj; res = []
    for t in times:
        g = {"x": dict(GRIP["x"]), "curl": {q: [[0, 0, 0] for _ in range(4)] for q in "LR"}, "thumb": {q: [0, 0, 0] for q in "LR"}, "tspr": {"L": .35, "R": .35}}
        for q in "LR":
            hi = BN.index("hand." + q); pal = np.where(X[:, hi] > .6)[0]; fi = {fn: [len(BN) + FB.index(f"{fn}{p}.{q}") for p in "abc"] for fn in FT}
            for x in np.arange(.175, .095, -.002):
                g["x"][q] = float(x); po = poses(ad, ch, t, g); bv = BVHTree.FromPolygons(ch.skin(v, w, po[2], po[3]).tolist(), f.tolist())
                if depth(bv, ad.skin(V[pal[::3]], X[pal[::3]], po[0], po[1])).min() < -.006: break
            m = np.where(X[:, fi["th"]].sum(1) > .6)[0]; best = (9, 0, 0, 0)                  # the thumb lies on the back: try how far it opens and bends, keep the one that touches along its length
            for ts in np.arange(-1.2, 1.21, .15):
                for a0 in np.arange(-.75, .31, .15):
                    for c0 in (0.0, .25):
                        g["tspr"][q], g["thumb"][q] = float(ts), [float(a0), c0, c0]; po = poses(ad, ch, t, g); dd = depth(bv, ad.skin(V[m], X[m], po[0], po[1])); sc_ = abs(dd.min() + .003) + .5 * np.abs(dd).mean() + (.002 * abs(ts + .6) + .002 * abs(a0) if not res else .012 * abs(ts - res[-1][1]["tspr"][q]) + .012 * abs(a0 - res[-1][1]["thumb"][q][0]) + .02 * abs(c0 - res[-1][1]["thumb"][q][1]))
                        if sc_ < best[0]: best = (sc_, float(ts), float(a0), c0, dd.min())
            g["tspr"][q], g["thumb"][q] = best[1], [best[2], best[3], best[3]]; print("THUMB", t, q, np.round(best, 4).tolist())
            for j, fn in enumerate(FT):
                if fn == "th": continue
                for k in range(3):
                    m = np.where(X[:, fi[fn][k + 1:] if k < 2 else fi[fn][k:]].sum(1) > .5)[0][::2]; top = (1.45, 1.55, 1.0)[k] if fn != "th" else (.9, .7, .6)[k]
                    for an in np.arange(-.12 if k == 0 else 0, top, .06):
                        (g["thumb"][q] if fn == "th" else g["curl"][q][j])[k] = float(an); po = poses(ad, ch, t, g)
                        if depth(bv, ad.skin(V[m], X[m], po[0], po[1])).min() < -.002: break
            print("HOLD", t, q, round(g["x"][q], 3), np.round(g["curl"][q], 2).tolist(), "thumb", np.round(g["thumb"][q], 2).tolist())
        res.append((t, g))
    KEYG[:] = res
TT = np.round(np.arange(27.0, 38.01, .1), 3)
def dressed(name, B):
    """cloth run on top of the bone move: what the cloth does beyond the bones is calmed over time, and rests while nobody moves"""
    f = f"{R0}cloth_{name}.npy"
    if not os.path.exists(f) or np.load(f, mmap_mode="r").shape != B.shape: print(name, "moved with the bones"); return B
    b_ = f.replace("cloth_", "bones_"); D = np.load(f) - (np.load(b_) if os.path.exists(b_) else B); k0 = 39 if name == "pyjamas" else 8; D[:k0] = D[k0]; n = 8; w = np.exp(-.5 * (np.arange(-n, n + 1) / 2.6) ** 2); w /= w.sum(); P_ = np.concatenate([np.repeat(D[:1], n, 0), D, np.repeat(D[-1:], n, 0)]); D = sum(w[k] * P_[k:k + len(D)] for k in range(2 * n + 1)); u = np.clip((TT - 35.2) / .5, 0, 1); u = (u * u * (3 - 2 * u))[:, None, None]; D = D * (1 - u) + D[84:100].mean(0) * u; print(name, "from the cloth run"); return B + D
def cast():
    """body, both figures, the clothes in the resting shape and the poses, the same for the cloth run and for the build"""
    V, F, W = load_body(); ad, ch = Figure(V, F, W, ADULT), Figure(V, F, W, CHILD); W = finger_weights(V, F, W); N0 = normals(V, F)
    zl = V[:, 2]; hd = G(W, "head", "neck"); arm_s = {q: (V - HD["uarm." + q]) @ unit(TL["farm." + q] - HD["uarm." + q]) for q in "LR"}; sarm = np.where(V[:, 0] > 0, arm_s["L"], arm_s["R"]); isarm = G(W, "uarm", "farm", "hand") + W[:, len(BN):len(BN) + 30].sum(1) > .5
    def garment(keep, off, it, amt, wit=4, vcut=None):
        v, f, w, u = cut(V, F, W, keep); em = edge_mask(f, len(v)); of = off(v, w); x = v + N0[u] * of[:, None]; x = smooth(x, f, it, .15 + .85 * em); w2 = smooth(w, f, wit); w2 /= w2.sum(1, keepdims=True); n = normals(x, f); return folds(x, n, w, amt * (.3 + .7 * em)), f, w2
    leg = G(W, "thigh", "shin", "foot") + W[:, -2:].sum(1); tor = G(W, "pelvis", "spine", "chest", "clav")
    C = dict(jumper=garment(((tor + G(W, "uarm", "farm", "neck") > .5) & (zl > .865) & (zl < 1.450 + .10 * (V[:, 1] + .03)) & (hd < .995) & ~(isarm & (sarm > .515)) & ~((leg > .5) & (zl < .88))), lambda v, w: .020 + .012 * np.exp(-((v[:, 2] - .95) / .10) ** 2) * G(w, "pelvis", "spine", "chest") - .004 * G(w, "farm"), 9, 1.0),
             trousers=garment(((leg + G(W, "pelvis") + G(W, "spine") > .5) & (zl > .085) & (zl < 1.0) & ~isarm & (G(W, "foot") + W[:, -2:].sum(1) < .75)), lambda v, w: .010 + .017 * np.clip((.62 - v[:, 2]) / .5, 0, 1), 12, 1.1),
             socks=garment((G(W, "foot", "shin") + W[:, -2:].sum(1) > .5) & (zl < .22), lambda v, w: 0 * v[:, 2] + .005, 14, .0),
             pyjamas=garment((hd < .93) & (zl < 1.432) & ~(isarm & (sarm > .495)), lambda v, w: .021 + .010 * np.clip((.7 - v[:, 2]) / .4, 0, 1) - .012 * (G(w, "foot") + w[:, -2:].sum(1)) + .008 * np.exp(-((v[:, 2] - .92) / .12) ** 2), 12, 1.35))
    C["shirt"] = garment((tor > .5) & (zl > .90) & (zl < 1.12) & ~isarm, lambda v, w: np.interp(v[:, 2], [.90, .97, 1.03, 1.11], [.004, .001, -.014, -.034]), 6, .35)
    hold(ad, ch, V, W, C["pyjamas"]); PO = [poses(ad, ch, t) for t in TT]; print("ARMS too short by", round(poses.gap, 4)); return V, F, W, N0, ad, ch, C, PO, hd, isarm, sarm
def build_people():
    T = TT; V, F, W, N0, ad, ch, C, PO, hd, isarm, sarm = cast(); e = bpy.data.objects.new("people", None); Q.c.objects.link(e); put(e, tuple(P0), (0, 0, math.degrees(PHI)))
    skin = N("skin"); sc = skin("Attribute", dict(attribute_name="scalp")).outputs["Fac"]; hc = skin("Attribute", dict(attribute_name="hairtone")).outputs["Fac"]; skin = skin.out(skin("BsdfPrincipled", None, Base_Color=skin("Mix", dict(data_type="RGBA"), Factor=sc, i6=(.50, .28, .19), i7=skin.ramp(hc, [(0, (.030, .017, .010)), (1, (.13, .065, .026))])).outputs[2], Roughness=.55, Subsurface_Weight=.15, Subsurface_Radius=(.01, .004, .002), Subsurface_Scale=.5))
    def bake(name, V_, F_, W_, fig, who, mat, uv=True, thick=0.0, sub=1, hem=None):
        H, R = (0, 1) if who == "parent" else (2, 3); X = dressed(name, np.array([fig.skin(V_, W_, p[H], p[R]) for p in PO])); X = X if hem is None else X + np.array([fig.skin(V_ + dv, W_, p[H], p[R]) - fig.skin(V_, W_, p[H], p[R]) for dv in [hem_line(V_, F_, W_, *hem)] for p in PO]); KEEP[name] = (X, F_); X = tuck(X, V_, F_, *KEEP["jumper"]) if name == "trousers" else X; o = quads(f"{who} {name}", X[0], F_, Q.c, mat); o.parent = e
        if uv: o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uvs(V_, F_, W_).astype(np.float32).ravel())
        o.shape_key_add(name="b"); k = o.data.shape_keys; k.use_relative = False
        for i, x in enumerate(X[1:]): b = o.shape_key_add(name=f"{i}"); b.data.foreach_set("co", x.astype(np.float32).ravel())
        fr = [b.frame for b in k.key_blocks]
        for b in k.key_blocks: b.interpolation = "KEY_CATMULL_ROM"
        k.eval_time = fr[0]; k.keyframe_insert("eval_time", frame=T[0] * FPS); k.eval_time = fr[-1]; k.keyframe_insert("eval_time", frame=T[-1] * FPS)
        for fc in curves_of(k): 
            for q in fc.keyframe_points: q.interpolation = "LINEAR"
        if thick: m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = thick; m.offset = -1
        m = o.modifiers.new("s", "SUBSURF"); m.levels = 0; m.render_levels = sub; return o
    # bare parts
    for fig, who in ((ad, "parent"), (ch, "child")):
        keep = (hd > .25) | (G(W, "hand") + W[:, len(BN):len(BN) + 30].sum(1) > .15) | (isarm & (sarm > .485)); v, f, w, u = cut(V, F, W, keep); o = bake("skin", v, f, w, fig, who, skin, False); s = scalp(v).astype(np.float32); o.data.attributes.new("scalp", "FLOAT", "POINT").data.foreach_set("value", s); o.data.attributes.new("hairtone", "FLOAT", "POINT").data.foreach_set("value", np.full(len(v), 0.0 if who == "parent" else 1.0, np.float32))
    v, f, w = C["jumper"]; bake("jumper", v, f, w, ad, "parent", jumper_mat(), thick=.007, hem=(.862, 1.0, .510))
    v, f, w = C["shirt"]; bake("shirt", v, f, w, ad, "parent", cloth_mat("shirt linen", (.62, .58, .50), 700, .9))
    v, f, w = C["trousers"]; bake("trousers", v, f, w, ad, "parent", trouser_mat(), thick=.004)
    v, f, w = C["socks"]; bake("socks", v, f, w, ad, "parent", texmat_uv("sock", (.42, .40, .36), (.42, .05, .04)))
    v, f, w = C["pyjamas"]; bake("pyjamas", v, f, w, ch, "child", pyjama_mat(), thick=.005, hem=(None, 0, .490, .005))
    # hair on empties that follow the heads
    for fig, who, hi, n, l, cc in ((ad, "parent", 0, 30000, .046, (.050, .026, .013)), (ch, "child", 2, 24000, .074, (.20, .100, .040))):
        he = bpy.data.objects.new(who + " head", None); Q.c.objects.link(he); he.parent = e; he.rotation_mode = "QUATERNION"; last = None
        for t, p in zip(T, PO):
            m = Matrix(p[hi + 1]["head"].tolist()).to_quaternion()
            if last and last.dot(m) < 0: m.negate()
            last = m.copy(); he.location = p[hi]["head"]; he.rotation_quaternion = m; he.keyframe_insert("location", frame=t * FPS); he.keyframe_insert("rotation_quaternion", frame=t * FPS)
        hm = N(who + " hair"); no = hm("HairInfo").outputs["Random"]; hm = hm.out(hm("BsdfHairPrincipled", dict(parametrization="COLOR"), Color=hm.ramp(no, [(0, tuple(np.array(cc) * .7)), (1, tuple(np.array(cc) * 1.35))]), Roughness=.32, Radial_Roughness=.35)); hair(who + " hair", head_hair(V, F, N0, n, l, fig.S("head"), who), .00013 if who == "parent" else .00011, hm, he)
    little_star(e, T, PO)
    print("TIP check: hand tip", (RZ @ PO[-20][4] + P0).round(3), "tree tip", TIP, " lowest sock", "parent at", P0.round(2))
KEEP = {}
def tuck(X, v, f, Y, g, gap=.007):
    """what lies under the jumper stays under it: points that come through are pushed back below the wool"""
    from mathutils.bvhtree import BVHTree
    up = np.where(v[:, 2] > .80)[0]; e = edge_mask(g, Y.shape[1]) < .5; rim = e[g].any(1); D = np.zeros_like(X); cnt = 0
    for i in range(len(X)):
        b = BVHTree.FromPolygons(Y[i].tolist(), g.tolist())
        for k in up:
            p = Vector(X[i, k]); c, n, j, d = b.find_nearest(p, .06)
            if c is None or (rim[j] and p.z < c.z - .002): continue
            s = (p - c).dot(n)
            if s > -gap: D[i, k] = np.array(c) - np.array(n) * gap - X[i, k]; cnt += s > 0
    print("TUCK points pushed back", cnt, "deepest mm", round(float(np.linalg.norm(D, axis=2).max() * 1000), 1)); D[1:-1] = (D[:-2] + 2 * D[1:-1] + D[2:]) / 4 if False else np.where(np.abs(D[1:-1]) > 0, D[1:-1], (D[:-2] + D[2:]) / 2); return X + D
def hem_line(v, f, w, z0=None, zmax=0, s0=.505, tight=.004):
    """open edges are laid straight: the hem on one height, the cuffs on one ring round the wrist; the rows above follow"""
    e = edge_mask(f, len(v)) < .5; arm = G(w, "uarm", "farm", "hand"); T_ = np.zeros_like(v); m = np.zeros(len(v), bool)
    if z0: q = e & (v[:, 2] < zmax) & (arm < .3); T_[q, 2] = z0 - v[q, 2]; m |= q
    for sd in "LR":
        h = HD["uarm." + sd]; d = unit(TL["farm." + sd] - h); q = e & (arm > .5) & ((v[:, 0] > 0) == (sd == "L")); s = (v[q] - h) @ d; r = v[q] - h - s[:, None] * d; r = r - r.mean(0); T_[q] = d * (s0 - s)[:, None] - unit_rows(r) * tight; m |= q
    D = T_.copy()
    for _ in range(6): D = np.where(m[:, None], T_, smooth(D, f, 1))
    return D
def unit_rows(r): return r / (np.linalg.norm(r, axis=1)[:, None] + 1e-9)
def curves_of(idb):
    a = idb.animation_data.action
    try: return list(a.fcurves)
    except Exception: return [f for ly in a.layers for st in ly.strips for cb in st.channelbags for f in cb.fcurves]
def scalp(v): x, y, z = v.T; x = np.abs(x); back = (y > -.040) & (z > 1.478 + .012 * (x > .04)); top = (z > 1.632 - .10 * np.clip((y + .115) / .075, 0, 1)) & (y > -.118); ear = (x > .069) & (z < 1.607) & (y < .012) & (y > -.080); return (back | top) & ~ear & (z > 1.47)
def head_hair(V, F, N0, n, l, S, who):
    ok = scalp(V)[F].all(1); f = F[ok]; A, B, C, D = [V[f[:, i]] for i in range(4)]; ar = np.linalg.norm(np.cross(C - A, D - B), axis=1); i = rp.choice(len(f), n, p=ar / ar.sum()); u, v = rp.random((2, n, 1)); p = (A[i] * (1 - u) + B[i] * u) * (1 - v) + (D[i] * (1 - u) + C[i] * u) * v; nr = N0[f[i, 0]]; cr = np.array([.012, .012, 1.68]); ce = np.array([0, -.045, 1.585])
    cl = rp.integers(0, 420, n); seeds = p[rp.integers(0, n, 420)]; k = np.argmin(((p[:, None] - seeds[None]) ** 2).sum(-1), 1); cj = rp.normal(0, 1, (420, 3))[k]; L = l * rp.uniform(.65, 1.15, (n, 1)) * np.where(p[:, 2:] < 1.53, .55 if who == "parent" else .8, 1.0); K = 9; P = [p]; d = nr * .8
    fl = p - cr; fl[:, 2] = np.minimum(fl[:, 2], -.02); fl -= nr * (fl * nr).sum(1, keepdims=True); fl /= np.linalg.norm(fl, axis=1)[:, None] + 1e-9; sw = np.cross(nr, fl) * .45
    for j in range(1, K):
        q = j / (K - 1); d = nr * ((.45 if who == 'parent' else .75) * (1 - q) ** 1.3 + .05) + (fl + sw * (1 - q)) * .95 + np.array([0, 0, -.55 * q]) + cj * (.21 if who == "parent" else .26) + rp.normal(0, .07, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; x = P[-1] + d * L / (K - 1); w = x - ce; rr = np.linalg.norm(w / np.array([.082, .100, .102]), axis=1)[:, None]; x = np.where(rr < 1.0, ce + w / np.maximum(rr, 1e-6) * 1.0, x); P.append(x)
    P = np.stack(P, 1); return (P - HD["head"]) @ S.T
def uvn(n): return n("UVMap").outputs[0]
def stitch(n, uv, w=.0085, h=.0062):
    """knitted v stitches as height"""
    s = n("SeparateXYZ", None, Vector=uv).outputs; a = n.math("FRACT", n.math("DIVIDE", s[0], w)); t = n.math("ABSOLUTE", n.math("SUBTRACT", a, .5)); b = n.math("FRACT", n.math("ADD", n.math("DIVIDE", s[1], h), n.math("MULTIPLY", t, 1.7))); return n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", b, 3.14159)), n.math("SINE", n.math("MULTIPLY", n.math("MULTIPLY", t, 2.0), 3.0))), s
def jumper_mat():
    n = N("jumper"); uv = uvn(n); h, s = stitch(n, uv); v = s[1]; cream, green, red = (.60, .52, .40), (.035, .095, .060), (.34, .035, .028)
    zig = n.math("MULTIPLY", n.math("PINGPONG", s[0], .030), .55); band = n.math("SUBTRACT", v, zig); c = n.ramp(n.math("MULTIPLY", n.math("SUBTRACT", band, 1.10), 2.8), [(0, cream), (.24, cream), (.245, green), (.31, green), (.315, cream), (.38, cream), (.385, red), (.45, red), (.455, cream), (.52, cream), (.525, green), (.64, green), (.645, cream), (.70, cream), (.705, green), (1, green)], "CONSTANT")
    dots = n("TexVoronoi", None, Vector=n("Mapping", None, Vector=uv, Scale=(1, 1, 1)), Scale=26, Randomness=.0).outputs[0]; rib = n.math("LESS_THAN", v, .912); h = n("Mix", dict(data_type="FLOAT"), Factor=rib, i2=h, i3=n.math("ADD", .5, n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", s[0], 2 * math.pi / .0105)), .5))).outputs[0]; low = n.ramp(v, [(.80, 1.0), (1.14, 0.0)], "CONSTANT"); c = n("Mix", dict(data_type="RGBA"), Factor=n.math("MULTIPLY", n.ramp(dots, [(.16, 1.0), (.2, 0.0)]), n.math("MULTIPLY", n.math("LESS_THAN", v, 1.14), n.math("GREATER_THAN", v, .925))), i6=c, i7=green).outputs[2]
    c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=.75, i6=c, i7=n.ramp(h, [(0, .35), (.7, 1.0)])).outputs[2]; return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=.92, Sheen_Weight=.5, Sheen_Roughness=.5, Normal=n("Bump", None, Height=h, Strength=.9, Distance=.0035).outputs[0]))
def trouser_mat():
    n = N("trousers"); uv = uvn(n); s = n("SeparateXYZ", None, Vector=uv).outputs; w = n.math("SINE", n.math("MULTIPLY", s[0], 2 * math.pi / .0055)); z = n("TexNoise", None, Vector=uv, Scale=9, Detail=6).outputs[0]
    return n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(z, [(.3, (.055, .042, .034)), (.7, (.115, .088, .068))]), Roughness=.85, Sheen_Weight=.6, Sheen_Roughness=.4, Normal=n("Bump", None, Height=n.math("ADD", w, n.math("MULTIPLY", z, 3)), Strength=.6, Distance=.0015).outputs[0]))
def texmat_uv(name, a, b):
    n = N(name); uv = uvn(n); h, s = stitch(n, uv, .006, .0045); c = n.ramp(s[1], [(0, b), (.028, b), (.029, a), (.150, a), (.151, b), (.165, b), (.166, a)], "CONSTANT"); return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=.95, Sheen_Weight=.4, Normal=n("Bump", None, Height=h, Strength=.8, Distance=.002).outputs[0]))
def pyjama_mat():
    n = N("pyjamas"); uv = uvn(n); s = n("SeparateXYZ", None, Vector=uv).outputs; f = n.math("FRACT", n.math("DIVIDE", s[1], .046)); z = n("TexNoise", None, Vector=uv, Scale=14, Detail=6).outputs[0]; c = n.ramp(f, [(0, (.66, .60, .52)), (.62, (.42, .040, .036))], "CONSTANT"); c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=.35, i6=c, i7=n.ramp(z, [(.3, .5), (.65, 1.0)])).outputs[2]
    return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=.9, Sheen_Weight=.5, Subsurface_Weight=.05, Subsurface_Radius=(.01, .008, .006), Normal=n("Bump", None, Height=z, Strength=.3, Distance=.004).outputs[0]))
def little_star(e, T, PO):
    n = N("little star"); g = value_curve(n.t, "ON", [(0, 0.0), (T_STAR, 0.0), (T_STAR + .05, 5.0), (T_STAR + .20, 11.0), (T_END, 11.0)]); m = n.out(n("AddShader", None, i0=n("BsdfPrincipled", None, Base_Color=(.80, .54, .17), Metallic=.85, Roughness=.22), i1=n("Emission", None, Color=(1, .74, .42), Strength=g.outputs[0])))
    R1 = [np.array([math.cos(a) * r, 0, math.sin(a) * r]) for k in range(10) for a, r in [(math.pi / 2 + k * math.pi / 5, SR if k % 2 == 0 else SR * .47)]]; V = R1 + [np.array([0, -.020, 0]), np.array([0, .020, 0])]; F = [(k, (k + 1) % 10, 10) for k in range(10)] + [((k + 1) % 10, k, 11) for k in range(10)]; o = quads("little star", V, F, Q.c, m, False); bevel(o, .0015); s = quads("socket", V, F, Q.c, m, False); bpy.data.objects.remove(s); cone = lathe("star cone", [(.012, -.105), (.016, -.10), (.007, -.02), (0, -.02)], m); cone.parent = o; o.parent = e; o.rotation_mode = "QUATERNION"; end = END; qe = Matrix(ax(-PHI + math.radians(-6), "z").tolist()).to_quaternion(); last = None
    for t, p in zip(T, PO):
        w = float(np.clip((t - 35.15) / .35, 0, 1)); w = w * w * (3 - 2 * w); q = Matrix((star_turn(t)).tolist()).to_quaternion(); x = p[4] * (1 - w) + end * w
        if last and last.dot(q) < 0: q.negate()
        last = q.copy(); o.location = x; o.rotation_quaternion = q; o.keyframe_insert("location", frame=t * FPS); o.keyframe_insert("rotation_quaternion", frame=t * FPS)
    for t, dz in ((35.5, 0), (35.56, -.004), (35.66, .0012), (35.78, 0)): o.location = end + np.array([0, 0, dz]); o.keyframe_insert("location", frame=t * FPS)
    print("STAR off its path by", [(round(float(t), 1), np.round(p[4] - (END + STARP(t)), 3).tolist()) for t, p in zip(T, PO) if round(float(t), 1) in (32.4, 32.9, 33.5, 34.5, 35.1, 35.3, 35.5)])
