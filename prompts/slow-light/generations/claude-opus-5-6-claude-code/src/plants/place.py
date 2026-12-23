"""Where every plant stands on the real land. System Python:  python plants/place.py [map]    writes plants/cache/place.npz (and look/plants/map.jpg); then plants/clear.py makes room for the giants and writes tex/plants.npz, then plants/marks.py
For each kind K the file holds K_at (n,3) metres, K_turn (radians about z), K_lean (n,2) small tilts about x and y, K_size, K_kind (which variant), K_open (sails: 1 open .. 0 shut),
K_frost 0..1, K_tone 0..1 (one random number per plant for its colours). Kinds: knee tall clencher trembler tuner jack scribe bob (the balls that hang from the scribes, placed by their upper end) horn (single horns and clusters) tuft litter."""
import os, sys, pathlib, math, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; os.environ.setdefault("NUMBA_CACHE_DIR", str(ROOT / "plants" / "cache" / "numba")); sys.path[:0] = [str(ROOT / "land"), str(ROOT / "src"), str(ROOT)]
import numpy as np
import shape as S, mesh as L, noise as LN, world, cast, plan
from scipy.spatial import cKDTree
from plants import sail, clencher, horn, extra, beard, litter, scribe
fbm, smooth = LN.fbm2, S.smooth; R = np.random.default_rng(2026); SUNWARD = math.radians(180 - world.SUN_AZ); EYE = np.array(world.EYE)
PATH = np.array([(float(q[0]), float(q[1])) for q in plan.WAY if q[1] > 10.4]); KNEEL = np.array([(3.08, 28.6), (3.17, 31.2)]); POOL = (4.0, 35.0); GRIP = (-5.95, 18.5); HERO = (GRIP[0], GRIP[1])
STAND = plan.STAND                     # where we stop and the clenchers shut round our feet
SOLES = np.array([(x + k * (fx * math.cos(a) + fy * math.sin(a)), y + k * (-fx * math.sin(a) + fy * math.cos(a)), .65 * k) for n, g in cast.GIANTS.items() for x, y, h in [cast.place(n)] for a, k in [(math.radians(h), g["size"])] for fx, fy in ((0, 0), (0, cast.REACH), (0, -cast.REACH), (cast.SIDE, 0), (-cast.SIDE, 0))])
def to_line(x, y, P): return np.min([_seg(x, y, a, b) for a, b in zip(P[:-1], P[1:])], 0)
def _seg(x, y, a, b): d = b - a; t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1); return np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1])
FEET = cast.tracks(); _feet = cKDTree(FEET[:, :2])
def pressed(x, y):
    """How deep a place lies inside a giant's footprint: 1 in the middle of a fresh one, 0 outside. Old half-worn prints count less."""
    d, i = _feet.query(np.stack([x, y], 1), k=3); return np.max(smooth((1.12 - d / FEET[i, 2]) / .30) * np.clip(FEET[i, 4] * 1.5, .25, 1), 1)
WAYS = []
for _n, _g in cast.GIANTS.items():
    _q, _a, _s = cast.along(_g["way"]); _e = _q[-1] + np.arange(0, 0 if _g.get("stand") else 26, .5)[:, None] * [np.sin(_a[-1]), np.cos(_a[-1])]; WAYS.append(np.concatenate([_q, _e]))
WAYS = np.concatenate(WAYS); _ways = cKDTree(WAYS)
def under(x, y, m=.12):
    """True beneath the soles of the giants as they stand at the start."""
    return np.any(np.hypot(x[:, None] - SOLES[:, 0], y[:, None] - SOLES[:, 1]) < SOLES[:, 2] + m, 1)
def dots(x0, x1, y0, y1, step, seed):
    """A loose, uneven grid of candidate places."""
    r = np.random.default_rng(seed); x, y = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)); x, y = x.ravel(), y.ravel(); return x + r.uniform(-.55, .55, x.size) * step, y + r.uniform(-.55, .55, x.size) * step
SPOTS = [(-1.36, 15.55, 1.2), (-5.0, 16.4, 1.0), (-4.4, 17.9, 1.0), (-7.8, 18.0, 1.0), (-7.1, 19.4, 1.0)]          # circles kept bare: x, y, radius. First the hero giant's own tall sail and its four feet (giants builder, 15:52), then the scribes add theirs
def _spots(x, y): return np.any([np.hypot(x - a, y - b) < r for a, b, r in SPOTS], 0) if SPOTS else np.zeros(len(x), bool)
T0 = time.time()
def say(*a): print(f"  [{time.time() - T0:4.0f} s]", *a, flush=True)
def glance(x, y):
    """The cheap part of look(): one height instead of five."""
    h, d = S.height(x, y, True); rub, edge = L.rubble(x, y, d); r = np.hypot(x, y); return dict(ring=smooth((1.5 - edge) / 1.1) * smooth((.62 + fbm(x, y, 40., 3, 227)) / .4), water=np.where(r < 178, (d["river"] < d["riverw"] + 3.2) | (h < S.WATER_RIVER + .10), d["river"] < 9), ledge=d["ledge"])
def look(x, y):
    """Everything the plants ask of a place."""
    h, d = S.height(x, y, True); rub, edge = L.rubble(x, y, d); e = .35; gx, gy = (S.height(x + e, y) - S.height(x - e, y)) / (2 * e), (S.height(x, y + e) - S.height(x, y - e)) / (2 * e); P = np.stack([x, y, h], -1); th = world.seen_sun(P); r = np.hypot(x, y); ring = smooth((1.5 - edge) / 1.1) * smooth((.62 + fbm(x, y, 40., 3, 227)) / .4)
    cold = smooth((9.5 - th + 5 * fbm(x, y, 120., 4, 231) + 2.5 * fbm(x, y, 14., 3, 232)) / 6); water = np.where(r < 178, (d["river"] < d["riverw"] + 3.2) | (h < S.WATER_RIVER + .10), d["river"] < 9); return dict(h=h, slope=np.hypot(gx, gy), ring=ring, rub=rub, edge=edge, sun=th, frost=cold, r=r, az=np.degrees(np.arctan2(x, y)), ledge=d["ledge"], scree=d["scree"], water=water, pool=np.hypot(x - POOL[0], y - POOL[1]), path=np.minimum(to_line(x, y, PATH), to_line(x, y, KNEEL) - .62), worn=S.trail(x, y), sole=under(x, y), spot=_spots(x, y) | (np.abs(y - plan.RUNNER["y"] + .28 * fbm(x, y, 1.6, 2, 977)) < .5 * plan.SCAR_WIDE + .18))          # and nothing grows where the runner will tear the ground
