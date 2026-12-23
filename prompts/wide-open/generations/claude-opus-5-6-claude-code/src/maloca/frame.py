"""Posts, ring beams, plank floor. All places in metres, floor top z = 0."""
import math
import numpy as np
from geo import Geo, rng, hashnoise, unit
from roof import raf, R0, Z0, CB, SB

INNER = [22.5 + 45 * k for k in range(8)]; R_IN = 4.4
# 14 outer posts; the one near the evening sun stands a little aside so that the sun is free
OUTER = [90 + 12.857 + 25.714 * k + [-1.6, .5, -.7, .9, -.4, .6, -.8, .3, .7, -.5, .8, -.6, .4, .2][k] for k in range(14)]; R_OUT = 6.8


def under_rafter(r):
    """Height of the underside of the rafters at radius r: where a ring beam's top has to be."""
    s = (r - R0) / CB; return Z0 - s * SB - raf(s) / CB


BEAM_IN, BEAM_OUT = .085, .075; ZB_IN = under_rafter(R_IN) - BEAM_IN - .006; ZB_OUT = under_rafter(R_OUT) - BEAM_OUT - .006


def spot(a, r):
    a = math.radians(a); return r * math.cos(a), r * math.sin(a)


def post(k, R, z0, z1, L, W, seed, polish=1.0):
    """A debarked trunk with flutes, knots, drying cracks and axe marks. Written round its own axis, foot at the origin's height."""
    g = Geo(); r = rng(20, seed, k); z = np.linspace(z0, z1, L); w = np.arange(W) / W * 2 * np.pi; h = z - z0
    P = np.stack([.018 * hashnoise(z * .55 + 3, 900 + k + seed) + .005 * hashnoise(z * 2.1, 910 + k), .018 * hashnoise(z * .5 + 9, 920 + k + seed) + .005 * hashnoise(z * 1.9, 930 + k), z], -1); P[:, :2] -= P[0, :2]
    F = np.ones((L, W)); crack = np.zeros((L, W)); Zg, Wg = np.meshgrid(z, w, indexing="ij")
    for m in (3, 4, 5, 7):
        F += r.uniform(.008, .022) * np.cos(m * (Wg + .10 * hashnoise(Zg * .5, m)) + r.uniform(0, 6)) * (.7 + .5 * hashnoise(Zg * .8, 40 + m))
    F += .012 * hashnoise(Zg * 6 + 4 * np.sin(Wg), 950 + k) + .010 * hashnoise(Zg * 17 + 9 * np.cos(Wg + 1), 960 + k)
    for _ in range(int(7 * (z1 - z0) / 5)):
        a0, h0, sz = r.uniform(0, 6.28), r.uniform(z0 + .3, z1 - .2), r.uniform(.035, .07); da = np.angle(np.exp(1j * (Wg - a0))) * R; q = (da / sz)**2 + ((Zg - h0) / (sz * 1.3))**2; F += .16 * np.exp(-q) - .07 * np.exp(-q * 5)
    for _ in range(4):                                  # long drying cracks
        a0, h0, ln = r.uniform(0, 6.28), r.uniform(z0 + .4, z1 - .4), r.uniform(.5, 1.5); da = np.angle(np.exp(1j * (Wg - a0 - .10 * hashnoise(Zg * 1.3, 970 + _)))) * R; e = np.clip(1 - np.abs(Zg - h0) / ln, 0, 1); c = np.exp(-(da / .0045)**2) * np.sqrt(e); crack = np.maximum(crack, c); F -= c * .09
    F += np.exp(-np.maximum(h, 0) / .10)[:, None] * .10
    pol = np.exp(-((Zg - 1.05) / .45)**2) * (.6 + .4 * hashnoise(Zg * 3 + 2 * np.sin(Wg), 980 + k)) * polish; mk = np.stack([Zg, np.clip(pol, 0, 1), crack], -1)
    g.tube(P, R * (1.06 - .14 * (z - z0) / (z1 - z0)), W, st_id=r.random(), mk=mk[None], mat=0, bump=F[None]); return g


