"""Horns: funnels that grow by pushing a new, wider mouth out of the old one, so the broken rims of every earlier mouth stay on as collars.
horn(i, q)      single horn i (0..5), mouth towards +Y (the wind). cluster(j) lists the horns, burl and places of cluster j (0..2). broken(q) is the snapped old one.
Materials: 0 outside, 1 inside, 2 rim, 3 woody base."""
import numpy as np
from .geo import *
NEAR, HALF, MID, FAR = dict(name="near", per=6, rows=1.0), dict(name="near", per=3, rows=.45), dict(name="mid"), dict(name="far")
# L length along the axis, rb foot radius, rm mouth radius, bend = tilt towards +Y in degrees at foot, middle, mouth; side = lean sideways at foot and mouth; k = mouths grown so far
HORNS = [
    dict(seed=1, L=4.00, rb=.070, rm=.60, bend=(-26, -8, 68), side=(6, -5), k=6, ribs=17),
    dict(seed=2, L=3.40, rb=.066, rm=.50, bend=(-8, 6, 56), side=(-12, 4), k=5, ribs=15),
    dict(seed=3, L=3.05, rb=.060, rm=.50, bend=(-38, -18, 78), side=(9, 8), k=5, ribs=16),
    dict(seed=4, L=2.60, rb=.052, rm=.36, bend=(-14, 2, 46), side=(14, -4), k=4, ribs=13),
    dict(seed=5, L=2.15, rb=.050, rm=.36, bend=(-42, -22, 66), side=(-8, -10), k=4, ribs=14),
    dict(seed=6, L=1.50, rb=.040, rm=.22, bend=(-18, -2, 42), side=(5, 6), k=3, ribs=11),
]
WIDE, CONE = .54, 1.08       # width of the tube just before the mouth opens, as part of the mouth; how it widens on the way up

def axis(h, n=240):
    s = np.linspace(0, 1, n); b = h["bend"]; a = np.radians(np.interp(s, [0, .10, .52, .80, 1], [b[0], b[0] * .95, b[1], lerp(b[1], b[2], .52), b[2]])); a = np.convolve(np.pad(a, 24, mode="edge"), np.hanning(49) / np.hanning(49).sum(), "valid") + np.radians(5) * n1(s * 3.2, h["seed"], 2) * ss(0, .2, s); l = np.radians(lerp(h["side"][0], h["side"][1], s) + 5 * n1(s * 2.5, h["seed"] + 30))
    T = np.stack([np.sin(l), np.sin(a) * np.cos(l), np.cos(a) * np.cos(l)], -1); return np.concatenate([[[0, 0, 0]], np.cumsum((T[1:] + T[:-1]) / 2, 0) * h["L"] / (n - 1)])

