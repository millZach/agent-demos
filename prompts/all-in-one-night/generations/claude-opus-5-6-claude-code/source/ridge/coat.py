"""the coat and the hat as real cloth: a little too much wool, held at collar, belt and cuffs, laid over the body by the cloth solver. One still result, saved in tmp/coat.npz and tmp/hat.npz
blender -b --factory-startup -P coat.py -- --what coat --grow .10"""
import sys; sys.path.insert(0, "/root/work/christmas/ridge"); from sdf import *; import numpy as np
SHR = np.array([.255, .165, .520]); ELR = np.array([.415, .130, .215]); WRR = np.array([.205, .470, .085]); BELT = .165
flip = lambda p: np.array(p) * (-1, 1, 1)
def body(vox, grow=0.0):
    """broad man sitting, a little slumped, both forearms on the lap"""
    v = Vol((-.60, -.42, -.24), (.60, .66, .74), vox); v.ell((0, 0, -.03), (.325, .30, .21)); v.ell((0, .055, .22), (.305, .285, .26), .10); v.ell((0, .100, .43), (.295, .225, .22), .10); v.cap((-.18, .150, .535), (.18, .150, .535), .108, None, .09); v.cap((0, .155, .60), (.15, .15, .57), .080, None, .07); v.cap((0, .155, .60), (-.15, .15, .57), .080, None, .07); v.cap((0, .16, .60), (0, .19, .74), .085, .080, .05)
    for m in (lambda p: np.array(p), flip): v.chain(spline([m(SHR), m(SHR * .5 + ELR * .5 + (.012, -.012, 0)), m(ELR), m(ELR * .45 + WRR * .55 + (.0, .0, .004)), m(WRR)], 24), np.interp(np.linspace(0, 1, 24), [0, .25, .5, .8, 1], [.100, .088, .080, .068, .060]), .045)
    return v
def arm_param(P):
    """distance along and round each arm, and how much a point belongs to an arm"""
    best = np.full(len(P), 9.0); s = np.zeros(len(P)); a = np.zeros(len(P)); side = np.zeros(len(P))
    for k, m in ((1, lambda p: np.array(p)), (-1, flip)):
        C = spline([m(SHR), m(SHR * .5 + ELR * .5 + (.012, -.012, 0)), m(ELR), m(ELR * .45 + WRR * .55), m(WRR)], 40); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; d = np.linalg.norm(P[:, None] - C[None], axis=2); i = d.argmin(1); e = d[np.arange(len(P)), i]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; q = P - C[i]; u = np.cross(T[i], [0, 1.0, 0]); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(T[i], u); g = e < best; best[g] = e[g]; s[g] = L[i][g]; a[g] = np.arctan2((q * w).sum(1), (q * u).sum(1))[g]; side[g] = k
    return s, a, best, side
