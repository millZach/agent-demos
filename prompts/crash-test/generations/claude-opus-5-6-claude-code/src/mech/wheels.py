"""Four wheels: tire with zigzag ribs and whitewall, steel rim, finned chrome cover, brake drum. Local axis z = outwards."""
from geo import *
AXLES = dict(FL=(.860, -.775), FR=(.860, .775), RL=(4.162, -.775), RR=(4.162, .775)); ZW = .355
def tire(pitch=60):
    """grid of (rows across the section) x (angles)"""
    fr = np.array([0, .20, .23, .47, .50, .75]); sl = np.array([0, 0, 1, 1, 0, 0]); th = ((np.arange(pitch)[:, None] + fr) / pitch * 2 * pi).ravel(); zig = np.tile(1 - np.abs(((fr + .0) % 1) - .5) * 4, pitch) * .0026; slot = np.tile(sl, pitch); n = len(th)
    rows = []                                                       # r, h, zigzag share, slot depth, material
    def add(r, h, z=0, s=0, m=0): rows.append((r, h, z, s, m))
    side = [(.1925, .070), (.1905, .080), (.196, .0868), (.206, .0885), (.2105, .0925), (.2130, .0925), (.2150, .0915)]
    out = [(.2205, .0945, 0), (.2212, .0962, 1), (.236, .1010, 1), (.256, .1042, 1), (.276, .1038, 1), (.2925, .1010, 1), (.2932, .0992, 0), (.2990, .0978, 0), (.3000, .0998, 0), (.3035, .0988, 0), (.3045, .0962, 0), (.3150, .0925, 0), (.3160, .0942, 0), (.3195, .0928, 0), (.3205, .0902, 0)]
    for r, h in side: add(r, h)
    for r, h, m in out: add(r, h, m=m)
    add(.332, .0880, 0, .0005); add(.3465, .0845, 0, .0032); add(.3535, .0800, 0, .0040)
    crown = lambda h: .362 - .0050 * (abs(h) / .076) ** 2.4
    add(crown(.0745), .0745, 0, .0042); add(crown(.060), .0600, .3, .0030)
    for g in (.0520, .0312, .0104, -.0104, -.0312, -.0520):
        w = .0024; add(crown(g), g + w, 1); add(crown(g) - .0072, g + w - .0006, 1); add(crown(g) - .0072, g - w + .0006, 1); add(crown(g), g - w, 1)
    add(crown(.060), -.0600, .3, .0030); add(crown(.0745), -.0745, 0, .0042); add(.3535, -.0800, 0, .0040); add(.3465, -.0845, 0, .0032); add(.332, -.0880, 0, .0005)
    for r, h, m in out[::-2]: add(r, -h)
    for r, h in side[::-2]: add(r, -h)
    for r, h in [(.1940, -.066), (.205, -.076), (.235, -.0895), (.270, -.0925), (.305, -.0860), (.332, -.071), (.3465, -.035), (.3465, .035), (.332, .071), (.270, .0925), (.205, .076)]: add(r, h)
    A_ = np.array(rows); r = A_[:, 0:1] - A_[:, 3:4] * slot; h = A_[:, 1:2] + A_[:, 2:3] * zig * np.where(np.arange(len(A_))[:, None] % 1 == 0, 1, 1); P = np.stack([r * np.cos(th), r * np.sin(th), h], -1); P = np.concatenate([P, P[:1]]); a = len(rows); i = np.arange(a)[:, None]; j = np.arange(n); j2 = (j + 1) % n; i2 = (i + 1) % a
    Q = np.stack([i * n + j, i * n + j2, i2 * n + j2, i2 * n + j], -1).reshape(-1, 4); m = np.repeat(np.minimum(A_[:, 4], np.roll(A_[:, 4], -1)).astype(int), n); return G(P[:-1].reshape(-1, 3), (), Q, mq=m).fix()
