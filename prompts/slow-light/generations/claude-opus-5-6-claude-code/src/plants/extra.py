"""Three plants that belong to this world and nowhere else.

Tremblers  (sound)          skins stretched on stiff spokes, ankle-high over bare clay. The ground's shaking sorts their pale dust into
                            standing-wave figures, so the skin draws the last thing it heard. Patterns come from trembler_solve.py.
Tuners     (touch)          tufts of thin stalks round an old, broken ring, hardly two of one length, many with a little weight on the tip. Every
                            stalk answers one pitch of footstep, like an ear turned inside out. They grow beside the trails.
Jacks      (freeze, thaw)   stems that fill with water by day. Each night it freezes, squeezes out of their slits as curled ribbons of ice and lifts the
                            stone on their heads by the thickness of a coin; each morning they grow into the gap. The stone shades its own ice.
Materials: tremblers 0 skin, 1 underside, 2 rim, 3 wood. tuners 0 rod, 1 weight, 2 creeping stem. jacks 0 stem, 1 stone, 2 ice."""
import numpy as np, pathlib
from .geo import *
NEAR, MID, FAR = dict(name="near"), dict(name="mid"), dict(name="far")
CACHE = pathlib.Path(__file__).parent / "cache"

# ---- tremblers
def _pl(seed, n, R, at, h, tilt=0, az=0, dead=False): return dict(seed=seed, n=n, R=R, at=at, h=h, tilt=tilt, az=az, dead=dead)
TREMBLERS = [
    [_pl(1, 7, .34, (0, 0), .17), _pl(2, 6, .21, (.36, .17), .10, 8, 30), _pl(3, 6, .17, (-.26, .27), .08, 10, 130), _pl(4, 5, .13, (-.31, -.13), .065, 12, 205), _pl(5, 7, .19, (.15, -.36), .09, 14, 290, True)],
    [_pl(6, 8, .27, (0, 0), .13, 3, 80), _pl(7, 6, .24, (-.38, .10), .19, 5, 170), _pl(8, 5, .12, (.27, -.20), .06, 14, 320)],
    [_pl(9, 6, .15, (0, 0), .09), _pl(10, 5, .11, (.20, .09), .06, 9, 25), _pl(11, 5, .09, (-.15, .12), .05, 12, 140), _pl(12, 6, .13, (-.10, -.20), .07, 10, 245)],
]
def plate_edge(p, th):
    """Outline of a skin pulled tight between its spokes: sags inwards from tip to tip."""
    r = np.random.default_rng(p["seed"] * 11); n = p["n"]; a = (np.arange(n) + r.uniform(-.17, .17, n)) * 2 * np.pi / n; L = p["R"] * r.uniform(.84, 1.10, n); z = r.normal(0, .035, n) * p["R"]; t = np.mod(np.asarray(th) - a[0], 2 * np.pi); b = np.append(a - a[0], 2 * np.pi); i = np.clip(np.searchsorted(b, t, side="right") - 1, 0, n - 1); w = b[i + 1] - b[i]; u = (t - b[i]) / w; r0, r1 = L[i], L[(i + 1) % n]; chord = r0 * r1 * np.sin(w) / (r0 * np.sin(u * w) + r1 * np.sin((1 - u) * w)); return chord * (1 - .14 * np.sin(np.pi * u)), lerp(z[i], z[(i + 1) % n], u * u * (3 - 2 * u)) - .05 * p["R"] * np.sin(np.pi * u), a, L, z
_D = {}
def dust(seed):
    if not _D:
        f = CACHE / "trembler.npz"
        if f.exists(): z = np.load(f); _D.update({k: z[k] for k in z.files})
    return _D.get(str(seed))
def sample(img, x, y): n = img.shape[0]; i, j = np.clip((y + 1) / 2 * (n - 1), 0, n - 1.001), np.clip((x + 1) / 2 * (n - 1), 0, n - 1.001); a, b = i.astype(int), j.astype(int); fi, fj = i - a, j - b; return (img[a, b] * (1 - fj) + img[a, b + 1] * fj) * (1 - fi) + (img[a + 1, b] * (1 - fj) + img[a + 1, b + 1] * fj) * fi

