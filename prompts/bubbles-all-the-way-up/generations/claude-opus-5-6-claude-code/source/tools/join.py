"""Lays all places over each other and turns light into pictures. Runs on the processor, inside Blender's Python because its colour tools are there:

  blender -b --factory-startup --python-use-system-env -P tools/join.py -- <from s> <to s> [fps=30] [root=out/sk] [out=out/sk/film] [piece=1/4] [ext=jpg] [only=room,ring] [every=1] [grain=0] [edge=0] [halo=.035]          (the finished film: grain=.007 edge=.14 ext=jpg q=99, about 2 MB a picture at 2560x1440; png has 16 bits and 20 MB)
or, for all of it at once and a video:   bash tools/film.sh sk 30

For every film frame: black, the sky, then the places from the largest to the smallest (each lies in the middle of the next larger one), then what stands in front, from the smallest to the largest.
Light is added up as light (premultiplied, scene linear). White balance and contrast come from src/path.py, the same way Blender does it."""
import bpy, os, sys, time, numpy as np
import PyOpenColorIO as O, OpenImageIO as I
ROOT = os.environ.get("PLANCK", "."); sys.path.insert(0, f"{ROOT}/src"); import path
CHAIN = ["foam", "nest", "core", "field", "room", "ring", "star", "cloud", "galaxy", "web"]                # from small to large
SPAN = {"web": (48.6, 54.8), "foam": (54.6, 61.6)}; EMPTY = {"nest": (58.2, 1771 / 30), "foam": (1832 / 30, 61.6), "cloud": (45.2, 47.6)}; LAST = {"cloud": 45.13333}; TURN = (54.6, 54.8)                                    # web and foam are the same foam there: one goes over into the other
FADE = {"foam": .5, "nest": .6, "core": .3, "field": .3, "room": .4, "ring": .4, "star": .8, "cloud": .8, "galaxy": .4}         # seconds: a place that has become tiny goes over into the point or patch that the next one has in its middle. LAST: the cloud's gas switches off in one step at 45.133 s (its glow is under the smallest that is drawn), so it fades out just before
RISE = {"core": .2}                                                                                        # seconds: a larger place that would stand there at once comes up softly
a = sys.argv[sys.argv.index("--") + 1:]; t0, t1 = float(a[0]), float(a[1]); kw = dict(x.split("=", 1) for x in a[2:]); fps = int(kw.get("fps", 30)); root = f"{ROOT}/{kw.get('root', 'out/sk')}"; out = f"{ROOT}/{kw.get('out', 'out/sk/film')}"; i, n = map(int, kw.get("piece", "1/1").split("/")); ext = kw.get("ext", "jpg"); only = kw.get("only", "").split(",") if kw.get("only") else None; grain = float(kw.get("grain", 0)); edge = float(kw.get("edge", 0)); COVER = float(kw.get("cover", 1)); halo = float(kw.get("halo", .035)); os.makedirs(out, exist_ok=True)
smooth = lambda x, p, q: (lambda u: u * u * (3 - 2 * u))(min(max((x - p) / (q - p), 0.), 1.))

def read(folder, f):
    p = f"{root}/{folder}/{f:05d}.exr"
    if not os.path.exists(p): return None
    b = I.ImageBuf(p); x = b.get_pixels(I.FLOAT)
    if x.shape[2] == 3: x = np.dstack([x, np.ones(x.shape[:2], np.float32)])
    return np.nan_to_num(x[:, :, :4], nan=0., posinf=60., neginf=0.)
def before_bubble(star, gas, t):
    """the dark mountain at the lower left stands before the sun's bubble (38.42 to 39.6 s), although the gas there belongs to the layer behind the sun: otherwise the rim lies over it like a veil. gas: that layer, its alpha says how thick the gas is"""
    k = COVER * smooth(t, 38.42, 38.66) * (1 - smooth(t, 39.3, 39.6))
    if k <= 0 or gas is None: return star
    h, w = star.shape[:2]; y, x = np.mgrid[:h, :w].astype(np.float32) * (1920 / w); s = lambda q, p, r: (lambda u: u * u * (3 - 2 * u))(np.clip((q - p) / (r - p), 0, 1)); m = k * (1 - s(x, 520, 640)) * s(y - 440 - .70 * x, 0, 60); star = star.copy(); star[:, :, :3] *= 1 - m[:, :, None] * np.clip(gas[:, :, 3:], 0, 1); return star
def over(top, under): return under if top is None else (top if under is None else top + under * (1 - np.clip(top[:, :, 3:], 0, 1)))

