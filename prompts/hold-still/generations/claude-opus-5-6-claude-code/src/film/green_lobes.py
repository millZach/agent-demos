"""our crown of today, laid out by hand after looking at the photograph of 2013 from the south: three domes with deep notches, a long bare limb far left with a hanging bunch, two ragged bunches in front of the stem, bare thick limbs and a dark inside. -> crown_lobes.npz (then green_prune-like opening) -> crown_open_today.npz
    py/bin/python src/green_lobes.py [out name] [bare,hang,size,cell,droop]
Places are given as one sees them: x, y in points of the picture look/lead/crown_cmp.jpg (left half), half width, half height, and how far behind the stem's axis (metres, minus = towards the viewer)."""
import numpy as np, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film, green_mesh as G, green_crown as K, green_prune as PR
from green_mesh import nrm
UP = np.array([0, 0, 1.]); SOUTH = 1.
# big ways: the stems of the domes and the bare limbs (x, y, depth)
WAYS = [[(350, 560, -.6), (328, 470, -2.2), (322, 380, -3.), (312, 250, -3.2), (305, 130, -3.2), (303, 62, -3.)],                      # stem of the left dome
        [(505, 520, -.3), (508, 420, -.6), (514, 330, -1.2), (522, 240, -1.6), (520, 200, -1.5)], [(510, 395, -.6), (560, 392, -.2), (605, 350, .4), (636, 285, .8), (648, 210, .9), (664, 130, 1.), (672, 70, 1.)],       # right shoulder, right dome on its long bare stem
        [(330, 440, -1.8), (280, 420, -2.), (228, 396, -2.), (188, 362, -1.8), (166, 325, -1.6), (132, 308, -1.4), (95, 290, -1.4)], [(425, 440, -.5), (428, 340, -2.), (415, 260, -3.8), (395, 190, -3.)],             # the long limb far left, middle
        [(395, 560, -.6), (330, 550, -2.), (262, 550, -2.8), (205, 545, -3.)], [(500, 560, -.4), (560, 545, -1.2), (620, 510, -1.2), (660, 480, -1.)], [(420, 740, -1.9), (400, 690, -3.8), (430, 640, -5.2)], [(480, 760, -1.9), (500, 700, -4.), (490, 650, -5.2)],
        [(390, 740, -.4), (320, 752, -.8), (245, 758, -.6), (190, 740, .6)], [(390, 905, -.4), (340, 888, -1.3), (296, 884, -1.8), (255, 890, -2.)], [(430, 1140, -2.), (440, 1130, -4.)], [(490, 1180, -2.), (485, 1170, -4.2)], [(500, 640, .4), (560, 648, 1.4), (610, 660, 2.), (650, 640, 2.2)]]