class Ground:
    """The land as it is really drawn: the lead's meshes, not the height function (the two part company at the far cliffs)."""
    def __init__(self):
        self.parts = []
        for w in ("ledge", "near", "far", "walls"):
            f = [q for q in (ROOT / "tex" / f"mesh_{w}_1.npz", ROOT / "tex" / f"mesh_{w}_2.5.npz") if q.exists()][0]; z = np.load(f); c = z["co"].reshape(-1, 3) if w != "walls" else np.concatenate([z[k].reshape(-1, 3) for k in z.files if k.startswith(("co", "lid"))]); good = np.isfinite(c).all(1); c = c[good]; self.parts.append((w, cKDTree(c[:, :2], balanced_tree=False, compact_nodes=False), c[:, 2]))
            if w in ("ledge", "near"): self.hue = getattr(self, "hue", []) + [(self.parts[-1][1], z["col"].reshape(-1, 3)[good])]
        self.pool = None; f = [ROOT / "tex" / q for q in ("walk_pool.npz", "walk_stones.npz")]              # the walk builder's rim, which replaces the land round the pool
        if all(q.exists() for q in f): c = np.concatenate([z[k] for z in map(np.load, f) for k in z.files if k.endswith("/co") and z[k].ndim == 2]); self.pool = cKDTree(c[:, :2], balanced_tree=False, compact_nodes=False), c[:, 2]
        z = np.load(next(q for q in (ROOT / "tex" / "mesh_water_1.npz", ROOT / "tex" / "mesh_water_2.5.npz") if q.exists())); c = np.concatenate([z[k].reshape(-1, 3) for k in z.files if k[:5] == "river" and k != "rivers"]); self.water = [np.concatenate([z[k][:, 0, :2], z[k][::-1, -1, :2]]) for k in z.files if k[:5] == "river" and k != "rivers"], cKDTree(c[:, :2]), c[:, 2]; c = np.concatenate([z[k] for k in z.files if k[:3] in ("she", "ice") and z[k].ndim == 2 and z[k].shape[-1] == 3] or [np.full((1, 3), 1e6)]); self.falls = cKDTree(c[:, :2])
    def drowned(self, x, y, h):
        """Under the river's water, or in the falls and their ice."""
        import shapely
        q = np.stack([x, y], 1); d, j = self.water[1].query(q); near = d < 9; inside = np.zeros(len(x), bool)
        for p in self.water[0]: inside |= shapely.contains_xy(shapely.make_valid(shapely.Polygon(p)), x, y)
        return near & inside & (h < self.water[2][j] + .05) | (self.falls.query(q)[0] < 2.2)
    def rim(self, x, y, reach):
        """Round the pool: height of the clay under each plant, and is there firm, fairly even, dry ground under all of its foot (reach, m)?"""
        t, h = self.pool; reach = np.broadcast_to(reach, len(x)); T = []
        for a in (None, .4, 1.45, 2.5, 3.55, 4.6, 5.65):
            q = np.stack([x, y] if a is None else [x + reach * math.cos(a), y + reach * math.sin(a)], 1); d, j = t.query(q, k=14); by = d < np.maximum(.028, 1.05 * d[:, :1]); T.append(np.where(d[:, 0] < .06, np.where(by, h[j], -1e9).max(1), -1e9))
        T = np.array(T); z = T[0]; return z, (z > plan.WATER + .07) & (T.min(0) > z - .045 - .10 * reach) & (T.max(0) < z + .06 + .25 * reach)
    def __call__(self, x, y):
        """Height of the topmost surface over each place (-1e9: no land there)."""
        q = np.stack([x, y], 1); r = np.hypot(x, y); top = np.full(len(x), -1e9)
        for w, t, h in self.parts:
            d, j = t.query(q, k=8); ok = d[:, 0] < .05 + .009 * r
            if w == "walls": by = d < np.maximum((.15 + .003 * r)[:, None], 1.05 * d[:, :1]); z = np.where(by, h[j], -1e9).max(1); z = np.where((by & (h[j] > z[:, None] - .6)).sum(1) > .7 * by.sum(1), z, 1e9)          # right on an edge: no place to stand
            else:                                          # a small plane through the nearest points
                e = t.data[j] - q[:, None]; k = 1 / (d ** 2 + (.3 * d[:, -1:]) ** 2 + 1e-9); A = np.concatenate([np.ones((*d.shape, 1)), e / d[:, -1:, None]], 2); M = np.einsum("nki,nk,nkj->nij", A, k, A) + np.eye(3) * [0, 1e-3, 1e-3] * k.sum(1)[:, None, None]; z = np.linalg.solve(M, np.einsum("nki,nk,nk->ni", A, k, h[j])[..., None])[:, 0, 0]; z = np.clip(z, h[j].min(1), h[j].max(1))
            top = np.where(ok & (z > top), z, top)
        return top
    def colour(self, x, y):
        """The clay's own colour at each place (within some 90 m)."""
        q = np.stack([x, y], 1); D, C = zip(*[(lambda d, j: (d.mean(1), c[j].mean(1)))(*t.query(q, k=6)) for t, c in self.hue]); return np.take_along_axis(np.stack(C), np.argmin(np.stack(D), 0)[None, :, None], 0)[0]
    def fits(self, x, y, h): t = self(x, y); r = np.hypot(x, y); return np.abs(h - t) < .12 + .004 * r, t
GROUND = DRAWN = None
_o = [float(world.seen_sun(np.array([[0., q, S.FLOOR + 10]]))[0]) for q in (300, 400, 650, 900, 1150)]
def opening(sun): return np.interp(sun, _o[::-1], [0, .34, .5, .72, 1])          # by the hour each place shows us: open to 300 m, half unrolled from 400 to 900, tight scrolls beyond 1,150
OUT = {}
def keep(kind, x, y, h, turn, size, var, op=1.0, frost=0.0, lean=2.5):
    """lean: degrees of scatter, or the two angles themselves (n,2) in degrees."""
    n = len(x); ln = np.asarray(lean, float) if np.ndim(lean) == 2 else R.normal(0, lean, (n, 2)); ok = np.ones(n, bool); wet = ~ok
    if kind == "horn":                                             # a burl half a metre wide: no side of its foot may stand clear of the rock
        z = DRAWN(x, y); low = np.min([DRAWN(x + .22 * size * math.cos(a), y + .22 * size * math.sin(a)) for a in np.arange(0, 6.2, .785)], 0); ok = (z > -1e8) & (np.abs(z - h) < 1.2) & (z - low < .55 * size); h = np.where(ok, np.minimum(z - .03, low + .10 * size), h); print(f"    horn: {int((~ok).sum())} of {n} had no solid rock under the whole foot: left out")
    if kind not in ("bob", "tuft", "horn"):                        # stand on the very triangle that is drawn; what would hang in the air or sit inside a cliff goes
        r = np.hypot(x, y); top = DRAWN(x, y); base = S.height(x, y); ok = (top > -1e8) & (np.abs(top - base) < .12 + .004 * r); wet = ok & GROUND.drowned(x, y, top); ok &= ~wet; h = np.where(ok, top + np.minimum(h - base, -.002) - np.where(r > 60, .012 + .012 * np.asarray(size), 0), h); far = np.flatnonzero(ok & (r > 90)); ok[far] &= S.height(x[far], y[far]) - S.height(x[far], y[far], back=1.0) < .3; q = np.flatnonzero(np.hypot(x - POOL[0], y - POOL[1]) < 7.75)          # not on the crumbling lip of a far cliff
        if GROUND.pool and len(q): z, firm = GROUND.rim(x[q], y[q], dict(clencher=.13, scribe=.10, tall=.12, litter=.10).get(kind, .05) * np.broadcast_to(size, n)[q]); ok[q] = firm; h = h.copy(); h[q] = z - np.where(kind == "litter", .001, .008); print(f"    {kind}: {int((~firm).sum())} of {len(q)} had no firm ground at the pool")
        print(f"    {kind}: {int((~ok).sum())} of {n} stood where the drawn land is another, in water {int(wet.sum())}: left out")
    o = dict(at=np.stack([x, y, h], -1), turn=turn, lean=np.radians(ln), size=size, kind=var, open=np.broadcast_to(op, n), frost=np.broadcast_to(frost, n), tone=R.random(n)); [OUT.__setitem__(f"{kind}_{k}", np.asarray(v)[ok].astype("i2" if k == "kind" else "f4")) for k, v in o.items()]; return ok
