"""Ten woven mats. Real strands, over two and under two (twill), with dyed strands that make a pattern of scales and ripples."""
import math
import numpy as np
from geo import Geo, rng, hashnoise

C = (0, 1.85)
SEATS = [(1.85 * math.cos(math.radians(-90 + 36 * k)), 1.85 + 1.85 * math.sin(math.radians(-90 + 36 * k)), math.radians(36 * k)) for k in range(10)]     # x, y, turn: the mat's own +y looks at the middle


def dye(kind, x, y):
    """0 = plain straw, above 0 = a dyed strand. x, y in metres on the mat; our own scales, petals and ripples."""
    if kind == 0:                                       # rows of butterfly scales with a border of ripples
        p, q = .170, .119; j = np.floor(y / q + .5); u = ((x / p + .5 * (j % 2) + .5) % 1 - .5) * 2; v = (y / q + .5) - j; v = np.where((v > .5) & (np.abs(u) > 2 * (1 - v)), v, v)      # scales in rows, each a pointed arch with a small eye
        arch = np.abs(u) ** 1.7 * .62 + v; edge = np.abs(arch - .80); eye = np.hypot(u * p / 2, (v - .34) * q); a = np.where(edge < .095, .52, np.where(eye < .010, .80, np.where((eye > .0185) & (eye < .0285), .12, 0)))
    elif kind == 1:                                     # rings of a drop in water, meeting
        p = .30; u = (x + p / 2) % p - p / 2; v = (y + p / 2) % p - p / 2; d = np.hypot(u, v) / p; a = ((d * 9.0) % 2 < .75) * np.where(d < .52, .4 + .5 * ((d * 4.5).astype(int) % 2), 0)
    elif kind == 2:                                     # six-petal flowers
        p = .20; j = np.floor(y / (p * .866)); u = ((x / p + .5 * (j % 2)) % 1 - .5) * p; v = (y - (j + .5) * p * .866); q = np.arctan2(v, u); d = np.hypot(u, v) / p; e = .19 + .19 * np.abs(np.cos(3 * q)); a = (np.abs(d - e) < .045) * .5 + (d < .07) * .9
    else:                                               # long bands
        a = ((x / .19) % 1 < .16) * .3 + ((x / .19 + .5) % 1 < .07) * .8
    return a


