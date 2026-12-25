"""Camp of about 1400 (Western Mono families) and 1858 (family, two guides, a settler): who they are (GROUPS, built by folk_past.py) and who walks when (film)."""
import folk_past as P, math
from folk_past import *
C, G = ({k: dict(v) for k, v in x.items()} for x in (P.CAMP, P.GUIDES)); GROUPS = dict(camp=C, guides=G)
HIDES = [(.135, .082, .043), (.104, .062, .034), (.165, .106, .060), (.090, .058, .035), (.122, .074, .040)]; FIB = (.158, .100, .056)      # smoked buckskin, plant fibre, muted
PESTLE = (.215, .345); PSCALE = (.64, .64, 1.68)      # hand above the lip of the hole: low, high; the stone of things.py is .25 m, hers .42 m
for k, v in C.items(): v["gait"] = "run" if k in (5, 6) else "walk"; v["extra"] = lambda W, col, mt, name, k=k: extras(W, col, mt, name, "camp", k)
for k, v in G.items(): v["gait"] = "walk"; v["shoe"] = (.050, .031, .018); v["extra"] = lambda W, col, mt, name, k=k: extras(W, col, mt, name, "guides", k)
for v in (*C.values(), G[1], G[2]): v["long"] = 0                      # hair is made below
at_ = lambda x, y: (lambda: np.array([x, y], float))
C[1].update(top=TEE_M, at=lambda: (round_the_stone(), slab(0, -.40))[1], floor=lambda: slabz(0, -.52), shirt=HIDES[0], pants=HIDES[1], pestle=PESTLE)
C[1]["pose"] = B(kneel=1, lean=76, pelvis=41, side=14, foot_l=(.11, .26, 4, 62), foot_r=(-.11, .26, 4, 62), hip=(0, -.12), hand_l=B(at=(.215, -.205, .060), fingers=(.22, -.97, -.06), palm=(0, -.02, -1), curl=(.02, .04, .05, .03), thumb=.0, pole=(.9, .5, 0)))      # leans on her left hand
C[2]["pose"] = B(**{"hand_" + q: B(rel=(sg * .062, -.215, -.285), fingers=(-sg * .30, -.95, .12), palm=(-sg * .55, .05, .85), curl=(.25, .28, .32, .36), thumb=.1, pole=(sg * .9, .7, -.5)) for q, sg in (("l", 1), ("r", -1))}, **st(2))
C[2].update(top=TEE_M, shirt=HIDES[4], pants=FIB, hold="lr")
C[3].update(at=at_(-1.35, 7.25), bare=0, top=TEE_M, shirt=HIDES[1], skirt=.02, pants=HIDES[3])
for k, s_, p_ in ((4, 2, 2), (5, 0, 0), (6, 4, 4)): C[k].update(bare=0, top=TEE_M, shirt=HIDES[s_], skirt=(.03, -.02, .09)[k - 4], pants=HIDES[p_])
C[5]["pants"] = FIB
def poses():
    """what Person.stand cannot do: legs crossed on the ground (old man)"""
    import folk_person as PE; from folk_human import unit, axang
    if hasattr(PE.Person, "plain_stand"): return
    old = PE.Person.plain_stand = PE.Person.stand
    def stand(w):
        old(w)
        if not w.name.startswith("folkp_camp7"): return w
        h, k = w.h, w.s; I = h.I; mid = (h.P[I["thigh_l"]] + h.P[I["thigh_r"]]) / 2; h.root = h.root + np.array([0, 0, .100 * k + w.gz(0, 0)]) - mid; h.fk()
        for q, sg, a, up in (("l", 1, (-.085, -.345, .072), .24), ("r", -1, (.065, -.205, .076), .20)):
            a = np.array(a) * k; a[2] += w.gz(a[0], a[1]); h.limb("thigh_" + q, "calf_" + q, "foot_" + q, a, np.array([sg, -.45, up]), .9995); c = h.G[I["calf_" + q]]; h.glob("foot_" + q, c @ axang(np.array([1., 0, 0]), math.radians(38 if q == "l" else 50))); h.set(**{"ball_" + q: (0, 0, 0)})
        h.fk(); [w.arm(q, sg) for q, sg in (("l", 1), ("r", -1))]; w.say.append("sits: " + str({n: np.round(h.P[I[n]], 2).tolist() for n in ("thigh_l", "calf_l", "foot_l", "ball_l", "calf_r", "foot_r", "ball_r", "hand_l", "hand_r", "upperarm_l")})); return w
    PE.Person.stand = stand


def round_the_stone():
    """her fist goes round something as thick as the pestle (folk_past closes it for a thin bar); called when she is built"""
    import folk_person as PE
    if hasattr(PE.Person, "thin_grip"): return
    old = PE.Person.thin_grip = PE.Person.grip
    def grip(w, q, point, axis, palm, curl=None, pole=None):
        if not w.name.startswith("folkp_camp1"): return old(w, q, point, axis, palm, *([curl] if curl else []), pole=pole)
        old(w, q, point, axis, palm, (.42, .42, .46, .52), pole); a = w.spec["hand_" + q]; f = np.asarray(a["fingers"], float); a["at"] = a["at"] + f / np.linalg.norm(f) * .008; a["thumb"] = .5; w.arm(q, 1 if q == "l" else -1); return w
    PE.Person.grip = grip


