"""bake the cloud sea into one VDB: density, sun (light of the low sun with soft depth), amb (sky light, rgb), glow (balloon light).
room 12 blender -b --factory-startup --python-exit-code 3 -P clouds.py -- --h 0.0031 --out clouds_r3.vdb"""
import sys, time, os; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
import openvdb as vdb
a = args(h="0.0031", out="/root/work/christmas/w_balloon/clouds_r3.vdb"); h = float(a["h"]); rng = np.random.default_rng(24); T0 = time.time()
say = lambda *x: print(round(time.time() - T0, 1), *x, flush=True)
X0 = np.array([-.78, -.78, -.72]); n = (np.array([1.56, 1.56, 1.10]) / h).astype(int); f4 = np.float32
xs, ys, zs = [(X0[i] + h * np.arange(n[i])).astype(f4) for i in range(3)]
SUN = np.array([.80, .55, .20]); SUN = SUN / np.linalg.norm(SUN); BAL = np.array([-.06, -.12, .10]); MOUNT = np.array([-.40, .34])
def bw(x, cell, m):
    """cubic B-spline weights from lattice m to positions x"""
    u = (x - x[0]) / cell + 1.0; i = np.floor(u).astype(int); f = u - i; W = np.zeros((len(x), m), f4)
    for k, w in enumerate([(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6]): np.add.at(W, (np.arange(len(x)), np.clip(i - 1 + k, 0, m - 1)), w.astype(f4))
    return W
def noise(axes, cell, r=rng):
    """smooth noise about -1..1, cell may differ per axis"""
    cell = np.broadcast_to(cell, len(axes)); ms = [int((x[-1] - x[0]) / c) + 4 for x, c in zip(axes, cell)]; L = r.uniform(-1, 1, ms).astype(f4) * 1.9
    for d, (x, c, m) in enumerate(zip(axes, cell, ms)): L = np.moveaxis(np.tensordot(bw(x, c, m), np.moveaxis(L, d, 0), (1, 0)), 0, d)
    return L
gx, gy = np.meshgrid(xs, ys, indexing="ij"); ss = lambda a_, b_, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a_) / (b_ - a_), 0, 1))
def base(x, y): return -.265 + .245 * (y + .1) / .8 - .035 * ss(-.25, -.75, y) - .03 * ss(.3, .7, x)
# clue: two grooves, on a calm slope right of the balloon
gu = np.linspace(0, 1, 60); G0 = np.stack([.095 + .20 * gu + .035 * np.sin(gu * 2.6), -.475 + .43 * gu], 1)
gt = np.gradient(G0, axis=0); gt /= np.linalg.norm(gt, axis=1)[:, None]; gn = np.stack([-gt[:, 1], gt[:, 0]], 1)
dgr = np.full(gx.shape, 9.0, f4)                                      # distance to the middle line of the clue
for p in G0: dgr = np.minimum(dgr, np.hypot(gx - p[0], gy - p[1]))
calm = 1 - ss(.040, .085, dgr)
B0 = base(gx, gy); ram = -.425 + .66 * np.clip(gy + .50, -.05, .50) - .5 * np.clip(gy - .0, 0, 1)                      # a long bank that faces us, for the clue
H = B0 + np.exp(-(dgr / .160) ** 3) * np.maximum(ram - B0, -.02) + (1 - calm) * (.030 * noise((xs, ys), .22) + .016 * noise((xs, ys), .09))
def Hat(x, y): return H[np.clip(((x - X0[0]) / h).astype(int), 0, n[0] - 1), np.clip(((y - X0[1]) / h).astype(int), 0, n[1] - 1)]
S = np.maximum(zs[None, None] - H[..., None], np.minimum(H - .085, -.43 + .05 * noise((xs, ys), .15))[..., None] - zs[None, None]).astype(f4) * .8
HOLES = [(-.33, -.525, .135, .068), (.075, -.615, .120, .055), (.40, -.500, .095, .060), (-.10, -.505, .050, .030)]                # openings to the city: x, z, half width, half height
def opening(x, y, z): g = 1 + .9 * np.clip(y + .60, 0, 1); z = z + .14 * (y + .56); return np.min([(np.sqrt(((x - cx) / rx / g) ** 2 + ((z - cz) / rz / g) ** 2) - 1) * min(rx, rz) for cx, cz, rx, rz in HOLES], 0)
R3 = np.sqrt(gx[..., None] ** 2 + gy[..., None] ** 2 + zs[None, None] ** 2); S = np.maximum(S, R3 - .768); say("base", S.shape)
def splat(C, Rr, k=.30):
    lo = np.floor((C - (Rr * 1.5 + .006)[:, None] - X0) / h).astype(int); hi = np.ceil((C + (Rr * 1.5 + .006)[:, None] - X0) / h).astype(int) + 1; lo = np.clip(lo, 0, n); hi = np.clip(hi, 0, n)
    for c, r, l, u in zip(C, Rr, lo, hi):
        if (u - l).min() < 1: continue
        B = S[l[0]:u[0], l[1]:u[1], l[2]:u[2]]; d = np.sqrt((xs[l[0]:u[0], None, None] - c[0]) ** 2 + (ys[None, l[1]:u[1], None] - c[1]) ** 2 + (zs[None, None, l[2]:u[2]] - c[2]) ** 2) - r
        kk = r * k; q = np.clip(.5 + .5 * (B - d) / kk, 0, 1); B[...] = B + (d - B) * q - kk * q * (1 - q)
