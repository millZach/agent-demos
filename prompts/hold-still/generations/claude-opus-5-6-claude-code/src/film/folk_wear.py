"""shirt and trousers cut and simulated on any posed body"""
import numpy as np
import folk_human as H, folk_dress as DR
from folk_human import unit


class Skirt:
    """a skirt or kilt round both legs: v, F, W like Wear. top and end = heights at rest, loose = air at the waist, flare = extra width per metre downwards"""
    def __init__(s, h, top, end, loose=.012, flare=.10, nu=112, dz=.021):
        from folk_tack import near
        k = h.k / .1; b = h.v0[:13380]; W = h.b["W"][:13380]; low = b[(np.abs(b[:, 0]) < .30 * k) & (b[:, 2] < top + .1 * k)]; nz = int((top - end) / (dz * k)) + 2; th = np.arange(nu) * 2 * np.pi / nu; D = np.stack([np.sin(th), -np.cos(th)], 1); cy = low[np.abs(low[:, 2] - top) < .03 * k][:, 1].mean(); R = []
        for z in np.linspace(top, end, nz):
            m = np.abs(low[:, 2] - z) < .028 * k; q = low[m][:, :2] - [0, cy]; r = (q @ D.T).max(0); R.append(r + (loose + flare * (top - z)) )
        R = np.array(R)
        for _ in range(4): R[1:-1] = R[1:-1] * .5 + (R[:-2] + R[2:]) * .25
        Z = np.linspace(top, end, nz); s.v = np.stack([R * D[:, 0], R * D[:, 1] + cy, np.repeat(Z[:, None], nu, 1)], -1).reshape(-1, 3); s.F = [[i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j] for i in range(nz - 1) for j in range(nu)]; leg = np.flatnonzero((np.abs(b[:, 0]) < .30 * k) & (b[:, 2] < top + .12 * k) & (b[:, 2] > .10 * k)); w = np.zeros((len(s.v), W.shape[1])); P = b[leg]
        for i, p in enumerate(s.v): d = ((P - p) ** 2).sum(1); j = np.argpartition(d, 60)[:60]; q = 1 / (d[j] + (.05 * k) ** 2); w[i] = (W[leg[j]] * q[:, None]).sum(0) / q.sum()
        w = w.reshape(nz, nu, -1)
        for _ in range(10): w = w * .5 + (np.roll(w, 1, 1) + np.roll(w, -1, 1)) * .25
        s.W = w.reshape(-1, w.shape[-1]); s.W /= s.W.sum(1, keepdims=True); s.rim = np.zeros(len(s.v)); s.uv = None; s.small = None