ARMS = lambda l, a=.05: B(hand_l=B(rel=(.045, -a, -l), fingers=(0, -.35, -1), palm=(-1, .2, 0), curl=.35), hand_r=B(rel=(-.045, -a * .3, -l), fingers=(0, -.25, -1), palm=(1, .2, 0), curl=.35))
C[4].update(at=at_(-6.05, -1.02), az=350, pose=B(**ARMS(.27), **st(3, .9), cut=B(shirt=TEE_M, tuck=0, placket=0, pockets=0, loose=.036, grow=.06, bag=.010, close=0, folds=0, seed=11, short=.03))); C[4].pop("skirt")
C[5].update(at=at_(-6.35, -3.10), az=8, pose=B(lean=7, **ARMS(.29, .10), **st(0, .8))); C[6].update(at=at_(-6.90, -2.35), az=22, pose=B(lean=8, **ARMS(.31, .08), **st(3, .9)))
C[7].update(shirt=HIDES[3], pants=HIDES[1]); C[7].pop("skirt")      # leggings
for k in (1, 2, 3, 4, 5, 6): C[k].update(tan=1.5, mt=B(mul=(.41, .280, .200)))
C[7]["pose"] = B(lean=12, pelvis=-2, foot_l=(.10, -.30), foot_r=(-.10, -.25), hip=(0, .28), hand_l=B(rel=(.075, -.235, -.265), fingers=(.12, -.9, -.45), palm=(0, .4, -.9), curl=.3), hand_r=B(rel=(.03, -.37, -.13), fingers=(.05, -.95, .12), palm=(0, -.45, -.9), curl=.12), cut=B(shirt=TEE_M, tuck=0, placket=0, pockets=0, loose=.036, grow=.06, bag=.0, close=0, folds=0, seed=14, short=.03))      # sits cross-legged, one hand on the knee, one palm towards the fire
C[7]["seat"] = 0.
FIRE_AT = np.array([-3.80, 6.48]); C[7]["at"] = lambda: (poses(), pol(338., 7.4))[1]; C[7]["az"] = lambda: float(np.degrees(np.arctan2(*(FIRE_AT - pol(338., 7.4)))) % 360)
G[1].update(at=at_(-4.6, 3.9), az=150, shirt=(.170, .128, .082), pants=HIDES[1]); G[2].update(at=at_(-5.6, 3.3), az=196, shirt=(.055, .050, .046), pants=HIDES[3], stick="r", hold="r", pose=B(hand_r=B(at=(-.29, -.20, 1.02), fingers=(.12, -1, -.22), palm=(1, .12, 0), curl=(.62, .64, .66, .68), thumb=.6), hand_l=B(rel=(.05, -.02, -.50), fingers=(0, -.25, -1), palm=(-1, .2, 0), curl=.35), fz_l=.0085, fz_r=.0062, **st(2, 1.05))); G[3].update(at=at_(-4.0, 5.4), az=146, shirt=(.125, .046, .034))
for k, v in G.items(): v["pose"] = {**v["pose"], "shaft": .105, "cut": B(shirt=SHIRT, tuck=v.get("tuck", 0), placket=1, pockets=0, loose=.026, grow=.06, bag=-.008, grow2=.06, bend2=.10, hem=.022, close=.4, folds=1.9, seed=k + 7, **({"waist": 0.} if v.get("tuck") else {}))}      # legs of the trousers near the leg, breaking over the shoe
# hair: tail (length behind the neck), plaits (two, length), loose (length); n = strands; fringe: where strips of hide hang (h hem of the shirt, s sleeves, k skirt), fibre: skirt of strands
HAIR = dict(camp={1: B(tail=.23, back=1), 2: B(plaits=.24), 3: B(tail=.17), 4: B(tail=.06, thin=.8), 5: B(plaits=.17, thin=.8), 6: B(tail=.09, thin=.8), 7: B(tail=.13, thin=.8)}, guides={1: B(tail=.16), 2: B(tail=.19)})
TRIM = dict(camp={1: B(fringe="hk"), 2: B(fringe="s", fibre=1), 3: B(fringe="sk"), 4: B(fringe="k"), 5: B(fringe="s", fibre=1), 6: B(fringe="sk"), 7: B(fringe="sh")}, guides={1: {}, 2: {}})


# --- clothes and hair of one person --------------------------------------------------------------------------------------------------------
def hide(name, col, seed):
    """brain-tanned, smoked deerskin: soft, darker where hands and grease come, paler where it rubs, uneven from the smoke"""
    import folk_lib as L
    m = L.M(name); o = m.obj(); r = np.random.default_rng(seed); mp = m.n("ShaderNodeMapping"); mp.inputs["Location"].default_value = tuple(float(x) for x in r.uniform(0, 30, 3)); m.t.links.new(o, mp.inputs["Vector"]); co = mp.outputs[0]; big, mid, sm = m.noise(3.2, 4, .55, co=co), m.noise(11, 6, .62, co=co), m.noise(55, 6, .65, co=co); g = m.n("ShaderNodeNewGeometry"); pt = g.outputs["Pointiness"]; x = lambda *f: tuple(float(a * b) for a, b in zip(col, f))
    c = m.mix(m.map(big, .34, .68), x(.62, .56, .50), x(1.18, 1.20, 1.24)); c = m.mix(m.map(mid, .46, .74, 0, .60), c, x(.46, .40, .36)); c = m.mix(m.map(sm, .52, .78, 0, .40), c, x(1.55, 1.60, 1.70)); c = m.mix(m.map(pt, .52, .60, 0, .45), c, x(1.7, 1.75, 1.85)); c = m.mix(m.map(pt, .48, .42, 0, .6), c, x(.40, .36, .32))
    m.set(Base_Color=c, Roughness=m.map(mid, .3, .7, .92, .74), Sheen_Weight=.10, Sheen_Roughness=.5, Specular_IOR_Level=.24, Normal=m.bump(m.math("ADD", m.math("MULTIPLY", mid, .0060), m.math("ADD", m.math("MULTIPLY", sm, .0022), m.math("MULTIPLY", m.noise(420, 2), .0004))), 1.)); return m.m


def rim(v0, F):
    """open edges of a cloth -> pairs of points"""
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); s = np.sort(e, 1); u, i, c = np.unique(s, axis=0, return_index=True, return_counts=True); return e[i[c == 1]]


def strips(W, v0, F, new, pick, L_, seed, gap=.0065, r=.0016):
    """fringe: thin strips of hide that hang from an open edge; pick(rest points) -> which edge"""
    from folk_human import normals
    g = np.random.default_rng(seed); s = W.s; E = rim(v0, F); E = E[pick(v0[E].mean(1))]; N = normals(new, F); inner = np.zeros_like(new); cnt = np.zeros(len(new)); a = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); a = np.r_[a, a[:, ::-1]]; edge = np.zeros(len(new), bool); edge[E.ravel()] = True; m = edge[a[:, 0]] & ~edge[a[:, 1]]; np.add.at(inner, a[m, 0], new[a[m, 0]] - new[a[m, 1]]); X = []
    for i, j in E:
        ln = np.linalg.norm(new[i] - new[j]); n = int(ln / (gap * s) + g.random())
        for u in g.random(n):
            p = new[i] * (1 - u) + new[j] * u; q = inner[i] * (1 - u) + inner[j] * u; q = q / (np.linalg.norm(q) + 1e-9); nn = N[i] * (1 - u) + N[j] * u; d = q * .7 + np.array([0, 0, -.5]) + nn * .10 + g.normal(0, .10, 3); l = L_ * s * g.uniform(.55, 1.1); Q = [p - q * .004 + nn * .0025]
            for _ in range(6): d = d * .72 + np.array([0, 0, -1.]) * .28 + g.normal(0, .03, 3); d /= np.linalg.norm(d); Q.append(Q[-1] + d * l / 6)
            X.append(Q)
    X = np.array(X); X[..., 2] = np.maximum(X[..., 2], floor_of(W, X) + .003); return X, np.linspace(r, r * .75, 7)


def floor_of(W, X): return np.array([W.gz(x, y) for x, y in X[..., :2].reshape(-1, 2)]).reshape(X.shape[:-1])


def fibre(W, seed, n=1500):
    """skirt of shredded bark and plant fibre: strands that hang from the waist, laid over the simulated skirt (rows of 112 points)"""
    from folk_human import normals
    g = np.random.default_rng(seed); new, F = W.h.trousers; N = normals(new, F); V, N = new.reshape(-1, 112, 3), N.reshape(-1, 112, 3); nz = len(V); K = 12; a = g.uniform(0, 112, n); top = np.where(g.random(n) < .55, .03, g.uniform(.05, .55, n)); X = np.zeros((n, K, 3)); wob = np.cumsum(g.normal(0, .30, (n, K)), 1); lift = g.uniform(.002, .013, n)
    for k in range(K - 2):
        z = (top + (1 - top) * k / (K - 3)) * (nz - 1); i = np.minimum(z.astype(int), nz - 2); f = (z - i)[:, None]; b = (a + wob[:, k]) % 112; j = b.astype(int) % 112; w = (b - b.astype(int))[:, None]; at = lambda A: (A[i, j] * (1 - w) + A[i, (j + 1) % 112] * w) * (1 - f) + (A[i + 1, j] * (1 - w) + A[i + 1, (j + 1) % 112] * w) * f; X[:, k] = at(V) + at(N) * (lift * (.4 + .6 * k / (K - 3)))[:, None]
    for k in (K - 2, K - 1): d = X[:, k - 1] - X[:, k - 2]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; d = d * .5 + np.array([0, 0, -.5]) + g.normal(0, .08, (n, 3)); X[:, k] = X[:, k - 1] + d * (g.uniform(.008, .032, n) * W.s)[:, None]
    X[..., 2] = np.maximum(X[..., 2], floor_of(W, X) + .003); return X, np.linspace(.0021, .0014, K)


