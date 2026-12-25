"""Hold Still: the lightning of 699 breaks the top off our tree (Zach, 24 December: "the top of the tree looks like the tree is broken ... our film doesn't show that"). Everything here counts in seconds of the finished film (film.real), not in the old clock.
    11.50 stroke, the wood splits and the top tips over; 12.20 free; 14.60 the thick end strikes the ground; 14.82 the crown end slams down. It lies there until the camera has passed it.
numbers only (pose, burst, needles): also used by air.py in the finishing. Blender part: put(T, year)"""
import numpy as np, math, film
ON = film.HOLD > 0; TS, TF, TI, TE = 11.50, 12.20, 14.60, 14.82; ZB = 68.5; YB = 699.58
SL = 1.3; _d = np.array([1., -.34, 0.]); D = _d / np.linalg.norm(_d); UP = np.array([0, 0, 1.]); AX = np.cross(UP, D)          # tips to the right and a little towards the camera
sm = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
R0 = float(film.radius(ZB, film.age(YB))); COM = np.array([0, 0, ZB + 5.8]); TH1 = math.radians(21.); PW = 2.1; _c = {}


def rot(ax, a):
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def gz(x, y):
    import ground; return np.asarray(ground.height(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))), float)


def _tip(u): return TH1 * (.10 * u + .90 * u ** PW) if u < 1 else TH1
def _solve():
    """constants of the flight: speeds go on where the tipping ends"""
    hinge = D * R0 * .55 + UP * ZB; c1 = hinge + D * SL + rot(AX, TH1) @ (COM - hinge); e = 1e-3; c0 = hinge + D * SL * (1 - e) ** 3 + rot(AX, _tip(1 - e)) @ (COM - hinge); v = (c1 - c0) / (e * (TF - TS)); w1 = (TH1 - _tip(1 - e)) / (e * (TF - TS)); n = TI - TF; k = 1.5; A = float(v @ D) * k;          # the burst throws it clear of the stem and of the branches below
    k2 = .55; th2 = math.radians(79.)
    winf = (th2 - TH1 - w1 * k2 * (1 - math.exp(-n / k2))) / (n - k2 * (1 - math.exp(-n / k2))); C1 = c1 + D * A * (1 - math.exp(-n / k)); butt = C1 + rot(AX, th2) @ (UP * (ZB - COM[2])); zland = float(gz(butt[0], butt[1])[0]) + R0 * .92; dz = zland - butt[2] - float(v[2]) * n; g = -2 * dz / n ** 2
    b = butt * [1, 1, 0] + UP * zland; L = 13.; tp = b + D * L; slope = math.atan2(float(gz(tp[0], tp[1])[0]) + .75 - zland, L); _c.update(hinge=hinge, c1=c1, v=v, w1=w1, k=k, A=A, k2=k2, winf=winf, g=g, butt=b, th2=th2, th3=math.pi / 2 - slope); return _c


def pose(T):
    """place in the standing tree -> place now: x' = R x + m"""
    q = _c or _solve(); h = q["hinge"]
    if T <= TS: return np.eye(3), np.zeros(3)
    if T <= TF: u = (T - TS) / (TF - TS); R = rot(AX, _tip(u)); return R, h - R @ h + D * SL * u ** 3
    if T <= TI:
        n = T - TF; th = TH1 + q["winf"] * n + (q["w1"] - q["winf"]) * q["k2"] * (1 - math.exp(-n / q["k2"])); c = q["c1"] + D * q["A"] * (1 - math.exp(-n / q["k"])) + UP * (q["v"][2] * n - q["g"] * n * n / 2)
    else:
        u = min((T - TI) / (TE - TI), 1.); x = min(max((T - TE) / .30, 0.), 1.); th = q["th2"] + (q["th3"] - q["th2"]) * (.35 * u + .65 * u * u) - math.radians(1.7) * math.sin(math.pi * x) * (1 - x) ** .6; s = min((T - TI) / .45, 1.); hop = .10 * math.sin(math.pi * min((T - TI) / .22, 1.)); c = q["butt"] + D * .55 * (1 - (1 - s) ** 2) + UP * hop - rot(AX, th) @ (UP * (ZB - COM[2]))
    R = rot(AX, th); roll = .55 * float(sm(TF - .1, TI + .1, T)); a = R @ UP; R = rot(a, roll) @ R; return R, c - R @ COM


