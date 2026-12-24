"""The movement inside the proton and in the pack. Pure numpy, no Blender: 2 s. Everything else reads it through Sim.at(t).

Three beads on three strands that meet in a knot at the origin. A strand pulls with the SAME force however long it is (that is how quarks are really tied), and lets go when it is short.
Bead 0 is thrown out at 6.3 s: its strand (S0a + S0b, one string of two halves) thins, snaps, a new bead grows on each loose end (3 stays with the knot, 4 goes with bead 0).
The pair 0 + 4 leaves through the skin (6.9), crosses the gap and is swallowed by ball 1 (7.5), which then is drawn into the pack.

    python core/sim.py            draws look/core/sim.jpg, a quick look at the movement"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import path
from events import WHEN
SNAP, LEAVE, SWALLOW, LENS = WHEN["strand_snaps"], WHEN["pair_leaves"], WHEN["pair_swallowed"], WHEN["skin_over_lens"]
M = 13                                                     # nodes in a half strand / strand
T0, T1, HZ, SUB = 2.6, 11.6, 240, 3
sm = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def screen(t):
    """right, up, away from the camera, as directions in the world at time t"""
    y, p = np.radians(path.drift(t)); r = math.radians(path.roll(t)); Z = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]]); X = np.array([[1, 0, 0], [0, math.cos(-p), -math.sin(-p)], [0, math.sin(-p), math.cos(-p)]]); Q = Z @ X
    return Q @ np.array([math.cos(r), 0, math.sin(r)]), Q @ np.array([-math.sin(r), 0, math.cos(r)]), Q @ np.array([0, 1., 0])
def eye(t): return -screen(t)[2] * path.distance("core", t)

def curve(k):
    """smooth curve through (t, value) pairs, no overshoot"""
    x, y = np.array(k, float).T; h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); s = d[:-1] * d[1:] > 0; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    m[1:-1][s] = ((w1 + w2)[s] / (w1[s] / d[:-1][s] + w2[s] / d[1:][s])); m[0], m[-1] = d[0], d[-1]
    def f(t):
        t = np.clip(t, x[0], x[-1]); i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(h) - 1); u = (t - x[i]) / h[i]
        return (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * h[i] * m[i] + (-2 * u ** 3 + 3 * u ** 2) * y[i + 1] + (u ** 3 - u ** 2) * h[i] * m[i + 1]
    return f

# ---------------------------------------------------------------- where the pair goes
_r, _u, _a = screen(7.0); OUT = nrm(_r * .95 + _u * .16 + _a * .22)               # to the right in the picture, a little up, a little away
N1_FAR = 2.92                                                                      # ball 1 waits there
_com = curve([(5.8, .30), (6.1, .55), (6.3, .775), (6.45, .90), (6.6, .985), (6.75, 1.10), (6.9, 1.33), (7.05, 1.52), (7.2, 1.66), (7.32, 1.86), (7.42, 2.13), (7.52, 2.42), (7.7, 2.70), (8.0, 2.82), (8.4, 2.86)])
_rel = curve([(5.8, .36), (6.1, .40), (6.3, .45), (6.36, .43), (6.48, .30), (6.6, .235), (6.75, .27), (6.9, .25), (7.2, .235), (7.6, .22), (8.4, .2)])

class Noise:
    """smooth random pushes: a sum of slow waves, the same every time"""
    def __init__(s, seed, n, f0, f1, k=7): r = np.random.default_rng(seed); s.f = r.uniform(f0, f1, (n, k)) * 2 * np.pi; s.p = r.uniform(0, 6.283, (n, k)); s.a = r.uniform(.5, 1, (n, k)); s.a /= np.sqrt((s.a ** 2).sum(1, keepdims=True) / 2)
    def __call__(s, t): return (s.a * np.sin(s.f * t + s.p)).sum(1)

N, PRESS = 16, .76                                                               # so many bubbles; how near two of them come when the cluster is pressed together (1 = they only touch). Below about .8 there are no gaps left and the walls meet in lines, as in real foam
def pack(seed=76, n=N):
    """the cluster of bubbles, no two of the same size. 0 = ours at the origin, in front, nothing between it and the lens. 1 = the one that swallows the pair, right in the picture. Returns resting places and radii"""
    rng = np.random.default_rng(seed); R = np.r_[1., .98, rng.permutation(np.linspace(.86, 1.20, n - 2)) + rng.uniform(-.010, .010, n - 2)]; r, u, a = screen(8.2); P = np.zeros((n, 3)); P[1] = nrm(r * .90 + u * rng.uniform(-.1, .25) + a * .42) * (1.98 * PRESS)
    P[2:] = rng.standard_normal((n - 2, 3)) * 1.5 + a * 1.9; C = a * 1.55 + r * rng.uniform(-.2, .2) + u * rng.uniform(-.2, .2); keep = P[1].copy()
    for k in range(2500):
        D = P[:, None] - P[None]; L = np.linalg.norm(D, axis=2) + np.eye(n) * 99; ov = np.clip((R[:, None] + R[None]) * PRESS - L, 0, None); F = (ov[:, :, None] * D / L[:, :, None]).sum(1) * .35 + (C - P) * .012 * (1 - .8 * k / 2500)
        z = P @ a; lat = np.linalg.norm(P - z[:, None] * a, axis=1); F += (np.clip(.62 * R - z, 0, None) * (lat < 2.6))[:, None] * a * .3; F[0] = 0; F[1] = (keep - P[1]) * .2; P += F
    return P, R
REST, RAD = pack()

PHASE = 5.52                                                                       # where the whirl starts, chosen so that bead 0 is flung out to the right by itself just before 6.3 s
class Sim:
    def __init__(s, ph=PHASE, upto=T1):
        n = int(round((upto - T0) * HZ)) + 1; s.upto = upto; s.t = T0 + np.arange(n) / HZ; dt = 1 / HZ / SUB
        s.bead = np.zeros((n, 5, 3)); s.knot = np.zeros((n, 3)); s.string = np.zeros((n, 4, M, 3)); s.ball = np.zeros((n, N, 3)); s.mode = np.zeros((n, N, 9))
        rng = np.random.default_rng(3); s.axes = nrm(np.r_[rng.standard_normal((12, 9, 3)), np.random.default_rng(5).standard_normal((N - 12, 9, 3))]); s.axes[0, 0] = -screen(LENS)[2]; s.axes[0, 1] = OUT; s.axes[1, 0] = OUT                      # axes of the trembling, 0 to 3: long waves, 4 to 6: three-fold, 7, 8: four-fold
        W = np.array([17, 19, 21, 18, 33, 36, 31, 50, 54.]); Z = np.array([.10, .12, .16, .16, .13, .13, .13, .12, .12]); amp = np.array([.018, .018, .020, .020, .012, .012, .012, .006, .006])
        # ---- beads
        e1, e2, n0 = screen(5.)[0], screen(5.)[1], screen(5.)[2]; B = np.array([(e1 * math.cos(ph + 2.094 * k) + e2 * math.sin(ph + 2.094 * k)) * .5 for k in range(3)] + [np.zeros(3)] * 2); V = np.zeros((5, 3)); V[:3] = [np.cross(n0, b) * 2.4 for b in B[:3]]
        X = np.zeros((4, M, 3)); U = np.zeros_like(X); u = np.linspace(0, 1, M)[:, None]; X[0], X[3], X[1], X[2] = B[0] * u * .5, B[0] * (.5 + u * .5), B[1] * u, B[2] * u; J = np.zeros(3); VJ = np.zeros(3)
        push, tilt, sweep = Noise(21, 15, .6, 3.2), Noise(22, 2, .10, .35), Noise(23, 1, .25, .8); shake = Noise(24, 36, .5, 2.4); drum = Noise(25, 108, 1.5, 9.); more = Noise(26, 3 * (N - 12), .5, 2.4)
        P = REST.copy(); P[1] = OUT * N1_FAR; VP = np.zeros((N, 3)); A = np.zeros((N, 9)); VA = np.zeros((N, 9)); snapped = False; hit = {}
        for i in range(n):
            t = s.t[i]
            s.bead[i], s.knot[i], s.string[i], s.ball[i], s.mode[i] = B, J, X, P, A
            for q in range(SUB):
                t = s.t[i] + q * dt; tw = tilt(t); ti = .16 + .26 * sm(t, 5.2, 6.); nn = nrm(n0 + ti * tw[0] * e1 + ti * tw[1] * e2); f = np.zeros((5, 3)); live = [0, 1, 2] if t < SNAP else [1, 2, 3]; g = sm(t, 5.82, 6.12); tame = sm(t, 7.2, 7.6); noise = push(t).reshape(5, 3)                      # tame: while the skin turns murky the beads stay closer to the middle, or they bulge out of it like hot drops
                for k in live:
                    d = B[k] - J; L = np.linalg.norm(d) + 1e-9; h = d / L; pull = 11. * sm(L, .22, .46) - 230 * max(0, (.42 if t < 5.7 else .36) - L); f[k] -= h * pull
                    r = np.linalg.norm(B[k]) + 1e-9; f[k] -= B[k] / r * (140 + 200 * tame) * max(0, r - .66 + .20 * tame); f[k] -= nn * (60 * (B[k] @ nn) + 9 * (V[k] @ nn))
                    tau = nrm(np.cross(nn, B[k])); f[k] += tau * 7. * ((2.35 + .55 * sweep(t)[0]) * (.50 + .50 * sm(t, 4.1, 5.0)) - V[k] @ tau); f[k] += (noise[k] - nn * (noise[k] @ nn) * .4) * 7.5 * (.55 + .45 * sm(t, 4.1, 5.0)); f[k] -= V[k] * .5
                    for j in live:
                        if j != k: dd = B[k] - B[j]; l = np.linalg.norm(dd) + 1e-9; f[k] += dd / l * 230 * max(0, .66 - l)
                if g > 0:                                                         # bead 0 is thrown out, later the pair is led
                    c, dc = _com(t), (_com(t + .004) - _com(t - .004)) / .008; w, dw = _rel(t), (_rel(t + .004) - _rel(t - .004)) / .008; swing = 1.25 * sm(t, 6.45, 7.35); side = nrm(np.cross(OUT, n0)); ax = OUT * math.cos(swing) + side * math.sin(swing); inn = sm(t, SWALLOW - .02, SWALLOW + .22); G = (OUT * c + side * .05 * math.sin(9 * (t - 6.3)) * sm(t, 6.3, 6.6)) * (1 - inn) + inn * (P[1] - OUT * .16 * math.exp(-(t - SWALLOW) * 3))
                    k0 = 30.; f[0] = f[0] * (1 - g) + g * (k0 ** 2 * (G + ax * w / 2 - B[0]) + 2 * k0 * (OUT * dc + ax * dw / 2 - V[0])) * (.12 + .88 * sm(t, 5.95, 6.3))
                    if snapped: f[4] = k0 ** 2 * (G - ax * w / 2 - B[4]) + 2 * k0 * (OUT * dc - ax * dw / 2 - V[4])
                if t >= SNAP and not snapped: snapped = True; B[3] = X[0, -1]; B[4] = X[3, 0]; V[3] = -OUT * 2.6 + U[0, -1] * .5; V[4] = OUT * 1.6 + U[3, 0] * .5
                V += f * dt; V[:] = np.clip(V, -9, 9); B += V * dt
                net = sum(nrm(B[k] - J) for k in live) / 3; VJ += (net * 1.6 - 260 * J * (1 if t < 5.6 else .6) - 22 * VJ) * dt; J = J + VJ * dt
                # ---- strands: strings with weight, so they lag behind and swing
                def ends(k): return {0: (J, B[3] if snapped else None), 1: (J, B[1]), 2: (J, B[2]), 3: (B[4] if snapped else None, B[0])}[k]
                Ac = np.zeros_like(X); K_, E_, D_ = 2400., 26., 3.
                Ac[:, 1:-1] = K_ * (X[:, :-2] - 2 * X[:, 1:-1] + X[:, 2:]) + E_ * (U[:, :-2] - 2 * U[:, 1:-1] + U[:, 2:]) - D_ * U[:, 1:-1]
                if not snapped: a_ = K_ * (X[0, -2] - 2 * X[0, -1] + X[3, 1]) + E_ * (U[0, -2] - 2 * U[0, -1] + U[3, 1]) - D_ * U[0, -1]; Ac[0, -1] = Ac[3, 0] = a_
                U += Ac * dt; X += U * dt
                for k in range(4):
                    a_, b_ = ends(k)
                    if a_ is not None: X[k, 0] = a_; U[k, 0] = 0
                    if b_ is not None: X[k, -1] = b_; U[k, -1] = 0
                if not snapped: B[3] = B[4] = X[0, -1]; V[3] = V[4] = U[0, -1]
                # ---- the pack jostles
                D = P[:, None] - P[None]; L = np.linalg.norm(D, axis=2) + np.eye(N) * 99; ov = np.clip((RAD[:, None] + RAD[None]) * (1.075 + (PRESS - 1.075) * sm(t, 7.0, 8.15)) - L, 0, None); F = (ov[:, :, None] * D / L[:, :, None]).sum(1) * 700          # loose at first, then they press against each other and share flat walls
                come = sm(t, 7.42, 7.75); F += np.r_[shake(t).reshape(12, 3), more(t).reshape(-1, 3)] * (1.1 + 1.5 * sm(t, 5.8, 6.8)); bk = screen(t)[2]; F[2:] += (REST[2:] - P[2:]) * 26; F[1:] += np.clip(.60 * RAD[1:] - P[1:] @ bk, 0, None)[:, None] * bk * 160; F[1] += (OUT * N1_FAR - P[1]) * 60 * (1 - come) + (REST[1] - P[1]) * 34 * come - VP[1] * 4 * come; F -= VP * (13 - 6 * sm(t, 5.8, 6.8)); F[0] = 0
                for w0, nm, who, v in ((SWALLOW - .04, "hit", 1, OUT * .9),):
                    if t >= w0 and nm not in hit: hit[nm] = 1; VP[who] += v
                VP += F * dt; P = P + VP * dt; P[0] = 0
                # ---- the skins tremble
                Fa = np.r_[drum(t).reshape(12, 9), np.zeros((N - 12, 9))] * amp * W ** 2 * .42; Fa[1:] *= .55; VA += (Fa - 2 * Z * W * VA - W ** 2 * A) * dt; A = A + VA * dt
                for w0, nm, who, k, v in ((LENS + .06, "lens", 0, 0, -1.5), (LENS + .06, "lens2", 0, 4, -.7), (SNAP, "snap", 0, 1, -1.), (LEAVE, "leave", 0, 1, -1.9), (LEAVE, "leave3", 0, 5, .5), (SWALLOW - .06, "swallow", 1, 0, 2.7), (SWALLOW - .06, "swallow3", 1, 4, 1.0), (SWALLOW - .02, "swallow4", 1, 5, -.9)):
                    if t >= w0 and nm not in hit: hit[nm] = 1; VA[who, k] += v
        # ---- how thick everything is
        t = s.t; s.brad = np.zeros((n, 5)); shrink = sm(t, SNAP - .1, SNAP + .35); s.brad[:, 0] = .245 - .06 * shrink; s.brad[:, 1] = .235; s.brad[:, 2] = .225
        g = np.clip((t - SNAP) / .55, 0, 1); grow = 1 - (1 - g) ** 2.6; s.brad[:, 3] = .010 + .205 * grow; s.brad[:, 4] = .010 + .165 * grow
        s.srad = np.zeros((n, 4, M)); u = np.linspace(0, 1, M); seg = np.linalg.norm(np.diff(s.string, axis=2), axis=3).sum(2); full = seg[:, 0] + seg[:, 3]; L = np.c_[np.where(t < SNAP, full, seg[:, 0]), seg[:, 1], seg[:, 2], np.where(t < SNAP, full, seg[:, 3])]
        k = np.ones(25) / 25; L = np.apply_along_axis(lambda x: np.convolve(np.pad(x, 12, "edge"), k, "valid"), 0, L); base = .064 * (np.clip(.50 / L, .3, 1.8)) ** .8; s.len = L
        lump = Noise(31, 8, .3, 1.1, 5); wob = lambda k, x: .16 * np.sin(2 * np.pi * (1.25 * x - 1.6 * t[:, None] + .37 * k)) * np.sin(2 * np.pi * (.6 * x + .43 * t[:, None] + .21 * k)) * 1.3
        neck = np.clip((t - (SNAP - .42)) / .42, 0, 1) ** 1.6
        for k in range(4):
            x = u[None] * .5 if k == 0 else .5 + u[None] * .5 if k == 3 else u[None]; x = np.where((t < SNAP)[:, None], x, u[None]) if k in (0, 3) else x
            p = 1 + .80 * np.exp(-(x / .19) ** 2) + .80 * np.exp(-((1 - x) / .19) ** 2); s.srad[:, k] = base[:, k, None] * p * (1 + wob(k, x) * np.sin(np.pi * x) ** 2)
            if k in (0, 3): s.srad[:, k] *= np.where((t < SNAP)[:, None], 1 - .86 * neck[:, None] * np.exp(-((x - .5) / .20) ** 2), 1.)
        for k in (0, 3):                                                          # after the snap the thin end fills up again
            j = np.searchsorted(t, SNAP) - 1; r0 = s.srad[j, k]; w = sm(t, SNAP, SNAP + .22)[:, None]; s.srad[:, k] = np.where((t < SNAP)[:, None], s.srad[:, k], r0 * (1 - w) + s.srad[:, k] * w)
    def at(s, t):
        """everything at time t, smooth between the stored moments"""
        x = (np.clip(t, T0, s.upto - 1e-6) - T0) * HZ; i = int(x); u = x - i; f = lambda a: a[i] * (1 - u) + a[min(i + 1, len(a) - 1)] * u
        return {k: f(getattr(s, k)) for k in ("bead", "knot", "string", "ball", "mode", "brad", "srad")}

if __name__ == "__main__":
    import time, cv2; t_ = time.time(); S = Sim(); print(f"{time.time() - t_:.1f} s"); ims = []; W, H = 400, 225
    for t in np.arange(4., 8.6, 1 / 15):
        q = S.at(t); r, u, a = screen(t); E = eye(t); f = path.lens(t) / 36 * W; im = np.zeros((H, W, 3), np.uint8)
        def pt(p): d = p - E; z = d @ a; return z, (int(W / 2 + f * (d @ r) / max(z, 1e-3)), int(H / 2 - f * (d @ u) / max(z, 1e-3)))
        todo = [(*pt(q["ball"][i]), RAD[i], (40, 40, 110) if i else (120, 120, 160), 1) for i in range(12)] + [(*pt(q["bead"][k]), q["brad"][k], [(60, 180, 255), (60, 120, 255), (60, 220, 255), (120, 255, 120), (255, 160, 120)][k], -1) for k in range(5)] + [(*pt(p), rr, (90, 150, 220), -1) for k in range(4) for p, rr in zip(q["string"][k], q["srad"][k])]
        for z, p, rr, c, th in sorted(todo, key=lambda x: -x[0]):
            if z > .02 and abs(p[0]) < 5000 and abs(p[1]) < 5000: cv2.circle(im, p, max(1, min(int(f * rr / z), 4000)), c, th, cv2.LINE_AA)
        cv2.putText(im, f"{t:.2f}", (4, 14), 0, .45, (255, 255, 255), 1); ims.append(im)
    c = 8; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); o = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "look", "core"); os.makedirs(o, exist_ok=True); cv2.imwrite(o + "/sim.jpg", np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)]), [1, 88])
    print("closest two beads", min(np.linalg.norm(S.bead[:, a] - S.bead[:, b], axis=1)[(S.t > 4) & (S.t < 6)].min() for a, b in ((0, 1), (1, 2), (0, 2))), "farthest", np.linalg.norm(S.bead[:, :3], axis=2)[(S.t > 4) & (S.t < 6)].max(), "knot", np.linalg.norm(S.knot, axis=1)[(S.t > 4) & (S.t < 11)].max())
    print("jump at the snap", np.abs(np.diff(S.bead, axis=0)).max((1, 2))[np.searchsorted(S.t, SNAP) - 3:np.searchsorted(S.t, SNAP) + 3]); print(np.round(REST, 2))