def funnel(h, C, k, ends, q, cutoff=None):
    """The k-th mouth: starts inside the one before and flares out to its own rim."""
    r = np.random.default_rng(h["seed"] * 77 + k); L, nr = h["L"], h["ribs"]; last = k == len(ends) - 1; e1 = ends[k]; e0 = 0 if k == 0 else max(0, ends[k - 1] - (.055 if not last else .075)); nu = nr * q["per"]; th = np.arange(nu) * 2 * np.pi / nu; ln = (e1 - e0) * L
    rows = np.unique(np.concatenate([np.linspace(0, 1, max(5, int(ln / .055 * q["rows"]))), 1 - np.array([.0, .012, .03, .055, .09, .13, .18, .24] if q["rows"] > .9 else [0, .03, .09, .18])])); v = rows[:, None]; env = lambda s: h["rb"] + (h["rm"] * WIDE - h["rb"]) * np.clip(s, 0, 1) ** CONE; twist = h["seed"] * .7
    warp = (th - twist) + .30 * around(th, np.array([[.4]]), h["seed"] + 21, 2, 1.3)[0]; rk = np.floor(warp * nr / (2 * np.pi) + .5).astype(int) % nr; rib = np.abs(np.cos(warp * nr / 2)) ** 1.2 * np.random.default_rng(h["seed"] + 22).uniform(.35, 1.15, nr)[rk]; hood = np.cos(th); fl = min(.80, (.80 if last else .15) * (h["L"] / 3.4) ** .5 / ln); up = ss(1 - fl, 1, v) if not last else np.clip((v - 1 + fl) / fl, 0, 1) ** 1.75; wob = around(th, np.array([[k * 1.7]]), h["seed"] + k, 3, 1.6)[0]; reach = (.035 * h["rm"] * rib + (-.50 * h["rm"] * hood if last else .10 * h["rm"] * hood * r.uniform(-1, 1)) + (.24 if last else .06) * h["rm"] * wob) * up ** 1.4
    sv = e0 + (e1 - e0) * v; rad = env(sv) * (.86 if k else 1) * (1 + .05 * n1(rows * ln * 2.3, h["seed"] * 9 + k, 2))[:, None]; lip = (h["rm"] - env(1)) if last else env(e1) * r.choice([.08, .22, .30, .42]) + .010; rad = rad + lip * (up if last else up ** 2)
    n = np.cumsum(r.uniform(.4, 1.6, 80)) * .075; ring = np.interp((v * ln).ravel(), np.concatenate([[0], np.repeat(n, 2) + np.tile([0, .004], 80)]), np.concatenate([[0], np.tile([1, 0], 80)]))[:, None]; g = 1 + (.055 + .10 * up) * (rib[None] - .55) + .045 * ring * (.6 + .4 * rib[None]) + .05 * around(th, v * ln * 1.6 + k * 7, h["seed"], 4, 1.4); R = rad * g; R = R * (1 - (.12 if last else .05) * np.cos(2 * th) * up + .10 * around(th, np.array([[2.2]]), h["seed"] + 23, 2, 1.0) * up)
    s0 = np.linspace(0, 1, len(C)); T, A, B = h["fr"]; cs = lambda X, s: np.stack([np.interp(s, s0, X[:, i]) for i in range(3)], -1); S = sv + reach / L; over = np.maximum(S - 1, 0) * L; c = cs(C, S) + cs(T, S) * over[..., None]; a, b = cs(A, S), cs(B, S); P = c + R[..., None] * (np.cos(th)[None, :, None] * a + np.sin(th)[None, :, None] * b)
    d = (1 - v) * ln; age = 0 if last else (1 - k / len(ends)); chip = (.012 + .10 * age) * np.maximum(0, n1(th * 1.0 / 1 + 9 * k, h["seed"] + 60, 1) * 0 + around(th, np.array([[k * 3.1]]), h["seed"] + 60, 3, 2.2)[0] - .08) * 2.4 + .010 * np.abs(around(th, np.array([[k * 5.7]]), h["seed"] + 61, 2, 6)[0]); keep = d - chip[None]
    if last:                                               # pieces broken out of the mouth over the years
        for _ in range(int(r.integers(2, 5))): t0, wd, dp = r.uniform(0, 6.283), r.uniform(.10, .34), r.uniform(.05, .26) * h["rm"]; x = np.abs(np.angle(np.exp(1j * (th - t0)))) / wd; keep = np.minimum(keep, d - dp * np.clip(1 - x ** 1.6, 0, 1)[None] * (1 + .35 * around(th, np.array([[t0]]), h["seed"] + 63, 3, 5)[0])[None])
    for j in range(int(r.integers(2, 4) + 3 * age)):      # cracks run down from the rim between ribs
        t0 = twist + (r.integers(nr) + .5) * 2 * np.pi / nr; dl = r.uniform(.06, .20) * (1 + age); w = r.uniform(.004, .011) * (1 + age); da = np.abs(np.angle(np.exp(1j * (th - t0 - .04 * np.sin(v * ln * 40))))) * R; keep = np.minimum(keep, np.where(d < dl, da - w * np.clip(1 - d / dl, 0, 1) ** .7, 1))
    if last:                                               # the voice: a slit low on the windward side, with raised lips
        z0, zl, zw = (.42, .16, .017) if h["L"] > 2 else (.40, .09, .010); x = np.angle(np.exp(1j * (th - 0.0))) * R; y = (v - z0) * ln; dd = np.sqrt((x / zw) ** 2 + (y / zl) ** 2); keep = np.minimum(keep, (dd - 1) * zw); P = P + (R * .10 * np.exp(-((dd - 1.5) / .9) ** 2))[..., None] * unit(P - c)
    if cutoff is not None: keep = np.minimum(keep, (cutoff - S) * L + cut_edge(th, h["seed"]))
    hgt = sv * np.ones((1, nu)); return sheet(P, lerp(.013, .0032, up ** .6) * np.ones((1, nu)), np.minimum(keep, 1), dict(up=hgt, lip=up * np.ones((1, nu)), rib=np.repeat(rib[None], len(rows), 0), age=np.full(hgt.shape, age)), wrap=True, mats=(0, 1, 2), solid=q["name"] == "near")