def hairline(h):
    """rest points -> metres above the hairline (negative: bare forehead, temple, cheek)"""
    import folk_dress as DR
    c, rx, ry, br, top = DR.head_box(h); s = h.k / .1; low = min(.030, .30 * (top - br))
    def f(p): a = np.degrees(np.arctan2(np.abs(p[..., 0]), -(p[..., 1] - c[1]))); return p[..., 2] - br - s * np.interp(a, [0, 28, 42, 56, 68, 80, 92, 100], [low, low, low * .97, low * .66, -.004, -.026, -.066, -.30])
    return f


def combed(W, q, seed):
    """hair combed from a parting (plaits) or straight back (tail) and tied: the shape of the head stays visible -> strands on the head, strands of tail or plaits, ties; all in the frame of the posed person"""
    import folk_human as H, folk_dress as DR; from folk_human import unit; from folk_tack import tree, cast, near
    h, s = W.h, W.s; DR.scalp_mask(h); g = np.random.default_rng(seed); b = h.b; v = h.v0; fb = [[int(x) for x in b["F"][i]] for i in b["body"]]; TR = tree(v[:13380], fb); c, rx, ry, br, top = DR.head_box(h); C_ = c + np.array([0, .012, -.012]) * s; two = "plaits" in q; n = int(2700 * q.get("thin", 1.)); K = 12
    hl = hairline(h)
    F = np.array([[int(x) for x in (list(b["F"][i]) + [b["F"][i][-1]])[:4]] for i in H._c["scalpF"]]); A = np.linalg.norm(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]), axis=1) * (hl(v[F].mean(1)) > 0); j = g.choice(len(F), n, p=A / A.sum()); w = g.dirichlet([1, 1, 1, 1], n); R0 = (v[F[j]] * w[..., None]).sum(1); R0 = R0[hl(R0) > np.abs(g.normal(0, .003, n)) * s]; n = len(R0); d0 = unit(R0 - C_); sg = np.where(R0[:, 0] + g.normal(0, .0025, n) > 0, 1., -1.)
    def knot(sx):
        o = np.array([.35 * sx, c[1] + .030 * s, br - .118 * s]) if two else np.array([0, c[1] + .40, br - .112 * s]); p, m = cast(TR, o, (-sx, 0, 0) if two else (0, -1, 0), .8); return p + (np.array([sx, .35, 0]) if two else np.array([0, 1., 0])) * .012 * s
    Kn = {1.: knot(1.), -1.: knot(-1.)} if two else {1.: knot(0), -1.: knot(0)}; kn = np.array([Kn[x] for x in sg]); d1 = unit(kn - C_); via = unit(np.stack([sg * .80, np.full(n, .16), np.full(n, .62)], 1)) if two else unit(d0 + np.array([0, .95, .22])); lift = (.0025 + .0065 * g.random(n) ** 1.2) * s; cl = g.normal(0, 1, (90, 3))[g.integers(0, 90, n)]; X = np.zeros((n, K, 3)); off = g.normal(0, .0045 * s, (n, 3))
    for k in range(K):
        u = k / (K - 1); d = unit(d0 * (1 - u) ** 2 + via * 2 * u * (1 - u) + d1 * u * u + cl * .012 * math.sin(math.pi * u)); r = np.zeros(n)
        for i in range(n): p, m = cast(TR, C_, d[i], .35 * s); r[i] = np.linalg.norm(p - C_) if p is not None else np.nan
        X[:, k, 0] = r; X[:, k, 1:] = d[:, :2]; X[:, k] = C_ + d * np.where(np.isnan(r), np.linalg.norm(kn - C_, axis=1), np.clip(r, 0, .165 * s))[:, None] + d * (lift * min(1, k / 2.5))[:, None]; e = np.clip((u - .72) / .28, 0, 1); e = e * e * (3 - 2 * e); X[:, k] = X[:, k] * (1 - e) + (kn + off) * e
    for _ in range(2): X[:, 1:-1] = X[:, 1:-1] * .5 + (X[:, :-2] + X[:, 2:]) * .25
    i = h.I["head"]; pose = lambda p: (p - h.J[i]) @ h.G[i].T + h.P[i]; X = pose(X.reshape(-1, 3)).reshape(X.shape); body = h.body()[:13380]; sv, sF = h.shirt; T = tree(np.concatenate([body, sv]), fb + [[int(x) + len(body) for x in f] for f in sF]); out, ties = [], []
    for sx in ((1., -1.) if two else (1.,)):
        L_ = q["plaits" if two else "tail"] * s; M_ = 40; p = pose(Kn[sx]); Z = [p]; rad = (.0125 if two else .015) * s; d = unit(np.array([sx * .5, -.35, -.6]) if two else np.array([0, 1., .1]) if q.get("back") else np.array([0, .45, -.9]))
        for k in range(1, M_):
            d = unit(d * .70 + (np.array([sx * .04, -.42 * math.exp(-k / 14), -1.]) if two else np.array([0, 1., -.22]) if q.get("back") else np.array([0, .10, -1.])) * .30); y = Z[-1] + d * L_ / (M_ - 1)
            for _ in range(3):
                a, m, dd = near(T, y); gp = (y - a) @ m
                if dd < .08 and gp < rad: y = y + m * (rad - gp)
            d = unit(y - Z[-1]); Z.append(Z[-1] + d * L_ / (M_ - 1))
        Z = np.array(Z)
        for _ in range(4): Z[1:-1] = Z[1:-1] * .5 + (Z[:-2] + Z[2:]) * .25
        t_ = unit(np.gradient(Z, axis=0)); a = unit(np.cross(t_, np.array([0, 1., 0]) if two else np.array([1., 0, 0]) if abs(t_[5][0]) < .8 else np.array([0, 1., 0]))); b_ = np.cross(t_, a); u = np.linspace(0, 1, M_); 
        if two:
            nh = int(75 * q.get("thin", 1.) ** .5); per = max(3, round(L_ / (.040 * s))); fat = np.interp(u, [0, .1, .85, .90, 1], [.9, 1, .75, .45, .9])
            for j3 in range(3): ph = 2 * np.pi * (per * u + j3 / 3); o = np.sin(ph) * .0085 * s * fat, np.sin(2 * ph) * .0048 * s * fat; w = g.normal(0, .46, (nh, 2)); w /= np.maximum(1, np.linalg.norm(w, axis=1))[:, None]; rr = .0066 * s * fat; Y = Z[None] + a[None] * (o[0][None] + w[:, :1] * rr[None])[..., None] + b_[None] * (o[1][None] + w[:, 1:] * rr[None])[..., None]; out.append(Y)
        else:
            nh = int(330 * q.get("thin", 1.)); w = g.normal(0, .5, (nh, 2)); w /= np.maximum(1, np.linalg.norm(w, axis=1))[:, None]; fat = np.interp(u, [0, .06, .35, .8, 1], [.0095, .009, .0155, .011, .004]) * s; wv = np.sin(u[None] * 9 * g.uniform(.6, 1.4, (nh, 1)) + g.uniform(0, 6.3, (nh, 1))) * .0016 * u[None]; e = g.uniform(.78, 1., nh); f = [np.stack([np.interp(u * x, u, Z[:, i_]) for i_ in range(3)], 1) for x in e]; out.append(np.array(f) + a[None] * (w[:, :1] * fat[None] + wv)[..., None] + b_[None] * (w[:, 1:] * fat[None])[..., None])
        for at in ((.90,) if two else (.045,)): i_ = int(at * (M_ - 1)); r_ = (.0075 if two else .0115) * s; ties.append((np.array([Z[i_] - t_[i_] * .009 * s, Z[i_], Z[i_] + t_[i_] * .009 * s]), np.array([.9, 1.05, .9]) * r_))
    return X, np.linspace(.0013, .0010, K), np.concatenate(out), np.linspace(.0012, .0009, 40), ties


