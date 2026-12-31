"""Settles the hoodie on her: sewn round the rest pose, hood pushed back, then the body goes over into the key pose while the cloth follows.
Own solver (numba): small steps, stretch along every edge, true bending, contact with friction against the distance field of the body, cloth against cloth.
  ./W -p -m 2 -t 4 src/woman/cloth.py .006 up      -> cache/woman/cloth_up.npz"""
import math, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from numba import njit, prange
from woman import pattern, pose, body, nets
RHO, BEND = .32, 3e-6                      # kg per square metre, bending stiffness N m
THICK = .0021                              # half of the cloth, distance to the skin


def build(S, bend=BEND):
    T2, T, P = S["tri2"], S["tri"], S["p2"]; e2 = np.concatenate([T2[:, [0, 1]], T2[:, [1, 2]], T2[:, [2, 0]]]); L = np.linalg.norm(P[e2[:, 0]] - P[e2[:, 1]], axis=1); e = np.sort(S["weld"][e2], 1); key = e[:, 0].astype(np.int64) * S["n"] + e[:, 1]; u, inv, c = np.unique(key, return_inverse=True, return_counts=True)
    rib = np.isin(S["panel"][e2[:, 0]], [S["names"].index(k) for k in ("H", "CR", "CL")]); w = np.where(rib, 3.0, 1.0); l = np.bincount(inv, L * w) / np.bincount(inv, w); E = np.stack([u // S["n"], u % S["n"]], 1)
    soft = np.bincount(inv, rib) / c
    a = P[T2]; ar = .5 * np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])); hood = np.isin(S["panel"][T2[:, 0]], [S["names"].index(k) for k in ("OR", "OL", "H", "CR", "CL")]); mass = np.zeros(S["n"])
    for i in range(3): mass += np.bincount(T[:, i], ar * RHO * np.where(hood, 1.9, 1.) / 3, S["n"])
    # (seams: the thread draws them in a little, 2.5 %)
    # hinges: the two triangles beside an edge
    nt = len(T); own = np.r_[np.arange(nt), np.arange(nt), np.arange(nt)]; opp = np.r_[T[:, 2], T[:, 0], T[:, 1]]; oL = np.stack([np.r_[np.linalg.norm(a[:, i] - a[:, j], axis=1), np.linalg.norm(a[:, (i + 1) % 3] - a[:, (j + 1) % 3], axis=1), np.linalg.norm(a[:, (i + 2) % 3] - a[:, (j + 2) % 3], axis=1)] for i, j in ((0, 1), (0, 2), (1, 2))], 1)
    o = np.argsort(inv, kind="stable"); st = np.r_[0, np.cumsum(c)][:-1]; tw = np.flatnonzero(c == 2); i, j = o[st[tw]], o[st[tw] + 1]
    def cots(k):                                                    # triangle k: edge length l, sides from its two ends to the far point (sorted by the end number)
        first = S["weld"][e2[k, 0]] < S["weld"][e2[k, 1]]; l0, s0, s1 = oL[k, 0], np.where(first, oL[k, 1], oL[k, 2]), np.where(first, oL[k, 2], oL[k, 1]); A4 = 4 * np.maximum(ar[own[k]], 1e-9); return (l0 ** 2 + s0 ** 2 - s1 ** 2) / A4, (l0 ** 2 + s1 ** 2 - s0 ** 2) / A4
    a0, a1 = cots(i); b0, b1 = cots(j); H = np.stack([E[tw, 0], E[tw, 1], opp[i], opp[j]], 1); C = np.stack([a1 + b1, a0 + b0, -a0 - a1, -b0 - b1], 1); band = np.isin(S["panel"][T2[:, 0]], [S["names"].index(k_) for k_ in ("H", "CR", "CL")]); stiff = np.where(band[own[i]] & band[own[j]], 6.0, np.where(hood[own[i]] & hood[own[j]], 1.8, 1.0)); onseam = S["seam"][e2[:, 0]] + S["seam"][e2[:, 1]] < 1e-6; l *= np.where(np.bincount(inv, onseam) > 0, .975, 1.0); al = (ar[own[i]] + ar[own[j]]) / 3 / (bend * stiff); ok = (H[:, 2] != H[:, 3]) & (np.abs(C).max(1) < 12); return E.astype(np.int64), l, soft, mass, H[ok].astype(np.int64), C[ok], al[ok]


