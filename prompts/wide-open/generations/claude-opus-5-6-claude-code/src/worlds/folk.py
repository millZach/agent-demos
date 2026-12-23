"""The people of the worlds (person = real figures baked by bodies.py; old_person = the first simple ones, used only when nothing is baked): a whole small figure, dressed, that throws its arms up, waves and jumps. Built standing, skinned with numpy, eight poses of a two-beat loop as shape keys.
Faces +y, feet at z = 0, 1.66 m tall. person(...) gives one object; person_keys(o, frames, times) moves it."""
import math, os
import numpy as np
import bpy
import look, clock, wkit
from shapes import M, mesh, grid, tube, join, sphere, fbm, curve

J = dict(pelvis=(0, 0, .93), spine=(0, -.01, 1.08), chest=(0, -.015, 1.22), neck=(0, -.01, 1.40), head=(0, .005, 1.47), crown=(0, .01, 1.66))
for s, n in ((-1, "l"), (1, "r")):
    J.update({f"sh_{n}": (s * .165, -.015, 1.355), f"el_{n}": (s * .335, -.03, 1.135), f"wr_{n}": (s * .485, .0, .935), f"ha_{n}": (s * .55, .01, .85), f"hi_{n}": (s * .088, 0, .90), f"kn_{n}": (s * .105, .015, .49), f"an_{n}": (s * .112, -.01, .075), f"to_{n}": (s * .13, .13, .02)})
J = {k: np.array(v, float) for k, v in J.items()}
# bone: (from, to, parent, thickness for the weights)
BONES = {"pelvis": ("pelvis", "spine", None, .15), "spine": ("spine", "chest", "pelvis", .14), "chest": ("chest", "neck", "spine", .14), "neck": ("neck", "head", "chest", .055), "head": ("head", "crown", "neck", .10)}
for n in "lr":
    BONES.update({f"up_{n}": (f"sh_{n}", f"el_{n}", "chest", .050), f"fo_{n}": (f"el_{n}", f"wr_{n}", f"up_{n}", .042), f"ha_{n}": (f"wr_{n}", f"ha_{n}", f"fo_{n}", .040), f"th_{n}": (f"hi_{n}", f"kn_{n}", "pelvis", .080), f"sk_{n}": (f"kn_{n}", f"an_{n}", f"th_{n}", .055), f"fe_{n}": (f"an_{n}", f"to_{n}", f"sk_{n}", .045)})


def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def poses(kind, ph):
    """Joint turns for phase ph (0..1) of the loop -> dict bone: matrix, and lift of the whole body."""
    w = 2 * math.pi * ph; R = {}; s1, c1 = math.sin(w), math.cos(w); hop = max(0, math.sin(w)) if kind != "wave" else 0; crouch = max(0, -math.sin(w)) if kind != "wave" else .15
    lift = .30 * hop ** 1.0 - .085 * crouch
    if kind == "jump":                                      # both arms thrown up
        for sd, n in ((-1, "l"), (1, "r")):
            up = 118 + 24 * hop - 14 * crouch + 7 * math.sin(2 * w + sd); R[f"up_{n}"] = rot("y", -sd * up) @ rot("x", 12); R[f"fo_{n}"] = rot("y", -sd * (12 + 22 * crouch + 14 * math.sin(2 * w + 1.5 * sd))); R[f"ha_{n}"] = rot("y", -sd * (10 + 18 * math.sin(2 * w + sd))) @ rot("x", -12)
    elif kind == "wave":                                    # one arm waving wide, the other on the heart
        R["up_r"] = rot("y", -(122 + 9 * s1)) @ rot("x", 10); R["fo_r"] = rot("y", -(18 + 26 * math.sin(2 * w))); R["ha_r"] = rot("y", -(6 + 22 * math.sin(2 * w - .5)))
        R["up_l"] = rot("y", -14 + 4 * s1) @ rot("x", 24); R["fo_l"] = rot("z", -64) @ rot("x", 88); R["ha_l"] = rot("x", 10)
    else:                                                   # arms wide open, as for a hug
        for sd, n in ((-1, "l"), (1, "r")):
            R[f"up_{n}"] = rot("z", sd * (22 + 8 * s1)) @ rot("y", -sd * (72 + 26 * hop)); R[f"fo_{n}"] = rot("z", sd * 18) @ rot("y", -sd * (22 + 12 * s1)); R[f"ha_{n}"] = rot("y", -sd * 14)
    R["spine"] = rot("x", -4 + 9 * crouch - 7 * hop) @ rot("y", 3 * c1); R["chest"] = rot("x", 9 - 5 * crouch) @ rot("y", 3 * s1); R["neck"] = rot("x", 9); R["head"] = rot("x", 9 + 4 * hop) @ rot("y", 5 * c1) @ rot("z", 4 * s1)
    k = 62 * crouch + 26 * hop
    for sd, n in ((-1, "l"), (1, "r")):
        a = 1.0 if n == "l" else .72; R[f"th_{n}"] = rot("x", .62 * k * a) @ rot("y", -sd * (3 + 5 * hop)); R[f"sk_{n}"] = rot("x", -1.12 * k * a - 18 * hop * (1.5 - a)); R[f"fe_{n}"] = rot("x", .5 * k * (1 - hop) - 34 * hop)
    R["pelvis"] = rot("x", -6 * crouch); return R, np.array([0, -.04 * crouch, lift])


