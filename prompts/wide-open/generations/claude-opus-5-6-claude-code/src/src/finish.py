"""From raw light to finished picture. Runs with the project's own Python on the farm, no Blender. Frames are FILM frames (src/film.py says which part shows them, under which number):
  py/bin/python src/finish.py 0-4759 --raw out/final --out out/done --jobs 12        film frames (exr) to png
  py/bin/python src/finish.py 1670-1700:5 --jpg --raw out/rough                      for looking
Adds the gentle veil of a real eye, the small sun on the first drop, the tone curve (the same AgX that Blender shows) and, until 29 s, the black bars that turn out to be eyelids."""
import argparse, functools, math, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from clock import smooth, smoother, BEAT, pulse

# middle (s), half width before and after (s), strength, colour of the light
SWELLS = [(28.35, .42, .95, .8, (1.0, .36, .045))]                 # on the drop a small sun rises in the heart of the opening roof and fades as we go up through it. It grows and goes, it does not flash
WIDE = 2.39


@functools.lru_cache(1)
def tone():
    """Blender's own colour settings as a fast table."""
    import PyOpenColorIO as o
    c = o.Config.CreateFromFile(os.environ.get("OCIO_FILE", "/root/blender-5.2.1-linux-x64/5.2/datafiles/colormanagement/config.ocio"))
    t = o.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view="AgX"); v = o.LegacyViewingPipeline(); v.setDisplayViewTransform(t); v.setLooksOverrideEnabled(True); v.setLooksOverride("AgX - Medium High Contrast")
    return v.getProcessor(c, c.getCurrentContext()).getDefaultCPUProcessor()


def read(path):
    if path.endswith(".exr"):
        import OpenEXR
        with OpenEXR.File(path) as f:
            c = f.channels(); return (c["RGB"].pixels if "RGB" in c else c["RGBA"].pixels[..., :3]).astype(np.float32)
    return cv2.imread(path)[..., ::-1].astype(np.float32) / 255