def speed(T, x, e=.01): (R, m), (S, n) = pose(T - e), pose(T); return ((S @ x.T).T + n - (R @ x.T).T - m) / e
def when_at(z):
    """second at which the middle of the piece passes the height z on its way down"""
    if "way" not in _c: t = np.linspace(TS, TI, 400); _c["way"] = t, np.array([(lambda p: (p[0] @ COM + p[1])[2])(pose(x)) for x in t])
    t, h = _c["way"]; return np.interp(-np.asarray(z, float), -h[::1], t)


# --- numbers for the finishing: chips, needles, steam, dust -------------------------------------------------------------------------------------------
def _flight(P, v, e, k, g=9.81):
    """thrown with speed v, slowed by the air (k per second), after e seconds"""
    e = np.maximum(e, 0.)[:, None]; k = np.asarray(k, float)[:, None]; w = (1 - np.exp(-k * e)) / k; return P + v * w - UP * (g / k) * (e - w)


def bits(T):
    """-> place, size, colour number (0 fresh wood, 1 bark, 2 needles), share, age: everything small that flies"""
    if "bits" not in _c:
        g = np.random.default_rng(699); B = []
        n = 620; a = g.uniform(0, 6.283, n); s = np.stack([np.cos(a), np.sin(a), 0 * a], 1); P = s * R0 * g.uniform(.3, 1., (n, 1)) + UP * (ZB + g.normal(0, 1.1, (n, 1))); v = s * np.abs(g.normal(0, 13., (n, 1))) + UP * g.normal(5., 6., (n, 1)); B.append((P, v, TS + g.uniform(0, .10, n), 10 ** g.uniform(-1.5, -.65, n), (g.random(n) < .35) * 1, np.where(g.random(n) < .5, .5, 1.1)))
        n = 1500; b = TS + .05 + (TI - TS) * g.uniform(0, 1, n) ** 1.2; r = g.uniform(.4, 1., n) ** .5; h = g.uniform(0, 1, n); a = g.uniform(0, 6.283, n); X = np.stack([np.cos(a) * r * 3.4 * (1 - .75 * h), np.sin(a) * r * 3.4 * (1 - .75 * h), ZB + 1. + 14. * h], 1); P, v = np.zeros((n, 3)), np.zeros((n, 3))
        for i in range(n): R, m = pose(b[i]); P[i] = R @ X[i] + m; v[i] = speed(b[i], X[i:i + 1])[0]
        B.append((P, v * g.uniform(.2, .8, (n, 1)) + g.normal(0, 1.2, (n, 3)), b, g.uniform(.02, .065, n), np.where(g.random(n) < .12, 1, 2), g.uniform(1.6, 4., n)))
        R, m = pose(TE); n = 700; h = g.uniform(0, 1, n) ** 1.2; X = np.stack([g.normal(0, 1.5, n) * (1 - .7 * h), g.normal(0, 1.5, n) * (1 - .7 * h), ZB + 15. * h], 1); P = X @ R.T + m; P[:, 2] = gz(P[:, 0], P[:, 1]) + g.uniform(.1, .9, n); v = np.stack([g.normal(0, 3.2, n), g.normal(0, 3.2, n), np.abs(g.normal(4.6, 3.6, n)) + .4], 1); B.append((P, v, np.where(h < .3, TI, TE - .06) + .10 * g.random(n), 10 ** g.uniform(-1.9, -1.15, n), np.where(g.random(n) < .45, 1, 2), g.uniform(1.0, 3.2, n)))
        _c["bits"] = [np.concatenate([b[i] for b in B]) for i in range(6)]
    P, v, b, s, c, k = _c["bits"]; e = T - b; q = (e > 0) & (e < 3.2); p = _flight(P[q], v[q], e[q], k[q]); f = gz(p[:, 0], p[:, 1]) if q.any() else np.zeros(0); al = 1 - sm(2.2, 3.2, e[q]); ok = p[:, 2] > f + .02; return p[ok], s[q][ok], c[q][ok], al[ok], np.where(q)[0][ok]