@njit(fastmath=True)
def solve(X, V, X0, w, E, L, sof, H, C, al, pairs, npair, near, nd, nn, drag, G, dt, sub, delta, mu, damp, pin, ptar, pk, cs, cb):
    n = len(X); ie = 1.0 / (dt * dt)
    for s in range(sub):
        for i in range(n):
            for k in range(3): V[i, k] += G[i, k] * dt; X0[i, k] = X[i, k]; X[i, k] += V[i, k] * dt
        for q in range(len(E)):
            a, b = E[q, 0], E[q, 1]; dx, dy, dz = X[a, 0] - X[b, 0], X[a, 1] - X[b, 1], X[a, 2] - X[b, 2]; l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12; c = l - L[q]; at = (cs * (1 + 14 * sof[q]) * (1.0 if c > 0 else 2.5)) * ie; g = -c / (w[a] + w[b] + at) / l; X[a, 0] += w[a] * g * dx; X[a, 1] += w[a] * g * dy; X[a, 2] += w[a] * g * dz; X[b, 0] -= w[b] * g * dx; X[b, 1] -= w[b] * g * dy; X[b, 2] -= w[b] * g * dz
        for q in range(len(H)):
            kx = ky = kz = 0.0; sw = 0.0
            for m in range(4): i = H[q, m]; c = C[q, m]; kx += c * X[i, 0]; ky += c * X[i, 1]; kz += c * X[i, 2]; sw += w[i] * c * c
            g = -1.0 / (sw + al[q] * cb * ie)
            for m in range(4): i = H[q, m]; f = g * C[q, m] * w[i]; X[i, 0] += f * kx; X[i, 1] += f * ky; X[i, 2] += f * kz
        for q in range(npair):
            a, b = pairs[q, 0], pairs[q, 1]; dx, dy, dz = X[a, 0] - X[b, 0], X[a, 1] - X[b, 1], X[a, 2] - X[b, 2]; l2 = dx * dx + dy * dy + dz * dz
            if l2 < delta * delta and l2 > 1e-14:
                l = math.sqrt(l2); g = .5 * (delta - l) / l; X[a, 0] += g * dx; X[a, 1] += g * dy; X[a, 2] += g * dz; X[b, 0] -= g * dx; X[b, 1] -= g * dy; X[b, 2] -= g * dz
                for k in range(3):                                      # cloth on cloth does not slide freely
                    v = .5 * ((X[a, k] - X0[a, k]) - (X[b, k] - X0[b, k])) * .25; X[a, k] -= v; X[b, k] += v
        for i in range(len(pin)):
            p = pin[i]
            for k in range(3): X[p, k] += (ptar[i, k] + drag[p, k] * 0 - X[p, k]) * pk[i]
        for i in range(n):
            if near[i]:
                d = nd[i] + (X[i, 0] * nn[i, 0] + X[i, 1] * nn[i, 1] + X[i, 2] * nn[i, 2]) - (drag[i, 0] * nn[i, 0] + drag[i, 1] * nn[i, 1] + drag[i, 2] * nn[i, 2]) * (s + 1)
                if d < 0:
                    for k in range(3): X[i, k] -= d * nn[i, k]
                    tx, ty, tz = X[i, 0] - X0[i, 0] - drag[i, 0], X[i, 1] - X0[i, 1] - drag[i, 1], X[i, 2] - X0[i, 2] - drag[i, 2]; q = tx * nn[i, 0] + ty * nn[i, 1] + tz * nn[i, 2]; tx -= q * nn[i, 0]; ty -= q * nn[i, 1]; tz -= q * nn[i, 2]; t = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-12; f = min(1.0, mu * (-d + 2e-6) / t); X[i, 0] -= f * tx; X[i, 1] -= f * ty; X[i, 2] -= f * tz
        for i in range(n):
            v2 = 0.0
            for k in range(3): V[i, k] = (X[i, k] - X0[i, k]) / dt * damp; v2 += V[i, k] ** 2
            if v2 > 9.0:
                f = 3.0 / math.sqrt(v2)
                for k in range(3): V[i, k] *= f