def plate(p, q):
    near = q["name"] == "near"; r = np.random.default_rng(p["seed"] * 7); R = p["R"]; nu, nr = (144 if R > .2 else 96, 38 if R > .2 else 27) if near else (p["n"] * 2, 3); _, _, a, L, zt = plate_edge(p, [0.0]); th = np.arange(nu) * 2 * np.pi / nu if near else np.sort(np.concatenate([a % (2 * np.pi), (a + np.pi / p["n"]) % (2 * np.pi)])); re, ze, *_ = plate_edge(p, th); rho = np.linspace(.015 if near else .06, 1, nr)[:, None]; X, Y = rho * re * np.cos(th), rho * re * np.sin(th); dish = .15 * R; Z = ze * rho ** 1.7 - dish * (1 - rho ** 1.5); out = []
    da = np.min(np.abs(np.angle(np.exp(1j * (th[:, None] - a[None])))), 1)[None] * rho * re; ridge = .0032 * np.exp(-(da / .011) ** 2) * ss(.05, .3, rho); D = 0 * Z; img = dust(p["seed"])
    if img is not None and near: D = sample(img[0], X / (R * 1.12), Y / (R * 1.12))
    if not p["dead"]:
        P = np.stack([X, Y, Z + ridge + .004 * R / .2 * fbm(np.stack([X / R * 3, Y / R * 3, 0 * X + p["seed"]], -1), 4, 3) + .0021 * D], -1); keep = None
        if near: k = r.integers(1, 4); keep = np.full(Z.shape, 1.0); 
        if near:
            for j, w, hs, tr in zip(r.integers(0, nu, k), r.uniform(.5, 1.03, k), r.uniform(.008, .026, k), r.uniform(0, 6.283, k)):      # holes: pulled long by the tension in the skin, ragged, some torn on towards the rim
                dx, dy = X - re[j] * np.cos(th[j]) * w, Y - re[j] * np.sin(th[j]) * w; a0 = th[j]; al, ac = dx * np.cos(a0) + dy * np.sin(a0), -dx * np.sin(a0) + dy * np.cos(a0); an = np.arctan2(ac, al); keep = np.minimum(keep, np.hypot(al / 1.7, ac) - hs * (1 + .55 * n1(an * 1.6 + tr, p["seed"] + j, 3))); slit = np.where(al > 0, np.abs(ac + .15 * hs * np.sin(al * 260)) - .0022 * (1 - al / (hs * 5)), 1); keep = np.minimum(keep, slit)
        out.append(sheet(P[:, :] if near else P, .0016, keep, dict(dust=D, up=rho * np.ones((1, len(th))), side=np.clip(da / .02, 0, 1)), wrap=True, mats=(1, 0, 2) if near else (0, 1, 2), solid=near))            # the grid's own front looks down
        m = out[-1]; m.t = m.t if near else m.t
    else:                                                   # an old one: bare spokes and a few shreds
        for j in range(p["n"]):
            if r.random() < .6: s = ss(0, 1, np.linspace(0, 1, 9))[:, None]; t2 = a[j] + np.linspace(-.02, .55 * r.uniform(.4, 1), 8); re2, ze2, *_ = plate_edge(p, t2); rr = lerp(.35 * r.uniform(.6, 1.2), .98, s); X2, Y2 = rr * re2 * np.cos(t2), rr * re2 * np.sin(t2); w = np.linspace(0, 1, 8)[None]; out.append(sheet(np.stack([X2, Y2, ze2 * rr ** 1.7 - dish * (1 - rr ** 1.5) - .07 * w ** 1.6 * s + .012 * n1(w * 4 + j, 3)], -1), .0016, .5 - w - .3 * n1(s * 6 + j, 9, 2) + .2, dict(up=rr * np.ones((1, 8)), side=1.0 + 0 * X2), mats=(1, 0, 2) if near else (0, 1, 2), solid=near))
    ns, nt = (22, 8) if near else (3, 3); top = np.array([0, 0, -dish - .010])
    for j in range(p["n"]):                                 # spokes underneath, their tips hooked over the rim
        s = np.linspace(0, 1, ns); s2 = s * 1.03; rr = np.minimum(s2, 1) * L[j]; z = zt[j] * s2 ** 1.7 - dish * (1 - np.minimum(s2, 1) ** 1.5) - lerp(.010, .0045, s); d = np.array([np.cos(a[j]), np.sin(a[j])]); C = np.stack([rr * d[0], rr * d[1], z], -1)
        if near: k = np.linspace(0, 1, 9)[1:]; hook = np.array([d[0], d[1], 0]) * (np.sin(k * 2.6) * .013)[:, None] + np.array([0, 0, 1]) * ((1 - np.cos(k * 2.6)) * .011)[:, None]; C = np.concatenate([C, C[-1] + hook]); s = np.concatenate([s, 1 + .06 * k])
        if p["dead"]: C[:, 2] -= .05 * r.random() * np.clip(s, 0, 1) ** 2; cut = int(len(C) * (1 if r.random() < .5 else r.uniform(.45, .9))); C, s = C[:max(cut, 3)], s[:max(cut, 3)]
        out.append(tube(C, np.interp(s, [0, .1, 1, 1.06], [.0085, .0068, .0036, .0010]) * (R / .25) ** .5 * (1 + .12 * n1(s * 9 + j * 5, p["seed"], 2)), nt, up=(0, 0, 1), mat=3, caps=(False, near), a=dict(up=np.clip(s, 0, 1))))
    m = join(out); T = rot((-np.sin(np.radians(p["az"])), np.cos(np.radians(p["az"])), 0), np.radians(p["tilt"])); c = np.array([p["at"][0], p["at"][1], p["h"] + dish]); m = m.at(T, c); e = c + T @ top      # stem from the shared root up to the hub
    n = 34 if near else 3; s = np.linspace(0, 1, n); foot = np.array([p["at"][0] * .86, p["at"][1] * .86, -.015]); C = lerp(foot, e, s[:, None]) + np.array([.010, .006, 0]) * np.sin(s * np.pi)[:, None]; k = 14 if near else 4; ring = 1 + .10 * np.abs(np.sin(s * p["h"] / .009 * np.pi)); rad = .014 * (R / .25) ** .6 * (1 + 1.3 * np.exp(-s / .13) + .9 * np.exp(-(1 - s) / .10)) * ring; g = 1 + .10 * around(np.arange(k) * 2 * np.pi / k, s[:, None] * 3, p["seed"], 3); return join([m, tube(C, rad[:, None] * g, k, up=(1, 0, 0), mat=3, caps=(False, True), a=dict(up=0 * s))])