def puffs(T):
    """steam and dust: place, radius, density, colour number (0 white steam of the stroke, 1 brown dust of the ground, 2 green grey dust of the needles)"""
    if "puffs" not in _c:
        g = np.random.default_rng(1699); B = []
        n = 90; a = g.uniform(0, 6.283, n); B.append((np.stack([np.cos(a) * R0, np.sin(a) * R0, ZB + g.normal(0, 1.4, n)], 1), np.stack([np.cos(a), np.sin(a), 0 * a], 1) * np.abs(g.normal(0, 9., (n, 1))) + UP * g.normal(2., 2.5, (n, 1)), TS + g.uniform(0, .06, n), g.uniform(.5, 1.5, n), np.zeros(n), np.full(n, .11), np.full(n, 1.5), np.full(n, 3.4)))
        n = 260; b = TS + .3 + (TI - TS - .3) * g.uniform(0, 1, n); X = np.stack([g.normal(0, 1.2, n), g.normal(0, 1.2, n), ZB + 14 * g.uniform(0, 1, n)], 1); P = np.array([pose(t)[0] @ x + pose(t)[1] for t, x in zip(b, X)]); B.append((P, g.normal(0, .7, (n, 3)), b, g.uniform(.5, 1.4, n), np.full(n, 2.), np.full(n, .038), np.full(n, 1.5), np.full(n, 3.4)))
        R, m = pose(TE); n = 560; h = g.uniform(-.05, 1, n); P = np.stack([0 * h, 0 * h, ZB + 14.5 * h], 1) @ R.T + m; s = np.where(g.random(n) < .5, -1., 1.); side = np.cross(D, UP); up = np.abs(g.normal(0, 1., n)) * g.choice([1.6, 4.2, 7.5], n, p=[.35, .40, .25]); v = side * (s * np.abs(g.normal(0, 5.2, n)))[:, None] + D * g.normal(1.0, 3.2, (n, 1)) + UP * up[:, None]; P[:, 2] = gz(P[:, 0], P[:, 1]) + .25; B.append((P, v, np.where(h < .3, TI, TE - .05) + g.uniform(0, .10, n), 10 ** g.uniform(-.15, .38, n), np.where(g.random(n) < .85, 1., 2.), np.full(n, .062), g.uniform(1.5, 3.0, n), np.full(n, 1.9)))          # the blow throws the dry ground up as high as a house, then the dust drifts off
        _c["puffs"] = [np.concatenate([b[i] for b in B]) for i in range(8)]
    P, v, b, r, c, a, life, dg = _c["puffs"]; e = T - b; q = (e > 0) & (e < life); e = e[q]; w = ((1 - np.exp(-dg[q] * e)) / dg[q])[:, None]; p = P[q] + v[q] * w + np.stack([.45 * e, .10 * e, .30 * e * (c[q] < 2) - .5 * e * (c[q] == 2)], 1); p[:, 2] = np.maximum(p[:, 2], gz(p[:, 0], p[:, 1]) + .15) if len(p) else p[:, 2]
    return p, r[q] * (.35 + 1.0 * (1 - np.exp(-3. * e))), a[q] * sm(0, .05, e) * (1 - sm(.25, 1., e / life[q])), c[q], np.where(q)[0]


