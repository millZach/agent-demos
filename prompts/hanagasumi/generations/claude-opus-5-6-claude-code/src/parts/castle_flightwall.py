"""Stone sides of the castle stair flights, made with the terrain part's own fitted stones and material (terrain_lib, terrain_mat), and with the same rule for detail as terrain_stone.hill_walls, so they read as one piece of masonry with the hill."""
import math
from kit import *
from terrain_lib import Pile, fitted, carve, slab, sheet, put, near, seen, facing
import terrain_mat as MT
def under(s, n, d):
    """Stones cut off along the line n.p = d, as a mason would dress them. Those whose middle lies past the line keep their lower part: Stones.cut would drop them and leave holes under the coping."""
    t = np.array([-n[1], n[0]]); a, b = np.meshgrid(np.linspace(.06, .7, 9), np.linspace(-.6, .6, 13)); h = s.c @ n - d; dn, dt = a.ravel(), b.ravel(); mv = np.maximum(h, 0)[:, None, None] * -n + (-dn[:, None] * n + dt[:, None] * t)[None]
    room = np.minimum((s.d[:, None] - np.einsum('nqj,nkj->nqk', mv, s.nrm)).min(2), dn[None]); j = room.argmax(1); i = np.arange(len(j)); far = h > -.12; mv = np.where(far[:, None], mv[i, j], 0.0); ok = ~far | (room[i, j] > .05)
    q = s.pick(ok); mv = mv[ok]; q.d = q.d - np.einsum('nj,nkj->nk', mv, q.nrm); q.c = q.c + mv; return q.cut(n, d)