def shirt_trousers(h, solids, o, tag):
    """o: loose, grow, bend, tuck 0/1, rolled (share of the forearm) or None, shirt, pants, hem (height above the ankle where the trouser ends), bag (extra width of the trousers), fine
    -> [(v, F) shirt, (v, F) trousers]"""
    s = h.k / .1; J, I = h.J, h.I; wz = J[I["spine_01"]][2] + (.015 + o.get("waist", 0)) * s; nk = J[I["neck_01"]]; kz, az = J[I["calf_l"]][2], J[I["foot_l"]][2]; tuck = o.get("tuck", 1); rolled = o.get("rolled"); el, wr = J[I["lowerarm_l"]], J[I["hand_l"]]; ax = unit(wr - el); ln = np.linalg.norm(wr - el); sh = J[I["upperarm_l"]]
    mir = lambda v: np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1); arm = lambda v: np.clip((np.abs(v[:, 0]) - sh[0] + .01 * s) / (.05 * s), 0, 1); lo = o.get("loose", .02)
    def keep(v):
        ok = v[:, 2] > wz - (.035 if not o.get("waist") else .022) * s if tuck else v[:, 2] > -9
        if rolled: ok &= ~(((mir(v) - el) @ ax > ln * rolled) & (np.abs(v[:, 0]) > .28 * s))
        return ok
    def wide(v):
        """how much air the shirt has: little on the shoulders, much round the waist and in the sleeves"""
        z = v[:, 2]; top = np.clip((sh[2] + .03 * s - z) / (.14 * s), 0, 1); body = lo * (.25 + .75 * top) * (1 - arm(v)); al = np.clip(((mir(v) - el) @ ax) / ln, -1, 1); return body + arm(v) * lo * np.interp(al, [-1, -.45, .1], [.28, .5, .62]) * (1 - .55 * np.clip((al - .75) / .25, 0, 1))
    sw = DR.Wear(o.get("shirt", "elvs_male_shirt_untucked_bd1"), h, 0, o.get("fine", 1), keep, o.get("even", 14), wide); v = sw.v; cw = o.get("close", .6) * np.clip((v[:, 2] - nk[2] + .085 * s) / (.03 * s), 0, 1) * np.clip((nk[1] - .025 * s - v[:, 1]) / (.03 * s), 0, 1) * np.clip((.075 * s - np.abs(v[:, 0])) / (.03 * s), 0, 1); v[:, 0] *= 1 - cw; sw.v = v; z = v[:, 2]; nd = np.hypot(v[:, 0], (v[:, 1] - nk[1]) * .9); col = np.clip((z - (nk[2] - .062 * s)) / (.012 * s), 0, 1) * np.clip((.105 * s - nd) / (.012 * s), 0, 1); snug(h, v, col, o["collar"]) if "collar" in o else None; al = (mir(v) - el) @ ax; cuff = np.clip((al - ln * ((rolled or .99) - .09)) / (ln * .05), 0, 1) * (np.abs(v[:, 0]) > .28 * s); pin = np.maximum(col, cuff)
    if tuck: low = np.clip((wz + .015 * s - z) / (.02 * s), 0, 1); sw.v = v - H.normals(v, sw.F) * (low * (lo * .9 + .002))[:, None]; pin = np.maximum(pin, np.clip((wz + .004 * s - z) / (.014 * s), 0, 1))
    bag = o.get("bag", .010); hem = 0. if o.get("short") else o.get("hem", .0); end = kz + o["short"] * s if o.get("short") else az + hem * s if hem >= 0 else kz + hem * s
    def wide2(v): z = v[:, 2]; k = np.clip((wz - .06 * s - z) / (.10 * s), 0, 1); return .004 + bag * k + (o.get("flare", 0) * np.exp(-((z - kz - .22 * s) / (.14 * s)) ** 2) * np.clip((np.abs(v[:, 0]) - .10 * s) / (.07 * s), 0, 1))
    pa = Skirt(h, wz + .012 * s, kz + o["skirt"] * s, o.get("skirtloose", .012), o.get("skirtflare", .10)) if "skirt" in o else DR.Wear(o.get("pants", "toigo_wool_pants"), h, 0, o.get("fine2", 1), lambda v: (v[:, 2] < wz + (.012 if not o.get("waist") else .022) * s) & (v[:, 2] > end), o.get("even2", 8), wide2); z = pa.v[:, 2]; p2 = np.clip((z - (wz - .014 * s)) / (.012 * s), 0, 1) if not o.get("waist") else np.clip((z - (z.max() - .055 * s)) / (.022 * s), 0, 1)
    if hem < 0: p2 = np.maximum(p2, np.clip((end + .022 * s - z) / (.018 * s), 0, 1))
    r = DR.drape(tag, [dict(v=pa.v, F=pa.F, W=pa.W, pin=p2, grow=o.get("grow2", .02), bend=o.get("bend2", 1.), mass=.38, stiff=28), dict(v=sw.v, F=sw.F, W=sw.W, pin=pin, grow=o.get("grow", .02), bend=o.get("bend", .5), mass=.24, stiff=18)], h, solids); fo = o.get("folds", 0)
    if fo: r = [r[0] + creases(pa.v, pa.F, pa.W, r[0], h, "legs", o.get("seed", 1), fo) * (1 - p2)[:, None], r[1] + creases(sw.v, sw.F, sw.W, r[1], h, "shirt", o.get("seed", 1) + 50, fo) * (1 - pin)[:, None]]
    v, F = r[1], sw.F; v, F = pockets(h, sw, r[1], v, F, o.get("pockets", 2)); v, F = placket(h, sw, r[1], v, F, wz) if o.get("placket", 1) else (v, F); h.sewn, h.sewn_t, h.shirt, h.trousers = sw, pa, (r[1], sw.F), (r[0], pa.F); return [(v, F), (r[0], pa.F)]