def sample(C):
    i = np.clip(((C - X0) / h).astype(int), 0, n - 1); return S[i[:, 0], i[:, 1], i[:, 2]]
def children(C, Rr, m, lo, hi, up=.35):
    d = rng.normal(size=(len(C), m, 3)); d[..., 2] += up; d /= np.linalg.norm(d, axis=-1, keepdims=True); r = Rr[:, None] * rng.uniform(lo, hi, (len(C), m)); c = C[:, None] + d * (Rr[:, None] * rng.uniform(.82, 1.02, (len(C), m)))[..., None]
    c = c.reshape(-1, 3); r = r.ravel(); q = np.hypot(c[:, 0:1] - G0[None, :, 0], c[:, 1:2] - G0[None, :, 1]).min(1)
    cm = CM[np.clip(((c[:, 0] - X0[0]) / h).astype(int), 0, n[0] - 1), np.clip(((c[:, 1] - X0[1]) / h).astype(int), 0, n[1] - 1)]; ok = (rng.random(len(c)) < cm) & (sample(c) > -.55 * r) & (np.linalg.norm(c, axis=1) + r < .783) & (q - r > .034) & (np.linalg.norm(c - BAL * (1, 1, 1.6), axis=1) > .215); ok &= r > max(.0024, .8 * h); return c[ok], r[ok]
CM = np.clip(.62 + .75 * noise((xs, ys), .16), .22, 1)                 # where the air boils and where it lies calm
# big heads: field of domes that get smaller with distance, and towers as stacks
P = []; Q = []
for _ in range(6000):
    x, y = rng.uniform(-.73, .73, 2); far = (y + .7) / 1.4
    if np.hypot(x, y) > .725: continue
    r = rng.uniform(.045, .115) * (1.15 - .75 * far); c = np.array([x, y, Hat(np.array([x]), np.array([y]))[0] + r * rng.uniform(-.25, .25)])
    if np.hypot(x - G0[:, 0], y - G0[:, 1]).min() < r + .05: continue
    if all(np.linalg.norm(c - p) > (r + q) * .72 for p, q in zip(P, Q)): P.append(c); Q.append(r)
def tower(x, y, top, r0, m=6, w=1.0):
    """a cluster of turrets on a broad foot: each climbs on its own, leans and ends at its own height"""
    z0 = float(Hat(np.array([x]), np.array([y]))[0])
    for k in range(m):
        an = rng.uniform(0, 6.28); of = 0 if k == 0 else r0 * rng.uniform(.6, 1.6) * w; hh = (top - z0) * (1.0 if k == 0 else rng.uniform(.28, .86)); q = np.array([x + of * np.cos(an), y + of * np.sin(an) * .8, z0 - .02]); rr = r0 * (.80 if k == 0 else rng.uniform(.45, .75)); zt = z0 + hh; lean = rng.normal(0, .25, 2)
        while q[2] + rr * .9 < zt:
            P.append(q.copy()); Q.append(rr * rng.uniform(.85, 1.15)); st = rr * rng.uniform(.45, .8); q = q + np.array([lean[0] * st + rng.normal(0, rr * .28), lean[1] * st + rng.normal(0, rr * .28), st]); rr *= rng.uniform(.88, 1.04); rr = max(rr, .022)
