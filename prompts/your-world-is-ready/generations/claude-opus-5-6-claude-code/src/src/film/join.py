"""join.py: the drawn pictures of all worlds -> one film without a seam. Runs in Blender's Python (OpenImageIO, OpenColorIO are in there).

    ./W -m 4 -t 4 src/film/join.py film <t0> <t1> [size=1280x720] [fps=60] [out=/root/worlds/out/lead/x.mp4] [from=film]
    ./W -m 3 -t 2 src/film/join.py one <t> ... [size=...] [from=...]          single pictures as png, to look at a hand-over
    ./W -m 3 -t 2 src/film/join.py colour <file.exr> <file.jpg>              is our colour the same as Blender's own?
    ./W -m 3 -t 2 src/film/join.py still <file.exr> <file.jpg> <second>      a finished still with the next maker's pointer on it

Pictures, scene linear, half float:  raw/<from>/<world>/f<frame>.exr  as the film's camera sees it
                                     raw/<from>/<world>/w<frame>.exr  5 % wider (lens / 1.05, 1.05 times the size), needed from .5 s before a hand-over until the lid is shut
Hand-over from an inner world to the maker who has it on the screen:
    before EDGE       the wide picture, cut 1 to 1
    EDGE to SOFT      the clip still covers the whole frame: the wide picture laid on the screen's plane by our own projection, going over into the outer world's picture
    after that        the outer world's own picture
"""
import os
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, "/root/worlds/src")
from common import film, post

RAW = "/root/worlds/raw"
PREV = {"kitchen": "city", "moth": "kitchen", "reef": "moth"}
SOFT = .060                                   # doublings of the outer camera after which the clip's edge would come into view (log2 1.05 = .070)
# who shows what: (from second, world). Between two flat places both pictures exist for the length of the mix.
SIGN = float(os.environ.get("JOIN_SIGN", 37.27))          # where the sign's Earth goes over to the square. JOIN_SIGN=37.5 for the first round of the rough film (from=rough), whose square begins at 37.45
LINE = [(0.0, "city"), (3.75, "kitchen"), (9.75, "moth"), (14.25, "reef"), (18.75, "wall"), (23.3, "silicon"), (29.7, "cosmos"), (33.2, "pixel"), (SIGN, "city")]
MIX = {23.3: .20, 33.2: .10, SIGN: .07}                  # seconds of soft going over, middle at the number. 37.27: the sign still fills the picture (its frame comes in at 37.32, then the camera also begins to sink); draw the square from 37.23 on
# Our chip and the wafer it lies on: `silicon` shows the chip alone in black space, `cosmos` the whole wafer. As the chip's edges come into view the wafer lights up round it (ROUND),
# and only then the chip itself goes over (INSIDE). So both draw from ROUND[0] to INSIDE[1]
# (12-30: from 28.98 on was too late, the chip's edge is in view from 28.87 s: black space for four pictures in the top left corner, seen as a blink. Now the wafer is all there before one sees past the edge)
ROUND, INSIDE = (28.70, 28.86), (29.02, 29.66)
RIM = (.030, .085)                                        # widths of the chip, a soft edge: its rim of pads and gold wires goes with what is round it (a chip on a wafer has none)
# A place that is lighter or darker than its neighbour where they meet is led there slowly: seconds and factor for red, green, blue. Measured with src/joins/seams.py
EVEN = {"cosmos": ((29.00, (2.7, 2.5, 2.35)), (30.05, (1, 1, 1)), (32.50, (1, 1, 1)), (33.17, (.901, .922, .944)))}
CHIP = ((29.05, (2.0, 1.85, 1.65)), (29.85, (1, 1, 1)))    # the same for our own chip in `cosmos`, on top of it: it comes out of the sun and becomes one of many


def read(p):
    import OpenImageIO as oiio
    i = oiio.ImageInput.open(p)
    if not i:
        raise OSError(p)
    s = i.spec()
    n = min(s.nchannels, 4)
    a = i.read_image(0, 0, 0, n, oiio.FLOAT)
    i.close()
    return np.asarray(a, np.float32).reshape(s.height, s.width, n)


