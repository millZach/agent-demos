"""Scribes: canes that write down every tremor of the ground.

A cane stands among the stones at the edge of a ring, bends right over and lets one root hang down over the bare clay inside. The root carries a
ball of clay as heavy as a newborn, wound in its own roots, with a bone nib that just touches the ground. When the ground shakes the cane shakes with it
but the ball hangs still, so the nib scratches the shaking into the clay and the cane feels in its bent back how far away the steps are, long before
their light arrives. A mane of stiff silver quills on its back tells it the wind, so that it does not mistake a gust for a herd.
Young ones are still coiled like the head of a fern.

scribe(i, q)   the canes of plant i, standing on z = 0, bent towards +Y
bob(k, q)      a hanging root with its ball, from its top at the origin down to the nib at z = -BOBS[k]["D"]; hung from tip(k) of plant BOBS[k]["i"]
Materials: 0 bark, 1 quill, 2 root, 3 ball, 4 nib. Attributes as on the stalks of sails: up, side = joint, vein = scar, whole = crest of a rib."""
import numpy as np
from .geo import *
NEAR, HALF, MID, FAR = dict(name="near", nu=16, step=.013, quill=1.0), dict(name="half", nu=8, step=.055, quill=.30), dict(name="mid", nu=5, step=.16, quill=0), dict(name="far", nu=3, step=.42, quill=0)

def _c(seed, L, r, az=0, at=(0, 0), lean=4, end=176, p=2.0, coil=0.0, cut=None, mane=1.0): return dict(seed=seed, L=L, r=r, az=az, at=at, lean=lean, end=end, p=p, coil=coil, cut=cut, mane=mane)
SCRIBES = [
    [_c(1, 4.7, .050, 0, lean=2, end=179, p=1.95)],                                                                                                              # 0 one high arch
    [_c(2, 4.1, .045, 14, (.02, .02), 1, 175, 2.4), _c(3, 2.7, .034, -46, (-.09, -.05), 9, 183, 1.8)],                                                           # 1 two that share a root
    [_c(4, 4.4, .047, -8, (0, 0), 3, 178, 2.1), _c(5, 3.2, .037, 36, (.10, -.04), 7, 172, 1.9), _c(6, 1.55, .025, 150, (-.03, -.13), 6, coil=.34), _c(7, .95, .020, -100, (-.14, .03), 10, coil=.40)],      # 2 a family
    [_c(8, 1.9, .028, 20, (.03, 0), 5, coil=.30), _c(9, 1.25, .022, -70, (-.10, .04), 9, coil=.36), _c(10, 2.15, .027, -20, (.02, -.10), 6, 170, 1.8)],          # 3 young, two still coiled
    [_c(11, 4.0, .054, 5, (0, 0), 21, 168, 1.55, mane=.6), _c(12, 3.6, .046, -65, (-.10, -.06), 8, 170, 2.0, cut=.36, mane=.5)],                                 # 4 old and low, its neighbour broken
    [_c(13, 5.3, .046, -4, (0, 0), 1, 181, 2.9), _c(14, 1.1, .021, 120, (.09, -.09), 8, coil=.38)],                                                              # 5 the tallest, thin, with a child
]
def nodes(c): r = np.random.default_rng(c["seed"] + 20); n = max(6, int(round(c["L"] * 3.1 + 3))); g = np.cumsum(np.linspace(1.35, .55, n + 1) * r.uniform(.8, 1.2, n + 1)); return g[:-1] / g[-1]
def curve(c, n):
    """The middle line of a cane, its distances and the outward side."""
    u = np.linspace(0, 1, 900); L = c["L"]; nd = nodes(c); s = u * L
    if c["coil"]:
        k0 = 1 - c["coil"]; q = np.clip((u - k0) / (1 - k0), 0, .93); rho = .30 * c["coil"] * L * (1 - q); th = np.radians(c["lean"]) + np.cumsum(np.where(u > k0, 1 / rho, .35 * u / L)) * (L / 899)
    else: th = np.radians(lerp(c["lean"], c["end"], ss(0, .16, u) * .02 + .98 * np.clip((u - .05) / .95, 0, 1) ** c["p"]))
    kink = np.zeros_like(u); side = np.zeros_like(u)
    for i, h in enumerate(nd): kink += (-1) ** i * ss(h - .006, h + .006, u) * (1 if i in (0,) else 2); side += (-1) ** (i // 2) * ss(h - .006, h + .006, u) * (1 if i in (0, 1) else 0) * 0
    amp = np.radians(2.1) * (1 - .55 * u); th = th + amp * (kink - 1) * .9 + .05 * n1(u * 3.1, c["seed"], 2); la = .075 * n1(u * 2.3, c["seed"] + 3, 2) + .035 * n1(u * 9, c["seed"] + 4); T = np.stack([np.sin(la), np.sin(th) * np.cos(la), np.cos(th) * np.cos(la)], -1); C = np.concatenate([[[0, 0, 0]], np.cumsum((T[1:] + T[:-1]) / 2 * (L / 899), 0)]); a = np.radians(-c["az"]); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); C = C @ R.T + [*c["at"], 0]; keep = u <= (c["cut"] or 1); C, s = C[keep], s[keep]; at = np.unique(np.concatenate([np.linspace(0, 1, n), (nd[nd < (c["cut"] or 1) * .99] / (c["cut"] or 1))])) if n > 30 else np.linspace(0, 1, n); q = at * s[-1]; return np.stack([np.interp(q, s, C[:, i]) for i in range(3)], -1), q / L, R @ np.array([0, -1.0, 0])
