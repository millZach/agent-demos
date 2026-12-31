"""knees.py: works out where every knee points at every second (moth/knees.npz): the smoothest way that keeps the leg out of body, head, lid, desk and the other legs"""
import sys, os; 
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "knees.npz"); DBG = os.environ.get("KNEE_DEBUG", "/tmp/moth_knees_debug.npz")
OLD = dict(__import__("numpy").load(OUT)) if os.path.exists(OUT) else None
PART = os.environ.get("KNEE_PART")                          # "fl,fr 11.0 13.9": only these legs in this stretch, everything else stays as it is in knees.npz
if os.path.exists(OUT) and __name__ == "__main__" and not PART: os.remove(OUT)
import time
from check import *
from palp import palp, FUR
T = np.arange(9.6, 17.21, 1 / 60) if not PART else np.arange(float(PART.split()[1]), float(PART.split()[2]) + 1e-6, 1 / 60); K = 48; PH = np.arange(K) / K * 2 * np.pi
KS = ["fl", "fr", "ml", "mr", "fr"] if not PART else PART.split()[0].split(",")
SIGHT = float(os.environ.get('KNEE_SIGHT', 14))
SOL = {} if not PART else {k: np.interp(T, OLD['t'], OLD[k]) for k in ('fl', 'fr', 'ml', 'mr')}; EE = {}
soft = lambda d, m: np.maximum(d + m, 0) ** 2
def lines(g):
    rf, rt, rr = an._radii(g["th"]); return [seg(g["fem"], rf, 14), seg(g["tib"], rt, 14), seg(g["tar"], rr, 16)]
def cost(a):
    k, i = a; t = float(T[i]); b = an.state(t); W = b["W"]; Mh, ch = an.head_at(t); E = np.zeros(K)
    other = [x for q in LEG if q != k and (q in SOL or q[0] == "h") for x in lines(an.leg_shape(q, t, None if q[0] == "h" else float(SOL[q][i])))]
    Bp, Br = np.vstack([o[0] for o in other]), np.concatenate([o[1] for o in other])
    g0 = an.leg_shape(k, t); u = unit(g0["foot"] - g0["hip"]); kd = unit((g0["knee"] - g0["hip"]) - u * ((g0["knee"] - g0["hip"]) @ u)); a_ = an.around(u, 0); pref = np.arctan2(kd @ np.cross(u, a_), kd @ a_)
    CAM = np.array(film.cam('moth', t)[0], float)
    PA = np.vstack([palp(t, s)[::3] for s in (-1, 1)])
    for j, ph in enumerate(PH):
        g = an.leg_shape(k, t, ph); L = lines(g); P = np.vstack([L[0][0][4:], L[1][0], L[2][0]]); R = np.concatenate([L[0][1][4:], L[1][1], L[2][1]]); Q = W.back(P)
        d = np.maximum(loft_depth(b["thorax"], Q), loft_depth(b["abd"], Q)); e = soft(d + R, .007).max() * 6 + soft(d + R, .006).mean() * 6
        H = (P - ch) @ np.linalg.inv(Mh).T / an.HS; h = np.maximum.reduce([(1 - np.linalg.norm((H - np.array([.044 * s, .019, -.004])) / np.array([.0455, .0565, .0605]), axis=1)) * .05 for s in (-1, 1)] + [(1 - np.linalg.norm(H / np.array([.060, .058, .058]), axis=1)) * .058]); e += soft(h + R, .020).max() * 4
        if k[0] == 'f':                                     # the two palps with their fur, seen from the leg: thigh, shin and foot stay outside
            e += soft(R[:, None] + FUR * an.HS - np.linalg.norm(P[:, None] - PA[None], axis=2), .004).max() * 10
        if k == 'fl':                                        # the film camera looks past the left palp: the leg goes in front of it or beside it, never behind it
            l = np.linalg.norm(P - CAM, axis=1); d_ = (P - CAM) / l[:, None]; A_ = PA[:20] - CAM; s_ = d_ @ A_.T; side = np.sqrt(np.maximum((A_ ** 2).sum(1)[None] - s_ ** 2, 0)); e += (soft((R * (s_.mean(1) / l))[:, None] + FUR * an.HS - side, .004) * (s_ < l[:, None] - .005)).max() * SIGHT
        M = mo.lid_frame(t); q = (P[:-14] - M[:3, 3]) @ M[:3, :3] - C; e += soft(boxdepth(np.stack([q @ U, q @ V, q @ N], 1), np.array([-.225, -.147, -.0105]), np.array([.225, .147, .0048])) + R[:-14], .014).max() * 16
        e += soft(boxdepth(P[:-12], np.array([-.66, -.345, .745]), np.array([.66, .39, .7995])) + R[:-12], .012).max() * 4 + soft(boxdepth(P[:-12], np.array([-.225, -.3498, .7990]), np.array([.225, -.0498, .8205])) + R[:-12], .010).max() * 12
        D = np.linalg.norm(P[:, None] - Bp[None], axis=2) - R[:, None] - Br[None]; e += soft(-D, .014).max() * 5
        T6 = unit(g['tar'][8] - g['tar'][3]); an_ = np.degrees(np.arccos(np.clip(g['a2'] @ T6, -1, 1))); e += (max(an_ - 48, 0) / 100) ** 2 * .02
        dp = (ph - pref + np.pi) % (2 * np.pi) - np.pi; E[j] = e * 1e4 + .08 * (1 - np.cos(dp))
    return E
