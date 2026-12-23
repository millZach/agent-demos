"""Roots, clods, daisies, petal, daisy chain. bl small.py -> cache/earth/small.blend"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ertlib import *
from flora import *
wipe(); t0 = time.time()
ROOT = rootmat(); HAIR = hairmat(); DM = daisymats(); SOIL = soilmat('ERT_soil_clod', 4.)
OUT = {}


def fin(mb, name, centre=False):
    me = mb.mesh(name)
    if centre:
        co = np.zeros(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); co -= (co.max(0) + co.min(0)) / 2; me.vertices.foreach_set('co', co.reshape(-1)); me.update()
    o = bpy.data.objects.new(name, me); coll(name).objects.link(o); OUT[name] = tris(me); return o


# ---- roots: leave the wall at the origin, arch out over a shelf edge, then cling to the wall and run down
LEN = [.6, .85, 1.1, 1.35, 1.6, 1.9, 2.2, 2.5]; RAD = [.013, .017, .026, .022, .034, .030, .044, .052]
ARC = [.05, .10, .14, .07, .20, .12, .26, .18]
for i in range(8):
    r = np.random.default_rng(700 + i); mb = MB(); L = LEN[i]; r0 = RAD[i]; arc = ARC[i]; sx = r.choice([-1, 1])

    def wallfix(P, rad, r0=r0, arc=arc, L=L):
        P = np.array(P)
        for k in range(1, len(P)):
            top = -(rad * .55); dz = max(0, -P[k, 2])
            P[k, 1] = min(P[k, 1], top) if dz < .3 * L else min(top, max(P[k, 1], -arc * 1.3))
        return P

    def pull(p, d, s):
        out = np.array([0, -.35, -.05]) if s < .08 else np.array([0, 0, -.22])
        if p[1] < -arc * (1.1 - .6 * s):
            out = out + np.array([0, .45, 0])
        elif p[1] > -.03 and s > .1:
            out = out + np.array([0, -.25, 0])
        return out + np.array([sx * .05 * math.sin(s * 9 + i), 0, 0])
    P = gnarl((0, .06, .01), (sx * .25, -1, .1), L, r, .42, pull, .045); P = wallfix(P, r0); P[0] = (0, .06, .01)
    root(mb, ROOT, HAIR, P, r0, .0022, r, 16, 0, 2, 6 + i // 2, lambda p, d, s: np.array([0, .10 if p[1] < -.05 else -.05, -.10]), max(.007, r0 * .3), wallfix, 24 + 4 * i)
    if i in (2, 4, 6, 7):   # a second root twined with the first
        Q = P + np.stack([np.sin(np.linspace(0, 7, len(P))) * r0 * 1.6, np.cos(np.linspace(0, 7, len(P))) * r0 * 1.2 - r0 * .4, np.zeros(len(P))], 1); Q[0] = P[0] + [r0 * 1.2, 0, r0]
        root(mb, ROOT, HAIR, wallfix(Q[:int(len(Q) * r.uniform(.6, .95))], r0 * .5), r0 * .5, .0015, r, 11, 1, 2, 3, None, max(.007, r0 * .3), wallfix, 9)
    # short stump going up or sideways where it leaves the wall
    B = gnarl((0, .02, 0), (-sx, -.5, .5), .10 + .05 * r.random(), r, .3); root(mb, ROOT, HAIR, B, r0 * .7, .003, r, 11, 2, 2, 0, None, .008)
    fin(mb, f'ERT_root_{i+1:02d}')

for i, s in enumerate([.010, .018, .026, .037, .050]):
    mb = MB(); clod(mb, SOIL, s, 60 + i, 4 if i < 2 else 5, HAIR if i else None)
    r = np.random.default_rng(i)
    fin(mb, f'ERT_clod_{i+1:02d}')

for i, (h, op, bend) in enumerate([(.07, 1., .012), (.09, .9, -.02), (.11, .62, .03)]):
    r = np.random.default_rng(80 + i); mb = MB()
    daisy(mb, (bend, .004, -h * .62), (0, 0, h * .38), (.25 * (i - 1), -.35, 1), DM, r, True, op, 1.05, False); fin(mb, f'ERT_daisy_{i+1:02d}')

r = np.random.default_rng(90); mb = MB(); n = 12; t = np.linspace(0, 1, n); ln = .0095; an = .35 - 1.0 * t
P = np.stack([np.zeros(n), np.concatenate([[0], np.cumsum(np.cos(an[:-1]))]) * ln / (n - 1), np.concatenate([[0], np.cumsum(np.sin(an[:-1]))]) * ln / (n - 1)], 1)
v, f, uv = strip(P, np.tile([1., 0, 0], (n, 1)), .00125 * np.interp(t, [0, .3, .75, .92, 1], [.35, .85, 1., .72, .28]), .35, np.tile([0, 0, 1.], (n, 1)), 2)
c = np.zeros((len(v), 3)); c[:, 0] = np.repeat(smooth(.75, 1, t), 5) * .7; mb.add(v, f, uv, DM[0], c); fin(mb, 'ERT_petal', True)

# ---- daisy chain: each stem goes through a slit in the stem before it
r = np.random.default_rng(95); mb = MB(); K = 9
CP = np.array([[-.19, .02, .03], [-.13, -.03, .012], [-.06, -.045, -.015], [.0, -.01, -.03], [.055, .045, -.018], [.115, .05, .012], [.165, .0, .03], [.20, -.055, .012]])
Cv = resample(CP, 400); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Cv, axis=0), axis=1))]); tot = s[-1]
pt = lambda q: np.array([np.interp(q, s, Cv[:, k]) for k in range(3)])
dq = tot / (K + .1)
for k in range(K):
    q0 = k * dq + .004; a, b = pt(q0), pt(q0 + .004); T_ = (b - a) / np.linalg.norm(b - a)
    side = np.cross(T_, [0, 0, 1.]); side /= np.linalg.norm(side); up = np.cross(side, T_); w = r.uniform(-1.1, 1.1)
    fac = up * math.cos(w) + side * math.sin(w) - T_ * r.uniform(.25, .9); B = basis(fac); fz = B[:, 2]; top = a + fz * .004
    ends = q0 + dq + r.uniform(.007, .016)
    if k == K - 1:
        ends = min(ends, tot)
    qs = np.linspace(q0 + .007, ends, 9); path = [top - fz * .0022, top - fz * .006 + T_ * .0012] + [pt(q) + (r.normal(size=3) * .0008 if 0 < j < 8 else 0) for j, q in enumerate(qs)]
    path[-1] = path[-1] + (r.normal(size=3) * .003)
    Q = resample(path, 34); u = np.linspace(0, 1, 34); rr = np.linspace(.00078, .00088, 34); slit = np.exp(-((np.interp(u, u, u) * (ends - q0) - dq) / .0028) ** 2)
    v, f, uv = tube(Q, rr * (1 + .55 * slit), 8, .12, k); c = np.zeros((len(v), 3)); c[:-2, 0] = np.repeat(slit * .8 + smooth(.93, 1, u) * .6, 8); mb.add(v, f, uv, DM[2], np.clip(c, 0, 1))
    daisy_head(mb, B @ rotm((0, 0, 1), r.uniform(0, 6)), top, DM, r, True, r.choice([1., .95, .8, .7]), r.uniform(.92, 1.1))
fin(mb, 'ERT_daisychain', True)
print(OUT, time.time() - t0)
save('small')