def snug(h, v, col, k):
    """collar close to the neck: the air between them shrinks to k (4 mm stay)"""
    from folk_tack import tree, near
    s = h.k / .1; T = tree(h.v0[:13380], [h.b["F"][i] for i in h.b["body"]])
    for i in np.flatnonzero(col > .01):
        c, n, d = near(T, v[i])
        if .004 * s < d < .08 * s and (v[i] - c) @ n > 0: v[i] = c + (v[i] - c) * (1 - col[i] * (1 - k) * (1 - .004 * s / d))


def creases(v0, F, W, new, h, kind, seed, amp=1.):
    """the sharp drag folds a coarse simulation leaves out: at elbow, armpit, waist, crotch and knee. Laid out on the cloth at rest, pushed along the normal of the posed cloth -> shift per point"""
    r = np.random.default_rng(seed); s = h.k / .1; J, I = h.J, h.I; H_ = np.zeros(len(v0)); wsum = lambda *n: W[:, [I[x] for x in n]].sum(1)
    def limb(a, b, sg, R, front, folds, mask):
        """folds: (along the bone 0..1, angle round it in degrees from `front`, slant in degrees: 0 = along the bone, 90 = round it, half length, half width, height), metres"""
        p, q = J[I[a]], J[I[b]]; ax = unit(q - p); ln = np.linalg.norm(q - p); f = unit(np.asarray(front, float) - ax * (np.asarray(front, float) @ ax)); g = np.cross(ax, f) * sg; d = v0 - p; t = d @ ax; th = np.arctan2(d @ g, d @ f); add(t, th * R, np.pi * 2 * R, [(x[0] * ln, np.radians(x[1]) * R, *x[2:]) for x in folds], mask)
    def add(t, b, per, folds, mask):
        for t0, b0, ang, l, w, hh in folds:
            da = t - t0 * 1.; db = (b - b0 + per / 2) % per - per / 2; c, z = np.cos(np.radians(ang)), np.sin(np.radians(ang)); u = da * c + db * z; q = -da * z + db * c; l, w, hh = l * s, w * s, hh * s * amp; q = q - r.normal(0, 1.2) * u * u; w = w * (1 + .6 * np.clip(u / l, -1, 1) * r.choice([-1, 1])); H_[:] += mask * hh * np.exp(-(u / l) ** 2) * (np.exp(-(q / w) ** 2) - .50 * np.exp(-((q - 1.8 * w) / w) ** 2) - .32 * np.exp(-((q + 1.8 * w) / w) ** 2))
    n = lambda a, b_: r.normal(a, b_); U = r.uniform
    if kind == "shirt":
        for q, sg in (("l", 1), ("r", -1)):
            m = np.clip(wsum("upperarm_" + q, "lowerarm_" + q) * 1.4 - .2, 0, 1); limb("upperarm_" + q, "lowerarm_" + q, sg, .058 * s, (0, -1, 0), [(U(.78, 1.02), n(10, 45), n(90, 22), U(.035, .06), U(.0065, .010), U(.004, .0075)) for _ in range(9)] + [(U(.12, .45), n(100, 50), n(60, 18), U(.05, .08), U(.008, .012), U(.004, .007)) for _ in range(6)] + [(U(.4, .8), U(-180, 180), n(20, 25), U(.05, .09), U(.008, .012), U(.002, .005)) for _ in range(5)], m)
            m2 = np.clip(wsum("lowerarm_" + q, "hand_" + q) * 1.4 - .2, 0, 1); limb("lowerarm_" + q, "hand_" + q, sg, .045 * s, (0, -1, 0), [(U(.02, .2), n(10, 50), n(90, 20), U(.03, .05), U(.006, .009), U(.0035, .006)) for _ in range(5)] + [(U(.3, .9), U(-180, 180), n(75, 18), U(.03, .06), U(.006, .010), U(.002, .005)) for _ in range(7)], m2)
        body = np.clip(1.3 - 1.5 * wsum("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"), 0, 1); R = .155 * s; b = np.arctan2(v0[:, 0], -(v0[:, 1] - J[I["spine_02"]][1])) * R; zz = -v0[:, 2]; top, wst = J[I["upperarm_l"]][2], J[I["spine_01"]][2]; fr = lambda x: np.radians(x) * R; L_ = []
        for sg in (1, -1):
            for back in (0, 1): L_ += [(-(top - U(.07, .17) * s), fr(sg * (n(62, 9) if not back else n(118, 9))), sg * (-1 if not back else 1) * n(38, 12), U(.05, .09), U(.008, .013), U(.004, .008)) for _ in range(4)]          # from the armpit over chest and back
        L_ += [(-(wst + U(.02, .07) * s), fr(U(-180, 180)), n(0, 20), U(.030, .060), U(.007, .012), U(.004, .009)) for _ in range(24)] + [(-(wst + U(.08, .20) * s), fr(U(-180, 180)), n(0, 48), U(.05, .09), U(.009, .014), U(.003, .006)) for _ in range(12)]; add(zz, b, np.pi * 2 * R, L_, body)
    else:
        for q, sg in (("l", 1), ("r", -1)):
            m = np.clip(wsum("thigh_" + q, "calf_" + q) * 1.5 - .3, 0, 1); limb("thigh_" + q, "calf_" + q, sg, .085 * s, (0, -1, 0), [(U(.80, 1.06), n(0, 70), n(90, 20), U(.045, .075), U(.007, .011), U(.004, .008)) for _ in range(9)] + [(U(.30, .75), n(60, 60), n(14, 12), U(.09, .15), U(.009, .014), U(.004, .0075)) for _ in range(6)] + [(U(.02, .22), n(-60, 40), n(48, 16), U(.06, .10), U(.009, .013), U(.005, .009)) for _ in range(7)], m); limb("calf_" + q, "foot_" + q, sg, .062 * s, (0, -1, 0), [(U(-.02, .22), n(180, 70), n(90, 18), U(.04, .06), U(.007, .010), U(.004, .007)) for _ in range(6)], m)
    return H.normals(new, F) * np.clip(H_, -.006 * s, .013 * s)[:, None]


