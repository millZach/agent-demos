"""Neck and collar of the movement.  Inside the opening of the hoodie the skin may not come higher than a slope that runs from the neck down to just under the seam, and not further out than the standing
collar: two smooth rules in the space of the collar, no pushing along the cloth, so nothing can fold.  What lies deeper (3 cm in front, 9 at the back) or outside the seam is left out.
  ./W -p -m 2 -t 2 src/woman/collar.py 0/3 (1/3, 2/3), then  ./W -p -m 1 -t 1 src/woman/collar.py join 3   -> cache/woman/take/tuck_head_*.npy, mask_head_*.npy"""
import os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter
from woman import take, pose
from woman.takemask import ring, fr, D
NB, NG, G0, DG = 72, 14, -.012, .005; NAMES = ("head_click",)          # the net of the yawn has no neck of its own any more (neck2.py)


def shell(H, n):
    """points of the cloth that lie round the body: everything but the part of the hood that is folded back"""
    nm = [str(a) for a in H["names"]]; F = H["f"]; v = np.full(n, 9.); c = H["c"]; np.minimum.at(v, F.ravel(), np.where(np.isin(np.repeat(c[:, 0, 5].astype(int), 3), [nm.index("OR"), nm.index("OL")]), c[:, :, 1].ravel(), 0)); return v < .032


def fill(a):
    i = np.arange(len(a)); ok = np.isfinite(a); return np.interp(i, i[ok], a[ok], period=len(a)) if ok.any() else np.full(len(a), np.inf)
def per(th, val, how): o = np.full(NB, np.nan); [o.__setitem__(k, how(val[th == k])) for k in np.unique(th)]; return o
def smooth(a, s=1.5): return gaussian_filter1d(a, s, mode="wrap")
def soft(x, lim, w):
    """smaller of the two, round over the width w"""
    d = (x - lim) / w; return np.where(d < -1, x, np.where(d > 1, lim, x - w * (d + 1) ** 2 / 4))