def thin(x, y, r):
    """Drop places closer together than r (m), first come first served."""
    cell = {}; ok = np.zeros(len(x), bool); rr = np.broadcast_to(r, len(x)); c = float(np.max(rr))
    for i in range(len(x)):
        a, b = int(x[i] // c), int(y[i] // c); near = [j for u in (-1, 0, 1) for v in (-1, 0, 1) for j in cell.get((a + u, b + v), ())]
        if all((x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2 > (rr[i] * .5 + rr[j] * .5) ** 2 for j in near): ok[i] = True; cell.setdefault((a, b), []).append(i)
    return ok
def free(p, m=0.0): return ~p["water"] & (p["ledge"] < -1.3 - m) & (p["pool"] > 6.5) & (p["path"] > .95 + m) & (p["worn"] < .30) & ~p["sole"] & ~p["spot"]
def cut(p, ok): return {k: v[ok] for k, v in p.items()}

# scribes put by hand where the film shows them: x, y, which one, size, the way it bends (degrees, 0 ahead, 90 right).
CHOSEN = [(-2.8, 29.7, 1, 1.50, 132), (-5.4, 27.6, 3, 1.02, 60), (12.6, 37.9, 0, 1.30, 146), (10.7, 46.7, 5, 1.60, 119), (4.5, 47.8, 2, 1.26, -43), (-17.3, 34.9, 0, 1.44, 260), (-22.0, 31.0, 0, 1.11, 19), (-27.8, 34.2, 4, 1.32, -96), (-6.64, 8.78, 1, 1.48, 33), (9.45, 18.84, 3, 1.28, 260), (-3.66, 38.8, 3, 1.24, 213), (-36.2, 31.8, 3, 1.60, 53)]
def scribes():
    """Canes rooted in the stones of a ring, bent over so that the ball hangs above the bare clay inside. They show us their side. They go first; the others leave their writing alone."""
    r = np.random.default_rng(404); x, y = dots(-75, 75, 9, 105, .8, 404); ok = np.abs(np.degrees(np.arctan2(x, y))) < 50; x, y = x[ok], y[ok]; p = look(x, y); e = .5; edge = lambda a, b: L.rubble(a, b, S.height(a, b, True)[1])[1]; gx, gy = edge(x + e, y) - edge(x - e, y), edge(x, y + e) - edge(x, y - e); inn = np.arctan2(gy, gx); ok = free(p, .5) & (p["slope"] < .22) & (p["edge"] > .55) & (p["edge"] < 1.9) & (np.hypot(gx, gy) > .5); x, y, inn, h, near = x[ok], y[ok], inn[ok] + r.normal(0, .35, ok.sum()), p["h"][ok], np.minimum(p["path"], p["pool"] - 6)[ok]
    var = r.integers(0, 6, len(x)); size = r.uniform(1.10, 1.72, len(x)); side = np.abs(np.sin(inn - np.arctan2(y, x))); az = np.degrees(np.arctan2(x, y)); far = np.hypot(x, y); t = inn - math.pi / 2; w = (side > .55) * np.where(near < 14, 1.0, .5) * ~((az > -1.5) & (az < 14) & (far < 44)) * (_ways.query(np.stack([x, y], 1))[0] > 4.4) * (p["path"][ok] > 2.6) * ~((far < 34) & (az > -21) & (az < -6))
    j = np.repeat(np.arange(len(x)), len(scribe.BOBS)); k = np.tile(np.arange(len(scribe.BOBS)), len(x)); q = (np.array([b["i"] for b in scribe.BOBS])[k] == var[j]) & (w[j] > 0); j, k = j[q], k[q]; T = np.array([b["tip"] for b in scribe.BOBS])[k]; c, s = np.cos(t[j]), np.sin(t[j]); bx, by, bz = x[j] + size[j] * (c * T[:, 0] - s * T[:, 1]), y[j] + size[j] * (s * T[:, 0] + c * T[:, 1]), h[j] + size[j] * T[:, 2]; z = look(bx, by); bad = ~free(z, .35) | (z["edge"] < 1.5) | (z["worn"] > .12) | (np.abs(z["h"] - h[j]) > .13 * size[j] * T[:, 2]) | (_feet.query(np.stack([bx, by], 1))[0] < 1.0); no = np.zeros(len(x), bool); np.logical_or.at(no, j, bad); w = w * ~no; O, B = [], []; print("places for scribes", int((w > 0).sum()))
    for cx, cy, v, k_, way in CHOSEN:
        a = -math.radians(way); g = look(np.array([cx]), np.array([cy])); O.append((cx, cy, g["h"][0], a, k_, v)); SPOTS.append((cx, cy, .22)); said = "free" if free(g)[0] or cy < 7 else "NOT FREE"
        for m, b in enumerate(scribe.BOBS):
            if b["i"] != v: continue
            tx, ty, tz = b["tip"]; hx, hy = cx + k_ * (math.cos(a) * tx - math.sin(a) * ty), cy + k_ * (math.sin(a) * tx + math.cos(a) * ty); g2 = look(np.array([hx]), np.array([hy])); D = g["h"][0] + k_ * tz - g2["h"][0] - .010; B.append((hx, hy, g["h"][0] + k_ * tz, a, D / b["D"], m, len(O) - 1)); SPOTS.append((hx, hy, .50 * k_)); said += f", ball {m} at {hx:.1f} {hy:.1f} x{D / b['D'] / k_:.2f}{'' if free(g2)[0] or cy < 7 else ' NOT FREE'}"
        print("  scribe", (cx, cy), v, said)
    for lo, hi, n in ((50, 105, 17),):
        q = np.where((far >= lo) & (far < hi), w, 0)
        while n > 0 and q.sum() > 0:
            i = r.choice(len(x), p=q / q.sum()); q[i] = 0; gap = 3.6 if r.random() < .3 else 8.0
            if any((x[i] - a[0]) ** 2 + (y[i] - a[1]) ** 2 < gap ** 2 for a in O): continue
            O.append((x[i], y[i], h[i], t[i], size[i], var[i])); n -= 1; SPOTS.append((x[i], y[i], .22))
            for m in np.flatnonzero(j == i): B.append((bx[m], by[m], bz[m], t[i], (bz[m] - z["h"][m] - .010) / scribe.BOBS[k[m]]["D"], k[m], len(O) - 1)); SPOTS.append((bx[m], by[m], .50 * size[i]))
    o, b = np.array(O), np.array(B); p = look(o[:, 0], o[:, 1]); ok = keep("scribe", o[:, 0], o[:, 1], o[:, 2] - .02, o[:, 3], o[:, 4], o[:, 5], 1.0, p["frost"], 0.0); shift = np.zeros(len(o)); shift[ok] = OUT["scribe_at"][:, 2] - (o[ok, 2] - .02); b[:, 2] += shift[b[:, 6].astype(int)]; b = b[ok[b[:, 6].astype(int)]]; keep("bob", b[:, 0], b[:, 1], b[:, 2] - .02, b[:, 3], b[:, 4], b[:, 5], 1.0, 0.0, 0.0); d = np.hypot(o[:, 0], o[:, 1]); print(f"scribes {len(o)}: {int((d < 30).sum())} within 30 m, {int((d < 60).sum())} within 60; screen x of the near ones", sorted(int(960 + 960 * a / b_) for a, b_ in o[d < 48, :2]), "ball sizes", np.round([b[:, 4].min(), b[:, 4].max()], 2))

def sails():
    """Knee-high sails crowd on the stone borders of the rings: every ring is a crown, thick and tall in the groves, thin and young between them, bare clay inside. Those a giant trod on lie flat in its prints."""
    a = dots(-190, 190, 2, 182, .30, 1); b = dots(-560, 560, 150, 820, 1.6, 2); x, y = np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1]]); r = np.hypot(x, y); az = np.degrees(np.arctan2(x, y)); inner = np.arange(len(x)) < len(a[0]); ok = (np.abs(az) < 60) & np.where(inner, r < 176, (r >= 176) & (r < 800)); x, y, inner = x[ok], y[ok], inner[ok]
    patch = fbm(x, y, 19., 3, 901) + .35 * fbm(x, y, 6., 2, 902); thick = smooth((patch + .30) / .42); clump = smooth((fbm(x, y, 2.3, 3, 905) + .16) / .26)                   # groves, and tight bunches inside them
    first = R.random(len(x)) < np.where(inner, np.maximum((.16 + .84 * thick) * (.10 + .90 * clump), .004), 1); x, y, inner, thick, clump = x[first], y[first], inner[first], thick[first], clump[first]; q = glance(x, y); say(f"{len(x)} candidates")      # the cheap questions first, then the ground
    r = np.hypot(x, y); dens = np.where(inner, 1.5 * q["ring"] ** 1.7 + .0025, (.52 * q["ring"] ** 1.3 * (.12 + .88 * thick) * (.3 + .7 * clump) + .022) * np.interp(r, [170, 260, 400, 520, 800], [1.0, .66, .38, .22, .06]))
    first = (R.random(len(x)) < dens) & ~q["water"] & (q["ledge"] < -1.3); x, y, thick, clump = x[first], y[first], thick[first], clump[first]; p = look(x, y); r = p["r"]; dens = np.ones(len(x)); say(f"{len(x)} looked at")
    dens = dens * smooth((.62 - p["slope"]) / .3) * (1 - .75 * smooth((p["scree"] - .25) / .6)) * smooth((p["path"] - .9) / .9) * (.35 + .65 * smooth((p["pool"] - 6.5) / 4)); ok = (R.random(len(x)) < dens) & free(p); x, y, r = x[ok], y[ok], r[ok]; p = cut(p, ok)
    heart = p["ring"] * (.25 + .75 * thick[ok]) * (.35 + .65 * clump[ok]); size = np.clip((.30 + .82 * heart) * (1 + .55 * np.clip(fbm(x, y, 7.5, 2, 906), -.5, .7)) * np.exp(R.normal(0, .24, len(x))), .27, 1.28); o = np.argsort(R.random(len(x)) - .5 * size); g = np.zeros(len(x), bool); g[o] = thin(x[o], y[o], .05 + .20 * size[o]); x, y, r, size = x[g], y[g], r[g], size[g]; p = cut(p, g)
    pr = pressed(x, y); fate = R.random(len(x)); flat = (pr > .22) & (fate < .55); gone = (pr > .22) & ~flat; ok = ~gone; x, y, r, size, flat = x[ok], y[ok], r[ok], size[ok], flat[ok]; p = cut(p, ok); n = len(x)
    w = np.array([14, 9, 9, 8, 8, 7, 8, 7, 7, 6, 4, 5, 6, 8, 6.5, 6.0, 3.0]); w /= w.sum(); var = R.choice(17, n, p=w); w2 = np.array([1, 1, 1, 1, .5, 1, 1, 0, 1, 1, .6, 0, 1, 0, .5, .5, .5]); var = np.where(flat, R.choice(17, n, p=w2 / w2.sum()), var); op = np.clip(opening(p["sun"]) + R.normal(0, .07, n) * (p["sun"] < _o[0]), 0, 1)
    lean = R.normal(0, 3.6, (n, 2)); T = cKDTree(np.stack([x, y], 1)); dd, jj = T.query(np.stack([x, y], 1), k=2); on = (dd[:, 1] < .55) & (R.random(n) < .16); a = np.arctan2(y[jj[:, 1]] - y, x[jj[:, 1]] - x); g = R.uniform(9, 24, n); lean[on] = np.stack([-np.sin(a) * g, np.cos(a) * g], 1)[on]      # some lean on the next one
    lean[flat] = np.stack([R.normal(71, 7, flat.sum()), R.normal(0, 9, flat.sum())], 1); turn = SUNWARD + np.radians(R.normal(0, 9, n) + 8 * fbm(x, y, 9., 2, 903)); turn = np.where(flat, R.uniform(0, 6.283, n), turn); k = keep("knee", x, y, p["h"] - np.where(flat, .03, .012), turn, size, var, op, p["frost"], lean); print("trodden flat", int(flat.sum())); return x[k], y[k], r[k]

