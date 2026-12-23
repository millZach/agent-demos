"""Which parts of the still land can the eye never see in a section of the film? Those need few points (take/lighter.py reads the answer). A part counts as seen in a section
  1. if the eye sees it from any place of our way in the section, through the real gap too, past nothing but still ground (plants, animals and we ourselves are never counted as in the way);
  2. if the water of the pool shows it: the same look from the eye mirrored in the water, through the pool's surface only;
  3. if it throws the sun's shadow on anything that is seen in one of these two ways.
System Python on the farm:  python take/unseen.py [A B ...]  ->  tex/take_seen.npz: for each section and each mesh, one yes or no for every tile of 16 by 16 cells, or for every point of a mesh that is no grid.
How: all points are drawn into a full panorama of distances (1, 2) or into maps along the sunlight (3); a point is seen if nothing nearer lies in front of it there. The sections are worked out side by side."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "8")
import multiprocessing, pathlib, sys, time
import numpy as np
from numba import njit, prange
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(ROOT / "src"), str(HERE)]
from sections import SECTIONS, TILE, seconds          # before plan and path
import path, plan, world
NA, NE = 4096, 2048                                                                      # the panorama: 1.5 mrad to a cell, about one and a half pixels of a 1920 wide picture
WATER = plan.WATER; POOL = (4.0, 35.0, 6.6); SUN = np.asarray(world.SUN if hasattr(world, "SUN") else (.366, .785, -.5), float); SUN = SUN / np.linalg.norm(SUN); SUN = SUN if SUN[2] < 0 else -SUN
MAPS = ((.06, 120.0), (.3, 600.0), (2.0, 4000.0))                                        # cell and half width of the three maps along the sunlight, round (0, 30, -6)
@njit(cache=True)
def draw(P, ex, ey, ez, Z, wet):
    """wet: the eye is the mirrored one, only what lies behind the pool's surface counts."""
    for i in range(len(P)):
        x, y, z = P[i, 0] - ex, P[i, 1] - ey, P[i, 2] - ez
        if wet:
            if P[i, 2] < WATER + .02 or z < 1e-3: continue
            f = (WATER - ez) / z
            if (ex + f * x - POOL[0]) ** 2 + (ey + f * y - POOL[1]) ** 2 > POOL[2] ** 2: continue
        h = np.sqrt(x * x + y * y); d = np.sqrt(h * h + z * z)
        if d < .05: continue
        a = int((np.arctan2(x, y) / (2 * np.pi) + .5) * NA) % NA; e = min(NE - 1, max(0, int((np.arctan2(z, h) / np.pi + .5) * NE)))
        if d < Z[e, a]: Z[e, a] = d
@njit(parallel=True, cache=True)
def seen(P, ex, ey, ez, Z, M, out, wet):
    """Nothing nearer in front of it, compared with the farthest of the nine cells round it, so that slanted ground does not hide itself; and inside the view, with a margin. In the water the place where its image lies has to be inside the view."""
    for i in prange(len(P)):
        if out[i]: continue
        x, y, z = P[i, 0] - ex, P[i, 1] - ey, P[i, 2] - ez; vx, vy, vz = x, y, z
        if wet:
            if P[i, 2] < WATER + .02 or z < 1e-3: continue
            f = (WATER - ez) / z; vx, vy, vz = f * x, f * y, f * z
            if (ex + vx - POOL[0]) ** 2 + (ey + vy - POOL[1]) ** 2 > POOL[2] ** 2: continue
            vz = -vz                                                                     # the same place of the water, seen from the real eye
        cz = -(vx * M[0, 2] + vy * M[1, 2] + vz * M[2, 2]); cx = vx * M[0, 0] + vy * M[1, 0] + vz * M[2, 0]; cy = vx * M[0, 1] + vy * M[1, 1] + vz * M[2, 1]
        if cz < -.2 or abs(cx) > 1.12 * cz + .5 or abs(cy) > .68 * cz + .5: continue
        h = np.sqrt(x * x + y * y); d = np.sqrt(h * h + z * z); a = int((np.arctan2(x, y) / (2 * np.pi) + .5) * NA) % NA; e = min(NE - 1, max(0, int((np.arctan2(z, h) / np.pi + .5) * NE))); m = 0.0
        for j in range(max(0, e - 1), min(NE, e + 2)):
            for k in range(-1, 2): q = Z[j, (a + k) % NA]; m = q if q > m else m
        out[i] = d <= m * 1.015 + .05