def mat(kind, W, H, pitch, seed, across=3, per=2, fray=.035):
    """W x H metres, strands every `pitch`. Middle at the origin, top about z = .006."""
    g = Geo(); r = rng(30, seed); nx, ny = int(W / pitch), int(H / pitch); th = .00135 * pitch / .0075; hw = pitch * .47
    lift = lambda x, y: .0022 + .0035 * np.clip(hashnoise(x * 2.3 + seed, 41 + seed) * hashnoise(y * 2.1 + 5 + seed, 42 + seed), -.3, 1) + .010 * np.clip((np.abs(x) / (W / 2) - .94) / .06, 0, 1)**2 * (hashnoise(y * 3 + np.sign(x) * 9, 43 + seed) + .6).clip(0) + .010 * np.clip((np.abs(y) / (H / 2) - .95) / .05, 0, 1)**2 * (hashnoise(x * 3 + np.sign(y) * 9, 44 + seed) + .6).clip(0)
    for d in (0, 1):                                    # 0: strands along y, 1: along x
        n, m, A, Lh = (nx, ny, W, H) if d == 0 else (ny, nx, H, W); c = (np.arange(n) - (n - 1) / 2) * pitch + r.normal(0, .00028, n); k = np.arange(m * per + 1) / per - .5 ; t = (k - (m - 1) / 2) * pitch; e = r.uniform(.2, 1, (n, 2)) * fray; t = np.broadcast_to(t, (n, len(t))).copy(); t[:, 0] -= e[:, 0] * .5; t[:, -1] += e[:, 1] * .5
        i = np.arange(n)[:, None]; ph = ((k[None] + (i if d == 0 else -i + 0) + (0 if d == 0 else 0)) % 4)                 # twill: two over, two under
        if d == 0: up = np.where(((np.floor(k[None] + .5) - i) % 4) < 2, 1.0, -1.0)
        else: up = np.where(((i - np.floor(k[None] + .5)) % 4) < 2, -1.0, 1.0)
        up = up.astype(float); sm = up.copy(); sm[:, 1:-1] = (up[:, :-2] + 2 * up[:, 1:-1] + up[:, 2:]) / 4; wob = .0005 * hashnoise(t * 7 + i * 3.3, 45 + d); cc = c[:, None] + wob; x, y = (cc, t) if d == 0 else (t, cc)
        z = lift(x, y) + th * 1.55 + sm * th; w = hw * r.uniform(.84, 1.06, (n, 1)); q = np.linspace(-1, 1, across); V = np.empty(x.shape + (across, 3)); a, b = (0, 1) if d == 0 else (1, 0)
        V[..., a] = cc[..., None] + w[..., None] * q; V[..., b] = t[..., None]; V[..., 2] = z[..., None] - (np.abs(q)**2.6) * th * .55; jf = np.floor((k[1:] + k[:-1]) / 2 + .5); tc = np.broadcast_to((jf - (m - 1) / 2) * pitch, (n, len(jf))); cx, cy = (np.broadcast_to(c[:, None], tc.shape), tc) if d == 0 else (tc, np.broadcast_to(c[:, None], tc.shape)); tint = dye(kind, cx, cy) * (1 if kind != 3 else d == 0); rnd = r.random((n, 1)); col = 0 * x        # one colour for each crossing, kept on the faces
        sh = V.shape[:3]
        st = np.stack([np.broadcast_to(q, sh), np.broadcast_to(t[..., None] + i[..., None] * 3.1, sh), np.broadcast_to(rnd[..., None], sh)], -1); wear = np.clip(1 - np.hypot(x / (W * .32), (y + H * .06) / (H * .34)), 0, 1)
        g.grid(V, st, np.stack([np.broadcast_to(col[..., None], sh), np.broadcast_to((.5 - sm * .5)[..., None] * .8 + np.abs(q) * .2, sh), np.broadcast_to(wear[..., None], sh)], -1), 0, face=np.broadcast_to(tint[..., None], sh[:1] + (sh[1] - 1, sh[2] - 1)))
    for sx in (-1, 1):                                  # a folded edge strip, sewn down
        y = np.linspace(-H / 2, H / 2, int(H / .012)); q = np.linspace(-1, 1, 5); x = sx * (W / 2 - .004 + .001 * hashnoise(y * 9, 46)); V = np.stack([x[:, None] + q * .013, np.broadcast_to(y[:, None], (len(y), 5)), lift(x, y)[:, None] + .0062 - .0035 * q**2], -1)
        st = np.stack([np.broadcast_to(q, V.shape[:2]), np.broadcast_to(y[:, None], V.shape[:2]), np.full(V.shape[:2], .4)], -1); mk = np.stack([np.full(V.shape[:2], .35), np.zeros(V.shape[:2]), np.full(V.shape[:2], .3)], -1); g.grid(V, st, mk, 0, face=.35)
    return g


# seat -> pattern, width, length, straw
PLAN = {0: (0, 1.02, 1.16, "straw"), 1: (1, .86, .92, "straw_red"), 9: (2, .86, .92, "straw_green"), 2: (3, .84, .90, "straw"), 8: (0, .84, .90, "straw_red"), 3: (2, .84, .90, "straw_red"), 7: (1, .84, .90, "straw"), 4: (0, .84, .90, "straw_green"), 6: (3, .84, .90, "straw_red"), 5: (2, .90, .92, "straw")}


def build(m, coll, fine=1.0):
    pos = {}
    for k, (kind, W, H, s) in PLAN.items():
        x, y, a = SEATS[k]; r = rng(31, k); near = k == 0
        g = mat(kind, W, H, .0089 / min(fine, 1) if near else (.0152 if k in (1, 9, 4, 5, 6) else .0175), k, 3, 2 if near else 1); o = g.obj(f"maloca_mat_{k}", [m[s]], coll)
        if k:
            x, y, a = x + r.normal(0, .015), y + r.normal(0, .015), a + r.normal(0, .05)
        else:
            y = .16
        o.location = (x, y, .0015); o.rotation_euler = (0, 0, a if k else .012); pos[o.name] = [round(x, 3), round(y, 3), round(math.degrees(o.rotation_euler[2]), 1), W, H]
    return pos
