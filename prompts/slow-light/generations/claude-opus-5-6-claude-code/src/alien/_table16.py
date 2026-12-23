"""The bones of the pool scene with our face's acting in them, worked out by 16 processes (4 s instead of 47):  python alien/_table16.py out.npz
moment.py --face calls it. Never the table all builders share (take/cache/bones.npz)."""
import multiprocessing as mp, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ[k] = "1"
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take"), str(R / "alien")]
if os.environ.get("ALIEN_NEXT", "0") == "1" and (R / "take" / "next" / "plan.py").exists(): sys.path.insert(0, str(R / "take" / "next"))          # the new places of the feet at the pool, until src/plan.py has them
import bones, path, pose
plain = path.body
def body(t): b = plain(t); b["values"].update(pose.face(t)); return b
path.body = body
def some(T): return np.stack([bones.world_bones(t) for t in T])
if __name__ == "__main__":
    T = np.arange(int(18 * bones.HZ), int(bones.T1 * bones.HZ) + 1) / bones.HZ
    with mp.get_context("fork").Pool(16) as p: M = np.concatenate(p.map(some, np.array_split(T, 16)))
    np.savez(sys.argv[1], T=T, M=M); print(f"{len(T)} moments")