def give_way(p, T):
    """the living branches under the break on that side are struck down as the piece passes, and swing back. p = places -> how far they move (metres)"""
    if not TS < T < 17.: return None
    r = np.hypot(p[:, 0], p[:, 1]); az = np.degrees(np.arccos(np.clip((p[:, 0] * D[0] + p[:, 1] * D[1]) / np.maximum(r, 1e-6), -1, 1))); w = (1 - sm(22., 52., az)) * np.clip(r / 6., 0, 1.3) ** 1.6 * (1 - sm(ZB, ZB + 1.5, p[:, 2])); k = w > .003
    if not k.any(): return None
    e = T - when_at(p[k, 2] + 1.) + .10; s = np.where(e > 0, sm(0, .16, e) * np.exp(-1.7 * np.maximum(e, 0)) * np.cos(6.2 * np.maximum(e - .16, 0)), 0.); m = np.zeros((len(p), 3)); m[k, 2] = -2.3 * w[k] * s; m[k, :2] = -D[:2] * (.8 * w[k] * np.abs(s))[:, None]; return m


# --- Blender ------------------------------------------------------------------------------------------------------------------------------------------
def shards(g, n, r, up, long, z0, deep=.6):
    """a torn end: n long splinters that stand on a round of radius r at the height z0, pointing up (+1) or down (-1)"""
    V, F, C = [], [], []; k = 0
    for i in range(n):
        q = g.uniform(0, 1) ** .55; a = g.uniform(0, 6.283); c = np.array([math.cos(a) * q * r, math.sin(a) * q * r, z0 - up * deep]); L = deep + float(np.clip(g.lognormal(math.log(long), .55), .15, 3.2)) * (.45 + .75 * q); w = g.uniform(.05, .17) * (1.3 if q > .75 else 1.); t = w * g.uniform(.35, .7); o = np.array([math.cos(a), math.sin(a), 0.]); s = np.array([-o[1], o[0], 0.]); ax = UP * up + o * g.normal(.03, .07) + s * g.normal(0, .06); ax /= np.linalg.norm(ax); m = 5
        for j in range(m): u = j / (m - 1); e = 1 - u ** 1.6 * .93; p = c + ax * L * u + s * .05 * math.sin(u * 4 + i) * u; V += [p + s * w * e, p + o * t * e, p - s * w * e, p - o * t * e]; C += [[g.uniform(.35, 1.), 1. if q < .8 and g.random() < .55 else 0., 1., 0.]] * 4
        for j in range(m - 1):
            for x in range(4): a_, b_ = k + j * 4 + x, k + j * 4 + (x + 1) % 4; F += [[a_, b_, b_ + 4], [a_, b_ + 4, a_ + 4]]
        F += [[k + (m - 1) * 4 + x for x in (0, 1, 2)], [k + (m - 1) * 4 + x for x in (0, 2, 3)]]; k += m * 4
    return dict(v=np.array(V), f=np.array(F, np.int32), c=np.array(C, float))


_o = {}
def _flat(P, T):
    """places of the lying piece: nothing reaches into the ground, broken branches are pressed flat on it. P in the standing tree -> the same, bent"""
    R, m = pose(T); W = P @ R.T + m; low = np.hypot(W[:, 0], W[:, 1]) > 2.
    if W[:, 2].min() > 6.: return P, None
    f = gz(W[:, 0], W[:, 1]); h = np.abs(np.sin(P[:, 0] * 91.7 + P[:, 2] * 37.3 + P[:, 1] * 53.9)); lim = f + .06 + .42 * h; k = low & (W[:, 2] < lim); W2 = W.copy(); W2[k, 2] = lim[k] - .10 * np.exp(-(lim[k] - W[k, 2])); return (W2 - m) @ R, k