def extras(W, col, mt, name, g, k):
    """hair, hide, fringe, fibre; stores the stroke of the pestle as a plain attribute so that it does not fight with the steps"""
    import bpy, folk_lib as L; from folk_tack import tree, tube
    h = W.h; ob = lambda n: bpy.data.objects.get(name + "_" + n); put = lambda n, X, r, m: L.curves(name + "_" + n, W.w(X.reshape(-1, 3)).reshape(X.shape), r, m, col); T, q = TRIM[g].get(k), HAIR[g].get(k); D = GROUPS[g][k]
    if g == "camp": mt["shirt"] = hide(name + "_hide1", D["shirt"], k); ob("shirt").data.materials[0] = mt["shirt"]
    if T is not None and "fibre" not in T: mt["trousers"] = hide(name + "_hide2", D["pants"], k + (20 if D["pants"] != D["shirt"] else 0)); ob("trousers").data.materials[0] = mt["trousers"]
    T = T or {}; s0, s1 = h.sewn, h.sewn_t; edge = lambda v: v[:, 2] < v[:, 2].min() + .06 * W.s
    for c in T.get("fringe", ""):
        if c == "k": X, r = strips(W, s1.v, s1.F, h.trousers[0], edge, .045, k); m = mt["trousers"]
        elif c == "h": X, r = strips(W, s0.v, s0.F, h.shirt[0], lambda v: (v[:, 2] < s0.v[:, 2].min() + .09 * W.s) & (np.abs(v[:, 0]) < .30 * W.s), .040, k + 5); m = mt["shirt"]
        else: X, r = strips(W, s0.v, s0.F, h.shirt[0], lambda v: (np.abs(v[:, 0]) > h.J[h.I["upperarm_l"]][0] + .02 * W.s) & (v[:, 2] > h.J[h.I["spine_02"]][2] - .10 * W.s) & ((v[:, 0] > 0) | (k != 1)), .050, k + 9); m = mt["shirt"]
        print("fringe", c, X.shape); put("fringe" + c, X, r, m) if len(X) else 0
    if g == "camp" and "skirt" in D:                                    # waistband under the tunic
        from folk_tack import cast
        V = h.trousers[0].reshape(-1, 112, 3); up = h.P[h.I["spine_02"]] - h.P[h.I["pelvis"]]; up /= np.linalg.norm(up); c0 = V[0].mean(0); TB = tree(h.body()[:13380], [[int(x) for x in h.b["F"][i]] for i in h.b["body"]]); R_ = [V[1] * .985 + V[1].mean(0) * .015, V[0] * .975 + c0 * .025]
        for z in (.02, .04, .065, .095):
            c = c0 + up * z * W.s; d = V[0] - c0; d -= up * (d @ up)[:, None]; l = np.linalg.norm(d, axis=1); d /= l[:, None]; a = np.array([l[i] if (p := cast(TB, c, d[i], .4)[0]) is None else min(np.linalg.norm(p - c) + .006, l[i] * 1.05) for i in range(112)])
            for _ in range(4): a = a * .5 + (np.roll(a, 1) + np.roll(a, -1)) * .25
            R_.append(c + d * a[:, None])
        F = [[i * 112 + j, i * 112 + (j + 1) % 112, (i + 1) * 112 + (j + 1) % 112, (i + 1) * 112 + j] for i in range(len(R_) - 1) for j in range(112)]; L.mesh(name + "_waist", W.w(np.concatenate(R_)), F, [mt["shirt"]], col=col)
    if g == "guides": over_the_shoe(W, ob("trousers"), k)
    if g == "guides" and k == 2: staff(W, ob("stick"), "r", mt); longer_cuff(W, ob("shirt"), "r"); tuck_wrist(W, ob("skin"), ob("shirt"), "r")
    if T.get("fibre"): X, r = fibre(W, k); put("fibre", X, r, L_fibre(name)); ob("trousers").data.materials[0] = hide(name + "_hide2", tuple(x * .55 for x in FIB), k)
    if q and "loose" in q:
        b = h.body(); fb = [[int(x) for x in h.b["F"][i]] for i in h.b["body"]]; sv, sF = h.shirt; X = TD.long_hair(h, tree(np.concatenate([b, sv]), fb + [[int(x) + len(b) for x in f] for f in sF]), q["loose"], k, None, n=q["n"]); put("long", X, np.linspace(.0012, .0006, X.shape[1]), mt["hair"])
    elif q:
        X, r, Y, r2, ties = combed(W, q, k); put("man_combed", X, r, mt["hair"]); put("man_tied", Y, r2, mt["hair"])
        for i, (P_, r_) in enumerate(ties): V, F = tube(P_, r_, 12); L.mesh(f"{name}_man_tie{i}", W.w(V), F, [mt["leather"]], col=col)
    if q:                                                               # short hair and dark scalp keep to the same hairline
        hl = hairline(h); bpy.data.objects.remove(ob("man_hair")); o = ob("man_brow")
        if g == "camp" and k in (1, 2, 4, 5, 6) and o: X = np.array([x.vector for x in o.data.position_data]).reshape(-1, 6, 3)[::3]; bpy.data.objects.remove(o); L.curves(name + "_man_brow", X, np.linspace(.00013, .00005, 6), mt["hair"], col)      # finer eyebrows
        o = ob("skin"); a = o.data.attributes.get("scalp"); v = np.empty(len(o.data.vertices), np.float32); a.data.foreach_get("value", v); f = np.clip(hl(h.v0[h.skin_u]) / (.010 * W.s) + .5, 0, 1); a.data.foreach_set("value", (v * f).astype(np.float32))
    acorns(W, name, col) if ob("tray") else 0; chest(W, name, mt, col, int(g == "camp" and k in (4, 7))); mt["basket"].name = name + "_basket" if ob("tray") else mt["basket"].name
    import json; col["life"] = json.dumps(dict(N=list(h.N), P=W.w(h.P).round(5).tolist(), M=W.M.round(6).tolist()))      # joints for the tiny movements while they stand
    for o in list(col.all_objects):                                     # second end of the stroke -> attribute
        if o.type != "MESH" or not o.data.shape_keys: continue
        kb = o.data.shape_keys.key_blocks; n = len(o.data.vertices); a, b = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); kb["Basis"].data.foreach_get("co", a); kb["up"].data.foreach_get("co", b); d = (b - a).reshape(-1, 3); l = np.linalg.norm(d, axis=1); o.shape_key_clear(); f = np.clip((l - .004) / .012, 0, 1); d *= f[:, None]
        if o.name.endswith("_trousers") or not f.any(): continue
        x = o.data.attributes.new("stroke", "FLOAT_VECTOR", "POINT"); x.data.foreach_set("vector", d.ravel()); print("stroke", o.name, "largest %.3f m" % np.linalg.norm(d, axis=1).max())


