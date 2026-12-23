"""Raw render to finished picture: air, the faint veil of a real eye, Blender's own AgX tone, then down to the size of the film. System Python.
  python finish/finish.py out/still1.npz out/still1.png [--w 1920] [--ev .4] [--look medium] [--no-air] [--plain]
Render at twice the size and give --w 1920: mist, stars and rock edges then come out smooth, and what is left of the noise is averaged away."""
import argparse, math, pathlib, sys, time
import numpy as np, cv2
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "src"), str(R / "land"), str(R / "finish")]
from numba import njit, prange
@njit(parallel=True, cache=True)
def tone(I, T, lo, hi, gain):
    H, W = I.shape[:2]; n = T.shape[0]; O = np.empty((H, W, 3), np.float32)
    for j in prange(H):
        for i in range(W):
            p = [min(max((math.log2(max(I[j, i, c] * gain, 1e-9)) - lo) / (hi - lo), 0.0), 1.0) * (n - 1.001) for c in range(3)]; a = [int(v) for v in p]; f = [p[c] - a[c] for c in range(3)]
            for c in range(3):
                s = 0.0
                for q in range(8): x, y, z = q & 1, (q >> 1) & 1, q >> 2; s += T[a[0] + x, a[1] + y, a[2] + z, c] * (f[0] if x else 1 - f[0]) * (f[1] if y else 1 - f[1]) * (f[2] if z else 1 - f[2])
                O[j, i, c] = s
    return O
LOOK = dict(sat=1.28, con=1.15, cool=1.2, warm=1.0, veil=.045, edge=.18, lift=.22)          # the one finish of the film; tests/grades.py tries others next to it
def grade(c, sat=1.22, con=1.18, piv=.18, cool=.7, warm=0.0):
    """A little more contrast and colour, with the shade leaning blue the way skylit shade does, and sunlit places a touch warmer."""
    y = np.array([.2126, .7152, .0722], "f4"); l = (c * y).sum(-1, keepdims=True); c = np.maximum(l + (c - l) * sat, 0) * (np.maximum(l, 1e-6) / piv) ** (con - 1); c = c * (1 + np.clip(1 - l / .25, 0, 1) * cool * np.array([-.10, .0, .14], "f4"))
    if warm: l = (c * y).sum(-1, keepdims=True); c = c * (1 + np.clip((l - .12) / .5, 0, 1) * warm * np.array([.06, .0, -.10], "f4"))
    return c
def veil(c, amount=.035):
    """Light scatters a little inside every eye: a small part of each point spreads over its neighbours, near and far. No flare, no streaks."""
    h, w = c.shape[:2]; s = cv2.resize(np.minimum(c, 6), (w // 4, h // 4), interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(s, (0, 0), w / 4 * .0035); b = cv2.GaussianBlur(cv2.resize(s, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (0, 0), w / 16 * .035); return c * (1 - amount) + amount * (.6 * cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR) + .4 * cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR))
def edge(h, w, dark=.30):
    """Sight falls off towards the edge of the eye."""
    y, x = np.mgrid[0:h, 0:w].astype("f4"); r = np.hypot((x + .5) / w - .5, ((y + .5) / h - .5) * .80) / .64; t = np.clip((r - .45) / .60, 0, 1); return (1 - dark * t * t * (3 - 2 * t))[..., None].astype("f4")
def down(o, w):
    """Display picture (0..1) down to width w, averaged as light, not as numbers."""
    h = o.shape[0] * w // o.shape[1]; l = np.where(o <= .04045, o / 12.92, ((np.maximum(o, .04045) + .055) / 1.055) ** 2.4).astype("f4"); l = np.maximum(cv2.resize(l, (w, h), interpolation=cv2.INTER_AREA), 0); return np.where(l <= .0031308, l * 12.92, 1.055 * np.maximum(l, .0031308) ** (1 / 2.4) - .055)
def finish(rgb, pos=None, dirs=None, eye=None, t=0.0, ev=-.05, look="medium", air=True, w=None, plain=False, how=None, **k):
    import air as A
    g = {**LOOK, **(how or {})}
    if air and pos is not None: rgb = A.add(rgb, pos, eye if eye is not None else A.world.EYE, t, dirs=dirs, **k)
    rgb = rgb.astype("f4")
    if not plain: rgb = veil(rgb, g["veil"]) * edge(*rgb.shape[:2], g["edge"])
    z = np.load(R / "tex" / "tone.npz"); o = tone(grade(rgb.astype("f4"), g["sat"], g["con"], .18, g["cool"], g["warm"]).astype("f4"), z[look].astype("f4"), float(z["lo"]), float(z["hi"]), 2.0 ** (ev + g["lift"])); o = down(o, w) if w and w < o.shape[1] else o; n = np.random.default_rng(int(t * 30)).random(o.shape, "f4") - .5; return np.clip(o * 255 + n * .9 + .5, 0, 255).astype("u1")
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("raw"); a.add_argument("out"); a.add_argument("--ev", type=float, help="how bright; left out: the number in the raw file"); a.add_argument("--more", type=float, default=0.0, help="this much brighter than that"); a.add_argument("--how", default="", help="another finish, such as sat=1.3,con=1.2,edge=.2"); a.add_argument("--look", default="medium"); a.add_argument("--no-air", action="store_true"); a.add_argument("--w", type=int); a.add_argument("--plain", action="store_true"); a = a.parse_args(); t0 = time.time(); z = np.load(a.raw); ev = (a.ev if a.ev is not None else float(z["ev"]) if "ev" in z.files else -.05) + a.more; o = finish(z["rgb"].astype("f4"), z["pos"], z["dirs"].astype("f4"), z["eye"], float(z["time"]), ev, a.look, not a.no_air, a.w, a.plain, {k: float(v) for k, v in (q.split("=") for q in a.how.split(",") if q)}); pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(a.out, o[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94] if a.out.endswith("jpg") else []): raise SystemExit(f"could not write {a.out}")
    print(a.out, o.shape, f"ev {ev:+.2f}, {time.time() - t0:.0f} s")
