"""finer.py: a person of the crowd is built as fine as the picture can show, and no finer. For moving pictures (q=move, up to 1280 wide).
One picture point is d millimetres wide at d metres (28 mm lens, 1280 points). Between the full body (62000 points, 6 mm apart, 140000 points of hair) and the small one (2500 points)
there was one single step from 8.5 to 26 m: 22000 points, two thirds of them in the face, and 26000 of hair.
    level(A, d) -> name of the level (0 = full, 2 = small, a number between 0 and 1 = made here); A gets i<level>, q<level>, m<level>, h<level>P, r, col, W as person.load has them for 1 and 2
Points are only picked, never moved, so every level works for every stored picture. Since 12-30 06:35 the cloth keeps its edges and folds (_coarse, _folded): before, dark teeth stood along every hem and dark marks where an arm is raised, in the live middle body too.
What was picked is kept in cache/people/light, by the number of the file with the movement: a body made again gets new levels by itself."""
import os

import numpy as np

DIR = "/root/worlds/cache/people/light"
FULL, SMALL = 4.5, 26.0                                          # metres
#        from m, cloth, hands/shoes/hats, face (cells in metres), strands: 0 = from the full hair, 1 = from the middle one, every which strand, how much thicker, most points per strand
BANDS = [(4.5, 0, 0, 0, 0, 2, 1.50, 13), (6.0, .0095, .0080, .0032, 0, 2, 1.60, 11), (7.2, .0115, .0095, .0038, 0, 2, 1.60, 10), (8.5, .0160, .0100, .0042, 1, 1, 1.00, 9), (10.5, .0215, .0125, .0055, 1, 1, 1.00, 8),
         (13.0, .0260, .0150, .0070, 1, 2, 1.70, 7), (17.0, .0320, .0200, .0095, 1, 2, 1.70, 6), (21.5, .0400, .0250, .0125, 1, 3, 2.30, 6)]      # 0: the full body, None would be the middle body as it is stored
V = 8                                                            # another number when the table above changes


ON = [False]                                                     # people/moving.py sets it: True while a picture of the film is built (run.py); stills of shot.py keep the old steps


TS = np.arange(-3, 8.26, .25)                                    # both ends of the film: 37.5 .. 40.5 s and 0 .. 8.25 s, so nobody changes their level on the way
_cam = []


def nearest(T, tall=2.0):
    """how near the camera of the square comes to somebody WHILE THEY ARE IN THE PICTURE. T: their place at every second of TS, (n, 3), or one place.
    The camera stands 4 m high and looks slightly up: whoever is nearer than 9.5 m is below the lower edge. In the picture = head to foot, half a metre to each side, and 8 % more picture all round (film/run.py wide draws 5 % more)."""
    from common import film
    if not _cam:
        for t in TS:
            o, a = (np.array(x, float) for x in film.cam("city", t % film.END)[:2])
            f = a - o; f /= np.linalg.norm(f)
            r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r)
            _cam.append((o, f, r, np.cross(r, f)))
    T = np.broadcast_to(np.asarray(T, float)[..., :3], (len(TS), 3))
    best = 99.0
    for (o, f, r, u), p in zip(_cam, T):
        v = p - o
        w = v @ f
        if w < 1 or abs(v @ r) > w * film.HALF * 1.08 + .5 or (v @ u + tall * u[2]) < -w * film.HALF * 9 / 16 * 1.08 or v @ u > w * film.HALF * 9 / 16 * 1.08:
            continue
        best = min(best, float(np.linalg.norm(v)))
    return min(best, 14.0) if best == 99.0 and min(np.linalg.norm(p - c[0]) for c, p in zip(_cam, T)) < 14 else best          # never in the picture but close to it: shadow and reflection only


def wide():
    """how wide the pictures of this run become (film/run.py says it), compared with 1280: 2 for 2560, never less than 1"""
    from common import move
    return max(1.0, move.WIDE[0] / 1280)


def band(d, k=None):
    """twice as many picture points need the level of half the distance"""
    d = d / (k or wide())
    return -1 if d < FULL else len(BANDS) if d >= SMALL else sum(d >= b[0] for b in BANDS) - 1