def over_the_shoe(W, o, seed):
    """the trouser leg is a little too long: the hem stays on the shoe, above it the cloth sags in two or three uneven folds, each hanging over the one below"""
    import bmesh; from folk_human import unit
    h, k = W.h, W.s; g = np.random.default_rng(seed + 60); r0 = h.sewn_t.v; zh = r0[:, 2].min(); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); L_ = bm.verts.layers.float_vector.new("rest")
    for i, v in enumerate(bm.verts): v[L_] = r0[min(i, len(r0) - 1)]
    m = [e for e in bm.edges if min(v[L_].z for v in e.verts) < zh + .27 * k]; bmesh.ops.subdivide_edges(bm, edges=m, cuts=1, use_grid_fill=True, smooth=.6); bm.verts.ensure_lookup_table(); V = W.own(np.array([v.co for v in bm.verts])); r = np.array([v[L_] for v in bm.verts])
    for q, sg in (("l", 1), ("r", -1)):
        a, b = h.P[h.I["calf_" + q]], h.P[h.I["foot_" + q]]; ax = unit(b - a); m = np.flatnonzero((r[:, 0] * sg > 0) & (r[:, 2] < zh + .26 * k)); t = (r[m, 2] - zh) / k; d = V[m] - b; rad = d - (d @ ax)[:, None] * ax; u = rad / np.maximum(np.linalg.norm(rad, axis=1), 1e-6)[:, None]; th = np.arctan2(u[:, 0], -u[:, 1]); out, down = np.zeros(len(m)), np.zeros(len(m))
        for c, wd, am, at, tilt in ((.030, .034, .013, g.normal(0, .3), .012), (.070, .040, .015, g.normal(sg * .5, .3), -.016), (.118, .046, .011, g.normal(-sg * .6, .4), .020), (.168, .050, .006, g.normal(2.4, .5), -.018)):
            x = (t - c - tilt * np.sin(th - at) - .010 * np.cos(th)) / wd; w = np.clip(x + .35, 0, 1.35); w = np.where(w < .35, w / .35, (1.35 - w).clip(0) / 1.); w = w * w * (3 - 2 * w); f = am * w * (.45 + .55 * np.cos((th - at) * .5) ** 2) * (1 + .22 * np.sin(3 * th + c * 90)); out += f; down += f * .75          # steep below, slack above
        e = np.clip(t / .012, 0, 1) * k; V[m] += u * (out * e)[:, None] + ax * (down * e)[:, None]
    from folk_tack import tree, cast; sh = next(p for p in W.P if p[0] == "shoes"); T = tree(np.asarray(sh[1]), sh[2])
    for q, sg in (("l", 1), ("r", -1)):                                 # in front the hem ends on the instep: what lies farther over the toes is pushed back and bunches up
        b = h.P[h.I["foot_" + q]]; fd = h.P[h.I["ball_" + q]] - b; fd[2] = 0; fd = unit(fd); m = np.flatnonzero((r[:, 0] * sg > 0) & (r[:, 2] < zh + .20 * k)); f = (V[m] - b) @ fd; f0, f1 = .048 * k, .104 * k; m, f = m[f > f0], f[f > f0]; top = f.max()
        if top <= f1: continue
        x = (f - f0) / (top - f0); n = f0 + (f1 - f0) * (1 - (1 - x) ** 1.6); hi = np.clip((.150 - (r[m, 2] - zh) / k) / .115, 0, 1); hi = hi * hi * (3 - 2 * hi); V[m] -= fd * ((f - n) * hi)[:, None]; x = x * hi; sd = np.array([-fd[1], fd[0], 0]); y = (V[m] - b) @ sd; V[m] -= sd * (y * .10 * x)[:, None]
        for i, w in zip(m, x):
            p, _ = cast(T, V[i] + [0, 0, .25], (0, 0, -1), .5)
            if p is not None and p[2] < b[2] + .10 * k: V[i, 2] = max(V[i, 2], p[2] + .005 + .004 * (1 + np.sin(w * 9)))
        print("hem over the shoe", q, "%.3f -> %.3f" % (top, f1))
    zf = floor_of(W, V[:, None])[:, 0]; V[:, 2] = np.maximum(V[:, 2], zf + .008)
    for v, c in zip(bm.verts, W.w(V)): v.co = c
    bm.verts.layers.float_vector.remove(L_); bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool)); o.data.update(); print("trouser points", len(r0), "->", len(V))


def longer_cuff(W, o, q, far=.030):
    """the sleeve reaches over the wrist, where the skin below the clothes ends"""
    h = W.h; a, b = h.P[h.I["lowerarm_" + q]], h.P[h.I["hand_" + q]]; ax = b - a; l = np.linalg.norm(ax); ax /= l; n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); v = W.own(v.reshape(-1, 3)); d = v - a; t = d @ ax / l; r = np.linalg.norm(d - (d @ ax)[:, None] * ax, axis=1); m = (t > .5) & (t < 1.25) & (r < .11); x = np.clip((t[m] - .55) / .4, 0, 1); v[m] += ax * (far * W.s * x * x * (3 - 2 * x))[:, None]; o.data.vertices.foreach_set("co", W.w(v).astype(np.float32).ravel()); o.data.update()


def tuck_wrist(W, o, sh, q):
    """the open edge of the skin at the wrist lies inside the sleeve: everything above the cuff is drawn to the middle of the sleeve"""
    h, k = W.h, W.s; a, b = h.P[h.I["lowerarm_" + q]], h.P[h.I["hand_" + q]]; l = np.linalg.norm(b - a); ax = (b - a) / l
    def get(x): v = np.empty(len(x.data.vertices) * 3, np.float32); x.data.vertices.foreach_get("co", v); return W.own(v.reshape(-1, 3))
    def cyl(p): d = p - a; al = d @ ax; return al, d - al[:, None] * ax
    S = get(sh); al, rad = cyl(S); m = (al > .5 * l) & (al < l + .10 * k) & (np.linalg.norm(rad, axis=1) < .13 * k); al, rad = al[m], rad[m]; end = np.percentile(al, 98); m = al > end - .05 * k; mid = (rad[m].max(0) + rad[m].min(0)) / 2; R_ = np.percentile(np.linalg.norm(rad[m] - mid, axis=1), 20)
    v = get(o); al, rad = cyl(v); i = np.flatnonzero((np.linalg.norm(v - b, axis=1) < .16 * k) & (al < end + .03 * k)); w = np.clip((end + .012 * k - al[i]) / (.030 * k), 0, 1); w = w * w * (3 - 2 * w); d = rad[i] - mid; n = np.linalg.norm(d, axis=1); new = mid + d * np.minimum(1, .68 * R_ / np.maximum(n, 1e-6))[:, None]; back = .030 * k * w
    v[i] = a + ax * (al[i] - back)[:, None] + rad[i] * (1 - w)[:, None] + new * w[:, None]; o.data.vertices.foreach_set("co", W.w(v).astype(np.float32).ravel()); o.data.update(); print("wrist tucked", len(i), "cuff ends %.3f past the wrist, radius %.3f, off the bone %.3f" % (end - l, R_, np.linalg.norm(mid)))