tower(.52, .16, .28, .115, 9); tower(.42, .40, .10, .07, 6); tower(.05, .55, .10, .055, 6); tower(-.63, .02, .07, .085, 7); tower(.62, -.16, -.04, .075, 5); tower(-.16, .56, .05, .045, 5); tower(-.50, -.30, -.15, .07, 5); tower(.22, .62, .04, .04, 4); tower(-.05, -.58, -.33, .06, 4)
P = np.array(P); Q = np.array(Q); ok = np.linalg.norm(P, axis=1) + Q < .782; P, Q = P[ok], Q[ok]; splat(P, Q); say("heads", len(P))
C, r = P, Q; lv = [(18, .26, .58), (15, .24, .58), (11, .28, .60)]
for m, lo, hi in lv: C, r = children(C, r, m, lo, hi); C, r = (C[:150000], r[:150000]); splat(C, r); say("level", len(C), r.min().round(4), r.max().round(4))
# lower front: hanging heads against the glass, with openings through which the city shows. Own chance numbers, so the sea above stays as it was
rA, rng = rng, np.random.default_rng(91); front = np.maximum(np.maximum(np.abs(R3 - .650) - .030, np.maximum(zs[None, None] + .42, -.650 + .05 * noise((xs, ys), .13, rng)[..., None] - zs[None, None])), gy[..., None] + .02); S = np.minimum(S, front.astype(f4)); del front; P = []; Q = []
for _ in range(9000):
    an = rng.uniform(np.pi * 1.02, np.pi * 1.98); z = rng.uniform(-.630, -.33); r = .022 + .048 * rng.random() ** 1.6; q = np.sqrt((rng.uniform(.700, .762) - r) ** 2 - z ** 2); c = np.array([q * np.cos(an), q * np.sin(an), z])
    if opening(*c) < r * .85 or c[2] > Hat(c[:1], c[1:2])[0] + .4 * r or np.hypot(c[0] - G0[:, 0], c[1] - G0[:, 1]).min() < r + .045: continue
    if all(np.linalg.norm(c - p) > (r + q_) * .47 for p, q_ in zip(P, Q)): P.append(c); Q.append(r)
C, r = np.array(P), np.array(Q); splat(C, r); CM[:] = .9; say("curtain", len(C))
for m, lo, hi in lv: C, r = children(C, r, m, lo, hi, .1); ok = opening(*C.T) > .3 * r; C, r = C[ok][:90000], r[ok][:90000]; splat(C, r); say("curtain level", len(C))
OP = np.maximum(opening(gx[..., None], gy[..., None], zs[None, None]), gy[..., None] + .06).astype(f4) + .028 * noise((xs, ys, zs), .055, rng) + .012 * noise((xs, ys, zs), .02, rng); S = np.maximum(S, -OP).astype(f4); del OP; rng = rA
S += .0075 * noise((xs, ys, zs), .040) + .0050 * noise((xs, ys, zs), .017) + .0034 * noise((xs, ys, zs), .0085)
# the clue: cut along the real surface under each line
sm = np.where(S < 0, zs[None, None], -9).max(2)                        # top of the cloud seen from above
for s_ in (-1, 1):
    L = G0 + gn * .024 * s_; zc = np.array([np.median(sm[np.hypot(gx - p[0], gy - p[1]) < .014]) for p in L]); zc = np.convolve(np.pad(zc, 6, mode="edge"), np.ones(13) / 13, "valid"); f = np.clip(np.minimum(gu, 1 - gu) / .10, 0, 1) ** .5
    cap = [(np.array([p[0], p[1], z - .001]), .0120 * q) for p, z, q in zip(L, zc, f) if q > .05]
    fine = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] * (1 - t) + p1[1] * t) for (p0, p1) in zip(cap[:-1], cap[1:]) for t in (0, .33, .66)]
    for c, r_ in fine:
        l = np.clip(((c - r_ * 2.2 - X0) / h).astype(int), 0, n); u = np.clip(((c + r_ * 2.2 - X0) / h).astype(int) + 2, 0, n); B = S[l[0]:u[0], l[1]:u[1], l[2]:u[2]]
        d = np.sqrt((xs[l[0]:u[0], None, None] - c[0]) ** 2 + (ys[None, l[1]:u[1], None] - c[1]) ** 2 + ((zs[None, None, l[2]:u[2]] - c[2]) / 1.35) ** 2) - r_; B[...] = np.maximum(B, -d)
