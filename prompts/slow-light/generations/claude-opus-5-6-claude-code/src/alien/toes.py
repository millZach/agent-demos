"""The feet as one sees them at the pool (21.2 to 22.2 s, straight down, in the sun): toes with two joints, waists between them, round pads, folds over the joints, dark keeled nails, clay in every fold.
The sculpt in body.py ends its toes blunt and broad, which looks like cut pipes from above. shape() takes the finished body, cuts the foot off 10.5 cm over the ground and puts a new one on, meshed on the same grid, so that both have the same points along the cut. Everything above stays bit for bit as it was.
  python alien/toes.py [low] [in.npz out.npz]      default: alien/cache/listener_fine_rest.npz -> alien/cache/toes_try.npz; low: the light copy that throws our shadow -> toes_low.npz        half a minute, no Blender
export.py calls shape() at the end of "fine rest"."""
from kit import *
import sys
from body import Body, TOE
from paint import hollow
UP, HIGH = A(0, 0, 1), 10.5                                                              # nothing above HIGH (cm over the ground) is touched
# Each foot has its own four toes, so that no foot is the mirror of the other: long outer, long inner, short outer, short inner (x is always measured from the middle of the body).
#        round end of the toe     width  arch   sideways swing (+ to the right along the toe), where its joints lie, nail: length, half width, how far it stands out, turned (degrees)
FORMS = {1: [dict(tip=(19.6, 7.6, 1.5), w=3.15, mid=3.4, bow=.75, joints=(.36, .66), nail=(3.05, 1.24, .42, 5)), dict(tip=(8.0, 7.2, 1.5), w=3.0, mid=3.3, bow=-.60, joints=(.36, .66), nail=(2.85, 1.18, .34, -6)),
             dict(tip=(24.9, -4.6, 1.5), w=2.75, mid=2.9, bow=.45, joints=(.54,), nail=(2.55, 1.06, .32, 9)), dict(tip=(3.5, -6.0, 1.5), w=2.50, mid=2.8, bow=-.35, joints=(.54,), nail=(2.35, .98, .24, -8))],
         -1: [dict(tip=(18.7, 8.3, 1.5), w=3.20, mid=3.4, bow=.55, joints=(.35, .67), nail=(2.95, 1.26, .22, 2)), dict(tip=(7.6, 6.5, 1.5), w=3.05, mid=3.3, bow=-.85, joints=(.37, .65), nail=(2.95, 1.16, .40, -9)),
              dict(tip=(25.5, -3.6, 1.5), w=2.70, mid=2.9, bow=.65, joints=(.53,), nail=(2.40, 1.08, .20, 4)), dict(tip=(3.9, -6.7, 1.5), w=2.55, mid=2.8, bow=-.20, joints=(.55,), nail=(2.45, .96, .30, -3))]}
# The toes lie flat: the sun stands only 30 degrees high behind us, and whatever slopes down more steeply than that in front of a joint would be black from above. z: height of the line over the ground. From the second joint on the underside is pressed into the ground (b0 > z), so the pad ends in a flat sole and not in a point of contact
LONG = dict(at=(0, .18, .36, .51, .66, .79, .90, .97), a=(2.55, 2.30, 2.50, 2.02, 2.36, 1.96, 2.50, 2.12), z=(4.9, 4.65, 4.1, 3.4, 2.95, 2.3, 1.8, 1.4), b=(2.4, 2.25, 2.25, 1.95, 1.8, 1.65, 1.75, 1.55), b0=(2.8, 3.0, 3.4, 3.1, 2.9, 2.5, 2.3, 2.0))
SHORT = dict(at=(0, .28, .54, .74, .88, .97), a=(2.50, 2.15, 2.40, 1.94, 2.42, 2.06), z=(4.5, 3.9, 3.2, 2.4, 1.8, 1.4), b=(2.4, 2.2, 2.1, 1.8, 1.8, 1.55), b0=(2.9, 3.3, 3.1, 2.5, 2.3, 2.0))