def ring_beam(r0, z, rad, posts, seed, L=26, W=14):
    """Straight-ish poles from post to post, bent to the ring, their ends lapped and tied over each post."""
    g = Geo(); r = rng(21, seed); n = len(posts)
    for i in range(n):
        a, b = posts[i], posts[i] + ((posts[(i + 1) % n] - posts[i]) % 360); ext = 3.2 if r0 > 5 else 4.0; t = np.linspace(a - ext, b + ext, L); u = (t - a) / (b - a); ang = np.radians(t); side = (1 if i % 2 else -1) * rad * .55
        rr = r0 - .30 * (r0 / 6.8) * 4 * np.clip(u, 0, 1) * (1 - np.clip(u, 0, 1)) * .22 + side * np.where(u < .5, 1, 1); P = np.stack([rr * np.cos(ang), rr * np.sin(ang), z + .010 * hashnoise(t * .1 + i * 7, seed) + 0 * t], -1); w = np.arange(W) / W * 6.2832
        F = 1 + .05 * hashnoise(w[None] * 1.3 + t[:, None] * .15, 300 + i) + .03 * hashnoise(t[:, None] * .5, 310 + i); mk = np.stack([np.full((L, W), 3.2), np.zeros((L, W)), np.full((L, W), r.uniform(.25, .6))], -1)
        g.tube(P, rad * .80 * r.uniform(.92, 1.08) * (1 - .1 * u), W, mk=mk[None], mat=0, bump=F[None])
    for i, a in enumerate(posts):                       # lashing at every post head: cords over the beam and round the post
        x, y = spot(a, r0); m = 9; th = np.linspace(0, 6.2832, 25)[None]; tilt = r.uniform(-.35, .35, (m, 1)); zz = z - .02 + np.linspace(-.5, .5, m)[:, None] * .15; q = rad * 1.75
        P = np.stack([np.broadcast_to(x + q * np.cos(th), (m, 25)), np.broadcast_to(y + q * np.sin(th), (m, 25)), np.broadcast_to(zz + q * tilt * np.sin(th + a) + q * .75 * np.cos(2 * th + i), (m, 25))], -1); mk = np.zeros((m, 25, 5, 3)); mk[..., 0] = 3; g.tube(P, .0058, 5, mk=mk, mat=1, caps=False)
    return g


def floor(R=7.4):
    """Boards along y, .16 to .25 m wide, up to 3.6 m long, cupped, worn, with gaps. Under them joists and a rim."""
    r = rng(22); boards, nails = Geo(), Geo(); x = -R - .1; last = []; joists = np.arange(-7.2, 7.3, .8)
    while x < R:
        w = r.uniform(.155, .255); gap = r.uniform(.003, .009) if r.random() < .85 else r.uniform(.010, .016); xm = x + w / 2; e = min(abs(x), abs(x + w)); far = max(abs(x), abs(x + w)); hy = math.sqrt(max(0, R * R - min(far, R - .01)**2)); x += w + gap
        if hy < .25:
            continue
        cuts = [-hy]; y = -hy + r.uniform(.8, 3.4); mine = []
        while y < hy - .7:
            jj = int(np.argmin(np.abs(joists - y) + 9 * np.isin(np.arange(len(joists)), last))); mine.append(jj); y = joists[jj] + r.uniform(-.012, .012)
            if y - cuts[-1] > .7: cuts.append(y)
            y += r.uniform(2.0, 3.6)
        cuts.append(hy); last = mine
        for a, b in zip(cuts[:-1], cuts[1:]):
            near = abs(xm) < 2.2 and b > -1 and a < 4.6; L = max(4, int((b - a) / (.075 if near else .15 if b > -1 and abs(xm) < 5 else .32)) + 1); y = np.r_[a + .0025, a + .010, np.linspace(a + .03, b - .03, L), b - .010, b - .0025]; i = r.random(); off = np.array([0, .10, .55, 1, 3, 1, .55, .10, 0]) * 0
            hx = w / 2; bev = r.uniform(.003, .006); xs = np.array([-hx, -hx, -hx + bev * .35, -hx + bev * 1.3, -hx * .5, 0, hx * .5, hx - bev * 1.3, hx - bev * .35, hx, hx]); zs = np.array([-.028, -bev, -bev * .35, 0, 0, 0, 0, 0, -bev * .35, -bev, -.028]); cup = r.uniform(-.0022, .0030)
            side = .0022 * hashnoise(y * 1.9 + i * 90, 31); side2 = .0022 * hashnoise(y * 2.1 + i * 70, 32); ed = np.array([1, 1, 1, .8, 0, 0, 0, 0, 0, 0, 0.0]); X = xm + xs[None] + side[:, None] * ed + side2[:, None] * ed[::-1]
            lev = r.normal(0, .0011); tl = r.normal(0, .0013); chip = .0035 * np.clip(hashnoise(y * 5 + i * 300, 33), .35, 1)[:, None] * ed + .0035 * np.clip(hashnoise(y * 5.3 + i * 200, 34), .35, 1)[:, None] * ed[::-1]
            Z = zs[None] + lev + tl * xs[None] / hx + cup * (xs[None] / hx)**2 - chip + .0012 * hashnoise(y * 1.4 + i * 50, 35)[:, None] + .0005 * hashnoise(y[:, None] * 4 + xs[None] * 30, 36); Z[:, 3:8] -= .0012 * np.exp(-((y - a) / .03)**2)[:, None] + .0012 * np.exp(-((y - b) / .03)**2)[:, None]
            y = np.r_[y[0] - .0012, y[0] - .0008, y, y[-1] + .0008, y[-1] + .0012]; Z = np.concatenate([Z[:1] * 0 - .028, Z[:1] - .004, Z, Z[-1:] - .004, Z[-1:] * 0 - .028]); X = np.concatenate([X[:1], X[:1], X, X[-1:], X[-1:]]); Y = np.broadcast_to(y[:, None], X.shape); V = np.stack([X, Y, Z], -1); rc = np.hypot(X, Y - 1.85); path = np.exp(-((rc - 2.95) / .5)**2) + .8 * np.exp(-((rc - .8) / .75)**2) + .7 * np.exp(-(X / .5)**2 - ((Y - 5.6) / 1.4)**2); wear = np.clip(path * (.75 + .5 * hashnoise(X * 1.7 + 2 * hashnoise(Y * 1.1, 37), 38)), 0, 1)
            edge = np.broadcast_to(np.array([1, 1, .8, .25, 0, 0, 0, .25, .8, 1, 1.0]), X.shape).copy(); edge[[0, 1, 2, -3, -2, -1]] = 1; edge[[2, -3]] = .6
            st = np.stack([np.broadcast_to(xs, X.shape), Y, np.full(X.shape, i)], -1); boards.grid(V, st, np.stack([wear, edge, 0 * wear], -1), 0)
            for jy in joists[(joists > a - .02) & (joists < b + .02) & (np.hypot(xm, joists - 1.5) < 5.2) & (joists > -1.7)]:   # two pegs or nails over each joist
                for sx in (-.30, .30):
                    px, py = xm + sx * w + r.normal(0, .006), np.clip(jy + r.normal(0, .006), a + .02, b - .02); rad = r.uniform(.0038, .0052); th = np.arange(5) / 5 * 6.2832; pr = np.array([1.2, .92, .02]) * rad; pz = np.array([-.0012, .0008, .0013]) + lev + cup * .36
                    nails.grid(np.stack([px + pr[:, None] * np.cos(th), py + pr[:, None] * np.sin(th), pz[:, None] * np.ones(5)], -1), mat=0, closed=True)
    u = Geo()
    for y in joists:                                    # joists
        h = math.sqrt(max(.1, 7.25**2 - y * y)); q = np.linspace(-h, h, 12); mk = np.zeros((1, 12, 8, 3)); mk[..., 0] = 9; mk[..., 2] = .2; u.tube(np.stack([q, 0 * q + y, 0 * q - .036 - .062], -1), .060, 8, mk=mk)
    a = np.linspace(0, 6.2832, 97); mk = np.zeros((1, 97, 10, 3)); mk[..., 0] = 9; mk[..., 2] = .4; u.tube(np.stack([7.33 * np.cos(a), 7.33 * np.sin(a), 0 * a - .11], -1), .075, 10, mk=mk, caps=False)
    for i in range(26):                                 # stilts
        t = i * 2.39996; q = 6.9 * math.sqrt((i + .5) / 26); mk = np.zeros((1, 4, 10, 3)); mk[..., 0] = 9; u.tube(np.stack([np.full(4, q * math.cos(t)), np.full(4, q * math.sin(t)), np.linspace(-1.75, -.13, 4)], -1), .085, 10, mk=mk)
    d = np.array([.01, 3.5, 7.28]); a = np.arange(48) / 48 * 6.2832; mk = np.zeros((3, 48, 3)); mk[..., 0] = .0; u.grid(np.stack([d[:, None] * np.cos(a), d[:, None] * np.sin(a), 0 * a - .20 + 0 * d[:, None]], -1), None, mk, 0, closed=True)      # shade under the floor
    return boards, nails, u