def solve(R, lift, J=J):
    G = {}
    for b, (a, e, par, _) in BONES.items():
        L = R.get(b, np.eye(3))
        if par is None:
            G[b] = (L, J[a] + lift - L @ J[a])
        else:
            P, t = G[par]; Q = P @ L; G[b] = (Q, P @ J[a] + t - Q @ J[a])
    return G


def weights(V, only=None, sharp=5.0, J=J):
    W = np.zeros((len(V), len(BONES)))
    for k, (b, (a, e, _, r)) in enumerate(BONES.items()):
        if only and not any(b.startswith(o) for o in only):
            continue
        p, q = J[a], J[e]
        if b.startswith("ha_"):
            q = q + (q - p) * .6
        d = q - p; u = np.clip(((V - p) @ d) / (d @ d), 0, 1)[:, None]; W[:, k] = (np.linalg.norm(V - p - u * d, axis=1) / r + .05) ** -sharp
    return W / W.sum(1, keepdims=True)


def skin(V, W, G):
    out = np.zeros_like(V)
    for k, b in enumerate(BONES):
        i = np.nonzero(W[:, k] > .002)[0]
        if len(i):
            R, t = G[b]; out[i] += W[i, k:k + 1] * (V[i] @ R.T + t)
    return out


def _blob(name, parts, voxel):
    """Round pieces melted into one skin: parts = [(centre a, centre b, radius a, radius b, squash (x, y, z)), ...]."""
    VF = []
    for a, b, ra, rb, sq in parts:
        a, b = np.asarray(a, float), np.asarray(b, float); n = 9; P = np.linspace(a, b, n) if np.linalg.norm(b - a) > 1e-4 else None
        if P is None:
            v, f = sphere(20, 14); VF.append((v * ra * np.asarray(sq) + a, f)); continue
        v, f, _ = tube(P, np.linspace(ra, rb, n), 16); c = np.repeat(P, 16, 0); v = c + (v - c) * np.asarray(sq); VF.append((v, f))
        for q, r in ((a, ra), (b, rb)):
            v, f = sphere(16, 10); VF.append((v * r * np.asarray(sq) + q, f))
    V, F, _ = join(VF); o = mesh(name, V, F, bpy.context.scene.collection); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m = o.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 6
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", V); F = np.array([p.vertices[:] for p in e.polygons if len(p.vertices) == 4]); bpy.data.objects.remove(o); return V.reshape(-1, 3), F


_body = {}