def radius(c, u): taper = .24 if not c["coil"] else .34; return 1.32 * c["r"] * lerp(1, taper, np.clip(u, 0, 1) ** .85)
BOBS = []
for _i, _P in enumerate(SCRIBES):
    for _c1 in _P:
        if _c1["coil"] or _c1["cut"]: continue
        _C, _, _ = curve(_c1, 200); BOBS.append(dict(i=_i, tip=_C[-1], D=float(_C[-1][2]) - .012, seed=_c1["seed"], k=(_c1["r"] / .048) ** .8))
def tip(k): return BOBS[k]["tip"]

def cane(c, q):
    near = q["name"] in ("near", "half"); C, u, up = curve(c, max(int(c["L"] * (c["cut"] or 1) / q["step"]), 7)); nu = q["nu"]; T, A, B = frames(C, up); a = np.arange(nu) * 2 * np.pi / nu; r = radius(c, u); s = u * c["L"]; nd = nodes(c); seed = c["seed"]; g = np.ones((len(u), nu)); crest = np.full_like(g, .5); node = np.zeros_like(g); scar = np.zeros_like(g); out = []
    if near:
        band = np.searchsorted(nd, u); crest = np.abs(np.cos((a[None] + band[:, None] * .45) * 3.5)) ** .7; keel = np.exp(-(np.angle(np.exp(1j * a)) / .5) ** 2)[None]; g = g + .11 * (crest - .5) + .13 * keel + .05 * around(a, s[:, None] * 7, seed, 3) + .03 * around(a, s[:, None] * 40, seed + 2, 2)
        for i, h in enumerate(nd):
            d = (s - h * c["L"])[:, None]; w = .30 * c["r"] * (1 - .5 * h); f0 = i * 2.4; da = np.angle(np.exp(1j * (a[None] - f0))); e = np.exp(-(d / w) ** 2); node = np.maximum(node, e); g = g + e * (.17 + .12 * np.exp(-(da / .7) ** 2)) - .07 * np.exp(-((d - 1.9 * w) / w) ** 2); scar = np.maximum(scar, ss(1.05, .7, np.sqrt((da / .55) ** 2 + ((d - .3 * w) / (1.3 * w)) ** 2)))
        foot = np.exp(-s / (2.2 * c["r"]))[:, None]; g = g + foot * (.95 + .5 * np.cos(5 * a[None] + seed)) + foot * .25 * around(a, s[:, None] * 12, seed + 7, 3)
    C0 = C - np.outer(s < .02 * c["L"], [0, 0, .04]); m = tube(C0, r[:, None] * g, nu, up=up, mat=0, caps=(False, True), a=dict(up=u, side=node, vein=scar, whole=crest))
    if c["cut"]:                                            # snapped: long splinters
        rr = np.random.default_rng(seed); k = len(m.v); m.v[-nu - 1:-1] += T[-1] * (c["r"] * rr.uniform(-1.2, 3.4, (nu, 1))); m.v[k - 1] -= T[-1] * c["r"]
    out.append(m); r0 = np.random.default_rng(seed + 60)
    if q["quill"]:                                          # the mane
        n = int(c["L"] * (c["cut"] or 1) * 300 * q["quill"] * c["mane"]); uu = np.sort(r0.uniform(.07, .965 * (c["cut"] or 1), n)); tuft = .5 + .5 * n1(uu * c["L"] * 2.1, seed + 9, 2); ok = r0.random(n) < np.clip(.35 + 1.2 * tuft, 0, 1); uu = uu[ok]; n = len(uu); P = np.stack([np.interp(uu, u, C[:, i]) for i in range(3)], -1); t, o, b = (unit(np.stack([np.interp(uu, u, X[:, i]) for i in range(3)], -1)) for X in (T, A, B)); ph = r0.normal(0, .34, n); d0 = o * np.cos(ph)[:, None] + b * np.sin(ph)[:, None]; be = np.radians(r0.normal(33, 9, n)); d = d0 * np.cos(be)[:, None] + t * np.sin(be)[:, None]; big = 5.0 * c["r"] + .075; l = big * ss(.03, .24, uu) * lerp(1, .42, ss(.60, 1, uu)) * r0.uniform(.40, 1.12, n) * (.65 + .55 * tuft[ok]); w = np.cross(d, t * .6 + r0.normal(0, 1, (n, 3))); w = unit(w); fall = np.array([0, 0, -1.0]) * .20 + d0 * .10 + t * .30; seg = np.array([0, .3, .62, 1.0]) if q["name"] == "near" else np.array([0, .5, 1.0]); base = P + d0 * (np.interp(uu, u, r) * .92)[:, None]
        X = base[:, None] + d[:, None] * (l[:, None] * seg)[..., None] + fall[:, None] * (l[:, None] * seg ** 2)[..., None]; wd = (.0024 if q["name"] == "near" else .0060) * np.interp(seg, [0, .5, 1], [1, .85, .12]) * (big / .23) ** .5; V = np.stack([X - w[:, None] * wd[None, :, None], X + w[:, None] * wd[None, :, None]], 2).reshape(n, -1, 3); ns = len(seg); i = np.arange(ns - 1) * 2; tr = np.concatenate([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)]); tris = (tr[None] + (np.arange(n) * 2 * ns)[:, None, None]).reshape(-1, 3); at = np.tile(np.repeat(seg, 2), n); out.append(M(V.reshape(-1, 3), tris, None, 1, dict(up=at, side=np.repeat(r0.random(n), 2 * ns))))
    else:                                                   # from afar a ragged fin of light
        n = int(c["L"] * (c["cut"] or 1) * (13 if q["name"] == "mid" else 4.5)); e = np.linspace(.07, .96 * (c["cut"] or 1), n + 1); f = lambda uu, X: np.stack([np.interp(uu, u, X[:, i]) for i in range(3)], -1); big = 5.0 * c["r"] + .075; P0, P1 = f(e[:-1], C), f(e[1:], C); um = (e[1:] + e[:-1]) / 2; l = big * ss(.03, .24, um) * lerp(1, .42, ss(.60, 1, um)) * r0.uniform(.55, 1.05, n) * c["mane"] ** .5; V, tris, at = [], [], []
        for sg in ((.30, -.30) if q["name"] == "mid" else (0,)): d = f(um, A) * np.cos(.6) + f(um, T) * np.sin(.6) + f(um, B) * sg; k = len(V) * 3 * n; V.append(np.stack([P0, P1, (P0 + P1) / 2 + d * l[:, None]], 1).reshape(-1, 3)); tris.append(np.arange(3 * n).reshape(-1, 3) + k); at.append(np.tile([0, 0, 1.0], n))
        out.append(M(np.concatenate(V), np.concatenate(tris), None, 1, dict(up=np.concatenate(at), side=.5)))
    if near:
        for i, h in enumerate(nd):                          # papery sheaths left at the joints
            if h > (c["cut"] or 1) - .04 or r0.random() < .42: continue
            res = 1 if q["name"] == "near" else .45; x, y = np.meshgrid(np.linspace(-.5, .5, int(21 * res) + 2), np.linspace(0, 1, int(9 * res) + 2)); f = lambda X: np.array([np.interp(h, u, X[:, j]) for j in range(3)]); c0, t0, a0, b0 = f(C), unit(f(T)), unit(f(A)), unit(f(B)); an = i * 2.4 + x * r0.uniform(1.6, 3.6); rr = np.interp(h, u, r) * 1.13; hh = c["r"] * r0.uniform(1.0, 2.7); rad = rr + hh * (.10 * y + .34 * y ** 2.2 * r0.uniform(.2, 1)); P = c0 + (np.cos(an) * rad)[..., None] * a0 + (np.sin(an) * rad)[..., None] * b0 + (y * hh)[..., None] * t0; keep = hh * (1 - y - .05 - .5 * (2 * np.abs(x)) ** 1.7 - .9 * np.maximum(0, np.abs(n1(x * 6 + i * 3, seed + i)) - .10)); out.append(sheet(P, .0011, keep, dict(up=np.full(x.shape, h), side=.2, vein=0, whole=.8), mats=(0, 0, 0), ref=np.stack([x, 0 * x, y], -1), solid=q["name"] == "near"))
    return join(out)
