"""Renders moments of Into the Ink on a graphics card. OIDN=<the lib folder of a Blender download for Linux> python src/render.py ...
  --times 0,3.5,12 --sheet out/look.jpg --cols 6     one picture with several moments side by side
  --frames 0-1799[:step] --out out/x                 numbered PNG files f0000.png ...; finished ones are skipped"""
import argparse, ctypes, importlib, os, sys, time
import numpy as np, cupy as cp, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import scene
ap = argparse.ArgumentParser(); a = ap.add_argument
a('--times'); a('--frames'); a('--out', default='out/x'); a('--sheet'); a('--cols', type=int, default=6); a('--size', default='1080x1920'); a('--spp', type=int, default=128); a('--no-denoise', action='store_true'); a('--exposure', type=float, default=1.0); a('--crop'); a('--levels', action='store_true'); a('--seed', type=int, default=0); a('--no-grain', action='store_true')
A = ap.parse_args(); W, H = map(int, A.size.split('x'))
MOD = cp.RawModule(code=open(f'{HERE}/ink.cu').read(), options=('-std=c++17', '--use_fast_math')); K = MOD.get_function('render'); KE = MOD.get_function('envtable')
i32, u32, f32 = np.int32, np.uint32, np.float32
def light(t): E = cp.asarray(scene.lights(t)); tab = cp.zeros(256 * 128, 'f4'); KE((256 * 128 // 64 + 1,), (64,), (tab, E)); c = cp.cumsum(tab.astype('f8')); return E, (c / c[-1]).astype('f4')
class Denoiser:
    """Intel's Open Image Denoise, the copy that comes with Blender, on the same card."""
    def __init__(s):
        lib = os.environ['OIDN']; s.o = ctypes.CDLL(f'{lib}/libOpenImageDenoise.so.2', mode=ctypes.RTLD_GLOBAL); o = s.o; vp = ctypes.c_void_p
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
def tone(x):
    """Khronos PBR Neutral, as in the ink film: colours stay themselves, only the brightest parts roll off."""
    x = cp.maximum(x, 0); m = x.min(2, keepdims=True); x = x - cp.where(m < .08, m - 6.25 * m * m, .04); p = x.max(2, keepdims=True); st, de = .76, .15; d = 1 - st; n = 1 - d * d / (p + d - st); g = 1 - 1 / (de * (p - n) + 1); y = x * n / cp.maximum(p, 1e-6); y = y * (1 - g) + n * g; x = cp.where(p < st, x, y); return cp.where(x <= .0031308, x * 12.92, 1.055 * cp.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def shot(t, seed=0):
    E, cdf = light(t); L, n0, G, d, r = scene.frame(t); L_ = cp.asarray(L); G_ = cp.asarray(G); d_ = cp.asarray(d if len(d) else np.zeros((1, 10), 'f4')); r_ = cp.asarray(r if len(r) else np.zeros((1, 6), 'f4')); out = cp.zeros((H, W, 9), 'f4'); left = A.spp; first = 0
    while left > 0:
        n = min(left, 64); K((W // 8 + 1, H // 8 + 1), (8, 8), (out, L_, i32(len(L)), i32(n0), G_, d_, i32(len(d)), r_, i32(len(r)), E, cdf, i32(W), i32(H), i32(n), i32(first), u32(seed * 7919 + 11), f32(1080 / W))); left -= n; first += n
    out /= A.spp; c = out[:, :, :3] * (A.exposure * float(G[7])); c = cp.ascontiguousarray(c)
    if DN: c = DN(c, cp.ascontiguousarray(out[:, :, 3:6]), cp.ascontiguousarray(out[:, :, 6:9]))
    y = tone(c); rs = cp.random.RandomState(seed + 5); y = y + (rs.standard_normal((H, W, 1), 'f4') * .0055 + rs.standard_normal((H, W, 3), 'f4') * .0025) * (W / 1080) ** .5 * (not A.no_grain); return cp.asnumpy(cp.clip(y * 255 + .5, 0, 255).astype('u1'))[:, :, ::-1].copy()
if A.times:
    T = [float(x) for x in A.times.split(',')] if ':' not in A.times else list(np.arange(*[float(x) for x in A.times.split(':')])); t0 = time.time(); P = [shot(t, int(t * 60)) for t in T]; print(f'{(time.time() - t0) / len(T):.2f} s a picture', flush=True); print(' '.join(f'{t:.1f}:{p.mean():.0f}/{np.percentile(p.max(2), 97):.0f}' for p, t in zip(P, T)) if A.levels else '')
    if A.crop: x, y, w, h = map(int, A.crop.split(',')); P = [p[y:y + h, x:x + w] for p in P]
    for p, t in zip(P, T): cv2.putText(p, f'{t:g}', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 1, cv2.LINE_AA) if len(P) > 1 else None
    while len(P) % A.cols and len(P) > A.cols: P.append(np.zeros_like(P[0]))
    os.makedirs(os.path.dirname(A.sheet) or '.', exist_ok=True); cv2.imwrite(A.sheet, np.vstack([np.hstack(P[i:i + A.cols]) for i in range(0, len(P), A.cols)]), [cv2.IMWRITE_JPEG_QUALITY, 92]); print('saved', A.sheet)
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
    import resource; print(f'FRAMES OK {done} in {time.time() - t0:.0f} s, memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB, card {cp.get_default_memory_pool().total_bytes() / 1e9:.1f} GB', flush=True)
