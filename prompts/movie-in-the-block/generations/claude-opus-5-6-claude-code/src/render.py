"""Renders The Movie in the Block on a graphics card. OIDN=<the lib folder of a Blender download for Linux> python src/render.py ...
  --times 1.2,3.5 --sheet out/look.jpg --cols 4 [--still az,el,dist,span,x,y,z]     one picture with several moments
  --frames 0-1439[:step] --out out/x                 numbered PNG files; finished ones are skipped"""
import argparse, collections, ctypes, hashlib, os, sys, time
import numpy as np, cupy as cp, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import scene, pics
ap = argparse.ArgumentParser(); a = ap.add_argument
a('--times'); a('--frames'); a('--out', default='out/x'); a('--sheet'); a('--cols', type=int, default=4); a('--size', default='1080x1920'); a('--spp', type=int, default=48); a('--tex', type=int, default=1440); a('--no-denoise', action='store_true'); a('--exposure', type=float, default=1.); a('--crop'); a('--still'); a('--seed', type=int, default=0); a('--shutter', type=float, default=.22); a('--win', type=int, default=1080)
A = ap.parse_args(); W, H = map(int, A.size.split('x')); i32, u32 = np.int32, np.uint32
cp.get_default_memory_pool().set_limit(size=int(5.5e9)); K = cp.RawModule(code=open(f'{HERE}/block.cu').read(), options=('-std=c++17', '--use_fast_math')).get_function('render')
LIB = os.environ.get('OIDN', '')      # the lib folder of a Blender download for Linux: it brings the denoiser along
class Denoiser:
    """Intel's Open Image Denoise, the copy that comes with Blender, on the same card."""
    def __init__(s):
        s.o = ctypes.CDLL(f'{LIB}/libOpenImageDenoise.so.2', mode=ctypes.RTLD_GLOBAL); o = s.o; vp = ctypes.c_void_p
        o.oidnNewDevice.restype = vp; o.oidnNewDevice.argtypes = [ctypes.c_int]; o.oidnCommitDevice.argtypes = [vp]; o.oidnNewFilter.restype = vp; o.oidnNewFilter.argtypes = [vp, ctypes.c_char_p]; o.oidnSetSharedFilterImage.argtypes = [vp, ctypes.c_char_p, vp, ctypes.c_int] + [ctypes.c_size_t] * 5; o.oidnSetFilterBool.argtypes = [vp, ctypes.c_char_p, ctypes.c_bool]; o.oidnCommitFilter.argtypes = [vp]; o.oidnExecuteFilter.argtypes = [vp]; o.oidnReleaseFilter.argtypes = [vp]; o.oidnGetDeviceError.argtypes = [vp, ctypes.POINTER(ctypes.c_char_p)]; o.oidnGetDeviceError.restype = ctypes.c_int
        s.d = o.oidnNewDevice(3); o.oidnCommitDevice(s.d); s.check()
    def check(s):
        m = ctypes.c_char_p(); c = s.o.oidnGetDeviceError(s.d, ctypes.byref(m))
        if c: raise RuntimeError(f'denoiser {c} {m.value}')
    def __call__(s, colr, alb, nrm):
        h, w, _ = colr.shape; out = cp.empty_like(colr); f = s.o.oidnNewFilter(s.d, b'RT')
        for n, x in ((b'color', colr), (b'albedo', alb), (b'normal', nrm), (b'output', out)): s.o.oidnSetSharedFilterImage(f, n, x.data.ptr, 3, w, h, 0, 0, 0)
        s.o.oidnSetFilterBool(f, b'hdr', True); cp.cuda.Stream.null.synchronize(); s.o.oidnCommitFilter(f); s.o.oidnExecuteFilter(f); s.check(); s.o.oidnReleaseFilter(f); return out
DN = None if A.no_denoise else Denoiser()
def tone(x):      # Khronos PBR Neutral: colours stay themselves, only the brightest parts roll off
    x = cp.maximum(x, 0); m = x.min(2, keepdims=True); x = x - cp.where(m < .08, m - 6.25 * m * m, .04); p = x.max(2, keepdims=True); st, de = .76, .15; d = 1 - st; n = 1 - d * d / (p + d - st); g = 1 - 1 / (de * (p - n) + 1); y = x * n / cp.maximum(p, 1e-6); y = y * (1 - g) + n * g; x = cp.where(p < st, x, y); return cp.where(x <= .0031308, x * 12.92, 1.055 * cp.maximum(x, 1e-9) ** (1 / 2.4) - .055)
