"""World 7 helper: honeybees, in plain numpy. One anatomy for the queen and her workers.
Lengths are in 'head units': a compound eye has radius 0.156. Every body part is built in its own frame: x = her right, y = forward, z = up."""
from w7_geo import *

EYE = np.array([.27, .02, .03]); EN = unit([.74, .62, .26])          # centre and facing of her right eye; the left one is the mirror image
RIM = .058                                                            # height of the socket's edge above the eye's centre

def head_sdf(P, er=(.156, .156, .156), hole=.1592, seat=.172):
    q = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1).astype('f4')
    d = ell(q, (0, -.01, .05), (.335, .195, .30)); d = smin(d, ell(q, (0, -.03, .23), (.20, .15, .125)), .08)           # skull, vertex
    d = smin(d, ell(q, (0, .155, .06), (.10, .06, .17)), .08); d = smin(d, ell(q, (.15, .03, -.20), (.115, .115, .17)), .07)   # forehead, cheeks
    cl = ell(q, (0, .125, -.175), (.150, .105, .150)); d = smin(d, cl, .035)                                           # the shield over the mouth
    d = smax(d, -(np.abs(cl - .004) + np.abs(np.linalg.norm(q - np.array([0, .16, -.16], 'f4'), axis=-1) - .17) * .0 - .0075 + .5 * np.maximum(0, -(q[..., 2] + .30))), .010)   # groove round it
    d = smin(d, ell(q, (0, .135, -.335), (.085, .050, .055)), .018)                                                    # upper lip
    s = np.array([.070, .212, .012], 'f4'); r = np.linalg.norm(q - s, axis=-1); d = smin(d, r - .036, .02); d = smax(d, -(r - .026), .006)    # sockets of the antennae
    c = EYE.astype('f4'); k = q - c; e = np.linalg.norm(k / (np.array(er, 'f4') / er[0]), axis=-1); n = EN.astype('f4')
    d = smin(d, e - seat, .035); d = np.maximum(d, (k @ n) - RIM) if hole else d
    return np.maximum(d, hole - e) if hole else d

def fit(Vfrom):      # frame of an eye: rotation taking +z to its facing, +y towards the top of the head
    return facing(Vfrom, (0, 0, 1))
def eye_rim(g, side, fine=160, mat='rim'):
    """The raised edge of the socket: a rounded collar with a bead line, following the globe."""
    M = fit(EN * [side, 1, 1]); c = EYE * [side, 1, 1]; p = np.array([(.215, -.022), (.200, .004), (.186, .030), (.178, .044), (.1725, .0500), (.1700, .0492), (.1675, .0508), (.1655, .0590), (.1615, .0650), (.1560, .0665), (.1515, .0640), (.1492, .0590), (.1500, .0550), (.1530, .0460)])
    V, F = lathe(p, fine); a = np.arctan2(V[:, 1], V[:, 0]); R_ = np.hypot(V[:, 0], V[:, 1]); w = ss(.166, .172, R_) * (1 - ss(.176, .19, R_)); V = V + unit(V) * ((np.sin(a * 72) * .0011) * w + .0016 * np.sin(a * 5 + 1) * ss(.165, .20, R_))[:, None]
    g.add((V, F), mat, M, c, rnd=.5, a=np.c_[ss(.150, .172, R_), np.sin(a * 72) * w * .5 + .5, 0 * a]); return g
def lens_eye(g, side, er, n=2600, mat='eye2', bowl=True, seg=6):
    """A compound eye of little domes in a six-sided lattice, wrapped over an oval."""
    M = fit(EN * [side, 1, 1]); c = EYE * [side, 1, 1]; er = np.asarray(er, float)[[0, 2, 1]]; cap = 1.35      # radians from the middle of the eye to its edge
    if bowl: V, F = lathe(np.array([(math.sin(t), math.cos(t)) for t in np.linspace(cap * 1.05, 1e-4, 12)]), 28); g.add((V * er * .992, F), mat, M, c, rnd=.5)
    if not n: return g
    a = math.sqrt(PI * (2 * math.sin(cap / 2)) ** 2 / (n * 2.598)); p = hexgrid(a, 2 * math.sin(cap / 2) - a * .4); r = np.hypot(*p.T); t = 2 * np.arcsin(r / 2); f = np.arctan2(p[:, 1], p[:, 0]); N = np.c_[np.sin(t) * np.cos(f), np.sin(t) * np.sin(f), np.cos(t)]
    k = Geo(); P6 = ngon(6, 1.0); k.add(grid(np.array([np.c_[P6 * 1.0, np.full(6, -.12)], np.c_[P6 * .82, np.full(6, .16)], np.c_[P6 * .45, np.full(6, .36)], np.c_[P6 * .02, np.full(6, .42)]]), wrap_v=True), mat)
    z = N; x = unit(np.cross([0, 1, 0], z)); M3 = np.stack([x, np.cross(z, x), z], -1); g.many(k, (N * er) @ M.T + c, M @ M3, a * er.mean() * .985); return g

