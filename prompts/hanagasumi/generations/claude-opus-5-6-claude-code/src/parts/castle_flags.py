"""Tall cloth banners at the castle gates and along the stairs. They ripple with film time."""
from castle_geo import *
H, WD, NY, NX = 5.0, 1.35, 23, 9
# x, y relative to L.C, z, colour (0 white, 1 indigo, 2 madder)
SPOTS = [(22.4, -47.6, 65.0, 0), (38.6, -46.6, 65.0, 1), (1.0, -48.0, 65.0, 0), (-6.0, -48.0, 65.0, 1), (-13.0, -48.0, 65.0, 0), (-20.0, -48.0, 65.0, 1), (10.8, -34.8, 78.0, 0), (17.0, -35.0, 78.0, 2), (23.2, -34.8, 78.0, 0), (-10.6, -21.6, 92.0, 1), (-2.0, -21.8, 92.0, 0), (5.0, -21.8, 92.0, 2), (12.0, -21.6, 92.0, 0)]
def _wave(t, n, wind):
    """Cloth points of n banners, local to each pole foot: (n, NY, NX, 3)."""
    v, u = np.meshgrid(np.linspace(0, 1, NY), np.linspace(0, 1, NX), indexing='ij'); ph = np.arange(n)[:, None, None] * 1.9; g = .75 + .25 * np.sin(.8 * t + ph * .6); amp = u ** .8 * (.35 + .65 * np.sin(np.pi * np.clip(v * .9 + .1, 0, 1)))
    side = g * amp * (.16 * np.sin(6.2 * v * 1.3 - 3.1 * t + 2.2 * u + ph) + .07 * np.sin(13 * v - 5.3 * t + 4.1 * u + 2 * ph)) + .10 * u * v; pull = WD * u * (1 - .05 * v * (1 + np.sin(2.1 * t + ph + 3 * v))); wx, wy = np.cos(wind)[:, None, None], np.sin(wind)[:, None, None]
    return np.stack([pull * wx - side * wy, pull * wy + side * wx, np.broadcast_to(6.35 - H * v - .05 * u * v, side.shape)], -1)
def banners(W, mt, C, seen):
    S = np.array(SPOTS); P = S[:, :3] + (C[0], C[1], 0); wind = np.radians(18 + 9 * np.sin(np.arange(len(S)) * 2.3)); a = Acc(180); top = P + (0, 0, 6.45); a.tubes(np.stack([P - (0, 0, .4), P + (0, 0, 6.7)], 1), .055, 'woodl', 7); d = np.c_[np.cos(wind), np.sin(wind), 0 * wind]; a.tubes(np.stack([top - d * .06, top + d * (WD + .04)], 1), .022, 'black', 5); a.stamp(_ball(), P + (0, 0, 6.72)); a.boxes(P + (0, 0, .25), (.34, .34, .5), None, 'ashlar', .03); a.emit(W, 'banner_poles', mt)
    for c in range(3):
        k = np.nonzero(S[:, 3] == c)[0]; b = Acc(181 + c); base = P[k][:, None, None]; V = _wave(0.0, len(S), wind)[k] + base; v, u = np.meshgrid(np.linspace(0, H, NY), np.linspace(0, WD, NX), indexing='ij'); G = np.broadcast_to(np.stack([v, u - WD / 2, 0 * v], -1), V.shape); b.add(V, strip_faces(len(k), NY, NX), f'cloth{c}', G.reshape(-1, 3), .5, True); ob = b.emit(W, f'banner{c}', mt)
        def tick(fr, ob=ob, k=k, base=base): ob.data.vertices.foreach_set('co', (_wave(fr['t'], len(S), wind)[k] + base).astype('f4').ravel()); ob.data.update()
        W.tick.append(tick)
def _ball(): a = Acc(182); a.lathe((0, 0, 0), [(.03, -.05), (.09, .02), (.10, .09), (.06, .17), (0, .20)], 'gold', 10); return a