# ---------------------------------------------------------------- Blender's own colours
cfg = O.Config.CreateFromFile(os.path.join(bpy.utils.system_resource("DATAFILES"), "colormanagement", "config.ocio"))
def view(look):
    g = O.GroupTransform(); mid = cfg.getLook(look).getProcessSpace(); g.appendTransform(O.LookTransform(src="Linear Rec.709", dst=mid, looks=look)); g.appendTransform(O.DisplayViewTransform(src=mid, display="sRGB", view="AgX", looksBypass=True)); return cfg.getProcessor(g).getDefaultCPUProcessor()
SOFT, HARD = view("AgX - Medium High Contrast"), view("AgX - High Contrast")
def balance(K, tint, _m={}):
    """3x3 matrix of Blender's white balance, measured by sending four greys through Blender itself"""
    key = (round(K / 10), round(tint * 20))
    if key not in _m:
        sc = bpy.context.scene; v = sc.view_settings; v.view_transform, v.look, v.exposure, v.gamma, v.use_white_balance, v.white_balance_temperature, v.white_balance_tint = "Standard", "None", 0, 1, True, key[0] * 10, key[1] / 20; s = sc.render.image_settings; s.file_format, s.color_mode, s.color_depth = "PNG", "RGB", "16"
        im = bpy.data.images.new("wb", 4, 1, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; q = np.full((4, 4), .3, np.float32); q[:, 3] = 1
        for c in range(3): q[c + 1, c] += .15
        im.pixels.foreach_set(q.ravel()); p = f"/tmp/wb_{os.getpid()}.png"; im.save_render(p, scene=sc); r = I.ImageBuf(p).get_pixels(I.FLOAT)[0, :, :3]; os.remove(p); bpy.data.images.remove(im)
        r = np.where(r <= .04045, r / 12.92, ((r + .055) / 1.055) ** 2.4); _m[key] = ((r[1:] - r[0]) / .15).T.astype(np.float32)
    return _m[key]
def finish(rgb, t):
    rgb = np.ascontiguousarray((rgb @ balance(path.warm(t), path.tint(t)).T).astype(np.float32)); k = min(max(path.crisp(t), 0.), 1.); r = np.zeros_like(rgb)
    for p, w in ((SOFT, 1 - k), (HARD, k)):
        if w > 1e-3: q = rgb.copy(); p.applyRGB(q); r += w * q
    return r

def small(x, k):
    h, w = x.shape[0] // k * k, x.shape[1] // k * k; return x[:h, :w].reshape(h // k, k, w // k, k, 3).mean((1, 3))
def soft(x, n=3):
    for _ in range(n):
        for ax in (0, 1): p = np.pad(x, [(2, 2) if q == ax else (0, 0) for q in range(3)], mode="edge"); c = np.cumsum(np.insert(p, 0, 0, axis=ax), axis=ax, dtype=np.float64); x = ((np.take(c, range(5, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 5), ax)) / 5).astype(np.float32)
    return x
def large(x, h, w):
    y, q = (np.arange(h) + .5) * x.shape[0] / h - .5, (np.arange(w) + .5) * x.shape[1] / w - .5; y0, q0 = np.clip(np.floor(y).astype(int), 0, x.shape[0] - 1), np.clip(np.floor(q).astype(int), 0, x.shape[1] - 1); y1, q1 = np.minimum(y0 + 1, x.shape[0] - 1), np.minimum(q0 + 1, x.shape[1] - 1); a, b = np.clip(y - y0, 0, 1)[:, None, None].astype(np.float32), np.clip(q - q0, 0, 1)[None, :, None].astype(np.float32)
    r = x[y0] * (1 - a) + x[y1] * a; return r[:, q0] * (1 - b) + r[:, q1] * b
def lens(x, much):
    """every real lens spreads a few percent of the light over the picture: a soft halo round hot things, a breath of haze. The same for all places, it also glues the layers together"""
    h, w = x.shape[:2]; u = max(1, round(w / 640)); r = np.zeros_like(x); y = np.minimum(x, 40.)
    for k, g in ((1, .40), (4, .30), (16, .30)): r += g * large(soft(small(y, k * u)), h, w)
    return x * (1 - much) + r * much

def corners(h, w, _m={}):
    """a lens gives a little less light toward the corners (cos^4). edge = how much is missing in the corner itself"""
    if (h, w) not in _m: y, x = np.mgrid[:h, :w].astype(np.float32); q = ((x + .5 - w / 2) ** 2 + (y + .5 - h / 2) ** 2) / (w * w / 4 + h * h / 4); _m[h, w] = (1 / (1 + ((1 - edge) ** -.5 - 1) * q) ** 2)[:, :, None]
    return _m[h, w]
def film_grain(h, w, f):
    """fine grain as on film: a little softer than one pixel, mostly in the brightness, a third as much in the colours, a new pattern in every picture. It also keeps dark skies free of steps"""
    g = np.random.default_rng(f).standard_normal((h, w, 4), np.float32)
    for ax in (0, 1): g = .25 * np.roll(g, 1, ax) + .5 * g + .25 * np.roll(g, -1, ax)
    return grain / .375 * (g[:, :, :1] + .33 * g[:, :, 1:])
def shares(r): m = np.clip(r.mean(2, keepdims=True), 0, 1) ** .7; return .30 + 2.8 * m * (1 - m)              # least in black and white, most in the middle tones

def layers(t):
    """places that are to be seen at film time t: (name, frame number), the largest first"""
    r = []
    for c in reversed(CHAIN):
        lo, hi = SPAN.get(c) or path.PLACES[c][:2]
        for q in (t, t + path.T):
            if c in EMPTY and EMPTY[c][0] - 1e-6 <= q < EMPTY[c][1] - 1e-6: continue                   # nothing to be seen of it there, so it is not drawn
            if lo - 1e-6 <= q < hi - 1e-6 and not (only and c not in only): r.append((c, q, round(q * fps)))
    return r
missing = {}; frames = [f for f in range(round(t0 * fps), round(t1 * fps))][::int(kw.get("every", 1))]; frames = frames[len(frames) * (i - 1) // n:len(frames) * i // n]; begun = time.time()
for f in frames:
    t = f / fps; back, front, pic = [], [], None
    ls = layers(t); names = [c for c, *_ in ls]
    if not only or "sky" in only:
        if path.PLACES["sky"][0] <= t < path.PLACES["sky"][1]: pic = read("sky", f)
    for c, q, k in ls:
        b, v = read(c + "_back", k), read(c + "_front", k); x = read(c, k)
        if x is not None: b, v = x, None                                    # drawn in one piece
        if b is None: missing.setdefault(c, []).append(k); continue
        if c in FADE and not (c == "foam" and q < path.T): hi = LAST.get(c) or (SPAN.get(c) or path.PLACES[c][:2])[1]; w = 1 - smooth(q, hi - FADE[c], hi); b = b * w; v = None if v is None else v * w
        if c in RISE: lo = (SPAN.get(c) or path.PLACES[c][:2])[0]; w = smooth(q, lo - .5 / fps, lo + RISE[c]); b = b * w; v = None if v is None else v * w
        if c in ("web", "foam") and "web" in names and "foam" in names: w = smooth(q, *TURN); w = w if c == "foam" else 1 - w; b = b * w; back.append(("mix", b)); continue
        back.append((c, b)); front.append(v)
    mix = [b for c, b in back if c == "mix"]
    if mix: pic = over(sum(mix) if len(mix) > 1 else mix[0], pic)
    gas = next((b for c, b in back if c == "cloud"), None)
    for c, b in back:
        if c != "mix": pic = over(before_bubble(b, gas, t) if c == "star" else b, pic)
    for v in reversed(front): pic = over(v, pic)
    if pic is None: print("NOTHING at", f); continue
    r = lens(pic[:, :, :3], halo) if halo else pic[:, :, :3]; r = finish(r * corners(*r.shape[:2]) if edge else r, t)
    if grain: r = r + film_grain(*r.shape[:2], f) * shares(r)
    r = np.clip(r, 0, 1); o = I.ImageBuf(I.ImageSpec(r.shape[1], r.shape[0], 3, I.UINT16 if ext == "png" else I.UINT8)); o.set_pixels(I.ROI(), np.ascontiguousarray(r)); ext == "jpg" and (o.specmod().attribute("Compression", f"jpeg:{kw.get('q', 95)}"), o.specmod().attribute("jpeg:subsampling", "4:4:4")); t_ = f"{out}/{f:05d}.part{os.getpid()}.{ext}"; ok_ = o.write(t_, "uint16" if ext == "png" else "uint8"); assert ok_, o.geterror(); os.replace(t_, f"{out}/{f:05d}.{ext}")          # its final name only when it is complete
print(f"JOINED {len(frames)} frames, {(time.time() - begun) / max(len(frames), 1):.2f} s each")
for c, k in missing.items(): print(f"MISSING {c}: {len(k)} frames, {min(k) / fps:.2f} to {max(k) / fps:.2f} s")
