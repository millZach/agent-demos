"""The universe as arrays: the grown web (universe.npz) plus the wafers that are placed by hand for the picture at 31.15 s.
all_wafers() -> dict of arrays. Unit: one diameter of our wafer. Same numbers at every second."""
import numpy as np

from common import film

NPZ = "/root/worlds/cache/cosmos/universe.npz"
L = 783.0
CHIPS = 22                                                              # big chips across our wafer
_az, _el = np.radians(-32.0), np.radians(11.5)                          # as in `silicon` (big.sun): low over the far side, from the left
SUN = np.array([np.sin(_az) * np.cos(_el), np.cos(_az) * np.cos(_el), np.sin(_el)])     # towards the sun

# picture place (x -1..1, y -.5625..), distance from the camera at 31.15 s, size, normal in the camera's own directions (right, up, towards us), roll, what
# look = young blue light, old warm light, share of working chips, galaxy (tex.KINDS), chips across, chip layout, pitch of its gratings
CAST = [
    dict(at=(-.80, -.36), D=3.0, size=1.42, n=(.50, .52, .69), roll=20, young=1.25, old=.8, work=1.0, cell=2, chips=26, die=1, pitch=.9, sheen=1.0, sheen_at=(15, -35)),
    dict(at=(.60, .335), D=8.6, size=2.15, n=(-.55, .62, .56), roll=50, young=.12, old=1.35, work=1.0, cell=14, chips=30, die=2, pitch=1.2, sheen=.6, dull=.24),
    dict(at=(.335, -.335), D=6.6, size=1.75, n=(-.40, .915, .035), roll=0, young=1.0, old=1.3, work=1.0, cell=1, chips=24, die=0, pitch=1.0, sheen=1.0),
    dict(at=(-.505, .285), D=9.6, size=2.1, n=(.30, .72, .62), roll=70, young=1.3, old=.9, work=1.0, cell=4, chips=28, die=3, pitch=.9, sheen=1.0, pair=1),
    dict(at=(-.445, .305), D=9.75, size=1.7, n=(-.62, .30, .72), roll=10, young=.9, old=1.3, work=1.0, cell=5, chips=20, die=1, pitch=1.1, sheen=1.0, pair=1),
    dict(at=(.80, -.20), D=6.9, size=1.65, n=(-.38, .55, .74), roll=33, young=.8, old=.9, work=.8, cell=3, chips=18, die=2, pitch=1.0, sheen=1.0, broken=1),
    dict(at=(-.19, -.45), D=7.4, size=1.25, n=(.10, .80, .59), roll=80, young=.25, old=.10, work=.16, cell=6, chips=24, die=3, pitch=1.1, sheen=.9),
    dict(at=(.17, .42), D=13.5, size=2.6, n=(.62, .45, .64), roll=15, young=1.3, old=.8, work=1.0, cell=9, chips=36, die=0, pitch=1.0, sheen=1.2),
    dict(at=(.93, .13), D=12.0, size=1.9, n=(-.2, .86, .47), roll=60, young=1.0, old=1.0, work=1.0, cell=7, chips=26, die=1, pitch=1.0, sheen=1.0),
]


# dark ones close to the lens, out of focus, cut by the edge of the picture: nothing hangs on them
NEAR = [
    dict(at=(-.42, .590), D=1.9, size=.25, n=(.22, .84, .50), roll=15, chips=30, die=1),
    dict(at=(.985, -.53), D=1.5, size=.27, n=(-.45, .60, .66), roll=40, chips=26, die=2),
    dict(at=(.37, -.605), D=1.35, size=.18, n=(.30, .80, .52), roll=75, chips=34, die=3),
]
# Three wafers of the grown web passed at the edge of the picture at 31.60 and 31.90 s so fast that the blur made white blocks of them (two or three pictures each).
# They are only a knot of their wires now (yes of the lead, 12-30). Shrunk, not taken out: so every other wafer keeps its number and with it all that is thrown by chance
GONE, KNOT = [63172, 3994, 11928], .02
GONE_AT = [(5.727, -3.973, 5.689), (14.959, -9.182, 5.546), (-16.943, -4.766, 3.408)]
SECOND = 5                                                              # throw of the second row


