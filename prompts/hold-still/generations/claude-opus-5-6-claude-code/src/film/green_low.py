"""the other crown of today (switch low2=1): the present one, unchanged, plus foliage on its right side that reaches further down the stem, to the height of the bare bent limb, as one sees it in the photograph of 2013. crown_open_today.npz -> crown_open_today_low.npz; then green_today.py -- crown=open_today_low save=/root/work/holdstill/share/green_crown_today_low.blend
    py/bin/python src/green_low.py [out name] [seed]          (numbers only; also draws out/low_plan.png, old and new beside each other)
Places as in green_lobes.py: points of look/lead/crown_cmp.jpg (left half)."""
import numpy as np, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film, green_mesh as G, green_crown as K, green_prune as PR, green_lobes as L, green_open as OP
from scipy.spatial import cKDTree
# two limbs that leave the stem on the right, go out and sink, as old lower limbs do
WAYS = [[(500, 700, .5), (548, 712, 1.0), (598, 722, 1.5), (640, 742, 1.9), (668, 776, 2.1)], [(500, 800, .3), (545, 806, .7), (590, 816, 1.2), (630, 838, 1.6), (656, 874, 1.9), (664, 918, 2.1), (660, 962, 2.1)], [(500, 830, -1.2), (536, 838, -1.9), (572, 838, -1.9), (606, 850, -1.5), (630, 880, -.9)]]
B = np.array([(574, 716, 24, 12, .2), (612, 726, 26, 13, .9), (652, 736, 26, 14, 1.7), (684, 764, 20, 15, 2.2), (638, 762, 19, 8, 1.1), (676, 714, 16, 11, 2.4), (640, 694, 18, 9, 2.0),      # three storeys with sky between them, not one ball
    (548, 828, 16, 10, -2.0), (580, 818, 22, 11, -1.9), (613, 832, 23, 12, -1.3), (572, 852, 15, 8, -1.9), (628, 862, 19, 10, -.6), (600, 798, 18, 9, .4), (650, 810, 23, 11, 1.1), (684, 832, 18, 13, 1.9),
    (652, 882, 21, 12, 1.6), (684, 896, 19, 14, 2.0), (612, 890, 14, 8, .2), (662, 926, 22, 13, 1.8), (694, 940, 12, 12, 2.2), (640, 958, 16, 12, 1.9), (674, 974, 20, 14, 2.2), (652, 1008, 15, 13, 2.1), (680, 1022, 12, 13, 2.3), (662, 1048, 9, 11, 2.2)], float)
B[:, 2:4] *= np.where(B[:, 1] > 870, 1.18, 1.10)[:, None]
D = np.array([(606, 752, 16, 10, 3.6), (650, 788, 15, 10, 3.8), (560, 788, 14, 14, 3.2), (598, 846, 16, 11, 3.6), (664, 858, 13, 12, 3.8), (628, 908, 15, 9, 3.6)], float)


def add(seed=23, near=.42):
    """only the new part, in the way of green_lobes.build; its boughs keep `near` metres from those that are there, and leave the two bare limbs and the spike free"""
    keep = L.WAYS, L.B, L.D, L.scan; L.WAYS, L.B, L.D, L.scan = WAYS, B, D, lambda g, fine, wide=.92: (np.zeros((0, 3)), np.zeros(0))
    try: w = L.build(seed)
    finally: L.WAYS, L.B, L.D, L.scan = keep
    q = w['bough']; lf = q.pop('leaf') > .5; o = K.load('open_today'); mid = lambda q: np.asarray(q['pos'], float) + np.asarray(q['R'], float)[:, :, 2] * (np.asarray(q['scl'], float) * .45)[:, None]; T = cKDTree(mid(o['bough'])); free = T.query(mid(q))[0] > near; see = OP.seen(q); print('new boughs', int(lf.sum()), 'too close to old ones', int((lf & ~free).sum()), 'in front of a bare limb', int((lf & ~see).sum()))
    w['wood'], w['bough'] = PR.opened(w['wood'], q, 6, (.27, .92, .84, 1.5, .80), (5, 9), (3, 4), reach=18., dead=.04, only=lf & free & see); return o, w, mid