def tall():
    """The one the giant is stripping, then groups of uneven height over the floor, more on the steps behind, half open, and tight frosted scrolls beyond. None in front of the pool and the falls."""
    P = [(HERO, 4, 1.0), ((-28.6, 32.1), 1, 1.04), ((-26.4, 31.9), 3, .52), ((-22.9, 34.0), 5, 1.0), ((-6.75, 40.4), 2, .74), ((-40.3, 69.1), 0, .92), ((-44.7, 62.7), 3, .70), ((18.2, 53.0), 6, .94), ((33.5, 53.5), 3, .98), ((36.8, 56.4), 1, .68), ((-65, 69.3), 0, 1.08), ((-15, 101), 0, 1.04), ((37, 87), 1, 1.0), ((40.6, 90), 3, .64), ((64, 90), 0, .88), ((45, 127), 2, 1.08), ((48.6, 130.5), 0, .72), ((42, 132), 1, .95), ((-79, 113), 3, 1.0), ((-36, 152), 2, .96), ((79, 129), 0, 1.04), ((-64, 141), 3, .92), ((-46.7, 132), 1, .66), ((90, 104), 3, .84)]; first = len(P)
    far = [(-58, 246, 2), (92, 262, 1), (-116, 300, 3), (62, 335, 2), (-18, 352, 1), (170, 372, 2), (-196, 398, 1), (118, 430, 3), (-70, 455, 2), (40, 505, 1), (-260, 520, 2), (215, 540, 2), (-140, 610, 3), (100, 660, 1), (-30, 700, 2), (-330, 690, 1), (300, 720, 2), (-90, 820, 2), (180, 850, 3), (-250, 900, 2), (-20, 960, 2), (330, 980, 2), (-170, 1060, 3), (90, 1120, 2), (-60, 1190, 3), (240, 1210, 2), (-300, 1230, 3), (-130, 1300, 3), (350, 1320, 2), (-20, 1380, 2), (150, 1400, 3), (-240, 1480, 3), (60, 1540, 2)]; r = np.random.default_rng(8)
    G = np.array([(qx, qy) for qx, qy, many in far for _ in range(many)], float); C = G[:, None] + r.normal(0, 1, (len(G), 90, 2)) * (np.linspace(6, 16, 90) + np.linspace(.004, .05, 90) * G[:, 1:])[..., None]; s = look(C[..., 0].ravel(), C[..., 1].ravel()); fit = (GROUND.fits(C[..., 0].ravel(), C[..., 1].ravel(), s["h"])[0] & (s["h"] - S.height(C[..., 0].ravel(), C[..., 1].ravel(), back=1.0) < .3) & (s["slope"] < .42) & ~s["water"] & ~((s["az"] > 0) & (s["az"] < 14))).reshape(len(G), 90)
    q = np.stack([C[..., 0].ravel(), C[..., 1].ravel(), s["h"] + 3.0], 1)[fit.ravel()]; eye = np.array([0, 0, 2.8]); m = np.linspace(.30, .985, 60)[None, :, None]; ray = eye + (q[:, None] - eye) * m; g = GROUND(ray[..., 0].ravel(), ray[..., 1].ravel()).reshape(len(q), 60); g = np.where(np.abs(g) > 1e8, -99, g); fit[fit] = (g < ray[..., 2]).all(1); say("far tall sails: groups with a clear view", int(fit.any(1).sum()), "of", len(fit))
    for c, f in zip(C, fit):
        if f.any(): P.append((tuple(c[np.argmax(f)]), int(r.integers(4)), r.uniform(.62, 1.10)))
    x, y = np.array([p[0][0] for p in P]), np.array([p[0][1] for p in P])
    def poor(x, y): p = look(x, y); return ~GROUND.fits(x, y, p["h"])[0] | p["water"] | (p["slope"] > .46) | ((p["az"] > 0) & (p["az"] < 14)) | (_ways.query(np.stack([x, y], 1))[0] < 5.0) | (p["worn"] > .3)
    for j in np.flatnonzero(poor(x[:first], y[:first])):
        if j == 0: continue                                        # the giant holds that one
        a, d = r.uniform(0, 6.283, 240), 9 * np.sqrt(np.linspace(.004, 1, 240)); u, v = x[j] + d * np.cos(a), y[j] + d * np.sin(a); f = np.flatnonzero(~poor(u, v)); print("tall sail moved", P[j][0], "->", (round(float(u[f[0]]), 1), round(float(v[f[0]]), 1)) if len(f) else "NO PLACE FOUND"); x[j], y[j] = (u[f[0]], v[f[0]]) if len(f) else (x[j], y[j])
    p = look(x, y); print("tall sails", len(x))
    turn = SUNWARD + np.radians(R.normal(0, 8, len(x))); turn[0] = SUNWARD + .62; lean = R.normal(0, 1.8, (len(x), 2)); lean[0] = 0; c, s = math.cos(turn[0]), math.sin(turn[0]); fx, fy = (.0, .085); x[0], y[0] = GRIP[0] - (c * fx - s * fy), GRIP[1] - (s * fx + c * fy)                      # the giant bends the leaf towards us; its grip is over GRIP
    keep("tall", x, y, p["h"] - .05, turn, np.array([q[2] for q in P]), np.array([q[1] for q in P]), np.clip(opening(p["sun"]) + np.where((p["sun"] < _o[0]) & (p["sun"] > _o[-1]), R.normal(0, .06, len(x)), 0), 0, 1), p["frost"], lean); return x, y

