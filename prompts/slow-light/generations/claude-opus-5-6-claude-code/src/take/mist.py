"""The mist tables of src/airlight.py for every third frame of the film (1, 4, 7 ... 751), each for its own moment and eye. Plain numpy, on the farm's processor:
  python take/mist.py [--frames 1-751] [--step 3] [--jobs 8] [--threads 6] [--out out/air/film]      frames that exist are skipped; delete the folder when finish/air.py or tex/air*.npz change
film.py reads them with --air out/air/film and blends the two neighbours for the frames between: between() below. Proof: python take/misttest.py"""
import argparse, os, pathlib, subprocess, sys, time
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; EVERY = 3
def between(folder, frame, smooth=True):
    """The table of any frame (numbers of the film at 30 a second; between two of them, for 60, too) from those of every third one: a smooth curve through the four nearest (smooth=False: a straight line between two). What gets through is blended in its logarithm, as if the mist itself changed evenly."""
    a = 1 + EVERY * int((frame - 1) // EVERY); u = (frame - a) / EVERY; get = lambda n: np.load(pathlib.Path(folder) / f"{n:04d}.npy").astype("f4")
    if u == 0: return get(a)
    n = [min(max(a + k * EVERY, 1), 751) for k in ((-1, 0, 1, 2) if smooth else (0, 1))]; w = (((-.5 * u + 1) * u - .5) * u, (1.5 * u - 2.5) * u * u + 1, ((-1.5 * u + 2) * u + .5) * u, (.5 * u - .5) * u * u) if smooth else (1 - u, u); T = 0
    for q, k in zip(n, w): A = get(q); A[..., 3] = np.log(np.maximum(A[..., 3], 1e-4)); T = T + A * np.float32(k)
    T[..., 3] = np.minimum(np.exp(T[..., 3]), 1); T[..., :3] = np.maximum(T[..., :3], 0); return T
def main():
    p = argparse.ArgumentParser(); p.add_argument("--frames", default="1-751"); p.add_argument("--step", type=int, default=EVERY); p.add_argument("--jobs", type=int, default=8); p.add_argument("--threads", type=int, default=6); p.add_argument("--out", default="out/air/film"); p.add_argument("--part"); a = p.parse_args()
    fs = []; [fs.extend(range(int(q.split("-")[0]), int(q.split("-")[-1]) + 1)) for q in a.frames.split(",")]; fs = fs[::a.step]
    if a.part is None:
        t = time.time(); env = dict(os.environ, NUMBA_NUM_THREADS=str(a.threads), OMP_NUM_THREADS=str(a.threads), OPENBLAS_NUM_THREADS=str(a.threads)); q = [subprocess.Popen([sys.executable, __file__, "--frames", a.frames, "--step", str(a.step), "--out", a.out, "--part", f"{i}/{a.jobs}"], env=env) for i in range(a.jobs)]; bad = sum(x.wait() != 0 for x in q); print(f"[mist] {sum((R / a.out / f'{f:04d}.npy').exists() for f in fs)} of {len(fs)} tables, {time.time() - t:.0f} s, {bad} failed"); sys.exit(bad)
    if hasattr(os, "sched_setaffinity") and max(os.sched_getaffinity(0)) > 281: os.sched_setaffinity(0, range(234, 282))      # where the processor work of our project belongs
    sys.path[:0] = [str(R / "src"), str(R / "take"), str(R / "finish"), str(R / "land")]
    import airlight, path
    i, n = (int(v) for v in a.part.split("/"))
    for f in fs[i::n]:
        o = R / a.out / f"{f:04d}.npy"
        if o.exists(): continue
        t = time.time(); T = airlight.bake(o, path.eye((f - 1) / 30)[0], (f - 1) / 30)
        if i == 0: print(f"[mist] {f}: {time.time() - t:.1f} s, thickest {1 - T[..., 3].min():.2f}, brightest {T[..., :3].max():.3f}", flush=True)
if __name__ == "__main__": main()