def build(m, coll, fine=1.0):
    P = m["post"]; pos = {}
    for k, a in enumerate(INNER):
        x, y = spot(a, R_IN); front = k in (1, 2); g = post(k, .105 if front else .10, -.10, ZB_IN + .03, int((290 if front else 110) * min(1, fine + .3)), 60 if front else 28, 0); o = g.obj(f"maloca_post_in_{k}", [P], coll); o.location = (x, y, 0); pos[o.name] = [round(x, 3), round(y, 3)]
    for v in range(4):
        g = post(v, .085, -.10, ZB_OUT + .03, 90, 26, 50); me = g.mesh(f"maloca_post_out_mesh_{v}", [P])
        for k in range(v, 14, 4):
            import bpy
            x, y = spot(OUTER[k], R_OUT); o = bpy.data.objects.new(f"maloca_post_out_{k:02d}", me); coll.objects.link(o); o.location = (x, y, 0); o.rotation_euler = (0, 0, k * 1.7); pos[o.name] = [round(x, 3), round(y, 3)]
    ring_beam(R_IN, ZB_IN, BEAM_IN, INNER, 1, 30, 16).obj("maloca_ring_in", [m["rafter"], m["cord"]], coll); ring_beam(R_OUT, ZB_OUT, BEAM_OUT, OUTER, 2, 14, 14).obj("maloca_ring_out", [m["rafter"], m["cord"]], coll)
    b, n, u = floor(); b.obj("maloca_floor", [m["plank"]], coll); n.obj("maloca_nails", [m["iron"]], coll); u.obj("maloca_underfloor", [m["rafter"]], coll)
    return pos