def put(T, year):
    """call for every picture before the year 760: makes the broken piece, moves it; the standing rest is made by green_grow (branches) and trunk.py (stem), which ask cut()"""
    import bpy, green_bpy as B, green_mesh as G, green_tip2 as N2
    from mathutils import Matrix
    C = bpy.data.collections.get("green_top"); on = ON and T >= TS and year < 760 and T < 19.4
    if C is not None: C.hide_render = C.hide_viewport = not on
    if not on: return
    if C is None:
        from green_today import torn_mat
        C = B.coll("green_top"); a = film.age(YB); N2.film_state(a); h = N2._f; h.cut = (ZB, 1e9); _, st = N2.film_state(a); h.cut = (-1e9, 1e9); _o["st"] = st; e = _o["e"] = bpy.data.objects.new("hs_top", None); bpy.context.scene.collection.objects.link(e); e.rotation_mode = "QUATERNION"; g = np.random.default_rng(5); t_ = torn_mat()
        s, uv = h.stem(a, ZB - .05); m = N2.stem_mat2(); q = B.soupobj("top_stem", C, s, m, True, uv); q["grown"] = 1.; l = B.soupobj("top_leader", C, h.leader(a), N2.leaf_mat2()); l["olive"] = float(N2.olive(st["H"])); B.soupobj("top_torn", C, shards(g, 150, R0 * .96, -1., .75, ZB), t_); B.soupobj("top_stump", C, shards(g, 170, R0 * .96, 1., .85, ZB - .05), t_); _o["wood"] = G.join(st["wood"]); print("topfall: the piece has", {k: len(v["pos"]) for k, v in st.items() if isinstance(v, dict)}, "R0", round(R0, 2), "lands at", (_c or _solve())["butt"].round(1).tolist(), "g", round(_c["g"], 1), "turn", round(math.degrees(_c["winf"]), 1), flush=True)
    st = dict(_o["st"]); w = dict(_o["wood"]); w["v"], k = _flat(np.asarray(w["v"], float), T)
    for n in ("plume", "limb", "cone", "spray", "bough"):
        q = st.get(n)
        if q is None or not len(q["pos"]): st.pop(n, None); continue
        q = dict(q); p, k = _flat(np.asarray(q["pos"], float), T); q["pos"] = p
        if k is not None and "R" in q:                                       # what points into the ground lies down on it
            R, m = pose(T); X = np.asarray(q["R"], float); W = np.einsum("ij,njk->nik", R, X); d = W[:, :, 2]; P = p @ R.T + m; f = gz(P[:, 0], P[:, 1]); size = np.asarray(q["scl"], float) * .8; end = P[:, 2] + d[:, 2] * size; bad = (end < f + .05) & (P[:, 2] < f + 2.5)
            if bad.any():
                dz = np.clip((f[bad] + .05 - P[bad, 2]) / np.maximum(size[bad], .05), -1., .5); dn = d[bad].copy(); dn[:, 2] = np.maximum(dn[:, 2], dz); dn /= np.linalg.norm(dn, axis=1)[:, None]; x = W[bad, :, 0]; x = x - dn * (x * dn).sum(1)[:, None]; x /= np.maximum(np.linalg.norm(x, axis=1), 1e-6)[:, None]; W[bad] = np.stack([x, np.cross(dn, x), dn], -1); q["R"] = np.einsum("ji,njk->nik", R, W)
        st[n] = q
    B.soupobj("top_wood", C, w, N2.wood_mat2(), True); N2.film_put(st, C, "top_d_", None); e = _o["e"]; back = Matrix.Translation((-COM[0], -COM[1], -COM[2]))
    for o in C.objects:
        if o.name == "top_stump": continue
        if o.parent != e: o.parent = e; o.matrix_parent_inverse = back
    e.animation_data_clear(); last = None; h_ = _o.get("h", 1 / 60.)
    for i, d in ((0, -1), (2, 1), (1, 0)):
        R, m = pose(T + d * h_); M = Matrix(R.tolist()); q = M.to_quaternion(); q = q if last is None or last.dot(q) >= 0 else -q; last = q; e.location = (R @ COM + m).tolist(); e.rotation_quaternion = q; e.keyframe_insert("location", frame=i); e.keyframe_insert("rotation_quaternion", frame=i)


def cut(year, T=None):
    """height at which the standing tree ends"""
    T = film.real(film.now_t()) if T is None else T; return ZB if ON and T >= TS and year < 760 else 1e9