def hang(h, w0, amount, seed, waist=0.):
    """the shirt hangs a little over the belt, in uneven folds: shirt (v, F with sewn on pockets) -> the same with new points; h.shirt and h.buttons follow"""
    k = h.k / .1; sv, sF = h.shirt; q0 = h.sewn.v; wz = h.J[h.I["spine_01"]][2] + (.015 + waist) * k; t = (q0[:, 2] - wz) / (.13 * k); m = (t > 0) & (t < 1) & (np.abs(q0[:, 0]) < .26 * k); ax0 = h.P[h.I["pelvis"]]; d_ = unit(h.P[h.I["spine_02"]] - ax0); c = ax0 + ((sv - ax0) @ d_)[:, None] * d_; u = unit(sv - c); th = np.arctan2(q0[:, 0], -q0[:, 1]); rr = np.random.default_rng(seed); ph = rr.uniform(0, 6.28, 4); wv = 1 + .45 * np.sin(5 * th + ph[0]) + .35 * np.sin(9 * th + ph[1]) + .25 * np.sin(14 * th + ph[2]); t = t.clip(0, 1); up_ = np.clip(t / .22, 0, 1); b_ = amount * m; new = sv + u * (b_ * .017 * k * np.sin(np.pi * t ** .7) * wv.clip(.1, 2))[:, None] - d_ * (b_ * .042 * k * up_ * (1 - t) ** 1.3 * (.75 + .25 * wv.clip(0, 2)))[:, None]
    nv = w0[0].copy(); nv[:len(sv)] = new; ex = np.arange(len(sv), len(nv))
    if len(ex): nv[ex] = DR.ride_along(sv, sF, new, nv[ex])
    if hasattr(h, "buttons"): h.buttons = (DR.ride_along(sv, sF, new, h.buttons[0]), h.buttons[1])
    h.shirt = (new, sF); return nv, w0[1]


