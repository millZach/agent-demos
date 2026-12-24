"""Draws any piece of place "galaxy", like src/render.py, with our own program for the card instead of Blender.
  galaxy/g [light] galaxy/draw.py <from s> <to s> [fps=60] [size=2560x1440] [spp=8] [every=1] [piece=1/4] [layer=all|front|back] [out=folder] [view=jpg] [blur=.5] [at=43,44.5,46] [only=disc,web,edge,round,pair]
view=jpg writes finished-looking pictures (the film's own view) to look/galaxy, otherwise half-float EXR to out/galaxy/f/<frame>.exr, see-through where nothing is. Frames that are there already are skipped."""
import os, sys, time, ctypes, math; import numpy as np, cupy as cp, cv2
import os; cp.get_default_memory_pool().set_limit(size=int((1.9 if os.environ.get("LIGHT") else 6.) * 2 ** 30))        # never crowd out the others on this card
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [f"{ROOT}/src", HERE, f"{ROOT}/web"]
import path, exr, place, cam as webcam, look as weblook
G = cp.float32; F = ctypes.c_float; I = ctypes.c_int; V3 = F * 3
class Cam(ctypes.Structure): _fields_ = [("o", V3), ("r", V3), ("u", V3), ("f", V3), ("k", F), ("W", I), ("H", I)]
class Disc(ctypes.Structure): _fields_ = [("c", V3), ("a", V3), ("b", V3), ("n", V3)] + [(k, F) for k in "s spin wind r0 kr h hz zmax kap gd gy gh gs L amp lam warp haze wave near1 gb rb up so sy thr neb front".split()] + [("ax", V3), ("room", F), ("knot", F), ("id", I)]
class Look(ctypes.Structure): _fields_ = [(k, F) for k in "gain top bloom cap lo hi".split()]
class Moment(ctypes.Structure): _fields_ = [(k, F) for k in "t W D k ap size mysize lift ga gb fine n0 n1 gain wide k2 own few dref".split()] + [("orig", V3), ("M", F * 12), ("mm", F), ("rooms", I)]
def dev(s): return cp.asarray(np.frombuffer(bytes(s), np.uint8))
def rot(a, x):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); m = np.eye(4); i, j = {"X": (1, 2), "Y": (2, 0), "Z": (0, 1)}[x]; m[i, i] = m[j, j] = c; m[i, j], m[j, i] = -s, s; return m
def camera_matrix(t, name="galaxy"):
    """the same as stage.camera_matrix"""
    y, p = path.drift(t); T = np.eye(4); T[1, 3] = -path.distance(name, t); return rot(path.TURN.get(name, 0.), "Y") @ rot(y, "Z") @ rot(-p, "X") @ T @ rot(90, "X") @ rot(path.roll(t), "Z")
