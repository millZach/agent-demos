"""The gas of the cloud on one graphics card: builds the noise, puts the shapes into nested boxes, lets the light of eight stars through them, and draws pictures. See cloud/draw.py for the way to call it."""
import cupy as cp, numpy as np, math, os, sys, time, warnings; warnings.filterwarnings("ignore")
from cupy.cuda import texture as tx, runtime as rt
import path, shapes
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SET = dict(NL=7, H0=.5, QQ=2.32, ELL=.17, CELLS=5., DISP=.8, DENSE=22., HALO=.03, STEP=.13, FINE=.015, VEIL=.0004, FAR=15., FRONT=.35, DRIFT=.012, THIN=5., DU0=42.9, DU1=.6, DU2=.8, EDGE=.1, SOFT=0., HALO2=.02, HEART=2.6, INNER=.3, VC=2.2, HOT=6., AMP=.28, AMP1=.45, NEAR=1, AMO=.8,          # boxes, size of the lumps, how far noise moves a surface, density
           KR=.76, KG=1.0, KB=1.30, ALR=.92, ALG=.79, ALB=.63, SMR=.70, SMG=.77, SMB=.88, RU0=.6, RUR=.80, RUG=.50, RUB=.32, AMR=.010, AMG=.012, AMB=.018, MS=.18, MX=.40, POR=2.3, CUR=.2, NEARV=2.4, CUW=9., CUS=50., PO0=.65, PO1=.15, LOP=.2, TW=1.7, WDO=1.7,
           FLW=16., FLOW=.28, WIND=.15, FLT=1.5, SX=1.55, SY=9.5, SZ=1.15, COMB=.7, COA=3.3, COB=.8, VST=.5, DST=.05, WRN=.10, WR0=.02, WRP=.03, WA0=3.2, WA1=5.2, WB0=15., WB1=24., TH0=.2, BIN=.9, BIL=.6, THR=.55, RIM=3., RIO=.02, RIW=.035, STS=0., STW=9., SOG=.25, FDN=2.6, CO2=.2, HO0=.05, HO1=.25, AO0=.12, AO1=1., CUT0=2.5, CUT1=12., ERO=1.1, EY0=16., EY1=26., ES0=.5, ES1=1.3, PAT=1., PAG=1.3, PAS=.7, CRU=.35, CRW=.35, CA2=.03, SPK=.9, LON=.6, NFT=.9, VPK=1.6, FNE=1, CRB=1.5, LMP=.6, LM0=.55, LM1=1.3, NL0=.35, NL1=1., CUB=0., UP=2., WIDE=2.5, SOFTN=2, PHA=1.)          # flow: size of the whirls in lumps, speed, wind, seconds until it rests; the bright star; fibres combed away from it; rims; dark strands            # dust swallows more blue than red (K); what it throws back is bone (AL) or rust (RU), thin veils turn smoke blue by themselves; faint light from everywhere (AM); second bounces (MS, MX); how full of gaps the body is (POR, PO0)
T0 = 41.2; TURN = path.roll(T0)                                                                                 # the cloud stands upright in the picture at 41.2 s
def tex(a, wrap=False, linear=True):
    """array depth x height x width (x 4) -> texture with coordinates 0 to 1"""
    ch = a.shape[3] if a.ndim == 4 else 1; bits = 16 if a.dtype == cp.float16 else 32; d = tx.ChannelFormatDescriptor(*([bits] * ch + [0] * (4 - ch)), rt.cudaChannelFormatKindFloat); A = tx.CUDAarray(d, a.shape[2], a.shape[1], a.shape[0]); A.copy_from(a.reshape(a.shape[0], a.shape[1], -1) if ch > 1 else a)
    m = rt.cudaAddressModeWrap if wrap else rt.cudaAddressModeClamp; return tx.TextureObject(tx.ResourceDescriptor(rt.cudaResourceTypeArray, cuArr=A), tx.TextureDescriptor([m] * 3, rt.cudaFilterModeLinear if linear else rt.cudaFilterModePoint, rt.cudaReadModeElementType, normalizedCoords=1))
