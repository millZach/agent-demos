"""The baked movement (designb/moves) in clay.   On the rented machine:
  python designb/see.py hero t0=5 t1=17 n=12          single pictures on one sheet
  ... python designb/see.py eye t0=8 t1=14 fps=24 film=1                                                                a film
Views: eye = what we see (our camera, 18 mm, slow light), hero, under, herd = a camera that stands still and sees everything at once, top = the bend of `under` from above. Blue ball: our eye. Dark lump: the runner.
Options: who=hero,under level=mid|near w=960 ss=2 sky=16 jobs=12 cols=2 out= mm= ts=9,10.5 (these moments) each=1 (one file per picture) slow=0 (all of an animal at one moment, as if light were fast) feet=0 (every point of a foot at its own moment, without feet_time.py) crop=under:toesFL:640 (only a square of so many pixels round that bone)"""
import math, os, pathlib, subprocess, sys, time
a = dict(t0="5", t1="17", n="12", fps="24", film="0", w="800", ss="2", sky="14", jobs="12", part="", out="", cols="2", who="", level="mid", mm="", at="", to="", ts="", each="0", slow="1", feet="1", crop=""); a.update(x.split("=", 1) for x in sys.argv[2:]); VIEW = sys.argv[1]; OUT = a["out"] or "see_" + VIEW
os.environ["NUMBA_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = os.environ["SL_THREADS"] = "1"; os.environ.setdefault("NUMBA_CACHE_DIR", str(pathlib.Path(__file__).resolve().parent / "cache" / "nb")); sys.dont_write_bytecode = True
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "designb"), str(ROOT / "giant"), str(ROOT), str(ROOT / "take"), str(ROOT / "src")]
W = int(a["w"]); HG = W * 9 // 16; TMP = ROOT / "designb" / "cache" / OUT; FILM = a["film"] == "1"; T = np.array([float(v) for v in a["ts"].split(",")]) if a["ts"] else np.arange(float(a["t0"]), float(a["t1"]) - 1e-6, 1 / float(a["fps"])) if FILM else np.linspace(float(a["t0"]), float(a["t1"]), int(a["n"]))
def runner(t):
    """Runs along y = 24, 12 m/s, at x = .3 when t = 14."""
    return np.array([.3 + 12 * (t - 14), 24, -5.0])