say("clue", zc.round(3)[::10])
wn = noise((xs, ys, zs), (.10, .07, .035)); wf = noise((xs, ys, zs), (.03, .022, .012))
edge = .0055 + .010 * ss(.1, .8, wn) ; dn = ss(0, 1, np.clip(-S / edge, 0, 1))
# underside: thins out into rags, holes to the land below
low = ss(-.37, -.54, zs[None, None] - .06 * noise((xs, ys), .2)[..., None]) * ss(-.38, -.12, gy)[..., None]; low = np.maximum(low, ss(-.60, -.70, zs[None, None])); dn *= 1 - low * ss(-.45, .35, wn + .5 * wf); dn *= 1 - .75 * low
veil = np.clip(wn * .8 + wf * .55 - .28, 0, 1); hh = zs[None, None] - H[..., None]; veil *= np.exp(-(hh / .045) ** 2) * (1 - calm[..., None]) * .10 + .035 * ss(-.32, -.45, zs[None, None]) * ss(-.72, -.6, zs[None, None])
E1 = np.array([G0[-1, 0], G0[-1, 1], zc[-1]]); wt = np.linspace(0, 1, 26); W1 = E1 + np.stack([.010 + .125 * wt, .02 + .13 * wt, .004 + .085 * wt ** 1.5], 1)       # thin wisps that rise where the lines end
for k, sd in enumerate((-.030, -.010, .012, .031)):
    for j, p in enumerate(W1): c = p + np.array([sd * .8, -sd * .6, .006 * np.sin(j * .5 + k * 2)]); rr = .0070 + .0075 * wt[j]; l = np.clip(((c - rr * 3 - X0) / h).astype(int), 0, n); u = np.clip(((c + rr * 3 - X0) / h).astype(int) + 2, 0, n); b = (slice(l[0], u[0]), slice(l[1], u[1]), slice(l[2], u[2])); d = ((xs[b[0], None, None] - c[0]) ** 2 + (ys[None, b[1], None] - c[1]) ** 2 + (zs[None, None, b[2]] - c[2]) ** 2) / rr ** 2; veil[b] = np.maximum(veil[b], .060 * (1 - .75 * wt[j]) * np.exp(-d) * np.clip(.75 + 1.1 * wf[b], 0, 1.6))
dn = np.maximum(dn, veil) * (1 - ss(.772, .785, R3)); dn[dn < .002] = 0; dn = dn.astype(f4); del S, wn, wf, veil, edge, low; say("density", float((dn > 0).mean()))
K = 230.0
def march(D, v, st):
    """optical depth from every place towards direction v"""
    ax = int(np.argmax(np.abs(v))); D = np.moveaxis(D, ax, 0); fl = v[ax] > 0; D = D[::-1] if fl else D; o = [i for i in range(3) if i != ax]; s = [v[i] / abs(v[ax]) for i in o]; le = st / abs(v[ax]); T = np.zeros_like(D); cur = np.zeros(D.shape[1:], f4)
    def sh(c, q, axis):
        r = np.zeros_like(c); f = abs(q)
        if axis == 0: (r.__setitem__(slice(None, -1), c[1:]) if q > 0 else r.__setitem__(slice(1, None), c[:-1]))
        else: (r.__setitem__((slice(None), slice(None, -1)), c[:, 1:]) if q > 0 else r.__setitem__((slice(None), slice(1, None)), c[:, :-1]))
        return c * (1 - f) + r * f
    for i in range(1, len(D)): cur = sh(sh(cur + D[i - 1] * le, s[0], 0), s[1], 1); T[i] = cur
    T = T[::-1] if fl else T; return np.moveaxis(T, 0, ax)