class Films:
    def __init__(self, src, W, H):
        self.src, self.W, self.H, self.miss, self.keep = src, W, H, [], {}
        FROM[0] = src

    def get(self, world, t, wide=False):
        n = film.frame(t) % film.FRAMES
        k = (world, n, wide)
        if k not in self.keep:
            p = f"{RAW}/{self.src}/{world}/{'w' if wide else 'f'}{n:05d}.exr"
            a = read(p) if os.path.exists(p) else None
            if a is not None and a.shape[2] == 4:
                a = self.behind(a, world, t)
            self.keep[k] = a
            for old in list(self.keep)[:-6]:
                del self.keep[old]
        return self.keep[k]

    def behind(self, a, world, t):
        """the wall has a hole where the reef stands in it: the living reef of the same second, drawn by the same camera, comes behind it"""
        a, hole = a[..., :3], 1 - a[..., 3:]
        if world != "wall" or hole.max() < .002:
            return a
        r = self.get("reef", t)
        if r is None:
            self.miss.append(f"reef behind the wall at {t:.3f}")
            return a
        return a + hole * r[..., :3]

    def straight(self, world, t):
        """the picture as the film's camera sees it, as light as its neighbours want it (EVEN)"""
        a, k = self.plain(world, t), even(world, t)
        return a if a is None or k is None else a * k

    def plain(self, world, t):
        """the picture as the film's camera sees it; from the wide one if that is all there is"""
        a = self.get(world, t)
        if a is not None:
            return a
        w = self.get(world, t, True)
        if w is None:
            return None
        y, x = (w.shape[0] - self.H) // 2, (w.shape[1] - self.W) // 2
        return w[y:y + self.H, x:x + self.W]


def basis(world):
    """middle, right, up and size of the clip on the screen"""
    w = film.LAPTOP[world]
    a, b = np.radians(w.get("turn", 0)), np.radians(w["tilt"])
    X = np.array([np.cos(a), np.sin(a), 0])
    n = np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)])
    return np.array(w["C"], float), X, np.cross(n, X), w["clip"], w["clip"] * 9 / 16


def rays(world, t, W, H):
    pos, look, lens = film.cam(world, t)[:3]
    f = look - pos
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    h = film.SENSOR / 2 / lens
    x = (np.arange(W) + .5) / W * 2 - 1
    y = (1 - (np.arange(H) + .5) / H * 2) * H / W
    return pos, f[None, None] + r[None, None] * (x[None, :, None] * h) + u[None, None] * (y[:, None, None] * h)


def laid(im, world, t, W, H):
    """the wide inner picture on the plane of the outer world's screen, seen by the outer camera"""
    C, X, Y, cw, ch = basis(world)
    pos, d = rays(world, t, W, H)
    n = np.cross(X, Y)
    s = ((C - pos) @ n) / (d @ n)
    P = pos + d * s[..., None] - C
    u, v = (P @ X) / cw + .5, .5 - (P @ Y) / ch
    return cubic(im, u * im.shape[1] - .5, (v - .5) * im.shape[1] * 9 / 16 + im.shape[0] / 2 - .5)       # one scale for both: 5 % more of 270 lines is not a whole number


def cubic(im, x, y):
    """Catmull-Rom, keeps the picture as sharp as it is when the grid nearly fits"""
    h, w = im.shape[:2]
    x0, y0 = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    fx, fy = (x - x0).astype(np.float32), (y - y0).astype(np.float32)

    def k(f):
        return [((-.5 * f + 1) * f - .5) * f, (1.5 * f - 2.5) * f * f + 1, ((-1.5 * f + 2) * f + .5) * f, (.5 * f - .5) * f * f]
    kx, ky = k(fx), k(fy)
    o = np.zeros(x.shape + (3,), np.float32)
    for j in range(4):
        yy = np.clip(y0 + j - 1, 0, h - 1)
        row = np.zeros_like(o)
        for i in range(4):
            row += im[yy, np.clip(x0 + i - 1, 0, w - 1)] * kx[i][..., None]
        o += row * ky[j][..., None]
    return np.maximum(o, 0)