class Toe:
    def __init__(s, f, side=1):
        s.off = A(0, 0, 0) if side > 0 else A(37.3, 11.9, 5.7)          # where in the noise this foot lies
        tip = A(*f["tip"]); a = TOE + A(0, 1.0, -1.0) + (tip - TOE) * A(.22, .1, 0); d = unit((tip - a) * A(1, 1, 0)); q = A(d[1], -d[0], 0) * f["bow"]; C, _ = curve([a, lerp(a, tip, .45) + q + A(0, 0, f["mid"] * .55), lerp(a, tip, .8) + .7 * q + A(0, 0, .5), tip], 90); F = LONG if len(f["joints"]) == 2 else SHORT; k = f["w"] / (2.8 if F is LONG else 2.5); at = np.array(F["at"]); P = np.stack([np.interp(at, np.linspace(0, 1, 90), C[:, i]) for i in range(3)], 1); P[:, 2] = F["z"]
        s.t = Tube(P, UP, np.array(F["a"]) * k, np.array(F["b"]), b0=np.array(F["b0"]), e=2.15, m=40, caps=(2, 2.25 * k)); s.f, s.k = f, k; s.len = np.linalg.norm(np.diff(s.t.C, axis=0), axis=1).sum(); s.joints = [float(np.interp(j / at[-1], np.linspace(0, 1, 40), np.linspace(0, 1, 40))) for j in f["joints"]]
        L, hw, out, turn = f["nail"]; T = unit(s.t.T[-1] * A(1, 1, 0)); r = math.radians(turn); T = A(T[0] * math.cos(r) + T[1] * math.sin(r), -T[0] * math.sin(r) + T[1] * math.cos(r), 0); s.T, s.U = T, np.cross(T, UP); s.end = s.t.C[-1] + T * s.t.caps[1]; s.L, s.hw, s.out = L, hw, out
    def nail_at(s, P):
        """Place on the nail in cm: along (0 at the round end of the toe, minus towards the foot) and across; and how far out of its outline (1 = on the edge)."""
        d = P - s.end; a, b = d @ s.T, d @ s.U; back = -s.L + s.out; h = s.half(a); mid = back + 1.0; n = np.where(a > mid, np.abs(b) / np.maximum(h, 1e-3), np.sqrt((b / s.half(mid)) ** 2 + np.minimum((a - mid) / 1.0, 0) ** 2)); return a, b, n
    def half(s, a):
        """Half the width of the nail along its length: full in the middle, narrower to the front, round at the end."""
        x = np.clip((np.asarray(a, float) - (s.out - s.L)) / s.L, 0, 1); return s.hw * np.interp(x, [0, .12, .35, .60, .82, .92, .97, 1.0], [.86, .95, 1.0, .97, .84, .64, .42, .0])
    def detail(s, P):
        """What is added to the smooth toe, in cm outwards, and how deep in a fold a point lies (0..1)."""
        d, t, u, v = s.t.full(P); near_ = np.exp(-np.clip(d, 0, None) / .5) * (d < 1.5); top = smooth(-.35, .55, v / np.maximum(np.interp(t, np.linspace(0, 1, 40), s.t.b1), .5)); o = np.zeros(len(P)); fold = np.zeros(len(P)); P0, P = P, P + s.off; wob = .16 * noise(P, .8, 311) + .06 * noise(P, 2.3, 313); x = t * s.len
        for j in s.joints:
            for m, (off, dep, wd) in enumerate(((-1.05, .07, .16), (-.38, .13, .20), (.34, .15, .20), (.95, .06, .15))): g = np.exp(-((x - j * s.len - off - 1.5 * wob - .16 * (u / 2.0) ** 2 * np.sign(off)) / wd) ** 2) * top * smooth(-.42, .38, noise(P * A(1, .35, 1) + A(7.3 * m, 0, 40 * j), .42, 315) + (.30, .0, .22, .34)[m] * np.sign(u) * (1 if m % 2 else -1) + .12); o -= dep * g; fold = np.maximum(fold, g * dep / .15)
            o += .13 * np.exp(-((x - j * s.len) / 1.25) ** 2) * top                                  # the joint itself, between its folds
        o += .30 * np.exp(-(u / .40) ** 2) * smooth(.70, .30, t) * smooth(.0, .06, t) * top           # the sinew that lifts the toe
        P = P0; o += .34 * np.exp(-((P[:, 2] - .70) / .62) ** 2) * smooth(.76, .88, t) + .16 * np.exp(-((P[:, 2] - .9) / .8) ** 2) * np.exp(-((t - .52) / .12) ** 2)          # the pad and the flesh behind it spread under the weight
        o += .09 * noise(P + s.off, .42, 341) + .05 * noise(P + s.off, 1.15, 343)                    # no tube: grown, uneven
        a, b, n = s.nail_at(P); on = (P[:, 2] > .9) * smooth(s.out - s.L - 1.2, s.out - s.L - .5, a); o += on * (.13 * np.exp(-((n - 1.26) / .20) ** 2) * (a < .1) - .12 * smooth(1.12, .92, n)); fold = np.maximum(fold, on * .9 * np.exp(-((n - 1.04) / .10) ** 2) * (a < 0))          # a low wall of skin round the nail
        return o * near_, fold * near_
    def nail(s, f, side, seed, nu=44, nv=23):
        """A closed blade set into the skin: points, quads, and for each point how far along (0 to 1) and across (-1 to 1). f: the finished skin, to lay it on."""
        x = np.linspace(0, 1, nu) ** .92; back = s.out - s.L; a = back + x * s.L; h = s.half(a); h[-1] = s.half(back + .985 * s.L) * .5; b = np.linspace(-1, 1, nv); G = s.end + a[:, None, None] * s.T + (h[:, None] * b)[..., None] * s.U; ridge = np.minimum(a, -.75)          # the height comes from the skin; in front of the toe it runs on
        Q = s.end + ridge[:, None] * s.T; z = np.full(nu, 6.0)
        for _ in range(60): q = Q.copy(); q[:, 2] = z; z -= np.clip(f(q * A(side, 1, 1)), 0, .4) * .9
        dz = np.gradient(z, a); k = int(np.argmax(a > -.75)); b_ = max(1, round(nu / 9)); slope = np.clip((z[k - 1] - z[k - 1 - b_]) / (a[k - 1] - a[k - 1 - b_]), -.5, -.05); z = np.where(a > -.75, z[k - 1] + slope * (a - a[k - 1]) - .10 * np.clip(a + .75, 0, None) ** 2, z); w_ = max(1, round(nu / 11)); z = np.convolve(np.pad(z, w_, mode="edge"), np.ones(2 * w_ + 1) / (2 * w_ + 1), "valid")
        lift = np.interp(x, [0, .08, .25, 1], [-.10, .04, .13, .15]); arch = .46 * np.abs(b) ** 2.2; keel = .075 * np.exp(-(b / .16) ** 2); Z = z[:, None] + lift[:, None] - arch[None] * np.minimum(h[:, None] / s.hw + .15, 1) + keel[None] * smooth(0, .2, x)[:, None]; G[..., 2] = Z
        G[..., 2] += .022 * noise(np.stack([np.broadcast_to(a[:, None] * 2.2, Z.shape).ravel(), np.broadcast_to(b * .3, Z.shape).ravel() + seed, 0 * Z.ravel()], 1), 1.0, 71).reshape(Z.shape)          # rings of growth
        chip = .16 * noise(np.stack([b * 2.6 + seed * 3.1, 0 * b, 0 * b], 1), 1.0, 73); G += (chip[None] * smooth(.86, 1.0, x)[:, None])[..., None] * s.T                                                   # the worn edge
        low = G.copy(); low[..., 2] -= .20 * (1 - .25 * np.abs(b)[None]); V = np.concatenate([G.reshape(-1, 3), low.reshape(-1, 3)]); i = np.arange(nu * nv).reshape(nu, nv); n = nu * nv; q = lambda g, flip: np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)[:, ::-1 if flip else 1]
        E = [q(i, True), q(i + n, False)]
        for e, flip in ((i[:, 0], True), (i[:, -1], False), (i[0], False), (i[-1], True)): w = np.stack([e[:-1], e[1:], e[1:] + n, e[:-1] + n], 1); E.append(w[:, ::-1] if flip else w)
        Q = np.concatenate(E); N = normals(V, Q); Q = Q if (N[:n, 2]).mean() > 0 else Q[:, ::-1]; V = V * A(side, 1, 1); return V, Q if side > 0 else Q[:, ::-1], np.stack([np.tile(np.repeat(x, nv), 2), np.tile(b, 2 * nu)], 1)