def veil(x, k):
    """What a real eye does with bright light: a faint wide glow, no flares, no star shapes."""
    h, w = x.shape[:2]; s = cv2.resize(np.minimum(x, 24), (w // 4, h // 4), interpolation=cv2.INTER_AREA); u = w / 2560
    a = cv2.GaussianBlur(s, (0, 0), 3.2 * u); b = cv2.GaussianBlur(s, (0, 0), 14 * u); c = cv2.GaussianBlur(cv2.resize(s, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (0, 0), 16 * u)
    g = .45 * a + .33 * b + .22 * cv2.resize(c, (w // 4, h // 4)); return x * (1 - k) + k * cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)


def swell(x, t):
    """The light swells for a moment: a small sun in the middle, and everything bright in the picture glows gold around itself. No fog: the picture keeps its depth and never turns white."""
    for mid, a, b, k, col in SWELLS:
        d = t - mid; v = (smoother(-a, 0, d) if d < 0 else 1 - smoother(0, b, d)) * k
        if v > 0:
            h, w = x.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = np.hypot((xx - w / 2) / w, (yy - h / 2) / w)[..., None]; col = np.array(col, np.float32)
            s = cv2.resize(np.minimum(x, 5), (w // 8, h // 8), interpolation=cv2.INTER_AREA); u = w / 8; s = .5 * cv2.GaussianBlur(s, (0, 0), .012 * u) + .5 * cv2.GaussianBlur(s, (0, 0), .045 * u); lum = cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR).mean(axis=2, keepdims=True)
            sun = np.exp(-(r / (.035 + .045 * v)) ** 2) * 1.5 + np.exp(-(r / (.09 + .12 * v)) ** 1.5) * .55 + np.exp(-(r / .36) ** 2) * .10
            much = min(1.0, .085 / (float(lum.mean()) + 1e-4))                                                               # a bright picture needs less of it
            x = np.minimum(x, 8 - 5 * v) * (1 - .12 * v) + lum * np.array([1.9, .92, .26], np.float32) * v * much + col * sun * v
    return x


def _noise(x, seed):
    r = np.random.default_rng(seed); return sum(np.sin(x * r.uniform(2, 13) + r.uniform(0, 6.28)) * r.uniform(.3, 1) for _ in range(6)) / 3


@functools.lru_cache(2)
def _lashes(w, h):
    """Upper and lower lashes as soft dark strokes, hanging from a straight edge at the middle row; far too close to our eye to be sharp."""
    out = []
    for n, long, seed in ((78, .105, 3), (52, .055, 8)):
        r = np.random.default_rng(seed); m = np.zeros((h, w), np.uint8)
        for i in range(n):
            x0 = (i + .5 + r.uniform(-.35, .35)) / n * w * 1.06 - .03 * w; k = (x0 / w - .5) * 2; ln = long * w * r.uniform(.7, 1.1) * (1 - .35 * k * k); lean = k * .75 + r.uniform(-.10, .10); p = []
            for s in np.linspace(0, 1, 14):
                p.append((x0 + ln * (lean * s + .25 * k * s * s), h / 2 + ln * (s - .42 * s * s)))
            p = np.array(p)
            for j in range(13):
                cv2.line(m, tuple(int(v * 8) for v in p[j]), tuple(int(v * 8) for v in p[j + 1]), 255, max(1, int(w / 2560 * (9 * (1 - j / 13) + 2))), cv2.LINE_AA, 3)
        out.append(cv2.GaussianBlur(m, (0, 0), w / 2560 * 7).astype(np.float32) / 255)
    return out


def lids(x, t):
    """x: linear picture. Until 24 s plain black bars. Then light gathers along their edges, they soften, curve and part: they were our eyelids all along."""
    if t > 29.15:
        return x
    h, w = x.shape[:2]; bar = (h - w / WIDE) / 2
    if t < 23.6:
        a, b = int(round(bar)), int(round(h - bar)); x = x.copy(); x[:a] = 0; x[b:] = 0; return x
    u = w / 2560; X = (np.arange(w, dtype=np.float32) + .5) / w * 2 - 1
    glow = smooth(23.6, 27.0, t) * (1 + .22 * pulse(t, 1)); soft = smooth(24.6, 26.6, t); part = .10 * smooth(25.2, 26.6, t) + .30 * smooth(26.3, 28.0, t) + .60 * smoother(27.93, 28.80, t) + .35 * smoother(28.35, 29.12, t)
    tremble = soft * (1 - smooth(27.9, 28.1, t)) * (2.2 * math.sin(2 * math.pi * 5.3 * t) * smooth(26, 27.4, t) + 1.6 * math.sin(2 * math.pi * 1.7 * t)) * u
    arch = 1 - np.abs(X) ** 2.3; corner = 60 * u * smooth(25.2, 27.2, t) * np.abs(X) ** 3
    grow = part / .40
    up = bar + corner * .9 - (arch * (.80 * bar * min(grow, 1)) if part <= .40 else arch * .80 * bar) - max(0, part - .40) / .95 * (h * .62) - tremble
    lo = h - bar - corner * .5 + (arch * (.62 * bar * min(grow, 1)) if part <= .40 else arch * .62 * bar) + max(0, part - .40) / .95 * (h * .50) + tremble * .6
    up = up + _noise(X * 1.6, 5) * 5 * u * soft; lo = lo + _noise(X * 1.3, 9) * 4 * u * soft
    y = (np.arange(h, dtype=np.float32) + .5)[:, None]; du, dl = up[None] - y, y - lo[None]; edge = (.6 + 17 * soft) * u                       # du > 0: inside the upper lid
    cover = np.maximum(1 / (1 + np.exp(-np.clip(du / edge * 2.2, -30, 30))), 1 / (1 + np.exp(-np.clip(dl / edge * 2.2, -30, 30)))); hair = np.zeros((h, w), np.float32)
    if soft > .02:
        for m, e, sg, k in ((_lashes(w, h)[0], up, 1, .80), (_lashes(w, h)[1], lo, -1, .50)):
            my = (h / 2 + (y - e[None]) * sg).astype(np.float32); mx = np.broadcast_to(np.arange(w, dtype=np.float32)[None], my.shape).copy()
            hair = np.maximum(hair, cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderValue=0) * k * soft)
    d = np.maximum(np.minimum(np.abs(du), 1e5) * (du > 0), np.maximum(dl, 0)); mean = float(np.mean(np.minimum(x[int(h * .3):int(h * .7):8, ::8], 4))); lit = .55 + .9 * min(mean, 2.0)
    vein = 1 + .34 * _noise(X * 5, 21)[None] * np.exp(-d / (70 * u)) + .16 * _noise(X * 19, 4)[None] * np.exp(-d / (40 * u))
    lid = (np.exp(-d / (24 * u))[..., None] * np.array([1.0, .52, .17], np.float32) + np.exp(-d / (85 * u))[..., None] * np.array([.42, .11, .035], np.float32)) * vein[..., None] * glow * lit
    wet = (np.exp(-((du - 4 * u) / (6 * u)) ** 2) + .6 * np.exp(-((dl - 4 * u) / (6 * u)) ** 2)) * (.55 + .45 * _noise(X * 9, 33)[None]); lid = lid + np.maximum(wet, 0)[..., None] * np.array([1.0, .80, .50], np.float32) * glow * soft * .34 * min(mean + .3, 2)
    x = x * (1 - hair[..., None]) + np.array([.055, .022, .010], np.float32) * lit * hair[..., None]                                       # lashes are dark against the light, a little warm where it shines through
    return x * (1 - cover[..., None]) + lid * cover[..., None]


def grain(y, f, k=1.5):
    """The denoiser leaves skin and sky a little too clean. A trace of brightness noise, new in every frame, as in any real recording; none in black, little in white. k = 255ths at middle grey."""
    h, w = y.shape[:2]; r = np.random.default_rng(90000 + f).standard_normal((h, w), np.float32); r = cv2.GaussianBlur(r, (0, 0), .55 * w / 2560 + .05) * 1.75; l = np.clip(y[..., 1], 0, 1); return y + (r * k / 255 * (4 * l * (1 - l)) ** .6)[..., None]


def evening(y, t):
    """Shadows of the evening room a little lighter, so that faces and wood can be read on a phone too. Gone before the lids begin to glow."""
    g = 1 + .16 * (1 - smooth(17, 23, t)); return np.maximum(y, 0) ** (1 / g) if g > 1 else y


def finish(x, t, bars=True):
    """Raw light -> picture (0 to 1). The small sun and the eyelids come AFTER the tone curve, on display light, exactly as in the rough film Zach said yes to: before the curve their gold turned into a dull pink."""
    x = np.nan_to_num(np.maximum(x, 0), posinf=100); x = veil(x, .055); y = np.ascontiguousarray(x.astype(np.float32)); tone().applyRGB(y)
    if 23.5 < t < 29.4:
        d = swell(np.clip(y, 0, 1) ** 2.2, t); y = (np.maximum(lids(d, t) if bars else d, 0)) ** (1 / 2.2)
    elif bars:
        y = lids(y, t)
    return grain(evening(y, t), round(t * 60))


def one(job):
    f, a = job; name = f"{f:04d}"; w = film.mix(f)

    def raw(part, own):
        return next((q for q in (f"{a.raw}/{part}/{own:04d}.{e}" for e in ("exr", "png", "jpg")) if os.path.exists(q)), None)
    have = [q for q in (raw(*x) for x in film.at(f)) if q]; src = have[0] if have else None; other = have[1] if len(have) > 1 else None
    dst = f"{a.out}/{name}.{'jpg' if a.jpg else 'png'}"
    if src is None:
        return f"{f} missing"
    if os.path.exists(dst) and not a.force and os.path.getmtime(dst) > max(os.path.getmtime(q) for q in (src, other) if q):
        return None
    x = read(src); t = f / 60
    if other:
        e = 1 if src.endswith(".exr") else 2.2; x = ((1 - w) * np.minimum(x, 12) ** e + w * np.minimum(read(other), 12) ** e) ** (1 / e)
    if src.endswith(".exr"):
        x = finish(x, t)
    else:                                                       # a rough picture that already has its tone: bars and swells on top of display values
        x = evening(lids(swell(x ** 2.2, t), t) ** (1 / 2.2), t)
    r = np.random.default_rng(f).random(x.shape[:2], np.float32)[..., None]; y = np.clip(x * 255 + r, 0, 255).astype(np.uint8)[..., ::-1]; tmp = f"{a.out}/.{name}.{'jpg' if a.jpg else 'png'}"
    cv2.imwrite(tmp, y, [cv2.IMWRITE_JPEG_QUALITY, 94] if a.jpg else [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(tmp, dst); return None


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("frames"); p.add_argument("--raw", default="out/final"); p.add_argument("--out", default="out/done"); p.add_argument("--jobs", type=int, default=4); p.add_argument("--jpg", action="store_true"); p.add_argument("--force", action="store_true"); a = p.parse_args()
    fr = []
    for bit in a.frames.split(","):
        r, _, s = bit.partition(":"); lo, _, hi = r.partition("-"); fr += range(int(lo), int(hi or lo) + 1, int(s or 1))
    os.makedirs(a.out, exist_ok=True); cv2.setNumThreads(1); jobs = [(f, a) for f in fr]
    if a.jobs > 1:
        import multiprocessing as mp
        with mp.Pool(a.jobs) as pool:
            res = [r for r in pool.imap_unordered(one, jobs, chunksize=2) if r]
    else:
        res = [r for r in map(one, jobs) if r]
    print(f"finished {len(jobs) - len(res)} of {len(jobs)}", *(res[:12]))