class Collar:
    def __init__(s, J, X, R, sel):
        x = X[R]; c = x.mean(0); w, V = np.linalg.eigh(np.cov((x - c).T)); s.n = V[:, 0] * np.sign(V[:, 0] @ (J["C1"] - J["C7"])); nk = J["C1"] - J["C7"]; s.d = nk / (nk @ s.n); s.a = c
        s.e1 = np.array(J["Rn"])[:, 0]; s.e1 = s.e1 - s.n * (s.e1 @ s.n); s.e1 /= np.linalg.norm(s.e1); s.e2 = np.cross(s.n, s.e1); g, th, r = s.to(x); s.hi, s.ro = smooth(fill(per(s.bin(th), g, np.mean))), smooth(fill(per(s.bin(th), r, np.mean)))
        q = X[sel]; q = q[np.linalg.norm(q - s.a, axis=1) < .20]; g, th, r = s.to(q); b = s.bin(th); g = g - s.hi[b]; k = np.floor((g - G0) / DG).astype(int); ok = (k >= 0) & (k < NG) & (r < .15) & (r > .025); T = np.full((NG, NB), np.inf); np.minimum.at(T, (k[ok], b[ok]), r[ok]); T = minimum_filter(T, (1, 3), mode=("nearest", "wrap")); s.rc = np.minimum(T, .16); s.rc = gaussian_filter1d(gaussian_filter1d(s.rc, 1., axis=1, mode="wrap"), .8, axis=0, mode="nearest")
    def bin(s, th): return ((th / 2 / np.pi + .5) * NB).astype(int) % NB
    def to(s, p): q = p - s.a; g = q @ s.n; q = q - g[:, None] * s.d; return g, np.arctan2(q @ s.e2, q @ s.e1), np.linalg.norm(q, axis=1)
    def back(s, g, th, r): return s.a + g[:, None] * s.d + (np.cos(th) * r)[:, None] * s.e1 + (np.sin(th) * r)[:, None] * s.e2
    def at(s, a, th): u = (th / 2 / np.pi + .5) * NB - .5; i = np.floor(u).astype(int); f = u - i; return a[i % NB] * (1 - f) + a[(i + 1) % NB] * f
    def at2(s, a, g, th):
        v = np.clip((g - G0) / DG - .5, 0, NG - 1.001); j = v.astype(int); f = v - j; u = (th / 2 / np.pi + .5) * NB - .5; i = np.floor(u).astype(int); h = u - i; q = lambda j_: a[j_, i % NB] * (1 - h) + a[j_, (i + 1) % NB] * h; return q(j) * (1 - f) + q(j + 1) * f
    def nape(s, h, th, r):
        """the back of a bent neck runs straight from the hairline down into the collar: what swells out between the two goes in"""
        b = s.bin(th); m = (h > .080) & (h < .098) & (r < .11); top = s.at(smooth(np.clip(fill(per(b[m], r[m], np.median)) if m.any() else np.full(NB, .070), .055, .085), 3), th); low = np.minimum(.80 * top, s.at(s.ro, th) - .012); line = low + (top - low) * np.clip((h - .010) / .080, 0, 1) + .002
        return r + (soft(r, line, .005) - r) * ss(.30, .75, -np.sin(th)) * ss(.100, .084, h) * ss(-.005, .020, h) * (r < .13)
    def under(s, P, fl=1.):
        """points of the skin -> where they may be; how high above the seam; inside it?"""
        g, th, r = s.to(P); hi, ro = s.at(s.hi, th), s.at(s.ro, th); h = g - hi; b = s.bin(th); r = s.nape(h, th, r); front = ss(.40, .72, np.sin(th)); m = (h > .030) & (h < .052) & (r < .10) & (front < .5); rn = smooth(np.clip(fill(per(b[m], r[m], np.median)) if m.any() else np.full(NB, .058), .040, .080), 3); rn = np.minimum(s.at(rn, th) + .010, ro - .006)
        # sides and back: a slope from the neck (3.4 cm above the seam) down to just under the seam; in front the skin below the chin keeps its height
        u = (r - rn) / (ro - rn); lim = np.where(u < 0, .034 + 5 * (rn - r), np.where(u < 1, .034 - .040 * np.maximum(u, 0) ** .55, -.006 - .6 * (r - ro))); h2 = h + (soft(h, lim, .006) - h) * fl
        # never further out than the collar that stands round it, below the seam never further out than the seam
        k = ss(-.004, .010, h2); rl = (ro - .004) * (1 - k) + (s.at2(s.rc, np.clip(h2, G0, G0 + NG * DG), th) - .0035) * k; r2 = r + (np.maximum(soft(r, rl, .003), .028) - r) * np.clip((.052 - h2) / .014, 0, 1) * (r > rl - .003); return s.back(h2 + hi, th, r2), h2 + .06 * (1 - front), r < ro + .006 + .05 * front + .06 * ss(.35, .7, -np.sin(th))          # at the back one looks down between neck and collar: there the skin goes on to 9 cm, in front to 3


