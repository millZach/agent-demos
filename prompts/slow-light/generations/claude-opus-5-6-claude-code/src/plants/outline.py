"""Does anything of ours stand in the outline of the hero's head? System Python, on the farm:   python plants/outline.py [seconds from, to]
Projects the hero's head and ears (giant/api.py, each part at its own moment) and every plant that looks taller than the ground cover through the film's camera, ten times a second.
Says for every plant of tex/plants.npz how close it comes (picture points at 1920 wide). plants/clear.py uses the same masks to plant nothing tall behind the head."""
import sys, pathlib, math; ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "take")]
import numpy as np, cv2
K, ROOM, TALL_PX = 4, 60, 36                                          # the masks are a quarter of 1920 x 1080; room to keep round the head (px at 1920); ground cover: everything that looks lower than this
def camera(t):
    import path
    M = np.array(path.matrix(t), float); return M[:3, 3], M[:3, :3]
def onto(P, cam):
    """World points to the picture at 1920 x 1080: x, y, depth."""
    q = (np.asarray(P, float) - cam[0]) @ cam[1]; z = -q[..., 2]; k = 960 / np.where(np.abs(z) < 1e-6, 1e-6, z); return np.stack([960 + q[..., 0] * k, 540 - q[..., 1] * k, z], -1)
def heads(T, name="hero", whole=False):
    """The head and the ears of a giant (or all of it), as filled masks, one per moment."""
    from giant import api as G
    g = G.load(name, light=True, make=False); own = [i for i, b in enumerate(g.bones) if b in ("head", "jaw") or b[:3] in ("lip", "eye", "lid", "ear")]; on = (np.isin(g.W, own) * g.w).sum(1) > .5; F = g.F if whole else g.F[on[g.F].all(1)]; o = []
    for t in T:
        cam = camera(t); te = G.moments(g, t, cam[0], "seen"); m = np.zeros((1080 // K, 1920 // K), np.uint8)
        for V, f in ((g.shape(te), F), (g.ear("L", te), g.z["earL_F"]), (g.ear("R", te), g.z["earR_F"])):
            p = onto(V, cam); q = np.clip(np.round(p[f][..., :2] / K * 16), -2 ** 20, 2 ** 20).astype(np.int32)[(p[f][..., 2] > .3).all(1)]
            for a in q: cv2.fillConvexPoly(m, a, 255, shift=4)
        o.append(m)
    return np.array(o)
def outline(kind, i, size, P, turn):
    """World points that stand for one plant: foot to top, and as wide as it is. P: foot."""
    from plants import sail
    if kind == "tall": p = sail.TALL[i]; H, W, st = p["H"], max(p["W"]), p["stalk"]; h = np.concatenate([np.linspace(0, st * .985, 14), st + H * np.linspace(-.06, 1.0, 12)]); w = np.concatenate([np.full(14, .10), W * np.sin(np.linspace(.35, math.pi, 12)) ** .8])
    else: T = dict(knee=1.0, scribe=2.6, horn=2.4, jack=.9, trembler=.8, tuner=.7)[kind]; h = np.linspace(0, T, 9); w = np.full(9, dict(knee=.32, scribe=1.0, horn=.8, jack=.5, trembler=.5, tuner=.4)[kind])
    return P, h * size, w * size
def near(masks, T, z, skip=(("tall", 0),), least=TALL_PX, reach=160):
    """For every plant that ever looks taller than the ground cover and comes within reach of the head: kind, number, closest it gets (px), when, how tall it looks."""
    D = [cv2.distanceTransform(255 - m, cv2.DIST_L2, 5) * K if m.any() else np.full(m.shape, 9e3) for m in masks]; o = {}
    for kind in ("tall", "horn", "scribe", "knee", "jack", "trembler", "tuner"):
        at, size, var, turn = z[kind + "_at"], z[kind + "_size"], z[kind + "_kind"].astype(int), z[kind + "_turn"]
        for d, t in zip(D, T):
            cam = camera(t); r = np.linalg.norm(at - cam[0], axis=1); big = dict(tall=12.5, horn=2.6, scribe=3.0, knee=1.1, jack=1.0, trembler=.9, tuner=.8)[kind]; q = np.flatnonzero(960 * big * size / r > least); foot = onto(at[q], cam); q = q[(foot[:, 2] > 1) & (np.abs(foot[:, 0] - 960) < 1300)]
            for i in q:
                P, h, w = outline(kind, var[i], size[i], at[i], turn[i]); c = onto(P + h[:, None] * np.array([[0, 0, 1.0]]), cam); k = 960 / np.maximum(c[:, 2], .1); u = c[:, 0][:, None] + (w * k)[:, None] * np.linspace(-1, 1, 5); v = np.repeat(c[:, 1][:, None], 5, 1); ok = (u > 0) & (u < 1919) & (v > 0) & (v < 1079)
                if not ok.any(): continue
                e = d[(v[ok] / K).astype(int), (u[ok] / K).astype(int)].min(); high = c[0, 1] - c[-1, 1]
                if high <= least or e >= reach or (kind, i) in skip: continue
                b = o.setdefault((kind, i), [9e9, 0, 0, None, None, 0])
                if e < b[0]: b[:3] = float(e), float(t), float(high)
                if e < ROOM: b[3], b[4], b[5] = b[3] if b[3] is not None else float(t), float(t), b[5] + 1
    return o
def grown(masks, room): k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(room / K) + 1,) * 2); return np.array([cv2.dilate(m, k) for m in masks])
class Head:
    """For clear.py: may a tall thing stand here? room: picture points round the head."""
    def __init__(s, T, masks, room=ROOM + 18): s.T, s.M, s.cams, s.on = T, grown(masks, room) > 0, [camera(t) for t in T], True
    def _hit(s, x, y, h, top, wide, since=0.0, until=99.0):
        """For each moment between since and until: which of these things show within reach of the head, and how far they are from the eye."""
        up = np.linspace(0, 1, 26); side = np.linspace(-1, 1, 5); top, wide = np.broadcast_to(top, len(x)), np.broadcast_to(wide, len(x)); P = np.stack([np.repeat(x[:, None], 26, 1), np.repeat(y[:, None], 26, 1), h[:, None] + top[:, None] * up], -1)
        for t, m, cam in zip(s.T, s.M, s.cams):
            if t < since - 1e-6 or t > until: continue
            c = onto(P, cam); k = 960 / np.maximum(c[..., 2], .1); u = c[..., 0, None] + (wide[:, None] * np.where(up > .62, 1, .1) * k)[..., None] * side; v = np.broadcast_to(c[..., 1, None], u.shape); ok = (u > 0) & (u < 1919) & (v > 0) & (v < 1079) & (c[..., 2, None] > 1); hit = np.zeros(u.shape, bool); hit[ok] = m[(v[ok] / K).astype(int), (u[ok] / K).astype(int)]; yield hit.any((1, 2)), np.maximum(c[:, 0, 2], .1)
    def hides(s, x, y, h, top, wide, since=0.0, until=99.0):
        """True where something from the ground h up to h + top, wide to both sides, would show within reach of the hero's head at any moment."""
        bad = np.zeros(len(x), bool)
        if s.on and len(x):
            for b, _ in s._hit(x, y, h, top, wide, since, until): bad |= b
        return bad
    def limit(s, x, y, h, top, wide):
        """How tall things may be there, m, so that behind the head they look no taller than the ground cover."""
        o = np.full(len(x), 99.0)
        for b, r in s._hit(x, y, h, top, wide): o = np.where(b, np.minimum(o, .94 * TALL_PX * r / 960), o)
        return o