B = np.array([  # left dome
    (305, 58, 28, 18, -3), (283, 80, 34, 22, -3.5), (326, 88, 30, 22, -2.5), (264, 115, 30, 20, -4), (302, 122, 38, 24, -5), (340, 122, 22, 24, -2), (240, 150, 24, 22, -3), (280, 158, 36, 22, -5), (320, 168, 32, 22, -4), (350, 152, 18, 22, -2), (254, 188, 26, 12, -4), (272, 206, 38, 16, -5), (214, 206, 18, 15, -3), (226, 238, 28, 18, -4), (272, 238, 38, 20, -6), (170, 214, 26, 12, -2), (186, 240, 28, 14, -3), (292, 262, 16, 12, -5),
    # middle
    (396, 134, 28, 17, -1), (418, 152, 24, 16, 0), (370, 152, 20, 17, -1), (430, 186, 28, 18, -2), (386, 202, 30, 18, -4), (350, 216, 18, 16, -5), (422, 222, 38, 20, -5), (366, 246, 34, 20, -6), (330, 262, 26, 20, -6), (400, 272, 36, 20, -6.5), (350, 294, 34, 20, -6.5), (450, 246, 32, 22, -5), (470, 214, 20, 16, -3), (328, 326, 20, 18, -6), (376, 332, 26, 18, -6), (436, 302, 22, 18, -5), (482, 292, 22, 24, -4),
    # right shoulder
    (516, 200, 28, 12, -1), (552, 214, 33, 18, -2), (510, 232, 24, 14, -2), (586, 236, 24, 18, -2), (540, 256, 32, 14, -3), (592, 266, 26, 14, -2), (560, 286, 20, 10, -2),
    # right dome
    (670, 73, 26, 16, 1), (652, 100, 28, 17, .5), (692, 94, 18, 16, 2), (640, 126, 27, 16, 0), (676, 130, 26, 18, 1), (702, 120, 10, 14, 2), (634, 156, 25, 15, 0), (666, 166, 27, 16, 1), (598, 162, 20, 11, 0), (572, 180, 18, 9, 0), (652, 200, 24, 12, 0), (690, 200, 18, 13, 2), (718, 206, 18, 10, 3), (672, 268, 22, 14, 1), (697, 290, 18, 18, 2), (662, 312, 22, 13, 1), (670, 346, 20, 15, 2),
    # far left bunch
    (92, 214, 22, 13, -1), (84, 246, 26, 15, -2), (54, 284, 18, 14, -1), (104, 286, 34, 14, -2), (76, 306, 25, 12, -1), (100, 332, 25, 12, -1), (142, 286, 18, 10, -2), (118, 374, 14, 20, 0), (135, 412, 7, 24, 0), (146, 350, 8, 14, 0),
    # left, three quarters up
    (200, 420, 28, 14, -2), (236, 440, 25, 15, -2), (160, 470, 30, 16, -3), (206, 470, 35, 18, -4), (176, 500, 37, 17, -4), (226, 506, 25, 15, -4), (210, 538, 26, 15, -3), (140, 520, 16, 12, -2), (170, 566, 26, 12, 0), (130, 590, 20, 15, 1),
    # between the limbs
    (410, 452, 24, 18, -2), (430, 502, 27, 20, -4), (395, 512, 20, 16, -3), (350, 470, 22, 20, 0), (440, 530, 22, 11, -4),
    # right, three quarters up
    (560, 330, 27, 16, -2), (592, 320, 22, 14, -2), (612, 346, 21, 13, -1), (540, 360, 18, 10, -2), (632, 386, 18, 10, 0), (546, 450, 27, 14, -2), (590, 426, 32, 15, -2), (640, 426, 27, 13, -1), (570, 470, 32, 15, -3), (530, 490, 18, 18, -2), (620, 460, 36, 16, -2), (660, 476, 26, 16, -1), (590, 502, 36, 14, -1), (540, 530, 25, 12, 0), (640, 502, 30, 10, 0), (560, 576, 24, 14, 1), (602, 600, 24, 9, 2), (545, 612, 20, 13, 1), (640, 620, 24, 10, 2), (600, 690, 20, 10, 2),
    # the first bunch in front of the stem
    (440, 580, 42, 13, -5), (400, 592, 32, 14, -5.5), (480, 592, 27, 14, -5), (370, 626, 32, 16, -6), (430, 622, 42, 17, -6.5), (500, 622, 26, 17, -5.5), (345, 656, 26, 16, -5.5), (470, 652, 36, 17, -6.5), (420, 666, 30, 11, -6.5), (520, 656, 26, 15, -5.5), (334, 702, 24, 17, -5), (366, 690, 20, 15, -5.5), (430, 692, 22, 10, -6), (482, 692, 26, 13, -6), (530, 702, 24, 15, -5), (526, 742, 20, 15, -4.5), (560, 762, 23, 13, -4),
    # left below
    (260, 690, 12, 18, -2), (270, 860, 25, 15, -2), (240, 886, 26, 15, -2), (286, 890, 18, 13, -2), (260, 926, 31, 13, -2), (215, 920, 15, 15, -1), (290, 936, 15, 8, -2),
    # sprays on the stem
    (380, 852, 11, 15, -3), (420, 860, 11, 15, -3), (410, 910, 20, 13, -3.2), (440, 930, 20, 13, -3.3), (480, 900, 11, 15, -3), (470, 946, 14, 8, -3.2), (400, 940, 11, 15, -3), (546, 850, 18, 11, -1), (560, 888, 13, 7, 0),
    # the second bunch in front of the stem
    (434, 1096, 22, 12, -4.5), (410, 1112, 14, 13, -4), (440, 1132, 25, 13, -5), (480, 1132, 21, 15, -5), (440, 1162, 16, 13, -4.5), (480, 1172, 26, 15, -5), (470, 1206, 24, 13, -5), (510, 1216, 18, 11, -4.5), (520, 1236, 11, 8, -4)], float)
# loose dark foliage behind the limbs, on the far side
D = np.array([(245, 310, 24, 18, 4), (250, 352, 30, 22, 4), (282, 372, 25, 24, 3), (270, 432, 20, 24, 3), (290, 332, 11, 20, 3), (330, 372, 15, 22, 2), (356, 384, 20, 22, 1), (268, 500, 30, 22, 3), (290, 462, 20, 18, 3), (250, 600, 40, 20, 4), (286, 584, 20, 24, 4), (190, 632, 30, 16, 3), (240, 650, 34, 16, 4), (320, 622, 20, 19, 3), (290, 662, 20, 22, 4), (180, 692, 25, 14, 2), (225, 722, 23, 12, 1), (166, 742, 25, 16, 3), (212, 790, 40, 18, 3), (190, 842, 34, 20, 3), (282, 832, 24, 18, 2), (200, 960, 34, 18, 3), (330, 832, 20, 18, 3), (342, 922, 24, 18, 3), (350, 982, 20, 22, 2),
    (480, 330, 24, 24, 3), (400, 300, 30, 24, 5), (440, 230, 30, 20, 5), (560, 400, 24, 14, 3), (600, 550, 30, 18, 4), (560, 500, 24, 20, 4), (310, 200, 30, 24, 2), (520, 280, 24, 20, 3), (620, 300, 20, 18, 4), (360, 560, 24, 24, 3), (560, 640, 24, 18, 4), (540, 720, 24, 20, 4), (550, 800, 20, 20, 4), (380, 480, 20, 20, 4)], float)


