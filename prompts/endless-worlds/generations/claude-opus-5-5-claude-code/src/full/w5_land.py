"""World 5 helper: the ground. A flat town inside its wall, then dunes with knife-edge crests that grow with distance, high sand at the far rim, coloured layers against the glass."""
from w5_hero import *
PADS = []      # (x, y, base) of the pyramids: the sand lies almost level there
R_WALL = 14.35; Z_TOWN = float(FLOORS[-1]); R_END = 39.60
def _prof(f, c=.70):
    """One dune across the wind: a long windward slope that steepens towards the crest, then the slip face."""
    t = np.clip(f / c, 0, 1); s = np.clip((1 - f) / (1 - c), 0, 1); return np.where(f < c, .30 * t + .70 * t ** 2, s ** 1.12)
def dunes(r, th):
    """Height and crest mask. The wind blows towards +x everywhere; wavelength is a fifth of the distance from the centre."""
    lr = np.log(np.maximum(r, 1.0)); x = (th / TAU) % 1; s, c = np.sin(th), np.cos(th); w1 = fbm(x * 9, lr * 2.2, 3, 3, 9); w2 = fbm(x * 22, lr * 5.5, 11, 3, 22); warp = 2.1 * (w1 - .5) + .75 * (w2 - .5)
    def field(ph, seed, sc): q = ph * sc + warp * sc ** .3; k = np.floor(q); return _prof(q - k) * (.45 + .85 * vnoise(x * 34 * sc ** .4, lr * 5.0 * sc ** .4 + k * 1.7, seed, int(round(34 * sc ** .4))))
    a = np.where(s > 0, (math.pi / 2 - np.where(th % TAU > math.pi, 0, th % TAU)), ((th % TAU) - 1.5 * math.pi)); p1 = a / .25; p2 = np.where(c > 0, lr, -lr) / .24
    big = np.maximum(np.abs(s) ** 1.1 * field(p1, 21, 1.0), np.abs(c) ** 1.1 * field(p2, 31, 1.0)); small = np.maximum(np.abs(s) ** 1.1 * field(p1 + 7.3, 41, 2.6), np.abs(c) ** 1.1 * field(p2 + 3.1, 51, 2.6)); calm = np.clip(1.35 * fbm(x * 7, lr * 2.0, 61, 2, 7) - .1, .25, 1.0)
    return r * (.058 * big * calm + .012 * small * (1 - .5 * big) + .05 * (fbm(x * 8, lr * 1.8, 71, 3, 8) - .42)), np.clip(big, 0, 1)
def land_z(x, y, crest=False):
    shape = np.shape(x); x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); r = np.hypot(x, y); th = np.arctan2(y, x); k = ss(R_WALL + .2, R_WALL + 4.2, r); h, c = dunes(r, th); far = .12 + .88 * ss(-.55, .45, np.sin(th)); rim = ss(27, R_END, r) ** 1.2 * (.8 + 4.2 * fbm((th / TAU % 1) * 13, r * .12, 81, 3, 13)) * far
    for px, py, b in PADS:
        e = np.hypot(x - px, y - py) / b; q = e < 1.15
        if q.any(): e = e[q]; w = 1 - ss(.66, 1.15, e); h[q] = h[q] * (1 - w) + w * (.012 * r[q] + .012 * b * np.sin(e * 5)); c[q] *= 1 - w
    z = Z_TOWN - .004 + .010 * np.clip(r - RO, 0, None) + k * h + rim; z = np.minimum(z, np.sqrt(np.maximum(39.70 ** 2 - r ** 2, 0)) - .02 + 99 * (r < 39)); z, c = z.reshape(shape), (k * c).reshape(shape); return (z, c) if crest else z
def spot(x, y, h=0.0): x, y = np.asarray(x, float), np.asarray(y, float); return np.stack([x, y, land_z(x, y) + h], -1)
def ground(W, M):
    """Town floor coarse, desert fine; then the skirt of layered sand that fills the lower half of the globe."""
    def sheet(name, r, n):
        th = np.arange(n) * TAU / n; R_, T = np.meshgrid(r, th, indexing='ij'); X, Y = R_ * np.cos(T), R_ * np.sin(T); z, c = land_z(X, Y, True); i, j = np.meshgrid(np.arange(len(r) - 1), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel(); j1 = (j + 1) % n; F = np.c_[i * n + j, (i + 1) * n + j, (i + 1) * n + j1, i * n + j1]; kind = 1 - ss(R_WALL + .1, R_WALL + 1.6, R_ + 1.2 * (fbm(T / TAU * 40, R_, 5, 2, 40) - .5))
        return W.mesh(name, np.stack([X, Y, z], -1).reshape(-1, 3), F, [M['sand']], True, attrs={'kind': ('FLOAT', 'POINT', kind.astype('f4')), 'rad': ('FLOAT', 'POINT', R_.astype('f4')), 'crest': ('FLOAT', 'POINT', c.astype('f4'))})
    sheet('town_floor', np.geomspace(RO - .03, R_WALL + .1, 70), 360); sheet('desert', np.geomspace(R_WALL + .1, R_END, 330), 1320)
    n = 240; th = np.arange(n) * TAU / n; z = land_z(R_END * np.cos(th), R_END * np.sin(th)); e = np.arctan2(z, R_END); rows = []
    for q in np.linspace(0, 1, 34): a = e * (1 - q) + (-math.pi / 2 + .01) * q; rr = np.hypot(R_END, z) * (1 - min(q * 30, 1)) + 39.62 * min(q * 30, 1); rows.append(np.c_[rr * np.cos(a) * np.cos(th), rr * np.cos(a) * np.sin(th), rr * np.sin(a)])
    V, F = grid(np.array(rows[::-1]), wrap_v=True); W.mesh('skirt', V, F[0], [M['strata']], True)