if __name__ == "__main__":
    a = [float(q) for q in sys.argv[1:3]] or [0, 9.0]; T = np.arange(a[0], a[1] + .05, .1); M = heads(T); z = np.load(ROOT / "tex" / "plants.npz"); box = lambda m: (lambda y, x: (x.min() * K, y.min() * K, x.max() * K, y.max() * K) if len(x) else None)(*np.nonzero(m)); print("the head in the picture:", *(f"{t:.1f} s {box(m)}" for t, m in zip(T[::5], M[::5])), sep="\n  "); o = near(M, T, z)
    print(f"\nplants that look taller than {TALL_PX} px and come within 160 px of the head or the ears, {a[0]:.0f} to {a[1]:.0f} s:")
    for (k, i), (e, t, h, t0, t1, n) in sorted(o.items(), key=lambda q: (q[0][0], q[1][0])): print(f"  {k} {i} at {z[k + '_at'][i].round(2)} variant {int(z[k + '_kind'][i])} size {z[k + '_size'][i]:.2f}: {e:.0f} px at {t:.1f} s, looks {h:.0f} px tall{f'   <<< too close from {t0:.1f} to {t1:.1f} s, {n} of {len(T)} moments' if e < ROOM else ''}")
    print("too close:", sum(q[0] < ROOM for q in o.values()))
