"""Small sculpting kit. A shape is a function f(x, y, z) that is negative inside, zero on the skin. Edges come out softly rounded, like a casting.

mesh(f, lo, hi, step, tris) gives points, normals and triangles; shade(...) works out how hemmed in each point is;
charts(...) unfolds a mesh into five flat views (top, left, right, front, back) and fills(...) tells where on the model each texel lies,
so a paint job can be written as a function of position too.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator


# ---- joining shapes. k is the radius of the fillet
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def cut(a, b, k=0.02):
    return smax(a, -b, k)


def many(k, *fs):
    out = fs[0]
    for f in fs[1:]:
        out = smin(out, f, k)
    return out


def every(k, *fs):
    out = fs[0]
    for f in fs[1:]:
        out = smax(out, f, k)
    return out


# ---- simple shapes
def rbox(x, y, z, c, h, r=0.02):
    """Box with middle c, half sizes h, edge radius r."""
    q = [np.abs(p - o) - (s - r) for p, o, s in zip((x, y, z), c, h)]
    return np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r


def ell(x, y, z, c, r):
    a = np.sqrt(sum(((p - o) / s) ** 2 for p, o, s in zip((x, y, z), c, r)))
    b = np.sqrt(sum(((p - o) / s ** 2) ** 2 for p, o, s in zip((x, y, z), c, r)))
    return a * (a - 1) / np.maximum(b, 1e-6)


def rod(x, y, z, a, b, r0, r1=None):
    """A bar from a to b with round ends, r0 thick at a and r1 at b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / max(float(d @ d), 1e-12), 0, 1)
    r = r0 if r1 is None else r0 + (r1 - r0) * t
    return np.sqrt((x - a[0] - t * d[0]) ** 2 + (y - a[1] - t * d[1]) ** 2 + (z - a[2] - t * d[2]) ** 2) - r


def path(x, y, z, pts, r, k=0.01):
    """A bent bar. r: one radius, or one per point."""
    rs = r if np.ndim(r) else [r] * len(pts)
    return many(k, *[rod(x, y, z, a, b, p, q) for a, b, p, q in zip(pts, pts[1:], rs, rs[1:])])


def disc(x, y, z, c, r, half, axis="x", e=0.01):
    """A cylinder of radius r lying along an axis, edge radius e."""
    p = {"x": (y - c[1], z - c[2], x - c[0]), "y": (x - c[0], z - c[2], y - c[1]), "z": (x - c[0], y - c[1], z - c[2])}[axis]
    q0, q1 = np.sqrt(p[0] ** 2 + p[1] ** 2) - (r - e), np.abs(p[2]) - (half - e)
    return np.sqrt(np.maximum(q0, 0) ** 2 + np.maximum(q1, 0) ** 2) + np.minimum(np.maximum(q0, q1), 0) - e


def turn(x, y, z, c, deg, axis="x"):
    """The same point as seen by something turned by deg about c."""
    a = np.radians(deg)
    s, k = np.sin(a), np.cos(a)
    p = [x - c[0], y - c[1], z - c[2]]
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    p[i], p[j] = k * p[i] + s * p[j], -s * p[i] + k * p[j]
    return p[0] + c[0], p[1] + c[1], p[2] + c[2]


def curve(pts):
    """Smooth line through (where, value) pairs, flat beyond the ends."""
    p = np.array(sorted(pts), float)
    f = PchipInterpolator(p[:, 0], p[:, 1])
    return lambda t: f(np.clip(t, p[0, 0], p[-1, 0]))


def bump(t, mid, wide):
    return np.exp(-((t - mid) / wide) ** 2)


def poly(u, v, pts):
    """Signed distance to a flat outline given as (u, v) corners."""
    d, s = np.full(np.broadcast(u, v).shape, 1e9), np.ones(np.broadcast(u, v).shape)
    for (ax, ay), (bx, by) in zip(pts, pts[-1:] + pts[:-1]):
        ex, ey, wx, wy = bx - ax, by - ay, u - ax, v - ay
        t = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1, c2, c3 = v >= ay, v < by, ex * wy > ey * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)