def head(g, H, rng, h=.02, eyes=(1, -1), er=(.156, .156, .156), lens=0, hole=.1592, furn=2500, hl=1.0, rim=0, fine=False):
    f = lambda P: head_sdf(P, er, hole, .172 if hole else er[0] - .022); V, F = nets(f, (-.50, -.30, -.46), (.50, .32, .42), h); N = unit(grad(f, V, h * .5)); ez = np.abs(np.abs(V[:, 0]) - .27)
    g.add((V, F), 'chitin', a=np.c_[ss(.10, .30, V[:, 2]) * .5, ss(.06, -.06, V[:, 2] + .10 + ez * .2) * ss(.16, .10, np.abs(V[:, 0])) * ss(.08, .14, V[:, 1]), np.zeros(len(V))], rnd=.5)
    for s in eyes: lens_eye(g, s, er, lens)
    if rim: [eye_rim(g, s, rim) for s in (1, -1)]
    for x, y, z, r in ((0, .075, .338, .030), (-.062, .045, .345, .027), (.062, .045, .345, .027)): g.add(ball(r, 20, 12), 'ocellus', t=(x, y, z - .004), rnd=.5); g.add(lathe([(r * 1.35, -.014), (r * 1.22, .004), (r * 1.02, .008), (r * .98, 0)], 24), 'chitin', facing((x * 1.5, .25, 1)), (x, y, z - .002), rnd=.5)
    # jaws, and the tongue folded between them
    for s in (-1, 1):
        p = curve([(s * .128, .055, -.300), (s * .135, .100, -.385), (s * .090, .135, -.455), (s * .018, .145, -.495)], 14); g.add(tube(p, np.interp(np.linspace(0, 1, 14), [0, .3, .75, 1], [.040, .046, .050, .012]), 14, True, flat=.55, up=(0, 1, 0)), 'jaw', rnd=.5, a=np.linspace(0, 1, 14).repeat(14))
        p = curve([(s * .030, .060, -.36), (s * .036, .050, -.48), (s * .022, .000, -.545), (s * .012, -.10, -.53)], 10); g.add(tube(p, np.interp(np.linspace(0, 1, 10), [0, .5, 1], [.026, .022, .008]), 8, True), 'jaw', rnd=.3, a=.8)
    if furn and H is not None:
        P, N2, lk = sample(V, F, int(furn * 3), rng); NN = unit(at(N, lk)); x, y, z = P.T; ax = np.abs(x); ek = (np.stack([ax, y, z], 1) - EYE); ed = np.linalg.norm(ek, axis=1)
        bald = ss(.09, .05, np.hypot(ax, (z + .18) * .8)) * (y > .1); keep = (ed > seatk(hole)) & (rng.random(len(P)) > bald * .9) & (np.hypot(ax - .07, z - .012) + 3 * (y < .1) > .05); P, NN, ed = P[keep][:furn], NN[keep][:furn], ed[keep][:furn]; x, y, z = P.T
        top = ss(.12, .30, z); back = ss(.05, -.12, y); out = unit((np.stack([np.abs(x), y, z], 1) - EYE) * np.c_[np.sign(x), np.ones(len(x)), np.ones(len(x))]); near = ss(.30, .18, ed)[:, None]
        L = (.030 + .055 * top + .045 * back + .012 * ss(-.2, -.35, z)) * rng.uniform(.6, 1.25, len(P)) * hl; d = unit(NN + out * near * .9 + [0, 0, .25]); lie = np.c_[0 * x, .15 - .5 * top, -.35 + .5 * top] + out * near
        H.add(P - NN * .002, d, lie, L, .0021 * hl ** .3 * rng.uniform(.6, 1.1, len(P)), rng, 5, .25, .55, shade=np.clip(.48 + .26 * rng.random(len(P)) - .15 * top, 0, 1))
    return V, F, N