def nrm(P, F):
    n = np.zeros_like(P); t = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, -1]] - P[F[:, 1]]) if F.shape[1] == 4 else np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(F.shape[1]): np.add.at(n, F[:, k], t)
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
def cut(P, F, keep): k = keep[F].all(1); F = F[k]; u, inv = np.unique(F, return_inverse=True); return P[u], inv.reshape(F.shape), u
if __name__ == "__main__":
    import bpy; A = dict(zip([x[2:] for x in sys.argv[sys.argv.index("--") + 1::2]], sys.argv[sys.argv.index("--") + 2::2])); bpy.ops.wm.read_factory_settings(use_empty=True); H = "/root/work/christmas/ridge/tmp/"
    if A["what"] == "coat":
        B = body(.012); q = body(float(A.get("vox", ".0088"))); P, F = q.mesh(); n = nrm(P, F); s, a, d, side = arm_param(P); off = .020 - .015 * np.exp(-((P[:, 2] - BELT) / .036) ** 4) * (d > .11); P = P + n * off[:, None]; wr = np.minimum(np.linalg.norm(P - WRR, axis=1), np.linalg.norm(P - flip(WRR), axis=1)); fore = (P[:, 1] > .435) & (np.abs(P[:, 0]) < .30) & (s > .50) & (d < .10)
        keep = (P[:, 2] < .665) & (P[:, 2] > -.13) & ~fore; Pc, Fc, u = cut(P, F, keep); s, a, d, side = s[u], a[u], d[u], side[u]; torso = d > .105
        pin = np.maximum((Pc[:, 2] > .635) * 1.0, np.where(torso, np.abs(Pc[:, 2] - BELT) < .027, 0) * 1.0); pin = np.maximum(pin, (s > s.max() - .035) & (d < .10)); print("cloth points", len(Pc), "pinned", int((pin > 0).sum()))
        gr = np.where(d < .105, float(A.get('garm', '.15')), float(A.get('gback', '.20'))) * (1 - .6 * np.exp(-((Pc[:, 2] - .61) / .05) ** 2)); np.savez(H + "coat_in.npz", P=Pc, F=Fc, pin=pin, f=B.f, lo=B.lo, v=B.v, grow=gr, s=s, a=a, d=d, side=side)
    elif A["what"] == "sack":
        # an empty sack: standing on the floor, sunk together, neck tied with a rope and leaning over. local axes of the sleigh, x to the right, z up
        N_ = 180; K = 140; u = np.linspace(0, 1, K); ax = spline([(0, 0, .02), (0, 0, .20), (.0, -.0, .42), (-.01, -.02, .58), (-.03, -.05, .70), (-.05, -.085, .79), (-.062, -.115, .855)], K); rad = lambda q: np.interp(q, [0, .03, .14, .40, .56, .68, .765, .80, .84, .92, 1], [.03, .19, .262, .270, .248, .175, .072, .046, .054, .078, .088]); R = rad(u); t = np.linspace(0, 2 * np.pi, N_, endpoint=False); T = np.gradient(ax, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; x = np.cross([0, 1.0, 0], T); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(T, x)
        st = np.interp(u, [0, .55, .74, .80, .86, 1], [0, .02, .14, .26, .30, .34])[:, None] * (np.cos(9 * t + 1.5 * np.sin(2 * t) + 1.1 * np.sin(3 * t + 1))[None] * .75 + .35 * np.cos(17 * t + 2 * np.sin(t) + 6 * u[:, None])) ; RR = R[:, None] * (1 + st); P = (ax[:, None] + RR[..., None] * (np.cos(t)[None, :, None] * x[:, None] + np.sin(t)[None, :, None] * y[:, None] * .90)).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(K - 1), np.arange(N_), indexing="ij"); F = np.stack([i * N_ + j, i * N_ + (j + 1) % N_, (i + 1) * N_ + (j + 1) % N_, (i + 1) * N_ + j], -1).reshape(-1, 4); row = np.repeat(np.arange(K), N_); B = Vol((-.42, -.42, -.08), (.42, .40, 1.10), .010); B.ell((0, 0, .17), (.235, .21, .18)); B.ell((.06, .03, .36), (.17, .155, .19), .08); B.ell((-.10, -.04, .40), (.13, .13, .15), .06); B.ell((.02, -.05, .50), (.12, .11, .12), .06); B.chain(ax[95:], np.interp(u[95:], [.68, .8, 1], [.05, .022, .012]), .03); f = B.f; Z = (B.lo[2] + B.v * np.arange(B.n[2]))[None, None, :]; B.f = np.minimum(f, Z + .0).astype(np.float32); up = u[row]
        np.savez(H + "sack_in.npz", P=P, F=F, pin=(((up > .785) & (up < .90)) | (row < 2)) * 1.0, f=B.f, lo=B.lo, v=B.v, grow=np.interp(up, [0, .1, .4, .74, .82, 1], [.03, .08, .12, .08, .0, .04]), row=row, N=N_)
    else:
        # the hat: tail falls to the left and back; a slimmer hat inside keeps its volume, the wool on top is a little too large and folds
        N_ = 110; K = 120; ax = [(0, .238, .895), (0, .226, .985), (-.010, .204, 1.075), (-.055, .172, 1.150), (-.140, .125, 1.165), (-.225, .085, 1.085), (-.268, .062, .965), (-.285, .052, .850)]; rad = lambda u: np.interp(u, [0, .08, .22, .36, .52, .76, 1], [.124, .122, .101, .077, .054, .031, .015]); C = spline(ax, K); R = rad(np.linspace(0, 1, K)); hd = Vol((-.38, -.06, .74), (.20, .46, 1.30), .006); C2 = spline(ax, 60); hd.chain(C2, rad(np.linspace(0, 1, 60)) * .84, .012); B = hd; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; x = np.cross([0, 1.0, .25], T); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(T, x); t = np.linspace(0, 2 * np.pi, N_, endpoint=False)
        P = (C[:, None] + R[:, None, None] * (np.cos(t)[None, :, None] * x[:, None] + np.sin(t)[None, :, None] * y[:, None] * np.interp(np.linspace(0, 1, K), [0, .3, 1], [1.14, 1.05, 1])[:, None, None])).reshape(-1, 3); i, j = np.meshgrid(np.arange(K - 1), np.arange(N_), indexing="ij"); F = np.stack([i * N_ + j, i * N_ + (j + 1) % N_, (i + 1) * N_ + (j + 1) % N_, (i + 1) * N_ + j], -1).reshape(-1, 4); row = np.repeat(np.arange(K), N_); pin = ((row < 3) | (row > K - 4)) * 1.0
        np.savez(H + "hat_in.npz", P=P, F=F, pin=pin, f=B.f, lo=B.lo, v=B.v, grow=np.interp(row / K, [0, .08, .35, 1], [.0, .10, .20, .14]), row=row, N=N_)
