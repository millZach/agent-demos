"""Fine meshes for the ground on our way.  System Python, on the farm:
  python walk/build.py [rim] [stones] [film] [rings] [floor] [gap] [--px 1]      writes tex/walk_<part>.npz        (--px 2: a quarter of the points, for quick looks)"""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "24")
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import skins
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("what", nargs="*"); a.add_argument("--px", type=float, default=1.0); a = a.parse_args()
    for w in a.what or ["rim", "stones", "film", "rings"]:
        if w in ("rim", "floor", "gap"): __import__(w).build(a.px)
        else: getattr(skins, w)(a.px)
