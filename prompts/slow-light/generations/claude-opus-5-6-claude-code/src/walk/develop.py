"""Raw renders to finished pictures with the film's own tone.  python walk/develop.py out/walk/a_20.npz ... [--ev 0] [--scale 1]    writes look/walk/<same name>.jpg"""
import argparse, glob, pathlib, sys
import numpy as np, cv2
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "src"), str(R / "land"), str(R / "finish")]
import finish as F
a = argparse.ArgumentParser(); a.add_argument("raw", nargs="+"); a.add_argument("--ev", type=float, help="else the one stored with the picture"); a.add_argument("--scale", type=float, default=1.0); a.add_argument("--air", action="store_true"); a.add_argument("--suffix", default=""); a.add_argument("--prefix", default=""); a = a.parse_args(); (R / "look" / "walk").mkdir(parents=True, exist_ok=True)
for f in sorted(sum((glob.glob(str(R / r)) for r in a.raw), [])):
    z = np.load(f); o = F.finish(z["rgb"].astype("f4"), z["pos"], z["dirs"].astype("f4"), z["eye"], float(z["time"]), a.ev if a.ev is not None else float(z["ev"]) if "ev" in z.files else -.05, "medium", a.air); o = o if a.scale == 1 else cv2.resize(o, None, fx=a.scale, fy=a.scale, interpolation=cv2.INTER_AREA); p = R / "look" / "walk" / (a.prefix + pathlib.Path(f).stem + a.suffix + ".jpg"); cv2.imwrite(str(p), o[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93]); print(p.name, o.shape, "middle grey level", int(np.median(o)))