def cut_edge(th, seed): return .16 * around(th, np.array([[1.3]]), seed + 80, 4, 2.6)[0] + .05 * np.abs(around(th, np.array([[2.3]]), seed + 81, 2, 9)[0])

def core(places, seed, h, size):
    """The dark knot under the strands: a smooth union of a sleeve round every horn and a lump between them."""
    r = np.random.default_rng(seed); ext = max(np.abs(np.array([p[:2] for p in places])).max() + .30 * size, .3); x = np.arange(-ext, ext, h); z = np.arange(-.10, .40 * size + .1, h); G = np.stack(np.meshgrid(x, x, z, indexing="ij"), -1); f = np.full(G.shape[:-1], 9.0); sm = lambda a, b, k: -k * np.log(np.exp(-np.clip(a / k, -50, 50)) + np.exp(-np.clip(b / k, -50, 50)))
    def cap(a, b, ra, rb): ab = np.subtract(b, a); t = np.clip(((G - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(G - a - t[..., None] * ab, axis=-1) - lerp(ra, rb, t)
    for (px, py, rad, tx, ty) in places: b = np.array([px, py, 0]); d = unit([tx, ty, 1]); f = sm(f, cap(b * [.5, .5, 1] - [0, 0, .05], b + d * .13 * size, rad * 1.75, rad * 1.25), .030 * size)
    f = f + .020 * size * fbm(G * 8 / size, seed, 3); o = nets(f, (x[0], x[0], z[0]), h, mat=3); return o.put(up=o.v[:, 2], rib=.65)

def strand(P, r0, seed, nu, twist=0.0, flat=.8):
    """One woody strand along P: twisted grain, deep splits that open along it, knuckles, a flaking skin."""
    n = len(P); s = np.linspace(0, 1, n)[:, None]; L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); a = np.arange(nu) * 2 * np.pi / nu; an = a[None] + twist * s; z = s * L / .11; ring = np.stack(np.broadcast_arrays(np.cos(an) * 1.5, np.sin(an) * 1.5, z * .30 + seed * 3.1), -1); g = noise(ring, seed); split = np.exp(-(g / .13) ** 2) * ss(-.2, .3, noise(ring * [.6, .6, 1.4] + 5, seed + 1)); g2 = noise(ring * [2.2, 2.2, 1.3] + 9, seed + 2); fine = np.exp(-(g2 / .2) ** 2); knuckle = n1(z[:, 0] * .75, seed + 3, 2)[:, None]
    R = np.asarray(r0)[:, None] * (1 + .24 * knuckle + .22 * noise(ring * [.7, .7, .8] + 21, seed + 4) - .55 * split - .16 * fine); m = tube(P, R, nu, up=(.3, .2, .9), mat=3, caps=(True, True), flat=flat, a=dict(rib=np.clip(split + .4 * fine, 0, 1))); return m.put(up=m.v[:, 2])

def burl(places, seed, q, size=1.0):
    """Old wood the horns grow from. Every horn is held by strands that wind down it, thicken at the ledge and run out as roots, over and under each other;
    dry bark peels off them in plates. Point attributes: rib (0 crest .. 1 bottom of a split), up (height, metres)."""
    r = np.random.default_rng(seed); lv = q["name"]
    if lv != "near": return core(places, seed, .075 * size ** .5, size)
    full = q["per"] > 4; out = [core(places, seed, (.034 if full else .06) * size ** .5, size)]; mid = np.mean([p[:2] for p in places], 0); one = len(places) == 1
    for (px, py, rad, tx, ty) in places:
        b = np.array([px, py, 0.0]); d = unit([tx, ty, 1]); e1 = unit(np.cross(d, [0, 1, .1])); e2 = np.cross(d, e1); away = np.array([px, py]) - mid; k = int(r.integers(5, 8)) if one else int(r.integers(4, 7)); ph = r.uniform(0, 6.283); tw = r.choice([-1, 1]) * r.uniform(.5, 1.4)
        for i in range(k):
            f0 = ph + (i + r.uniform(-.3, .3)) * 2 * np.pi / k; top = r.uniform(.10, .62) * size * (.8 if one else 1); thick = size * r.uniform(.017, .038); u = np.linspace(1, 0, 9); fi = f0 + tw * (1 - u) + .25 * n1(u * 3 + i, seed + i); on = rad * (1.0 + .55 * (1 - u) ** 2.2) + thick * (.25 + .5 * (1 - u)); up_ = b + d * (u * top)[:, None] + (e1 * np.cos(fi)[:, None] + e2 * np.sin(fi)[:, None]) * on[:, None]
            v = up_[-1] - b; out0 = np.arctan2(v[1], v[0]) if one else np.arctan2(*(unit(np.append(v[:2] + 1.2 * away * r.uniform(.3, 1.2), 0) + 1e-6)[[1, 0]])); L = size * r.uniform(.14, .52); m = 7; g = np.arange(1, m + 1) / m; h = out0 + np.cumsum(r.normal(0, .24, m)); step = np.stack([np.cos(h), np.sin(h)], -1) * L / m; xy = up_[-1, :2] + np.cumsum(step, 0); zz = thick * (.55 + .5 * n1(g * 3.3 + i * 1.7, seed + 40 + i)) * (1 - g ** 3) - .055 * g ** 4; root = np.concatenate([xy, zz[:, None]], 1); up_[-1, 2] = max(up_[-1, 2], thick * .5)
            P = spline(np.concatenate([up_, root]), (74 if full else 20)); t = np.linspace(0, 1, len(P)); w = top / (top + L); out.append(strand(P, thick * np.interp(t, [0, .12, w * .8, w, w + (1 - w) * .5, 1], [.22, .55, .92, 1.15, .72, .22]), seed * 10 + i + int(px * 100), 15 if full else 6, r.uniform(-4, 4), r.uniform(.62, .95)))
            if not full: continue
            for _ in range(int(r.integers(1, 4))):         # plates of bark lifting off
                c = int(r.uniform(.12, .8) * len(P)); T = unit(P[min(c + 1, len(P) - 1)] - P[c - 1]); o = P[c] - (b + d * ((P[c] - b) @ d)); o = unit(o - (o @ T) * T + [0, 0, .3]); sd = np.cross(T, o); l, wd = size * r.uniform(.030, .085), size * r.uniform(.014, .034); U, V = np.meshgrid(np.linspace(-1, 1, 6), np.linspace(0, 1, 8)); lift = r.uniform(.3, 1.0); G = P[c] + o * (thick * 1.0) + T[None, None] * (l * V * (1 - .15 * lift * V))[..., None] + sd * (wd * U)[..., None] + o * (lift * l * .7 * V ** 1.8 - .35 * wd * U ** 2 + .1 * wd * n1(U * 2 + V * 3 + c, seed))[..., None]; out.append(sheet(G, .0028 * size, l * np.minimum(1.02 - V - .30 * np.abs(n1(U * 3 + c, seed + 9)), 1.05 - np.abs(U) - .2 * np.abs(n1(V * 4 + c, seed + 8))), dict(rib=.15, up=G[..., 2]), mats=(3, 3, 3)))
    return join(out)

def simple(h, C, nu, ks):
    """One plain funnel for the middle and far levels."""
    s = np.array(ks); env = h["rb"] + (h["rm"] * WIDE - h["rb"]) * s ** CONE; rad = env + (h["rm"] - env) * np.clip((s - .78) / .22, 0, 1) ** 1.6; c = np.stack([np.interp(s, np.linspace(0, 1, len(C)), C[:, i]) for i in range(3)], -1); m = tube(c, rad, nu, caps=(False, False), a=dict(up=s, lip=np.clip((s - .84) / .16, 0, 1))); return m

def horn(i, q=NEAR, cutoff=None, foot=True, h=None):
    h = dict(h or HORNS[i]); C = axis(h); h["fr"] = frames(C, (0, 1, 0)); r = np.random.default_rng(h["seed"] * 13)
    if q["name"] == "far": return simple(h, C, 3, [0, .5, .78, 1.0])
    if q["name"] == "mid": return simple(h, C, 10, [0, .15, .30, .45, .62, .74, .78, .83, .88, .92, .96, 1.0])
    ends = np.linspace(0, 1, h["k"] + 1)[1:] ** .92; ends[:-1] += r.uniform(-.022, .022, h["k"] - 1); out = [funnel(h, C, k, ends, q, cutoff) for k in range(h["k"]) if cutoff is None or ends[max(k - 1, 0)] * (k > 0) < cutoff + .03]
    return join(out + ([burl([(0, 0, h["rb"], np.sin(np.radians(h["side"][0])), np.sin(np.radians(h["bend"][0])))], h["seed"] + 200, q, .62 + .10 * h["L"] / 3)] if foot else []))

# clusters: (horn, x, y, turn in degrees, scale, lean outwards in degrees)
CLUSTERS = [
    dict(seed=11, size=1.45, parts=[(0, .04, -.06, -4, 1.0, 0), (1, -.34, .04, 22, 1.0, 13), (3, .36, .06, -34, 1.0, 15), (4, -.16, .34, 38, .95, 10), (5, .20, .38, -16, 1.1, 14)]),
    dict(seed=12, size=1.20, parts=[(1, .0, .0, 6, 1.05, 0), (2, .32, .10, -36, .95, 10), (5, -.26, .18, 40, 1.15, 16)]),
    dict(seed=13, size=1.70, parts=[(0, -.12, -.12, 14, .92, 3), (2, .30, -.06, -24, 1.0, 10), (1, -.46, .10, 40, .84, 16), (3, .50, .24, -52, 1.05, 18), (4, .08, .36, 2, 1.0, 8), (5, -.24, .48, 28, .9, 18), (5, .38, .54, -38, .72, 20)]),
]
def cluster(j, q=NEAR):
    """[(horn index, matrix 4x4)...], burl mesh"""
    out, pl = _parts(j); c = CLUSTERS[j]; return out, burl(pl, c["seed"], q, c["size"])
def placed(j): return _parts(j)[0]
def _parts(j):
    c = CLUSTERS[j]; out, pl = [], []
    for (i, x, y, a, k, t) in c["parts"]:
        R = rot((-y, x, 0), np.radians(t)) @ rot((0, 0, 1), np.radians(a)); D = np.eye(4); D[:3, :3] = R * k; D[:3, 3] = (x, y, -.02); out.append((i, D)); h = HORNS[i]; t = R @ unit([np.sin(np.radians(h["side"][0])), np.sin(np.radians(h["bend"][0])), 1]); pl.append((x, y, h["rb"] * k, t[0] / t[2], t[1] / t[2]))
    return out, pl

OLD = dict(seed=9, L=3.6, rb=.078, rm=.54, bend=(-18, 2, 55), side=(9, 14), k=5, ribs=16)
def broken(q=NEAR):
    """Snapped at half its height, hollow, with the top lying beside it in two pieces."""
    if q["name"] != "near": h = OLD; C = axis(h); return simple(h, C[:130], 8 if q["name"] == "mid" else 3, [0, .3, .6, .83])
    stump = horn(None, q, cutoff=.55, h=OLD); h = dict(OLD, seed=19); C = axis(h); h["fr"] = frames(C, (0, 1, 0)); ends = np.linspace(0, 1, 6)[1:] ** .92; top = join([funnel(h, C, k, ends, q) for k in (3, 4)]); c = C[int(.66 * len(C))]; m = top.at(None, -c); d = unit(C[-1] - c); ax = unit(np.cross(d, [.55, .75, .0])); R = rot(ax, np.arccos(np.clip(d @ unit([.55, .75, .0]), -1, 1))); m = m.at(rot((.55, .75, 0), .6) @ R); m.v += [.75, .55, -np.percentile(m.v[:, 2], 1.5)]; return join([stump, m])