def staff(W, o, q, mt, top=.24):
    """staff through the closed fist, straight down to the ground"""
    import folk_lib as L; from folk_tack import tube
    h, k = W.h, W.s; P, I = h.P, h.I; c = np.mean([P[I[f"{f}_0{j}_{q}"]] for f in ("index", "middle", "ring") for j in (1, 2, 3)], 0); ax = P[I["index_02_" + q]] - P[I["pinky_02_" + q]]; ax /= np.linalg.norm(ax); ax = ax if ax[2] > 0 else -ax; ax = ax * .5 + np.array([0, 0, .5]); ax /= np.linalg.norm(ax); f = c - ax * c[2] / ax[2]; f[2] = floor_of(W, f[None, None])[0, 0]; print("staff leans %.1f degrees" % math.degrees(math.acos(ax[2])), "off the finger joints", {n: round(float(np.linalg.norm(np.cross(P[I[n + "_" + q]] - c, ax))), 4) for n in ("index_01", "index_02", "index_03", "pinky_02", "thumb_03")})
    u = np.linspace(0, 1, 48); X = f + (c + ax * top - f) * u[:, None]; X[:, 0] += .004 * np.sin(u * 7 + 1) * u * (1 - u) * 4; X[:, 1] += .003 * np.sin(u * 11) * u * (1 - u) * 4; V, F = tube(X, np.linspace(.0095, .0125, 48) * (1 + .05 * np.sin(u * 23) + .04 * np.sin(u * 41)), 12); n, col = o.name, o.users_collection[0]; bpy_ = __import__("bpy"); bpy_.data.objects.remove(o); L.mesh(n, W.w(V), F, [mt["wood"]], col=col)


def acorns(W, name, col):
    """what she winnows: a flat heap of shelled acorns in the tray"""
    import folk_lib as L, folk_mats as MT
    h = W.h; c = (h.P[h.I["middle_01_l"]] + h.P[h.I["middle_01_r"]]) / 2 + [0, -.02, .018]; g = np.random.default_rng(5); th = np.arange(7) * 2 * np.pi / 7; ring = [(0, -1.)] + [(math.cos(a), math.sin(a)) for a in (-.8, 0., .8)] + [(0, 1.)]; U = np.concatenate([[[0, 0, -1.]]] + [np.stack([r_ * np.cos(th), r_ * np.sin(th), 0 * th + z], 1) for r_, z in ring[1:4]] + [[[0, 0, 1.]]]); f = [[0, 1 + (j + 1) % 7, 1 + j] for j in range(7)] + [[1 + i * 7 + j, 1 + i * 7 + (j + 1) % 7, 8 + i * 7 + (j + 1) % 7, 8 + i * 7 + j] for i in (0, 1) for j in range(7)] + [[15 + j, 15 + (j + 1) % 7, 22] for j in range(7)]; V, F = [], []
    for n in range(330): r_ = .150 * math.sqrt(g.random()); a = g.uniform(0, 6.283); q = np.linalg.qr(g.normal(size=(3, 3)))[0]; V.append((U * [.0075, .0075, .0125]) @ q.T + c + [r_ * math.cos(a), r_ * math.sin(a), .012 + g.uniform(.004, .046) * (1 - (r_ / .158) ** 2) + .10 * r_ * (r_ > .10) * .5]); F += [[x + n * 23 for x in y] for y in f]
    L.mesh(name + "_acorns", W.w(np.concatenate(V)), F, [MT.leather(name + "_acorn", (.17, .095, .045), .55, .7)], col=col)


def chest(W, name, mt, col, legs=0):
    """skin below the neck, so that nobody looks into an empty tunic"""
    import folk_dress as DR, folk_lib as L
    from folk_human import normals
    h, s = W.h, W.s; nz, kz, hz = h.J[h.I["neck_01"]][2], h.J[h.I["calf_l"]][2], h.J[h.I["thigh_l"]][2]
    for n, bones, lo, hi in (("chest", ["head", "neck_01", "spine_03", "spine_02", "clavicle_l", "clavicle_r"], nz - .24 * s, nz - .02 * s), ("thighs", ["thigh_l", "thigh_r", "calf_l", "calf_r", "pelvis"], kz - .02 * s, hz + .02 * s))[:1 + legs]:
        u, F, uv = DR.body_part(h, bones); v = h.v0[u]; ok = (v[:, 2] < hi) & (v[:, 2] > lo) & (np.abs(v[:, 0]) < (.30 if n == "thighs" else .15) * s); j = [i for i, f in enumerate(F) if ok[f].all()]; st_ = np.r_[0, np.cumsum([len(f) for f in F])]; q = np.unique(np.concatenate([F[i] for i in j])); m = np.full(len(u), -1); m[q] = np.arange(len(q)); B_ = h.body()[u[q]]; F2 = [[int(m[x]) for x in F[i]] for i in j]; B_ = B_ - normals(B_, F2) * .0012; L.mesh(name + "_" + n, W.w(B_), F2, [mt["skin"]], None, np.concatenate([uv[st_[i]:st_[i + 1]] for i in j]), dict(scalp=np.zeros(len(q))), col=col)


def L_fibre(name): import folk_mats as MT; return MT.hair(name + "_fibre", tuple(x * .75 for x in FIB), tuple(x * 1.15 for x in FIB))


