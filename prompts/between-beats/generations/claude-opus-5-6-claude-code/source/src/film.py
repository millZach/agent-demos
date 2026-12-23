"""Joins the places into film frames and finishes them. Project Python on the farm, no Blender:
  py/bin/python src/film.py 432-576:4 --raw out/r1 --jpg --out look/join/pore                 pictures of a join
  py/bin/python src/film.py 0-2999 --raw out/final --out out/done --jobs 16                    the film (png)
  py/bin/python src/film.py 432-576:2 --raw out/r1 --jpg --out out/clip --mp4 look/join/pore.mp4 --fps 30
raw/<place>/<frame>.exr holds each place's light with alpha. Outer places lie over inner ones: what is transparent in the outer place shows the inner place."""
import argparse, functools, math, os, subprocess, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zoom

J = {k: (round(v["a"] * 60), round(v["b"] * 60)) for k, v in zoom.JOINS.items()}
# place, first and last film frame, outermost first. Where two overlap, the first lies over the second. skin is empty from 557 on, cell from 1402 on (both measured), so they end before their join does; atom is covered until 1884
FACE = (262, 284)                                              # person to skin: both show the same cheek, a short soft change between two equal pictures
PLACES = [("person", 0, FACE[1]), ("skin", FACE[0], 558), ("blood", J["pore"][0], J["cup"][1]), ("cell", J["cup"][0], 1404), ("dna", J["gate"][0], J["cloud"][1]), ("atom", 1880, 2230), ("core", 2130, 2700)]
RETURN = 2751                                                  # from here on the way out shows the person as she is after the third of a second. Until 2750 the camera is still below her skin (0.02 to 0.14 mm away): there the way in, backwards, goes on through the capillary and the pore. Her own scene is dark in there


def cheek(t):
    """The skin's own scene has no soft lamp from the front as hers has: 6.5 % less light on the same cheek (measured at 268). Made up for here and gone by 390, with the law of skin/patch.py tone(t)."""
    u = min(max(math.log(zoom.width(t) * 1e3 / 9.0) / math.log(48.0 / 9.0), 0), 1); return 1 + .065 * u * u * (3 - 2 * u)


GAIN = {"skin": cheek}                                         # place: function of t, factor on its light, to match neighbours

# The cell's own haze lay over it like a thin grey-pink veil. Not quite half of it is taken away here (measured on the rough film: the light of its darkest twentieth, frame by frame), the rest is lifted so that the picture stays as bright as before. Fixed numbers that change slowly, never measured in the picture itself: that would flicker
HAZE = {"cell": dict(f=[984, 1030, 1070, 1110, 1180, 1270, 1340, 1404], r=[0, .020, .026, .023, .029, .037, .037, .030], g=[0, .010, .0135, .012, .0155, .0187, .0185, .017], b=[0, .009, .0125, .011, .0132, .0149, .0147, .013], up=[1, 1.071, 1.098, 1.091, 1.121, 1.171, 1.141, 1.097])}


def clear(x, n, f):
    h = HAZE[n]; v = np.array([np.interp(f, h["f"], h[c]) for c in "rgb"], np.float32); x[..., :3] = np.maximum(x[..., :3] - v * x[..., 3:4], 0) * np.float32(np.interp(f, h["f"], h["up"])); return x


FOLD = float(os.environ.get("FOLD", .45))                      # how much longer the bright folds of the mist hold on when it parts

HOLE = ([31.35, 31.55, 31.8, 32.07, 32.3, 32.5, 32.64], [-.98, -.82, -.50, -.14, .16, .44, .68])          # when, and how far from the middle, the mist is open. Through before 1961: there we enter the ball of fog and its haze goes out in one picture