def solve(E, w=4.0):
    d = (np.arange(K)[:, None] - np.arange(K)[None] + K // 2) % K - K // 2; J = w * (d * 2 * np.pi / K) ** 2 * 3; J[np.abs(d) > 3] = 1e6
    A = E[0].copy(); B = []
    for i in range(1, len(E)): c = A[None] + J; b = c.argmin(1); B.append(b); A = c[np.arange(K), b] + E[i]
    s = [int(A.argmin())]
    for b in B[::-1]: s.append(int(b[s[-1]]))
    s = s[::-1]; 
    # finer than the grid: parabola of the cost, then unwrapped
    return np.unwrap(PH[s])
v = lambda x: np.convolve(np.pad(x, 5, mode="edge"), np.hanning(13)[1:-1] / np.hanning(13).sum(), "valid")
if __name__ == "__main__":
    s0 = time.time(); setup("move", 11.0, False)
    for rnd in range(1):
        for k in KS:
            with __import__("multiprocessing").get_context("fork").Pool(15) as p: E = np.array(p.map(cost, [(k, i) for i in range(len(T))], 6))
            if PART:                                       # begins and ends in the pose that is there already
                o = np.interp(T, OLD['t'], OLD[k]); n_ = 5; a_ = np.zeros(len(T)); a_[:n_] = 1; a_[-n_:] = 1; E = E * (1 - a_)[:, None] + a_[:, None] * 400 * (1 - np.cos(PH[None] - o[:, None]))
            EE[k] = E; SOL[k] = v(v(solve(E * np.where(T > 15.90, .12, 1.)[:, None], float(os.environ.get('KNEE_STIFF', 4))))); i = np.array([np.argmin(np.abs((PH - x + np.pi) % (2 * np.pi) - np.pi)) for x in SOL[k]]); e = E[np.arange(len(T)), i]
            print(rnd, k, f"{time.time() - s0:.0f} s, cost worst {e.max():.2f} at {T[e.argmax()]:.2f}, best possible there {E[e.argmax()].min():.2f}", flush=True)
    np.savez(DBG, **EE)
    if PART:
        e = lambda x: np.clip(x, 0, 1) ** 3 * (np.clip(x, 0, 1) * (6 * np.clip(x, 0, 1) - 15) + 10); t = OLD["t"]; w = e((t - T[0]) / .06) * e((T[-1] - t) / .06)
        for k in KS: OLD[k] = OLD[k] + np.angle(np.exp(1j * (np.interp(t, T, SOL[k]) - OLD[k]))) * w
        np.savez(OUT, **OLD)
    else: np.savez(OUT, t=T, **SOL)