@njit(fastmath=True)
def close(X, r, h, skipA, skipB, cap):
    """pairs of points nearer than r that are not neighbours in the cloth (sorted table of neighbours: skipA start, skipB numbers)"""
    n = len(X); M = 1 << 18; head = np.full(M, -1, np.int64); nxt = np.empty(n, np.int64); c = np.empty((n, 3), np.int64); out = np.empty((cap, 2), np.int64); m = 0
    for i in range(n):
        for k in range(3): c[i, k] = int(math.floor(X[i, k] / r))
        q = (c[i, 0] * 73856093 ^ c[i, 1] * 19349663 ^ c[i, 2] * 83492791) & (M - 1); nxt[i] = head[q]; head[q] = i
    for i in range(n):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    q = ((c[i, 0] + dx) * 73856093 ^ (c[i, 1] + dy) * 19349663 ^ (c[i, 2] + dz) * 83492791) & (M - 1); j = head[q]
                    while j >= 0:
                        if j < i and c[j, 0] == c[i, 0] + dx and c[j, 1] == c[i, 1] + dy and c[j, 2] == c[i, 2] + dz and (X[i, 0] - X[j, 0]) ** 2 + (X[i, 1] - X[j, 1]) ** 2 + (X[i, 2] - X[j, 2]) ** 2 < r * r:
                            ok = True
                            for k in range(skipA[i], skipA[i + 1]):
                                if skipB[k] == j: ok = False; break
                            if ok and m < cap: out[m, 0] = i; out[m, 1] = j; m += 1
                        j = nxt[j]
    return out, m


@njit(parallel=True, fastmath=True)
def skin(P, L, R, B, far, D, N):
    """distance and direction (metres) of the body and of the boxes (chair, table); direction only where it is near"""
    for i in prange(len(P)):
        x, y, z = P[i, 0] * 1e3, P[i, 1] * 1e3, P[i, 2] * 1e3; d = full(x, y, z, L, R, B); D[i] = d * 1e-3
        if d < far: a = full(x + .5, y, z, L, R, B) - d; b = full(x, y + .5, z, L, R, B) - d; c = full(x, y, z + .5, L, R, B) - d; g = math.sqrt(a * a + b * b + c * c) + 1e-9; N[i, 0] = a / g; N[i, 1] = b / g; N[i, 2] = c / g


@njit(fastmath=True)
def full(x, y, z, L, R, B):
    d = body.field(x, y, z, L, R)
    for k in range(len(B)):
        qx, qy, qz = abs(x - B[k, 0]) - B[k, 3], abs(y - B[k, 1]) - B[k, 4], abs(z - B[k, 2]) - B[k, 5]; o = math.sqrt(max(qx, 0.) ** 2 + max(qy, 0.) ** 2 + max(qz, 0.) ** 2) + min(max(qx, max(qy, qz)), 0.0) - B[k, 6]; d = min(d, o)
    return d


BOX = np.array([(-55, -625, 432, 192, 187, 10, 10), (0, 30, 720, 690, 410, 10, 10), (-55, -882, 755, 178, 2, 27, 5), (-55, -858, 625, 178, 2, 18, 5)], float)          # seat of the chair (top 452), table (top 740)


BOXT = BOX.copy(); BOXT[1] = (0, 30, 480, 690, 410, 250, 10)          # for the movement the table is solid down to the floor: under a thin plate the left cuff hooked itself when the arm rose
from woman.jaw import JAW, jaw_


def bones(J):
    """frames that carry the skin (for friction), and the lines they lie on"""
    F, A, B = [], [], []
    def add(R, p, a, b): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; F.append(m); A.append(a); B.append(b)
    add(J["Rp"], J["hip"], J["hip"] + [-.1, 0, 0], J["hip"] + [.1, 0, .03]); add(J["Rc"], J["T12"], J["T12"], J["C7"]); add(J["Rc"], J["T12"], J["shL"], J["shR"]); add(J["Rn"], J["C7"], J["C7"], J["C1"])
    for s in "RL":
        a = J["arm" + s]; add(a["upper"][:3, :3], J["sh" + s], J["sh" + s], J["el" + s]); add(a["fore"][:3, :3], J["el" + s], J["el" + s], J["wr" + s]); add(np.eye(3), J["thigh" + s], J["thigh" + s], J["knee" + s])
    return np.array(F), np.array(A), np.array(B)