def cloud(x, t):
    """What is left of the dna place while its mist parts over the atom (from 31.4 s on). Cut into the finished picture: cut into every veil on its own (as it was first), the dark behind the half open veils showed as a dark ring."""
    if t < HOLE[0][0]:
        return 1.0
    h, w = x.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = np.hypot(xx + .5 - w / 2, yy + .5 - h / 2) / (w / 2) * 18 / zoom.lens(t); hole = np.interp(t, *HOLE); soft = .9 - .47 * zoom.smooth(31.6, 32.4, t)
    if FOLD:
        l = cv2.GaussianBlur(np.minimum(x[..., 1], 2), (0, 0), .010 * w); r = r + FOLD * np.clip(l / (cv2.GaussianBlur(l, (0, 0), .11 * w) + 1e-4) - 1, -.5, .5) * min(1, max(0, (HOLE[0][-1] - t) / .36))
    u = np.clip((r - hole) / soft, 0, 1); return (u * u * u * (u * (u * 6 - 15) + 10))[..., None]


CUT = {"dna": cloud}


def layers(f):
    return [("person", f)] if f >= RETURN else [(n, f) for n, a, b in PLACES if a <= f <= b]


@functools.lru_cache(1)
def tone():
    import PyOpenColorIO as o
    c = o.Config.CreateFromFile(os.environ.get("OCIO_FILE", "/root/blender-5.2.1-linux-x64/5.2/datafiles/colormanagement/config.ocio"))
    t = o.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view="AgX"); v = o.LegacyViewingPipeline(); v.setDisplayViewTransform(t); v.setLooksOverrideEnabled(True); v.setLooksOverride("AgX - Medium High Contrast")
    return v.getProcessor(c, c.getCurrentContext()).getDefaultCPUProcessor()


def read(path):
    import OpenEXR
    with OpenEXR.File(path) as f:
        c = f.channels(); x = c["RGBA"].pixels if "RGBA" in c else c["RGB"].pixels; x = np.nan_to_num(x.astype(np.float32), posinf=100, neginf=0); return x if x.shape[2] == 4 else np.dstack([x, np.ones(x.shape[:2], np.float32)])


def calm(a):
    """The denoiser cleans the light but not the alpha: where the edge of an opening is soft, its grain is smoothed here. Sharp edges stay as they are."""
    if a.min() > .999 or a.max() < .001:
        return a
    out = a
    for s in (1.6, 4.0, 9.0):                                  # the softer the edge, the wider the smoothing
        s = s * a.shape[1] / 2560 + .35; b = cv2.GaussianBlur(a, (0, 0), s); g = np.hypot(cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3)) / 8 * s
        w = np.clip(1.6 - g / .10, 0, 1) * np.clip(24 * b * (1 - b), 0, 1); out = out + (b - out) * w
    return out


STEPS = [("blood", 599, 24), ("blood", 735, 24)]               # place, picture at which it switches something off or on, over how many pictures before it the change of light is spread. Found with tools/steps.py


@functools.lru_cache(4)
def switched(n, F, raw):
    """How much brighter or darker every region gets in the one picture F, beyond what it does anyway (natural logarithm). None while pictures are missing."""
    ps = [f"{raw}/{n}/{k:04d}.exr" for k in range(F - 3, F + 3)]
    if not all(os.path.exists(p) for p in ps):
        return None
    L = [np.log(cv2.GaussianBlur(cv2.resize(read(p)[..., :3], (320, 180), interpolation=cv2.INTER_AREA), (0, 0), 6) + .002) for p in ps]; d = [b - a for a, b in zip(L, L[1:])]
    return np.clip(cv2.GaussianBlur(d[2] - (d[0] + d[1] + d[3] + d[4]) / 4, (0, 0), 3), -.15, .15)


def even(x, n, k, raw):
    """A thing that is switched off takes its light with it in one picture. Here the light goes slowly before."""
    for m, F, long in STEPS:
        if m == n and F - long < k < F:
            s = switched(n, F, raw)
            if s is not None:
                x[..., :3] *= np.exp(zoom.smooth(F - long, F, k) * cv2.resize(s, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_CUBIC))
    return x