# --- who walks when -----------------------------------------------------------------------------------------------------------------------
# a first seen, b stands, c lets go, e gone (l = end of the small movements, where it is not c). Summer of about 1400: everybody is there at 18.50; they walk off from 19.50 to 20.06, into the first snow; the family of 1858 from 20.55 on
S_ = lambda a, b, c, e, into, out, **k: dict(a=a, b=b, c=c, e=e, into=into[::-1], out=out, **k)          # both ways are written from the place outwards
KID = [(-5.4, -5.4), (-2.0, -8.4), (.6, -10.)]
SHOWS = dict(
    camp={
        1: [S_(18.24, 18.42, 19.66, 20.06, [(-5.4, 2.0), (-5.25, 3.4), (-6.6, 5.6), (-9.5, 8.0)], [(-5.4, 2.0), (-5.25, 3.4), (-6.6, 5.4), (-9.6, 7.6)]), S_(20.53, 20.84, 21.52, 21.87, [(-6.9, -1.2), (-7.3, -4.6), (-7.6, -8.8)], [(-6.9, -.9), (-7.7, -3.4), (-9.2, -6.8)])],
        2: [S_(18.26, 18.44, 19.61, 20.03, [(-7.0, 5.6), (-10.2, 8.4)], [(-7.4, 5.0), (-10.4, 7.0)], l=19.62)],
        3: [S_(18.25, 18.46, 19.63, 20.04, [(1.4, 7.0), (4.2, 5.4), (6.2, 3.0)], [(1.4, 6.6), (4.0, 5.2), (6.0, 2.8)], l=19.65)],
        4: [S_(18.28, 18.48, 19.57, 19.99, [(-6.7, -3.6), (-2.6, -9.8)], [(-6.5, -3.4), (-5.4, -6.4), (-4.4, -10.)], l=19.56), S_(20.60, 20.92, 21.50, 21.86, [(-6.9, -3.8), (-7.2, -8.4)], [(-7.3, -.9), (-8.7, -2.8), (-9.8, -6.0)])],
        5: [S_(18.50, 19.02, 19.50, 19.95, KID, [(-5.6, -5.4), (-3.4, -9.6)], l=19.42), S_(20.62, 21.03, 21.54, 21.87, [(-6.9, -5.4), (-7.4, -9.4)], [(-6.9, -4.8), (-8.4, -7.4)], home=(-6.12, -1.90, 345.))],
        6: [S_(18.54, 19.06, 19.54, 19.98, [(-6.4, -5.6), (-2.6, -9.2), (.2, -10.8)], [(-6.6, -5.4), (-4.4, -9.8)], l=19.45), S_(20.68, 21.08, 21.51, 21.86, [(-7.5, -4.8), (-8.0, -9.0)], [(-7.6, -4.4), (-9.0, -6.8)])],
        7: [S_(18.24, 18.42, 19.65, 20.06, [(-1.2, 7.7), (1.9, 7.4), (4.6, 5.2), (6.4, 2.6)], [(-1.2, 7.6), (1.9, 7.5), (5.2, 6.0), (7.3, 3.2)], l=19.69)]},
    guides={1: [S_(20.70, 21.02, 21.53, 21.87, [(-6.4, 5.8), (-8.6, 9.4)], [(-6.2, 5.6), (-9.0, 8.6)])], 2: [S_(20.74, 21.06, 21.50, 21.87, [(-7.2, 5.0), (-9.6, 8.6)], [(-7.2, 5.0), (-9.8, 7.8)])], 3: [S_(20.94, 21.26, 21.47, 21.86, [(-5.3, 5.9), (-6.4, 7.8), (-7.8, 10.4)], [(-5.2, 5.5), (-6.6, 7.4), (-8.4, 10.0)])]})
BEAT = .50; _s = {}


def stroke(t):
    """0 = pestle down, 1 = up; None = she is not at the stone"""
    for x in SHOWS["camp"][1]:
        if x["a"] <= t <= x["e"]:
            b, c = x["b"] + .03, x["c"] - .03
            if not b < t < c: return 0.
            n = max(1, round((c - b) / BEAT)); p = (t - b) / (c - b) * n % 1.; return .5 - .5 * math.cos(math.pi * p / .58) if p < .58 else 1 - ((p - .58) / .42) ** 1.7
    return None


def pestle(t, H):
    import bpy, things, folk; from mathutils import Matrix, Vector
    o = bpy.data.objects.get("trunk_thing_pestle")
    if o is None: return
    if "rest" not in _s:
        things.rest(o); _s["rest"] = o.matrix_world.copy() @ Matrix.Diagonal((*PSCALE, 1.)); x, y = things.slab_world(0., 0.); _s["at"] = float(x), float(y), slabz(.16, 0.)
    x, y, zt = _s["at"]
    def m(s):
        v = stroke(s)
        if v is None: return _s["rest"]
        sh = next(q for q in SHOWS["camp"][1] if q["a"] <= s <= q["e"]); w = float(folk.ss(sh["b"] - .07, sh["b"] + .01, s) * (1 - folk.ss(sh["c"] - .01, sh["c"] + .07, s))); z = zt + PESTLE[0] + (PESTLE[1] - PESTLE[0]) * v - .367; hold = Matrix.Translation((x, y, z)) @ Matrix.Diagonal((*PSCALE, 1.))
        return hold if w == 1 else _s["rest"] if w == 0 else Matrix.Translation((0, 0, .10 * math.sin(math.pi * w))) @ _s["rest"].lerp(hold, w)
    M = [m(s) for s in (t - H, t, t + H)]
    if M[0] == M[1] == M[2]: o.animation_data_clear(); o.matrix_world = M[1]; return
    o.animation_data_clear(); o.rotation_mode = "QUATERNION"; r = None
    for f, a in enumerate(M):
        l, q, sc = a.decompose(); q = q if r is None or q.dot(r) >= 0 else -q; r = q; o.location, o.rotation_quaternion, o.scale = l, q, sc; [o.keyframe_insert(n, frame=f) for n in ("location", "rotation_quaternion", "scale")]
    for c in folk.curves_of(o):
        for a in c.keyframe_points: a.interpolation = "LINEAR"


def over_stone(w):
    """she walks over the slab, not through it"""
    import things, ground; from mathutils import Matrix
    x0, y0 = things.WHERE["basin"]
    def top(x, y): d = np.array([x - x0, y - y0]); z = float(slabz(d @ things.SU, d @ things.SV)) if np.hypot(*d) < 2.6 else -99.; return max(z, float(ground.height(x, y)))
    def matrix(q):
        if q is None: return Matrix()
        x, y, a, up = q; k = -up / w.up; h = [top(x + i, y + j) for i, j in ((0, 0), (.16, 0), (-.16, 0), (0, .16), (0, -.16))]; z = np.mean(h) + .35 * (max(h) - np.mean(h)) - w.g0 - w.up; return Matrix.Translation((x, y, z * k)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((-w.at[0], -w.at[1], 0.))
    w.matrix = matrix; return True


class Few:
    """points held by at most four bones each: stands in for the wide table of folk.Goer (numpy in Blender has no BLAS, the wide product took seconds on the busy machine)"""
    def __init__(s, Q):
        q = Q.reshape(len(Q), -1, 4); i = np.argsort(-q[:, :, 3], 1)[:, :4]; s.n = len(Q); s.J = []
        for j in range(4):
            c = q[np.arange(len(Q)), i[:, j]]; m = np.flatnonzero(c[:, 3] > 0)
            if len(m): s.J.append((None if len(m) == len(Q) else m, i[m, j].astype(np.intp), np.ascontiguousarray(c[m], np.float32)))
    def __matmul__(s, M):
        M = np.asarray(M, np.float32).reshape(-1, 4, 3); v = None
        for m, i, c in s.J:
            x = np.einsum("nk,nkr->nr", c, M[i])
            if v is None: v = x
            elif m is None: v += x
            else: v[m] += x
        return v


# tiny life of everybody who stands: head = turn to the own left, chin up (degrees); u = when in the stay (0..1); shift = weight to the own left (m); arm = right arm lifted (degrees); palm = right hand turned (degrees)
LIFE = dict(camp={1: B(head=(5, -3), u=.30), 2: B(head=(-7, -4), u=.18, shift=.010), 3: B(head=(11, 1), u=.22, shift=-.014), 4: B(head=(-13, 5), u=.25, shift=.008), 5: B(head=(12, -2), u=.16, shift=-.009), 6: B(head=(-9, 4), u=.12, shift=.011), 7: B(head=(6, -4), u=.13, palm=48)},
            guides={1: B(head=(-5, 9), u=.16, arm=9, shift=.006), 2: B(head=(9, 7), u=.30), 3: B(head=(-4, 9), u=.10, shift=.008)})
_R = lambda ax, a: (lambda x, c, s_: np.eye(3) * c + s_ * np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]) + (1 - c) * np.outer(x, x))(np.asarray(ax, float) / np.linalg.norm(ax), math.cos(math.radians(a)), math.sin(math.radians(a)))


