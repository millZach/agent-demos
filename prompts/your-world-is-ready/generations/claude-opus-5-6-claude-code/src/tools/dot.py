"""dot.py <folder in> <folder out> [mp4 out]
Puts the pointer of the next maker (the moth's point of light, which the cat hunts) on the finished jpg pictures of the woman's clip.
In the film this is done by film/join.py on the linear pictures; this is the same place, size and shape for a clip of jpg pictures."""
import glob, os, shutil, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from common import film, post
a, b = sys.argv[1:3]
os.makedirs(b, exist_ok=True)
FS = sorted(glob.glob(a + "/f*.jpg"))
step = (int(os.path.basename(FS[1])[1:6]) - int(os.path.basename(FS[0])[1:6]))
n = 0
for p in FS:
    k = int(os.path.basename(p)[1:6]); t = k / 60; o = f"{b}/{os.path.basename(p)}"
    sp = []
    im = Image.open(p).convert("RGB"); W, H = im.size
    one = W / film.LAPTOP["moth"]["clip"] * film.OVER
    for d in np.linspace(-.25, .25, 5) * step / 60:
        q = post.pointer("moth", t + d)
        if q is not None: sp.append((W / 2 + q[0] * one, H / 2 - q[1] * one))
    if not sp:
        shutil.copy(p, o); continue
    r = post.GLOW * post.scale("moth") * one
    x = np.asarray(im, np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]
    D = [np.hypot(xx + .5 - u, yy + .5 - v) / r for u, v in sp]
    g = sum(post.glow(q, .18) for q in D) / len(sp)
    lin = x ** 2.2
    lin = lin + post.cast(D[len(D) // 2], lin)                   # it lights what lies around it
    add = g[..., None] * np.array(post.GLOW_COL, np.float32)
    lin = 1 - (1 - lin) * np.exp(-add * .55)                    # added light, bending softly into white like the film's tone curve
    Image.fromarray((np.clip(lin, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)).save(o, quality=95, subsampling=0)
    n += 1
print(len(FS), "pictures,", n, "with the dot")
if len(sys.argv) > 3:
    L = b + "/list.txt"
    open(L, "w").writelines(f"file '{os.path.basename(p)}'\nduration {step / 60:.6f}\n" for p in FS)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", L, "-vf", "format=yuv420p", "-r", str(60 // step), "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-movflags", "+faststart", sys.argv[3]])
    print(sys.argv[3], os.path.getsize(sys.argv[3]) // 1024, "kB")
