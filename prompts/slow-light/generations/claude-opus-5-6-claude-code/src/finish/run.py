"""Finishes frames as they come out of the renderer.  System Python, on the farm:
  python finish/run.py out/final/raw out/final/png --w 1920 [--jobs 3] [--follow 750] [--air none|add] [--copy /root/done/alien/frames] [--keep]
Takes every NNNN.npz in the first folder, writes NNNN.png (whole or not at all) and NNNN.npz (a small map of where things are, for tests/flicker.py) in the second, then deletes the raw file unless --keep.
How bright: the number `ev` in the raw file if it has one, else -.05.
--follow N: go on until N pictures are there. Several of these may run side by side; they share the work."""
import argparse, os, pathlib, shutil, subprocess, sys, time
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "finish"), str(R / "src"), str(R / "land")]
def camera(d):
    """Camera axes (columns) and width/lens from the direction of every pixel."""
    h, w = d.shape[:2]; d = d[:: max(1, h // 90), :: max(1, w // 160)].astype(float); H, W = d.shape[:2]; sh, sw = max(1, h // 90), max(1, w // 160); u = ((np.arange(W) * sw + .5) / w - .5); v = (.5 - (np.arange(H) * sh + .5) / h) * h / w; U, V = np.meshgrid(u, v); best, fine, mid = None, [], 0
    a, b = d[H // 2, 0], d[H // 2, -1]; a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); k = 2 * np.tan(np.arccos(np.clip(a @ b, -1, 1)) / 2) / (u[-1] - u[0])
    for q in [*(k * np.linspace(.98, 1.02, 21)), *([None] * 21)]:                    # a coarse search, then a fine one round the best
        if q is None: n = sum(1 for _ in fine); fine.append(1); q = (mid := best[2] if n == 0 else mid) * (.998 + .0002 * n)
        C = np.stack([U * q, V * q, -np.ones_like(U)], -1).reshape(-1, 3); C /= np.linalg.norm(C, axis=1, keepdims=True); X, _, Y = np.linalg.svd(C.T @ d.reshape(-1, 3)); M = (X @ np.diag([1, 1, np.sign(np.linalg.det(X @ Y))]) @ Y).T; e = np.abs(C @ M.T - d.reshape(-1, 3)).mean()
        if best is None or e < best[0]: best = (e, M, q)
    return best[1], best[2]
def one(f, out, w, air, keep, copy):
    import cv2, finish as F
    z = np.load(f); rgb, pos, dirs, eye, t = z["rgb"].astype("f4"), z["pos"], z["dirs"].astype("f4"), z["eye"], float(z["time"]); ev = float(z["ev"]) if "ev" in z.files else -.05; o = F.finish(rgb, pos, dirs, eye, t, ev=ev, air=air == "add", w=w); n = f.stem; a = out / f"{n}.tmp.png"
    if not cv2.imwrite(str(a), o[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 3]): raise SystemExit(f"could not write {a}")
    s = max(1, pos.shape[1] // 960); M, k = camera(dirs); b = out / f"{n}.tmp.npz"; np.savez_compressed(b, pos=pos[s // 2::s, s // 2::s].astype("f4"), eye=eye, M=M, k=k, time=t); os.replace(b, out / f"{n}.npz"); os.replace(a, out / f"{n}.png")
    if copy: shutil.copyfile(out / f"{n}.png", pathlib.Path(copy) / f".{n}.png"); os.replace(pathlib.Path(copy) / f".{n}.png", pathlib.Path(copy) / f"{n}.png")
    if not keep: f.unlink(missing_ok=True)
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("raw"); a.add_argument("out"); a.add_argument("--w", type=int, default=1920); a.add_argument("--jobs", type=int, default=1); a.add_argument("--follow", type=int, default=0); a.add_argument("--air", default="none", choices=["none", "add"]); a.add_argument("--copy"); a.add_argument("--keep", action="store_true"); a = a.parse_args(); raw, out = pathlib.Path(a.raw), pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.copy: pathlib.Path(a.copy).mkdir(parents=True, exist_ok=True)
    if a.jobs > 1:
        j = sys.argv.index("--jobs"); v = sys.argv[1:j] + sys.argv[j + 2:]; sys.exit(max(p.wait() for p in [subprocess.Popen([sys.executable, __file__, *v]) for _ in range(a.jobs)]))
    n = 0
    while True:
        did = False
        for f in sorted(raw.glob("*.npz")):
            if not f.stem.isdigit() or (out / f"{f.stem}.png").exists(): continue
            lock = out / f"{f.stem}.lock"
            try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            except FileExistsError:
                if time.time() - lock.stat().st_mtime > 300: lock.unlink(missing_ok=True)
                continue
            try: one(f, out, a.w, a.air, a.keep, a.copy); did = True; n += 1; print(f"finished {f.stem}", flush=True)
            finally: lock.unlink(missing_ok=True)
        if len(list(out.glob("[0-9]*[0-9].png"))) >= a.follow and not did: break
        if not did: time.sleep(2)
    print(f"[finish] {n} pictures")