t = march(dn, SUN, h) * K; sun = (.72 * np.exp(-t * .55) + .22 * np.exp(-t * .16) + .06 * np.exp(-t * .045)).astype(f4); del t; say("sun")
m2 = (n // 2) * 2; d2 = dn[:m2[0], :m2[1], :m2[2]].reshape(m2[0] // 2, 2, m2[1] // 2, 2, m2[2] // 2, 2).mean((1, 3, 5)); h2 = 2 * h; amb = np.zeros((*d2.shape, 3), f4)
for v, c in [((0, 0, 1), (.026, .048, .130)), ((-.75, 0, .66), (.026, .042, .105)), ((0, -.75, .66), (.016, .026, .066)), ((0, -1, .12), (.006, .009, .022)), ((.8, .1, .6), (.085, .032, .045)), ((.3, .85, .45), (.095, .036, .038)), ((-.45, -.45, .77), (.020, .032, .085)), ((0, 0, -1), (.008, .007, .010)), ((0, .55, -.84), (.014, .008, .007)), ((0, -.95, -.30), (.003, .005, .012)), ((-.62, -.70, .30), (.012, .018, .040))]:
    v = np.array(v, float); v /= np.linalg.norm(v); t = march(d2, v, h2) * K; amb += (.7 * np.exp(-t * .28) + .3 * np.exp(-t * .06))[..., None] * np.array(c, f4)
say("sky"); I = np.argwhere(d2 > 0); p = X0 + h2 * (I + .5); v = BAL - p; dist = np.linalg.norm(v, axis=1); t = np.zeros(len(p), f4)
for j in range(1, 41):
    q = ((p + v * (np.clip((j - .5) / 40, 0, 1) * np.minimum(1, .22 / dist))[:, None] - X0) / h2).astype(int); q = np.clip(q, 0, np.array(d2.shape) - 1); t += d2[q[:, 0], q[:, 1], q[:, 2]] * np.minimum(dist, .22) / 40 * K
g = (.65 * np.exp(-t * .40) + .35 * np.exp(-t * .08)) * (.16 ** 2 / (dist ** 2 + .05 ** 2)) ** 1.25; glow = np.zeros(d2.shape, f4); glow[tuple(I.T)] = g; say("glow")
grids = []
def put(name, A, st, vec=False):
    g = (vdb.Vec3SGrid if vec else vdb.FloatGrid)(); g.copyFromArray(A.astype(f4) if not vec else A.astype(f4)); g.name = name; tr = vdb.createLinearTransform(voxelSize=st); tr.postTranslate(tuple(map(float, X0 + (st / 2 - h / 2 if st > h else 0)))); g.transform = tr; g.gridClass = vdb.GridClass.FOG_VOLUME if name == "density" else g.gridClass; grids.append(g); say(name, g.activeVoxelCount())
near = np.zeros_like(dn, bool); near[1:-1, 1:-1, 1:-1] = dn[1:-1, 1:-1, 1:-1] > 0
for ax in range(3): near |= np.roll(near, 1, ax) | np.roll(near, -1, ax)
n2 = d2 > 0
for ax in range(3): n2 |= np.roll(n2, 1, ax) | np.roll(n2, -1, ax)
put("density", dn, h); put("sun", sun * near, h); put("amb", amb * n2[..., None], h2, True); put("glow", glow, h2)
vdb.write(a["out"] + ".tmp.vdb", grids=grids); os.replace(a["out"] + ".tmp.vdb", a["out"]); np.savez("/root/work/christmas/w_balloon/surf.npz", H=H, sm=sm, xs=xs, ys=ys, G0=G0, end=E1); say("wrote", os.path.getsize(a["out"]) / 1e6, "MB")
