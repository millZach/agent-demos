"""Is a picture the same whatever batch it is drawn in? Every place loads only what its run needs; this draws a picture alone, and again in a run with another picture that makes it load other things, and compares them.
  py/bin/python tools/seam.py [blood cell dna skin person] [--res 320x180 --spp 8]        lists every pair with its difference (0 to 255, after the tone curve); works without a card too, one Blender at a time
Same seed, same samples: equal scenes give equal pictures, so anything above about .5 is a real difference."""
import argparse, os, subprocess, sys, time
import cv2
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE); sys.path.insert(0, "src"); import film
# place: (picture, the other one in the run)
PAIRS = dict(blood=[(900, 540), (600, 596), (862, 850), (740, 700), (1040, 900)], cell=[(1131, 1125), (1345, 1200), (1300, 1100)], dna=[(1492, 1480), (1645, 1600), (1660, 1500), (1638, 1700), (1720, 1690), (1800, 1850), (1845, 1700)], skin=[(440, 270), (540, 440)], person=[(148, 152), (292, 280), (2778, 2770), (2900, 2745)])
p = argparse.ArgumentParser(); p.add_argument("places", nargs="*"); p.add_argument("--res", default="320x180"); p.add_argument("--spp", default="8"); a = p.parse_args(); env = dict(os.environ, PATH=f"{HERE}/tools:" + os.environ["PATH"], WHO="beats-seam", PYTHONUNBUFFERED="1"); os.makedirs("logs", exist_ok=True); bad = 0


def draw(n, frames, out):
    with open(f"logs/seam_{n}.log", "a") as log:
        subprocess.run(["tools/b", "src/render.py", "--", n, ",".join(map(str, sorted(frames))), "--res", a.res, "--spp", a.spp, "--exr", "--out", f"out/seam/{n}/{out}", "--force"], env=env, stdout=log, stderr=subprocess.STDOUT)


def show(path):
    x = film.read(path); y = np.ascontiguousarray(x[..., :3].astype(np.float32)); film.tone().applyRGB(y); return np.clip(y, 0, 1) * 255 * np.clip(x[..., 3:], 0, 1)


for n in a.places or list(PAIRS):
    for f, g in PAIRS[n]:
        t = time.time(); draw(n, [f], "alone"); draw(n, [f, g], f"with{g}"); q = [f"out/seam/{n}/{d}/{f:04d}.exr" for d in ("alone", f"with{g}")]
        if not all(map(os.path.exists, q)):
            print(f"{n} {f}: NO PICTURE, see logs/seam_{n}.log", flush=True); bad += 1; continue
        x, y = map(show, q); d = np.abs(x - y); big = float(cv2.GaussianBlur(d.max(-1), (0, 0), 3).max()); worse = d.mean() > .5 or big > 6; bad += worse
        print(f"{n} {f}: alone {x.mean():.1f}, in a run with {g} {y.mean():.1f}, apart by {d.mean():.2f}, worst spot {big:.0f}{'   <- NOT THE SAME' if worse else '   same'}   ({time.time() - t:.0f} s)", flush=True)
        if worse:
            cv2.imwrite(f"out/seam/{n}_{f}.jpg", np.hstack([x, y, np.clip(d * 4, 0, 255)])[..., ::-1])
print("all the same" if not bad else f"{bad} NOT the same"); sys.exit(bool(bad))