def line(u, v, pts, closed=False):
    """Distance to a bent line."""
    d = np.full(np.broadcast(u, v).shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + (pts[:1] if closed else [])):
        ex, ey = bx - ax, by - ay
        t = np.clip(((u - ax) * ex + (v - ay) * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(u - ax - ex * t, v - ay - ey * t))
    return d


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- from function to mesh
def slope(f, p, e):
    g = np.stack([f(*(p + e * np.eye(3)[k]).T) - f(*(p - e * np.eye(3)[k]).T) for k in range(3)], 1) / (2 * e)
    return g


def mesh(f, lo, hi, step, tris=None, settle=3):
    from skimage.measure import marching_cubes
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.maximum(4, np.ceil((hi - lo) / step).astype(int) + 1)
    ax = [lo[k] + np.arange(n[k]) * step for k in range(3)]
    g = np.empty(n, np.float32)
    for i in range(0, n[0], 32):  # in slabs, to stay small
        X, Y, Z = np.meshgrid(ax[0][i:i + 32], ax[1], ax[2], indexing="ij")
        g[i:i + 32] = f(X, Y, Z)
    if g.min() >= 0 or g.max() <= 0:
        raise ValueError(f"nothing to mesh: {g.min():.3f} to {g.max():.3f}")
    edge = min(g[0].min(), g[-1].min(), g[:, 0].min(), g[:, -1].min(), g[:, :, 0].min(), g[:, :, -1].min())
    if edge < 0:
        print(f"    warning: the shape is cut off by its box ({edge:.3f})")
    v, t, _, _ = marching_cubes(g, 0, spacing=(step,) * 3, gradient_direction="ascent")
    v = v + lo
    if tris and len(t) > tris:
        import fast_simplification
        v, t = fast_simplification.simplify(v.astype(np.float32), t.astype(np.int32), target_reduction=1 - tris / len(t), agg=4)
        v = v.astype(float)
    for _ in range(settle):  # bring the corners back onto the true skin
        s = slope(f, v, step * 0.25)
        m = (s * s).sum(1)
        v = v - s * np.clip(f(*v.T) / np.maximum(m, 0.2), -step, step)[:, None]
    s = slope(f, v, step * 0.45)
    nrm = s / np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    a, b, c = (v[t[:, k]] for k in range(3))
    fn = np.cross(b - a, c - a)
    if (fn * nrm[t].mean(1)).sum() < 0:
        t = t[:, ::-1]
    keep = np.linalg.norm(fn, axis=1) > 1e-12
    return v, nrm, t[keep]


def shade(f, v, n, reach=0.25, steps=6, strength=1.0):
    """1 in the open, towards 0 in crevices."""
    occ, w = np.zeros(len(v)), 0.0
    for i in range(1, steps + 1):
        d = reach * (i / steps) ** 1.5
        k = 0.75 ** i
        occ += k * np.clip((d - f(*(v + n * d).T)) / d, 0, 1)
        w += k
    return np.clip(1 - strength * occ / w, 0.04, 1)


# ---- flat views for painting
VIEWS = ("top", "left", "right", "front", "back")


def charts(v, n, t, flat=None):
    """Splits the mesh along where it stops facing a view. flat: which triangles have no picture at all. Returns points' source index, view of each point, triangles."""
    a, b, c = (v[t[:, k]] for k in range(3))
    fn = n[t].mean(1) * 0.5 + np.cross(b - a, c - a) / np.maximum(np.linalg.norm(np.cross(b - a, c - a), axis=1, keepdims=True), 1e-12) * 0.5
    # looking at: top +y, left -x, right +x, front -z, back +z
    score = np.stack([fn[:, 1] * 1.12, -fn[:, 0], fn[:, 0], -fn[:, 2], fn[:, 2]], 1)
    view = score.argmax(1)
    view[fn[:, 1] < -0.75] = 5  # underneath
    if flat is not None:
        view[flat] = 5
    key = t.astype(np.int64) * 6 + view[:, None]
    u, back = np.unique(key, return_inverse=True)
    return u // 6, (u % 6).astype(int), back.reshape(-1, 3)


def flatten(view, p):
    """Where a point lies in its view: along, up, in model units. Every view is the right way round for someone looking at it."""
    x, y, z = p.T
    along = np.select([view == 0, view == 1, view == 2, view == 3, view == 4], [-z, z, -z, -x, x], 0.0)
    up = np.where(view == 0, -x, y)
    return along, up


def fills(uv, t, p, w, h):
    """For each texel: where on the model it lies (w x h x 3) and whether it is covered. uv in texels."""
    out, hit = np.zeros((h, w, 3), np.float32), np.zeros((h, w), bool)
    for tri in t:
        a, b, c = uv[tri]
        lo, hi = np.floor(np.minimum(np.minimum(a, b), c)).astype(int), np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        x0, y0, x1, y1 = max(lo[0] - 1, 0), max(lo[1] - 1, 0), min(hi[0] + 1, w - 1), min(hi[1] + 1, h - 1)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        l0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l2 = 1 - l0 - l1
        m = (l0 > -0.02) & (l1 > -0.02) & (l2 > -0.02)
        if not m.any():
            continue
        q = l0[m][:, None] * p[tri[0]] + l1[m][:, None] * p[tri[1]] + l2[m][:, None] * p[tri[2]]
        out[Y[m].astype(int), X[m].astype(int)] = q
        hit[Y[m].astype(int), X[m].astype(int)] = True
    return out, hit


def spread(img, hit, px=8):
    """Grows the painted area outwards a few texels so small copies of the picture have no dark seams."""
    img, hit = img.copy(), hit.copy()
    for _ in range(px):
        tot, cnt = np.zeros_like(img), np.zeros(hit.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            r = np.roll(hit, (dy, dx), (0, 1))
            tot += np.roll(img, (dy, dx), (0, 1)) * r[..., None]
            cnt += r
        new = ~hit & (cnt > 0)
        img[new] = tot[new] / cnt[new][:, None]
        hit |= new
    return img


def lin(c):
    c = c.lstrip("#")
    v = np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


def crisp(v, n, t):
    """Hard corners for things cut from a flat sheet, such as letters: faces looking straight along an axis get exactly that normal."""
    src, view, t = charts(v, n, t)
    a, b, c = (v[src][t[:, k]] for k in range(3))
    fn = np.cross(b - a, c - a)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    m = n[src].copy()
    ax = np.array([(0, 1, 0), (-1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1), (0, -1, 0)], float)
    flat = np.zeros((len(src), 2))
    np.add.at(flat, t.ravel(), np.stack([((fn * ax[view[t[:, 0]]]).sum(1) > 0.97).repeat(3), np.ones(len(t) * 3)], 1))
    on = flat[:, 0] / np.maximum(flat[:, 1], 1) > 0.5
    m[on] = ax[view[on]]
    return src, m, t


# ---- noise, for hair, fur patterns and wear
def noise3(x, y, z, seed=0):
    xi, yi, zi = (np.floor(a).astype(np.int64) for a in (x, y, z))
    xf, yf, zf = x - xi, y - yi, z - zi
    s = lambda t: t * t * (3 - 2 * t)  # noqa: E731
    u, v, w = s(xf), s(yf), s(zf)

    def h(a, b, c):
        n = (a * 374761393 + b * 668265263 + c * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

    m = lambda a, b, t: a + (b - a) * t  # noqa: E731
    return m(m(m(h(xi, yi, zi), h(xi + 1, yi, zi), u), m(h(xi, yi + 1, zi), h(xi + 1, yi + 1, zi), u), v),
             m(m(h(xi, yi, zi + 1), h(xi + 1, yi, zi + 1), u), m(h(xi, yi + 1, zi + 1), h(xi + 1, yi + 1, zi + 1), u), v), w) * 2 - 1