def poly(P, x0, y0, w, h, n=6):
    """how much of every picture point a filled outline covers"""
    xx = (np.arange(w * n) + .5) / n + x0
    yy = ((np.arange(h * n) + .5) / n + y0)[:, None]
    a = np.zeros((h * n, w * n), bool)
    for i in range(len(P)):                                      # even or odd number of edges to the right
        (ax, ay), (bx, by) = P[i - 1], P[i]
        if ay != by:
            a ^= ((ay > yy) != (by > yy)) & (xx < (bx - ax) * (yy - ay) / (by - ay) + ax)
    a = a.astype(np.float32)
    return a.reshape(h, n, w, n).mean((1, 3))


DOT, CAST, HALO = .5, 0.0, .06                                             # the moth's point of light on linear pictures: its core and the light it throws, (since 2026-12-30 04:49 UTC the kitchen has a real lamp in this place: CAST 0 instead of 4, HALO .06 instead of .18; the light on the cat and the wall is drawn by Blender) so that after the film's look it equals tools/dot.py on finished ones (fitted 12-30, src/joins)


FROM = [None]                                              # the round whose pictures are joined, set by Films
_layer = {}


def layer(what, t):
    """a picture with alpha, raw/<round>/<what>/w<frame>.exr. None: not there"""
    n = film.frame(t) % film.FRAMES
    if (what, n) not in _layer:
        p = f"{RAW}/{FROM[0]}/{what}/w{n:05d}.exr"
        _layer.clear()
        _layer[what, n] = read(p) if os.path.exists(p) else None
    return _layer[what, n]


def on_top(im, a, wide):
    """lays the layer on the picture. It is as wide as the wide picture; of the film's own one it covers 5 % more"""
    H, W = im.shape[:2]
    w = W if wide else W * film.OVER
    if a.shape[:2] == (H, W):
        c, m = a[..., :3], a[..., 3:]
    elif not wide and abs(a.shape[1] - w) < 2:                   # the same scale: cut out, not a point is touched
        y, x = (a.shape[0] - H) // 2, (a.shape[1] - W) // 2
        c, m = a[y:y + H, x:x + W, :3], a[y:y + H, x:x + W, 3:]
    else:
        k = a.shape[1] / w
        x, y = np.meshgrid((np.arange(W) + .5 - W / 2) * k + a.shape[1] / 2 - .5, (np.arange(H) + .5 - H / 2) * k + a.shape[0] / 2 - .5)
        if k > 1.3:                                              # the wide pictures get smaller and smaller (shrink): no single points between the lines
            r = int(np.ceil(k)) | 1
            a = np.stack([box(a[..., i], r) for i in range(4)], -1)
        c, m = cubic(a[..., :3], x, y), np.clip(cubic(np.repeat(a[..., 3:], 3, 2), x, y)[..., :1], 0, 1)
    return im * (1 - m) + c