def Rm(a, x):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array({"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[x])
def camera(t):
    """the same as stage.camera_matrix, without Blender, plus the turn of the cloud: place, right, up, forward, tan(half width), distance"""
    y, p = path.drift(t); A = Rm(TURN, "Y") @ Rm(y, "Z") @ Rm(-p, "X"); B = A @ Rm(90, "X") @ Rm(path.roll(t), "Z"); D = path.distance("cloud", t); return np.r_[A @ [0, -D, 0], B[:, 0], B[:, 1], -B[:, 2], 18 / path.lens(t), D, t, 0]
class Gas:
    def __init__(s, N=256, tileN=128, moving=False, **kw):
        t = time.time(); s.N = N; s.set = dict(SET); s.set.update({k: float(v) for k, v in kw.items() if k in SET}); shapes.OPT.update({k: float(v) for k, v in kw.items() if k in shapes.OPT}); s.set["NL"] = int(s.set["NL"]); f = lambda k, v: f"-D{k}={int(v)}" if k in ("NL", "NEAR") else f"-D{k}={v:.7g}f" if "." in f"{v:.7g}" or "e" in f"{v:.7g}" else f"-D{k}={v:.7g}.f"
        s.set["LQ"] = math.log(s.set["QQ"]); s.k = cp.RawModule(code=open(f"{HERE}/gas_cuda.txt").read(), options=("-std=c++17", "--use_fast_math", f"-DNG={N}.f", *[f(k, v) for k, v in s.set.items()])); s.f = {n: s.k.get_function(n) for n in ("tile", "shapes", "bake", "light", "march", "stars", "view", "glow", "soften", "flow")}; s.L = cp.asarray(shapes.lights()); s.nL = len(s.L)
        s.tl = s.noise(tileN); s.bn = s.blue(); lut = f"{ROOT}/out/cloud/agx.png"; s.lut = None
        if os.path.exists(lut): import cv2; a = cv2.imread(lut, cv2.IMREAD_UNCHANGED)[:, :, ::-1].reshape(65, 65, 65, 3).astype(np.float32) / 65535; s.lut = tex(cp.asarray(np.concatenate([a, a[..., :1]], -1).copy()))
        s.build(0.); cp.cuda.Device().synchronize(); print(f"gas built in {time.time() - t:.1f} s, {cp.get_default_memory_pool().total_bytes() / 1e9:.1f} GB + textures", flush=True)
    def run(s, name, n, *a, block=256): s.f[name](((n + block - 1) // block,), (block,), a)
    def noise(s, N):
        """two tiles: tl = billows, long curled threads, two smooth fields; t2 = billows, short curly threads, two smooth fields. The patterns are made on N points and worked out on UP times as many, otherwise thin threads turn into steps, seen as fine even stripes"""
        U = int(s.set["UP"]); n = N * U; rng = cp.random.RandomState(7); k = cp.fft.fftfreq(N) * N; kz, ky, kx = cp.meshgrid(k, k, k, indexing="ij"); q = cp.sqrt(kx ** 2 + ky ** 2 + kz ** 2); q[0, 0, 0] = 1
        def field(p, lo, hi): w = cp.fft.fftn(rng.standard_normal((N, N, N), dtype=cp.float32)); return w * q ** -p * cp.exp(-(lo / q) ** 4) * cp.exp(-(q / hi) ** 2)
        def back(w):
            if U > 1: a = (n - N) // 2; w = cp.fft.ifftshift(cp.pad(cp.fft.fftshift(w), a))
            return cp.fft.ifftn(w).real.astype(cp.float32)
        unit = lambda a: (a - a.mean()) / a.std(); A = [field(2.9, 1.5, 24) for _ in range(3)]; V = cp.stack([unit(back(1j * (b * C - c * B))) for (b, C, c, B) in ((ky, A[2], kz, A[1]), (kz, A[0], kx, A[2]), (kx, A[1], ky, A[0]))] + [cp.zeros((n, n, n), cp.float32)], -1); del A; V = tex(V, True)
        def tile(g, carry, steps): G = cp.stack([unit(back(field(*a))) for a in g], -1); o = cp.zeros((n, n, n, 4), cp.float32); G = tex(G, True); s.run("tile", n ** 3, o, np.int32(n), V, G, np.float32(carry), np.int32(steps), np.int32(5)); o -= o.mean((0, 1, 2)); o /= o.std((0, 1, 2)); s.half = tex(o.reshape(n // 2, 2, n // 2, 2, n // 2, 2, 4).mean((1, 3, 5)).astype(cp.float16), True); return tex(o.astype(cp.float16), True)
        a = tile([(1.6, 3.5, 14)] * 2 + [(2.2, 3.2, 9)] * 2, .10, 40); s.t2 = tile([(2., 3., 18)] * 2 + [(2.2, 3.2, 9)] * 2, s.set["CA2"], 16); s.t3 = s.half if U > 1 else s.t2; cp.ndarray((1,), cp.uint64, s.k.get_global("T3"))[:] = cp.asarray([s.t3.ptr], cp.uint64); del V; cp.get_default_memory_pool().free_all_blocks(); return a
    def blue(s, n=128):
        """four independent patterns of blue noise: no clumps, no lines, every value equally often"""
        r = cp.random.RandomState(3); f = cp.fft.fftfreq(n); q = cp.hypot(f[:, None], f[None]); hp = 1 - cp.exp(-(q / .3) ** 2); x = r.random_sample((4, n, n))
        for _ in range(60): y = cp.fft.ifft2(cp.fft.fft2(x) * hp).real.reshape(4, -1); x = ((cp.argsort(cp.argsort(y, 1), 1) + .5) / n ** 2).reshape(4, n, n)
        return cp.ascontiguousarray(x.transpose(1, 2, 0).astype(cp.float32))
    def softer(s, a, n):
        b = cp.empty_like(a)
        for _ in range(n): s.run("soften", s.N ** 3, a, b, np.int32(s.N)); a, b = b, a
        return a
    def table(s, T): return cp.asarray(np.array([t.ptr for t in T], np.uint64))
    def build(s, t):
        """shapes, density and light in the nested boxes, t seconds after 41.2 s"""
        N, NL = s.N, s.set["NL"]; S = cp.asarray(shapes.shapes()); s.M_ = []; D = []
        for l in range(NL): a = cp.empty((N, N, N, 4), cp.float32); s.run("shapes", N ** 3, a, np.int32(N), np.int32(l), S, np.int32(len(S)), s.tl, np.float32(t)); s.M_.append(tex(a.astype(cp.float16)))
        s.M = s.table(s.M_)
        for l in range(NL): b = cp.empty((N, N, N), cp.float32); s.run("bake", N ** 3, b, np.int32(N), np.int32(l), s.M, s.tl, s.t2, np.float32(t)); D.append(tex(b.astype(cp.float16)))
        if not hasattr(s, "F"):
            tt = np.linspace(36., 47., 1101); dd = np.log2([1.5e0 ** -1 * path.distance("cloud", x) for x in tt]); w = cp.asarray(np.interp(np.linspace(-8, 8, 257), dd, tt - T0), cp.float32); s.F_ = []
            for l in range(NL): a_ = cp.empty((96, 96, 96, 4), cp.float32); s.run("flow", 96 ** 3, a_, np.int32(96), np.int32(l), s.tl, w, np.int32(257)); s.F_.append(tex(a_))
            s.F = s.table(s.F_)
        s.D_ = D; s.D = s.table(D); s.A_, s.B_ = [], []
        for l in range(NL):
            for first, to in ((0, s.A_), (4, s.B_)): s.run("light", N ** 3, a, np.int32(N), np.int32(l), s.D, s.L, np.int32(first), np.int32(s.nL), np.int32(72)); b = s.softer(a, int(s.set["SOFTN"])); to.append(tex(b.astype(cp.float16)))
        s.A, s.B = s.table(s.A_), s.table(s.B_)
    def draw(s, t, W, H, spp=16, layer="all", fps=60, blur=.5, points=None, gain=1., lamps=None, glow=1., amb=0.):
        """-> picture H x W x 4 on the card: light with coverage, as exposed"""
        n = 48; C = cp.asarray(np.array([camera(t + ((i + .5) / n - .5) * blur / fps) for i in range(n)], np.float32)); acc = cp.zeros((H, W, 4), cp.float32); L = s.L.copy(); L[:, 4:7] *= 1 if lamps is None else cp.asarray(np.array(lamps, np.float32))[:, None]; la = np.int32({"all": 0, "front": 1, "back": 2}[layer]); rows = 256
        for q in range(spp):
            for y in range(0, H, rows): s.f["march"](((W + 7) // 8, (rows + 7) // 8), (8, 8), (acc, np.int32(W), np.int32(H), np.int32(y), np.int32(rows), np.int32(q), np.int32(spp), C, np.int32(n), s.F, s.M, s.A, s.B, s.tl, s.t2, L, np.int32(s.nL), la, np.float32(t - T0), s.bn, np.int32(round(t * 60)), np.float32(t), np.float32(glow), np.float32(amb)))
        if points is not None and len(points): P = cp.asarray(np.asarray(points, np.float32)); C2 = C[::3]; s.run("stars", len(P) * len(C2), acc, np.int32(W), np.int32(H), C2, np.int32(len(C2)), s.F, s.M, s.tl, s.t2, P, np.int32(len(P)), la, np.float32(t - T0), np.float32(gain), np.float32(W / 2560 if W >= 1280 else .5 + .0 * W), block=16)
        return acc
    def view(s, a): o = cp.empty(a.shape[0] * a.shape[1] * 3, cp.uint8); s.run("view", a.shape[0] * a.shape[1], a, o, np.int32(a.shape[0] * a.shape[1]), s.lut); return o.reshape(a.shape[0], a.shape[1], 3).get()