def body(q):
    if q in _body:
        return _body[q]
    one = (1, 1, 1); P = [(J["pelvis"] + [0, 0, -.02], J["spine"], .125, .108, (1.08, .78, 1)), (J["spine"], J["chest"], .108, .128, (1.05, .76, 1)), (J["chest"], J["neck"] - [0, 0, .10], .130, .105, (1.10, .74, 1)), (J["neck"] - [0, 0, .06], J["head"] + [0, 0, .02], .052, .050, one)]
    for s, n in ((-1, "l"), (1, "r")):
        P += [(J[f"sh_{n}"] - [s * .06, 0, -.01], J[f"sh_{n}"], .050, .052, one), (J[f"sh_{n}"], J[f"el_{n}"], .046, .036, one), (J[f"el_{n}"], J[f"wr_{n}"], .037, .024, one), (J[f"hi_{n}"], J[f"kn_{n}"], .082, .052, one), (J[f"kn_{n}"], J[f"an_{n}"], .052, .033, one), (J[f"an_{n}"] - [0, .03, .03], J[f"to_{n}"], .036, .026, (1.15, 1, .8))]
    main = _blob("folk_b", P, .013)
    h = J["head"] + [0, .012, .075]; H = [(h + [0, -.012, .018], h + [0, -.012, .018], .098, 0, (.80, .98, 1.06)), (h + [0, .030, -.050], h + [0, .030, -.050], .068, 0, (.86, .92, 1.02)), (h + [0, .064, -.092], h + [0, .064, -.092], .026, 0, (1.2, .8, .8)), (h + [0, .088, .012], h + [0, .110, -.030], .0085, .0135, one), (h + [-.012, .100, -.031], h + [.012, .100, -.031], .0085, .0085, one), (h + [-.036, .078, .034], h + [.036, .078, .034], .012, .012, (1, .8, .7)),
                 (h + [-.022, .088, -.056], h + [.022, .088, -.056], .0075, .0075, (1, 1, .8)), (h + [-.020, .084, -.079], h + [.020, .084, -.079], .0085, .0085, (1, 1, .8)), (J["neck"] + [0, 0, .02], h + [0, -.005, -.05], .048, .050, one)]
    for s in (-1, 1):
        H += [(h + [s * .046, .062, -.026], h + [s * .046, .062, -.026], .026, 0, (1, .8, .8)), (h + [s * .080, -.008, -.004], h + [s * .080, -.008, -.004], .021, 0, (.45, .8, 1.25))]
    head = _blob("folk_h", H, .0052)
    hands = []
    for s, n in ((-1, "l"), (1, "r")):                      # an open hand: palm, four fingers, thumb
        w = J[f"wr_{n}"]; d = J[f"ha_{n}"] - w; d /= np.linalg.norm(d); side = np.array([0, 1.0, 0]); side -= d * d[1]; side /= np.linalg.norm(side); c = w + d * .075; H = [(w - d * .02, w + d * .02, .022, .023, one), (c - side * .020 - d * .03, c - side * .024 + d * .012, .0155, .0145, one), (c + side * .020 - d * .03, c + side * .024 + d * .008, .0155, .0145, one), (c - d * .02, c + d * .012, .017, .0155, one)]
        for i, (o_, L) in enumerate(((.031, .062), (.0105, .074), (-.0105, .071), (-.031, .055))):
            a = c + side * o_ * .95 + d * .018; e = a + d * L + side * o_ * .55; H.append((a, e, .0088, .0066, one))
        H.append((c + side * .024 - d * .035, c + side * .062 + d * .012, .0115, .0078, one)); hands.append(_blob("folk_f", H, .0042))
    _body[q] = (main, head, hands); return _body[q]