def _normals(X, Q):
    """direction of every point (mean of its faces) and how sharp the sharpest fold at it is: the smallest cosine between that direction and one of its faces"""
    f = np.cross(X[Q[:, 2]] - X[Q[:, 0]], X[Q[:, 3]] - X[Q[:, 1]])
    t = Q[:, 2] == Q[:, 3]
    f[t] = np.cross(X[Q[t, 1]] - X[Q[t, 0]], X[Q[t, 2]] - X[Q[t, 0]])
    n = np.stack([np.bincount(Q.ravel(), np.repeat(f[:, i], 4), len(X)) for i in range(3)], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    f /= np.maximum(np.linalg.norm(f, axis=1), 1e-12)[:, None]
    c = np.ones(len(X))
    for a in range(4):
        np.minimum.at(c, Q[:, a], (n[Q[:, a]] * f).sum(1))
    return n, c


SAID = []
CLOTH = (2, 3, 4, 9)                                             # person.TOP, UNDER, BOTTOM and what lies on the jackets (9)


def _coarse(V_, Q, pid, mat, cell, half=None):
    """person.coarse: one point per small cube.  But a hem is cloth turned in: outside and inside lie a few mm apart in one cube, the picked point was now the one, now the other and rarely on the edge: dark teeth along
    every hem, and spots.  Here the cloth of one cube has up to three points: outside, inside (turned the other way) and the edge itself (points where faces meet at more than 45 degrees from the mean), so the edge stays a line.
    half: 0..3 for every point, how often its cube is halved"""
    if half is not None:
        cell = cell / 2.0 ** half
    k = np.floor(V_ / cell[:, None]).astype(np.int64) + 512
    key = (((k[:, 0] * 2048 + k[:, 1]) * 2048 + k[:, 2]) * 512 + pid * 32 + mat) * 16 + (0 if half is None else half.astype(np.int64) * 4)
    n, c = _normals(V_, Q)
    cloth = np.isin(pid, CLOTH)
    edge = cloth & (c < .7)
    u, first, inv = np.unique(key, return_index=True, return_inverse=True)
    lead = np.full(len(u), -1)                                   # the direction of the cube: of its first point that is no edge
    o = np.flatnonzero(~edge)[::-1]
    lead[inv[o]] = o
    lead = np.where(lead < 0, first, lead)
    back = cloth & ~edge & ((n * n[lead[inv]]).sum(1) < 0)
    key = key + edge * 1 + back * 2
    u, inv = np.unique(key, return_inverse=True)
    m = np.bincount(inv)
    C = np.stack([np.bincount(inv, V_[:, i]) for i in range(3)], 1) / m[:, None]
    d = ((V_ - C[inv]) ** 2).sum(1)
    o = np.lexsort((d, inv))
    pick = o[np.concatenate([[0], np.flatnonzero(np.diff(inv[o])) + 1])]
    q = inv[Q]
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    w = np.concatenate([np.arange(len(Q))] * 2)
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    f, w = f[ok], w[ok]
    _, i = np.unique(np.sort(f, 1), axis=0, return_index=True)
    return pick.astype("i4"), np.concatenate([f[i], f[i][:, 2:]], 1).astype("i4"), w[i], inv


def _folded(A, Q, pid, cell, i, q, inv, poses=6):
    """points of the cloth whose simple faces look the wrong way in one of the stored poses: a fold at a raised arm is thinner than the cube, its inside comes through as a dark mark"""
    bad = np.zeros(len(i), bool)
    if "X" not in A:
        return bad[inv]
    X = A["X"]
    mine = np.isin(pid[i[q[:, 0]]], CLOTH)
    t = q[mine][:, :3]
    for k in np.unique(np.linspace(0, len(X) - 1, poses).round().astype(int)):
        P = np.asarray(X[k], "f4") * float(A["sc"])
        n, _ = _normals(P, Q)
        C, N = P[i], n[i]
        f = np.cross(C[t[:, 1]] - C[t[:, 0]], C[t[:, 2]] - C[t[:, 0]])
        a = np.linalg.norm(f, axis=1)
        w = (f[:, None] * N[t]).sum(2) / np.maximum(a, 1e-12)[:, None]
        wrong = (w.mean(1) < -.1) & (a > (.35 * cell[i[t[:, 0]]]) ** 2)
        bad[t[wrong].ravel()] = True
    return bad[inv]


def _pick(A, b):
    from people import person
    try:
        from crowd2 import join
        fix = join.FIX
    except Exception:
        fix = person.ON
    _, wide, fine, face, *_h = BANDS[b]
    pid, Q, M, rest = A["pid"].astype("i4"), A["q"], A["mat"], A["rest"].astype(float)
    nm = [str(x) for x in A["names"]]
    vm = np.zeros(len(rest), "i4")
    for a in range(4):
        vm[Q[:, a]] = M
    cell = np.where(np.isin(pid, (person.SKIN, person.HAIR, person.ON, fix)), fine, wide)
    if BANDS[b][0] < 13:
        cell = np.where(pid == person.ON, cell * .5, cell)         # hats: stripes are colours of the points, and few points in all
    cell = np.where(pid == person.THING, fine * (.3 if BANDS[b][0] < 10 else .6), cell)          # bags, cases: buckles and seams are colours of the points, and few points in all
    head = [k for k, x in enumerate(nm) if x in ("heads_skin", "heads_eye")]
    if head:
        cell = np.where(np.isin(vm, head), face, cell)
    lash = [k for k, x in enumerate(nm) if x == "heads_lash"]
    keep = np.ones(len(Q), bool)
    if lash and BANDS[b][0] >= 8.5:                               # as in the middle body: from here on they would melt into one black hole
        keep = ~np.isin(M, lash)
    elif lash:
        cell = np.where(np.isin(vm, lash), .0004, cell)
    half = np.zeros(len(rest), "i4")
    most = {0: 3, 1: 3, 2: 3, 3: 3, 4: 2, 5: 1}.get(b, 0)           # far away a fold is smaller than a picture point
    for turn in range(most + 1):
        i, q, m, inv = _coarse(rest, Q[keep], pid, vm, cell, half)
        if turn == most:
            break
        bad = _folded(A, Q[keep], pid, cell / 2.0 ** half, i, q, inv)
        SAID.append((turn, int(bad.sum()), len(i)))
        if not bad.any():
            break
        half[bad] += 1
    return i, q, M[keep][m].astype("i2")


def _stored(A, b):
    f = f"{DIR}/{str(A['xf'])[:-4]}_{len(A['q'])}_{V}{b}.npz" if "xf" in A else None
    try:
        with np.load(f) as z:
            i, q, m = z["i"], z["q"], z["m"]
    except (OSError, ValueError, EOFError, TypeError, KeyError):
        i, q, m = _pick(A, b)
        if f:
            os.makedirs(DIR, exist_ok=True)
            t = f"{f[:-4]}.{os.getpid()}.npz"
            np.savez(t, i=i, q=q, m=m)
            os.replace(t, f)
    return i, q, m


def level(A, d, k=None):
    b = band(d, k)
    if b < 0:
        return 0
    if b == len(BANDS):
        return 2
    if BANDS[b][0] >= 8.5 and A.get("new") is None:               # people of the first cast: their middle body is coarse already and has no hair of its own
        return 1
    lod = (b + 1) / 100
    if f"i{lod}" in A:
        return lod
    if BANDS[b][1] == 0:
        if "h0P" not in A:
            return 0
        i, q, m = np.arange(len(A["rest"]), dtype="i4"), A["q"], A["mat"]
    elif BANDS[b][1] is None:
        i, q, m = A["i1"], A["q1"], A["m1"]
    else:
        i, q, m = _stored(A, b)
    if len(i) > .8 * len(A["rest"]):                              # nothing gained
        i, q, m = np.arange(len(A["rest"]), dtype="i4"), A["q"], A["mat"]
    A[f"i{lod}"], A[f"q{lod}"], A[f"m{lod}"] = i, q, m
    src, every, fat, most = BANDS[b][4:]
    s = f"h{src}" if f"h{src}P" in A else "h0"
    if s + "P" in A:
        P, r, c, W = (A[s + x] for x in ("P", "r", "col", "W"))
        n, m_ = P.shape[:2]
        w = np.sort(np.random.default_rng(n).permutation(n)[:max(1, n // every)])
        j = np.unique(np.linspace(0, m_ - 1, min(m_, most)).round().astype(int))
        A[f"h{lod}P"], A[f"h{lod}W"] = P[w][:, j], W[w][:, j]
        A[f"h{lod}r"] = (r[w][:, j] if r.ndim == 2 else r[w]) * fat
        A[f"h{lod}col"] = c[w][:, j] if c.ndim == 3 else c[w]
    return lod


NEED = {"X", "Mh", "sc", "lo", "loop", "fps", "take0", "frames", "id", "v", "new", "xf", "way", "H", "lap"}


def trim(A):
    """after the build: only what the movement needs (skin and hair of all levels, colours, faces lie in the scene by now)"""
    for k in [k for k in A if k not in NEED and not k.startswith("B")]:
        del A[k]
