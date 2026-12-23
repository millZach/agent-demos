"""The two stones our hands rest on at the pool, as heights (metres, world) on a fine grid, read from the walk builder's real meshes:  python hand/stones.py
writes assets/hand_stones_<name>.npz, the name comes from the size of the stones (hold.which): <side>/z (rows y, columns x), <side>/at (x0, y0, step). Also a picture of both with their size, look/hand/stones.jpg"""
import pathlib, sys, time
import numpy as np
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent / q) for q in ("src", "walk", "land")]
import route
from numba import njit
ROOT = pathlib.Path(__file__).resolve().parent.parent; STEP = .0015
@njit(cache=True)
def fill(Z, P, F):
    """Highest surface over every grid point. P in grid units."""
    h, w = Z.shape
    for f in range(F.shape[0]):
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            i, j, k = F[f, a], F[f, b], F[f, c]; ax, ay, bx, by, cx, cy = P[i, 0], P[i, 1], P[j, 0], P[j, 1], P[k, 0], P[k, 1]; det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(det) < 1e-12: continue
            x0, x1 = max(0, int(np.ceil(min(ax, bx, cx)))), min(w - 1, int(np.floor(max(ax, bx, cx)))); y0, y1 = max(0, int(np.ceil(min(ay, by, cy)))), min(h - 1, int(np.floor(max(ay, by, cy))))
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / det; v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / det; t = 1 - u - v
                    if u >= -1e-6 and v >= -1e-6 and t >= -1e-6: z = u * P[i, 2] + v * P[j, 2] + t * P[k, 2]; Z[y, x] = max(Z[y, x], z)
def solid(Z, x0, y0, side, h=.002):
    """How far every point near the hand is from the stone (cm, minus inside), 2 mm apart."""
    from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, zoom
    X0, X1, Y0, Y1, Z0, Z1 = x0 + .16, x0 + .68, y0 + .16, y0 + .80, -6.54, -6.30; xs, ys, zs = (np.arange(a, b, h) for a, b in ((X0, X1), (Y0, Y1), (Z0, Z1))); u, v = (xs - x0) / STEP, (ys - y0) / STEP; i, j = np.clip(u.astype(int), 0, Z.shape[1] - 2), np.clip(v.astype(int), 0, Z.shape[0] - 2); fu, fv = (u - i)[None], (v - j)[:, None]; T = np.maximum(Z, -7); H = (T[np.ix_(j, i)] * (1 - fu) + T[np.ix_(j, i + 1)] * fu) * (1 - fv) + (T[np.ix_(j + 1, i)] * (1 - fu) + T[np.ix_(j + 1, i + 1)] * fu) * fv
    top = zs[None, None] - H[:, :, None]; occ = top < 0; D = np.where(occ, -(edt(occ).astype("f4") - .5), edt(~occ).astype("f4") - .5) * h; G = gaussian_filter(H, 1.0); gy, gx = np.gradient(G, h); nz = (1 / np.sqrt(1 + gx * gx + gy * gy))[:, :, None]; flat = np.clip((nz - .75) / .15, 0, 1) * np.clip((.006 - np.abs(top * nz)) / .003, 0, 1); D = D * (1 - flat) + top * nz * flat          # exact over the flat top, voxel distance round the edges
    return {side + "/d": (gaussian_filter(D, .7) * 100).astype("f2"), side + "/o": np.array([X0, Y0, Z0, h])}
def one(job):
    """One slab, in its own process: heights, then the distance field."""
    side, name = job; s = np.load(ROOT / "tex" / "walk_stones.npz"); g = np.load(ROOT / "tex" / "walk_pool.npz"); d = {}; hx, hy, hz = route.HANDS["right" if side == "R" else "left"]; x0, y0 = hx - .42, hy - .45; w, h = int(.84 / STEP), int(.90 / STEP); Z = np.full((h, w), -9.0)
    names = [(s, k) for k in sorted({q.split("/")[0] for q in s.files if q.startswith("stone_")})] + [(g, k) for k in sorted({q.split("/")[0] for q in g.files if q.endswith("/face")})]      # slabs, loose stones and the rim of the pool, whatever its parts are called
    for z, k in names:
        v = z[k + "/co"].reshape(-1, 3); near = (np.abs(v[:, 0] - x0 - .42) < .6) & (np.abs(v[:, 1] - y0 - .45) < .6)
        if near.any(): f = z[k + "/face"]; f = np.vstack([f, z[k + "/tri"][:, [0, 1, 2, 2]]]) if k + "/tri" in z.files else f; f = f[near[f].any(1)]; fill(Z, np.stack([(v[:, 0] - x0) / STEP, (v[:, 1] - y0) / STEP, v[:, 2]], 1).astype(float), f.astype(np.int64))
    d[side + "/z"] = Z.astype("f4"); d[side + "/at"] = np.array([x0, y0, STEP]); d.update(solid(Z, x0, y0, side)); return d
def run():
    import multiprocessing as mp
    t = time.time(); d = {}
    with mp.get_context("spawn").Pool(2) as p:
        for q in p.imap(one, [("R", "stone_hand_right"), ("L", "stone_hand_left")]): d.update(q)
    import hold; k = hold.name_of(hold.boxes()); np.savez(ROOT / "assets" / f"hand_stones_{k}.npz", **d); print(f"stones {k} {time.time() - t:.0f} s")
    import cv2; o = []
    for side in "LR":
        Z = np.where(d[side + "/z"] < -7, -7, d[side + "/z"]); gy, gx = np.gradient(cv2.GaussianBlur(Z, (0, 0), 1.2), STEP); l = np.clip((.55 - .45 * gx + .55 * gy) / np.sqrt(1 + gx * gx + gy * gy), 0, 1); im = np.clip(l * 200 * (.35 + .65 * np.clip((Z + 6.75) / .4, 0, 1)), 0, 255).astype("u1")[::-1]; im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR); H, W = im.shape[:2]
        for lv in (-6.5, -6.45, -6.40): cs, _ = cv2.findContours((d[side + "/z"][::-1] > lv).astype("u1"), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cs, -1, {-6.5: (255, 120, 40), -6.45: (60, 200, 60), -6.40: (40, 60, 255)}[lv], 1)
        for q in range(0, 9): x = int(q * .1 / STEP); cv2.line(im, (x, H - 1), (x, H - 9), (255, 255, 255), 1); cv2.line(im, (0, H - 1 - x), (9, H - 1 - x), (255, 255, 255), 1)
        cv2.putText(im, f"{side} from x {d[side + '/at'][0]:.2f} y {d[side + '/at'][1]:.2f}, ticks 10 cm, water blue", (14, 20), 0, .5, (255, 255, 255), 1); o.append(im)
    cv2.imwrite(str(ROOT / "look" / "hand" / "stones.jpg"), np.hstack(o))
if __name__ == "__main__": run()
