"""ERT_mouth. bl mouth.py -> cache/earth/mouth.blend"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ertlib import *
from flora import *
wipe(); t0 = time.time()
C = coll('ERT_mouth'); r = np.random.default_rng(2)
SOIL = soilmat(); ROOT = rootmat(); HAIR = hairmat(); GRASS = grassmat(); DM = daisymats()
FLINT = stonemat('ERT_flint', (.020, .020, .023), (.075, .072, .07), (.40, .37, .31), .33)
CHALK = stonemat('ERT_chalk', (.52, .49, .43), (.36, .33, .27), None, .9)
STONE = stonemat('ERT_pebble', (.16, .11, .07), (.27, .22, .16), None, .7)

NU = 744; NR = 30
zz_ = [-.012]        # rows of the wall: close together at the rim and in the bare stretch she turns past
while zz_[-1] > -6.95:
    zz_.append(zz_[-1] - float(np.interp(-zz_[-1], [0, .4, 2.4, 3.1, 3.5, 5.6, 6.1, 7], [.005, .008, .0135, .0135, .0100, .0105, .015, .03])))
zw = np.array(zz_); NW = len(zw); print('rows', NW)
th = np.linspace(0, 2 * np.pi, NU, endpoint=False)
circ = np.stack([np.cos(th), np.sin(th), np.zeros(NU)], 1)


def pn(scale, seed, oct=3):
    return fbm(circ * scale + 7.7, 1., oct, seed=seed)


# ---- profile: ground ring, rounded lip with overhanging turf, then the wall
rim = .56 * (1 + .30 * pn(.9, 3, 2) + .16 * pn(2.6, 4) + .05 * pn(8, 5))
rim *= .56 / rim.mean()
over = np.clip(.035 + .05 * pn(3.1, 6), 0, .1)         # how far the turf mat hangs in
ring = np.linspace(1, 0, NR) ** 1.7
Z = np.zeros((NR + NW, NU)); Rr = np.zeros_like(Z)
Rr[:NR] = rim + (2.35 - rim) * ring[:, None]
lip = np.exp(-ring / .02)
Z[:NR] = -.0 - .012 * lip[:, None]
d = -zw[:, None]
prof = lambda d: .56 + 1.04 * np.clip(d / 5, 0, 1) ** 1.12 + .095 * smooth(4.9, 5.4, d)
keep = 1 - smooth(.0, 1.6, d)                                  # the ragged rim shape fades out below
under = smooth(.05, .16, d) * (1 - smooth(.25, .75, d))         # undercut below the turf
lipin = np.sin(np.clip(d / .11, 0, 1) * np.pi) * (d < .11)
Rr[NR:] = prof(d) + (rim - .56) * keep + over * (.35 + .65 * keep) * under * 1.1 - lipin * over * .5
Z[NR:] = np.repeat(zw[:, None], NU, 1)
ctr = np.stack([.10 * np.sin(np.clip(d[:, 0] / 5, 0, 1) * np.pi) * np.cos(d[:, 0] * 1.1), .10 * np.sin(np.clip(d[:, 0] / 5, 0, 1) * np.pi) * np.sin(d[:, 0] * .9)], 1)
X = Rr * np.cos(th); Y = Rr * np.sin(th); X[NR:] += ctr[:, :1]; Y[NR:] += ctr[:, 1:]
V = np.stack([X, Y, Z], 2)
nr, nu = V.shape[:2]


def normals(V):
    du = np.roll(V, -1, 1) - np.roll(V, 1, 1); dv = np.gradient(V, axis=0); n = np.cross(dv, du); return n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-9)


N = normals(V)
print('normal check (should point in):', (N[300, 0] @ np.array([-1, 0, 0])))
if N[300, 0, 0] > 0:
    N = -N
q = V.reshape(-1, 3); depth = -q[:, 2]; wallm = np.zeros(len(q)); wallm[NR * nu:] = 1; wm = np.minimum(1, wallm * np.clip(depth / .10, .25, 1)); endf = 1 - smooth(4.9, 5.5, depth) * .8
# big slumps and hollows
big = fbm(q, (1.5, 1.5, 1.1), 4, seed=21) * .30 + fbm(q, (3.6, 3.6, 4.6), 3, seed=22) * .13
ledge = fbm(q, (1.2, 1.2, 6.5), 3, seed=23, ridged=True) * .055
D = (big * np.clip(depth / .8, .12, 1) + ledge * np.clip(depth / .4, 0, 1)) * wm * endf
# layers of the ground: hard ones stand out, soft ones are washed back
ang = np.tile(th, nr); dw = depth + .20 * fbm(q, .55, 2, seed=81) + .05 * fbm(q, 3.2, 3, seed=82); st = (dw - 3) / 4
hard = np.interp(st, [0, .10, .125, .205, .225, .275, .295, .375, .395, .465, .485, .6, 1], [0, 0, -.030, -.026, .026, .022, -.012, -.020, .038, .030, -.030, 0, 0])
D += hard * wm
LEDGES = [(.75, -4.20, .62, .25), (2.75, -3.72, .50, .20), (4.55, -4.36, .75, .27), (5.75, -3.55, .42, .17)]      # angle, height, half width in radians, how far it stands out
polish = np.zeros(len(q)); hole = np.zeros(len(q))
adiff = lambda a: (ang - a + np.pi) % (2 * np.pi) - np.pi
for i_, (a_, z_, w_, out_) in enumerate(LEDGES):
    da = adiff(a_); e = np.clip(1 - (da / w_) ** 2, 0, 1) ** .6; zl = z_ + .05 * np.sin(da * 5 + i_) + .02 * fbm(q, 4, 2, seed=83 + i_); t_ = q[:, 2] - zl
    D += out_ * e * (1 - smooth(-.035, .030, t_)) * (1 - smooth(.05, .62, -t_)) * wm; polish = np.maximum(polish, e * np.exp(-(t_ / .05) ** 2))
    if i_ < 3:          # the burrow above it
        ab = a_ + (-.22, .18, .25)[i_]; rb_ = (.115, .092, .10)[i_]; dd = np.sqrt((adiff(ab) * 1.5 / 1.18) ** 2 + ((q[:, 2] - z_ - rb_ * .92 - .02) / 1.0) ** 2) / rb_ + .10 * fbm(q, 9, 2, seed=90 + i_)
        hole = np.maximum(hole, 1 - smooth(.78, 1.10, dd))
D = D * (1 - hole) - hole * .40
V1 = (q + N.reshape(-1, 3) * D[:, None]).reshape(V.shape); N1 = normals(V1); N1 = N1 if N1[300, 0, 0] < 0 else -N1
q = V1.reshape(-1, 3); n1 = N1.reshape(-1, 3)
warp = np.stack([fbm(q, 9, 2, seed=30 + k) for k in range(3)], 1) * .05
# clods: rounded lumps of three sizes
fa, ea = facets(q + warp, 7.5, 31); fb, eb = facets(q + warp, 19, 32); fc_, ec = facets(q + warp * .4, 47, 33); fd_, ed_ = facets(q + warp * .3, 105, 34)
patch = smooth(-.12, .25, fbm(q, 2.6, 3, seed=34))
p2 = smooth(-.2, .2, fbm(q, 5.5, 3, seed=44)); near = 1 - .45 * smooth(2.5, 4.5, depth)
polish = np.clip(polish + hole, 0, 1)
crumb = fa * .040 * (.15 + .85 * patch) + fb * .019 * (.2 + .8 * p2) + (fc_ * .0085 + fd_ * .0045 * near) + fbm(q, 30, 4, .6, seed=35) * .012 - .010 * np.exp(-ea / .05) * patch - .005 * np.exp(-eb / .06) * p2
# scratch marks of claws on the upper wall, running down
sc = fbm(q, (17, 17, 2.2), 2, seed=36, ridged=True); scr = -np.clip(sc - .45, 0, 1) * .040 * smooth(.15, .4, depth) * (1 - smooth(1.4, 2.6, depth)) * smooth(0, .2, fbm(q, 1.9, 2, seed=37))
crumb *= 1 - .72 * polish; low_ = smooth(5.0, 5.5, depth); crumb *= 1 + .25 * low_
D2 = (crumb + scr) * wm + (1 - wallm) * fbm(q, 14, 4, seed=38) * .02
dark = np.exp(-ea / .05) * .35 * patch + np.exp(-eb / .06) * .3 * p2
# worm holes
for k in range(70):
    zi = NR + int(r.uniform(.04, .72) * NW); ui = int(r.integers(0, nu)); p = V1[zi, ui]; rad = r.uniform(.0035, .0075)
    a0, a1 = max(NR, zi - 14), zi + 15; ui_ = np.arange(ui - 14, ui + 15) % nu
    ids = (np.arange(a0, a1)[:, None] * nu + ui_[None]).ravel(); dd = np.linalg.norm(q[ids] - p, axis=1) / rad
    D2[ids] -= np.exp(-np.clip(dd, 0, 5) ** 2.5) * .03; dark[ids] = np.maximum(dark[ids], np.exp(-(dd / 1.05) ** 3))
q2 = q + n1 * D2[:, None]
# stay in front of the director's own wall (radius 1.72 at its closest) from 4.5 m down, clear of the cupboard backs from 5.2 m,
# and dive raggedly behind that wall at the end so that there is no edge to see
rad_ = np.hypot(q2[:, 0], q2[:, 1]) + 1e-9; rn = rad_.copy(); m_ = depth > 4.45
rn = np.where(m_, np.minimum(rn, 1.715), rn); lo_ = np.interp(depth, [5.0, 5.35], [0, 1.655]); rn = np.maximum(rn, lo_ * (depth > 5.0))
rn = rn + .36 * smooth(6.15, 6.90, depth + .45 * fbm(q * [1, 1, .4], 1.6, 4, seed=95)); fac = np.where(wallm > 0, rn / rad_, 1); q2[:, 0] *= fac; q2[:, 1] *= fac
# keep the way free: nothing inside radius .36
paint = np.zeros((len(q), 3), F)
paint[:, 0] = np.clip(smooth(.35, 2.2, depth + .5 * fbm(q, 1.3, 3, seed=39)) * .85, 0, 1); paint[:, 1] = np.where(depth > 2.9, -np.clip(st, 0, 1), 1 - smooth(.10, .42, depth + .12 * fbm(q, 4, 2, seed=40))); paint[:, 2] = np.clip(np.maximum(dark, hole * .93), 0, 1)
mb = MB(); fc = grid_faces(nu, nr, True)
v0, v1, v2 = q2[fc[1000 * 200, :3]]; fl = np.cross(v1 - v0, v2 - v0) @ n1[fc[1000 * 200, 0]] < 0
mb.add(q2, fc[:, ::-1] if fl else fc, None, SOIL, paint)
G = q2.reshape(V.shape); GN = N1
# smoothed wall for the roots to follow
k = 9; GS = G.copy()
for ax in (0, 1):
    GS = sum(np.roll(GS, i, ax) if ax == 1 else GS[np.clip(np.arange(nr) + i, 0, nr - 1)] for i in range(-k, k + 1)) / (2 * k + 1)
print('wall', time.time() - t0, 'min r top %.3f' % np.hypot(G[NR:NR + 60, :, 0], G[NR:NR + 60, :, 1]).min(), flush=True)


def at(theta, z, grid=G):
    row = NR + np.searchsorted(-zw, -np.asarray(z)); row = np.clip(row, NR, nr - 1); u = np.round(np.asarray(theta) / (2 * np.pi) * nu).astype(int) % nu
    return grid[row, u], GN[row, u]


# ---- stones
cnt = 0
for k in range(400):
    z = -5 * r.random() ** .8 * .985 - .12; z = max(z, -4.97); a = r.uniform(0, 6.283); p, n = at(a, z)
    sz = min(.060, .0065 * math.exp(r.normal() * .62 + .35)) * (1.2 if z < -1.5 else 1)
    kind = r.random(); dp = -z
    mat = CHALK if kind < .20 + .10 * dp else (FLINT if kind < .62 else STONE)
    v, f = rock(sz * np.array([1, r.uniform(.65, .95), r.uniform(.5, .8)]), 3 if sz > .024 else 2, int(r.integers(1, 9999)), .35 if mat is not FLINT else .8, .16)
    mb.add(v @ rand_rot(r).T + p + n * sz * r.uniform(-.40, .15), f, None, mat)
for k in range(600):
    z = -5 * r.random() ** .75 * .985 - .05; z = max(z, -4.97); a = r.uniform(0, 6.283); p, n = at(a, z); sz = r.uniform(.0015, .0048)
    v, f = ico(1); v = v * r.uniform(.6, 1.2, (len(v), 1)); mb.add(v * sz + p + n * sz * .3, f, None, CHALK if r.random() < .22 else SOIL, (r.random(), r.random() * .5, 0))

# ---- roots
UP = np.array([0, 0, 1.])


def clear(P, rad):
    """nothing thick may enter the middle, where the camera falls. a path that would jump over to the far side is cut off"""
    P = np.array(P); st = np.linalg.norm(np.diff(P, axis=0), axis=1).mean(); O = []
    for i in range(len(P)):
        p = P[i].copy(); w, _ = at(math.atan2(p[1], p[0]) % (2 * np.pi), min(p[2], -.05), GS); lim = .70 * np.hypot(w[0], w[1]); rp = np.hypot(p[0], p[1])
        if rp < lim:
            p[:2] *= lim / max(rp, 1e-3)
        p[2] = min(p[2], -.03)
        if O and np.linalg.norm(p - O[-1]) > 2.2 * st:
            break
        O.append(p)
    if len(O) < 4:
        O = [P[0] + (P[1] - P[0]) * k * .3 for k in range(4)]
    return np.array(O)


def down(g):
    return lambda p, d, s: np.array([0, 0, -g])


def walk(a, z, L, rad, off, free, head, wander, pullz, step=.035, rejoin=False):
    """a root path walked over the wall itself (angle and depth), so it can never cut across the open middle.
    head = heading in the wall, 0 straight down, +-pi/2 sideways. off = height above the wall in radii, free = how far it swings clear"""
    n = max(6, int(L / step)); st = L / n; pts = []; w = 0.; ph = r.uniform(0, 6.28)
    w0, n0 = at(a % (2 * np.pi), z, GS); pts.append(w0 - n0 * (rad * 1.5 + .04))
    for i in range(1, n + 1):
        t = i / n; w = .72 * w + r.normal() * wander; head = head + w - pullz * math.sin(head)
        p, nn = at(a % (2 * np.pi), z, GS); rw = np.hypot(p[0], p[1]); a += st * math.sin(head) / rw; z = max(min(z - st * math.cos(head), -.06), -5.9)
        p, nn = at(a % (2 * np.pi), z, GS); lift = min(1, i / 2.5)
        h = rad * off * lift + free * math.sin(min(1, t * 1.05) * np.pi) ** .7 + rad * .5 * math.sin(ph + 9 * t)
        if rejoin and i == n:
            h = -.04
        pts.append(p + nn * h)
    return np.array(pts)


for a, z, L, r0, off, free, hd in [(.3, -.10, 4.6, .023, .55, 0, .5), (1.25, -.16, 2.1, .019, .8, .03, -.7), (2.1, -.08, 5.3, .028, .45, 0, -.3), (2.9, -.22, 1.6, .014, 1., .07, 1.0), (3.7, -.12, 2.8, .024, .6, .03, .5), (4.5, -.09, 5.0, .026, .5, 0, -.6), (5.3, -.2, 1.9, .016, 1., .08, .9), (5.9, -.12, 2.5, .021, .7, 0, -.4)]:
    P = walk(a, z, L, r0, off, free, hd, .16, .10); root(mb, ROOT, HAIR, P, r0, .0018, r, 14, 0, 2, 7, down(.07), .010, clear, 26)
for k in range(36):       # mid roots, many running across the wall, some swinging free and going back in
    z = -r.uniform(.08, 1.) - (3.6 * r.random() ** 2 if k % 3 == 0 else 0); free = r.uniform(.03, .11) if r.random() < .5 else 0; r0 = r.uniform(.0025, .009)
    P = walk(r.uniform(0, 6.283), z, r.uniform(.35, 1.5), r0, r.uniform(.3, 1.2), free, r.choice([-1, 1]) * r.uniform(.2, 1.5), .22, .07, rejoin=r.random() < .55)
    root(mb, ROOT, HAIR, P, r0, .0012, r, 8, 0, 2, 4, down(.10), .010, clear, 14)
rr_ = np.random.default_rng(77)      # broken root ends that hang out of the turf edge and cross a corner of the sky
for k in range(11):
    a = k * .571 + rr_.normal() * .2; z = -rr_.uniform(.06, .38); p, n = at(a % (2 * np.pi), z, GS); side = np.array([-math.sin(a), math.cos(a), 0]); r0 = rr_.uniform(.003, .0085)
    P = clear(gnarl(p - n * .05, n * .9 + side * rr_.normal() * .9 - UP * rr_.uniform(0, .5), rr_.uniform(.25, .60), rr_, .45, lambda q, d, s: side * .06 * (1 if k % 2 else -1) - UP * .10, .025), r0)
    root(mb, ROOT, HAIR, P, r0, .0009, rr_, 9, 0, 2, 5, down(.10), .007, clear, 10)
print('roots', mb.n, time.time() - t0, flush=True)
# ---- the bare stretch from 3.3 to 5.4 m: things in the ground
r2 = np.random.default_rng(2024)
BONE = stonemat('ERT_bone', (.46, .37, .25), (.30, .215, .13), None, .5); CLAY = stonemat('ERT_pipeclay', (.60, .56, .49), (.42, .37, .30), None, .5); SHELLM = stonemat('ERT_snail', (.42, .33, .21), (.24, .15, .085), None, .35); SHERD = stonemat('ERT_sherd', (.15, .055, .020), (.085, .035, .016), None, .22)


def zrow(a, target):
    """the depth at which the layer number target passes angle a"""
    u = int(a / (2 * np.pi) * nu) % nu; col = st.reshape(nr, nu)[NR:, u]; return float(zw[np.argmin(np.abs(col - target))])


def seat(v, f, a, z, embed, mat, turn=None, col=(0, 0, 0)):
    """set a piece into the wall: its own z axis points out of the wall"""
    p, n = at(a % (2 * np.pi), z); B = basis(n) @ rotm((0, 0, 1), r2.uniform(0, 6.28) if turn is None else turn); v = np.asarray(v); h = v[:, 2].max() - v[:, 2].min(); mb.add(v @ B.T + p + n * (h * (.5 - embed)), f, None, mat, col)


for k in range(96):       # a line of flints, and some strays
    a = r2.uniform(0, 6.283); z = zrow(a, r2.normal(.385, .008)) if k < 66 else -r2.uniform(3.2, 5.5); s_ = r2.uniform(.018, .058) * (1 if k < 66 else .8); broken = r2.random() < .4
    v, f = rock(s_ * np.array([r2.uniform(1, 1.7), r2.uniform(.75, 1.05), r2.uniform(.6, .9)]), 3, int(r2.integers(1, 9999)), .55 if broken else 0, .10 if broken else .34); seat(v, f, a, z, r2.uniform(.35, .6), FLINT)
for k in range(300):      # chalk rubble
    a = r2.uniform(0, 6.283); z = zrow(a, r2.uniform(.392, .468)) if k < 250 else -r2.uniform(3.2, 5.6); s_ = min(.05, .009 * math.exp(r2.normal() * .6 + .3)); v, f = rock(s_ * np.array([1, r2.uniform(.6, .95), r2.uniform(.5, .8)]), 3 if s_ > .024 else 2, int(r2.integers(1, 9999)), .6, .10); seat(v @ rand_rot(r2).T, f, a, z, r2.uniform(.3, .6), CHALK)
for k in range(520):      # gravel
    a = r2.uniform(0, 6.283); z = zrow(a, r2.uniform(.222, .280)); s_ = r2.uniform(.004, .017); v, f = ico(2 if s_ > .009 else 1); seat(v * s_ * [1.25, .9, .6], f, a, z, r2.uniform(.25, .6), STONE if r2.random() < .7 else FLINT)
for k in range(300):      # hard crumbs
    a = r2.uniform(0, 6.283); z = -r2.uniform(3.2, 5.7); s_ = r2.uniform(.006, .022); v, f = rock(s_ * np.array([1, .85, .7]), 2, int(r2.integers(1, 9999)), .7, .12); seat(v @ rand_rot(r2).T, f, a, z, r2.uniform(.2, .5), SOIL, None, (.8, -float(np.clip((-z - 3) / 4, 0, 1)), 0))

for k in range(620):      # the last metre above the director's wall: a second stony layer and loose lumps
    a = r2.uniform(0, 6.283); z = -5.86 - .10 * math.sin(a * 2 + 1) - .05 * math.sin(a * 5) + r2.normal() * .045 if k < 400 else -r2.uniform(5.35, 6.25); big_ = k % 11 == 0
    s_ = r2.uniform(.018, .036) if big_ else min(.018, .0062 * math.exp(r2.normal() * .5)); v, f = rock(s_ * np.array([r2.uniform(1, 1.6), r2.uniform(.7, 1), r2.uniform(.55, .85)]), 3 if big_ else 2, int(r2.integers(1, 9999)), .5 if k % 2 else .2, .16)
    seat(v if big_ else v @ rand_rot(r2).T, f, a, z, r2.uniform(.4, .7), (FLINT if k % 3 else STONE) if k < 400 else SOIL, None, (.8, -float(np.clip((-z - 3) / 4, 0, 1)), 0) if k >= 400 else (0, 0, 0))


def longbone(L, w):
    t = np.linspace(0, 1, 26); c = np.stack([(t - .5) * L, .035 * L * np.sin(t * np.pi), np.zeros(26)], 1); rr = w * (1 + .75 * np.exp(-(t / .09) ** 2) + .95 * np.exp(-((1 - t) / .10) ** 2) + .15 * np.sin(t * 9)); out = [tube(c, rr, 10, .08, 5)[:2]]
    for x, y, q_ in ((-.5, .8, 1.05), (-.5, -.7, .9), (.5, .95, 1.15), (.5, -.9, 1.1)):
        v, f = ico(2); out.append((v * w * q_ * [1.15, 1, 1.05] + [x * L, y * w, 0], f))
    return out


def spiral(R_, turns, k_, thick, rise, ribs, seg=10, per=34):
    n = int(turns * per); ph = np.linspace(0, turns * 2 * np.pi, n); rho = R_ * np.exp(k_ * (ph - ph[-1])); c = np.stack([rho * np.cos(ph), rho * np.sin(ph), rise * (R_ - rho)], 1); return tube(c, rho * thick * (1 + (ribs and .10) * np.sin(ph * ribs)), seg, 0)[:2]


def pipe(L):
    """broken clay tobacco pipe"""
    out = [tube([(0, 0, 0), (-L * .5, 0, .001), (-L, 0, 0)], np.linspace(.0052, .0040, 14)[:12] if False else .0045, 10)[:2]]; pr = [(.0025, -.004), (.0075, .002), (.0102, .012), (.0108, .022), (.0098, .034), (.0086, .034), (.0088, .020), (.004, .008)]; ns = 18; a = np.linspace(0, 2 * np.pi, ns, endpoint=False)
    V = np.concatenate([np.stack([rd * np.cos(a), rd * np.sin(a), np.full(ns, h)], 1) for rd, h in pr]) @ rotm((0, 1, 0), .38).T; out.append((V, grid_faces(ns, len(pr), True))); return out


def group(parts, a, z, embed, mat, tilt=None, turn=None):
    V = np.concatenate([p[0] for p in parts]); R_ = rotm((1, 0, 0), tilt if tilt is not None else r2.normal() * .35); V = V @ R_.T; h = np.ptp(V[:, 2]); p, n = at(a % (2 * np.pi), z); B = basis(n) @ rotm((0, 0, 1), r2.uniform(0, 6.28) if turn is None else turn); cz = (V[:, 2].max() + V[:, 2].min()) / 2; i = 0
    for v, f in parts:
        w = V[i:i + len(v)] - [0, 0, cz]; i += len(v); mb.add(w @ B.T + p + n * h * (.5 - embed), f, None, mat)


for a, z, L_, w in [(.45, -4.33, .13, .0068), (1.05, -4.31, .10, .0055), (1.55, -3.95, .19, .0100), (2.95, -3.87, .11, .0058), (3.6, -4.62, .22, .0115), (4.3, -4.47, .12, .0062), (5.2, -4.75, .16, .0085), (5.9, -3.70, .09, .0050)]:
    group(longbone(L_, w), a, z, r2.uniform(.12, .40), BONE)
for a, z in [(1.75, -4.02), (1.82, -4.10), (1.71, -4.17), (3.75, -4.75), (3.83, -4.83)]:      # ribs
    t = np.linspace(-1.1, 1.1, 18); R_ = r2.uniform(.06, .09); group([tube(np.stack([R_ * np.sin(t), R_ * np.cos(t) - R_, np.zeros(18)], 1), np.interp(t, [-1.1, -.8, .9, 1.1], [.0045, .0032, .0028, .0016]), 7, .1, 2)[:2]], a, z, .3, BONE)
for a, z, L_, tn in [(.98, -4.62, .085, .4), (3.15, -4.08, .060, 2.0), (5.05, -4.12, .10, 1.0)]:
    group(pipe(L_), a, z, .20, CLAY, r2.normal() * .3, tn)
for k in range(13):
    v, f = spiral(r2.uniform(.008, .0125), 4.2, .125, .46, .75, 0, 9, 22); seat(v, f, r2.uniform(0, 6.283), -r2.uniform(3.2, 5.3), r2.uniform(.05, .35), SHELLM)
for a, z, R_ in [(2.2, -4.72, .062), (4.95, -4.66, .085), (.2, -4.80, .048)]:      # ammonites in the chalk
    v, f = spiral(R_, 4.0, .105, .30, 0, 15, 12, 60); seat(v * [1, 1, .8], f, a, z, .42, CHALK)
for k in range(9):
    v, f = rock((r2.uniform(.015, .034), r2.uniform(.012, .024), .0034), 3, 500 + k, .9, .06); seat(v @ rotm((1, 0, 0), r2.normal() * .5).T, f, r2.uniform(0, 6.283), -r2.uniform(3.3, 5.3), .2, SHERD if k % 3 else CLAY)
# droppings and dry bedding on the worn ledges
for a_, z_, w_, out_ in LEDGES:
    for k in range(46):
        a = a_ + r2.normal() * w_ * .42; p, n = at(a % (2 * np.pi), z_ + .012); p2, _ = at(a % (2 * np.pi), z_ - .035); q_ = p + (p2 - p) * r2.uniform(.1, .95); v, f = ico(1)
        if k < 22:
            mb.add(v * r2.uniform(.0036, .0052) + q_ + UP * .004, f, None, SOIL, (.2, .5, .35))
        L_ = r2.uniform(.05, .16); d_ = np.array([-math.sin(a), math.cos(a), 0]) * r2.choice([-1, 1]) + r2.normal(size=3) * [.5, .5, .12]; P = gnarl(q_ + UP * .005, d_, L_, r2, .25, lambda q, d, s: -UP * .05, L_ / 6); v, f, uv = tube(P, .0006, 3, caps=False); mb.add(v, f, uv, GRASS, (.6, 1., 0))
# curtains of fine roots hanging from the overhangs
CURT = [(.15, -3.45, .30, 80), (1.35, -3.62, .34, 95), (2.35, -4.15, .22, 60), (3.35, -3.50, .40, 110), (3.95, -4.40, .20, 55), (5.10, -3.75, .30, 85), (5.75, -4.35, .24, 60), (1.95, -4.75, .18, 40), (.75, -5.25, .30, 60), (2.75, -5.35, .34, 70), (4.75, -5.20, .26, 55), (5.95, -5.40, .22, 40)]
for a_, z_, w_, cnt_ in CURT:
    for k in range(cnt_):
        a = a_ + r2.normal() * w_ * .55; z = z_ + r2.normal() * .05 - .10 * ((a - a_) / w_) ** 2; p, n = at(a % (2 * np.pi), z); L_ = r2.uniform(.16, .95) * math.exp(-.5 * ((a - a_) / w_) ** 2) + .08; rd = r2.uniform(.0006, .0026) * (1.5 if r2.random() < .08 else 1); swing = r2.uniform(.25, 1.6)
        P = gnarl(p - n * .02, n * swing + r2.normal(size=3) * .25 - UP * .25, L_, r2, .30, lambda q, d, s: -UP * (.35 + .4 * s), L_ / 13); v, f, uv = tube(P, np.linspace(rd, rd * .3, len(P)), 4 if rd < .0016 else 6, .15, k % 50, caps=False, tile=.1)
        mb.add(v, f, uv, ROOT if rd > .0013 else HAIR, (r2.random() * .7, r2.random() * .6, 0) if rd > .0013 else (r2.random() * .6, 0, 0))
        for j in range(int(r2.integers(0, 5))):
            hairroot(mb, HAIR, P[int(r2.integers(3, len(P)))], r2.normal(size=3), r2.uniform(.02, .09), r2, rad=r2.uniform(.0002, .0004), n=5)
print('ground finds', mb.n, time.time() - t0, flush=True)
# hair roots: a dense fringe under the turf, thinning with depth
for k in range(2000):
    z = -(.045 + abs(r.normal()) * .11) if k < 1200 else -(.1 + 4.0 * r.random() ** 2.2)
    a = r.uniform(0, 6.283); p, n = at(a, z); ln = r.uniform(.03, .16) * (1 if r.random() < .85 else 1.9)
    hairroot(mb, HAIR, p - n * .005, n * r.uniform(.4, 1.2) + r.normal(size=3) * .45 - UP * .3, ln, r, rad=r.uniform(.00022, .00055), n=8, grav=r.uniform(.3, 1.))

# ---- turf: grass, bents, daisies
def ground(a, out):
    rr = rim[int(a / (2 * np.pi) * nu) % nu] + out; return np.array([rr * math.cos(a), rr * math.sin(a), 0.])


def blade(a, out, ln, w, lean_in, stiff, dry):
    b = ground(a, out); b[2] = -.012 if out > .02 else -.035; inn = -np.array([math.cos(a), math.sin(a), 0]); sd0 = np.array([-math.sin(a), math.cos(a), 0])
    h = inn * lean_in + sd0 * r.normal() * .45; hl = np.linalg.norm(h) + 1e-6; hd = h / hl; n = 7; t = np.linspace(0, 1, n)
    el = math.atan2(1, hl); end = el - (1 - stiff) * r.uniform(1.0, 2.7); an = el + (end - el) * t ** 1.4; dl = ln / (n - 1)
    x = np.concatenate([[0], np.cumsum(np.cos(an[:-1]) * dl)]); z = np.concatenate([[0], np.cumsum(np.sin(an[:-1]) * dl)])
    P = b + hd * x[:, None] + UP * z[:, None]; sd = np.array([-hd[1], hd[0], 0]); tw = r.normal() * .9 * t
    nn = -hd * np.sin(an)[:, None] + UP * np.cos(an)[:, None]; S_ = sd * np.cos(tw)[:, None] + nn * np.sin(tw)[:, None]
    v, f, uv = strip(P, S_, w * np.interp(t, [0, .25, .7, 1], [.7, 1, .72, .04]), .35, nn, 1)
    c = np.zeros((len(v), 3)); c[:, 0] = np.clip(np.repeat(t, 3) * .5 + r.random() * .6, 0, 1); c[:, 1] = np.clip(dry + np.repeat(smooth(.75, 1, t), 3) * r.random() * .7, 0, 1); mb.add(v, f, uv, GRASS, c)


clump = pn(5, 50, 3)
for k in range(9500):
    a = r.uniform(0, 6.283); cl = clump[int(a / 6.2832 * nu) % nu]
    if r.random() > .60 + cl * 1.1:
        continue
    out = abs(r.normal()) * .11 - .015; hang = out < .035 and r.random() < .42
    ln = r.uniform(.05, .17) * (1 + .9 * max(0, cl)) * (1.25 if r.random() < .12 else 1)
    blade(a, out, ln * (1.15 if hang else 1), r.uniform(.0010, .0027), r.uniform(.5, 1.6) if hang else r.normal() * .35 + .28, r.uniform(0, .35) if hang else r.uniform(.15, .92), 1. if r.random() < (.35 if hang else .10) else r.random() ** 3 * .35)
for k in range(30):       # bents, the flowering stems of the grass
    a = r.uniform(0, 6.283); b = ground(a, abs(r.normal()) * .12); inn = -np.array([math.cos(a), math.sin(a), 0]); ln = r.uniform(.16, .30)
    P = gnarl(b, UP + inn * r.uniform(0, .5) + r.normal(size=3) * .1, ln, r, .05, lambda p, d, s: inn * .018 - UP * .02, .03); Q = resample(P, 9)
    v, f, uv = tube(Q, np.linspace(.0007, .0003, 9), 4, caps=False); mb.add(v, f, uv, GRASS, (.7, .55, 0))
    top = resample(P[-4:], 26)
    for j in range(26):
        d = r.normal(size=3) * .5 + (top[-1] - top[0]) / np.linalg.norm(top[-1] - top[0]); d /= np.linalg.norm(d); s = np.cross(d, r.normal(size=3)); s /= np.linalg.norm(s)
        p0 = top[j] + s * r.uniform(0, .004) * (1 - j / 40); t = np.linspace(0, 1, 4); v, f, uv = strip(p0 + d * (t * .0055)[:, None], np.tile(s, (4, 1)), np.array([.0002, .0008, .0006, .0001]), .5, np.tile(np.cross(s, d), (4, 1)), 1); mb.add(v, f, uv, GRASS, (.6, .85, 0))
for k in range(76):
    a = r.uniform(0, 6.283) if k % 3 else r.choice([.9, 2.5, 4.2]) + r.normal() * .25
    out = abs(r.normal()) * .05; b = ground(a, out); inn = -np.array([math.cos(a), math.sin(a), 0]); h = r.uniform(.075, .17); hang = k in (4, 11, 23, 30, 37, 44)
    lean = inn * r.uniform(.25, 1.3) + np.array([r.normal(), r.normal(), 0]) * .15; tp = b + (UP + lean) / np.linalg.norm(UP + lean) * h
    fac = UP * r.uniform(.3, 1) + lean * 1.1 + r.normal(size=3) * .25
    if hang:
        b = ground(a, .0); tp = b + inn * .07 - UP * .03; fac = inn * .8 - UP * .35
    daisy(mb, b, tp, fac, DM, r, False, r.choice([1., 1., .8, .45]), r.uniform(1.05, 1.4))
o = mb.obj('ERT_mouth', C)
print('tris', tris(o.data), 'time', time.time() - t0)
save('mouth')