def seatk(h): return .166 if h else .15

def antenna(g, H, side, rng, dirs, n=14, hairs=500, base=(.070, .210, .012), ls=.34, lf=.56):
    """Elbowed: a long first joint, a bead, then ten short rings. dirs = (first joint, start of the whip, end of the whip)."""
    b = np.array(base) * [side, 1, 1]; a, u, w = [unit(np.array(q, float) * [side, 1, 1]) for q in dirs]; e = b + a * ls; t = np.linspace(0, 1, 9); p = b + a * ls * t[:, None] + np.outer(np.sin(t * PI) * .018, [0, 0, 1])
    g.add(tube(p, np.interp(t, [0, .06, .14, .5, .9, 1], [.018, .022, .017, .021, .0245, .019]), n, True), 'horn', rnd=.4, a=.3); g.add(ball(.0235, n, 8), 'horn', t=b, rnd=.4)
    g.add(ball(.0245, n, 8, (1, 1, 1.05)), 'horn', t=e, rnd=.5, a=.3); c = [e]; d = u.copy()
    for k in range(10): d = unit(u + (w - u) * (k / 9)); c.append(c[-1] + d * lf / 10 * (.8 if k == 0 else 1.0))
    c = np.array(c)
    for k in range(10):
        q = np.array([c[k] + (c[k + 1] - c[k]) * x for x in (.0, .10, .5, .90, 1.0)]); r = np.array([.0185, .0235, .0250, .0248, .0190]) * (1 if k < 9 else np.array([1, 1, .95, .7, .12])); g.add(tube(q, r * (.86 if k == 0 else 1), n), 'horn', rnd=.4 + .05 * (k % 2), a=.35 + .05 * k)
    if H is not None and hairs:
        m = hairs; k = rng.integers(0, 10, m); x = rng.random(m); q = c[k] + (c[k + 1] - c[k]) * x[:, None]; ax = unit(c[k + 1] - c[k]); r = unit(np.cross(ax, rng.normal(size=(m, 3)))); H.add(q + r * .0235, r * .8 + ax, ax, .011 * rng.uniform(.6, 1.3, m), .0010, rng, 3, .1, .3, shade=.55)
        m = hairs // 3; x = rng.random(m); q = b + a * ls * x[:, None]; r = unit(np.cross(a, rng.normal(size=(m, 3)))); H.add(q + r * .019, r + a * .5, a, .020 * rng.uniform(.6, 1.4, m), .0011, rng, 3, .2, .4, shade=.6)
    return c

def thorax_sdf(P, r):
    q = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1).astype('f4'); a, b, c = r
    d = ell(q, (0, .02 * b, 0), (a, b * .94, c)); d = smin(d, ell(q, (0, .62 * b, .08 * c), (a * .74, b * .42, c * .70)), .10); d = smin(d, ell(q, (0, -.60 * b, .34 * c), (a * .62, b * .30, c * .42)), .05)      # back, collar, the shield before the waist
    d = smin(d, ell(q, (0, -.72 * b, -.10 * c), (a * .60, b * .34, c * .66)), .08); d = smin(d, ell(q, (.60 * a, .12 * b, -.42 * c), (a * .42, b * .52, c * .46)), .08)
    return smin(d, ell(q, (.80 * a, .26 * b, .38 * c), (a * .20, b * .18, c * .14)), .03)      # cover over the wing root

