"""right hand in a thick knitted mitten that pinches a thin hook. local axes: x from the wrist along the hand, y to the thumb side, z back of the hand; seen from the little finger's side the pinch closes at the lower right"""
from sdf import *; import numpy as np
OFF = .022                                                                # the ribbed wrist shows this much outside the fur
PINCH = np.array([.1480 + OFF, .001, -.0470])
def rot(p, a): c, s = np.cos(a), np.sin(a); return np.array([p[0] * c + p[1] * s, -p[0] * s + p[1] * c])
K = np.array([.084, .010]); A1, A2 = np.radians(26), np.radians(47); J1 = K + .046 * np.array([np.cos(A1), -np.sin(A1)]); J2 = J1 + .042 * np.array([np.cos(A2), -np.sin(A2)])
PAD = np.array([(-.060 - OFF, -.004), (0, 0), (.045, .010), K, J1, J2]) + (OFF, 0)      # middle line of palm and fingers, side view
THUMB = np.array([(.008, .022, -.010), (.046, .022, -.045), (.092, .011, -.0570), (.1330, .001, -.0535)]) + (OFF, 0, 0)
W1, W2 = .0050, .0042; NP, NT = 52, 25                                    # stitch width and height, columns round hand and thumb
def line_param(P, C):
    """nearest place on a broken line: length along it, index, vector from it"""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; best = np.full(len(P), 1e9); s = np.zeros(len(P)); T = np.zeros_like(P); O = np.zeros_like(P)
    for i in range(len(C) - 1):
        d = C[i + 1] - C[i]; l = np.linalg.norm(d); d = d / l; lo = -9 if i == 0 else 0; hi = 9 if i == len(C) - 2 else l; t = np.clip((P - C[i]) @ d, lo, hi); q = P - C[i] - t[:, None] * d; e = np.linalg.norm(q, axis=1); m = e < best; best[m] = e[m]; s[m] = L[i] + t[m]; T[m] = d; O[m] = q[m]
    return s, T, O, best
def smooth_line(C, n=60): return spline(C, n)
def build():
    v = Vol((-.075, -.085, -.115), (.205, .085, .075), .0018); pad = smooth_line(PAD, 40); t = np.linspace(0, 1, 40); hw = np.interp(t, [0, .28, .42, .60, .80, .93, 1], [.012, .012, .021, .0265, .0245, .0170, .008]); th = np.interp(t, [0, .28, .42, .60, .80, .93, 1], [.0350, .0345, .0300, .0275, .0245, .0195, .0125])
    for j in (-1, -.34, .34, 1):
        P = np.stack([pad[:, 0], j * hw - .004 * np.interp(t, [0, .4, 1], [0, 1, 0]), pad[:, 1] - .0025 * abs(j)], 1); v.chain(P, th * (1 - .05 * abs(j)), .016)
    body = v.f.copy(); q = Vol(v.lo, v.lo + v.v * (v.n - 1), v.v); q.f = np.full(v.n, q.big, np.float32); tl = spline(THUMB, 26); q.chain(tl, np.interp(np.linspace(0, 1, 26), [0, .3, .7, .92, 1], [.0250, .0235, .0215, .0180, .0130]), .004); k = .009; h = np.clip(k - np.abs(body - q.f), 0, None) / k; X = (v.lo[0] + v.v * np.arange(v.n[0]))[:, None, None]
    web = np.clip(1 - (X - .055 - OFF) / .03, 0, 1); v.f = (np.minimum(body, q.f) - h * h * k * .25 * (.15 + 1.6 * web)).astype(np.float32); P, F = v.mesh(); return P, F
def uv(P):
    """stitch coordinates in stitches: (rows, columns) for hand and thumb, and which one a point belongs to"""
    pad = smooth_line(PAD, 40); s, T, O, d1 = line_param(P[:, [0, 2]], pad); w = np.maximum(np.abs(np.interp(s, [0, .06, .10, .14, .18, .21], [.045, .046, .052, .050, .038, .02])), .012); N_ = np.stack([-T[:, 1], T[:, 0]], 1); z = (O * N_).sum(1); a = w; b = np.interp(s, [0, .06, .14, .2], [.034, .032, .026, .014]); ph = np.arctan2(z / b, -P[:, 1] / a)
    g = np.linspace(-np.pi, np.pi, 721); el = np.r_[0, np.cumsum(np.hypot(.050 * np.sin(g[1:]), .028 * np.cos(g[1:])))]; el /= el[-1]; ph = (ph + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi; c1 = np.interp((ph - np.pi / 2 + np.pi) % (2 * np.pi) - np.pi, g, el); c1 = (c1 - np.interp(-np.pi / 2, g, el)) % 1.0
    tl = spline(THUMB, 26); s2, T2, O2, d2 = line_param(P, tl); u = np.cross(T2, [0, 1.0, 0]); u /= np.linalg.norm(u, axis=1)[:, None]; r = np.cross(T2, u); c2 = (np.arctan2((O2 * r).sum(1), (O2 * u).sum(1)) / (2 * np.pi)) % 1.0
    hy = np.maximum(np.abs(P[:, 1]) - w * .52, 0); inside = np.hypot(d1, hy) - np.interp(s, [0, .06, .14, .2], [.034, .031, .025, .014]); return np.stack([s / W2, c1 * NP], 1), np.stack([s2 / W2, c2 * NT], 1), (d2 - .020) < inside
def stitch(r, c, rib):
    fu = np.abs(c % 1 - .5); q = (r + fu * 1.45) % 1; h = (np.sin(q * np.pi) * np.sin(np.clip(fu * 2, 0, 1) * np.pi)).clip(1e-4) ** .55; hr = (.5 + .5 * np.cos(c * np.pi)) ** .8 * (.75 + .25 * np.sin(r * 2 * np.pi)); return h * (1 - rib) + 1.5 * hr * rib
def rib_of(s): return 1 - ss(.082, .090, s)                               # along the middle line, metres