def cover(fins=30, per=10):
    n = fins * per; a = np.arange(n) * 2 * pi / n; f = (np.arange(per) / per - .5); ridge = np.tile((.5 + .5 * np.cos(2 * pi * f)) ** 1.25, fins)
    fr = [(.1990, .0755, 0), (.2005, .0790, 0), (.1998, .0830, 0), (.1960, .0862, 0), (.1905, .0866, 0), (.1860, .0838, 0), (.1838, .0790, 0), (.1815, .0772, 0), (.1770, .0780, 0), (.1735, .0776, 0), (.1712, .0750, 0), (.1700, .0716, 0)]
    for k in .5 - .5 * np.cos(np.linspace(0, pi, 15)) * .985: r = .1685 - .0735 * k; fr.append((r, .0700 - .0225 * np.sin(k * pi * .62), .0140 * (1 - (2 * k - 1) ** 6) ** .5 * (.80 + .20 * k)))
    fr += [(.0935, .0480, 0), (.0915, .0535, 0), (.0890, .0600, 0), (.0850, .0622, 0), (.0805, .0612, 0), (.0785, .0590, 0), (.0740, .0605, 0), (.0640, .0665, 0), (.0520, .0728, 0), (.0420, .0762, 0), (.0405, .0790, 0), (.0370, .0805, 0), (.0300, .0835, 0), (.0170, .0862, 0), (0, .0870, 0)]
    bk = [(0, .0835, 0), (.030, .0800, 0), (.0390, .0735, 0), (.0640, .0625, 0), (.0860, .0570, 0), (.0935, .0435, 0), (.130, .0445, 0), (.1675, .0650, 0), (.1740, .0725, 0), (.1840, .0740, 0), (.1905, .0820, 0), (.1960, .0805, 0)]
    rows = fr + bk; V, idx = [], []; k = 0
    for r, h, z in rows:
        if r == 0: V.append([[0, 0, h]]); idx.append(np.full(n, k)); k += 1
        else: V.append(np.stack([r * np.cos(a), r * np.sin(a), h + z * ridge], 1)); idx.append(k + np.arange(n)); k += n
    T_, Q = [], []; c = len(fr) - 1
    for l in range(len(rows)):
        i, j = idx[l], idx[(l + 1) % len(rows)]; i2, j2 = np.roll(i, -1), np.roll(j, -1)
        if l == c: continue
        if j[0] == j[1]: T_.append(np.stack([i, i2, j], 1))
        elif i[0] == i[1]: T_.append(np.stack([i, j2, j], 1))
        else: Q.append(np.stack([i, i2, j2, j], 1))
    return G(np.concatenate(V), np.concatenate(T_), np.concatenate(Q)).fix()
def rim():
    p = [(.1880, -.0890), (.2060, -.0905), (.2085, -.0860), (.2050, -.0835), (.1935, -.0800), (.1895, -.0560), (.1860, -.0500), (.1680, -.0420), (.1680, .0000), (.1860, .0120), (.1895, .0220), (.1935, .0780), (.2050, .0815), (.2085, .0840), (.2060, .0885), (.1900, .0850), (.1868, .0800), (.1855, .0220), (.1820, .0160), (.1640, .0035), (.1640, -.0450), (.1830, -.0540), (.1855, -.0600), (.1895, -.0830)]
    d = [(.1655, -.0100), (.1655, -.0060), (.150, .0020), (.120, .0150), (.095, .0160), (.085, .0060), (.040, .0060), (.040, .0020), (.087, .0020), (.097, .0118), (.119, .0108), (.148, -.0020)]
    disc = asm(lathe(d, 72, closed=True)) - U([lathe([(0, -.05), (.0105, -.05), (.0105, .05), (0, .05)], 20, T(.1345 * np.cos(k), .1345 * np.sin(k))) for k in np.arange(10) * pi / 5]); return U(lathe(p, 96, closed=True), disc)
def drum():
    p = [(.030, .0015), (.142, .0015), (.150, -.004), (.1520, -.010)]
    for z in np.arange(-.016, -.066, -.010): p += [(.1520, z), (.1475, z - .0015), (.1475, z - .0055), (.1520, z - .0070)]
    p += [(.1520, -.072), (.1400, -.072), (.1400, -.006), (.030, -.006)]; hub = [(0, .045), (.022, .045), (.027, .041), (.027, .010), (.034, .004), (.034, -.030), (0, -.030)]
    return U(lathe(p, 72, closed=True), lathe(hub, 32), [mv(hexb((0, 0, 0), (0, 0, 1), .020, .016), T(.0635 * np.cos(k), .0635 * np.sin(k), .0035)) for k in np.arange(5) * 2 * pi / 5])
def build(P):
    t, c, r, d = tire(), cover(), rim(), drum(); print('wheel', len(t.V), len(c.V), len(mg(r).V), len(mg(d).V))
    for n, (x, y) in AXLES.items():
        F = frame((x, y, ZW), (0, np.sign(y), 0), (1, 0, 0)) @ R('z', {'FL': 8, 'FR': 40, 'RL': 77, 'RR': 21}[n]); k = dict(mover='wheel_' + n, group='wheel_' + n)
        P.add('tire_' + n, mv(t, F), ['tire', 'whitewall'], sharp=30, **k); P.add('wheelcover_' + n, mv(c, F), 'chrome', sharp=50, **k); P.add('rim_' + n, mv(r, F), 'chassis', **k); P.add('drum_' + n, mv(d, F), 'iron', **k)
if __name__ == '__main__': P = Parts(); build(P); P.save('/work/crash/cache/mech_wheels.npz')