AROUND = 6.4            # metres round the place where we stop in which every clencher belongs to a group
def watched(x, y):
    """Is a place in the picture, and not too far, while the wave of shutting runs over the ground (13.3 to 15.1 s)?"""
    if str(ROOT / "take") not in sys.path: sys.path.append(str(ROOT / "take"))
    import path
    P = np.stack([x, y, np.full(len(x), plan.FLOOR if hasattr(plan, "FLOOR") else -5.88)], 1); see = np.zeros(len(x), bool)
    for t in np.arange(13.3, 15.2, .2): M = path.matrix(t); q = (P - M[:3, 3]) @ M[:3, :3]; z = np.maximum(-q[:, 2], 1e-3); see |= (q[:, 2] < 0) & (np.abs(q[:, 0] / z) < 1.05) & (np.abs(q[:, 1] / z) < .60) & (np.linalg.norm(P - M[:3, 3], axis=1) < 8.0)
    return see
def groups(sx, sy):
    """Round the place where we stop: loose groups in the lee of stones and leaves, one big one and some of every size, and only a few that stand alone. Returns x, y, variant, size."""
    r = np.random.default_rng(77); Z = np.load(ROOT / "tex" / "stone_places.npz"); k = Z["scale"].max(1); at = Z["co"]; i = np.flatnonzero((np.hypot(at[:, 0] - STAND[0], at[:, 1] - STAND[1]) < AROUND) & (k > .065)); q = np.hypot(sx - STAND[0], sy - STAND[1]) < AROUND; A = np.concatenate([np.c_[at[i, :2], k[i]], np.c_[sx[q], sy[q], np.full(q.sum(), .05)]]); see = watched(A[:, 0], A[:, 1]); w = r.random(len(A)) ** (1 / (1 + 9 * A[:, 2])) + see; A = np.c_[A, see]; G, O = [], []; lee = math.atan2(-.957, -.29)
    for a in A[np.argsort(-w)]:
        d = math.hypot(a[0] - STAND[0], a[1] - STAND[1]); gap = r.uniform(.40, .66) if a[3] else r.uniform(.42, .70) if d < 1.7 else r.uniform(.75, 1.55)
        if any(math.hypot(a[0] - b[0], a[1] - b[1]) < gap for b in G): continue
        G.append(a); n = int(r.choice([2, 3, 4, 5, 6, 8], p=[.14, .22, .24, .19, .13, .08])) + int(a[3]) * int(r.integers(0, 3)); way = lee + r.normal(0, .55); mine = []
        for j in range(n):
            var = int(r.choice(8, p=np.array([15, 13, 13, 11, 14, 13, 12, 9]) / 100)); size = r.uniform(1.0, 1.42) if j == 0 and r.random() < .75 else float(np.clip(math.exp(r.normal(-.42, .36)), .34, 1.05)); reach = RAD[var] * size
            for _ in range(40):
                t = way + r.normal(0, .55 + .05 * j); e = a[2] * .85 + reach * r.uniform(.30, .62) + r.uniform(0, .05 + .07 * j); x, y = a[0] + e * math.cos(t), a[1] + e * math.sin(t)
                if all(math.hypot(x - u, y - v) > .50 * (reach + b) for u, v, b in mine): mine.append((x, y, reach)); O.append((x, y, var, size)); break
    for _ in range(9): a, d = r.uniform(0, 6.283), r.uniform(1.0, 5.5); O.append((STAND[0] + d * math.cos(a), STAND[1] + d * math.sin(a), int(r.choice([4, 7, 2])), r.uniform(.45, .85)))
    O = np.array(O); print("groups round our feet", len(G), "in the picture while they shut", int(sum(a[3] for a in G)), "clenchers there", int(watched(O[:, 0], O[:, 1]).sum())); return O[:, 0], O[:, 1], O[:, 2].astype(int), O[:, 3]