def _cam():
    e, yaw, pit, lens = film.camera(43.9); a, b = np.radians(yaw), np.radians(pit); f = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)]); r = np.array([np.cos(a), -np.sin(a), 0]); return np.asarray(e, float), f, r, np.cross(r, f), lens / 36 * 2560


def place(q):
    """(x, y, depth) of the photograph -> metres; its spike and its bent limb lie on ours. Also metres per point there"""
    e, f, r, u, s = _cam(); pix = lambda p: (lambda d: (1280 + d @ r / (d @ f) * s, 720 - d @ u / (d @ f) * s))(np.asarray(p, float) - e); (xt, yt), (xl, yl) = pix((0, 0, 84.4)), pix((0, 0, 41.4)); k = (yl - yt) / (1012 - 88.); q = np.asarray(q, float).reshape(-1, q.shape[-1] if hasattr(q, 'shape') else len(q[0])); v = (q[:, 1] - 88) / (1012 - 88.); X = xt + (xl - xt) * v + (q[:, 0] - (443 + 21 * v)) * k; Y = yt + (q[:, 1] - 88) * k; d = f + r * ((X - 1280) / s)[:, None] - u * ((Y - 720) / s)[:, None]; t = (q[:, -1] - e[1]) / d[:, 1]; p = e + d * t[:, None]; p[:, 2] = np.where(p[:, 2] > 72, 72 + (p[:, 2] - 72) * .73, p[:, 2]); return p, t * k / s          # the tree is 83.8 m high, no dome above that


def seen(p):
    """metres -> points of the photograph (the way back of place)"""
    e, f, r, u, s = _cam(); p = np.asarray(p, float).copy(); p[:, 2] = np.where(p[:, 2] > 72, 72 + (p[:, 2] - 72) / .73, p[:, 2]); pix = lambda p: (lambda d: (1280 + d @ r / (d @ f) * s, 720 - d @ u / (d @ f) * s))(np.asarray(p, float) - e); (xt, yt), (xl, yl) = pix((0, 0, 84.4)), pix((0, 0, 41.4)); k = (yl - yt) / (1012 - 88.); X, Y = pix(p); y = 88 + (Y - yt) / k; v = (y - 88) / (1012 - 88.); return (X - xt - (xl - xt) * v) / k + 443 + 21 * v, y


def scan(g, fine, wide=.92):
    """branch ends from the laser scan, only where the photograph shows leaves"""
    P = K.spread(K.scan_points(), fine, g); x, y = seen(P); A = np.concatenate([B, D]); d = ((x[:, None] - A[None, :, 0]) / (A[None, :, 2] * wide)) ** 2 + ((y[:, None] - A[None, :, 1]) / (A[None, :, 3] * wide * 1.1)) ** 2; ok = d.min(1) < 1; return P[ok], (P[ok][:, 1] > 1.5)