def trembler(i, q=NEAR):
    if q["name"] == "far":
        out = []
        for p in TREMBLERS[i][:2]: th = np.arange(5) * 2 * np.pi / 5; re, *_ = plate_edge(p, th); V = np.stack([re * np.cos(th) + p["at"][0], re * np.sin(th) + p["at"][1], 0 * th + p["h"] + .12 * p["R"]], -1); out.append(M(V, [[0, 1, 2], [0, 2, 3], [0, 3, 4]], a=dict(up=1.0, dust=.20)))
        return join(out)
    g = TREMBLERS[i] if q["name"] == "near" else [p for p in TREMBLERS[i] if not p["dead"]][:3]; out = [plate(p, q) for p in g]
    if q["name"] == "near":                                 # runners joining the group, half in the clay
        for p in g[1:]: s = np.linspace(0, 1, 26)[:, None]; e = np.array([*p["at"], 0]) * .86; w = np.array([-e[1], e[0], 0]); C = e * s + w * .10 * np.sin(s * np.pi * 1.5 + p["seed"]) * (1 - s) * s * 4 + np.array([0, 0, 1]) * (.004 + .006 * n1(s * 4, p["seed"])); out.append(tube(C, .0085 * (1 + .25 * n1(s[:, 0] * 9, p["seed"] + 3, 2)), 9, up=(0, 0, 1), mat=3, a=dict(up=0 * s[:, 0])))
    return join(out)