def old_person(name, col, seed=0, tone=(.36, .19, .11), hair=(.018, .011, .008), cloth=((.9, .55, .2), (.95, .85, .7)), kind="jump", size=1.0, skirt=1.0, curly=1.0):
    r = np.random.default_rng(seed); main, head, hands = body(0); V, F, W, A = [], [], [], []; h = J["head"] + [0, .012, .075]

    def put(v, f, w, mat):
        V.append(v); F.append(np.asarray(f)); W.append(w); A.append(np.full(len(f), mat))
    put(*main, weights(main[0]), 0); put(*head, weights(head[0], ("head", "neck")), 0)
    for (v, f), n in zip(hands, "lr"):
        put(v, f, weights(v, (f"ha_{n}", f"fo_{n}")), 0)
    hd = lambda n: weights(np.zeros((n, 3)) + h, ("head",))
    for s in (-1, 1):                                       # eyes, creased with laughing
        v, f = sphere(14, 10); put(v * [.0125, .010, .0095] + h + [s * .034, .0835, .012], f, hd(len(v)), 3)
    v, f = sphere(18, 10); put(v * [.027, .010, .0125] + h + [0, .0945, -.066], f, hd(len(v)), 4); put(v * [.022, .008, .0042] + h + [0, .0985, -.0605], f, hd(len(v)), 5)       # the open laugh and the teeth
    # hair: a full head of locks
    n_ = int(430 + 130 * curly)
    for k in range(n_):
        a = r.uniform(0, 2 * math.pi); z = r.uniform(-.15, 1.0); d = np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z])
        if d[1] > .45 and z < .62:
            continue
        p = h + [0, -.014, .022] + d * [.080, .096, .104] * r.uniform(.97, 1.07); L = r.uniform(.08, .17) * (1.3 - .5 * curly + (1 - z) * .5); g = 7; q = [p]; dd = d * .7 + r.normal(0, .30, 3) + (np.array([math.copysign(.9, d[0]), -.7, .25]) if d[1] > .15 else 0)
        for i in range(g):
            dd = dd + np.array([0, 0, -.42]) + curly * .55 * np.array([math.sin(i * 1.9 + k), math.cos(i * 1.9 + k), 0]); dd /= np.linalg.norm(dd); q.append(q[-1] + dd * L / g)
        v, f, _ = tube(np.array(q), np.linspace(.0068, .0022, len(q)) * r.uniform(.8, 1.3), 4); put(v, f, hd(len(v)), 2)
    # the dress: hangs from the shoulders, folds deepen towards the hem
    nz, na = 46, 96; hem = clock.lerp(.62, .34, skirt); zz = np.linspace(1.405, hem, nz); th = np.linspace(0, 2 * np.pi, na + 1)[:-1]; Zg, Tg = np.meshgrid(zz, th, indexing="ij"); k = (1.405 - Zg) / (1.405 - hem)
    rx = np.interp(Zg, [hem, .60, .93, 1.05, 1.22, 1.33, 1.385, 1.405], [.235 + .09 * skirt, .228 + .03 * skirt, .180, .137, .163, .168, .105, .066]); ry = np.interp(Zg, [hem, .60, .93, 1.05, 1.22, 1.33, 1.385, 1.405], [.20 + .08 * skirt, .205 + .03 * skirt, .152, .106, .122, .098, .076, .062]); fo = np.clip((k - .33) / .67, 0, 1)
    fold = 1 + .10 * fo * (np.sin(9 * Tg + 1.4 * np.sin(2 * Tg + seed) + 1.2 * k) + .4 * np.sin(17 * Tg + seed)) + .012 * np.sin(23 * Tg + 9 * k); vv = np.stack([rx * np.cos(Tg) * fold, ry * np.sin(Tg) * fold - .008, Zg + .012 * fo * np.sin(9 * Tg + seed)], -1).reshape(-1, 3)
    wt = weights(vv, ("pelvis", "spine", "chest", "neck"), 4); wl = weights(vv, ("th_", "sk_"), 1.6); m_ = (np.clip((k - .30) / .42, 0, 1) * .94).reshape(-1, 1); put(vv, grid(na, nz, True)[:, ::-1], wt * (1 - m_) + wl * m_, 1)
    for s, n in ((-1, "l"), (1, "r")):                      # wide sleeves
        a, b, c = J[f"sh_{n}"], J[f"el_{n}"], J[f"wr_{n}"]; P = np.concatenate([np.linspace(a - [s * .045, 0, -.012], b, 12), np.linspace(b, b + (c - b) * .45, 7)[1:]]); L = np.linspace(0, 1, len(P)); v, f, (al, ar) = tube(P, .060 + .026 * L ** 1.5, 22); cc = np.repeat(P, 22, 0); v = cc + (v - cc) * (1 + .07 * al * np.sin(5 * ar * 2 * np.pi + 5 * al + seed) + .035 * np.sin(26 * al + 3 * np.sin(ar * 6.283)))[:, None]; e_ = b - a; k_ = np.clip(((cc - a) @ e_) / (e_ @ e_), 0, 2); wa = np.zeros((len(v), len(BONES))); ix = list(BONES); w1 = np.clip((k_ - .72) / .56, 0, 1); wc = np.clip(.45 - k_ * 2.2, 0, .45); wa[:, ix.index(f"fo_{n}")] = w1; wa[:, ix.index("chest")] = wc; wa[:, ix.index(f"up_{n}")] = 1 - w1 - wc; put(v, f, wa, 1)
    N = [len(v) for v in V]; F = np.concatenate([f + k for f, k in zip(F, np.cumsum([0] + N[:-1]))]); V, W, A = np.concatenate(V), np.concatenate(W), np.concatenate(A)
    sm = M(name + "_skin"); q = sm.attr("rest", vec=True); mt = sm.noise(q, 14, 5, .6); tn = sm.mix(sm.mul(sm.step(mt, .35, .7), .5), tone, tuple(min(1, x * 1.45) for x in tone)); s_ = sm.out(sm.skin(tn, .46, Subsurface_Weight=.18, Subsurface_Radius=(.02, .008, .004), Subsurface_Scale=.6, Normal=sm.bump(sm.noise(q, 160, 3), .0008)))
    # linen: threads, soft creases, a woven border at the hem and small stitched seeds above it; a little faded and uneven, as worn cloth is
    cl = M(name + "_cloth"); q = cl.attr("rest", vec=True); x, y, z = cl.xyz(q); an = cl.f("ARCTAN2", y, x); h0 = float(hem); up = cl.sub(z, h0); in_ = cl.step(cl.f("ABSOLUTE", x), .34, .30)
    b1 = cl.mul(cl.step(cl.f("ABSOLUTE", cl.sub(up, .055)), .022, .018), in_); b2 = cl.mul(cl.step(cl.f("ABSOLUTE", cl.sub(up, .115)), .008, .005), in_); zig = cl.mul(cl.step(cl.f("ABSOLUTE", cl.sub(cl.sub(up, .165), cl.mul(cl.f("ABSOLUTE", cl.sub(cl.f("FRACT", cl.mul(an, 5.73)), .5)), .07))), .006, .003), in_)
    seed_ = cl.mul(cl.step(cl.cells(q, 17.0), .16, .10), cl.step(z, .98, .70)); mark = cl.f("MAXIMUM", cl.f("MAXIMUM", b1, b2), cl.f("MAXIMUM", zig, cl.mul(seed_, .9))); fad = cl.noise(q, 5.0, 6, .65); base_ = cl.mix(cl.mul(cl.step(fad, .35, .75), .30), cloth[0], tuple(min(1, .55 * c + .42) for c in cloth[0])); cc = cl.mix(mark, base_, cloth[1]); cc = cl.mix(cl.mul(cl.noise(q, 260, 2), .22), cc, (.10, .06, .05), "MULTIPLY")
    cr = cl.noise(cl.v("MULTIPLY", q, (1, 1, .45)), 15, 6, .62); c_ = cl.out(cl.leaf(cc, cc, .86, .30, normal=cl.bump(cl.add(cl.mul(cl.noise(q, 420, 2), .10), cr), .012, .8)))
    hm = wkit.surface(name + "_hair", hair, .42, Specular_IOR_Level=.4)[0]; ey = wkit.surface(name + "_eye", (.012, .008, .006), .06, Coat_Weight=1.0)[0]; mo = wkit.surface(name + "_mouth", (.10, .012, .014), .4)[0]; te = wkit.surface(name + "_teeth", (.86, .83, .76), .3)[0]
    o = mesh(name, V, F, col, [s_, c_, hm, ey, mo, te], attrs=dict(rest=V), matid=A); o.shape_key_add(name="Basis")
    for k in range(8):
        R, lift = poses(kind, k / 8); o.shape_key_add(name=f"p{k}").data.foreach_set("co", skin(V, W, solve(R, lift)).ravel())
    o.scale = (size,) * 3; return o


