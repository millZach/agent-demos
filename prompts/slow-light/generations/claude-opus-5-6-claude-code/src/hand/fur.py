"""What is laid over the finished hand while it is loaded, without building it again: the muscles of the forearm, light and dark places of the coat, and the long guard hairs that break its outline. Plain numpy; p = place in the resting hand in cm (hand/solver.py): x towards the inner stout thumb, y out of the back, z along the fingers, elbow at -59."""
import numpy as np
A = lambda *v: np.array(v, "f4")
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bell(x, m, w): return np.exp(-((x - m) / w) ** 2)
def soft(p, size, seed=0.):
    """Smooth chance between about 0 and 1 over places of this size in cm."""
    q = p / size; r = np.random.default_rng(int(seed * 7) + 11); s = np.zeros(len(p), "f4")
    for _ in range(7): d = r.normal(size=3); d *= r.uniform(1.6, 3.4) / np.linalg.norm(d); s += np.sin(q @ d.astype("f4") + r.uniform(0, 6.283))
    return .5 + s * .19
def chance(c, k=0): q = np.sin(c @ A(127.1, 311.7, 74.7) + k * 17.17) * 43758.5453; return (q - np.floor(q)).astype("f4")
# ---------------------------------------------------------------- the shape under the coat
WET = dict(k=.5, to=-33.)
def muscle(p, k=1., to=-41.):
    """A belly in the upper half, a waist above the wrist, two tendons on the back of the wrist and the end of the outer arm bone. Nothing changes under the bracelet and at the elbow, where the alien's body begins. k: how strong, to: from where on it is full (WET: the copy in the water, where the sun runs along the arm and every hollow behind the elbow turns into a dark ring)."""
    p = np.asarray(p, "f4"); x, y, z = p.T; r = np.maximum(np.hypot(x, y), 1e-3); c, s = x / r, y / r; on = k * step(-46.5, to, z) * step(-7.2, -9.4, z); o = np.zeros(len(p), "f4")
    o += .95 * np.exp(-((z + 34.5) / 8.0) ** 2) * np.clip(.25 + .75 * (c * .93 + s * .37), 0, 1) ** 1.5                     # the round muscle on the inner side
    o += .80 * np.exp(-((z + 31.0) / 8.5) ** 2) * np.clip(.15 + .85 * (-c * .80 - s * .60), 0, 1) ** 1.4                    # the long ones underneath and outside
    o += .34 * np.exp(-((z + 29.5) / 9.0) ** 2) * bell(np.arctan2(y, x), 1.95, .42)                                        # a strap along the back
    o -= .34 * bell(z, -14.5, 5.2) * (.65 + .35 * np.abs(c)); o -= .13 * bell(np.arctan2(y, x), 1.35, .16) * bell(z, -30., 11.)      # waist, and the furrow between the two muscles on the back
    for at, w, h in ((.62, .27, .20), (-.52, .24, .17)): o += h * np.exp(-((x - at - .018 * (z + 8.)) / w) ** 2) * (y > 0) * step(-26., -13., z)
    o += .33 * np.exp(-(((x + 1.62) / 1.15) ** 2 + ((y - 1.12) / 1.15) ** 2 + ((z + 10.4) / 2.3) ** 2)); return p + (o * on / r)[:, None] * np.stack([x, y, np.zeros_like(x)], 1)