def box(q, r):
    for ax in (0, 1):
        p = np.cumsum(np.concatenate([np.zeros_like(q.take([0], ax)), np.pad(q, [(r // 2, r - 1 - r // 2) if i == ax else (0, 0) for i in (0, 1)], mode="edge")], ax), ax)
        n = p.shape[ax]
        q = (p.take(range(r, n), ax) - p.take(range(0, n - r), ax)) / r
    return q


def pointer_on(im, world, t, shutter=.5, wide=False):
    """the pointer of the maker `world` lies on his screen, so it also lies on the picture that fills his screen: the wide one or the film's own, both have the same scale"""
    if world not in post.PATHS:
        return im
    H, W = im.shape[:2]
    one = W / film.LAPTOP[world]["clip"] * (1 if wide else film.OVER)                 # picture points per metre of the screen
    k, spots = post.scale(world), []
    for d in np.linspace(-shutter / 2, shutter / 2, 5) / film.FPS:
        p = post.pointer(world, t + d)
        if p is not None:
            spots.append((W / 2 + p[0] * one, H / 2 - p[1] * one))
    if not spots:
        return im
    if world == "reef":                                          # a living shrimp: comes as its own layer (src/reef/layer.py), drawn at the size of the wide picture
        a = layer("shrimp", t)
        return im if a is None else on_top(im, a, wide)
    r = (.0098 if world == "kitchen" else post.GLOW) * k * one
    xs, ys = [q[0] for q in spots], [q[1] for q in spots]
    R = r * post.REACH if world == "moth" else r                 # the moth's point also lights what lies round it
    x0, x1, y0, y1 = int(min(xs) - R - 3), int(max(xs) + R + 4), int(min(ys) - R - 3), int(max(ys) + R + 4)
    w, h = x1 - x0, y1 - y0
    A, B = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    if world == "kitchen":                                       # the same outline as post.put_pointer
        a = np.array(post.ARROW[1:]) * .0088 * k
        rim, n = [], len(a)
        for i in range(n):
            e0, e1 = a[i] - a[i - 1], a[(i + 1) % n] - a[i]
            b = np.array([-e0[1], e0[0]]) / np.linalg.norm(e0) + np.array([-e1[1], e1[0]]) / np.linalg.norm(e1)
            b /= max(np.dot(b, b) / 2, .35)
            rim.append(a[i] - b * .00042 * k)
        for x, y in spots:
            A += poly([(x + q[0] * one, y - q[1] * one) for q in rim], x0, y0, w, h) / len(spots)
            B += poly([(x + q[0] * one, y - q[1] * one) for q in a], x0, y0, w, h) / len(spots)
        dark, light = (.004, .004, .005), (1.0, 1.0, 1.0)
    else:                                                        # the moth's point of light: it is added
        yy, xx = np.mgrid[0:h, 0:w]
        for x, y in spots:
            A += DOT * post.glow(np.hypot(xx + x0 + .5 - x, yy + y0 + .5 - y) / r, HALO) / len(spots)
        dark, light = None, None
    out = im.copy()
    a0, a1, b0, b1 = max(0, -y0), min(h, H - y0), max(0, -x0), min(w, W - x0)
    if a0 >= a1 or b0 >= b1:
        return im
    c = out[y0 + a0:y0 + a1, x0 + b0:x0 + b1]
    m = A[a0:a1, b0:b1, None]
    if dark is None:
        x, y = spots[len(spots) // 2]
        cw = film.LAPTOP[world]["clip"] * one                    # width of the inner picture in points
        k = 1 - smooth(max(abs(x - W / 2) - cw / 2, abs(y - H / 2) - cw * 9 / 32, 0) / r / 2)      # off the picture it lies on the page: it lights the picture less and less, so nothing switches on or off
        if k > 0:
            q = np.hypot(xx + x0 + .5 - x, yy + y0 + .5 - y)[a0:a1, b0:b1] / r
            c[:] = c + k * CAST / post.CAST * 2 * post.cast(q, c * .5)                             # .5: 20 * lum in place of 40
        c[:] = c + np.array(post.GLOW_COL, np.float32) * m
        return out
    c[:] = c * (1 - m) + np.array(dark, np.float32) * m
    if light:
        m = B[a0:a1, b0:b1, None]
        c[:] = c * (1 - m) + np.array(light, np.float32) * m
    return out


NEXT = {v: k for k, v in PREV.items()}


def soft_end(world):
    a, b = film.EDGE[world], film.EDGE[world] + 1.5
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if film.outer(world, m)[0] < SOFT else (a, m)
    return a


ENDS = {w: soft_end(w) for w in film.EDGE}


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def even(world, t):
    k = ramp(EVEN[world], t) if world in EVEN else None
    return None if k is None or np.allclose(k, 1) else k


def ramp(table, t):
    T, K = zip(*table)
    if t >= T[-1] or t <= T[0]:
        k = np.array(K[-1] if t >= T[-1] else K[0], float)
    else:
        i = max(j for j, a in enumerate(T) if t >= a)
        x = smooth((t - T[i]) / (T[i + 1] - T[i]))
        k = np.exp(np.log(K[i]) * (1 - x) + np.log(K[i + 1]) * x)
    return k.astype(np.float32)


def our_chip(t, W, H, shutter=.5):
    """how much of every picture point our own chip covers (1 x .9 widths, seen by the film's camera), with the blur of the open shutter"""
    out = np.zeros((H, W), np.float32)
    D = np.linspace(-shutter / 2, shutter / 2, 5) / film.FPS
    for d, e in [(d, e) for d in D for e in np.linspace(*RIM, 6)]:
        pos, look, lens, up = film.plane("big", t + d)
        f = (look - pos) / np.linalg.norm(look - pos)
        r = np.cross(f, up)
        r /= np.linalg.norm(r)
        u, h, P = np.cross(r, f), film.SENSOR / 2 / lens, []
        for x, y in ((e - .5, e - .45), (.5 - e, e - .45), (.5 - e, .45 - e), (e - .5, .45 - e)):
            v = np.array([x, y, 0]) - pos
            P.append((W / 2 * (1 + v @ r / (v @ f) / h), H / 2 - W / 2 * (v @ u) / (v @ f) / h))
        out += poly(P, 0, 0, W, H, 2) / len(D) / 6
    return out[..., None]


def picture(F, t):
    t = t % film.END
    if ROUND[0] < t < CHIP[-1][0]:                              # until our chip has the light of the others: it must not step when the mix is over
        a, b, m = F.straight("silicon", t) if t < INSIDE[1] else None, F.straight("cosmos", t), our_chip(t, F.W, F.H)
        if b is not None:
            b = b * (1 + (ramp(CHIP, t) - 1) * m)
            if t >= INSIDE[1]:                                  # from here on the wafer alone (12-30: one picture at 29.67 had shown the chip alone in black space)
                return b
            if a is not None:
                k, q = smooth((t - ROUND[0]) / (ROUND[1] - ROUND[0])), smooth((t - INSIDE[0]) / (INSIDE[1] - INSIDE[0]))
                k = k + (q - k) * m
                return a * (1 - k) + b * k
    i = max(k for k, (a, _) in enumerate(LINE) if t >= a)
    a, w = LINE[i]
    if w in PREV and t < ENDS[w]:
        inn, out = F.get(PREV[w], t, True), F.straight(w, t)
        if inn is not None:
            q = laid(pointer_on(inn, w, t, wide=True), w, t, F.W, F.H)
            k = smooth((t - a) / (ENDS[w] - a))
            return q if out is None else q * (1 - k) + out * k
        return out
    p = F.straight(w, t)
    if p is not None and w in NEXT and t < film.EDGE[NEXT[w]]:
        p = pointer_on(p, NEXT[w], t)
    for j, side in ((i, 1), (i + 1, -1)):                       # soft change between flat places
        if j < len(LINE) and LINE[j][0] in MIX:
            c, m = LINE[j][0], MIX[LINE[j][0]]
            if abs(t - c) < m / 2:
                other = F.straight(LINE[j - 1][1] if side > 0 else LINE[j][1], t)
                k = smooth((t - c) / m + .5)
                k = k if side > 0 else 1 - k
                if other is not None:
                    return other if p is None else p * k + other * (1 - k)
    return p


class Colour:
    """scene linear -> what Blender shows with AgX and our look (common/look.py)"""

    def __init__(self):
        import bpy
        import PyOpenColorIO as ocio
        from common import look
        sc = look.fresh()
        v = sc.view_settings
        cfg = ocio.Config.CreateFromFile(bpy.utils.system_resource("DATAFILES", path="colormanagement") + "/config.ocio")
        t = ocio.DisplayViewTransform(src=cfg.getRoleColorSpace("scene_linear") if hasattr(cfg, "getRoleColorSpace") else "scene_linear", display=sc.display_settings.display_device, view=v.view_transform)
        lv = ocio.LegacyViewingPipeline()
        lv.setDisplayViewTransform(t)
        if v.look and v.look != "None":
            lv.setLooksOverrideEnabled(True)
            lv.setLooksOverride(v.look)
        self.gain = 2.0 ** v.exposure
        self.cpu = lv.getProcessor(cfg, cfg.getCurrentContext()).getDefaultCPUProcessor()
        print("colour:", sc.display_settings.display_device, v.view_transform, v.look, "exposure", round(v.exposure, 3), "gamma", v.gamma)

    def __call__(self, a):
        b = np.ascontiguousarray(a * self.gain, np.float32)
        self.cpu.applyRGB(b)
        return np.clip(b, 0, 1)


def eight(a, n):
    """8 bit with a grain finer than one step, so that skies do not band"""
    g = np.random.default_rng(n).random(a.shape[:2] + (1,), np.float32) - .5
    return np.clip(a * 255 + .5 + g * .9, 0, 255).astype(np.uint8)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    o = dict(x.split("=", 1) for x in a if "=" in x)
    a = [x for x in a if "=" not in x]
    W, H = (int(x) for x in o.get("size", "1280x720").split("x"))
    F = Films(o.get("from", "film"), W, H)
    if a[0] == "colour":
        import OpenImageIO as oiio
        c = Colour()(read(a[1]))
        b = read(a[2])
        d = np.abs(c - b[:c.shape[0], :c.shape[1]])
        print(f"difference to Blender's own picture: mean {d.mean() * 255:.2f} of 255, 99.9 % below {np.quantile(d, .999) * 255:.1f}")
        return
    C = Colour()
    if a[0] == "still":
        import OpenImageIO as oiio
        im, t = read(a[1]), float(a[3])
        w = LINE[max(k for k, (s, _) in enumerate(LINE) if t % film.END >= s)][1]
        if w in NEXT and t < film.EDGE[NEXT[w]]:
            im = pointer_on(im, NEXT[w], t, 0)
        q = eight(C(im), 0)
        sp = oiio.ImageSpec(q.shape[1], q.shape[0], 3, "uint8")
        sp.attribute("Compression", "jpeg:96")
        sp.attribute("jpeg:subsampling", "4:4:4")
        i = oiio.ImageOutput.create(a[2])
        i.open(a[2], sp)
        i.write_image(q)
        i.close()
        print("STILL", a[2])
        return
    if a[0] == "one":
        import OpenImageIO as oiio
        for s in a[1:]:
            p = picture(F, float(s))
            if p is None:
                print("no picture at", s)
                continue
            q = eight(C(p), 0)
            f = f"/root/worlds/out/lead/join_{float(s):05.2f}.png"
            i = oiio.ImageOutput.create(f)
            i.open(f, oiio.ImageSpec(W, H, 3, "uint8"))
            i.write_image(q)
            i.close()
            print(f)
        return
    t0, t1, fps = float(a[1]), float(a[2]), int(o.get("fps", 60))
    out = o.get("out", "/root/worlds/out/lead/join.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    if "sound" in o:
        cmd += ["-ss", str(t0), "-t", str(t1 - t0), "-i", o["sound"], "-c:a", "aac", "-b:a", "256k"]
    cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv"]                # without it ffmpeg turns the colours with the old BT.601 formula and only writes BT.709 on the file: up to 17 of 255 wrong (tools/colour_file.py, 12-30)
    cmd += ["-c:v", "libx264", "-crf", o.get("crf", "16"), "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out + ".part.mp4"]
    p, last, miss, s0 = subprocess.Popen(cmd, stdin=subprocess.PIPE), None, [], time.time()
    for n in range(round(t0 * fps), round(t1 * fps)):
        q = picture(F, n / fps)
        if q is None:
            miss.append(round(n / fps, 3))
        else:
            last = eight(C(q), n)
        p.stdin.write((last if last is not None else np.zeros((H, W, 3), np.uint8)).tobytes())
    p.stdin.close()
    p.wait()
    os.replace(out + ".part.mp4", out)
    print(f"JOINED {out}, {time.time() - s0:.0f} s, missing {len(miss)}", miss[:8])


if __name__ == "__main__":
    main()