def roots(i, q):
    """The knuckled foot: roots that grip the stones and dive."""
    r = np.random.default_rng(300 + i); out = []; big = max(c["r"] for c in SCRIBES[i]); n = int(r.integers(7, 10)); near = q["name"] == "near"
    for j in range(n): a = j * 2 * np.pi / n + r.uniform(-.3, .3); L = big * r.uniform(3.6, 9.5); t = np.linspace(0, 1, 26 if near else 9); d = np.array([np.cos(a), np.sin(a), 0]); w = np.array([-d[1], d[0], 0]); C = d * (big * .7 + L * t)[:, None] + w * (.22 * L * n1(t * 2.2 + j * 5, i + 3, 2) * t)[:, None] + np.array([0, 0, 1]) * (big * (1.5 * (1 - t) ** 2.2 + .55 * np.abs(n1(t * 4 + j * 3, i + 8)) - 1.5 * t ** 2.5))[:, None]; k = 9 if near else 5; g = 1 + .16 * around(np.arange(k) * 2 * np.pi / k, t[:, None] * 6, j + i * 9, 3); out.append(tube(C, (big * lerp(.62, .16, t ** .8) * (1 + .18 * n1(t * 9, j, 2)))[:, None] * g, k, up=(0, 0, 1), mat=0, a=dict(up=0 * t, side=0, vein=0, whole=.45 + .3 * n1(t * 7, j + 4))))
    return out