# ---- the real figures: bodies, heads, hair and clothes baked by bodies.py ----
CACHE = "/root/work/wideopen/worlds/people"
SEAT = {2: (.082, 1), 3: (.530, 1), 9: (.370, 1), 4: (.118, 0), 8: (.585, 0)}      # tone, woman
HAIR = {2: (.010, .007, .006), 3: (.012, .008, .006), 4: (.010, .007, .006), 8: (.085, .038, .016), 9: (.30, .27, .24)}; IRIS = {2: (.05, .022, .010), 3: (.06, .028, .012), 4: (.05, .022, .010), 8: (.10, .15, .12), 9: (.10, .06, .03)}
TONE = {2: (.082, .041, .026), 3: (.530, .335, .222), 4: (.118, .058, .035), 8: (.585, .375, .280), 9: (.370, .208, .130)}
_kit = {}


def kit(k):
    if k not in _kit:
        d = np.load(f"{CACHE}/cache/folk{k}.npz"); _kit[k] = {n: d[n] for n in d.files}
    return _kit[k]


def seats():
    return [k for k in SEAT if os.path.exists(f"{CACHE}/cache/folk{k}.npz")]


def about(d, deg):
    d = np.asarray(d, float) / np.linalg.norm(d); a = math.radians(deg); K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def person(name, col, seed=0, tone=(.36, .19, .11), hair=(.018, .011, .008), cloth=((.9, .55, .2), (.95, .85, .7)), kind="jump", size=1.0, skirt=1.0, curly=1.0, seat=None):
    """One dressed figure that throws its arms up, waves or jumps. seat picks the person (2 woman 38 dark, 3 woman 25, 9 woman 61 grey, 4 man 27 dark, 8 man 21 fair); else the nearest skin tone and the seed decide."""
    have = seats()
    if not have:
        return old_person(name, col, seed, tone, hair, cloth, kind, size, skirt, curly)
    child = size < .82
    if seat not in have:
        near = sorted(have, key=lambda k: abs(math.log(SEAT[k][0] / tone[0])) + (.9 if child and k != 3 else 0) + (.55 if skirt >= .5 and not SEAT[k][1] else 0)); seat = near[0] if child or len(near) < 2 or seed % 3 else near[1]
    d = kit(seat); u = float(d["u"]); hc = d["hc"]; Jp = {n: d["J_" + n].astype(float) for n in J}; woman = SEAT[seat][1]; rnd = np.random.default_rng(seed); V, F, W, A, UV, ANG = [], [], [], [], [], []; W_ = lambda v, only=None, sharp=5.0: weights(v, only, sharp, Jp)

    def put(v, f, w, mat, uv=None, ang=None):
        V.append(np.asarray(v, float)); F.append(np.asarray(f)); W.append(w); A.append(np.full(len(f), mat) if np.isscalar(mat) else mat); UV.append(uv if uv is not None else np.zeros((len(f), 4, 2))); ANG.append(ang if ang is not None else np.zeros(len(v)))

    def keep(v, f, ok):
        f = f[ok[f].all(1)]; q = np.zeros(len(v), bool); q[f.ravel()] = True; m = np.cumsum(q) - 1; return v[q], m[f], q
    zt = Jp["pelvis"][2] + .085 * u; hem = clock.lerp(.60, .30, skirt) * u; tz, tx, t0, t1 = d["torso"].T
    # skin: only what the clothes leave free
    v, f = d["body_v"], d["body_f"]; ok = (v[:, 2] > Jp["neck"][2] - .10 * u) & (np.abs(v[:, 0]) < .13 * u)
    for n in "lr":
        a, b = Jp["el_" + n], Jp["wr_" + n]; e = b - a; k = ((v - a) @ e) / (e @ e); ok |= (k > .30) & (np.linalg.norm(v - a - np.outer(k, e), axis=1) < .09 * u)
    ok |= v[:, 2] < ((hem + .26 * u) if woman else Jp["an_l"][2] + .16 * u); v, f, _ = keep(v, f, ok); put(v, f, W_(v), 0)
    v, r_ = d["hand_v"], d["hand_r"].astype(bool); w = np.where(r_[:, None], W_(v, ("ha_r", "fo_r")), W_(v, ("ha_l", "fo_l"))); put(v, d["hand_f"], w, 0)
    big = 1.20 if child else 1.0; neck = Jp["head"] + [0, 0, -.02 * u]; grow = lambda q: neck + (q - neck) * (1 + (big - 1) * np.clip((q[:, 2:3] - neck[2] + .02) / .05, 0, 1)); ix = list(BONES)

    def headw(v):
        z = (v[:, 2] - hc[2]) / float(d["hs"]); h = np.clip((z + .135) / .05, 0, 1); h = h * h * (3 - 2 * h); w = W_(v, ("neck", "chest")) * (1 - h)[:, None]; w[:, ix.index("head")] += h; return w
    v = d["head_v"]; put(grow(v), d["head_f"], headw(v), 4, d["head_uv"], d.get("head_s")); rigid = lambda n: np.eye(len(BONES))[[ix.index("head")] * n]
    v = d["eye_v"]; put(grow(v), d["eye_f"], rigid(len(v)), 3, ang=d["eye_a"]); v = d["teeth_v"]; tk = d["teeth_k"].astype(int); put(grow(v), d["teeth_f"], rigid(len(v)), 5 + tk[d["teeth_f"][:, 0]]); v, f = d["brow_v"], d["brow_f"]; n = v.shape[0] // 5; f = f[(f[:, 0] // 24) % 2 == 0]; v, f, _ = keep(v, f, np.ones(len(v), bool)); put(grow(v), f, rigid(len(v)), 2)
    # hair: every strand a thin three-sided tube
    P, rr = d["hair_p"][:, [0, 1, 2, 3, 4, 6, 8]].astype(float), d["hair_r"].astype(float) * 1.15; m, g = P.shape[:2]; t = np.gradient(P, axis=1); t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-9; a = np.cross(t, (.3, .2, .93)); a /= np.linalg.norm(a, axis=2, keepdims=True) + 1e-9; b = np.cross(t, a); an = np.arange(3) * 2 * np.pi / 3; rad = rr[:, None] * np.linspace(1, .45, g)
    v = (P[:, :, None] + rad[:, :, None, None] * (np.cos(an)[None, None, :, None] * a[:, :, None] + np.sin(an)[None, None, :, None] * b[:, :, None])).reshape(-1, 3); i = np.arange(3); f = np.concatenate([np.stack([j * 3 + i, j * 3 + (i + 1) % 3, (j + 1) * 3 + (i + 1) % 3, (j + 1) * 3 + i], 1) for j in range(g - 1)]); f = (f[None] + (np.arange(m) * g * 3)[:, None, None]).reshape(-1, 4); put(grow(v), f, rigid(len(v)), 2)
    # shirt or bodice, trousers or a skirt with folds, a sash
    v, f = d["shirt_v"], d["shirt_f"]; arm = np.abs(v[:, 0]) > .26 * u; v, f, _ = keep(v, f, (v[:, 2] > zt - .03 * u) | arm | (not woman)); put(v, f, W_(v), 1)
    if woman:
        nz, na = 44, 110; zz = np.linspace(zt + .012 * u, hem, nz); th = np.linspace(0, 2 * np.pi, na + 1)[:-1]; Z, T = np.meshgrid(zz, th, indexing="ij"); k = (zt + .012 * u - Z) / (zt + .012 * u - hem); hip = max(tx[(tz > .80 * u) & (tz < zt)].max(), .1)
        rx = np.maximum(np.interp(Z, tz, tx) + .020 * u, (tx[np.argmin(abs(tz - zt))] + .020 * u) + (hip + (.05 + .13 * skirt) * u - tx[np.argmin(abs(tz - zt))]) * k ** .85); cy = np.interp(Z, tz, (t0 + t1) / 2) * (1 - k); ry = np.maximum(np.interp(Z, tz, (t1 - t0) / 2) + .020 * u, rx * .80 * k + (np.interp(zt, tz, (t1 - t0) / 2) + .02 * u) * (1 - k)); fo = np.clip((k - .10) / .9, 0, 1) ** .8
        q = 9 * T + 1.4 * np.sin(2 * T + seed) + 1.0 * k; fold = 1 + .115 * fo * (np.sin(q) + .35 * np.sin(2 * q + 1) + .30 * np.sin(17 * T + seed + 2 * k)) + .010 * np.sin(31 * T + 7 * k); v = np.stack([rx * np.cos(T) * fold, ry * np.sin(T) * fold + cy, Z + .012 * fo * np.sin(9 * T + seed)], -1).reshape(-1, 3)
        wt = W_(v, ("pelvis", "spine"), 4); wl = W_(v, ("th_", "sk_"), 1.6); m_ = (np.clip((k - .12) / .55, 0, 1) * .92).reshape(-1, 1); put(v, grid(na, nz, True)[:, ::-1], wt * (1 - m_) + wl * m_, 1)
        zz = np.linspace(-.020, .042, 9) * u; Z, T = np.meshgrid(zz, th, indexing="ij"); bul = .031 * u + .006 * u * np.cos(Z / (.030 * u) * 1.4) + .0016 * u * np.sin(Z / u * 420 + 2 * np.sin(3 * T)); v = np.stack([(np.interp(zt + Z, tz, tx) + bul) * np.cos(T), (np.interp(zt + Z, tz, (t1 - t0) / 2) + bul) * np.sin(T) + np.interp(zt + Z, tz, (t0 + t1) / 2), zt + Z], -1).reshape(-1, 3); put(v, grid(na, 9, True), W_(v, ("pelvis", "spine")), 8)
    else:
        v, f = d["trous_v"], d["trous_f"]; put(v, f, W_(v, ("pelvis", "th_", "sk_", "fe_")), 8)
    N = [len(v) for v in V]; F = np.concatenate([f + k for f, k in zip(F, np.cumsum([0] + N[:-1]))]); V, W, A, UV, ANG = (np.concatenate(q) for q in (V, W, A, UV, ANG)); W = np.where(W > .002, W, 0); W /= W.sum(1, keepdims=True)
    # matter
    tint = tuple(float(np.clip(t / b, .45, 1.7)) for t, b in zip(tone, TONE[seat])) if not child else (1.0, 1.0, 1.0); lum = sum(tint) / 3; tint = tuple(.5 * t + .5 * lum for t in tint)
    sm = M(name + "_skin"); q = sm.attr("rest", vec=True); base = tuple(t * x for t, x in zip(tint, TONE[seat])); tn = sm.mix(sm.mul(sm.step(sm.noise(q, 14, 5, .6), .35, .7), .4), base, tuple(min(1, x * 1.3) for x in base)); s_ = sm.out(sm.skin(tn, .46, Subsurface_Weight=.15, Subsurface_Radius=(.02, .008, .004), Subsurface_Scale=.5, Normal=sm.bump(sm.noise(q, 160, 3), .0006)))
    hd = M(name + "_face"); im = bpy.data.images.load(f"{CACHE}/tex/face{seat}_colour.png", check_existing=True); uvn = hd.n("UVMap", uv_map="uv"); tx_ = hd.nt.nodes.new("ShaderNodeTexImage"); tx_.image = im; hd.nt.links.new(uvn, tx_.inputs[0]); q = hd.attr("rest", vec=True); f_ = hd.out(hd.skin(hd.mix(hd.mul(hd.step(hd.attr("ang"), .55, .95), .92), hd.mix(1.0, tx_.outputs[0], tint, "MULTIPLY"), HAIR[seat]), .44, Subsurface_Weight=.15, Subsurface_Radius=(.012, .005, .003), Subsurface_Scale=.4, Normal=hd.bump(hd.noise(q, 260, 3), .0004)))
    ey = M(name + "_eye"); a = ey.attr("ang"); e_ = ey.out(ey.skin(ey.mix(ey.step(a, 10.0, 11.5), (.004, .004, .004), ey.mix(ey.step(a, 27.5, 30.5), IRIS[seat], (.72, .68, .64))), .08, Coat_Weight=1.0))
    c_, c2 = [linen(name + n, cloth, hem, border, u) for n, border in (("_cloth", woman), ("_cloth2", None))]; hm = wkit.surface(name + "_hair", HAIR[seat], .38, Specular_IOR_Level=.45, Coat_Weight=.15, Coat_Roughness=.3)[0]
    te, gu, to = [wkit.surface(name + n, c, .28, Coat_Weight=.4)[0] for n, c in (("_teeth", (.72, .67, .58)), ("_gum", (.34, .085, .07)), ("_tongue", (.34, .10, .085)))]
    o = mesh(name, V, F, col, [s_, c_, hm, e_, f_, te, gu, to, c2], attrs=dict(rest=V, ang=ANG), matid=A); o.data.uv_layers.new(name="uv").data.foreach_set("uv", UV.astype("f4").ravel()); o.shape_key_add(name="Basis")
    # the poses were made for arms that hang 52 degrees down; these figures were built with 40. The palms turn to the front.
    adj = {n: rot("y", s * 12.3) for s, n in ((-1, "l"), (1, "r"))}
    for k in range(8):
        R, lift = poses(kind, k / 8); R = dict(R)
        for s, n in ((-1, "l"), (1, "r")):
            B = adj[n]; arm = Jp["wr_" + n] - Jp["el_" + n]; R["up_" + n] = R.get("up_" + n, np.eye(3)) @ B
            for b, tw in (("fo_", 40), ("ha_", 40)):
                R[b + n] = B.T @ R.get(b + n, np.eye(3)) @ B @ about(arm, s * tw)
        o.shape_key_add(name=f"p{k}").data.foreach_set("co", skin(V, W, solve(R, np.asarray(lift) * u, Jp)).ravel())
    o.scale = (size,) * 3; return o