# ---------------------------------------------------------------- colour
def shade(p):
    """(how bright the hair is against the coat of the upper arm, how pale, how dusty): full on the forearm, darker on wrist and back of the hand, a dark line along the outer edge, paler on the inner side, worn and dusty places."""
    x, y, z = np.asarray(p, "f4").T; r = np.maximum(np.hypot(x, y), 1e-3); arm = step(-3., -8., z); q = np.asarray(p, "f4") * A(1, 1, .36); n1, n2, n3 = soft(q, 3.0, 1), soft(q, 1.2, 2), soft(p, 6.5, 3); a = np.arctan2(y, x) + .30 * (n1 - .5); t = np.abs((a - 2.62 + np.pi) % (2 * np.pi) - np.pi)          # 2.62 = outer edge, a little on the back
    line = np.exp(-(t / .36) ** 2) * step(-10., -19., z) * (.72 + .5 * (n3 - .5)); inner = np.clip(x / r, 0, 1) ** 1.5 * arm; b = .50 + .24 * step(1.5, -5., z) + .26 * step(-5., -15., z); b = b * (1 - .50 * line) * (1 + .16 * inner) * (.87 + .26 * n1) * (.94 + .12 * n2)
    worn = step(.50, 1.0, soft(q, 4.2, 4)) * step(-7., -14., z); dust = step(.45, 1.0, soft(q, 5.0, 5)) * (.75 + .25 * n2) * (.35 + .65 * arm); return b.astype("f4"), (.12 * inner + .18 * worn).astype("f4"), (.26 * dust).astype("f4")          # broad and soft, drawn out along the muscles: small patches look like lichen on bark
# ---------------------------------------------------------------- guard hairs
def guards(v, z, z_from=None, per=15., seed=3):
    """Long hairs on the forearm that stand off a little, in uneven tufts, 15 mm at the elbow and 6 mm at the bracelet. v: the resting skin, z: the hand's file. -> (triangles, u, v, h) for flesh.Coat, tone, radius, root places"""
    tri = z["coat/tri"]; R = v[tri[:, 0]]; low = -51.5 if z_from is None else z_from; rng = np.random.default_rng(seed); ok = np.where((R[:, 2] < -6.6) & (R[:, 2] > low))[0]
    if not len(ok): return None
    cell = np.floor(R[ok] / A(1.05, 1.05, 1.7) + .8 * np.stack([soft(R[ok], 1.6, q) for q in (21, 22, 23)], 1)); many, long_, lean = chance(cell, 1), chance(cell, 2), chance(cell, 3); area = 2 * np.pi * np.interp(R[ok, 2], [-50, -12, -6], [4.7, 2.35, 2.35]); want = per * (.25 + 1.5 * many) * area; edge = np.arange(-52., -5.9, 1.); have = np.interp(R[ok, 2], edge[:-1] + .5, np.histogram(R[ok, 2], edge)[0].astype(float)); pick = rng.random(len(ok)) < want / np.maximum(have, 1); j = ok[pick]; long_, lean = long_[pick], lean[pick]; R = R[j]; n = len(j)
    a, b, c = (v[tri[j, k]] for k in range(3)); e1, e2 = b - a, c - a; u, w = z["coat/u"][j].astype("f4"), z["coat/v"][j].astype("f4"); unit = lambda q: q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); N = unit(np.cross(e1, e2)); d = unit((u[:, -1] - u[:, 0])[:, None] * e1 + (w[:, -1] - w[:, 0])[:, None] * e2); side = np.cross(N, d)
    L = np.interp(R[:, 2], [-50, -34, -14, -6.6], [1.5, 1.35, .85, .55]) * (.62 + .62 * long_) * rng.uniform(.8, 1.15, n); tilt = (lean - .5) * .9 + rng.normal(0, .13, n); up = rng.uniform(.80, 1.20, n) * (.75 + .5 * long_); t = np.linspace(0, 1, 5, dtype="f4")[None]; go = L[:, None] * (.74 * t + .20 * t * t); rise = L[:, None] * up[:, None] * (.66 * t - .33 * t * t); D = go[..., None] * (np.cos(tilt)[:, None, None] * d[:, None] + np.sin(tilt)[:, None, None] * side[:, None])
    g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1); q1, q2 = np.einsum("nkj,nj->nk", D, e1), np.einsum("nkj,nj->nk", D, e2); det = np.maximum(g11 * g22 - g12 * g12, 1e-12)[:, None]; U = (q1 * g22[:, None] - q2 * g12[:, None]) / det + u[:, :1]; W = (q2 * g11[:, None] - q1 * g12[:, None]) / det + w[:, :1]
    rad = np.array([.0074, .0070, .0060, .0040, .0012])[None] * rng.uniform(.8, 1.25, (n, 1)); return (tri[j], U, W, rise - .012), rng.random(n).astype("f4"), rad.astype("f4"), R