RAD = np.array([.20, .19, .14, .23, .10, .20, .22, .07])            # how far each of the eight reaches when it is open
def crowd(sx, sy, sr):
    """Clenchers press in around the feet of the sails and along the rings, fewer with distance, and all round the place where we stop."""
    n = np.where(sr < 60, R.poisson(1.6, len(sx)), np.where(sr < 150, R.poisson(np.interp(sr, [60, 90, 150], [1.6, 1.1, .3])), 0)); i = np.repeat(np.arange(len(sx)), n); a, d = R.uniform(0, 6.283, len(i)), R.uniform(.12, 1.0, len(i)) ** 1.2 * .95; x, y = sx[i] + d * np.cos(a), sy[i] + d * np.sin(a); c = dots(-85, 85, 4, 96, .27, 5); g = (np.abs(np.degrees(np.arctan2(*c))) < 58) & (R.random(len(c[0])) < .92 * (.22 + .78 * smooth((fbm(c[0], c[1], 9., 3, 911) + .26) / .40)) * (.12 + .88 * smooth((fbm(c[0], c[1], 1.7, 2, 913) + .22) / .26))); c = (c[0][g], c[1][g]); p = look(*c); q = R.random(len(c[0])) < np.minimum(1.5 * smooth((1.75 - p["edge"]) / 1.1) * (p["ring"] > .03) * np.interp(p["r"], [45, 95], [1, .35]), 1) + .004; x, y = np.concatenate([x, c[0][q]]), np.concatenate([y, c[1][q]])
    t = R.uniform(0, 6.283, 90); rr = R.uniform(5.35, 6.7, 90); near = fbm(np.cos(t) * 3, np.sin(t) * 3, 2., 2, 912) > -.02; q = np.hypot(x - STAND[0], y - STAND[1]) > AROUND; x, y = np.concatenate([x[q], POOL[0] + rr[near] * np.cos(t[near])]), np.concatenate([y[q], POOL[1] + rr[near] * np.sin(t[near])]); var = R.choice(8, len(x), p=np.array([15, 14, 12, 14, 12, 13, 12, 8]) / 100); size = np.clip(np.exp(R.normal(.22, .30, len(x))), .6, 2.1); gx, gy, gv, gs = groups(sx, sy); here = np.arange(len(gx) + len(x)) < len(gx); x, y, var, size = np.concatenate([gx, x]), np.concatenate([gy, y]), np.concatenate([gv, var]), np.concatenate([gs, size]); p = look(x, y); feet = np.min([np.hypot(x - STAND[0] - e, y - STAND[1]) for e in (-.24, .24)], 0)
    ok = ~p["water"] & (p["ledge"] < -.8) & np.where(here, feet > .15 + .55 * RAD[var] * size, p["path"] > .55) & ~under(x, y, .02) & (p["slope"] < .7) & (p["pool"] > 5.3) & (R.random(len(x)) > np.where(here, 0, 1.0) * p["worn"]) & (R.random(len(x)) > 1.5 * pressed(x, y)) & ~p["spot"]; x, y, here, var, size = x[ok], y[ok], here[ok], var[ok], size[ok]; p = cut(p, ok)
    rad = RAD[var]; size = np.where(~here & ((p["path"] < 3) | (p["pool"] < 8)), np.minimum(size * .85, 1.35), size); g = thin(x, y, np.where(here, .94, 1.02) * rad * size); x, y, var, size, here = x[g], y[g], var[g], size[g], here[g]; print("clenchers round our feet", int(here.sum())); k = keep("clencher", x, y, p["h"][g] - .006, R.uniform(0, 6.283, len(x)), size, var, np.where(here, R.choice([1.0, .8], len(x), p=[.8, .2]), R.choice([1.0, .8, .55], len(x), p=[.55, .28, .17])), p["frost"][g], 4.0); OUT["clencher_clay"] = GROUND.colour(x[k], y[k]).astype("f4"); return x, y

def add(kind, x, y, turn, size, var, op=1.0, lean=None, sink=.01):
    """A few more of a kind, put by hand."""
    x, y = np.asarray(x, float), np.asarray(y, float); n = len(x); o = dict(at=np.stack([x, y, S.height(x, y) - sink], -1), turn=turn, lean=np.radians(np.zeros((n, 2)) if lean is None else lean), size=size, kind=var, open=np.broadcast_to(op, n), frost=np.zeros(n), tone=R.random(n)); o |= dict(clay=GROUND.colour(x, y)) if f"{kind}_clay" in OUT else {}; [OUT.__setitem__(f"{kind}_{k}", np.concatenate([OUT[f"{kind}_{k}"], np.asarray(v).astype(OUT[f"{kind}_{k}"].dtype)])) for k, v in o.items()]
NOOK = (3.34, 4.29)          # on our own ledge, right of our shadow: the only thing that lives up here
def nook():
    """Three rust fists of uneven size and one sail turned round by the wind, rooted where two cracks meet."""
    x, y = NOOK; add("clencher", [x + .03, x + .29, x - .22], [y - .03, y + .11, y + .17], [.4, 2.1, 4.4], [1.16, 1.04, .80], [1, 5, 2], [1.0, .55, 1.0], [[3, -4], [-2, 5], [0, -3]])
    add("knee", [x + .10], [y + .33], [SUNWARD + .72], [.50], [16], 1.0, [[-6, 7]]); add("litter", [x - .34, x + .20, x + .46, x - .05], [y - .06, y - .22, y + .30, y + .24], [.9, 2.6, 4.2, 5.5], [.62, .5, .7, .55], [5, 2, 11, 6], sink=.0)
    print("cluster on our ledge at", NOOK, "ground", np.round(OUT["clencher_at"][-3:, 2], 3), np.round(OUT["knee_at"][-1:, 2], 3))

def rare(sx, sy):
    """Tremblers over bare clay inside the rings, tuners beside the tracks, jacks where there are stones to lift. Most of them close to the way down."""
    x, y = dots(-120, 120, 6, 130, 1.0, 21); p = look(x, y); ok = free(p, .5) & (p["slope"] < .16) & (np.abs(p["az"]) < 60) & (p["worn"] < .05) & (np.hypot(x - HERO[0], y - HERO[1]) > 1.6) & (_feet.query(np.stack([x, y], 1))[0] > 1.1) & (cKDTree(OUT["bob_at"][:, :2]).query(np.stack([x, y], 1))[0] > 3.2); x, y = x[ok], y[ok]; p = {k: v[ok] for k, v in p.items()}; clear, _ = cKDTree(np.stack([sx, sy], 1)).query(np.stack([x, y], 1)); close = np.minimum(p["path"], p["pool"] - 6); used = []
    def pick(score, n_near, n_far, gap):
        out = []
        for lim, n in ((24, n_near), (95, n_far)):
            w = np.where((close < lim) & ((close >= 24) if lim > 24 else True), score, 0); 
            for _ in range(n * 12):
                if n <= 0 or w.sum() <= 0: break
                j = R.choice(len(x), p=w / w.sum()); w[j] = 0
                if all((x[j] - a) ** 2 + (y[j] - b) ** 2 > (gap if (a, b) in [(x[i], y[i]) for i in out] else 1.6) ** 2 for a, b in used): out.append(j); used.append((x[j], y[j])); n -= 1
        return np.array(out)
    for kind, n, score, a, b, gap, sz in (("trembler", 3, smooth((p["edge"] - 1.9) / 1.2) * (clear > 1.0) * np.exp(-close / 16), 13, 16, 3.2, (.85, 1.25)), ("tuner", 5, np.exp(-((p["path"] - 2.3) / 1.0) ** 2) * (clear > .55) + .25 * (S.trail(x + 1.4, y) + S.trail(x - 1.4, y) + S.trail(x, y + 1.4) > .5) * (clear > .55) + .002 * (clear > .8), 9, 10, 3.0, (.8, 1.15)), ("jack", 4, p["ring"] * (clear > .55) * np.exp(-close / 18), 12, 18, 2.6, (.75, 1.3))): i = pick(score, a, b, gap); keep(kind, x[i], y[i], p["h"][i] - .004, R.uniform(0, 6.283, len(i)) if kind != "tuner" else math.atan2(-.29, .957) + R.normal(0, .30, len(i)), R.uniform(*sz, len(i)), (np.arange(len(i)) * 2 + R.integers(0, 2, len(i))) % n, 1.0, p["frost"][i], 2.0); print(kind, len(i))

