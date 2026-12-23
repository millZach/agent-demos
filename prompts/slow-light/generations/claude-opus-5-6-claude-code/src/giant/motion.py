"""Follows a part of an animal, or a fixed point of the ground, through finished film pictures: crops of the same size in metres, one behind the other.
  python giant/motion.py out/old_C/C_1723/png 345-404:4 at=under:head size=5 [w=480] [cols=4] [out=head]        -> look/giant/mo_<out>.jpg
  at=<animal>:<head|neck|chest|FL|FR|HL|HR>  or  at=x,y,z      a fixed point of the ground stays still in every crop, so a foot that slides shows at once
  python giant/motion.py <dir> 305-426 flicker=1      looks for places that are brighter or darker in one picture than in both neighbours (these brought over by the flow of the picture)"""
import os, pathlib, sys
os.environ.setdefault("NUMBA_NUM_THREADS", "4"); os.environ.setdefault("SL_THREADS", "4")
import cv2, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "giant"), str(ROOT), str(ROOT / "src"), str(ROOT / "take")]
if os.environ.get("SL_TAKE"): sys.path[:0] = [str(ROOT / os.environ["SL_TAKE"] / q) for q in ("take", "src")]          # another path of the eye: SL_TAKE=take/next
import path
from giant import views as V
a = dict(at="under:head", size="5", w="480", cols="4", out="", flicker="0"); a.update(x.split("=", 1) for x in sys.argv[3:]); d = pathlib.Path(sys.argv[1]); fs = {int("".join(c for c in f.stem if c.isdigit())[-4:]): f for f in d.glob("*.png") if ".tmp" not in f.name}
r, _, st = sys.argv[2].partition(":"); f0, f1 = (int(q) for q in r.split("-")); FR = [f for f in range(f0, f1 + 1, int(st or 1)) if f in fs]
def label(im, s): [cv2.putText(im, s, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, c, k, cv2.LINE_AA) for c, k in (((0, 0, 0), 4), ((255, 255, 255), 1))]; return im
def sheet(T, name): n = int(a["cols"]); T += [np.zeros_like(T[0])] * (-len(T) % n); f = ROOT / "look" / "giant" / f"mo_{name}.jpg"; cv2.imwrite(str(f), np.vstack([np.hstack(T[i:i + n]) for i in range(0, len(T), n)]), [1, 90]); print(f.name, len(T))
def where():
    if ":" not in a["at"]: P = np.array([[float(q) for q in a["at"].split(",")]]); return lambda t: P
    n, part = a["at"].split(":"); A = V.All([n]); g = A.g[n]; z = V.G._file(V.G.CACHE / "body_far.npz"); m = [str(q) for q in z["masks"]]; b = [str(q) for q in z["bones"]]; main = z["W"][np.arange(len(z["W"])), z["w"].argmax(1)].astype(int)
    if part == "head": pick = z["mask"][:, m.index("head")].astype(int) > 140
    elif part == "chest": pick = main == b.index("chest")
    elif part == "neck": pick = np.isin(main, [i for i, q in enumerate(b) if q.startswith("neck")])
    else: pick = np.isin(main, [b.index("foot" + part), b.index("toes" + part)])
    return lambda t: A.at(n, t)[0][pick]
if a["flicker"] == "0":
    P = where(); T = []; w = int(a["w"]); h = w * 3 // 4
    for f in FR:
        t = (f - 1) / 30; x, y, z = V.project(P(t), t); ok = z > .3
        if not ok.any(): print("behind us:", f); continue
        k = w / (float(a["size"]) * 960 / float(np.median(z[ok]))); cx, cy = float(np.median(x[ok])), float(np.median(y[ok])); M = np.array([[k, 0, w / 2 - k * cx], [0, k, h / 2 - k * cy]]); im = cv2.imread(str(fs[f])); s = im.shape[1] / 1920; M[:, :2] /= s; T.append(label(cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC if k > s else cv2.INTER_AREA, borderValue=(60, 0, 60)), f"{f}  {t:.2f} s"))
    sheet(T, a["out"] or a["at"].replace(":", "_").replace(",", "_"))
else:
    from concurrent.futures import ThreadPoolExecutor
    W = 960; cv2.setNumThreads(2); read = lambda f: cv2.resize(cv2.imread(str(fs[f])), (W, 540), interpolation=cv2.INTER_AREA).astype(np.float32); yy, xx = np.mgrid[0:540, 0:W].astype(np.float32)
    def over(A, B):
        """B brought over to A."""
        q = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); fl = q.calc(cv2.cvtColor(A.astype(np.uint8), cv2.COLOR_BGR2GRAY), cv2.cvtColor(B.astype(np.uint8), cv2.COLOR_BGR2GRAY), None); return cv2.remap(B, xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    def one(f):
        if f - 1 not in fs or f + 1 not in fs: return None
        A, B, C = read(f), read(f - 1), read(f + 1); b, c = over(A, B), over(A, C); g = lambda X: cv2.GaussianBlur(X.mean(2), (0, 0), 3); u, v = g(A) - g(b), g(A) - g(c); both = np.where(np.sign(u) == np.sign(v), np.sign(u) * np.minimum(abs(u), abs(v)), 0); both[:12], both[-12:], both[:, :12], both[:, -12:] = 0, 0, 0, 0; i = np.unravel_index(abs(both).argmax(), both.shape); return f, float(both[i]), i[1] * 2, i[0] * 2, float((abs(both) > 5).mean() * 100), float(g(A).mean()), float(np.median(both))
    with ThreadPoolExecutor(6) as p: R = [q for q in p.map(one, FR) if q]
    R.sort(key=lambda q: -abs(q[1])); print("strongest: " + "; ".join(f"{f} ({(f - 1) / 30:.2f} s) {v:+.1f} at ({x},{y})" for f, v, x, y, *_ in R[:24])); print("largest share of the picture: " + "; ".join(f"{q[0]} {q[4]:.2f} %" for q in sorted(R, key=lambda q: -q[4])[:12])); M = {q[0]: q[5] for q in R}; print("whole picture, jump of the mean: " + "; ".join(f"{f} {v:+.2f}" for v, f in sorted(((M[f] - (M[f - 1] + M[f + 1]) / 2, f) for f in M if f - 1 in M and f + 1 in M), key=lambda q: -abs(q[0]))[:6]))