MV = pics.Movie(); PW, PH = A.tex, A.tex * 16 // 9; NS = 30; PIC = cp.empty((NS, PH, PW, 4), 'u1'); HAVE = collections.OrderedDict(); SD = 2880; WIN = {}; NOLIVE = cp.zeros((1, 1, 3), 'f4')
def pack(x): y = cp.empty(x.shape, 'u1'); g = x[..., 3:]; y[..., :3] = (cp.sqrt(cp.clip(x[..., :3], 0, 1)) * 255 + .5).astype('u1'); y[..., 3:] = (cp.clip(g, 0, 1) * 255 + .5).astype('u1'); return y
SIDE = cp.stack([pack(MV.side(w, PH, SD, 2)) for w in 'lrtb'])
def window(k, end):      # the picture of the block that belongs into the window of cut k, small enough for the size the window has there
    m = WIN.get('end' if end else k)
    if m is None: return None
    t = scene.DUR - .01 if end else scene.C[k]; w = 2 * float(MV.host[int((t - pics.movie.T0) * 240), MV.window, 4]) * PW; return m[int(np.clip(np.floor(np.log2(m[0].shape[1] / max(w, 1.)) + .35), 0, len(m) - 1))]
def slot(k, end=False):      # picture k on the card, painted when it is first needed
    key = (int(k), bool(end))
    if key in HAVE: HAVE.move_to_end(key); return HAVE[key]
    s = len(HAVE) if len(HAVE) < NS else HAVE.popitem(last=False)[1]; PIC[s] = pack(MV.face(scene.tau(k, end), PW, 3, window(k, end))); HAVE[key] = s; return s