UNITS = path.width("galaxy", 49.) / path.width("foam", 49.)                                      # our units for one metre of place foam
WEB = UNITS * rot(-path.TURN.get("foam", 0.), "Y")[:3, :3] @ webcam.TO_PLACE[:3, :3] * 1e-3; MM = float(np.linalg.norm(WEB[:, 0]))      # millimetres of the web -> our frame
class Draw:
    def __init__(s, W, H, spp=8, only="", light=False):
        s.W, s.H, s.spp = W, H, spp; s.only = only.split(",") if only else []; s.mod = cp.RawModule(code=open(f"{HERE}/card.txt").read(), options=("-use_fast_math", "-std=c++14")); s.fn = {k: s.mod.get_function(k) for k in ("dust", "depth", "discstars", "freestars", "count", "swarm", "grains", "ball")}; s.maps, s.pts = {}, {}; rs = np.random.default_rng(5); s.noise = s.block(rs.random((64, 64, 64)).astype(np.float32)); s.lut = None; s.web = None; s.K, s.Q = 40, 2
    def block(s, a):
        d = cp.cuda.texture.ChannelFormatDescriptor(32, 0, 0, 0, cp.cuda.runtime.cudaChannelFormatKindFloat); c = cp.cuda.texture.CUDAarray(d, *a.shape[::-1]); c.copy_from(cp.asarray(a)); m = cp.cuda.runtime.cudaAddressModeWrap; return cp.cuda.texture.TextureObject(cp.cuda.texture.ResourceDescriptor(cp.cuda.runtime.cudaResourceTypeArray, cuArr=c), cp.cuda.texture.TextureDescriptor((m, m, m), cp.cuda.runtime.cudaFilterModeLinear, cp.cuda.runtime.cudaReadModeElementType, normalizedCoords=1))
    def map(s, name):
        if name not in s.maps:
            a = np.load(f"{ROOT}/out/galaxy/{name}_map.npy", mmap_mode="r"); a = np.ascontiguousarray(a if a.shape[0] <= s.maxmap() else a[::2, ::2]); H, W, _ = a.shape; d = cp.cuda.texture.ChannelFormatDescriptor(16, 16, 16, 16, cp.cuda.runtime.cudaChannelFormatKindFloat); c = cp.cuda.texture.CUDAarray(d, W, H); c.copy_from(cp.asarray(a.reshape(H, W * 4))); m = cp.cuda.runtime.cudaAddressModeClamp; s.maps[name] = cp.cuda.texture.TextureObject(cp.cuda.texture.ResourceDescriptor(cp.cuda.runtime.cudaResourceTypeArray, cuArr=c), cp.cuda.texture.TextureDescriptor((m, m), cp.cuda.runtime.cudaFilterModeLinear, cp.cuda.runtime.cudaReadModeElementType, normalizedCoords=1))
        return s.maps[name]
    def maxmap(s): return 8192
    def came(s, name):
        """where the gas came from: finer lumps follow the turning gas"""
        k = name + "?"
        if k not in s.maps:
            f = f"{ROOT}/out/galaxy/{name}_came.npy"; s.maps[k] = None
            if os.path.exists(f):
                q = np.load(f).astype(np.float32) * (4 / 65536.); _, H, W = q.shape; h = 3.2 / W; q = cv2.GaussianBlur(np.moveaxis(q, 0, 2), (0, 0), 1.); gx = np.gradient(q, h, axis=1); gy = np.gradient(q, h, axis=0); st = np.clip(np.maximum(np.hypot(gx[..., 0] + 1, gx[..., 1]), np.hypot(gy[..., 0], gy[..., 1] + 1)), 1, 40); a = np.ascontiguousarray(np.dstack([q, st, st * 0]).astype(np.float32))
                d = cp.cuda.texture.ChannelFormatDescriptor(32, 32, 32, 32, cp.cuda.runtime.cudaChannelFormatKindFloat); c = cp.cuda.texture.CUDAarray(d, W, H); c.copy_from(cp.asarray(a.reshape(H, W * 4))); m = cp.cuda.runtime.cudaAddressModeClamp; s.maps[k] = cp.cuda.texture.TextureObject(cp.cuda.texture.ResourceDescriptor(cp.cuda.runtime.cudaResourceTypeArray, cuArr=c), cp.cuda.texture.TextureDescriptor((m, m), cp.cuda.runtime.cudaFilterModeLinear, cp.cuda.runtime.cudaReadModeElementType, normalizedCoords=1))
        return s.maps[k].ptr if s.maps[k] is not None else 0
    def stars(s, name):
        if name not in s.pts: s.pts[name] = cp.asarray(np.load(f"{ROOT}/out/galaxy/{name}.npy"))
        return s.pts[name]
    def cam(s, t):
        M = camera_matrix(t); c = Cam(); c.o[:], c.r[:], c.u[:], c.f[:] = M[:3, 3], M[:3, 0], M[:3, 1], -M[:3, 2]; c.k = path.lens(t) / 36 * s.W; c.W, c.H = s.W, s.H; return c
    def run(s, k, n, *a, b=256): s.fn[k](((n + b - 1) // b,), (b,), a)
    def run2(s, k, w, h, *a): s.fn[k](((w + 7) // 8, (h + 7) // 8), (8, 8), a)
    def frame(s, t, layer="all", fps=60, blur=.5):
        """-> picture on the card, height x width x RGBA, light as exposed, premultiplied"""
        h = .5 * blur / fps; W, H = s.W, s.H; n = W * H; c0, ca, cb = [dev(s.cam(q)) for q in (t, t - h, t + h)]; hs = h * place.SHUTTER; sa, sb = [dev(s.cam(q)) for q in (t - hs, t + hs)]; D = path.distance("galaxy", t); lo, hi = (0., D) if layer == "front" else (D, 1e9) if layer == "back" else (0., 1e9); out = cp.zeros((3, H, W), G); T = cp.ones((3, H, W), G); z2 = (W / 2560) ** 2; L = Look(place.gain(t), place.TOP * z2, 5. * W / 2560, place.CAP * z2, lo, hi); l = dev(L); want = lambda k: not s.only or k in s.only; k0 = s.cam(t).k
        if t > place.FAR[0] and place.share(t) > 0 and want("web"): s.many(out, t, h, ca, cb, c0, L, D)
        for g in sorted(place.galaxies(t), key=lambda g: -g["far"]):
            if not want(g["name"]): continue
            if g.get("ball") == 1: g = dict(g, bright=g["bright"] * place.ss(t, g["seen"][0], g["seen"][0] + .8))
            q = [place.pose(g, x) for x in (t, t - h, t + h, t - hs, t + hs)]
            if "map" in g:
                d0, da, db, ea, eb = [dev(s.disc(g, x)) for x in q]; M, N, O = s.map(g["map"]).ptr, s.noise.ptr, s.came(g["map"]); w2, h2 = W // s.Q, H // s.Q; tau = cp.zeros(s.K * w2 * h2, G); ends = cp.zeros(2 * w2 * h2, G); lod = np.float32(lo), np.float32(hi); u8 = np.uint64
                s.run2("depth", w2, h2, tau, ends, c0, d0, np.int32(s.K), np.int32(s.Q), *lod, u8(M), u8(N), u8(O)); o = cp.zeros((6, H, W), G); s.run2("dust", W, H, o, ca, cb, da, db, *lod, np.int32(s.spp), np.uint32(int(t * 1000) & 0xffff), u8(M), u8(N), u8(O)); out = out * o[3:] + o[:3]; T *= o[3:]; P = s.stars(g["stars"]); A = cp.zeros((3, H, W), G); nn = min(len(P), int(g.get("n", 1e9))); L2 = Look.from_buffer_copy(L); L2.gain *= len(P) / nn * g.get("bright", 1.); s.run("discstars", nn, A, P, np.int32(nn), sa, sb, ea, eb, dev(L2), tau, ends, np.int32(s.K), np.int32(s.Q)); out += A
            elif g.get("ball"): Ta, Tb = [cp.asarray(np.c_[x["M"], x["c"]].astype(np.float32).ravel()) for x in q[1:3]]; s.run2("ball", W, H, out, ca, cb, Ta, Tb, np.int32(g["ball"] - 1), np.float32(g["bright"]), np.float32(lo), np.float32(hi), np.int32(s.spp), np.uint32(int(t * 977) & 0xffff))
            if "stars" in g and "map" not in g:
                P = s.stars(g["stars"]); nn = min(len(P), int(g.get("n", 1e9))); L2 = Look.from_buffer_copy(L); L2.gain *= len(P) / nn * g.get("bright", 1.) * g.get("dots", 1.); Ta, Tb = [cp.asarray(np.c_[x["M"], x["c"]].astype(np.float32).ravel()) for x in q[3:]]; s.run("freestars", nn, out, P, np.int32(nn), sa, sb, Ta, Tb, np.float32(g["size"] ** 2), dev(L2), 0, 0, np.int32(0), np.int32(1))
        im = cp.empty((H, W, 4), G); im[..., :3] = cp.moveaxis(out, 0, 2); im[..., 3] = 1 - T.mean(0); return im * np.float32(place.there(t))
    def disc(s, g, q):
        d = Disc(); d.c[:], d.a[:], d.b[:], d.n[:] = q["c"], q["M"][:, 0] / g["size"], q["M"][:, 1] / g["size"], q["M"][:, 2] / g["size"]; d.s = g["size"]; d.id = int(g["name"] == "disc"); d.spin, d.wind, d.r0, d.haze = q["spin"], q["wind"], place.R0, q.get("haze", 1.)
        for k, v in {**place.DISC, **g.get("disc", {})}.items(): setattr(d, k, v)
        d.so, d.sy = q.get("single", (1., 1.)); d.thr, d.neb = q.get("near", (0., 0.)); d.kap *= 1 + place.THICK * (1 - d.haze); d.room = q.get("room", .04); d.knot = q.get("knot", 0.); d.ax[:] = q.get("eye", (0, -1, 0))
        return d
    def many(s, out, t, h, ca, cb, c0, L, D):
        """all the other galaxies: web's own grains, by web's rules, but with a shape as long as they are large enough to show one"""
        if s.web is None: z = np.load(f"{ROOT}/out/web/grains.npz"); s.web = {k: cp.asarray(z[k]) for k in ("base", "off", "drift", "r", "b", "w", "tau", "kind")}; s.home = z["home"]; s.small = cp.load(f"{ROOT}/out/galaxy/small.npy"); s.bul = cp.asarray(weblook.rooms(), G)
        w = s.web; n = len(w["r"]); m = Moment(); wmm = webcam.width(t) * 1e3; m.t = t; m.W = s.W; m.D = D; m.k = s.cam(t).k; m.ap = webcam.aperture(t); m.size = weblook.size(wmm); m.mysize = max(m.size, weblook.size(webcam.width(place.SHAPE_UNTIL) * 1e3)); m.lift = weblook.lift(t); m.ga, m.gb = weblook.gather(t - h), weblook.gather(t + h); m.wide = weblook.wide(t); m.fine = weblook.dust(t); m.n0, m.n1 = .07, .22; m.k2 = place.smudge(t) * s.W / 2560; m.own, m.few, m.dref = place.own(t), place.FEW, path.distance("galaxy", place.SHAPE_UNTIL); m.gain = weblook.light(t) * 2 ** weblook.exposure(t) * place.share(t); q = webcam.pull(t); m.orig[:] = (webcam.CENTRE + q * (webcam.HOME - webcam.CENTRE)) * 1e3; m.M[:] = np.c_[WEB, np.zeros(3)].astype(np.float32).ravel().tolist(); m.mm = MM; m.rooms = len(s.bul); cap = 60000; big = cp.zeros(1, cp.int32); nb = cp.zeros(1, cp.int32); B = cp.zeros((cap, 12), G); a0, a1 = [cp.asarray(weblook.swell(x), G) for x in (t - h, t + h)]
        A = cp.zeros_like(out); s.run("grains", n, A, big, nb, B, w["base"], w["off"], w["drift"], w["r"], w["b"], w["w"], w["tau"], w["kind"], np.int32(n), dev(m), s.bul, a0, a1, ca, cb, dev(L), np.float32(place.shown(t)), np.float32(place.group(t)), np.int32(cap), np.float32(place.SHAPE * s.W / 2560), np.uint64(s.noise.ptr)); out += A; k = min(int(nb[0]), cap); s.nbig = k
        if k:
            full = s.small.shape[1]; cnt = cp.zeros(k + 1, cp.int32); s.run("count", k, cnt, B, np.int32(k), c0, np.int32(full), np.float32(6. * (2560 / s.W) ** 2)); fr = cp.concatenate([cp.zeros(1, cp.int32), cp.cumsum(cnt[:k])]).astype(cp.int32); tot = int(fr[-1]); s.tot = tot
            if tot: who = cp.zeros(tot, cp.int32); st = fr[:-1][cnt[:k] > 0]; idx = cp.nonzero(cnt[:k] > 0)[0].astype(cp.int32); who[st] = cp.diff(cp.concatenate([cp.zeros(1, cp.int32), idx])); who = cp.cumsum(who).astype(cp.int32); L3 = Look.from_buffer_copy(L); L3.top = 1e9; L3.cap = 0; s.run("swarm", tot, out, who, fr, np.int32(tot), B, s.small, np.int32(full), ca, cb, dev(L3))
    def view(s, im, t):
        """as the film shows it: white balance is left out (none before 50 s), AgX from out/galaxy/lut.npz"""
        if s.lut is None: z = np.load(f"{ROOT}/out/galaxy/lut.npz"); s.lut = {k: cp.asarray(z[k]) for k in ("medium", "high")}; s.lo, s.hi = float(z["lo"]), float(z["hi"])
        U = s.lut["high" if path.crisp(t) > .5 else "medium"]; N = U.shape[0]; x = (cp.log2(cp.maximum(im[..., :3], 1e-6)) - s.lo) / (s.hi - s.lo) * (N - 1); x = cp.clip(x, 0, N - 1.001); i = x.astype(cp.int32); f = x - i; o = cp.zeros_like(im[..., :3])
        for k in range(8): a, b, c = k & 1, (k >> 1) & 1, k >> 2; o += U[i[..., 2] + c, i[..., 1] + b, i[..., 0] + a] * ((f[..., 2] if c else 1 - f[..., 2]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 0] if a else 1 - f[..., 0]))[..., None]
        return (cp.clip(o, 0, 1)[..., ::-1] * 255 + .5).astype(cp.uint8).get()
def over(name, t, im):
    """for looking: the sketch frames of another place laid over ours (only at whole frames of 30 a second)"""
    sys.path.append(f"{ROOT}/out/web/lib"); import OpenEXR; f = f"{ROOT}/out/sk/{name}/{round(t * 30):05d}.exr"
    if not os.path.exists(f): print("no", f); return im
    with OpenEXR.File(f) as x: c = x.channels(); p = c["RGBA"].pixels if "RGBA" in c else np.stack([c[k].pixels for k in "RGBA"], 2)
    p = cv2.resize(p.astype(np.float32), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR); hi = path.PLACES[name][1]; w = 1 - place.ss(t, hi - .8, hi); p = cp.asarray(p) * w; return p + im * (1 - p[..., 3:])
if __name__ == "__main__":
    a = sys.argv[1:]; kw = dict(x.split("=", 1) for x in a if "=" in x); pos = [float(x) for x in a if "=" not in x]; pop = lambda k, d: kw.pop(k, d); fps, (W, H), every, view, layer = int(pop("fps", 60)), map(int, pop("size", "2560x1440").split("x")), int(pop("every", 1)), pop("view", ""), pop("layer", "all"); piece = pop("piece", "1/1").split("/"); blur, spp, at, out, name, only = float(pop("blur", .5)), int(pop("spp", 8)), pop("at", ""), pop("out", None), pop("name", "galaxy"), pop("only", ""); wth = pop("with", "")
    for k, v in kw.items(): setattr(place, k, type(getattr(place, k))(eval(v)))                       # any number of place.py can be tried from here
    out = f"{ROOT}/" + (out or ("look/galaxy" if view else "out/galaxy/f" + ("" if layer == "all" else "_" + layer))); os.makedirs(out, exist_ok=True); file = lambda f: f"{out}/{name}_{f:05d}.{view}" if view else f"{out}/{f:05d}.exr"
    fr = [round(float(x) * fps) for x in at.split(",")] if at else [f for f in range(round(pos[0] * fps), max(round(pos[1] * fps), round(pos[0] * fps) + 1)) if f % every == 0]; i, n = int(piece[0]) - 1, int(piece[1]); fr = fr[len(fr) * i // n:len(fr) * (i + 1) // n]; fr = [f for f in fr if view or not os.path.exists(file(f))]
    if not fr: print("nothing left to draw"); sys.exit(0)
    t_ = time.time(); d = Draw(W, H, spp, only); print(f"ready {time.time() - t_:.1f} s", flush=True)
    for f in fr:
        t = f / fps; t_ = time.time(); im = d.frame(t, layer, fps, blur); cp.cuda.Device().synchronize(); t1 = time.time()
        if wth: im = over(wth, t, im)
        if view: cv2.imwrite(file(f), d.view(im, t), [cv2.IMWRITE_JPEG_QUALITY, 93])
        else: exr.write(file(f), im.get())
        print(f"FRAME {f} t {t:.2f} {t1 - t_:.2f} s + {time.time() - t1:.2f} s, card {cp.get_default_memory_pool().total_bytes() / 1e9:.1f} GB, brightest {float(im[..., :3].max()):.1f} mean {float(im[..., :3].mean()):.3f}, shapes {getattr(d, 'nbig', 0)} of {getattr(d, 'tot', 0)} stars", flush=True)