@njit(cache=True)
def lay(P, g, U, V, D, cell, half, N, low, high):
    """Along the sunlight: how near to the sun the first thing lies in each cell (low), and how far from it the last thing that is seen (high)."""
    for i in range(len(P)):
        x, y, z = P[i, 0], P[i, 1] - 30.0, P[i, 2] + 6.0; a = (x * U[0] + y * U[1] + z * U[2] + half) / cell; b = (x * V[0] + y * V[1] + z * V[2] + half) / cell
        if a < 0 or b < 0 or a >= N or b >= N: continue
        s = x * D[0] + y * D[1] + z * D[2]; a, b = int(a), int(b)
        if s < low[a, b]: low[a, b] = s
        if g[i] and s > high[a, b]: high[a, b] = s
@njit(parallel=True, cache=True)
def throws(P, U, V, D, cell, half, inner, N, low, high, out):
    for i in prange(len(P)):
        x, y, z = P[i, 0], P[i, 1] - 30.0, P[i, 2] + 6.0; u = x * U[0] + y * U[1] + z * U[2]; v = x * V[0] + y * V[1] + z * V[2]
        if max(abs(u), abs(v)) >= half or max(abs(u), abs(v)) < inner: continue
        a, b = int((u + half) / cell), int((v + half) / cell); s = x * D[0] + y * D[1] + z * D[2]
        if s <= low[a, b] + 3 * cell + .05 and high[a, b] > s + 3 * cell + .10: out[i] = True          # first in the light, and something seen lies behind it
def fill(Z):
    """Points are drawn, not surfaces: a cell between nearer cells gets their distance, so that no far thing shines through the gaps."""
    import cv2
    big = np.where(np.isfinite(Z), Z, 1e9).astype("f4"); k = np.ones((3, 3), "u1"); return np.minimum(big, cv2.dilate(cv2.erode(big, k), k))
def cover(z):
    """The places walk/ takes out of the land (walk/api.py, load)."""
    cov = z["cover"]; x0, y0, dx = z["cover_at"]
    def inside(x, y): i, j = np.floor((x - x0) / dx + .5).astype(int), np.floor((y - y0) / dx + .5).astype(int); m = (i >= 0) & (j >= 0) & (i < cov.shape[1]) & (j < cov.shape[0]); return m & cov[j.clip(0, cov.shape[0] - 1), i.clip(0, cov.shape[1] - 1)].astype(bool)
    return inside
def pieces():
    """Every still mesh as film.py loads it: name -> points (grids keep their rows), and which of the points are still there after the pool, the floor, the gap and the side patch have been cut in."""
    T = ROOT / "tex"; o, there = {}, {}
    for w in ("ledge", "near", "far", "mountains", "rest"):
        z = np.load(T / f"mesh_{w}_1.npz"); o[w] = z["co"] if "quad" in z.files else z["co"][::-1]
    z = np.load(T / "mesh_walls_1.npz"); [o.update({f"wall{j}": z[f"co{j}"]}) for j in range(int(z["n"]))]; [o.update({f"lid{j}": z[f"lid{j}"]}) for j in range(int(z["nl"]))]
    o["ledge side"] = np.load(T / "take_side.npz")["co"][::-1]; F, G, S = (np.load(T / f"walk_{n}.npz") for n in ("floor", "gap", "stones")); fl, ga = cover(F), cover(G)
    for n, c in o.items():
        q = c.reshape(-1, 3); x, y = q[:, 0], q[:, 1]; ok = np.ones(len(q), bool)
        if n in ("near", "ledge", "rest"): ok &= ~((np.hypot(x - 4, y - 35) < 7.75) | fl(x, y) | ga(x, y))
        if n == "rest": a = np.degrees(np.arctan2(x, y)); ok &= ~((a > 58) & (a < 78) & (np.hypot(x, y) < 121))
        if n[:3] in ("lid", "wal") and x.min() < 4 and x.max() > -2.2 and y.min() < 11.2 and y.max() > 5.7: ok &= ~(ga(x, y) if n[:3] == "lid" else (x > -1.75) & (x < 3.57) & (y > 5.7) & (y < 11.2))
        there[n] = ok
    P = np.load(T / "walk_pool.npz")
    for z, pre in ((P, "walk "), (F, "walk "), (G, "walk gap "), (S, "walk ")):
        for k in z.files:
            n, _, a = k.partition("/")
            if a == "co" and n not in ("grit", "some"): o[pre + n] = z[k]; there[pre + n] = np.ones(len(z[k]), bool)
    f = T / "walk_prints.npz"
    if f.exists(): c = np.load(f)["p/co"]; o["walk prints"] = c; there["walk prints"] = np.ones(len(c), bool)      # the floor the second giant presses down while we look: always loaded whole, but it hides things and catches shadows
    return {k: np.ascontiguousarray(v, "f4") for k, v in o.items()}, there