def light(t, w, h, spp, seed, end=False, live=None):      # clean light of one frame, and where the real block shows through
    st = np.array([float(v) for v in A.still.split(',')] + [0., .03]) if A.still else None; G, B = scene.frame(t, w, h, slot, st, A.shutter, end); E = scene.lamps(t); G_, B_, E_ = map(cp.asarray, (G, B, E)); out = cp.zeros((h, w, 10), 'f4'); left = spp; first = 0; lv = NOLIVE if live is None else live
    while left > 0: n = min(left, 8); K((w // 8 + 1, h // 8 + 1), (8, 8), (out, G_, B_, i32(len(B)), E_, i32(len(E)), PIC, i32(PW), i32(PH), SIDE, i32(SD), i32(w), i32(h), i32(n), i32(first), u32(seed * 7919 + 11), lv)); cp.cuda.Stream.null.synchronize(); left -= n; first += n
    out /= spp; c = cp.ascontiguousarray(out[:, :, :3])
    return (DN(c, cp.ascontiguousarray(out[:, :, 3:6]), cp.ascontiguousarray(out[:, :, 6:9])) if DN else c), out[:, :, 9:]
WS = .26      # the picture in the wax shows the block this long after its blade has passed the middle
def windows():      # the wax pictures of the block near the end of the film: the block as it is just before the film begins again
    ks = [(int(k), scene.C[k]) for k in np.nonzero(scene.C >= scene.DUR - 6.)[0]] + [('end', scene.DUR)]; h = hashlib.md5(b''.join(open(f'{HERE}/{f}', 'rb').read() for f in ('movie.py', 'movie.cu', 'scene.py', 'block.cu')) + f'{A.win} {A.exposure} {WS}'.encode()).hexdigest()[:10]; q = f'{HERE}/../out/win_{h}.npy'; ww, wh = A.win, A.win * 16 // 9
    def put(k, im):      # 8 bits of light as square roots, and ever smaller copies
        x = cp.asarray(im, 'f4') / 255; x = cp.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); g = (x * cp.asarray([.2126, .7152, .0722], 'f4')).sum(2, keepdims=True); x = cp.clip((g + (x - g) * 1.14) * 1.16, 0, 1); L = []      # a little stronger, because wax makes everything softer
        while x.shape[1] >= 8: L.append(pack(cp.concatenate([x, cp.zeros(x.shape[:2] + (1,), 'f4')], 2))); a_, b_ = x.shape[0] // 2 * 2, x.shape[1] // 2 * 2; x = x[:a_, :b_]; x = (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4
        WIN[k] = [cp.ascontiguousarray(v) for v in L]; HAVE.clear()
    if os.path.exists(q): D = np.load(q); [put(k, D[i]) for i, (k, _) in enumerate(ks)]; return
    t0 = time.time(); D = [cp.asnumpy(cp.clip(tone(light(c - scene.DUR + WS, ww, wh, 64, 900 + i)[0] * A.exposure) * 255 + .5, 0, 255).astype('u1')) for i, (k, c) in enumerate(ks)]
    for i, (k, _) in enumerate(ks): put(k, D[i])
    os.makedirs(os.path.dirname(q), exist_ok=True); np.save(q + '.tmp.npy', np.stack(D)); os.replace(q + '.tmp.npy', q); print(f'{len(ks)} pictures of the block for the wax, {time.time() - t0:.0f} s', flush=True)
def shot(t, seed=0):
    t = t % scene.DUR; old = t + scene.DUR if t < .5 else t if t > scene.DUR - .45 else None
    if old is None or A.still: c = light(t, W, H, A.spp, seed)[0]
    else: L = cp.ascontiguousarray(light(old - scene.DUR, W, H, A.spp, seed)[0]); c, m = light(old, W, H, A.spp, seed + 5000, True, L); c = c + L * m      # the old film ends: above its last blade is the real block
    y = tone(c * A.exposure); rs = cp.random.RandomState(seed + 5); y = y + (rs.standard_normal((H, W, 1), 'f4') * .0050 + rs.standard_normal((H, W, 3), 'f4') * .0022) * (W / 1080) ** .5; return cp.asnumpy(cp.clip(y * 255 + .5, 0, 255).astype('u1'))[:, :, ::-1].copy()
windows()
if A.times:
    T = [float(x) for x in A.times.split(',')] if ':' not in A.times else list(np.arange(*[float(x) for x in A.times.split(':')])); t0 = time.time(); P = [shot(t, int(round(t * 60))) for t in T]; print(f'{(time.time() - t0) / len(T):.2f} s a picture', flush=True)
    if A.crop: x, y, w, h = map(int, A.crop.split(',')); P = [p[y:y + h, x:x + w] for p in P]
    for p, t in zip(P, T): cv2.putText(p, f'{t:g}', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 1, cv2.LINE_AA) if len(P) > 1 else None
    while len(P) % A.cols and len(P) > A.cols: P.append(np.zeros_like(P[0]))
    os.makedirs(os.path.dirname(A.sheet) or '.', exist_ok=True); cv2.imwrite(A.sheet, np.vstack([np.hstack(P[i:i + A.cols]) for i in range(0, len(P), A.cols)]), [cv2.IMWRITE_JPEG_QUALITY, 93]); print('saved', A.sheet)
if A.frames:
    os.makedirs(A.out, exist_ok=True); F = []
    for part in A.frames.split(','): part, st = (part.split(':') + ['1'])[:2]; lo, hi = (part.split('-') + [part])[:2]; F += list(range(int(lo), int(hi) + 1, int(st)))
    from concurrent.futures import ThreadPoolExecutor
    def save(n, p): q = f'{A.out}/f{n:04d}.png'; cv2.imwrite(q[:-4] + '.tmp.png', p, [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.replace(q[:-4] + '.tmp.png', q)
    with ThreadPoolExecutor(3) as ex:
        t0 = time.time(); jobs = []; done = 0
        for n in F:
            if os.path.exists(f'{A.out}/f{n:04d}.png'): continue
            jobs.append(ex.submit(save, n, shot(n / scene.FPS, n + A.seed))); done += 1
            if done % 20 == 0: print(f'{n} {(time.time() - t0) / done:.2f} s a frame', flush=True)
        for j in jobs: j.result()
    print(f'FRAMES OK {done} in {time.time() - t0:.0f} s', flush=True)