def work(part, jobs):
    import cv2, clay, quick, path, cast_new as C, reacher; clay.Baked.ONE = a["feet"] == "1"
    names = a["who"].split(",") if a["who"] else dict(hero=["hero"], under=["under"], top=["under"], eye=["hero", "under"], herd=["bank", "calf"])[VIEW]; G = [clay.Baked(n, a["level"]) for n in names]; still = None; ground = lambda x, y: C.ground(x, y); t0 = time.time()
    if VIEW in ("hero", "eye"): lx, ly = C.LEAF["at"]; LV, LF, LC = reacher.leaf((0, 0, 0), 258 - 115); LZ = C.ground(lx, ly) - .02; hh = math.radians(C.GIANTS["hero"]["at"][2])
    for i in range(part, len(T), jobs):
        t = float(T[i]); eye = None
        if VIEW == "eye":
            M = path.matrix(t); eye = M[:3, 3]; mm = float(a["mm"] or 18); cam = dict(o=eye, R=np.stack([M[:3, 0], M[:3, 1], -M[:3, 2]]), s=mm / 36 * W, w=W, h=HG, flat=False); st = clay.Stage(cam, clay.land(eye[0], eye[1] + 8, ground), quick.SUN, int(a["ss"]), int(a["sky"]))
        elif still is None:
            c = dict(hero=((6.6, 15.4, -3.6), (-3.9, 16.6, -1.5), 24), under=((-2.6, 12.6, -3.3), (6.4, 17.2, -2.7), 24), herd=((3, 29, -3.0), (-9, 59, -2.0), 40), top=((7, 17, 0), None, 0))[VIEW]; at = tuple(float(v) for v in a["at"].split(",")) if a["at"] else c[0]; to = tuple(float(v) for v in a["to"].split(",")) if a["to"] else c[1]
            cam = quick.ortho(c[0], (0, 0, -1), 15, W, HG) if VIEW == "top" else quick.camera(at, to, float(a["mm"] or c[2]), W, HG); still = clay.Stage(cam, clay.land(*(to or c[0])[:2], ground), clay.light(cam) if VIEW != "top" else quick.SUN, int(a["ss"]), int(a["sky"])); st = still
        if eye is not None and a["slow"] == "0": ms = [m for g in G for m in g.meshes(t - np.linalg.norm(g.bone("chest", (0, 1.7, 1.5), t - 1.2) - eye) / 4)]
        else: ms = [m for g in G for m in g.meshes(t, eye)]
        if VIEW in ("hero", "eye"):
            h = G[names.index("hero")] if "hero" in names else None
            if h: te = t - (np.linalg.norm(np.array([lx, ly, 2]) - eye) / 4 if eye is not None else 0); p = lambda late: -float(h.drive("pull_y", te - late)); V = clay.bend(LV @ np.array([[math.cos(hh), -math.sin(hh), 0], [math.sin(hh), math.cos(hh), 0], [0, 0, 1]]) if False else LV, 8.1, lambda q: 0.0); d = np.clip(LV[:, 2] / 8.1, 0, 1.4); d = p(0) * np.where(d < 1, d ** 2.1, 1 + 1.7 * (d - 1)); V = LV - d[:, None] * np.array([math.sin(hh), math.cos(hh), 0]) - np.array([0, 0, 1]) * (.5 * d ** 2 / 3)[:, None]; ms.append((V + (lx, ly, LZ), LF, LC))
        if VIEW != "eye" and VIEW != "herd": E = path.eye(t)[0]; b, f, _ = reacher.ball(E, .13, 14); ms.append((b, f, np.tile([[.05, .12, .55]], (len(b), 1))))
        r = runner(t)
        if eye is not None: q = np.linspace(t - 9, t, 1800); x = np.array([runner(v) for v in q]); s = np.abs(q + np.linalg.norm(x - eye, axis=1) / 4 - t); r = runner(q[int(np.argmin(s))]) if s.min() < .02 else r + (0, 0, -90)
        if abs(r[0]) < 14: b, f, _ = reacher.ball(np.zeros(3), 1.0, 14); ms.append((b * (1.3, .4, .7) + r, f, .03))
        im = st.shoot(ms)
        if a["crop"]:
            g, bone, size = a["crop"].split(":"); g, n = G[names.index(g)], int(size); te = t
            for _ in range(8): p = g.bone(bone, g.B.R.rig.b[bone]["head"], te); te = t - np.linalg.norm(p - cam["o"]) / 4 if eye is not None else t
            q = cam["R"] @ (p - cam["o"]); x, y = (int(np.clip(v, 0, m - n)) for v, m in ((W / 2 + cam["s"] * q[0] / q[2] - n / 2, W), (HG / 2 - cam["s"] * q[1] / q[2] - n / 2, HG))); im = im[y:y + n, x:x + n].copy()
        cv2.putText(im, f"t {t:.2f}" if VIEW == "eye" else f"te {t:.2f}", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, .8, (40, 38, 38), 2, cv2.LINE_AA); cv2.imwrite(str(TMP / f"{i:04d}.png"), im[..., ::-1])
        if part == 0 and i // jobs in (0, 2): print(f"picture {i} of {len(T)}, {time.time() - t0:.1f} s", flush=True)
if __name__ == "__main__":
    if a["part"]: work(int(a["part"]), int(a["jobs"])); sys.exit()
    import shutil, cv2
    t = time.time(); shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir(parents=True); J = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], f"part={i}"]) for i in range(min(int(a["jobs"]), len(T)))]; bad = [j.wait() for j in J]
    if any(bad): sys.exit(f"stopped: {bad}")
    o = ROOT / "look" / "design" / f"{OUT}.jpg"; c = int(a["cols"])
    if a["each"] == "1": [cv2.imwrite(str(o.with_name(f"{OUT}_{T[i]:05.2f}.jpg")), cv2.imread(str(TMP / f"{i:04d}.png")), [cv2.IMWRITE_JPEG_QUALITY, 90]) for i in range(len(T))]; print("ready", len(T), "pictures", f"{time.time() - t:.0f} s"); sys.exit()
    I = range(len(T)) if not FILM else np.linspace(0, len(T) - 1, int(a["n"])).round().astype(int); L = [np.pad(cv2.imread(str(TMP / f"{i:04d}.png")), ((0, 5), (0, 5), (0, 0)), constant_values=255) for i in I]; cv2.imwrite(str(o), np.vstack([np.hstack(L[k:k + c]) for k in range(0, len(L) - len(L) % c, c)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    if FILM: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", a["fps"], "-i", str(TMP / "%04d.png"), "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(o.with_suffix(".mp4"))], check=True)
    print("ready", o.name, len(T), "pictures", f"{time.time() - t:.0f} s")
