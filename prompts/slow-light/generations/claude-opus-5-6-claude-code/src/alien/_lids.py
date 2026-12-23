"""Do our lids ever close, anywhere in the film?  python alien/_lids.py [--film]
Goes through every moment the water shows (1/120 s apart) and gives, for each eye, how far the lids stand apart (degrees between upper and lower lid, measured from rest), when they move and how fast, as the viewer sees it, with the light's delay.
Without --film: what pose.py's face(t) would do. With --film: what take/path.py really has in body(t), for the whole film and also for our seen body and our shadow."""
import multiprocessing as mp, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[k] = "1"
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take"), str(R / "alien")]
import bones, path, pose
real = "--film" in sys.argv; B = bones.Bones(); at = {n: i for i, n in enumerate(bones.NAMES)}; T = np.arange(20.3, 25.001, 1 / 120)
def lids(te, n):
    v = {**pose.STAND, **(path.body(te)["values"] if real else {**{k: x for k, x in path.body(te)["values"].items() if k in ("blink", "blink_R", "blink_L", "brow")}, **pose.face(te)})}; b = min(1., v["blink"] + v[f"blink_{n}"]); return 39 * -b + 3 * v["brow"] - 9.5 * b
def some(q): return np.array([[lids(te, n) for te in q[0]] for n in q[1]]).T
POOL = mp.get_context("fork").Pool(16)          # on the farm: 16 processes, a few seconds
def many(TE, sides): return np.concatenate(POOL.map(some, [(p, sides) for p in np.array_split(np.asarray(TE), 64)]))
TE = np.stack([[B.moments(t, "mirror")[at[f"lid_up_{n}"]] for n in "RL"] for t in T]); print("light from our face at film time -> our own time:", "  ".join(f"{t:.2f}->{TE[i, 0]:.2f}" for i, t in [(int(round((t - T[0]) * 120)), t) for t in (21, 22, 22.5, 23, 23.25, 23.5, 23.75, 24, 24.25, 24.5, 25)]))
for j, n in enumerate("RL"):
    a = many(TE[:, j], n)[:, 0]; d = np.diff(a); m = np.where(np.abs(d) > 1e-4)[0]; frame = many(np.interp(np.arange(20.3, 25, 1 / 30), T, TE[:, j]), n)[:, 0]
    print(f"eye {n}: from {a[0]:.2f} to {a[-1]:.2f} degrees, " + (f"moves from {T[m[0]]:.2f} to {T[m[-1] + 1]:.2f} s ({T[m[-1] + 1] - T[m[0]]:.2f} s), fastest {np.diff(frame).max():.2f} degrees a frame, " if len(m) else "never moves, ") + f"closes at most {max(0., -d.min()):.5f} degrees in 1/120 s" + ("  OK" if d.min() > -1e-6 else "  CLOSES at " + ", ".join(f"{T[i]:.2f}" for i in np.where(d < -1e-6)[0][::20])))
if real: V = many(np.arange(-3, 25, 1 / 120), "RL"); print("whole film, by our own time: lids between", np.round(V.min(0), 2), "and", np.round(V.max(0), 2), "degrees; closing anywhere:", bool((np.diff(V, axis=0) < -1e-6).any()))