def one(s):
    """One section: what is seen of each piece, and what each of the three reasons adds."""
    import cv2; cv2.setNumThreads(4)
    f0, f1 = SECTIONS[s]; t = time.time(); L, there = LAND; names = list(L); flat = {n: L[n].reshape(-1, 3)[there[n]] for n in names}; got = {n: np.zeros(len(flat[n]), bool) for n in names}; said = []; count = lambda: sum(int(g.sum()) for g in got.values()) / 1e6
    TS = np.arange(seconds(f0), seconds(f1) + .01, .1); E = np.array([path.eye(x)[0] for x in TS]); keep = [0]
    for i in range(1, len(E)): keep += [i] if np.linalg.norm(E[i] - E[keep[-1]]) > .45 else []
    MM = [path.matrix(x)[:3, :3] for x in TS]
    for wet in (False, True):
        for a, i in enumerate(keep):
            e = E[i] * (1, 1, -1) + (0, 0, 2 * WATER) if wet else E[i]; Z = np.full((NE, NA), np.inf, "f4"); [draw(flat[n], *e, Z, wet) for n in names]
            if not np.isfinite(Z).any(): continue
            Z = fill(Z); j1 = keep[a + 1] if a + 1 < len(keep) else len(TS)
            for j in range(i, j1): [seen(flat[n], *e, Z, MM[j], got[n], wet) for n in names]
        said.append(count())
    U = np.cross(SUN, (0, 0, 1.0)); U /= np.linalg.norm(U); V = np.cross(U, SUN); inner = 0.0; add = {n: np.zeros(len(flat[n]), bool) for n in names}
    for cell, half in MAPS:
        N = int(round(2 * half / cell)); low, high = np.full((N, N), np.inf, "f4"), np.full((N, N), -np.inf, "f4"); [lay(flat[n], got[n], U, V, SUN, cell, half, N, low, high) for n in names]
        low = fill(low); high = cv2.dilate(np.where(np.isfinite(high), high, -1e9).astype("f4"), np.ones((5, 5), "u1")); [throws(flat[n], U, V, SUN, cell, half, inner, N, low, high, add[n]) for n in names]; inner = half
    for n in names: got[n] |= add[n]
    said.append(count()); res = {}; al = 0
    for n in names:
        g = np.zeros(len(there[n]), bool); g[there[n]] = got[n]; c = L[n]
        if c.ndim == 3:
            R, C = c.shape[:2]; g = g.reshape(R, C); r, q = np.nonzero(g); m = np.zeros((-(-(R - 1) // TILE), -(-(C - 1) // TILE)), bool)
            for dr in (0, 1):                                                            # a point on the border of a tile belongs to both
                for dq in (0, 1): m[np.maximum(r - dr, 0).clip(max=R - 2) // TILE, np.maximum(q - dq, 0).clip(max=C - 2) // TILE] = True
            res[f"{s}/{n}"] = m; al += int(m.sum()) * TILE * TILE
        else: res[f"{s}/{n}"] = np.packbits(g); al += int(g.sum())
    of = lambda *k: f"{sum(int(got[n].sum()) for n in names if n.startswith(k)) / 1e6:.2f} of {sum(len(got[n]) for n in names if n.startswith(k)) / 1e6:.2f}"
    print(f"section {s}, frames {f0} to {f1}, {len(keep)} places: seen {said[0]:.2f} M points, with the pool image {said[1]:.2f}, with the shadows {said[2]:.2f}, in whole tiles {al / 1e6:.2f}. " + ", ".join(f"{k[0]} {of(*k)}" for k in (("ledge",), ("near",), ("far",), ("mountains",), ("wall", "lid"), ("rest",), ("walk rim",), ("walk floor",), ("walk gap",), ("walk stone",))) + f"; {time.time() - t:.0f} s", flush=True); return res
LAND = None
if __name__ == "__main__":
    t = time.time(); LAND = pieces(); a = [np.zeros((4, 3), "f4")]; print(f"{len(LAND[0])} pieces, {sum(v.size for v in LAND[0].values()) / 3e6:.1f} M points, {time.time() - t:.0f} s", flush=True)
    who = [s for s in SECTIONS if s in sys.argv[1:]] or list(SECTIONS); f = ROOT / "tex" / "take_seen.npz"; out = {}
    if len(who) < len(SECTIONS): z = np.load(f); out = {k: z[k] for k in z.files if k != "tile"}
    with multiprocessing.get_context("fork").Pool(3) as p:
        for r in p.imap_unordered(one, who): out.update(r)
    g = f.with_suffix(".part.npz"); np.savez_compressed(g, tile=TILE, **out); os.replace(g, f); print("saved", f.stat().st_size, f"{time.time() - t:.0f} s")