class Abdomen:
    """Overlapping rings along a bent spine. s 0..1 from the waist to the tip."""
    def __init__(s, spine, rad, cuts, flat=.86, n=40, lip=.030, fine=7):
        s.c = curve(spine, 80); s.rad, s.cuts, s.flat, s.n = rad, cuts, flat, n; S_, K, L = [], [], []; cuts = [0.0] + list(cuts)
        for i in range(len(cuts) - 1):
            a, b = cuts[i], cuts[i + 1]; last = i == len(cuts) - 2
            for x in np.linspace(0, 1, fine): S_.append(a + (b - a) * x); K.append(1 + lip * (x - .35) * (0 if last else 1)); L.append((x, i))
            if not last: S_ += [b + .004, b + .002]; K += [1 + lip * .65 - .030, 1 - lip * .5 - .034]; L += [(1.0, i), (0.0, i + 1)]
        s.S, s.K, s.L = np.array(S_), np.array(K), np.array(L, float)
        s.frame()
    def frame(s):
        x = np.clip(s.S, 0, 1) * (len(s.c) - 1); i = np.minimum(x.astype(int), len(s.c) - 2); f = (x - i)[:, None]; p = s.c[i] * (1 - f) + s.c[i + 1] * f; t = unit(np.gradient(s.c, axis=0))[i]; X = np.tile([1.0, 0, 0], (len(p), 1)); Z = unit(np.cross(X, -t)); Z = Z * np.sign(Z[:, 2:] + 1e-9); r = np.interp(s.S, s.rad[0], s.rad[1]) * s.K
        a = np.arange(s.n) * TAU / s.n; under = np.where(np.sin(a) < 0, .80, 1.0); s.V = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * X[:, None] + (np.sin(a) * s.flat * under)[None, :, None] * Z[:, None]); s.up = np.broadcast_to(np.sin(a)[None], s.V.shape[:2])
    def build(s, g, mat='abdomen'):
        V, F = grid(s.V[::-1], wrap_v=True); m = np.stack([np.broadcast_to(s.L[:, :1], s.up.shape), s.up * .5 + .5, np.broadcast_to(s.L[:, 1:] / 6, s.up.shape)], -1)[::-1].reshape(-1, 3); V, F = (V, [q[:, ::-1] for q in F]) if outward(V, F) < 0 else (V, F); g.add((V, F), mat, a=m, rnd=.5); s.mesh = V, F, m; return s
def outward(V, Fs): F = Fs[0]; p = V[F]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); return np.einsum('ij,ij->', n, p.mean(1) - V.mean(0))

def leg(g, H, hip, foot, rng, up=(0, 0, 1), out=(1, 0, 0), w=1.0, n=10, lift=.34, load=0.0, hairs=160, hind=False, hm=1.0):
    """Hip, thigh up and out, shin down, five toe joints along the floor, two claws."""
    hip, foot, up, out = [np.asarray(q, float) for q in (hip, foot, up, out)]; d = foot - hip; L = np.linalg.norm(d); fl = d - up * (d @ up); hz = unit(fl + out * .15 * L)
    k0 = hip + hz * .10 * L - up * .07 * L; knee = hip + fl * .40 + up * (lift * L); an = foot - hz * .30 * L + up * .085 * L; m = lambda a, b, c, k, r, f=1.0, mt='leg': g.add(tube(curve([a, (a + b) / 2 + c, b], k), np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(r)), np.array(r) * w), n, True, flat=f), mt, rnd=.5, a=np.linspace(0, 1, k).repeat(n))
    g.add(ball(.062 * w, n, 6), 'leg', t=hip, rnd=.5); m(hip, k0, 0 * up, 4, [.056, .046, .036]); m(k0, knee, up * .02 * L, 8, [.032, .052, .054, .036, .030]); g.add(ball(.034 * w, n, 6), 'leg', t=knee, rnd=.5)
    sh = [.028, .040, .060, .066, .050] if hind else [.028, .038, .042, .036, .030]; m(knee, an, hz * .02 * L, 9, sh, .62 if hind else .9)
    t = [0, .46, .60, .73, .86, 1.0]; q = [an + (foot - an) * x + up * (.03 * L * math.sin(PI * x)) for x in t]; rr = [.034 if not hind else .048, .022, .021, .020, .017]
    for i in range(5): a, b = q[i], q[i + 1]; g.add(tube(np.array([a, a + (b - a) * .12, a + (b - a) * .7, b]), np.array([.55, .85, 1.0, .72]) * rr[i] * w, max(6, n - 3), True, flat=.7 if i == 0 else 1), 'leg', rnd=.5, a=.75 + .05 * i)
    sd = unit(np.cross(hz, up))
    for s in (-1, 1): g.add(tube(curve([foot, foot + hz * .035 * w + sd * s * .020 * w, foot + hz * .045 * w + sd * s * .030 * w - up * .028 * w], 5), np.array([.010, .009, .007, .005, .001]) * w, 5), 'leg', rnd=.9, a=1.0)
    if load:      # a full pollen basket on the hind shin
        c = knee + (an - knee) * .62 + out * .045 * w; R_ = facing(unit(an - knee), out); V, F = ball(1.0, 14, 10); V = V * (1 + .05 * Wob(int(load * 997))(V, 2.2))[:, None] * np.array([.085, .075, .150]) * w; g.add((V, F), 'pollen', R_, c, rnd=load)
    if H is not None and hairs:
        for a, b, r0, c in ((k0, knee, .046, .45), (knee, an, .048 if hind else .036, .75), (an, an + (foot - an) * .46, .03, .35)):
            k = int(hairs * c); x = rng.random(k); ax = unit(b - a); r = unit(np.cross(ax, rng.normal(size=(k, 3)))); H.add(a + (b - a) * x[:, None] + r * r0 * w * .8, r + ax * .8, ax, (.050 if hind else .038) * w * rng.uniform(.5, 1.3, k) * hm, .0017 * hm, rng, 4, .15, .5, shade=np.clip(.55 + .3 * rng.random(k), 0, 1))
    return knee, an