def linear(f, raw, miss=None, soft=True):
    """The joined picture before the tone curve, or None. soft=False leaves out calm(), which takes longest."""
    out = None
    for n, k in layers(f):
        p = f"{raw}/{n}/{k:04d}.exr"
        if not os.path.exists(p):
            if miss is not None:
                miss.append(f"{n} {k}")
            continue
        x = even(read(p), n, k, raw); g = GAIN[n](k / 60) if n in GAIN else 1.0; x[..., :3] *= g; x[..., 3] = calm(x[..., 3]) if soft else x[..., 3]
        if n in HAZE:
            x = clear(x, n, k)
        if n in CUT:
            x *= CUT[n](x, k / 60)
        if n == "person" and FACE[0] <= k <= FACE[1] and os.path.exists(f"{raw}/skin/{k:04d}.exr"):
            x *= 1 - zoom.smooth(FACE[0], FACE[1], k)
        out = x if out is None else out + x * (1 - out[..., 3:4])
        if out[..., 3].min() > .999:
            break
    return None if out is None else out[..., :3]


def light(x):
    return float((np.minimum(x, 2) @ np.array([.2126, .7152, .0722], np.float32)).mean()) + 1e-4


@functools.lru_cache(2)
def ends(raw):
    """Brightness at the bottom and of her face: the way back climbs evenly from one to the other."""
    a, b = linear(2700, raw), next((x for x in (linear(k, raw) for k in range(RETURN, RETURN + 6)) if x is not None), None); return (light(a) if a is not None else .03), (light(b) if b is not None else .12)


