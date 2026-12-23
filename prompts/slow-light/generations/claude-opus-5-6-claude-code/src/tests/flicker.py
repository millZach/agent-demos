"""Does anything blink? Follows still points of the scene from frame to frame through the camera's movement and measures pulses in their brightness.
  python tests/flicker.py out/rough/png [--from 1 --to 750] [--jobs 12] [--sheet look/take/flicker.jpg]
Needs beside every picture 0123.png the small file 0123.npz that finish/run.py writes (where each point is, eye, camera).
Pulse = brightness now minus the mean of the frame before and after, at the same place in the world, averaged over blocks of 16 x 16 points. In steps of 0..255.
A block that pulses more than about 1.5 can be seen by an attentive viewer, more than 3 by everyone. All pictures are softened a little first (1.3 points), because a picture that is shifted by a part of a point loses sharpness and that would count as a pulse on every sharp texture. Moving things and what they uncover are left out; moving shadows are not, so look at the pictures of the worst ones."""
import argparse, math, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, cv2
B = 8
def load(d, i):
    f = d / f"{i:04d}.png"; g = d / f"{i:04d}.npz"
    if not (f.exists() and g.exists()): return None
    a = cv2.imread(str(f)); z = np.load(g); p = z["pos"].astype("f4"); h, w = p.shape[:2]; I = cv2.GaussianBlur(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype("f4") @ np.array([.0722, .7152, .2126], "f4"), (0, 0), 1.3); r = max(1, round(a.shape[1] / w)); o = (r // 2 + .5) / r - .5; x, y = np.meshgrid(np.arange(w, dtype="f4"), np.arange(h, dtype="f4")); sky = np.abs(p).sum(-1) < 1e-6; C = np.where(sky, I, cv2.remap(I, x + o, y + o, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))      # the place maps are taken a quarter of a point beside the middle, so the brightness is read there too
    return dict(I=I, C=C, pos=p, eye=z["eye"].astype("f4"), M=z["M"].astype("f4"), k=float(z["k"]), sky=np.abs(p).sum(-1) < 1e-6, h=h, w=w)
def see(q, X, infinite):
    """Where the points X stand in the picture q: column, row, and whether they are in it."""
    v = (X if infinite else X - q["eye"]) @ q["M"]; z = -v[..., 2]; ok = z > 1e-4; z = np.where(ok, z, 1); u = v[..., 0] / z / q["k"] + .5; t = .5 - v[..., 1] / z / q["k"] * q["w"] / q["h"]; return (u * q["w"] - .5).astype("f4"), (t * q["h"] - .5).astype("f4"), ok & (u > .01) & (u < .99) & (t > .01) & (t < .99)
def pull(q, c, X):
    """Brightness that frame q shows at the places of frame c, and where that can be trusted."""
    D = X["dirs"]; a = see(q, c["pos"], False); b = see(q, D, True); s = c["sky"]; x, y, ok = (np.where(s, b[i], a[i]) for i in range(3)); I = cv2.remap(q["I"], x, y, cv2.INTER_LINEAR); P = cv2.remap(q["pos"], x, y, cv2.INTER_NEAREST); S = cv2.remap(q["sky"].astype("u1"), x, y, cv2.INTER_NEAREST) > 0; d = np.linalg.norm(c["pos"] - c["eye"], axis=-1); same = np.linalg.norm(P - c["pos"], axis=-1) < .012 * d + .02; return I, ok & np.where(s, S, same & ~S)
def one(a):
    d, i = a; f = [load(d, j) for j in (i - 1, i, i + 1)]
    if any(x is None for x in f): return None
    c = f[1]; h, w = c["h"], c["w"]; u, v = np.meshgrid((np.arange(w) + .5) / w - .5, .5 - (np.arange(h) + .5) / h); D = np.stack([u * c["k"], v * c["k"] * h / w, -np.ones_like(u)], -1); D = (D / np.linalg.norm(D, axis=-1, keepdims=True)).astype("f4") @ c["M"].T; X = dict(dirs=D)
    (Ia, oa), (Ib, ob) = pull(f[0], c, X), pull(f[2], c, X); ok = oa & ob; ok = cv2.erode(ok.astype("u1"), np.ones((3, 3), "u1")) > 0; e = np.where(ok, c["C"] - (Ia + Ib) / 2, 0); H, W = h // B * B, w // B * B; n = ok[:H, :W].reshape(H // B, B, W // B, B).sum((1, 3)); m = e[:H, :W].reshape(H // B, B, W // B, B).sum((1, 3)) / np.maximum(n, 1); q = np.sqrt((e[:H, :W] ** 2).reshape(H // B, B, W // B, B).sum((1, 3)) / np.maximum(n, 1)); good = n > B * B * .6; m, q = np.where(good, m, 0), np.where(good, q, 0); j = np.unravel_index(np.argmax(np.abs(m)), m.shape)
    return i, float(e[ok].mean()) if ok.any() else 0.0, float(np.abs(m).max()), float(np.percentile(np.abs(m[good]), 99)) if good.any() else 0.0, float(np.median(q[good])) if good.any() else 0.0, float(good.mean()), int(j[1] * B + B // 2), int(j[0] * B + B // 2), float(c["I"][ok].mean()) if ok.any() else 0.0
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("dir"); a.add_argument("--from", dest="a", type=int, default=1); a.add_argument("--to", type=int, default=750); a.add_argument("--jobs", type=int, default=12); a.add_argument("--sheet"); a = a.parse_args(); d = pathlib.Path(a.dir); cv2.setNumThreads(1)
    with ProcessPoolExecutor(a.jobs) as ex: R = [r for r in ex.map(one, [(d, i) for i in range(a.a, a.to + 1)], chunksize=4) if r]
    if not R: sys.exit("no three frames in a row to compare")
    R = np.array(R); print(f"{len(R)} frames compared, {100 * R[:, 5].mean():.0f} % of the picture followed"); print(f"whole picture: largest pulse {np.abs(R[:, 1]).max():.2f} at frame {int(R[np.argmax(np.abs(R[:, 1])), 0])}"); print(f"blocks: worst {R[:, 2].max():.2f}, usual worst per frame {np.median(R[:, 2]):.2f}, 99 of 100 blocks below {np.median(R[:, 3]):.2f}; fine shimmer (typical) {np.median(R[:, 4]):.2f}")
    bad = R[np.argsort(-R[:, 2])][:12]; print("worst places (frame, pulse, column, row of the small picture):"); [print(f"  {int(r[0]):4d}  {r[2]:5.2f}  {int(r[6]):4d} {int(r[7]):4d}") for r in bad]
    if a.sheet:
        rows = []
        for r in bad[:6]:
            i = int(r[0]); p = [cv2.imread(str(d / f"{j:04d}.png")) for j in (i - 1, i, i + 1)]; s = p[0].shape[1] / np.load(d / f"{i:04d}.npz")["pos"].shape[1]; x, y = int(min(max(r[6] * s, 120), p[0].shape[1] - 120)), int(min(max(r[7] * s, 80), p[0].shape[0] - 80)); t = [cv2.resize(q[y - 80:y + 80, x - 120:x + 120], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC) for q in p]; cv2.putText(t[0], f"frame {i}  pulse {r[2]:.1f}", (8, 22), 0, .6, (255, 255, 255), 1, cv2.LINE_AA); rows.append(np.hstack(t))
        pathlib.Path(a.sheet).parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(a.sheet, np.vstack(rows), [1, 90])
