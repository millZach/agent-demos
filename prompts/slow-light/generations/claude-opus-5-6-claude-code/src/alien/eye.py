"""The listener's eyes: a wet globe with a clear front, an iris with real relief behind it, the lens in the pupil, dark grains on the pupil's upper edge, the film of tears on the lower lid.
Centimetres, resting pose, standing place. Eye frame: x outward, y forward, z up, origin in the middle of the ball."""
from kit import *
from body import EYES
from head import EYE, EYE_R, Head
from parts import eye_axes, ball_mesh, join, _out
LIMBUS, CORNEA = 1.60, 2.12; Y_L = math.sqrt(EYE_R ** 2 - LIMBUS ** 2); C_Y = Y_L - math.sqrt(CORNEA ** 2 - LIMBUS ** 2)       # where clear and white meet, radius of the clear front, their planes
def place(l, sd): return l @ eye_axes(sd) + EYE * A(sd, 1, 1) + EYES
def outer(a):
    """Distance from the ball's middle to its surface, a radians off the axis: the clear front stands a little proud."""
    c = C_Y * np.cos(a) + np.sqrt(np.maximum(CORNEA ** 2 - (C_Y * np.sin(a)) ** 2, 0)); return -smin(-np.where(a < 1.2, c, 0.).ravel(), np.full(a.size, -EYE_R), .05).reshape(a.shape)
def globe(sd, rings=190, seg=260):
    a = np.r_[np.linspace(0, 50, rings * 3 // 4), np.linspace(50, 180, rings // 4 + 1)[1:]] * math.pi / 180; a = a[1:-1]; p = np.linspace(0, 2 * np.pi, seg, endpoint=False); l = np.stack([np.sin(a)[:, None] * np.cos(p), np.repeat(np.cos(a)[:, None], seg, 1), np.sin(a)[:, None] * np.sin(p)], -1).reshape(-1, 3); m = len(a); i = np.arange(m * seg).reshape(m, seg); j = np.roll(i, -1, 1); l = np.r_[l, [(0, 1, 0), (0, -1, 0)]]
    Q = np.r_[np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), np.stack([np.full(seg, m * seg), i[0], j[0], j[0]], 1), np.stack([np.full(seg, m * seg + 1), j[-1], i[-1], i[-1]], 1)]; V = place(l * outer(np.arccos(np.clip(l[:, 1], -1, 1)))[:, None], sd); az, el = np.degrees(np.arctan2(l[:, 0], l[:, 1])), np.degrees(np.arcsin(np.clip(l[:, 2], -1, 1))); _, up, lo = Head.lid_edges(None, az); shade = lerp(.20, 1., smooth(-3, 17, up - el)) * lerp(.55, 1., smooth(-2, 7, el - lo)); return V, _out(V, Q, EYE * A(sd, 1, 1) + EYES), dict(eye=l, lid=shade)          # lid: how much light the lids let through to this place
def slit(ph, sd):
    """The edge of the pupil: a long soft slit, a little bent, its edge uneven."""
    c, s = np.cos(ph), np.sin(ph); ax, bz = .93, .235; x = ax * np.sign(c) * np.abs(c) ** .94; z = bz * np.sign(s) * np.abs(s) ** .86; r = np.stack([c * 2.3, s * 2.3, np.full_like(c, 4.7 * sd)], 1); r2 = np.stack([c * 6.5, s * 6.5, np.full_like(c, 9.1 * sd)], 1); wob = .030 * noise(r, 1.0, 5) + .016 * noise(r2, 1.0, 6)
    return x * (1 + .03 * noise(r, 1.0, 9)), z + np.sign(s) * np.abs(s) ** .5 * wob - .030 + .085 * (x / ax) ** 2 + .012 * x
def iris(sd, nph=800, ns=110):
    ph = np.linspace(0, 2 * np.pi, nph + 1); s = np.linspace(0, 1, ns) ** 1.08; mx, mz = slit(ph, sd); hgt = np.load(CACHE / f"iris_{'R' if sd > 0 else 'L'}_h.npy"); from scipy.ndimage import map_coordinates
    PH, S_ = np.meshgrid(ph, s, indexing="ij"); H = map_coordinates(np.c_[hgt, hgt[:, :1]], [S_.ravel() * hgt.shape[0] - .5, PH.ravel() / (2 * np.pi) * hgt.shape[1]], order=1, mode="nearest").reshape(PH.shape); R = LIMBUS * 1.045; x = lerp(mx[:, None], R * np.cos(ph)[:, None], S_); z = lerp(mz[:, None], R * np.sin(ph)[:, None], S_); rr = np.hypot(x, z)
    y = 1.70 + .15 * np.clip(1 - (rr / R) ** 2, 0, 1) + .085 * (H - .45) * smooth(1.0, .9, S_) * smooth(0, .06, S_) - .07 * np.clip(1 - S_ / .045, 0, 1) ** 2; V = place(np.stack([x, y, z], -1).reshape(-1, 3), sd); i = np.arange((nph + 1) * ns).reshape(nph + 1, ns); Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); n = normals(V, Q).mean(0) @ (eye_axes(sd).T @ A(0, 1, 0)); return V, Q if n > 0 else Q[:, ::-1], dict(iris=np.stack([PH.ravel() / (2 * np.pi), S_.ravel(), H.ravel()], 1))