def nearer(x, k, h):
    """Picture k as the lens would see it h pictures later: closer, so larger round the middle, and turned a little. Exact for what lies as far away as the target."""
    g, w = x.shape[:2]; a, b = k / 60, (k + h) / 60; m = cv2.getRotationMatrix2D((w / 2 - .5, g / 2 - .5), zoom._where(a)[2] - zoom._where(b)[2], zoom.width(a) / zoom.width(b)); return cv2.warpAffine(x, m, (w, g), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def between(x, y, k, h):
    """The moment half way between picture k (x) and the one h later (y): the zoom, and on top of it what every point moves by itself."""
    g, w = x.shape[:2]; small = lambda p: ((cv2.resize(np.minimum(p, 1), (640, 360), interpolation=cv2.INTER_AREA) @ np.array([.2126, .7152, .0722], np.float32)) ** .45 * 255).astype(np.uint8)
    v = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST).calc(small(y), small(nearer(x, k, h)), None); v = cv2.resize(cv2.GaussianBlur(v, (0, 0), 2), (w, g)) * np.float32(w / 640 / 2)
    yy, xx = np.mgrid[0:g, 0:w].astype(np.float32); return cv2.remap(nearer(x, k, h / 2), xx + v[..., 0], yy + v[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def snap(f, raw, step, miss):
    """The way back: the way in, backwards and very fast, every picture the mean of all the moments it passes, brought to an evenly rising brightness so that nothing flashes. On the way in the lens was open for only half of the time: the moments between are filled in, or a fine line shows as a comb when the film is stopped here."""
    a, b = zoom.back((f + .5 * step) / 60) * 60, zoom.back((f - .5 * step) / 60) * 60; ks = [k for k in range(math.ceil(a), math.floor(b) + 1) if k % step == 0] or [round((a + b) / 2 / step) * step]; acc = last = None; n = 0; lo, hi = ends(raw); want = lo * (hi / lo) ** zoom.smooth(2700, RETURN, f)
    for k in ks:
        x = linear(k, raw, miss, soft=len(ks) < 12)
        if x is None:
            last = None; continue
        x = np.minimum(x, 8) * np.float32(min(4, max(.25, want / light(x)))); new = [x] if last is None else [between(last, x, k - step, step), x]; last = x
        for y in new:
            acc = y.copy() if acc is None else acc + y; n += 1
    return None if acc is None else acc / n


def veil(x, k):
    """What a real lens does with bright light: a faint wide glow, no flares, no stars."""
    h, w = x.shape[:2]; s = cv2.resize(np.minimum(x, 16), (w // 4, h // 4), interpolation=cv2.INTER_AREA); u = w / 2560
    a = cv2.GaussianBlur(s, (0, 0), 3.0 * u); b = cv2.GaussianBlur(s, (0, 0), 14 * u); c = cv2.GaussianBlur(cv2.resize(s, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (0, 0), 16 * u)
    g = .45 * a + .33 * b + .22 * cv2.resize(c, (w // 4, h // 4)); return x * (1 - k) + k * cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)


def finish(x, f):
    h, w = x.shape[:2]; x = veil(np.maximum(x, 0), .05); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r2 = ((xx - w / 2) ** 2 + (yy - h / 2) ** 2) / (w * w / 4 + h * h / 4); x = x * (1 - .20 * r2 ** 1.4)[..., None]                 # the corners of any real lens are a little darker
    x = np.ascontiguousarray(x.astype(np.float32)); tone().applyRGB(x); g = np.random.default_rng(90000 + f).standard_normal((h, w), np.float32); g = cv2.GaussianBlur(g, (0, 0), .55 * w / 2560 + .05) * 1.75; l = np.clip(x[..., 1], 0, 1)
    return x + (g * 1.8 / 255 * (4 * l * (1 - l) + .06) ** .6)[..., None]


def one(job):
    f, a = job; dst = f"{a.out}/{f:04d}.{'jpg' if a.jpg else 'png'}"; miss = []
    if os.path.exists(dst) and not a.force:
        return None
    if a.ready and (2700 < f < RETURN or any(not os.path.exists(f"{a.raw}/{n}/{k:04d}.exr") for n, k in layers(f))):
        return None
    x = snap(f, a.raw, a.step, miss) if 2700 < f < RETURN else linear(f, a.raw, miss)
    if x is None:
        return f"{f} missing"
    y = np.clip(finish(x, f) * 255 + np.random.default_rng(f).random(x.shape[:2], np.float32)[..., None], 0, 255).astype(np.uint8)[..., ::-1]; tmp = f"{a.out}/.{f:04d}.{os.getpid()}.{'jpg' if a.jpg else 'png'}"
    cv2.imwrite(tmp, y, [cv2.IMWRITE_JPEG_QUALITY, 94] if a.jpg else [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(tmp, dst); return f"{f}: no {', '.join(miss[:3])}" if miss else None


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("frames"); p.add_argument("--raw", default="out/final"); p.add_argument("--out", default="out/done"); p.add_argument("--jobs", type=int, default=4); p.add_argument("--jpg", action="store_true"); p.add_argument("--force", action="store_true"); p.add_argument("--ready", action="store_true", help="only pictures whose places are all drawn already, for joining beside the drawing; the way back is left for the end")
    p.add_argument("--mp4"); p.add_argument("--fps", type=int, default=60); p.add_argument("--sound"); a = p.parse_args(); fr = []; a.step = 1
    for bit in a.frames.split(","):
        r, _, s = bit.partition(":"); lo, _, hi = r.partition("-"); fr += range(int(lo), int(hi or lo) + 1, int(s or 1)); a.step = max(a.step, int(s or 1))
    os.makedirs(a.out, exist_ok=True); cv2.setNumThreads(1); jobs = [(f, a) for f in fr]
    if a.jobs > 1:
        import multiprocessing as mp
        with mp.Pool(a.jobs) as pool:
            res = [r for r in pool.imap_unordered(one, jobs, chunksize=1) if r]
    else:
        res = [r for r in map(one, jobs) if r]
    print(f"finished {len(jobs)}, with remarks {len(res)}:", *(sorted(res)[:12]))
    if a.mp4:
        e = "jpg" if a.jpg else "png"; lst = f"{a.out}/list.txt"; open(lst, "w").write("".join(f"file '{f:04d}.{e}'\nduration {1 / a.fps:.6f}\n" for f in fr if os.path.exists(f"{a.out}/{f:04d}.{e}"))); os.makedirs(os.path.dirname(a.mp4) or ".", exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, *(["-i", a.sound, "-c:a", "aac", "-b:a", "256k", "-shortest"] if a.sound else []), "-r", str(a.fps), "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", a.mp4], check=True); print("wrote", a.mp4)
