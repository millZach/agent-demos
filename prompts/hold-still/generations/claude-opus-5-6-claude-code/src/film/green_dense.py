"""the crown of today once more fuller (Zach, 24 December: "looks like the tree is broken at the top"): open_today_low, unchanged, plus foliage in front of and around the stem between 58 and 82 m, as in the photograph of 2013, where the domes hide the stem almost up to the spike. -> crown_open_today_dense.npz; then green_today.py -- crown=open_today_dense save=/root/work/holdstill/share/green_crown_today_dense.blend
    py/bin/python src_s/green_dense.py [seed]"""
import numpy as np, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film, green_mesh as G, green_crown as K, green_prune as PR, green_lobes as L, green_open as OP, green_low as LO
from scipy.spatial import cKDTree
# points of the photograph as in green_lobes.py: x, y, depth. New limbs: three leaders that rise close around the dead top, two shoulders
WAYS = [[(440, 640, -.6), (432, 560, -2.4), (428, 470, -3.2), (420, 380, -3.4), (412, 290, -3.2), (400, 200, -2.8), (396, 150, -2.6)], [(470, 600, -.4), (494, 520, -2.2), (500, 430, -2.9), (496, 340, -3.0), (490, 260, -2.7), (486, 200, -2.4)],
        [(455, 520, .6), (462, 430, 2.4), (460, 330, 2.8), (452, 230, 2.6)], [(400, 470, -.4), (360, 430, -1.2), (330, 400, -1.6), (300, 330, -1.8)], [(505, 450, -.2), (545, 420, -.8), (580, 380, -1.2), (612, 300, -1.)]]
g_ = np.random.default_rng(5); q = []
def bunch(x, y, w, h, d): q.append((x, y, w, h, d))
# in front of the stem, from the spike's foot down to the first bunch: staggered, with dark notches between
for x, y, w, h, d in [(404, 176, 30, 20, -3.2), (452, 196, 26, 17, -3.0), (486, 184, 24, 17, -2.6), (430, 236, 36, 21, -4.0), (478, 238, 32, 20, -3.6), (392, 262, 32, 20, -4.4), (446, 288, 36, 21, -4.6), (500, 280, 28, 20, -3.4), (412, 326, 34, 21, -4.8), (468, 340, 36, 20, -4.8), (512, 336, 24, 18, -3.2), (384, 372, 32, 20, -4.6), (438, 386, 34, 20, -5.0), (490, 396, 32, 20, -4.4),
                      (404, 430, 34, 20, -4.8), (460, 442, 34, 20, -5.2), (514, 440, 26, 18, -3.6), (376, 470, 28, 18, -4.2), (426, 484, 32, 19, -5.2), (482, 496, 32, 18, -4.8), (398, 536, 30, 18, -4.8), (450, 540, 34, 18, -5.4), (508, 548, 26, 17, -4.0)]: bunch(x, y, w, h, d)
# the domes thicker, shoulders between dome and middle
for x, y, w, h, d in [(300, 96, 34, 26, -2), (270, 150, 34, 24, -2.2), (322, 146, 32, 24, -1.6), (300, 206, 36, 24, -3), (342, 196, 28, 22, -2), (256, 230, 30, 20, -2.4), (318, 262, 34, 22, -3.4), (352, 310, 30, 22, -3.6), (294, 312, 28, 20, -2.2), (322, 366, 28, 22, -3.2), (664, 104, 32, 24, 0), (640, 150, 30, 22, -.6), (690, 156, 26, 22, 1), (662, 204, 32, 22, 0), (620, 200, 28, 18, -1), (640, 256, 32, 20, -.6), (596, 240, 30, 20, -1.6), (548, 236, 32, 20, -1.8), (566, 290, 32, 20, -2.4), (610, 306, 30, 18, -1.4), (536, 318, 28, 20, -2.6), (650, 330, 26, 18, 0), (574, 366, 30, 18, -2.2), (548, 408, 28, 18, -2.4), (606, 398, 28, 16, -1.4),
                      (196, 446, 34, 18, -2.4), (238, 476, 32, 20, -3), (276, 450, 26, 20, -1.6), (300, 510, 28, 20, -2.2), (250, 530, 30, 18, -2), (330, 440, 26, 20, -2.4), (344, 540, 26, 18, -3), (592, 470, 34, 18, -2), (546, 500, 28, 18, -2.6), (634, 484, 30, 16, -.8), (570, 540, 28, 16, -1), (300, 600, 28, 18, -1.2), (560, 600, 28, 16, -.6), (330, 640, 26, 18, -2.6), (566, 660, 26, 16, -.8), (300, 720, 26, 18, -1), (556, 720, 24, 16, -1.4)]: bunch(x, y, w, h, d)
B = np.array(q, float); B[:, :2] += g_.uniform(-5, 5, (len(B), 2)); B[:, 2:4] *= g_.uniform(.95, 1.18, (len(B), 1))
D = np.array([(420, 210, 34, 26, 3.0), (480, 230, 30, 26, 3.0), (440, 300, 36, 28, 3.4), (400, 380, 34, 28, 3.2), (490, 380, 32, 28, 3.2), (440, 460, 36, 28, 3.4), (500, 480, 30, 26, 3.4), (390, 560, 32, 26, 3.4), (470, 570, 32, 26, 3.6), (320, 420, 30, 26, 3.), (570, 440, 30, 26, 3.4), (300, 540, 32, 26, 3.4), (600, 520, 30, 24, 3.6), (350, 680, 30, 26, 3.2), (530, 660, 30, 24, 3.4)], float)


def add(seed=31, near=.36):
    keep = L.WAYS, L.B, L.D, L.scan; L.WAYS, L.B, L.D, L.scan = WAYS, B, D, lambda g, fine, wide=.92: (np.zeros((0, 3)), np.zeros(0))
    try: w = L.build(seed, .46)
    finally: L.WAYS, L.B, L.D, L.scan = keep
    q = w['bough']; lf = q.pop('leaf') > .5; o = K.load('open_today_low'); mid = lambda q: np.asarray(q['pos'], float) + np.asarray(q['R'], float)[:, :, 2] * (np.asarray(q['scl'], float) * .45)[:, None]; free = cKDTree(mid(o['bough'])).query(mid(q))[0] > near; see = OP.seen(q)
    print('new boughs', int(lf.sum()), 'too close to old ones', int((lf & ~free).sum()), 'in front of a bare limb', int((lf & ~see).sum())); w['wood'], w['bough'] = PR.opened(w['wood'], q, 6, (.10, .95, .88, 1.6, .80), (5, 9), (3, 4), reach=18., dead=.02, only=lf & free & see); return o, w, mid


if __name__ == '__main__':
    t = time.time(); o, w, mid = add(int(sys.argv[1]) if len(sys.argv) > 1 else 31); LO.check(o, w, mid); os.makedirs('out', exist_ok=True); LO.plan(o, w, 'out/dense_plan.png'); n = {k: np.concatenate([np.asarray(o['bough'][k]), np.asarray(w['bough'][k])]) for k in o['bough']}; s = dict(o); s['wood'] = G.join([o['wood'], w['wood']]); s['bough'] = n; s.pop('trunk', None) if 'trunk' in s and not len(s['trunk']['v']) else None; K.save('open_today_dense', s); print(round(time.time() - t, 1), 's')