def run(key, h=.0055, T1=.9, T2=1.1, T3=1.1, dt=1 / 1000., block=5, log=True, cuff=None, bend=BEND, mu=.38, tag="", play=None, take=None, sink=None):
    """play: seconds of the film at which the cloth is kept while the pose goes on from pose.LIDTIME[0] in real time -> cloth_<key>_<second>.npz"""
    if take: from woman import take as mv                          # take = (first second, last second): the whole movement of take.py; sink(number of the picture, points) every 1/60 s
    LT = pose.LIDTIME if not take else take; play_ = play or take; T3 = .7 if play_ else T3; Tp = max(play) - LT[0] + .016 if play else take[1] - take[0] + .02 if take else 0.; keep = {}
    cuff = cuff or {"up": (.170, .118), "push": (.215, .172)}.get(key, (.180, .135))          # how far below the elbow the lower end of the cuff lies, before and after
    t0 = time.time(); S = pattern.sew(h); E, L, sof, mass, H, C, al = build(S, bend); jw = pose.numbers(key)["jaw"]; NR = pose.numbers("rest"); NB = mv.numbers(take[0]) if take else None;          # the movement: settled in its own first second, not in the key, or the arms jump out of the sleeves
    J = pose.at("rest"); X = pattern.place(S, J); n = len(X); w = 1 / mass; rg = np.random.default_rng(2); fq = rg.normal(0, 1, (24, 3)); fq *= rg.uniform(60, 190, 24)[:, None] / np.linalg.norm(fq, axis=1)[:, None]; X = X + .0011 * np.sin(X @ fq.T + rg.uniform(0, 6.28, 24)) @ rg.normal(0, 1, (24, 3)); bk = np.zeros(n); bk[S["weld"]] = S["panel"] == S["names"].index("B"); X[:, 1] -= bk * .009 * (1 + np.sin(X[:, 0] * 6.283 / .088 + .9 + 2.2 * X[:, 2])) * np.clip((X[:, 2] - .50) / .1, 0, 1); V = np.zeros_like(X);          # not quite smooth to begin with: folds need a seed
    X0 = X.copy()
    e2 = np.concatenate([E, E[:, ::-1]]); o = np.argsort(e2[:, 0]); sA = np.r_[0, np.cumsum(np.bincount(e2[:, 0], minlength=n))]; sB = e2[o, 1]; nm = S["names"]; wp = np.zeros(n, int); wp[S["weld"]] = S["panel"]; hood = np.isin(wp, [nm.index("OR"), nm.index("OL")]); hv = np.zeros(n); hv[S["weld"]] = S["p2"][:, 1]; delta = min(.0046, .62 * h) if h < .0075 else .0050
    pins, along = {}, {}
    for s in "RL": m = np.flatnonzero(S["panel"] == nm.index("C" + s)); u_, i_ = np.unique(S["weld"][m], return_index=True); pins[s] = u_; along[s] = S["p2"][m][i_][:, 1]                    # the whole cuff lies flat on the forearm, its lower end holds best
    pin = np.concatenate([pins["R"], pins["L"]]); pk = np.interp(np.concatenate([along["R"], along["L"]]), [0, .02, pattern.CUFF], [.10, .06, .035]); N = np.zeros((n, 3)); D = np.zeros(n); fr, _, _ = bones(J); nb = int((T1 + T2 + T3 + Tp) / dt / block); G = np.zeros((n, 3)); ang = {}
    for s in "RL":
        a = J["arm" + s]["fore"]; q = (X[pins[s]] - a[:3, 3]) @ a[:3, :3]; ang[s] = np.arctan2(q[:, 2], q[:, 0])
    # which way is outside, piece by piece
    T = S["tri"]; tp = S["panel"][S["tri2"][:, 0]]; nrm = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); mid = X[T].mean(1); flip = np.zeros(len(T), bool)
    for i, k in enumerate(nm):
        m = tp == i; q = mid[m]
        if k in "FBH": o = q - [J["hip"][0], J["T12"][1] + .03, 0]; o[:, 2] = 0
        elif k[0] == "O": o = q - J["C7"] - [0, .035, 0]; o[:, 2] *= .3
        else: a = J["arm" + k[1]]; e, g = J["el" + k[1]], J["sh" + k[1]]; w_ = J["wr" + k[1]]; d1 = q - g; u1 = (e - g) / np.linalg.norm(e - g); o1 = d1 - np.outer(d1 @ u1, u1); d2 = q - e; u2 = (w_ - e) / np.linalg.norm(w_ - e); o2 = d2 - np.outer(d2 @ u2, u2); o = np.where(((q - e) @ u1 > 0)[:, None], o2, o1)
        flip[m] = (nrm[m] * o).sum() < 0
    print(f"{key}: {n} points, {len(E)} edges, {len(H)} hinges, {nb} blocks", flush=True)
    for b in range(nb):
        t = b * block * dt; k = np.clip((t - T1) / T2, 0, 1); k = k * k * (3 - 2 * k); J = pose.at(("rest", key, k)) if k < 1 and not take else pose.joints({q_: pose.blend(NR[q_], NB[q_], k) for q_ in NR}) if take else pose.at(key); tf = LT[0] + t - T1 - T2 - T3
        if play and tf > pose.LIDTIME[0]: J = pose.at(min(tf, pose.LIDTIME[1])); [keep.__setitem__(q_, X.copy()) for q_ in play if q_ not in keep and tf >= q_]
        jn = jw * k; cf = {}
        if take and tf >= take[0] - 1e-6:
            ts = min(tf, take[1]); nu = mv.numbers(ts); J = pose.joints(nu); jn = nu["jaw"]; cf = {s: mv.cuff(ts, s) for s in "RL"}; fi = round(tf * 60)
            if abs(tf * 60 - fi) < .02: sink(fi, X)
        Lo, R = body.prims(J); f2, A, B = bones(J); M = f2 @ np.linalg.inv(fr); fr = f2
        ab = B - A; q = X[:, None] - A[None]; u = np.clip((q * ab).sum(2) / (ab * ab).sum(1), 0, 1); dd = np.linalg.norm(q - u[..., None] * ab, axis=2) - np.array([.12, .11, .06, .05, .045, .036, .075, .045, .036, .075]); bi = dd.argmin(1); drag = (np.einsum("nij,nj->ni", M[bi][:, :3, :3], X) + M[bi][:, :3, 3] - X) / block
        skin(X, Lo, R, np.concatenate([BOXT if take else BOX, jaw_(J, jn)]), 24., D, N); near = D < .022; nd = THICK * 0 + D - THICK - (X * N).sum(1); pairs, m = close(X, delta + .0035, h, sA, sB, 900000)
        G[:] = [0, 0, -9.81]
        if t < T1: q = min(1, t / .12) * (1 - max(0, (t - .55) / .35)); G[hood, 1] -= 26 * q * np.clip(hv[hood] / .12, 0, 1); G[hood, 2] -= 4 * q
        s0 = cuff[0] + (cuff[1] - cuff[0]) * k; tar = []
        for s in "RL":
            a = J["arm" + s]["fore"]; r = .0355; tar.append(a[:3, 3] + a[:3, 1] * (cf.get(s, s0) - along[s])[:, None] + np.cos(ang[s])[:, None] * a[:3, 0] * r + np.sin(ang[s])[:, None] * a[:3, 2] * r)
        damp = 1 - dt * (3.0 if t < T1 + T2 else 4.0 if tf > LT[0] and play_ else 3.0 + 14.0 * (t - T1 - T2) / T3); ramp = min(1., .02 + t / .5)
        solve(X, V, X0, w, E, L, sof, H, C, al, pairs, m, near, nd, N, drag, G, dt, block, delta, mu, damp, pin, np.concatenate(tar), pk, 3e-5, 1.0)
        if not np.isfinite(X).all(): print("BROKEN at", t); break
        if log and b % (nb // 8) == 0:
            l = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) / L; print(f"  t {t:.2f} pairs {m} stretch {np.percentile(l, [1, 50, 99]).round(3)} deepest {D.min() * 1e3:.1f} mm, speed {np.linalg.norm(V, axis=1).mean():.3f}, z {X[:, 2].min():.2f}..{X[:, 2].max():.2f}  {time.time() - t0:.0f} s", flush=True)
    if take: return dict(tri=S["tri"].astype("i4"), uv=S["p2"][S["tri2"]].astype("f4"), panel=S["panel"][S["tri2"][:, 0]].astype("i2"), seam=S["seam"][S["tri2"]].astype("f4"), free=S["free"][S["tri2"]].astype("f4"), names=np.array(nm), h=h, wp=wp.astype("i2"), flip=flip)
    def put(X, tag): env.save(f"{env.CACHE}/cloth_{key}{tag}.npz", x=X.astype("f4"), tri=S["tri"].astype("i4"), uv=S["p2"][S["tri2"]].astype("f4"), panel=S["panel"][S["tri2"][:, 0]].astype("i2"), seam=S["seam"][S["tri2"]].astype("f4"), free=S["free"][S["tri2"]].astype("f4"), names=np.array(nm), h=h, wp=wp.astype("i2"), flip=flip)
    for q_, x_ in keep.items(): put(x_, f"_{q_:.2f}")
    if play and set(play) - set(keep): sys.exit(f"seconds not reached: {sorted(set(play) - set(keep))}")
    if play: put(keep[min(play)], tag)
    else: put(X, tag)
    print(f"{key} settled in {time.time() - t0:.0f} s", flush=True); return sorted(keep)


if __name__ == "__main__":
    for k in sys.argv[2:]: run(k, float(sys.argv[1])); from woman import finish; finish.make(k)