def scribe(i, q=NEAR): return join([cane(c, q) for c in SCRIBES[i]] + (roots(i, q) if q["name"] in ("near", "half") else []))

def bob(k, q=NEAR):
    """The hanging root and its ball of clay."""
    b = BOBS[k]; r = np.random.default_rng(b["seed"] * 13); D, z = b["D"], b["k"]; near = q["name"] == "near"; bl, rb, nib = .315 * z, .112 * z, .080 * z; top = -(D - bl - nib); out = []; n = 60 if near else 9 if q["name"] == "half" else 3; s = np.linspace(0, 1, n); fat = dict(near=.0055, half=.0060, mid=.0085, far=.013)[q["name"]] * z ** .5; knots = r.uniform(.12, .9, 5); lump = sum(np.exp(-((s - x) * D / .012) ** 2) * r.uniform(.5, 1.6) for x in knots) if near else 0
    C = np.stack([.004 * n1(s * 7, k + 1, 2) * np.sin(np.pi * s), .004 * n1(s * 7, k + 9, 2) * np.sin(np.pi * s), top * s], -1); nu = 8 if near else 4 if q["name"] == "half" else 3; out.append(tube(C, fat * (1.25 - .25 * np.exp(-s * 9) + .12 * n1(s * 40, k, 2) + lump), nu, up=(0, 1, 0), mat=2, caps=(False, False), a=dict(up=s)))
    nv, nu = dict(near=(46, 52), half=(12, 14), mid=(6, 7), far=(4, 4))[q["name"]]; t = np.linspace(0, 1, nv)[:, None]; a = np.arange(nu) * 2 * np.pi / nu; prof = np.interp(t, np.linspace(0, 1, 11), np.array([.10, .30, .56, .80, .95, 1.0, .97, .86, .66, .40, .13])); dirs = np.stack(np.broadcast_arrays(np.cos(a)[None], np.sin(a)[None], t * 3), -1); g = 1 + .10 * fbm(dirs * 1.3 + k * 7, 5, 3) + (.05 * fbm(dirs * 5 + k * 3, 6, 4) if near else 0); rad = rb * prof * g; zz = top - bl * t + .0 * a; P = np.stack([np.cos(a) * rad, np.sin(a) * rad, zz + 0 * rad], -1); tr = grid_tris(nv, nu, True)[:, ::-1]; ball = M(P.reshape(-1, 3), tr, corner_uv(tr, np.tile(np.arange(nu) / nu, nv), np.repeat(t[:, 0], nu), True), 3, dict(up=np.repeat(t[:, 0], nu), side=r.random())); out.append(ball)
    def on(t0, a0): x = np.interp(t0, np.linspace(0, 1, 11), [.10, .30, .56, .80, .95, 1.0, .97, .86, .66, .40, .13]) * rb; e = np.stack([np.cos(a0) * np.ones_like(t0), np.sin(a0) * np.ones_like(t0), t0 * 3], -1); return x * (1 + .10 * fbm(e * 1.3 + k * 7, 5, 3)), top - bl * t0
    if q["name"] in ("near", "half"):
        for j in range(9 if near else 5):                   # its own roots hold it together
            t0 = np.linspace(0, 1, 40 if near else 10); a0 = j * 2 * np.pi / 9 + (-1) ** j * r.uniform(.8, 2.6) * t0 + .35 * n1(t0 * 4 + j * 3, k, 2); x, zz = on(t0, a0); rr = (.0034 if near else .0045) * z * (1.15 - .5 * t0) * (1 + .15 * n1(t0 * 12, j)); x = x + rr * .55 + .003 * np.maximum(0, n1(t0 * 6 + j, k + 5)); out.append(tube(np.stack([np.cos(a0) * x, np.sin(a0) * x, zz], -1), rr, 6 if near else 3, up=(np.cos(a0[0]), np.sin(a0[0]), 0), mat=2, a=dict(up=1.0)))
    if near:
        for j in range(34):                                 # grit in the clay, stray rootlets
            t0 = np.array([r.uniform(.12, .93)]); a0 = np.array([r.uniform(0, 6.283)]); x, zz = on(t0, a0); e = np.array([np.cos(a0[0]), np.sin(a0[0]), 0]); size = rb * r.choice([.05, .08, .12, .17], p=[.35, .33, .22, .10]) * r.uniform(.8, 1.2); th, ph = np.meshgrid(np.linspace(0, np.pi, 7), np.arange(9) * 2 * np.pi / 9, indexing="ij"); S = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1); S = S * (1 + .45 * fbm(S * 1.5 + j * 5, k + j, 2))[..., None] * r.uniform(.6, 1.3, 3) * size; S = np.sign(S) * np.minimum(np.abs(S), size * r.uniform(.55, .95, 3)); out.append(M((S + e * (x[0] - .45 * size) + [0, 0, zz[0]]).reshape(-1, 3), grid_tris(7, 9, True)[:, ::-1], None, 3, dict(up=.5, side=r.uniform(1.0, 2.0))))
        for j in range(30): t0 = r.uniform(.05, .98); h = top * t0; a0 = r.uniform(0, 6.283); L = r.uniform(.010, .042); v = np.linspace(0, 1, 5)[:, None]; e = np.array([np.cos(a0), np.sin(a0), 0]); out.append(tube(np.array([0, 0, h]) + e * (fat * .6 + L * v) + np.array([0, 0, -1]) * (L * r.uniform(.3, 1.3) * v ** 1.6), np.linspace(.0009, .0003, 5), 3, up=(0, 0, 1), mat=2, a=dict(up=t0)))
    if q["name"] != "far": v = np.linspace(0, 1, 14 if near else 4); C = np.stack([.10 * nib * np.sin(v * 2.4), 0 * v, top - bl * .965 - (nib + bl * .035) * v], -1); C[:, 0] -= C[-1, 0] * v ** 2; out.append(tube(C, rb * np.interp(v, [0, .12, .5, 1], [.20, .17, .10, .012]) * (1 + (.04 * np.sin(v * 50) if near else 0)), 10 if near else 4, up=(0, 1, 0), mat=4, a=dict(up=v)))
    return join(out)