# ---------------------------------------------------------------- wings: outline and veins of a honeybee's fore and hind wing, length 1, y towards the trailing edge
LEAD = np.array([(0, .000), (.06, -.022), (.2, -.036), (.4, -.050), (.6, -.054), (.7, -.048), (.8, -.034), (.9, -.006), (.96, .030), (.99, .066), (1, .095)])
TRAIL = np.array([(0, .030), (.06, .070), (.15, .135), (.25, .200), (.34, .250), (.385, .262), (.42, .300), (.5, .335), (.6, .345), (.7, .330), (.8, .288), (.9, .215), (.96, .155), (.99, .120), (1, .095)])
VEINS = [([(0, .004), (.2, -.024), (.4, -.036), (.58, -.040), (.66, -.040)], 1.9), ([(0, .000), (.06, -.020), (.2, -.034), (.4, -.048), (.6, -.052), (.7, -.046), (.8, -.032), (.9, -.004), (.96, .032)], 1.4), ([(.02, .020), (.15, .036), (.30, .058)], 1.5), ([(.30, .058), (.36, .020), (.405, -.004), (.425, -.036)], 1.0),
         ([(.425, -.006), (.50, .024), (.56, .034), (.625, .072), (.70, .100), (.78, .125), (.86, .155)], .9), ([(.64, -.040), (.655, .000), (.72, .010), (.82, .004), (.905, -.002)], 1.1), ([(.56, -.040), (.565, .004), (.56, .034)], .8), ([(.565, .004), (.655, .000)], .9), ([(.655, .000), (.665, .040), (.70, .100)], .8), ([(.76, .008), (.755, .052), (.78, .125)], .8),
         ([(.30, .058), (.42, .100), (.535, .152), (.63, .205), (.70, .262)], 1.0), ([(.50, .024), (.535, .080), (.535, .152)], .8), ([(.70, .100), (.695, .160), (.655, .222)], .8), ([(.04, .040), (.16, .096), (.28, .146), (.38, .185), (.47, .262)], 1.0), ([(.30, .058), (.292, .108), (.28, .146)], .8), ([(.70, .262), (.74, .300)], .6)]
HL = np.array([(0, .000), (.2, -.020), (.45, -.034), (.7, -.026), (.9, .010), (1, .075)]); HT = np.array([(0, .030), (.12, .120), (.25, .205), (.36, .215), (.5, .240), (.7, .222), (.88, .160), (1, .075)])
HV = [([(0, .004), (.2, -.010), (.45, -.022), (.62, -.018)], 1.5), ([(.02, .020), (.2, .050), (.38, .066), (.62, .062), (.85, .070)], 1.1), ([(.45, -.020), (.50, .020), (.52, .064)], .8), ([(.2, .050), (.30, .110), (.45, .165), (.55, .200)], .9), ([(.38, .066), (.36, .130)], .7)]
def wing(g, o, U, V, L, seed=0, hindw=False, curl=.05, veins=True, nu=26, nv=9, vr=.0052, mat='wing'):
    """A wing from root o along U, its trailing edge towards V. Pleated a little, like cellophane."""
    o = np.asarray(o, float); U = unit(U); V = np.asarray(V, float); V = unit(V - U * (U @ V)); N = np.cross(U, V); ld, tr = (HL, HT) if hindw else (LEAD, TRAIL); w = Wob(700 + seed)
    surf = lambda x, y: o + (np.outer(x, U) + np.outer(y, V)) * L + np.outer((curl * x * x * .6 - .10 * y * y + .010 * np.sin(y * 42 + 4 * x) * ss(.05, .3, x) + .004 * w(np.c_[x * 5, y * 9, 0 * x])) * L, N)
    u = 1 - (1 - np.linspace(0, 1, nu)) ** 1.5; lo, hi = np.interp(u, *ld.T), np.interp(u, *tr.T); t = np.linspace(0, 1, nv); X = np.repeat(u[:, None], nv, 1); Y = lo[:, None] + (hi - lo)[:, None] * t
    g.add((lambda q: (q[0], q[1]))(grid(surf(X.ravel(), Y.ravel()).reshape(nu, nv, 3))), mat, a=np.stack([X, t[None] + 0 * X, np.full_like(X, seed % 7 / 7)], -1).reshape(-1, 3), rnd=.5)
    if veins:
        for p, r in (HV if hindw else VEINS): q = curve(p, 4 * len(p)); q[:, 1] = np.clip(q[:, 1], np.interp(q[:, 0], *ld.T), np.interp(q[:, 0], *tr.T)); P = surf(q[:, 0], q[:, 1]); g.add(tube(P, vr * r * L * np.linspace(1.15, .65, len(P)), 6), 'vein', rnd=.5)
        g.add(ball(1.0, 8, 5, (.045 * L, .012 * L, .006 * L)), 'vein', np.c_[U, V, N], surf(np.array([.655]), np.array([-.030]))[0] if not hindw else o, rnd=.5)      # the dark spot on the leading edge
    return surf