def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def main(part):
    t0 = time.time(); H = np.load(f"{D}/hoodie_take.npz"); Q = np.load(f"{D}/hoodie_take.npy", mmap_mode="r"); a, unit, mid = int(H["first"]), float(H["unit"]), H["mid"]; R = ring(H, Q.shape[1]); sel = np.flatnonzero(shell(H, Q.shape[1])); pa, pb = (int(v) for v in part.split("/")); lo, hi = len(Q) * pa // pb, len(Q) * (pa + 1) // pb
    for n in NAMES:
        s = np.load(f"{D}/skin_{n}.npz"); i = s["i"]; v, w, keep = s["v"][i].astype(float), s["w"][:, i], s["keep"][i].astype(float); out = np.zeros((hi - lo, len(i), 3), "i2"); best = np.full(len(i), -9., "f4"); far = 0; u, dist, behind = where(n, v); fl = ss(.42, .16, u) * ss(.050, .030, behind); fl = fl if n != "head_up" else np.maximum(fl, ss(.95, .70, u) * ss(.048, .058, dist) * ss(.030, .012, behind))
        for k in range(lo, hi):
            J = take.at((a + k) / 60); C = Collar(J, Q[k].astype(float) * unit + mid, R, sel); M = [m @ z for m, z in zip((fr(J["Rh"], J["head"]), fr(J["Rn"], J["C7"]), fr(J["Rc"], J["T12"])), s["inv"])]; P = sum(w[b][:, None] * (v @ M[b][:3, :3].T + M[b][:3, 3]) for b in range(3)); P2, h, ins = C.under(P, fl); d = (P2 - P) * keep[:, None]; far = max(far, float(np.linalg.norm(d, axis=1)[(h > -.03) & ins].max())); out[k - lo] = np.round(d / 2e-6).clip(-32767, 32767); best = np.maximum(best, np.where(ins, h, -9.))
        np.save(f"{D}/p_{os.getpid()}.npy", out); os.replace(f"{D}/p_{os.getpid()}.npy", f"{D}/tuckpart_{n}_{pa}.npy"); np.save(f"{D}/p_{os.getpid()}.npy", best); os.replace(f"{D}/p_{os.getpid()}.npy", f"{D}/maskpart_{n}_{pa}.npy"); print(f"{n}: moved at most {far * 1e3:.0f} mm, {time.time() - t0:.0f} s")


def where(n, v):
    """in the pose the net was built in: how far up the neck a point lies (0 the seventh vertebra, 1 the first), how far it is from the middle of the neck"""
    J = pose.at(n[5:]); A, B = J["C7"] + J["Rc"] @ [0, .026, 0], J["C1"] + J["Rh"] @ [0, .018, 0]; d = B - A; u = (v - A) @ d / (d @ d); return u, np.linalg.norm(v - A - np.clip(u, -.6, 1.3)[:, None] * d, axis=1), (v - A) @ J["Rc"] @ [0, -1, 0]


def shoulder(n, s):
    """in the net of the yawn both shoulders are up beside the chin: nobody ever sees them, they go"""
    if n != "head_up": return np.zeros(0, int)
    r = np.load(f"{env.CACHE}/head_up.npz")["rest"][np.load(f"{D}/low_head_up_0.220.npz")["i"]].astype(float); u, far, behind = where(n, s["v"].astype(float)); return np.flatnonzero(((np.abs(r[:, 0]) > np.interp(r[:, 2], [-112, -76], [48., 69.]) + 14) & (r[:, 2] < -62)) | ((far > np.where(behind > .022, .105, .080)) & (u < .75) & (s["w"][0] < .5)))


def join(k_):
    for n in NAMES:
        q = np.concatenate([np.load(f"{D}/tuckpart_{n}_{k}.npy") for k in range(k_)]); np.save(f"{D}/p_{os.getpid()}.npy", q); os.replace(f"{D}/p_{os.getpid()}.npy", f"{D}/tuck_{n}.npy"); s = np.load(f"{D}/skin_{n}.npz"); m = np.full(len(s["v"]), 9., "f4"); m[s["i"]] = np.max([np.load(f"{D}/maskpart_{n}_{k}.npy") for k in range(k_)], 0); m[s["w"][0] > .8] = 9.; m[shoulder(n, s)] = -9.; np.save(f"{D}/mask_{n}.npy", m); print(n, q.shape, "stay", int((m[s["i"]] > -.03).sum())); [os.remove(f"{D}/{x}part_{n}_{k}.npy") for k in range(k_) for x in ("tuck", "mask")]


if __name__ == "__main__": join(int(sys.argv[2])) if sys.argv[1] == "join" else main(sys.argv[1])