def linen(name, cloth, hem, border, u):
    """Threads, soft creases, a little faded. border: a woven band at the hem and small stitched seeds above it. None = the second cloth, plain (sash, trousers)."""
    cl = M(name); q = cl.attr("rest", vec=True); x, y, z = cl.xyz(q); fad = cl.noise(q, 5.0, 6, .65); main = cloth[0] if border is not None else tuple(.80 * c for c in cloth[1]); cc = cl.mix(cl.mul(cl.step(fad, .35, .75), .30), main, tuple(min(1, .55 * c + .42) for c in main))
    if border:
        an = cl.f("ARCTAN2", y, x); up = cl.sub(z, float(hem)); b1 = cl.step(cl.f("ABSOLUTE", cl.sub(up, .055)), .022, .018); b2 = cl.step(cl.f("ABSOLUTE", cl.sub(up, .115)), .008, .005); zig = cl.step(cl.f("ABSOLUTE", cl.sub(cl.sub(up, .165), cl.mul(cl.f("ABSOLUTE", cl.sub(cl.f("FRACT", cl.mul(an, 5.73)), .5)), .07))), .006, .003); seeds = cl.mul(cl.step(cl.cells(q, 17.0), .16, .10), cl.step(z, .98, .70)); cc = cl.mix(cl.mul(cl.f("MAXIMUM", cl.f("MAXIMUM", b1, b2), cl.f("MAXIMUM", zig, cl.mul(seeds, .9))), cl.step(z, .98 * u, .90 * u)), cc, cloth[1])
    cc = cl.mix(cl.mul(cl.noise(q, 260, 2), .22), cc, (.10, .06, .05), "MULTIPLY"); cr = cl.noise(cl.v("MULTIPLY", q, (1, 1, .45)), 15, 6, .62); return cl.out(cl.leaf(cc, cc, .86, .25, normal=cl.bump(cl.add(cl.mul(cl.noise(q, 420, 2), .10), cr), .014, .85)))


def face(o, target, lead=0.0):
    """Turns a figure so that it looks towards a point (x, y)."""
    d = np.asarray(target[:2], float) - np.array(o.location[:2]); o.rotation_euler = (0, 0, math.atan2(-d[0], d[1]) + math.radians(lead)); return o


def person_keys(o, fr, T, phase=0.0, beats=2.0):
    ph = (T / (clock.BEAT * beats) + phase) % 1.0 * 8; i = np.floor(ph).astype(int) % 8; u = ph - np.floor(ph)
    for k in range(8):
        wkit.keys(o.data.shape_keys, f'key_blocks["p{k}"].value', fr, (i == k) * (1 - u) + ((i + 1) % 8 == k) * u)