def edges():
    """Top edges of the rock walls, read from the lead's mesh: a list of (points (n,3), is it our own ledge)."""
    f = [q for q in (ROOT / "tex" / "mesh_walls_1.npz", ROOT / "tex" / "mesh_walls_2.5.npz") if q.exists()][-1]; z = np.load(f); out = []
    for j in range(int(z["n"])):
        c = z[f"co{j}"]; dz = np.diff(c[..., 2], axis=0); up = np.median(dz, 1); face = np.flatnonzero(up > .35 * np.median(up[:max(3, len(up) // 2)]))
        if not len(face) or c[-1, :, 1].min() > 600: continue              # nothing grows on the walls so far out that we could see
        e = c[face[-1] + 1]; mine = c[..., 2].max() < 1.5 and np.hypot(e[:, 0], e[:, 1]).min() < 60; out.append((e, mine, c[:, :, 2].max() - c[:, :, 2].min()))
    print(f"{f.name}: {len(out)} walls, ours {sum(o[1] for o in out)}"); return out

def horns(E):
    """Singles are kinds 0..5, 6 is the broken one, 10..12 are the ready clusters. Mouths face the mountains (+Y), give or take."""
    H = [(8.8, 10.7, 10, .95, .55)]; mine = [e for e, m, _ in E if m]; r = np.random.default_rng(61)
    spur = S.LIP[(S.LIP[:, 1] > 17) & (S.LIP[:, 0] > 14) & (S.LIP[:, 0] < 33) & (S.LIP[:, 1] < 46)]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(spur, axis=0).T))]); q = 1.0
    while q < s[-1]:
        c = np.array([np.interp(q, s, spur[:, k]) for k in (0, 1)]); c2 = np.array([np.interp(q + .5, s, spur[:, k]) for k in (0, 1)]); t = (c2 - c) / np.linalg.norm(c2 - c); inn = np.array([t[1], -t[0]]); at = c + inn * r.uniform(.55, 1.5); w = at + inn * np.arange(0, 3, .25)[:, None]; g = GROUND(*w.T); j = np.flatnonzero(np.minimum(g, np.minimum(GROUND(*(w - inn * .35).T), GROUND(*(w + inn * .35).T))) > -.22); at, k = (w[j[0]] if len(j) else at + inn * 3), r.choice([10, 11, 12, 0, 1, 2, 3, 5, 6], p=[.16, .20, .08, .10, .12, .12, .10, .08, .04]); H.append((*at, int(k), r.uniform(.78, 1.05), r.normal(0, .30))); q += r.choice([1.5, 3.0, 6.0], p=[.38, .40, .22]) * r.uniform(.8, 1.3)
    ledge = [h for h in H]; n0 = len(H)
    for e, m, tall_ in E:                                  # the first cliffs, left and right
        d = np.hypot(e[:, 0], e[:, 1])
        if m or tall_ < 5: continue
        ok = (d > 85) & (d < 235); az = np.degrees(np.arctan2(e[:, 0], e[:, 1])); ok &= np.abs(az) < 55
        if ok.sum() < 5: continue
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(e[:, :2], axis=0).T))]); stops = []; q = r.exponential(12)
        while q < s[-1]: stops += list(q + np.cumsum(r.uniform(1.3, 3.2, r.choice([1, 2, 3, 4], p=[.30, .30, .25, .15])))); q += 7 + r.exponential(26)          # families with long gaps between them
        J = np.array([int(np.clip(np.searchsorted(s, q), 1, len(e) - 2)) for q in stops], int); J = J[ok[J] & ~((az[J] > -2) & (az[J] < 15))]
        if not len(J): continue
        t = e[J + 1, :2] - e[J - 1, :2]; nn = np.stack([t[:, 1], -t[:, 0]], 1) / (np.linalg.norm(t, axis=1, keepdims=True) + 1e-9); near_, away = (S.height(e[J, 0] + g * nn[:, 0] * 1.5, e[J, 1] + g * nn[:, 1] * 1.5) for g in (1, -1)); nn = np.where((near_ > away)[:, None], nn, -nn); front = np.min([S.height(e[J, 0] - g * nn[:, 0], e[J, 1] - g * nn[:, 1]) for g in (2.5, 5.0)], 0)
        for i in np.flatnonzero(front <= e[J, 2] - 3.0):         # not where fallen rock buries the edge
            w = e[J[i], :2] + nn[i] * (r.uniform(.3, 1.8) + np.arange(0, 4, .4)[:, None]); g = GROUND(*w.T); j = np.flatnonzero(np.abs(g - e[J[i], 2]) < .9); k, sz, tn = int(r.choice([10, 11, 12, 0, 1, 2, 3, 6])), r.uniform(.62, 1.15), r.normal(0, .40)
            if len(j): H.append((*w[j[0]], k, sz, tn, float(g[j[0]]) - .10 * sz))
    x, y = np.array([h[0] for h in H]), np.array([h[1] for h in H]); z = np.array([h[5] if len(h) > 5 else GROUND(np.array([h[0]]), np.array([h[1]]))[0] for h in H]); p = look(x, y); keep("horn", x, y, z - .03, np.array([h[4] for h in H]), np.array([h[3] for h in H]), np.array([h[2] for h in H]), 1.0, p["frost"], 1.5); print("horns: ledge and spur", n0, "far cliffs", len(H) - n0); return x, y, z

