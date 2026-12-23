"""Clay films of the movement, on the giants builder's own body (giant/cache/body_mid.npz) with its bone weights.   On the rented machine:
  python designb/film.py walk            -> look/design/walk.mp4, walk_strip.jpg
  python designb/film.py lift out=feed   -> look/design/feed.mp4, feed_strip.jpg
Options: t0= t1= (its own time)  fps=30  w=960  ss=2  sky=16  jobs=4  threads=3  strip=8  view=side|front|near"""
import math, os, pathlib, subprocess, sys, time
a = dict(t0="", t1="", fps="30", w="960", ss="2", sky="16", jobs="12", threads="1", strip="8", view="side", out="", part="", film="1", level="mid"); a.update(x.split("=", 1) for x in sys.argv[2:]); KIND = sys.argv[1]; OUT = a["out"] or KIND
os.environ["NUMBA_NUM_THREADS"] = os.environ["SL_THREADS"] = a["threads"]; os.environ.setdefault("NUMBA_CACHE_DIR", str(pathlib.Path(__file__).resolve().parent / "cache" / "nb")); sys.dont_write_bytecode = True
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "designb"), str(ROOT / "giant"), str(ROOT)]
from clay import hills, land, Stage, Body, bend, light
SPAN = dict(walk=(2.0, 6.0), feed=(.25, 4.25), lift=(-5.5, 3.5), graze=(0, 5)); T0, T1 = float(a["t0"] or SPAN[KIND][0]), float(a["t1"] or SPAN[KIND][1]); FPS = float(a["fps"]); W = int(a["w"]); HG = W * 9 // 16; TMP = ROOT / "designb" / "cache" / f"film_{OUT}"
def strip(P, L, seed=0, flat=0.0):
    """The strip of leaf between its lips."""
    import reacher
    return reacher.torn(P, L) if L > .12 else []
def frame(kind, te, B, still):
    import gait, quick
    R = B.R; tall = []
    if kind == "walk": P = gait.walk(R, te, still["way"])
    else: P = getattr(gait, kind)(R, te)
    M = B.meshes(P)
    if kind in ("lift", "feed"):
        s = P.soft; V, F, c = still["leaf"]; at = gait.mover(R).strip_at(0); M.append((bend(V + (still["stalk"][0], still["stalk"][1], 0), float(at[2]), lambda late: s["pull"] if late == 0 else getattr(gait, kind)(R, te - late).soft["pull"]), F, c)); q = s["strip"]
        if q and q["number"] >= 0 and q["hold"] > .5 and q["eaten"] < .93: M += strip(P, 1.35 * (1 - q["eaten"]))
    return P, M
def view(kind, still, quick):
    k = a["view"]
    if kind == "walk":
        import gait; w = still["way"]; u = w.start + gait.Mover.stride * w.size * (T0 + T1) / 2 / gait.Mover.period; x, y, h = w.at(u); h = math.radians(h); f, r = np.array([math.sin(h), math.cos(h), 0]), np.array([math.cos(h), -math.sin(h), 0]); c = np.array([x, y, 0]) + f * 1.0
        if k == "side": return quick.camera(c + r * 17.5 + f * 4.2 + (0, 0, 2.7), c + (0, 0, 4.25), 32, W, HG)
        if k == "front": return quick.camera(c + r * 7.0 + f * 17.0 + (0, 0, 2.7), c + (0, 0, 4.2), 32, W, HG)
        return quick.camera(c + r * 7.5 + f * 4.0 + (0, 0, 2.2), c + f * .8 + (0, 0, 1.9), 30, W, HG)
    if k == "side": return quick.camera((19.0, 7.4, 2.6), (0, 2.55, 4.6), 32, W, HG)
    if k == "front": return quick.camera((14.5, 14.0, 2.7), (0, 2.6, 4.6), 32, W, HG)
    return quick.camera((6.4, 8.8, 7.2), (0, 3.9, 7.1), 38, W, HG)
def work(part, jobs):
    """Every jobs-th picture."""
    import quick, gait, cv2
    B = Body(a["level"]); still = {}; h = hills if KIND == "walk" else (lambda x, y: 0 * x)
    if KIND == "walk": still["way"] = gait.Way([(0, 0), (3, 12), (0, 26), (-9, 40)], hills, 1.0, 8.0); G = land(2, 24, h)
    else:
        import reacher; at = gait.mover(B.R).strip_at(0); still["stalk"] = (0.0, 5.45); still["leaf"] = reacher.leaf((0, 0, 0), float(a.get("turn", 258))); G = land(0, 2, h)
    cam = view(KIND, still, quick); stage = Stage(cam, G, light(cam), int(a["ss"]), int(a["sky"])); n = int(round((T1 - T0) * FPS)); TMP.mkdir(parents=True, exist_ok=True); t0 = time.time()
    for i in range(part, n, jobs):
        P, M = frame(KIND, T0 + i / FPS, B, still); im = stage.shoot(M); cv2.imwrite(str(TMP / f"{i:04d}.png"), im[..., ::-1])
        if part == 0 and i // jobs in (0, 2): print(f"picture {i} of {n}, {time.time() - t0:.1f} s", flush=True)
def finish():
    import cv2
    n = int(round((T1 - T0) * FPS)); (ROOT / "look" / "design").mkdir(parents=True, exist_ok=True); o = ROOT / "look" / "design" / f"{OUT}.mp4"
    if a["film"] == "1": subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(TMP / "%04d.png"), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(o)], check=True)
    k = int(a["strip"]); idx = np.linspace(0, n - 1, k).round().astype(int); ims = []
    for i in idx: im = cv2.imread(str(TMP / f"{i:04d}.png")); s = 800 / im.shape[1]; im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s != 1 else im; cv2.putText(im, f"{T0 + i / FPS:+.2f} s", (16, 38), cv2.FONT_HERSHEY_SIMPLEX, .95, (40, 38, 38), 2, cv2.LINE_AA); ims.append(np.pad(im, ((0, 6), (0, 6), (0, 0)), constant_values=255))
    cols = 2 if k <= 8 else 3; cv2.imwrite(str(o.with_name(f"{OUT}_strip.jpg")), np.vstack([np.hstack(ims[r:r + cols]) for r in range(0, len(ims) - len(ims) % cols, cols)]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print("ready", o.name, n, "pictures")
if __name__ == "__main__":
    if a["part"]: work(int(a["part"]), int(a["jobs"])); sys.exit()
    t = time.time(); import shutil; shutil.rmtree(TMP, ignore_errors=True); J = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], f"part={i}"]) for i in range(int(a["jobs"]))]; bad = [j.wait() for j in J]
    if any(bad): sys.exit(f"stopped: {bad}")
    finish(); print(f"{time.time() - t:.0f} s")