def cam_axes(place, t):
    pos, at, lens, up = film.plane(place, t)
    f = -pos / np.linalg.norm(pos)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    return pos, r, np.cross(r, f), f


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def aspect():
    """height of a big chip / its width, from `silicon` (big.HY / big.HX)"""
    return .9


def all_wafers():
    z = np.load(NPZ)
    n0 = len(z["x"])
    U = {k: z[k] for k in ("x", "size", "n", "tx", "rho")}
    U["size"] = U["size"] * 1.5
    rnd, rho = z["rnd"], z["rho"]
    rng = np.random.default_rng(77)
    # ages: in dense places more old golden ones, elsewhere more young ones
    old = np.clip(.22 + .5 * (rho > 25) + .1 * (rho > 8), 0, .75)
    kind = rnd[:, 0]
    is_old = kind < old * .55
    dead = (rnd[:, 1] < .10) & ~is_old
    cell = np.where(is_old, 12 + (rnd[:, 2] * 3).astype(int), (rnd[:, 2] * 12).astype(int))
    irregular = (~is_old) & (rnd[:, 2] > .93)
    cell = np.where(irregular, 15, cell)
    V = rng.random((n0, 6))
    U["young"] = np.where(is_old, .06, np.where(dead, .15, np.exp(rng.normal(-.35, .75, n0))))
    U["old"] = np.where(is_old, np.exp(rng.normal(-.2, .6, n0)), np.where(dead, .10, np.exp(rng.normal(-.5, .6, n0))))
    U["work"] = np.where(dead, .2, 1.0)
    U["cell"] = cell.astype(float)
    U["chips"] = np.round(np.exp(rng.uniform(np.log(16), np.log(60), n0)) * np.clip(U["size"], .5, 1.6) ** .5)
    U["die"] = np.floor(V[:, 0] * 4)
    U["pitch"] = np.exp(rng.normal(-.25, .45, n0))
    U["sheen"] = np.exp(rng.normal(-.1, .4, n0))
    U["seed"] = np.floor(V[:, 1] * 1000)
    U["broken"] = ((V[:, 2] < .05)).astype(float)
    U["heat"] = V[:, 3]                                                  # small differences of colour
    # our own
    A = aspect()
    own = dict(young=2.1, old=1.25, work=1.0, cell=0, chips=CHIPS, die=4, pitch=.62, sheen=.95, seed=7, broken=0, heat=.5, size=1.0)
    for k, v in own.items():
        U[k][0] = v
    U["x"][0] = (-2 / CHIPS, 1 * A / CHIPS, 0)                          # the chip we came from is the second to the right and the first below the middle
    U["n"][0], U["tx"][0] = (0, 0, 1), (1, 0, 0)
    # by hand
    pos, r, u, f = cam_axes("wafer", 31.15)
    new = {k: [] for k in U}
    def place(i, c):
        x = pos + c["D"] * (f + c["at"][0] * film.HALF * r + c["at"][1] * film.HALF * u)
        w = unit(pos - x)                                                # towards the camera, seen from there
        r_ = unit(np.cross(u, w))
        u_ = np.cross(w, r_)
        n = unit(c["n"][0] * r_ + c["n"][1] * u_ + c["n"][2] * w)
        if "sheen_at" in c:                                              # stands so that it mirrors the sun this many degrees beside us: rainbow, but no glint
            h = unit(SUN + w)
            e1 = unit(np.cross(u, h))
            e2 = np.cross(h, e1)
            g_, p_ = np.radians(c["sheen_at"])
            n = np.cos(g_) * h + np.sin(g_) * (np.cos(p_) * e1 + np.sin(p_) * e2)
        h = np.cross(n, unit(r + .01 * u))
        h = unit(np.cross(h, n))
        a = np.radians(c["roll"])
        tx = np.cos(a) * h + np.sin(a) * np.cross(n, h)
        d = dict(x=x, n=n, tx=tx, rho=9.0, seed=500 + i, heat=.5, broken=0.0)
        for k in U:
            new[k].append(d[k] if k in d and k not in c else c[k] if k not in ("n",) else n)
    for i, c in enumerate(CAST):
        place(i, c)
    # a second row between those and the far ones, thrown by chance but never on top of each other in the picture
    taken = [(c["at"][0], c["at"][1], c["size"] / c["D"] * .78) for c in CAST] + [(0, 0, .16)]
    r2 = np.random.default_rng(SECOND)
    made = 0
    for _ in range(4000):
        if made >= 100:
            break
        D = 9.5 * (75 / 9.5) ** r2.random() ** .75
        size = float(np.clip(np.exp(r2.normal(.50, .32)), .7, 3.0))
        at = np.array([r2.uniform(-1.08, 1.08), r2.uniform(-.62, .62)])
        w = size / D * .78
        if any(np.hypot(at[0] - p[0], at[1] - p[1]) < (w + p[2]) * 1.25 + .012 for p in taken):
            continue
        x = pos + D * (f + at[0] * film.HALF * r + at[1] * film.HALF * u)
        if np.linalg.norm(x) < 4:
            continue
        V_ = unit(pos - x)
        n = unit(unit(SUN + V_) + r2.normal(0, .13, 3)) if r2.random() < .45 else unit(r2.standard_normal(3))
        if n @ V_ < .06:
            n = -n
        n = unit(n + .10 * V_)
        h = unit(np.cross(n, r2.standard_normal(3)))
        o = r2.random() < .24
        d = dict(x=x, n=n, tx=h, rho=9.0, seed=600 + made, heat=r2.random(), broken=float(r2.random() < .06), size=size,
                 young=.05 if o else float(np.exp(r2.normal(.0, .35))), old=float(np.exp(r2.normal(.05 if o else -.15, .3))), work=1.0 if r2.random() > .08 else .2,
                 cell=float(r2.integers(12, 15) if o else r2.choice([1, 2, 3, 4, 4, 5, 7, 7, 9, 10, 10, 0, 0, 15])), chips=float(r2.integers(18, 52)), die=float(r2.integers(4)),
                 pitch=float(np.exp(r2.normal(-.1, .35))), sheen=float(np.exp(r2.normal(.05, .35))))
        for k in U:
            new[k].append(d[k])
        taken.append((at[0], at[1], w))
        made += 1
    for i, c in enumerate(NEAR):
        place(300 + i, dict(young=0.0, old=0.0, work=0.0, cell=6, pitch=1.0, sheen=.14) | c)
    made = len(new["x"])
    C = {k: np.array(v, np.float32).reshape((made,) + U[k].shape[1:]) for k, v in new.items()}
    keep = np.ones(n0, bool)
    for x, s in zip(C["x"], C["size"]):
        keep &= np.linalg.norm(U["x"] - x, axis=1) > 1.3 + 1.2 * (s + U["size"])
    keep[0] = True
    # the camera flies through here until 32.1 s: nothing may stand closer to its way than it needs
    for t in np.arange(30.0, 32.3, .02):
        p = cam_axes("wafer", t)[0]
        keep &= (np.linalg.norm(U["x"] - p, axis=1) > .75 + .9 * U["size"]) | (np.arange(n0) == 0)
    old_id = np.cumsum(keep) - 1
    a, b = z["a"], z["b"]
    m = keep[a] & keep[b]
    nk = int(keep.sum())
    W = {"a": old_id[a[m]], "b": old_id[b[m]], "flow": z["flow"][m], "rw": z["rw"][m]}
    out = {k: np.concatenate([U[k][keep], C[k]]).astype(np.float32) for k in U}
    # Wires. A few main lines: thick, round, from core to core. The rest is far finer and dimmer and ends on the rims.
    W["core"] = np.zeros(len(W["a"]))
    W["rad"] = .0007 * (1 + (W["flow"] / 60) ** .55)
    W["dim"] = np.clip(.30 + .10 * np.log2(np.maximum(W["flow"] / 60, 1)), .30, .8)
    ea, eb, er, ec, ed = [], [], [], [], []
    X, S_ = out["x"], out["size"]

    def tie(i, j, r, dim):
        ea.append(i), eb.append(j), er.append(r), ec.append(1.0), ed.append(dim)
    P = np.arange(nk, nk + made - len(NEAR))                                         # placed ones, together with us
    for i, j in ((0, "us"), (1, "us"), (5, "us"), (2, "us"), (3, 7), (7, 1), (6, 2), (2, 5), (1, 8)):
        tie(nk + i, 0 if j == "us" else nk + j, .0052, 1.0)
    Q = np.concatenate([[0], P])
    D_ = np.linalg.norm(X[Q][:, None] - X[Q][None], axis=2) / (S_[Q][:, None] + S_[Q][None]) ** .5
    inn = list(range(1 + len(CAST)))                                     # cheapest tree from those by hand to the second row
    rest = [q for q in range(len(Q)) if q not in inn]
    for _ in range(len(rest)):
        d = D_[np.ix_(rest, inn)]
        i, j = np.unravel_index(np.argmin(d), d.shape)
        tie(int(Q[rest[i]]), int(Q[inn[j]]), .0030, .8)
        inn.append(rest.pop(i))
    n_e = len(ea)
    W["a"], W["b"] = np.concatenate([W["a"], ea]).astype(int), np.concatenate([W["b"], eb]).astype(int)
    W["flow"] = np.concatenate([W["flow"], np.full(n_e, 300.0)])
    W["rw"] = np.concatenate([W["rw"], np.random.default_rng(3).random((n_e, 4))])
    W["rad"], W["core"], W["dim"] = np.concatenate([np.minimum(W["rad"], .013), er]), np.concatenate([W["core"], ec]), np.concatenate([W["dim"], ed])
    out["pair"] = np.concatenate([np.zeros(nk), [c.get("pair", 0) for c in CAST] + [0] * (made - len(CAST))])
    out["dull"] = np.concatenate([np.zeros(nk), [c.get("dull", 0.0) for c in CAST] + [0] * (made - len(CAST))])
    # a real wafer is never quite flat: the thin ones far away bend a little, so that colour and grey run across them
    bow = np.random.default_rng(12).uniform(.08, .19, len(X)) * np.random.default_rng(13).choice([-1, 1], len(X))
    bow[0] = 0
    bow[nk:nk + len(CAST)] = 0
    bow[len(X) - len(NEAR):] = .10
    out["bow"] = bow.astype(np.float32)
    # a glint in the middle makes a small disc a flat white oval: turn those so far that it lies near one edge
    h = unit(SUN + unit(pos - X))
    n_ = out["n"].astype(float)
    side = np.where(np.sum(n_ * h, 1) < 0, -1.0, 1.0)[:, None]
    c_ = np.clip(np.sum(n_ * h * side, 1), -1, 1)
    e_ = unit(n_ * side - c_[:, None] * h + 1e-6)
    a_ = .15 + .11 * np.random.default_rng(14).random(len(X))
    m = np.arccos(c_) < a_
    m[0] = False
    m[nk:nk + len(CAST)] = False
    n2 = (np.cos(a_)[:, None] * h + np.sin(a_)[:, None] * e_) * side
    out["n"][m] = n2[m]
    out["tx"][m] = unit(out["tx"][m] - np.sum(out["tx"][m] * n2[m], 1)[:, None] * n2[m])
    out["was"] = out["size"].copy()                                      # for the way of the main wires (wires.front): it stays as it was laid
    assert np.allclose(out["x"][GONE], GONE_AT, atol=.01), "the universe is a new one: look for the white blocks at 31.60 and 31.90 s again (GONE)"
    out["size"][GONE] *= KNOT
    out["wires"] = W
    out["lo"], out["box"] = z["lo"], z["box"]
    return out
