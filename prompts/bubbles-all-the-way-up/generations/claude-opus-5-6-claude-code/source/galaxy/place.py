"""Our galaxy and its neighbours: what is where, when, how bright. Our own program draws it (galaxy/draw.py), not Blender. Unit: radius of our galaxy. The origin is the cloud, one knot in an arm."""
import numpy as np, path
PLACE = "galaxy"
ss = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(min(max((x - a) / (b - a), 0.), 1.))
def EXPOSURE(t): return 0.                                       # already in the light
TOP = 5.                                                         # a star brighter than this in one pixel is fully exposed and starts to spread
GAIN = .9; CAP = .90                                             # a star's own limit when it is near (light in one pixel, middle value)
def gain(t): return GAIN * (.40 + .60 * ss(t, 43.2, 44.7))
def there(t): return ss(t, 42.0, 42.7)                           # stars and dust come up round the cloud
def haze(t): return .20 + .80 * ss(t, 42.9, 44.7)               # light of the stars that are too many to be points: while we are among them most of it is points
SHUTTER = .5                                                     # single stars leave half as long a streak as everything else
def near(t): return 1.0 * ss(t, 42.6, 43.2) * (1 - ss(t, 43.9, 45.1)), ss(t, 43.7, 44.9)      # threads of dust and lit gas round our knot; its own nebula, which stays when the cloud has sunk
def group(t): return ss(t, 48.6, 49.4) * (1 - ss(t, 50.3, 50.9))      # galaxies come in groups and strings
LUMPS = .28, 2.5, 9.                                             # light between the strings, on them, how narrow they are
YOUNG = 1.15
def single(t): return .40 - .34 * ss(t, 43.6, 45.3), .8 + (YOUNG - .8) * ss(t, 43.6, 45.4)                # how much of the light still stands in single stars, old and young: from afar they melt together, the young ones last
# ---------------------------------------------------------------- our galaxy
SIM = "tc"; KNOTS = dict(any=(-.54, -.26), rich=(-.192, -.477), ours=(-.302, .464), big=(-.517, -.036), bar=(-.523, .023), bar6=(-.430, .258)); T0 = 46.                        # KNOT: where the cloud sits in the simulated disc
TILT, AXIS = 52., 18.                                            # degrees between its axis and our line of sight; direction (in the world) towards which the axis leans
R0 = .30; RATE = .17                                             # radius up to which it turns nearly as one piece; radians a second in the middle
LEAN = 34.                                                       # the whole disc turned in its own plane, degrees
DISC = dict(h=.0062, hz=.019, zmax=.10, kap=1.6, gd=.70, gy=1.35, gh=.35, gs=.04, L=3.2, amp=.85, lam=.022, warp=.30, wave=1., near1=.9, gb=20., rb=.072, up=.008, front=.7); THICK = 1.2       # THICK: the dust near us, while we are in it, hides more
def _axes(tilt, axis, flip=1):
    a = np.radians(axis); s, c = np.sin(np.radians(tilt)), np.cos(np.radians(tilt)); n = np.array([s * np.cos(a), -c, s * np.sin(a)]) * flip; e = np.cross(n, [0, 1., 0]); e /= np.linalg.norm(e); return np.stack([e, np.cross(n, e), n], 1)
def turned(r, spin, wind): return spin + wind / np.sqrt(1 + r * r / R0 ** 2)
def pose(g, t):
    """where galaxy g is at this moment: middle, axes (times its size), how far it has turned"""
    M = g["M"] * g["size"]; q = {"M": M, "spin": np.radians(g.get("lean", 0.)), "wind": g.get("rate", 0.) * (t - T0), "haze": haze(t) if g["name"] == "disc" else 1.}
    if g["name"] == "disc": k = np.array(KNOTS.get(SIM, KNOTS['any'])); r = np.hypot(*k); a = turned(r, q["spin"], q["wind"]); e = _eye(t); q["eye"] = e / np.linalg.norm(e); q["room"] = room(t); q["single"] = single(t); q["near"] = near(t); q["c"] = -(M @ np.array([k[0] * np.cos(a) - k[1] * np.sin(a), k[0] * np.sin(a) + k[1] * np.cos(a), 0.]))
    elif "map" in g: q["c"] = np.array(g["at"], float); q["single"] = .10, .9
    else: a = g.get("turn", 0.) * (t - g["seen"][0]); c, s = np.cos(a), np.sin(a); q["M"] = M @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]); q["c"] = np.array(g["at"], float)
    return q