def webs(toes):
    """Skin between the toes, with a hollow front edge: between the long ones thinner and lower up to the second joint, to the side toes only a fold at the root. """
    o = []
    for a, b, t0, t1, th in ((0, 1, .10, .42, 1.0), (0, 2, .08, .32, 1.2), (1, 3, .08, .32, 1.2)):
        x = np.linspace(t0, t1, 5); f = lambda t, y: np.stack([np.interp(y, np.linspace(0, 1, len(t.t.C)), t.t.C[:, i]) for i in range(3)], 1); y = x if b == 1 else x * 1.25; P, Q = f(toes[a], x), f(toes[b], y); w = np.linalg.norm((P - Q)[:, :2], axis=1) / 2; C = (P + Q) / 2; C[:, 2] = np.linspace(4.0, 2.3, 5) if b == 1 else C[:, 2] - np.linspace(.2, .9, 5); o.append(Tube(C, UP, w + .2, np.linspace(1.6, .50, 5) * th, b0=np.linspace(1.9, .75, 5) * th, e=2.2, m=20, caps=(1, .5)))
    return o


def shape(v, q, iw, at=None, h=.12):
    """The body with finished feet. iw: (bones, weights), at: the painted numbers (None: the light copy, which only throws shadows). h: the finest cell the body was meshed with. Points and faces above the foot stay exactly as they are."""
    import skeleton as sk; from mesher import mesh as fast; from scipy.spatial import cKDTree
    t0_ = time.time(); paint, at = at is not None, {k: x for k, x in (at or {}).items() if k != "claw"}; top_z = HIGH if h < .2 else 15.0; v0, q0 = v.astype(float), q.astype(np.int64); B0 = Body(); B0.skin(); BS, TS = {}, {}; I, W = iw
    for sd in (1, -1): TS[sd] = [Toe(f, sd) for f in FORMS[sd]]; BS[sd] = Body(); BS[sd].toes = [t.t for t in TS[sd]] + webs(TS[sd]); BS[sd].skin()
    B = BS[1]
    part = lambda P: smooth(HIGH - 1.2, HIGH - 3.4, P[:, 2]) * smooth(-20, -15.5, P[:, 1])                              # 1 = the new foot, 0 = exactly the old one
    def field(P, more=False, new=False):
        w = part(P) if not new else np.ones(len(P)); d = B0.field(P) if not new else np.zeros(len(P)); g = np.zeros(len(P)); m = w > 0
        if m.any():
            X = P[m]; n = np.empty(len(X)); R = X * np.where(X[:, :1] < 0, A(-1, 1, 1), A(1, 1, 1)); o = np.zeros(len(X)); h = np.zeros(len(X)); right = X[:, 0] >= 0
            for sd in (1, -1):
                k_ = np.where(right == (sd > 0))[0]
                if not len(k_): continue
                n[k_] = BS[sd].field(X[k_]); hit = k_[np.abs(n[k_]) < 1.2]
                for t in TS[sd]: x, y = t.detail(R[hit]); o[hit] = np.where(np.abs(x) > np.abs(o[hit]), x, o[hit]); h[hit] = np.maximum(h[hit], y)
            n = np.maximum(n - o * smooth(0, .5, X[:, 2]), .10 - X[:, 2]); d[m] = d[m] + (n - d[m]) * w[m]; g[m] = h * w[m]
        return (d, g) if more else d
    # the box starts on a corner of the big cells of Body.mesh, so that the cells are the same ones
    lo, top = A(-118, -45, -2), h * 64; a = lo + top * np.floor((A(-33.4, -29.4, -2) - lo) / top); lid = top_z + max(2.5, 14 * h); V1, Q1 = fast(lambda P: np.maximum(field(P), P[:, 2] - lid), a, A(33.5, 17, lid + .3), h, size=lambda P: np.where(part(P) > .02, h, 6 * h), lmax=6, say="feet"); t1 = time.time()
    m0, m1 = v0[q0].mean(1)[:, 2], V1[Q1].mean(1)[:, 2]; cut = top_z + max(np.linspace(-.05, .05, 41) * h / .12, key=lambda c: min(np.abs(m0 - top_z - c).min(), np.abs(m1 - top_z - c).min())); q0, Q1 = q0[m0 >= cut], Q1[m1 < cut]; tree = cKDTree(v0)
    use = np.unique(q0); re0 = np.full(len(v0), -1); re0[use] = np.arange(len(use)); low = np.unique(Q1); dist, near_ = tree.query(V1[low]); edge = lambda Q: (lambda e: e[(e[:, 0] != e[:, 1])])(np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), 1))
    def rim(Q): e, n = np.unique(edge(Q), axis=0, return_counts=True); return np.unique(e[n == 1])
    r0, r1 = rim(q0), rim(Q1); on = np.isin(low, r1); same = on & (dist < h / 60) & np.isin(near_, r0); print(f"feet: cut at {cut:.3f} cm, {len(r0)} points along it above and {len(r1)} below, {same.sum()} of them the same (at most {dist[same].max() * 1e4:.2f} micrometres apart); {t1 - t0_:.0f} s", flush=True); assert same.sum() == len(r0) == len(r1), "the halves do not fit"
    n0 = len(use); to = np.full(len(V1), -1); to[low[same]] = re0[near_[same]]; fresh = low[~same]; to[fresh] = n0 + np.arange(len(fresh)); V = np.concatenate([v0[use], V1[fresh]]); Q = np.concatenate([re0[q0], to[Q1]]); e, n = np.unique(edge(Q), axis=0, return_counts=True); print(f"feet: {(n == 1).sum()} open edges, {(n > 2).sum()} with more than two faces", flush=True)
    # what the old skin had there: paint from the nearest points, weights from the rule itself
    dist, k4 = tree.query(V1[fresh], 4); w4 = 1 / (dist + 1e-4) ** 2; w4 /= w4.sum(1, keepdims=True); take = lambda x: np.concatenate([np.asarray(x, float)[use], (np.asarray(x, float)[k4] * w4[..., None]).sum(1)]); data = {"at_" + k: take(x) for k, x in at.items()}
    if paint: data["at_rest"][n0:] = V1[fresh]
    i1, w1 = sk.body_weights(V1[fresh], B.arm); k = I.shape[1]; k1 = i1.shape[1]; assert k1 <= k, (k1, k); I2 = np.concatenate([I[use], np.pad(i1, ((0, 0), (0, k - k1))).astype(I.dtype)]); W2 = np.concatenate([W[use], np.pad(w1, ((0, 0), (0, k - k1))).astype(W.dtype)]); ie, we = sk.body_weights(v0[r0], B.arm); full = lambda i, w: (lambda D: (np.add.at(D, (np.arange(len(i))[:, None], i), w), D)[1])(np.zeros((len(i), len(sk.NAMES)))); print(f"feet: weights along the cut differ by {np.abs(full(ie, we) - full(I[r0], W[r0])).max():.6f} at most", flush=True)
    s = n0 + np.arange(len(fresh)); fade = part(V[s]); d, g = field(V[s], True); print(f"feet: {len(fresh):,} new points; the skin lies {np.abs(d).max():.3f} cm at most from the shape, {np.abs(d).mean():.4f} on average; {time.time() - t0_:.0f} s", flush=True)
    # paint: dark folds, clay on everything that touches the ground and in the folds, worn tops
    if paint:
        N = normals(V, Q)[s]; P = V[s]; cav = hollow(lambda X: field(X, new=True), P, N, ((.12, .35), (.30, .40), (.9, .40), (2.2, .30))); n1, n2, n3 = fbm(P, .45, 321, 4), fbm(P, 1.6, 323, 3), noise(P, 5.5, 325); z = P[:, 2] + .55 * n1; low = smooth(3.0, .5, z); wall = smooth(.80, .15, N[:, 2]); fold = np.clip(np.maximum(g, .9 * cav), 0, 1)
        clay = np.clip(.95 * low * (.45 + .55 * wall) + .55 * smooth(-.15, .55, n1 + .4 * n2) * smooth(9.5, 5.0, P[:, 2]) * (.35 + .65 * smooth(.2, .9, N[:, 2])) + .35 * cav * smooth(-.2, .5, n2), 0, 1) * (.80 + .45 * n3); tipw = smooth(-6., 9., P[:, 1] + .55 * np.abs(np.abs(P[:, 0]) - 13.4) + 2.2 * n1); clay = np.clip(np.maximum(clay, (.16 + .50 * tipw) * smooth(-.75, .35, n1 + .3 * n2) * smooth(.05, .6, N[:, 2])), 0, .95); mix = lambda old, new: old + (new - old) * fade; S, M_, L_ = data["at_skin"], data["at_mark"], data["at_life"]; damp = smooth(1.25, .45, P[:, 2] + .45 * n1 + .25 * n2); clay = clay * (1 - .85 * damp)          # where the skin touches the wet stone: no dust, darker, with a thin shine
        S[s, 0] = mix(S[s, 0], np.minimum(S[s, 0], .12)); S[s, 1] = np.maximum(mix(S[s, 1], 0), .75 * damp * fade); S[s, 2] = mix(S[s, 2], np.clip(np.maximum(fold, .45 * damp), 0, 1)); L_[s, 0] = mix(L_[s, 0], clay); L_[s, 2] = mix(L_[s, 2], .45 * smooth(.55, .95, N[:, 2]) * smooth(.1, -.4, n1)); M_[s, 2] = mix(M_[s, 2], 1.0)
    # nails: closed blades of their own, stiff on the toes
    f = field; VV, QQ, II, WW = [V], [Q], [I2], [W2]; X = {k_: [x] for k_, x in data.items()}; o = flesh = len(V)
    for sd, n in ((1, "R"), (-1, "L")):
        for j, t in enumerate(TS[sd]):
            a, b, wu = t.nail(f, sd, 10 * j + (sd < 0), *((44, 23) if paint else (16, 7))); m = len(a); VV.append(a); QQ.append(b + o); o += m; ib = np.zeros((m, k), I.dtype); ib[:, 0] = sk.IDX["toes_" + n]; wb = np.zeros((m, k), W.dtype); wb[:, 0] = 1; II.append(ib); WW.append(wb); tn = .5 + .5 * noise(a, .9, 331 + j); edge = smooth(t.out - t.L + .9, t.out - t.L, (a * A(sd, 1, 1) - t.end) @ t.T)
            for k_, x in X.items(): x.append({"at_rest": a, "at_skin": np.stack([0 * tn, .30 + .2 * tn, .50 + .25 * tn], 1), "at_mark": np.column_stack([wu, np.clip(.25 + .30 * tn + .55 * edge + .35 * np.abs(wu[:, 1]) ** 3, 0, 1)]), "at_life": np.stack([.16 * tn + .45 * edge, 0 * tn, .5 + .4 * tn], 1)}[k_])
    V, Q, I2, W2 = (np.concatenate(x) for x in (VV, QQ, II, WW)); V = V.astype(np.float32); V[:n0] = v[use]; out = {k_[3:]: np.concatenate(x).astype(np.float32) for k_, x in X.items()}
    for k_, x in at.items(): out[k_][:n0] = np.asarray(x, np.float32)[use]
    if paint: out["claw"] = (np.arange(len(V)) >= flesh).astype(np.float32)          # the nails: horn, not skin (their "mark" is along, across, dirt)
    print(f"feet: {len(V):,} points, {len(Q):,} faces (before {len(v):,}, {len(q):,}), {n0:,} points as they were; {time.time() - t0_:.0f} s", flush=True)
    return V, clean(Q).astype(q.dtype), (I2, W2), out