# ---- tuners
# An old plant creeps outwards from where it began: the middle dies off, the ring breaks open. R: radius of the ring, H: tallest stalk, n: tufts, open: where the ring is broken (from, how wide), bare: where it is thin
TUNERS = [
    dict(seed=1, R=.40, H=1.16, n=12, open=(200, 80), bare=(70, 120)),
    dict(seed=2, R=.29, H=.84, n=9, open=(15, 95), bare=(240, 115)),
    dict(seed=3, R=.19, H=.52, n=6, open=(130, 110), bare=(310, 110)),
    dict(seed=4, R=.46, H=.98, n=14, open=(290, 70), bare=(40, 130)),
    dict(seed=5, R=.23, H=1.02, n=6, open=(60, 140), bare=(205, 90)),
]
LEE = np.array([0, -1.0, 0])          # the stalks have grown away from the wind, towards -Y; place.py turns every plant so that this is where the wind of this land goes
def _stalk(P, h, lean, az, bend, r0, r, seed, near, cut=1.0, fold=None, old=0.0, head=True):
    """One stalk: a slight curve of its own and the long bend the wind has given it. fold: where it is snapped, its upper part hanging down. Ends in a little seed head, if it still has one."""
    m = 15 if near and h > .15 else 6 if near else 4; s = np.linspace(0, cut, m); d0 = np.array([np.sin(lean) * np.cos(az), np.sin(lean) * np.sin(az), np.cos(lean)]); wob = np.stack([n1(s * 1.6, seed), n1(s * 1.6, seed + 1), 0 * s], -1); d = d0 + LEE * (bend * s ** 1.35)[:, None] + wob * .16 - np.array([0, 0, 1]) * (.30 * bend * s ** 3)[:, None]
    if fold is not None: a = r.uniform(0, 6.283); hang = unit(np.array([.55 * np.cos(a), .55 * np.sin(a), -1.0])); q = ss(fold - .015, fold + .015, s)[:, None]; d = unit(d) * (1 - q) + hang * q
    d = unit(d); C = P + np.concatenate([[[0, 0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(s)[:, None], 0)]) * h; C[:, 2] = np.maximum(C[:, 2], P[2] - .004); w = np.interp(s, [0, .04, .15, .6, 1], [1.7, 1.2, 1.0, .62, .26]) * (1 + .12 * n1(s * 9, seed + 3)); w = w * (1 - .55 * np.exp(-((s - fold) / .02) ** 2)) if fold is not None else w; tone = r.random(); out = [tube(C, r0 * w * (1 if near else 1.5), (6 if h > .15 else 3) if near else 3, up=(1, .2, 0), mat=0, caps=(False, near and cut < 1), a=dict(up=s, pitch=tone, old=old))]
    if head and cut == 1 and fold is None:
        e = unit(C[-1] - C[-2] - np.array([0, 0, .5 * r.random()])); hl, hw = r.uniform(.013, .030) * (h / .8) ** .4, r0 * r.uniform(1.1, 2.0); t = np.linspace(0, 1, 8 if near else 3); H = C[-1] - e * .002 + e * (hl * t)[:, None] - np.array([0, 0, 1]) * (.25 * hl * t ** 2)[:, None]; pr = np.interp(t, [0, .12, .30, .60, .85, 1], [.25, .55, .95, 1.0, .60, .06]) * hw; out.append(tube(H, pr if near else np.array([hw * .7, hw * 1.2, 0]), 7 if near else 3, up=(1, .2, 0), flat=.6, mat=1, caps=(False, near), a=dict(up=1, pitch=tone, old=old)))
    return out
def tuner(i, q=NEAR):
    c = TUNERS[i]; r = np.random.default_rng(c["seed"] * 31); near = q["name"] == "near"; R, H = c["R"], c["H"]; deg = np.pi / 180; sq = .86; away = lambda t, at, wide: np.abs(np.angle(np.exp(1j * (t - (at + wide / 2) * deg)))) - wide / 2 * deg          # negative inside a sector
    ring = lambda t: R * (1 + .24 * fbm(np.stack([np.cos(t) * 1.2, np.sin(t) * 1.2, 0 * t + c["seed"] * 3.3], -1), c["seed"], 2) + .07 * noise(np.stack([np.cos(t) * 4, np.sin(t) * 4, 0 * t], -1), c["seed"] + 4)); thick = lambda t: ss(-.10, .22, away(t, *c["open"])) * (.30 + .70 * ss(-.15, .15, away(t, *c["bare"]))); place = lambda t, k: np.array([ring(t) * k * np.cos(t), ring(t) * k * np.sin(t) * sq, 0]); out = []
    # the tufts: crowded here, a gap there
    T = []; tries = 0
    while len(T) < c["n"] and tries < 4000:
        tries += 1; t = r.uniform(0, 6.283)
        if r.random() < float(thick(np.array(t))) ** 2.2 and all(abs(np.angle(np.exp(1j * (t - u)))) > r.uniform(.10, .30) for u in T): T.append(t)
    if q["name"] == "far":
        for t in T[:6]: B = place(np.array(t), 1.0); h = H * r.uniform(.5, .95); w = np.array([.016, 0, 0]); out.append(M([B - w, B + w, B + [0, 0, h] + LEE * h * .32 + place(np.array(t), .12)], [[0, 1, 2]], a=dict(up=np.array([0, 0, 1.0]), pitch=.5, old=0.0)))
        return join(out)
    # the low cushion of dead stubble and blown dust under them, broken open on one side
    nt, nu = (150, 9) if near else (26, 4); t = np.arange(nt) * 2 * np.pi / nt; u = np.linspace(0, 1, nu); hi = np.clip(.036 * (R / .4) ** .5 * thick(t) * (1 + 1.1 * fbm(np.stack([np.cos(t) * 3, np.sin(t) * 3, 0 * t], -1), c["seed"] + 9, 3)), 0, None); wide = .17 + .12 * fbm(np.stack([np.cos(t) * 2, np.sin(t) * 2, 0 * t + 5], -1), c["seed"] + 11, 2) + .05 * thick(t); g, tt = np.meshgrid(u, t, indexing="ij"); k = 1 + (g - .5) * 2 * wide[None]; rr = ring(t)[None] * k; X = np.stack([rr * np.cos(tt), rr * np.sin(tt) * sq], -1); lump = noise(np.concatenate([X * 30, 0 * X[..., :1]], -1), c["seed"] + 13) + .6 * noise(np.concatenate([X * 85, 0 * X[..., :1] + 4], -1), c["seed"] + 14); z = hi[None] * np.sin(np.pi * g) ** .75 * (1 + .30 * lump) - .007 + .010 * np.sin(np.pi * g) * thick(t)[None]
    V = np.concatenate([X, z[..., None]], -1).reshape(-1, 3); out.append(M(V, grid_tris(nu, nt, True), None, 2, dict(up=0.0, pitch=.5, old=1.0))); top = lambda a, k: float(np.interp((a % 6.283185) / 6.283185 * nt, np.arange(nt + 1), np.append(hi, hi[0]))) * max(0.0, 1 - ((k - 1) / .2) ** 2)
    if near:                                         # stubble: what is left of a hundred summers
        n = int(560 * R / .4); a = r.uniform(0, 6.283, n * 3); a = a[r.random(n * 3) < thick(a)][:n]
        for x in a: k = 1 + r.normal(0, .085); B = place(np.array(x), k) + [0, 0, top(x, k) - .004]; h = float(np.clip(np.exp(r.normal(-3.75, .45)), .009, .060)); le, az = abs(r.normal(0, .50)), r.uniform(0, 6.283); e = B + h * np.array([np.sin(le) * np.cos(az), np.sin(le) * np.sin(az), np.cos(le)]); w = r.uniform(.0009, .0019); out.append(tube(np.stack([B, .5 * (B + e) + r.normal(0, .05 * h, 3), e]), np.array([w * 1.4, w, w * .75]), 3, up=(1, .2, 0), mat=0, caps=(False, True), a=dict(up=.25, pitch=r.random(), old=1.0)))
    thin = lambda h: .0040 * (h / 1.0) ** .6 * r.uniform(.72, 1.25)
    for j, x in enumerate(T):
        many = int(r.integers(3, 10)); tall = H * r.uniform(.58, 1.0) if j else H; lean, turn = r.uniform(.05, .26), x + r.normal(0, .6); many = many if near else max(2, many // 3)
        for m in range(many):
            k = 1 + r.normal(0, .05); B = place(np.array(x + r.normal(0, .016) / R), k) + [0, 0, top(x, k) - .006]; h = max(tall * (1 if m == 0 else r.uniform(.50, 1.0)), .40 * H); fate = r.random(); d = np.array([np.sin(lean) * np.cos(turn), np.sin(lean) * np.sin(turn)]) + r.normal(0, .075, 2); le, az = float(np.hypot(*d)), float(np.arctan2(d[1], d[0])); out += _stalk(B, h, le, az, r.uniform(.22, .62), thin(h), r, c["seed"] * 1000 + j * 20 + m, near, cut=r.uniform(.12, .55) if fate < .10 else 1.0, fold=r.uniform(.30, .72) if .10 <= fate < .19 else None, head=r.random() < .66)
    for m in range(int(r.integers(2, 5)) if near else 1): x = (c["bare"][0] + r.uniform(.1, .9) * c["bare"][1]) * deg; h = H * r.uniform(.40, .62); out += _stalk(place(np.array(x), 1 + r.normal(0, .06)) - [0, 0, .004], h, r.uniform(.05, .4), r.uniform(0, 6.283), r.uniform(.3, .8), thin(h), r, c["seed"] * 1000 + 700 + m, near)          # the thin third: a few that stand alone
    if near:
        for m in range(int(r.integers(5, 9))):          # fallen ones, flat on the ground, mostly down the wind
            x = r.uniform(0, 6.283); a = -np.pi / 2 + r.normal(0, .75); h = H * r.uniform(.35, .85); s = np.linspace(0, 1, 9); a_ = a + .5 * n1(s * 1.3, c["seed"] * 50 + m); D = np.stack([np.cos(a_), np.sin(a_), 0 * s], -1); C = place(np.array(x), r.uniform(.8, 1.25)) + np.concatenate([[[0, 0, 0]], np.cumsum((D[1:] + D[:-1]) / 2, 0)]) * h / 8; C[:, 2] = .006 + .010 * np.abs(n1(s * 3, m)); out.append(tube(C, thin(h) * np.interp(s, [0, .1, 1], [1.2, 1, .35]), 5, up=(0, 0, 1), mat=0, caps=(True, True), a=dict(up=.2 + .6 * s, pitch=r.random(), old=.7)))
    # the inner ring: older growth, short and grey, bent over each other
    for m in range(int((80 if near else 9) * R / .4)):
        x = r.uniform(0, 6.283); k = r.uniform(.28, .74); h = H * r.uniform(.11, .32); out += _stalk(place(np.array(x), k) - [0, 0, .004], h, r.uniform(.45, 1.15), x + r.choice([-1, 1]) * r.uniform(.5, 1.9), r.uniform(.2, .7), .0026 * r.uniform(.8, 1.3), r, c["seed"] * 1000 + 800 + m, near, cut=r.uniform(.5, .95) if r.random() < .4 else 1.0, fold=r.uniform(.3, .7) if r.random() < .3 else None, old=r.uniform(.7, 1.0), head=False)
    return join(out)

# ---- jacks
# stone size; where its middle is now (x, y, height); tilt in degrees and towards where; stems: foot x, y, point under the stone u, v (-1..1), thickness, sideways bow; snapped: foot x, y, length, lean in degrees, towards where
JACKS = [
    dict(seed=1, stone=(.54, .40, .115), at=(.05, -.02, .30), tilt=(15, 40), stems=[(-.09, .03, -.50, .12, .0185, .05), (.07, .07, .22, .50, .0140, -.07), (.03, -.09, .30, -.55, .0160, .04)], snapped=[(-.02, -.13, .11, 24, 250)]),
    dict(seed=2, stone=(.31, .24, .080), at=(-.035, .02, .165), tilt=(21, 200), stems=[(.02, .02, .10, -.10, .0150, .035), (-.06, -.03, -.62, -.35, .0105, -.03)], snapped=[]),
    dict(seed=3, stone=(.42, .35, .135), at=(.17, .06, .52), tilt=(12, 330), stems=[(-.05, -.04, -.45, -.30, .0200, .10), (.05, .06, -.10, .55, .0165, .06), (.08, -.05, .45, -.35, .0150, .13), (-.09, .07, -.62, .42, .0115, .12)], snapped=[(.01, .15, .17, 35, 60), (-.15, -.02, .07, 15, 180)]),
    dict(seed=4, stone=(.47, .37, .105), at=(.25, .05, .120), tilt=(31, 185), stems=[(.02, .03, -.72, .05, .0170, -.12)], snapped=[(-.07, -.04, .19, 38, 20), (-.02, .11, .25, 22, 330), (.05, -.10, .08, 12, 280)]),        # fell some mornings ago
]
def stone(size, seed, near=True):
    """A flat stone split by frost: broken along flat planes and thin beds, only its edges a little worn."""
    r = np.random.default_rng(seed); sx, sy, sz = np.array(size) / 2; h = max(size) / (58 if near else 9); ax = [np.arange(-s * 1.2 - 2 * h, s * 1.2 + 2 * h, h) for s in (sx, sy, sz)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); z = G[..., 2]; bed = np.cumsum(r.uniform(.10, .45, 12)) * size[2] - sz * 1.3; layer = np.searchsorted(bed, z + .05 * G[..., 0] + .006 * noise(G * 9, seed + 5)); W = G + (.06 * size[2] * fbm(G * 9, seed + 7, 2))[..., None]; U = W / [sx, sy, sz]; d = []
    for i in range(9): a = i * 2 * np.pi / 9 + r.uniform(-.28, .28); nrm = unit([np.cos(a), np.sin(a), r.uniform(-.30, .30)]); step = r.uniform(-.06, .06, 14)[layer]; d.append(((U @ nrm) - r.uniform(.72, 1.02) + step) * min(sx, sy))
    for sgn in (1, -1):
        for _ in range(3): nrm = unit([r.normal(0, .13), r.normal(0, .13), sgn]); d.append(((U @ nrm) - r.uniform(.80, 1.0)) * sz)
    k = .0035 * max(size) / .5; m = np.stack(d); top = m.max(0); f = top + k * np.log(np.exp(np.clip((m - top) / k, -60, 0)).sum(0)); return nets(f + .012 * size[2] * fbm(G * 38, seed, 3) + .008 * fbm(G * 6, seed + 1, 2), [a[0] for a in ax], h, mat=1).put(up=1.0)

def stem(C, r0, seed, near, slit, held=True):
    """A stem built of thin discs, one for each frost. slit: angle of the crack the ice comes out of."""
    r = np.random.default_rng(seed); L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); nu = 13 if near else 4; th = np.arange(nu) * 2 * np.pi / nu
    if not near: s = np.linspace(0, 1, 4); return tube(resample(C, 4), r0 * np.interp(s, [0, .3, 1], [1.7, 1, 1.2]), nu, up=(1, .1, .01), mat=0, caps=(False, False), a=dict(up=s))
    k = int(L / .0074); e = np.cumsum(np.r_[0, r.uniform(.6, 1.4, k)]); e /= e[-1]; s = np.sort(np.concatenate([e, (e[1:] + e[:-1]) / 2])); disc = np.tile([0.0, 1.0], k + 1)[:len(s)]; P = resample(C, len(s), s); vary = 1 + .10 * n1(np.arange(len(s)) // 2 * 1.7, seed + 9); pr = r0 * np.interp(s, [0, .05, .22, .9, .965, 1], [2.0, 1.35, 1.0, .92, 1.25 if held else .95, 1.5 if held else .7]); g = 1 + .10 * around(th, s[:, None] * 5, seed + 40, 3, 1.4); R = pr[:, None] * (.86 + .14 * disc)[:, None] * vary[:, None] * g; gap = np.abs(np.angle(np.exp(1j * (th - slit)))); R = R * (1 - .30 * np.exp(-(gap / .22) ** 2)[None] * ss(.08, .2, s)[:, None] * ss(.97, .85, s)[:, None])
    m = tube(P, R, nu, up=(1, .1, .01), mat=0, caps=(False, True), a=dict(up=s, disc=disc))
    if not held: q = m.v[-nu - 1:-1]; q[:, 2] += r0 * 1.6 * r.uniform(-1, 1.3, nu); m.v[-nu - 1:-1] = q
    return m

def ribbons(C, r0, slit, seed, amount=1.0):
    """Ice pressed out of the slit in the night: one continuous comb of fibres along the stem that has parted into locks and curled, each lock its own way."""
    r = np.random.default_rng(seed); L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); nz = max(16, int(L * .78 / .0042)); nt = 30; w = np.linspace(.08, .86, nz); P = resample(C, nz, w); T, A, B = frames(P, (1, .1, .01)); o = np.cos(slit) * A + np.sin(slit) * B; sd = np.cross(T, o); z = w * L; t = np.linspace(0, 1, nt)[:, None]; sg = r.choice([-1, 1]); cut = [z[0]]
    while cut[-1] < z[-1]: cut.append(cut[-1] + r.uniform(.014, .050))
    cut = np.array(cut); k = np.clip(np.searchsorted(cut, z, side="right") - 1, 0, len(cut) - 2); mid = (cut[k] + cut[k + 1]) / 2; half = (cut[k + 1] - cut[k]) / 2; f = (z - mid) / half; q = r.random((len(cut), 5)); ln = np.minimum(L * .62, .17) * amount * (.45 + .75 * q[k, 0]) * (1 - .45 * w) * (1 - .22 * f ** 2) * np.where(q[k, 4] < .16, .22, 1); turn = 2.2 + 4.6 * q[k, 1] + 1.2 * f * (q[k, 2] - .5); lean = (q[k, 3] - .5) * 1.1
    an = sg * turn * t ** 1.55 + .35 * n1(t * 2.5 + z * 9, seed + 3); st = ln / nt * lerp(1.0, .62, t); px, py = np.cumsum(np.cos(an) * st, 0), np.cumsum(np.sin(an) * st, 0); pinch = 1 - .55 * t ** 1.4 * (.4 + .6 * q[k, 2]); along = (mid - z) * (1 - pinch) + lean * ln * t ** 1.3 - .10 * ln * t ** 2
    G = P[None] + o * r0 * .55 + px[..., None] * o + py[..., None] * sd + T * along[..., None]; comb = np.abs(n1(z * 310, seed + 5)) * .30 + np.abs(n1(z * 90, seed + 6)) * .35; keep = np.minimum((1 - t - comb * .75) * ln, ((1 - np.abs(f)) * half + .0004) * 2 - .0012 * t); U = np.repeat(z[None], nt, 0); return sheet(G, lerp(.0016, .0006, t) * np.ones((1, nz)), np.minimum(keep, 1), dict(up=np.repeat(t, nz, 1), side=U / .2), mats=(2, 2, 2), uv=(U, t * ln))

def rag(C, slit, w, seed):
    """The ice as three bent white flakes, for a distance."""
    P = resample(C, 5, np.array([.06, .28, .50, .68, .84])); o = np.array([np.cos(slit), np.sin(slit), 0]); s = np.array([-o[1], o[0], 0]); r = np.random.default_rng(seed); k = min(w, .10) * np.array([.7, 1, .8, .55, .3]) * r.uniform(.7, 1.3, 5); E = P + o * k[:, None] + s * (k * r.uniform(-.6, .6, 5))[:, None] - np.array([0, 0, .02]); V = np.concatenate([P, E]); return M(V, [[i, i + 1, i + 6] for i in range(4)] + [[i, i + 6, i + 5] for i in range(4)], mat=2, a=dict(up=np.tile(np.linspace(0, 1, 5), 2)))

def jack(i, q=NEAR, ice=True):
    c = JACKS[i]; r = np.random.default_rng(c["seed"] * 53); near = q["name"] == "near"; sx, sy, sz = c["stone"]; ang, az = c["tilt"]; Rt = rot((-np.sin(np.radians(az)), np.cos(np.radians(az)), 0), np.radians(ang)); top = np.array(c["at"]); out = []
    if q["name"] == "far":
        a = np.arange(4) * np.pi / 2 + .6; V = np.stack([np.cos(a) * sx * .55, np.sin(a) * sy * .55, 0 * a], -1); V = np.concatenate([V @ Rt.T + top + [0, 0, sz * .4], [[-.05, 0, 0], [.05, 0, 0], top]]); return M(V, [[0, 1, 2], [0, 2, 3], [4, 5, 6]], mat=[1, 1, 0], a=dict(up=np.array([1, 1, 1, 1, 0, 0, 1.0])))
    st = stone(c["stone"], c["seed"] * 5, near).at(Rt @ rot((0, 0, 1), c["seed"] * .8), top); out.append(st if near else M(st.v[st.t].reshape(-1, 3), np.arange(3 * len(st.t)).reshape(-1, 3), None, 1, dict(up=np.ones(3 * len(st.t)))))     # flat sides at a distance
    for j, (x, y, u, v, r0, bow) in enumerate(c["stems"]):
        b = np.array([x, y, -.02]); e = Rt @ np.array([u * sx / 2, v * sy / 2, -sz * .40]) + top; n = 26; s = np.linspace(0, 1, n)[:, None]; d = e - b; w = unit(np.cross(d, [0, 0, 1]) + 1e-6); w2 = unit(np.cross(d, w)); C = b + d * s + (w * (bow + .035 * n1(s * 2.3, c["seed"] * 9 + j)) + w2 * (.4 * bow * (-1) ** j + .03 * n1(s * 2.6 + 5, c["seed"] * 9 + j))) * (np.sin(np.pi * s) * np.linalg.norm(d) / .4 * 1.0); sl = r.uniform(0, 6.283); out.append(stem(C, r0, c["seed"] * 100 + j, near, sl))
        if near and ice: out.append(ribbons(C, r0, sl, c["seed"] * 200 + j))
        if not near and ice: out.append(rag(C, sl, .13 * np.linalg.norm(d) / .3, c["seed"] * 7 + j))
    for j, (x, y, L, le, to) in enumerate(c["snapped"]):
        le, to = np.radians(le), np.radians(to); s = np.linspace(0, 1, 14)[:, None]; d = np.array([np.sin(le) * np.cos(to), np.sin(le) * np.sin(to), np.cos(le)]); C = np.array([x, y, -.02]) + d * L * s + np.array([np.cos(to), np.sin(to), -.3]) * (.18 * L * s ** 2); sl = to + r.uniform(1.5, 4.5); out.append(stem(C, r.uniform(.011, .016), c["seed"] * 100 + 50 + j, near, sl, held=False))
        if near and ice and L > .10: out.append(ribbons(C, .012, sl, c["seed"] * 200 + 50 + j, .75))
    if near:
        for j in range(7): a = r.uniform(0, 6.283); s = np.linspace(0, 1, 11); d = np.array([np.cos(a), np.sin(a), 0]); L = r.uniform(.06, .17); C = d * (.04 + L * s)[:, None] + np.array([-d[1], d[0], 0]) * (.2 * L * np.sin(s * 4 + j) * s)[:, None] + np.array([0, 0, 1]) * (.012 * (1 - s) - .010 * s)[:, None]; out.append(tube(C, .0088 * (1 - .7 * s) * (1 + .2 * n1(s * 8, j, 2)), 7, up=(0, 0, 1), mat=0, a=dict(up=0 * s)))
    return join(out)