def lens(sd):
    V, Q = ball_mesh(40, 64); l = V[:, [0, 2, 1]] * A(1.30, .62, 1.30) + A(0, 1.17, 0); V = place(l, sd); return V, _out(V, Q, place(A(0, 1.17, 0)[None], sd)[0])
def grains(sd):
    """Dark soft lumps along the upper edge of the pupil, a few at the lower one."""
    rng = np.random.default_rng(12 + sd); L = []; ph = np.radians(np.r_[np.linspace(38, 146, 15) + rng.normal(0, 3, 15), rng.uniform(215, 325, 4)]); mx, mz = slit(ph, sd)
    for i, p in enumerate(ph): up = p < math.pi; r = rng.uniform(.030, .085) * (1 if up else .55) * (1.0 - .35 * abs(math.cos(p))); V, Q = ball_mesh(16, 24); V = V * A(r * rng.uniform(1.0, 1.7), r * .8, r) * (1 + .22 * noise(V * 1.8 + i * 3.3, 1.0, 4)[:, None]); L.append((V + A(mx[i], 1.835, mz[i] + (r * .15 if up else -r * .2)), Q))
    V, Q, _ = join(L); V = place(V, sd); return V, Q if (normals(V, Q) * (V - V)).sum() >= 0 and sd > 0 else Q[:, ::-1]
def tears(sd, n=150, m=9):
    """The strip of water that stands between the ball and the lower lid."""
    az = np.linspace(-55, 53, n); _, _, lo = Head.lid_edges(None, az); k = smooth(-55, -47, az) * smooth(53, 46, az) * (1 + .18 * np.sin(az * .11)); d = lambda el: np.stack([np.sin(np.radians(az)) * np.cos(np.radians(el)), np.cos(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(el))], 1); ro = lambda D: outer(np.arccos(np.clip(D[:, 1], -1, 1)))
    a, c, b = d(lo + 5.4 * k + .2), d(lo + 1.3 * k), d(lo - 1.6); a, c, b = a * (ro(a) + .003)[:, None], c * (ro(c) + .036 * k + .004)[:, None], b * np.maximum(ro(b) + .23 * k, EYE_R + .10)[:, None]; t = np.linspace(0, 1, m)[None, :, None]; V = (a[:, None] * (1 - t) ** 2 + 2 * c[:, None] * t * (1 - t) + b[:, None] * t ** 2).reshape(-1, 3); i = np.arange(n * m).reshape(n, m); Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); V = place(V, sd); N = normals(V, Q); return V, Q if ((V - EYE * A(sd, 1, 1) - EYES) * N).sum() > 0 else Q[:, ::-1]