def pockets(h, sw, new, v, F, n=2, w=.118, hh=.135):
    """breast pockets with pointed flaps, sewn on the simulated shirt"""
    from folk_tack import tree, cast
    if not n: return v, F
    s = h.k / .1; T = tree(sw.v, np.array([[f[0], f[i], f[i + 1]] for f in sw.F for i in range(1, len(f) - 1)])); top = h.J[h.I["upperarm_l"]][2] - .085 * s; P, FF, sm = [], [], []; o = 0
    for sg in ((1, -1) if n == 2 else (1,)):
        for flap in (0, 1):
            nx, nz = 13, 9 if flap else 13; W, L_ = (w + .006 * flap) * s, (.058 if flap else hh) * s; lift = (.0115 if flap else .0055); G = np.zeros((nz, nx, 3))
            for i in range(nz):
                for j in range(nx):
                    a, b = j / (nx - 1) * 2 - 1, i / (nz - 1); x = sg * (.088 * s) + a * W / 2; z = top + .004 * flap - b * L_ * ((.72 + .28 * (1 - abs(a))) if flap else (.93 + .07 * (1 - abs(a) ** 3))); p, m = cast(T, (x, -.6, z), (0, 1, 0)); e = min(1 - abs(a), b if not flap else 1, 1 - b); up = lift * min(1, (e * 9) ** .5 + (.35 if e > .001 else 0)); up = lift * (.0 if e < .01 else 1.); G[i, j] = p + m * (up + .0004)
            q = G.reshape(-1, 3); P.append(q); se = np.zeros((nz, nx)); se[-1] = 1; se[:, [0, -1]] = 1 if flap else .7; se[0] = .6; sm.append(se.ravel()); fl = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])[1] < 0
            for i in range(nz - 1):
                for j in range(nx - 1): f = [i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j]; FF.append([x + o for x in (f if fl else f[::-1])])
            o += len(q)
    P = np.concatenate(P); q = DR.ride_along(sw.v, sw.F, new, P); k = len(v); h.seam = np.r_[np.zeros(k), np.concatenate(sm)]; return np.concatenate([v, q]), F + [[x + k for x in f] for f in FF]


def placket(h, sw, new, v, F, wz, w=.036):
    """button strip down the front, buttons as a separate piece in h.buttons"""
    from folk_tack import tree, cast
    s = h.k / .1; T = tree(sw.v, np.array([[f[0], f[i], f[i + 1]] for f in sw.F for i in range(1, len(f) - 1)])); top = h.J[h.I["neck_01"]][2] - .030 * s; nx, nz = 5, 44; G = np.zeros((nz, nx, 3)); N = np.zeros((nz, nx, 3))
    for i in range(nz):
        for j in range(nx): p, n = cast(T, ((j / (nx - 1) - .5) * w * s, -.7, top - (top - wz) * i / (nz - 1)), (0, 1, 0)); p, n = (p, n) if p is not None else (G[i - 1, j] - [0, 0, .01], N[i - 1, j]); G[i, j], N[i, j] = p + n * (.0004 if j in (0, nx - 1) else .0050), n
    q = DR.ride_along(sw.v, sw.F, new, G.reshape(-1, 3)); fl = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])[1] < 0; k = len(v); FF = [f if fl else f[::-1] for i in range(nz - 1) for j in range(nx - 1) for f in [[i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j]]]; B, BF = [], []; c_ = q.reshape(nz, nx, 3); th = np.arange(12) * np.pi / 6
    for i in range(3, nz - 2, 7):
        c = c_[i, 2]; X = unit(c_[i, 3] - c_[i, 1]); Z = unit(c_[i - 1, 2] - c_[i + 1, 2]); n = unit(np.cross(X, Z)); n = n if n @ (c - h.P[h.I["spine_02"]]) > 0 else -n; o = sum(len(b) for b in B); R = .0062 * s; B.append(np.concatenate([c + (X * np.cos(th)[:, None] + Z * np.sin(th)[:, None]) * R + n * .0005, c + (X * np.cos(th)[:, None] + Z * np.sin(th)[:, None]) * R + n * .0034, [c + n * .0030]])); BF += [[o + a, o + (a + 1) % 12, o + 12 + (a + 1) % 12, o + 12 + a] for a in range(12)] + [[o + 12 + a, o + 12 + (a + 1) % 12, o + 24] for a in range(12)]
    h.buttons = (np.concatenate(B), BF); se = np.zeros((nz, nx)); se[:, [0, -1]] = .8; h.seam = np.r_[getattr(h, "seam", np.zeros(0)), np.zeros(max(0, k - len(getattr(h, "seam", [])))), se.ravel()]; return np.concatenate([v, q]), F + [[x + k for x in f] for f in FF]