WIDE, FULL, THICK = 1.12, 1.6, .027
def build(seed=11, fine=.50):
    g = np.random.default_rng(seed); L = []; N = [np.stack([0 * z, 0 * z, z], 1) for z in [np.arange(33, 78, .4)]]; stem = np.concatenate(N); ways = []
    for w in WAYS:
        p, _ = place(np.array(w, float)); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.arange(0, u[-1], .38); q = np.stack([np.interp(t, u, p[:, i]) for i in range(3)], 1); k = np.exp(-.5 * (np.arange(-5, 6) / 2.) ** 2); k /= k.sum(); q = np.stack([np.convolve(np.pad(q[:, i], 5, mode='reflect', reflect_type='odd'), k, 'valid') for i in range(3)], 1); q += .10 * np.stack([np.sin(t * 1.3 + i * 2 + u[-1]) for i in range(3)], 1); foot = q[0] * [0, 0, 1] - UP * .35 * np.hypot(*q[0, :2]); m = int(np.hypot(*q[0, :2]) / .38) + 1; ways += [foot + (q[0] - foot) * (np.arange(m) / m)[:, None], q]
    net = np.concatenate([stem] + ways); guide = list(ways); leaf = []; dark = []
    A = [(b, 0) for b in B] + [(b, 1) for b in D]; c0, m0 = place(np.stack([a[0] for a in A])); order = np.argsort(np.linalg.norm(c0[:, None] - np.concatenate(ways)[None], axis=2).min(1))
    for i in order:
        b, dk = A[i]; c, m = c0[i], m0[i]; rx, rz = b[2] * m * WIDE, b[3] * m * 1.10 * WIDE; ry = rx * g.uniform(.6, .9); n = int(np.clip(2 * np.pi * (rx * rz) * (1.2 if dk else FULL) / fine ** 2, 4, 400)); v = nrm(g.normal(0, 1, (n, 3))); v[:, 2] = np.where(v[:, 2] < -.25, -v[:, 2] * g.uniform(-.6, 1, n), v[:, 2]); s = g.uniform(.62, 1.06, (n, 1)); p = c + v * s * [rx, ry, rz]; r = np.hypot(p[:, 0], p[:, 1]); p = p[r > film.radius_today(p[:, 2]) + .35]; leaf.append(p); dark.append(np.full(len(p), dk))
        f = c - UP * .35 * rz + np.array([0, .3 * ry, 0]); d = np.linalg.norm(net - f, axis=1) + .7 * np.maximum(net[:, 2] - f[2], 0) + np.r_[.45 * np.hypot(*f[:2]) * np.ones(len(stem)), np.zeros(len(net) - len(stem))]; j = int(np.argmin(d)); a = net[j] - UP * (.3 * np.hypot(*f[:2]) if j < len(stem) else 0); l = np.linalg.norm(f - a); t = np.linspace(0, 1, max(3, int(l / .38)))[1:]; q = a + (f - a) * np.stack([t ** .85, t ** .85, t ** 1.35], 1) + .06 * l ** .5 * np.stack([np.sin(t * 5 + k_ * 2 + i) for k_ in range(3)], 1) * (t * (1 - t) * 4)[:, None]; net = np.concatenate([net, q]); guide.append(q)
    X = np.concatenate(guide); P1, d1 = scan(g, fine); leaf.append(P1); dark.append(d1 * .7); print('from the scan', len(P1)); P = np.concatenate(leaf); dk = np.concatenate(dark); keep = np.sort(np.unique(np.floor(P / (fine * .62)).astype(int), axis=0, return_index=True)[1]); P, dk = P[keep], dk[keep]; n0 = len(P); r = np.hypot(X[:, 0], X[:, 1]); X = X[r > film.radius_today(X[:, 2]) * .85]; Q = np.concatenate([P, X]); is_leaf = np.arange(len(Q)) < n0; print('bunches', len(A), 'leaf ends', n0, 'points on limbs', len(X), 'highest', P[:, 2].max().round(1), 'widest', np.hypot(P[:, 0], P[:, 1]).max().round(1))
    rad = film.radius_today; S_ = K.skeleton(Q, rad, 32., 79., g); QQ, par, load, own, n = S_; load = np.zeros_like(load); load[:n][own & is_leaf] = 1
    # the load again, leaves only: from the ends inwards
    dep = np.zeros(n, int); k = par[:n].copy()
    for _ in range(600):
        m = (k >= 0) & (k < n)
        if not m.any(): break
        dep[m] += 1; k[m] = par[k[m]]
    for i in np.argsort(-dep, kind='stable'):
        if own[i] and par[i] >= 0: load[par[i]] += load[i]
    own = own & (load[:n] > 0); C, S, pe = K.limbs(QQ, par, load, own, n, rad, g, k=THICK, top=.70); big = C.r1 > .06; q = K.foliage(Q[own], S[own], pe[own], own, g, size=(.50, .92), clump=1.7, lift=.35); q['tint'] = q['tint'] + np.where(is_leaf[own], -.55 * np.r_[dk, np.zeros(len(X))][own], 0); q['leaf'] = is_leaf[own] * 1.; return dict(wood=G.join([C.take(big).tubes(4, 9, .13, g), C.take(~big).tubes(2, 4)]), dead=dict(v=np.zeros((3, 3), np.float32), f=np.array([[0, 1, 2]], np.int32), c=np.zeros((3, 4), np.float32)), bough=q)


if __name__ == '__main__':
    t = time.time(); out = sys.argv[1] if len(sys.argv) > 1 else 'open_today'; s = tuple(map(float, sys.argv[2].split(','))) if len(sys.argv) > 2 else (.22, .85, .84, 1.7, .70); w = build(); q = w['bough']; lf = q.pop('leaf') > .5; w['wood'], w['bough'] = PR.opened(w['wood'], q, 5, s, (5, 9), (3, 4), reach=18., dead=.04, only=lf); K.save(out, w); print(round(time.time() - t, 1), 's')