# ---------------------------------------------------------------- a worker, 1 long from face to tail, standing on z = 0, facing +y
WORKER = dict(th=(.40, .47, .39), ab=([0, .05, .16, .32, .5, .68, .84, .95, 1], [.09, .24, .39, .45, .46, .41, .27, .13, .02]), al=1.50, cuts=(.22, .39, .56, .72, .87, 1.0), wl=1.62)
UNIT = 1 / 2.62
def worker(seed, pose='walk', hi=False, load=None, fur=900, hairs=None):
    """poses: walk, stand, fan, fly, reach (head down to the floor), groom (front legs and head up), dance, hang."""
    rng = np.random.default_rng(3000 + seed); g, H = Geo(seed), Hairs(); S_ = WORKER; a, b, c = S_['th']; zt = {'fly': 0, 'groom': .66, 'reach': .60}.get(pose, .62); pit = {'groom': .16, 'reach': -.20, 'fly': .10, 'dance': -.04}.get(pose, 0.0) + rng.uniform(-.03, .03); B = rx(pit); n = 12 if hi else 7
    T = lambda q: np.asarray(q, float) @ B.T + [0, 0, zt]; gb, hb = Geo(seed), Hairs()
    V, F = nets(lambda P: thorax_sdf(P, (a, b, c)), (-.62, -.66, -.60), (.62, .70, .56), .035 if hi else .075); gb.add((V, F), 'chitin', a=(0, 0, 1), rnd=.5)
    dr = rng.uniform(-.10, .06) + {'reach': .04, 'dance': .05, 'fly': -.22, 'groom': -.12}.get(pose, 0); sw = rng.uniform(-.10, .10); al = S_['al']; sp = [(0, -.50 * b / .47, -.02), (sw * .1, -.82, .03), (sw * .4, -.50 - al * .55, dr * .5), (sw, -.50 - al, dr - .14)]; A = Abdomen(sp, S_['ab'], S_['cuts'], n=28 if hi else 16, fine=6 if hi else 4).build(gb, 'stripes')
    R_ = rx({'reach': -.55, 'groom': .30, 'fly': -.1}.get(pose, -.08) + rng.uniform(-.1, .1)) @ rz(rng.uniform(-.25, .25) if pose != 'fly' else 0); hc = np.array([0, b + .155, -.06 + (.05 if pose == 'groom' else -.08 if pose == 'reach' else 0)]); gh, hh = Geo(seed), Hairs()
    er = (.150, .150, .240); head(gh, hh, rng, .030 if hi else .060, er=er, lens=700 if hi else 0, hole=0, furn=(1500 if hi else 0)); sp_ = rng.uniform(-.2, .2, 4)
    for s in (-1, 1): antenna(gh, hh if hi else None, s, rng, ((.45 + sp_[0] * s, .62, .55), (.42 + sp_[1], .85, -.25 + sp_[2]), (.30, .75, -.65 + sp_[3])), 8 if hi else 5, 160 if hi else 0)
    gb.put(gh, R_, hc)
    if hi: hb.take(hh, R_, hc)
    # coat: thick and pale on the chest, short bands on the belly
    m = (6500 if hi else fur) if hairs is None else hairs; W_ = 1.0 if hi else 3.4
    Q, N, _ = sample(V, F, m, rng, 1 - .75 * ss(.16, .08, np.hypot(V[:, 0], V[:, 1] + .02) + (V[:, 2] < 0))); k = Q[:, 2] > -.36; Q, N = Q[k], N[k]; hb.add(Q, N + [0, -.35, .05], np.array([0, -.5, -.05]), rng.uniform(.10, .19, len(Q)), .0030 * W_, rng, 5, .35, .5, shade=np.clip(rng.normal(.66, .12, len(Q)), 0, 1))
    AV, AF, am = A.mesh; Q, N, lk = sample(AV, AF, int(m * .55), rng, (.05 + ss(.34, .16, am[:, 0]) * .8 + 1.6 * (am[:, 2] < .1)) * ss(.2, .5, am[:, 1])); q = at(am, lk); first = q[:, 2] < .12; hb.add(Q, N * .5 + [0, -.8, 0], np.array([0, -.6, -.1]), np.where(first, .13, .060) * rng.uniform(.6, 1.2, len(Q)), .0026 * W_, rng, 4, .2, .3, shade=np.clip(rng.normal(.80, .1, len(Q)) - .25 * (q[:, 0] > .45), 0, 1))
    # wings
    for s in (-1, 1):
        o = np.array([s * a * .80, .10, c * .52])
        if pose == 'fly': U = (s * .93, -.22 + rng.uniform(-.1, .1), .42); Vv = (0, -1, -.25)
        elif pose == 'fan': U = (s * .62, -.74, .28); Vv = (-s * .5, -.5, -.5)
        else: U = (s * (.10 + rng.uniform(0, .12) + (.22 if pose == 'dance' else 0)), -1, .13 + .03 * s); Vv = (-s, 0, .14)
        wing(gb, o, U, Vv, S_['wl'], seed * 2 + s, curl=-.05 if pose != 'fly' else .06, nu=20 if hi else 10, nv=8 if hi else 4, veins=hi or pose != 'fly', vr=.0060 if hi else .0075); wing(gb, o + [0, -.10, -.05], np.asarray(U) * [1.25, 1, .8], Vv, S_['wl'] * .72, seed * 2 + s, True, 0.0, hi, 12 if hi else 7, 6 if hi else 4)
    g.many(gb, [[0, 0, zt]], B[None], 1.0)
    H.take(hb, B, [0, 0, zt])
    ph = rng.random(); ld = rng.random() * .999 + 1e-3 if load is None else load
    for s in (-1, 1):
        for i, (hy, fx, fy) in enumerate(((.24, .52, .72), (.02, .86, .06), (-.20, .74, -.78))):
            st = .13 * math.sin(TAU * (ph + .5 * ((i + (s > 0)) % 2))) if pose in ('walk', 'dance') else rng.uniform(-.05, .05); hip = T([s * .20, hy, -c * .80]); foot = np.array([s * fx, fy + st, .012 + (.08 * max(0, math.sin(TAU * (ph + .25 + .5 * ((i + (s > 0)) % 2)))) if pose == 'walk' else 0)])
            if pose == 'fly': foot = hip + np.array([s * (.22 if i < 2 else .14), (-.10, -.34, -.62)[i], (-.34, -.40, -.36)[i]])
            if pose == 'groom' and i == 0: foot = T([s * .16, b + .62, .02 + .06 * s])
            if pose == 'fan' and i == 2: foot = foot + [s * .06, .1, 0]
            leg(g, H if hi else None, hip, foot, rng, B @ [0, 0, 1.0], (s, 0, 0), .86, n, .30 if pose != 'fly' else .05, ld if (i == 2 and ld > 0) else 0, 120, i == 2, 1.0)
    if pose in ('groom', 'reach') and hi:      # tongue out
        t0 = T(hc + R_ @ np.array([0, .10, -.46])); d = B @ R_ @ unit([0, .55, -.85]); g.add(tube(curve([t0, t0 + d * .13, t0 + d * .24 + [0, .05, 0]], 8), np.linspace(.020, .010, 8), 8, True), 'jaw', rnd=.5, a=.8)
    if not hi: H.as_mesh(g, 'fur', 1.0); H = None
    g.warp(lambda V: V * UNIT)
    if H is not None: H.P = [p * UNIT for p in H.P]; H.R = [r * UNIT for r in H.R]
    return g, H