def check(o, w, mid):
    a, b = mid(o['bough']), mid(w['bough']); f = lambda d: np.round(np.percentile(d, [0, 1, 10, 50]), 2).tolist(); print('bough middle to the next one: in the present crown', f(cKDTree(a).query(a, k=2)[0][:, 1]), '; new to old', f(cKDTree(a).query(b)[0]), '; new to new', f(cKDTree(b).query(b, k=2)[0][:, 1]))
    V = np.asarray(o['wood']['v'], float); big = np.asarray(w['wood']['v'], float); r = np.hypot(big[:, 0], big[:, 1]); out = r > film.radius_today(big[:, 2]) + .5; d, i = cKDTree(V).query(big[out]); p = big[out]; k = d < .06; print('new wood', len(big), 'points, closer than 6 cm to old wood', int(k.sum()), 'closest', round(float(d.min()), 3)); print('  where:', np.unique(np.round(p[k] * 2) / 2, axis=0)[:12].tolist())
    for j, W in OP.BENT.items(): print('bare limb', j, 'to new wood', round(float(cKDTree(W[8:]).query(p)[0].min()), 2), 'to new boughs', round(float(cKDTree(W[8:]).query(b)[0].min()), 2), 'm')
    x, y = L.seen(b); print('new boughs', len(b), 'of', len(a), 'height', b[:, 2].min().round(1), 'to', b[:, 2].max().round(1), 'm; in the photograph x', np.percentile(x, [1, 99]).round(0).tolist(), 'y', np.percentile(y, [1, 99]).round(0).tolist(), '; compass', np.percentile(np.degrees(np.arctan2(b[:, 0], b[:, 1])) % 360, [1, 99]).round(0).tolist())


def plan(o, w, path='out/low_plan.png', k=3.):
    """boughs as strokes, wood as dots, at 43.9 s: present crown left, with the new part right"""
    import cv2
    e, yaw, pit, lens = film.camera(43.9); X0, Y0, W_, H_ = 1040, 60, 420, 640; pix = lambda p: (OP.pixel(p, e, yaw, pit, lens)[0] - [X0, Y0]) * k; I = []
    for new in (0, 1):
        im = np.full((int(H_ * k), int(W_ * k), 3), (235, 205, 175), np.uint8); z = np.linspace(0, 83, 200); r = film.radius_today(z); a, b = pix(np.stack([-r, 0 * z, z], 1)), pix(np.stack([r, 0 * z, z], 1)); cv2.fillPoly(im, [np.concatenate([a, b[::-1]]).astype(np.int32)], (70, 100, 160)); S = [(o, 1)] + ([(w, 0)] if new else [])
        for s, old in S:
            for p in pix(np.asarray(s['wood']['v'], float)[::2]).astype(int): cv2.circle(im, tuple(p.tolist()), 1, (40, 50, 80) if old else (30, 30, 170), -1)
        A = [(np.asarray(s['bough']['pos'], float), np.asarray(s['bough']['R'], float)[:, :, 2], np.asarray(s['bough']['scl'], float), old) for s, old in S]; P = np.concatenate([x[0] for x in A]); O = np.concatenate([x[1] for x in A]); s_ = np.concatenate([x[2] for x in A]); old = np.concatenate([np.full(len(x[0]), x[3]) for x in A]); a, b = pix(P), pix(P + O * (s_ * .9)[:, None])
        for i in np.argsort(-P[:, 1] * 1.): c = float(np.clip((8 - P[i, 1]) / 16, .3, 1)); cv2.line(im, tuple(a[i].astype(int).tolist()), tuple(b[i].astype(int).tolist()), tuple(int(v * c) for v in ((70, 170, 120) if old[i] else (60, 200, 200))), max(2, int(s_[i] * 8)))
        for W in OP.BENT.values(): cv2.polylines(im, [pix(W).astype(np.int32)], False, (120, 150, 190), 7)
        I.append(im)
    cv2.imwrite(path, np.concatenate(I, 1)); print(path)


if __name__ == '__main__':
    t = time.time(); name = sys.argv[1] if len(sys.argv) > 1 else 'open_today_low'; o, w, mid = add(int(sys.argv[2]) if len(sys.argv) > 2 else 23); check(o, w, mid); os.makedirs('out', exist_ok=True); plan(o, w); n = {k: np.concatenate([np.asarray(o['bough'][k]), np.asarray(w['bough'][k])]) for k in o['bough']}; s = dict(o); s['wood'] = G.join([o['wood'], w['wood']]); s['bough'] = n; s.pop('trunk', None) if 'trunk' in s and not len(s['trunk']['v']) else None; K.save(name, s); print(round(time.time() - t, 1), 's')