class Life:
    """matrices of all bones for the small movements; feet stay where they are"""
    def __init__(s, w, L_, k):
        import json
        d = json.loads(w.col["life"]); s.N = d["N"]; s.I = {n: i for i, n in enumerate(s.N)}; s.P = np.array(d["P"]); s.M = np.array(d["M"]); s.L = L_; s.k = k; s.ph = k * 2.4; I = s.I; fin = ("thumb", "index", "middle", "ring", "pinky"); s.hand = [i for n, i in I.items() if n == "hand_r" or n.endswith("_r") and n.startswith(fin)]; s.low = [i for n, i in I.items() if n.split("_")[0] in ("thigh", "calf")]; s.foot = [i for n, i in I.items() if n.split("_")[0] in ("foot", "ball")]; s.rest = [i for n, i in I.items() if i not in s.low and i not in s.foot and n != "Root"]; s.za = min(s.P[I["foot_l"]][2], s.P[I["foot_r"]][2]); s.zh = s.P[I["pelvis"]][2]; s.staff = None
    def at(s, t, b, c):
        from folk import ss
        I, P, X, F, L_ = s.I, s.P, s.M[:, 0], -s.M[:, 1], s.L; u = (t - b) / (c - b); end = float(1 - ss(.58 + .045 * (s.k * 3 % 7), .99, u)); on = float(ss(L_["u"], L_["u"] + .42, u)) * end; br = math.sin(2 * math.pi * t / 4. + s.ph) * float(ss(.02, .30, u)) * end; A = np.zeros((len(s.N), 3, 4)); A[:, :3, :3] = np.eye(3)
        def turn(ids, R, p):
            for i in ids: A[i, :, 3] = R @ (A[i, :, 3] - p) + p; A[i, :, :3] = R @ A[i, :, :3]
        c3 = P[I["spine_03"]]; o = c3 - F * .06; g = .027 * br; S = np.eye(3) + g * np.outer(F, F); i = I["spine_03"]; A[i, :, :3] = S; A[i, :, 3] = o - S @ o          # chest: about 4 mm forwards
        yaw, up = (x * on for x in L_["head"])
        for ids, j, f in (((I["neck_01"], I["head"]), "neck_01", .4), ((I["head"],), "head", .6)): p = P[I[j]]; turn(ids, _R(np.cross(F, [0, 0, 1.]), up * f) @ _R([0, 0, 1.], yaw * f), p)
        if L_.get("arm"): turn([I["upperarm_r"], I["lowerarm_r"], *s.hand], _R(np.cross(F, [0, 0, 1.]), L_["arm"] * on), P[I["upperarm_r"]])
        if L_.get("palm"): e, w = P[I["lowerarm_r"]], P[I["hand_r"]]; a = L_["palm"] * on; turn(s.hand, _R(w - e, a), w); turn([I["lowerarm_r"]], _R(w - e, a * .45), w)
        dx = L_.get("shift", 0.) * float(ss(max(0, L_["u"] - .1), L_["u"] + .55, u)) * end
        if dx:
            A[s.rest, :, 3] += X * dx; h = dx / (s.zh - s.za); A[s.low, :, 2] += X * h; A[s.low, :, 3] -= X * h * s.za
        return A


def alive(t, g, w, k, fps, H):
    """moves a standing person a little; returns nothing. After folk.play, which leaves everybody who stands exactly as built"""
    sh = next((x for x in SHOWS[g][k] if x["b"] < t < min(x["c"], x.get("l", 99.))), None)
    if sh is None or w.moved or "life" not in w.col: return
    if not hasattr(w, "life"): w.life = Life(w, LIFE[g][k], k)
    A = w.life.at(t, sh["b"], sh.get("l", sh["c"])).astype(np.float32); arm = {o.name: d for o, p, d in _s.get("arm", [])} if (g, k) == ("camp", 1) else {}; v = [stroke(x) or 0. for x in (t - H, t, t + H)]
    for o, p, i, Q in w.parts:                                          # less than 1 mm in a picture: only the arm at the stone needs blur
        q = Q @ A[i].transpose(0, 2, 1).reshape(-1, 3); d = arm.get(o.name); w.write(o, q if d is None else q + d * v[1], None if d is None else d * ((v[2] - v[0]) / 2 * fps))
    w.lively = True


def lighter():
    import folk
    for g in SHOWS:
        for w in (folk._c.get("g_" + g) or {}).values():
            if not getattr(w, "few", 0): w.few = 1; w.parts = [(o, p, i, Few(Q) if isinstance(Q, np.ndarray) and Q.shape[1] > 20 else Q) for o, p, i, Q in w.parts]


def film(t):
    import folk, bpy
    H = folk.H
    if SHOWS["camp"][1][0]["a"] <= t < 22. and "over" not in _s:
        c = folk._c.get("g_camp") or folk.play(18.8, "camp", SHOWS["camp"]); _s["over"] = over_stone(c[1]) if c and 1 in c else False
    lighter(); R = {g: folk.play(t, g, T) for g, T in SHOWS.items()}; c = R["camp"]
    q = (R["guides"] or {}).get(2)
    if q is not None and q.moved:                                       # his staff swings with the arm: he lifts it, it does not go into the ground
        for o, *_ in q.parts:
            if o.name.split(".")[0].endswith("stick"):
                n = len(o.data.vertices) * 3; v = np.empty(n, np.float32); o.data.vertices.foreach_get("co", v); d = q.g0 + .02 - float(v[2::3].min())
                if d > 0: v[2::3] += d; o.data.vertices.foreach_set("co", v); o.data.update()
    if c and 1 in c and stroke(t) is not None:                          # her arm goes with the stone
        w = c[1]
        if "arm" not in _s:
            _s["arm"] = []
            for o, p, *_ in w.parts:
                a = o.data.attributes.get("stroke") if o.type == "MESH" else None
                if a: d = np.empty(len(p) * 3, np.float32); a.data.foreach_get("vector", d); _s["arm"].append((o, p, d.reshape(-1, 3)))
        v = [stroke(s) or 0. for s in (t - H, t, t + H)]
    fps = bpy.context.scene.render.fps
    for g, W_ in R.items():
        for k, w in (W_ or {}).items():
            if getattr(w, "lively", 0) and not w.moved: [w.write(o, p) for o, p, *_ in w.parts]; w.lively = False      # back to exactly as built
            if not w.col.hide_render: alive(t, g, w, k, fps, H)
    if 18.0 < t < 22.2: pestle(t, H)