def flightwalls(W, flights):
    C = np.array([float(L.C[0]), float(L.C[1])]); light = near(W, [[*C, 70]])[0] > 140 or not seen(W, [[*C, 74]], 45)[0]; big = 1.5 if light else 1.0; wall, back, cap = Pile(), Pile(), Pile()
    def face(A, t, o, Ln, zb, z0, m, zt, ext, seed, bat=.5):
        """Fitted wall from plan point A along t for Ln metres, looking along o. Its top climbs from z0 with slope m up to zt; ext = 1 where that end is a corner whose other face batters too."""
        A, t, o = (np.asarray(q, float) for q in (A, t, o)); H = zt - zb; s = fitted(seed, Ln, H, 1.02 * big, .76 * big, small=.12, grow=.30, jit=.3)
        if m: k = math.hypot(m, 1.0); s = under(s, np.array([-m / k, 1 / k]), (z0 - zb) / k)
        def place(u, v, w): f = bat * (1 - np.clip(v / H, 0, 1)) ** 1.8; x = u + ext[1] * f * u / Ln - ext[0] * f * (1 - u / Ln); r = f + w; return np.c_[C[0] + A[0] + t[0] * x + o[0] * r, C[1] + A[1] + t[1] * x + o[1] * r, zb + v]
        cp = place(s.c[:, 0], s.c[:, 1], 0.0); turned = facing(W, cp, np.broadcast_to([*o, 0.0], cp.shape), .12); fine = turned & (near(W, cp) < 125) & seen(W, cp, 1.0)
        for part, lt in ((fine, light), (turned & ~fine, True)):
            if part.any(): V, Q, F, a_ = carve(s.pick(part), gap=.025, M=7 if lt else 10, rings=(1, 1) if lt else (1, 1, .9), bulge=.03, rough=.035, step=.05, tilt=.05, edge=.05); wall.add(place(V[:, 0], V[:, 1], V[:, 2]), Q, F, a_)
        nu, nv = 25, 8; u, q = np.meshgrid(np.linspace(0, Ln, nu), np.linspace(0, 1, nv)); top = np.minimum(z0 + m * u, zt) - zb - .06; back.add(place(u.ravel(), (q * top).ravel(), np.full(u.size, -.2)), sheet(nu, nv), np.zeros((0, 3)), dict(edge=np.zeros(u.size)))
    def corner(c, o1, o2, zb, zt, seed, bat=.5):
        """Long and short dressed blocks by turns, in the wall's own stone."""
        rg = np.random.default_rng(seed); o1, o2 = np.asarray(o1, float), np.asarray(o2, float); z, i = zb, 0; R = np.eye(3); R[:2, 0], R[:2, 1] = o1, o2; flip = np.linalg.det(R) < 0
        while z < zt - .05:
            h = min(rg.uniform(.46, .62), zt - z); f = bat * (1 - (z + h / 2 - zb) / (zt - zb)) ** 1.8 + .05; a, b = (1.5, .8) if i % 2 else (.8, 1.5); a, b = a * rg.uniform(.85, 1.12), b * rg.uniform(.85, 1.12); V, Q, F, a_ = slab(700 + seed * 40 + i, b, a, h * .97, .06, 7, 6, .022); V = V + (0, 0, z + h - .01); p = np.array([*(np.asarray(c, float) + (o1 + o2) * f - o2 * a / 2 - o1 * b / 2 + C), 0.0]); wall.add(V @ R.T + p, Q[:, ::-1] if flip else Q, F, a_); z += h; i += 1
    def coping(A, t, o, Ln, z0, m, seed):
        """Capstones on the wall head, following the slope. They hide the ends of the steps."""
        n = max(int(round(Ln * math.hypot(m, 1) / 1.3)), 1); g = Ln / n; T = unit3([t[0], t[1], m]); N = np.array([o[0], o[1], 0.0]); U = np.cross(N, T); U = U if U[2] > 0 else -U; R = np.stack([T, -N, U], 1); R = R if np.linalg.det(R) > 0 else np.stack([T, N, U], 1)
        for i in range(n): u = (i + .5) * g; V, Q, F, a_ = slab(900 + seed * 30 + i, g * math.hypot(m, 1) * 1.0, .44, .30, .04, 8, 5, .010); cap.add(V @ R.T + np.array([C[0] + A[0] + t[0] * u - o[0] * .12, C[1] + A[1] + t[1] * u - o[1] * .12, z0 + m * u + .30]), Q, F, a_)
    for i, (x0, x1, yw, z0, z1, w, zb, bk, lt) in enumerate(flights):
        sg = 1 if x1 > x0 else -1; o = yw - w; run = abs(x1 - x0); m = (z1 - z0) / run; Ln = run + lt; xe = x1 + sg * lt; S = (0, -1); E = (sg, 0); d = w + bk + .4
        if sg > 0: face((x0, o), (1, 0), S, Ln, zb, z0 - .05, m, z1 - .05, (0, 1), 81 + i); face((xe, o), (0, 1), E, d, zb, z1 - .05, 0.0, z1 - .05, (1, 0), 85 + i)
        else: face((xe, o), (1, 0), S, Ln, zb, z0 - .05 + m * Ln, -m, z1 - .05, (1, 0), 81 + i); face((xe, yw + bk + .4), (0, -1), E, d, zb, z1 - .05, 0.0, z1 - .05, (0, 1), 85 + i)
        corner((xe, o), S, E, zb, z1, 3 + i); coping((x0, o), (sg, 0), S, run, z0, m, 2 * i); coping((x1, o), (sg, 0), S, lt, z1, 0.0, 2 * i + 1)
    x0, _, yw, z0, _, w, *_ = flights[0]; z0 -= .55; a, b, o = 4.2, x0 + .6, yw - w; face((a, o), (1, 0), (0, -1), b - a, 46.5, z0 - .1, 0.0, z0 - .1, (1, 0), 91); face((a, yw + 1.5), (0, -1), (-1, 0), w + 1.5, 46.5, z0 - .1, 0.0, z0 - .1, (0, 1), 92); corner((a, o), (0, -1), (-1, 0), 46.5, z0, 8)       # the platform in the moat
    wm, gm, cm = MT.stone(W, 'wall', .5), MT.gap(W), MT.stone(W, 'cap', .42, 1.05)
    for nm, g, mt in (('flight_walls', wall, wm), ('flight_backs', back, gm), ('flight_caps', cap, cm)): V, F, a_ = g.get(); put(W, nm, V, F, [mt], nm == 'flight_backs', a_)
def unit3(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