if __name__ == "__main__":
    t0 = time.time(); low = "low" in sys.argv; g = [x for x in sys.argv[1:] if x != "low"]; a = [pathlib.Path(x) for x in g[:2]] or [CACHE / f"listener_{'low' if low else 'fine'}_rest.npz", CACHE / f"toes_{'low' if low else 'try'}.npz"]; z = dict(np.load(a[0])); at = {k[8:]: z[k] for k in z if k.startswith("body/at_")}; V, Q, (I, W), at = shape(z["body/v"], z["body/q"], (z["body/i"], z["body/w"]), None if low else at, .4 if low else .12)
    for k, x in {"body/v": V, "body/q": Q, "body/i": I, "body/w": W, **{"body/at_" + k: x for k, x in at.items()}}.items(): z[k] = x
    np.savez(a[1], **z); c = Q[:, :, None] * 0; m = (V[:, 2] < 12) & (V[:, 0] > 0); keep = m[Q].all(1); re = np.cumsum(m) - 1; v, f = V[m].astype(float), re[Q[keep]]; col = np.full((m.sum(), 3), .4) if low else np.where(at["skin"][m, 2:3] > .45, .16, .40) * A(1.0, .93, .85) + .25 * at["life"][m, :1]; S = Scene([(v, f, col)], ground=0, amb=.7); sun = (-.366, -.785, .5); pics = [S.view(persp((13.5, -40, 230), (13.5, -1, 0), 13), 900, 900, sun=sun), S.view(persp((60, 60, 45), (13.5, 2, 2), 26), 900, 900, sun=sun), S.view(persp((-20, 75, 30), (13.5, 2, 2), 24), 900, 900, sun=(.3, .6, .6))]
    f = f"look/alien/_toes{'_low' if low else ''}.jpg"; sheet(f, pics, 3, ["from the eye", "from the right in front", "from the left in front"]); print(f"saved {a[1]}, {f}, {time.time() - t0:.0f} s")