def beards(E):
    """Tufts grip the rock one by one, just under the lip where it stands out furthest or on small shelves below: thick round the gap where we climb down, in patches elsewhere. Read from the lead's wall mesh."""
    f = [q for q in (ROOT / "tex" / "mesh_walls_1.npz", ROOT / "tex" / "mesh_walls_2.5.npz") if q.exists()][-1]; z = np.load(f); r = np.random.default_rng(77); O = []
    for j in range(int(z["n"])):
        c = z[f"co{j}"]
        if c[..., 2].max() > 1.5 or np.hypot(c[..., 0], c[..., 1]).min() > 60: continue
        top = c[-1]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(top[:, :2], axis=0).T))]); g = np.arange(0, s[-1], .02); sm = np.stack([np.convolve(np.pad(np.interp(g, s, top[:, k]), 30, mode="edge"), np.ones(61) / 61, "valid") for k in (0, 1)], 1); t = np.gradient(sm, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = np.stack([-t[:, 1], t[:, 0]], 1); mid = sm[len(sm) // 2]; n = n if S.ledge(np.array([mid[0] + n[len(n) // 2, 0]]), np.array([mid[1] + n[len(n) // 2, 1]]))[0] < S.ledge(np.array([mid[0]]), np.array([mid[1]]))[0] else -n
        x, y = sm.T; patch = smooth((fbm(x, y, 5.0, 2, 951) + .08) / .22); hole = smooth((fbm(x, y, .8, 2, 952) + .22) / .2); per = np.where((x > -6.5) & (x < 9) & (y < 12), 5.5, 0) * (.35 + .65 * patch) + np.where((x > -2.2) & (x < 3.8) & (y < 11), 5.0, 0) + np.where(x > 12, 3.4, .9) * patch; q = np.flatnonzero(r.random(len(g)) < per * hole * .02)
        for i in q:
            k = int(np.clip(np.searchsorted(s, g[i]), 1, len(s) - 2)); col = c[:, k]; low = r.random() < .25; w = np.flatnonzero((col[:, 2] < -.05) & (col[:, 2] > (-1.9 if low else -.62)))
            if len(w) < 2: continue
            o = col[w, :2] @ n[i]; m = w[np.argmax(o + (r.random(len(w)) * .12 if low else .10 * col[w, 2]))]; O.append((*(col[m] + [*(n[i] * .012), 0]), math.atan2(n[i, 1], n[i, 0]) - math.pi / 2, r.uniform(.72, 1.22) * (.62 if low else 1), int(r.integers(12)), x[i]))
    o = np.array(O); keep("tuft", o[:, 0], o[:, 1], o[:, 2], o[:, 3] + r.normal(0, .15, len(o)), o[:, 4], o[:, 5], 1.0, 0.0, 0.0); print("beard tufts", len(o), "between x -6 and 3:", int(((o[:, 6] > -6) & (o[:, 6] < 3)).sum()))

def dry(sx, sy, sr, tx, ty, hx, hy):
    """Dry leaves, stalks and husks under the plants, logs under the tall sails, shards under the horns, a very little on our ledge."""
    m = sr < 75; i = np.flatnonzero(m & (R.random(len(sx)) < np.interp(sr, [0, 25, 75], [.55, .50, .16]))); a, d = R.uniform(0, 6.283, len(i)), R.uniform(.15, 1.5, len(i)); x, y, v = [sx[i] + d * np.cos(a)], [sy[i] + d * np.sin(a)], [R.choice([0, 1, 2, 3, 5, 6, 7, 10, 11, 12], len(i))]
    for a, b in zip(tx[:15], ty[:15]): n = 9 if a == HERO[0] else 5; t, d = R.uniform(0, 6.283, n), R.uniform(.7, 4.2, n); x.append(a + d * np.cos(t)); y.append(b + d * np.sin(t)); v.append(R.choice([4, 4, 8, 9, 10, 12], n))
    for a, b in zip(hx[:12], hy[:12]): n = int(R.integers(1, 4)); t, d = R.uniform(0, 6.283, n), R.uniform(.5, 1.7, n); x.append(a + d * np.cos(t)); y.append(b + d * np.sin(t)); v.append(R.choice([13, 14, 15], n))
    g = FEET[(FEET[:, 4] > .22) & (np.hypot(FEET[:, 0], FEET[:, 1]) < 80)]; n = R.poisson(2.2, len(g)); i = np.repeat(np.arange(len(g)), n); t, d = R.uniform(0, 6.283, len(i)), g[i, 2] * R.uniform(0, 1.15, len(i)); x.append(g[i, 0] + d * np.cos(t)); y.append(g[i, 1] + d * np.sin(t)); v.append(R.choice([0, 1, 2, 3, 5, 6, 7, 10, 12], len(i)))      # what the giants trod on
    lx, ly = R.uniform(-9, 9, 60), R.uniform(2.2, 11, 60); k = (S.ledge(lx, ly) > .3) & (np.hypot(lx, ly) > 2.4); x.append(lx[k][:11]); y.append(ly[k][:11]); v.append(R.choice([0, 2, 5, 6, 10, 11, 15], len(lx[k][:11]))); x, y, v = np.concatenate(x), np.concatenate(y), np.concatenate(v); p = look(x, y); ok = ~p["water"] & (p["pool"] > 5.4) & (p["slope"] < .7) & ~p["spot"] & (np.abs(p["ledge"]) > .25) & ((p["path"] > 1.0) | (R.random(len(x)) < .2)); keep("litter", x[ok], y[ok], p["h"][ok], R.uniform(0, 6.283, ok.sum()), R.uniform(.75, 1.2, ok.sum()), v[ok], 1.0, p["frost"][ok], 5.0); print("litter", int(ok.sum()))

def draw():
    """The plan from above: ground by stoniness, plants as dots."""
    import cv2
    s = 6; x, y = np.meshgrid(np.arange(-100, 100, 1 / s), np.arange(190, -8, -1 / s)); h, d = S.height(x, y, True); rub, _ = L.rubble(x, y, d); im = np.stack([.62 - .25 * rub] * 3, -1); im[d["river"] < d["riverw"] + 3] = (.55, .4, .25); im[np.hypot(x - 4, y - 35) < 4.7] = (.4, .25, .1); im[d["ledge"] > 0] = .75; gy, gx = np.gradient(h, 1 / s); im *= np.clip(1 - .3 * np.hypot(gx, gy), .3, 1)[..., None]; im = (im * 255).astype("u1").copy()
    for k, c, r in (("clencher", (30, 70, 160), 1), ("knee", (20, 10, 15), 1), ("litter", (120, 170, 200), 1), ("tuft", (230, 230, 230), 2), ("jack", (255, 120, 0), 4), ("tuner", (0, 200, 255), 4), ("trembler", (200, 0, 200), 4), ("scribe", (0, 220, 0), 4), ("bob", (120, 255, 120), 2), ("horn", (240, 250, 255), 4), ("tall", (0, 0, 220), 6)): [cv2.circle(im, (int((a + 100) * s), int((190 - b) * s)), r, c, -1) for a, b, _ in OUT[k + "_at"] if -100 < a < 100 and -8 < b < 190]
    cv2.imwrite(str(ROOT / "look" / "plants" / "map.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 88])

if __name__ == "__main__":
    t = time.time(); E = edges(); GROUND = Ground(); from plants.drawn import Drawn; DRAWN = Drawn(); say("land read"); scribes(); say("scribes"); sx, sy, sr = sails(); print(f"knee sails {len(sx)}: within 30 m {int((sr < 30).sum())}, 30 to 100 {int(((sr >= 30) & (sr < 100)).sum())}, 100 to 176 {int(((sr >= 100) & (sr < 176)).sum())}, beyond {int((sr >= 176).sum())}   {time.time() - t:.0f} s", flush=True)
    tx, ty = tall(); say("tall"); cx, cy = crowd(sx, sy, sr); print("clenchers", len(cx), f"{time.time() - t:.0f} s", flush=True); rare(np.concatenate([sx, tx]), np.concatenate([sy, ty])); hx, hy, _ = horns(E); say("horns"); beards(E); say("beards"); dry(sx, sy, sr, tx, ty, hx, hy); f = ROOT / "plants" / "cache" / "place.npz"; nook(); np.savez_compressed(f, **OUT); print(f"{f.name} {f.stat().st_size / 2**20:.1f} MB, {time.time() - t:.0f} s")
    if "map" in sys.argv: draw()