def room(t): return .040 * (1 - ss(t, 43.7, 45.0)) + .0004           # radius of the room for the real cloud and of the passage from it to us; it closes as the cloud's dust thins out (gone at 44.4 s) and its glow sinks (45.2 s)
# ---------------------------------------------------------------- the neighbours: each stands where it is seen at one moment at one place in the picture. (moment, x, y from -1 to 1, depth, size)
def _spot(t, x, y, d):
    from draw import camera_matrix
    M = camera_matrix(t); h = 18 / path.lens(t); return M[:3, 3] + d * (-M[:3, 2] + M[:3, 0] * x * h + M[:3, 1] * y * h * .5625)
NEIGHBOURS = [dict(name="edge", map=1, stars=1, n=2500000, disc=dict(up=0., h=.0074, kap=2.2, gb=14.), spot=(47.55, 1.02, .55, 7.5), face=47.9, size=2.4, look=(.9, .30), seen=(47.0, 50.4), rate=.05, bright=1.),
              dict(name="round", ball=1, stars="round", spot=(48.05, -1.0, .25, 17.), size=2.6, look=(.2, .4), seen=(46.7, 51.4), bright=.21, dots=1.),
              dict(name="pair", stars="pair", spot=(48.6, .55, -1.05, 40.), size=4.2, look=(.95, .12), seen=(47.8, 51.4), turn=.06, bright=.55)]
_done = {}
def galaxies(t):
    if not _done:
        for g in NEIGHBOURS:
            g["at"] = _spot(*g["spot"]); d = g["at"] - _eye(g.get("face", g["spot"][0])); d /= np.linalg.norm(d); up = np.array([np.cos(g["look"][1] * 6.283), 0, np.sin(g["look"][1] * 6.283)]); n = np.cross(d, up); n /= np.linalg.norm(n); n = n * np.sqrt(1 - .05 ** 2) - d * .05 if g["name"] == "edge" else n * np.cos(g["look"][0]) - d * np.sin(g["look"][0]); e = np.cross(n, d); e /= np.linalg.norm(e); g["M"] = np.stack([e, np.cross(n, e), n], 1)
        _done["disc"] = dict(name="disc", map=SIM, stars=SIM + "_stars", M=_axes(TILT, AXIS, -1), size=1., rate=RATE, lean=LEAN - np.degrees(np.arctan2(*KNOTS.get(SIM, KNOTS["any"])[::-1])))
    o = _eye(t); L = [dict(_done["disc"], far=path.distance(PLACE, t))]
    for g in NEIGHBOURS:
        if g["seen"][0] <= t <= g["seen"][1]: g = dict(g, far=float(np.linalg.norm(g["at"] - o))); "map" in g and g.update(map=SIM, stars=SIM + "_stars"); L.append(g)      # from the edge nobody can tell that it is our own once more
    return L
def _eye(t):
    from draw import camera_matrix
    return camera_matrix(t)[:3, 3]
# ---------------------------------------------------------------- the many: web's own grains (web/look.py). Until 49.5 s by our rules, from 50.2 s exactly by web's, from then to 50.9 s web takes over their light
SHAPE, SHAPE_UNTIL = 5., 50.2                                   # a grain larger than this many pixels is drawn as a small galaxy; until then they keep their true size
FAR = (43.6, 45.0)                                               # the far ones come up behind our own as soon as black space is to be seen
FEW = .07                                                       # share of the grains near us that stands there from the start, at any size; all others are only seen once they are small
def own(t): return 1 - ss(t, 49.5, 50.2)                         # 1 = our rules, 0 = web's
def share(t):
    import look
    return ss(t, *FAR) * (1 - look.mine(t))
def smudge(t): return 3.2 * (1 - ss(t, 49.2, 50.2))              # radius in pixels (of 2560) below which no far galaxy goes: they are smudges, not stars
def shown(t): return float(min(1., .04 * 25 ** ((min(max(t, 48.0), 50.2) - 48.0) / 2.2)))      # its square = share of the far ones that can be seen: few beside our bright galaxy, then steadily more, all from 50.2 s on
