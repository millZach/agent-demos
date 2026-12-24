"""The two close-ups round the great storm: the same weather as in the whole globe, computed again on a much finer grid for its last piece of time.
WHO=planck gpu env PYTHONPATH=lib py/bin/python giant/near.py run=m [n1=8192] [n2=8192] [t1=.26] [t2=.12]      -> out/giant/run_<run>_w1/*.npy, run_<run>_w2/*.npy (float16), needs run_<run>/then.npy (sim.py save=.26)
Plane = stereographic round the storm (giant/FROM_SKIN.md), w1 1.0 rad across, w2 0.24 rad, w2 inside w1. Row 0 = south.
The wind here = the wind of the coarser run + the wind of everything it could not hold: q here minus q there. So the large forms stay the same clouds, and the small ones live their own life. Along the rim the values of the coarser run flow in."""
import json, math, os, pickle, sys, time, numpy as np, cupy as cp
from cupyx.scipy import fft as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from belts import *; from flow import SRC
A = dict(a.split("=", 1) for a in reversed(sys.argv[1:]) if "=" in a); get = lambda k, d: type(d)(A.get(k, d)); f4 = np.float32; run = A["run"]; t0 = time.time(); out_ = A.get("name", run)
CIN, K1, PP, L = get("cin", .62), get("k1", 70.), get("p", .5), 1 / get("aL", 62.); TB, TW, TN, TH, TD = get("tb", 1.3), get("tw", .34), get("tn", .20), get("th", .8), get("td", 2.5); EACH = 4; LC_, BC_ = np.radians(LC), np.radians(BC)
SIZES = dict(w1=(1., get("n1", 8192), get("t1", .26)), w2=(.24, get("n2", 8192), get("t2", .12)))
MORE = r"""
__device__ __forceinline__ float cl(const float* a, float X, float Y, int m){ X=X<0?0:X>m-1.001f?m-1.001f:X; Y=Y<0?0:Y>m-1.001f?m-1.001f:Y; int i=(int)X, j=(int)Y; float f=X-i, g=Y-j; const float *r=a+(size_t)j*m+i, *s=r+m; return (r[0]*(1-f)+r[1]*f)*(1-g)+(s[0]*(1-f)+s[1]*f)*g; }
__device__ __forceinline__ float big(const float* A, const float* B, float f, int k, float X, float Y, int m){ size_t o=(size_t)k*m*m; return cl(A+o,X,Y,m)*(1-f)+cl(B+o,X,Y,m)*f; }
// what the coarser run does not know: q here - q there, fading out towards the rim
extern "C" __global__ void rest(const float* q, const float* A, const float* B, float f, float* o, int n, int m){
  int i=blockIdx.x*blockDim.x+threadIdx.x, j=blockIdx.y*blockDim.y+threadIdx.y; if(i>=n||j>=n) return; size_t k=(size_t)j*n+i; float s=(float)m/n, r=fmaxf(fabsf(i+.5f-n/2),fabsf(j+.5f-n/2))/n; o[k]=(q[k]-big(A,B,f,0,(i+.5f)*s-.5f,(j+.5f)*s-.5f,m))*(1-st(r,.43f,.485f));
}
extern "C" __global__ void carry2(const float* q, const float* T, const float* u, const float* v, const float* A, const float* B, float f, const float* QM, const float* C0, const float* H0, const float* noise, const float* K, const float* P, float* qo, float* To, int n, int m, int cx, int ox, int oy, float c){
  int i=blockIdx.x*blockDim.x+threadIdx.x, j=blockIdx.y*blockDim.y+threadIdx.y; if(i>=n||j>=n) return; size_t k=(size_t)j*n+i, N=(size_t)n*n; float s=(float)m/n;
#define PX(X) (((X)+.5f)*s-.5f)
  float I=PX(i), J=PX(j), a=u[k]+big(A,B,f,1,I,J,m), b=v[k]+big(A,B,f,2,I,J,m), xm=i-.5f*c*a, ym=j-.5f*c*b; a=bil(u,xm,ym,n,n)+big(A,B,f,1,PX(xm),PX(ym),m); b=bil(v,xm,ym,n,n)+big(A,B,f,2,PX(xm),PX(ym),m); float X=i-c*a, Y=j-c*b;
  { float ex=i-P[0], ey=j-P[1], e=sqrtf(ex*ex/(P[2]*P[2])+ey*ey/(P[3]*P[3])); if(e<1.1f){ float w=P[4]*(1-st(e,.90f,1.08f)); X+=ex*w; Y+=ey*w; } }
  X=X<2?2:X>n-4?n-4:X; Y=Y<2?2:Y>n-4?n-4:Y; int i0=(int)floorf(X), j0=(int)floorf(Y); float px[TAPS], py[TAPS]; w6(X-i0,px); w6(Y-j0,py); float s_[5]={0,0,0,0,0};
  for(int y=0;y<TAPS;y++){ size_t r=(size_t)(j0-2+y)*n+i0-2; float p[5]={0,0,0,0,0}; for(int x=0;x<TAPS;x++){ p[0]+=px[x]*q[r+x]; for(int l=0;l<4;l++) p[l+1]+=px[x]*T[l*N+r+x]; } for(int l=0;l<5;l++) s_[l]+=py[y]*p[l]; }
  float o[5], g=cl(C0,(i+.5f)*cx/n-.5f,(j+.5f)*cx/n-.5f,cx), z=noise[(size_t)((j+oy)&(n-1))*n+((i+ox)&(n-1))]; o[0]=(s_[0]+cl(QM,PX(X),PX(Y),m)-cl(QM,I,J,m))*K[0]; o[1]=s_[1]+(g-s_[1])*K[1]; o[2]=s_[2]*K[2]; o[3]=s_[3]*K[3]+K[4]*z; g=cl(H0,(i+.5f)*cx/n-.5f,(j+.5f)*cx/n-.5f,cx); o[4]=s_[4]+(g-s_[4])*K[5];
  float r=fmaxf(fabsf(i+.5f-n/2),fabsf(j+.5f-n/2))/n, w=st(r,.470f,.494f); if(w>0){ o[0]+=(big(A,B,f,0,I,J,m)-o[0])*w; for(int l=0;l<4;l++) o[l+1]+=(big(A,B,f,l+3,I,J,m)-o[l+1])*w; } qo[k]=o[0]; for(int l=0;l<4;l++) To[l*N+k]=o[l+1];
}
__device__ __forceinline__ void cub(float t, float* w){ w[0]=-.5f*t+t*t-.5f*t*t*t; w[1]=1-2.5f*t*t+1.5f*t*t*t; w[2]=.5f*t+2*t*t-1.5f*t*t*t; w[3]=-.5f*t*t+.5f*t*t*t; }
extern "C" __global__ void take(const float* a, const float* X, const float* Y, float* o, long n, int nx, int ny){
  long id=(long)blockIdx.x*blockDim.x+threadIdx.x; if(id>=n) return; float x=X[id], y=Y[id]; int i=(int)floorf(x), j=(int)floorf(y); float p[4], q[4]; cub(x-i,p); cub(y-j,q); float s=0; for(int m=0;m<4;m++){ int r=j-1+m; r=r<0?0:r>=ny?ny-1:r; float t=0; for(int k=0;k<4;k++){ int c=i-1+k; c=c<0?0:c>=nx?nx-1:c; t+=p[k]*a[(size_t)r*nx+c]; } s+=q[m]*t; } o[id]=s;
}
"""
M_ = cp.RawModule(code=SRC.replace("CIN)", f"{CIN:.4f}f)") + MORE); splat, hold, rest, carry2, take = (M_.get_function(k) for k in ("splat", "hold", "rest", "carry2", "take"))
E3, N3, C3 = np.array([-np.sin(LC_), np.cos(LC_), 0]), np.array([-np.sin(BC_) * np.cos(LC_), -np.sin(BC_) * np.sin(LC_), np.cos(BC_)]), np.array([np.cos(BC_) * np.cos(LC_), np.cos(BC_) * np.sin(LC_), np.sin(BC_)])
def globe(a, b): s = a * a + b * b; p = (C3 * (4 - s)[..., None] + 4 * (E3 * a[..., None] + N3 * b[..., None])) / (4 + s)[..., None]; return np.arctan2(p[..., 1], p[..., 0]), np.arcsin(p[..., 2])
def plane(L, B): p = np.stack([np.cos(B) * np.cos(L), np.cos(B) * np.sin(L), np.sin(B)], -1); k = 2 / np.maximum(1 + p @ C3, 1e-3); return k * (p @ E3), k * (p @ N3)
def resample(a, X, Y): o = cp.empty(X.shape, cp.float32); take(((-(-X.size // 256)) * 256,), (256,), (a, X.ravel(), Y.ravel(), o, np.int64(X.size), np.int32(a.shape[1]), np.int32(a.shape[0]))); return o
S_ = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def lively(x, y):
    """how many of the small storms that could be born at a place really are (0 to 1), and how much of them is white cloud"""
    d = np.hypot(x / STORM[0], y / STORM[1]); rim = S_(d, .80, .95) * (1 - S_(d, 1.15, 1.45)); wake = S_(-x, .10, .17) * (1 - S_(-x, .42, .50)) * S_(y, -.02, .05) * (1 - S_(y, .17, .24)) * S_(d, 1., 1.2); return np.maximum(np.maximum(rim, .8 * wake), .05 * S_(d, 1.3, 1.6)), np.maximum(rim, .7 * wake)
def window(which, times, frames, place, K, log):
    """one close-up. frames[k] = the 7 fields of the coarser run at times[k] (host), place = how to find them; K = whole globe's things; log = its storms. Returns the fields and, for the next finer one, its own frames"""
    wide, n, long = SIZES[which]; times = [float(x) for x in times]; dx = wide / n; m = min(n, 2048); end = times[-1]; t = max(end - long, times[0]); f = ((np.arange(m) + .5) / m - .5) * wide; a, b = np.meshgrid(f, f); lon, lat = globe(a, b); my = np.log(np.tan(np.pi / 4 + lat / 2)); X, Y, turn = place(a, b, lon, my, f[1] - f[0]); X, Y = cp.asarray(X.astype(f4)), cp.asarray(Y.astype(f4)); turn = turn and [cp.asarray(z.astype(f4)) for z in turn]
    def big(k):
        g = cp.asarray(frames[k]).astype(cp.float32); g = cp.stack([resample(z, X, Y) for z in g])
        if turn: u, v = g[1] * turn[0] + g[2] * turn[1], g[2] * turn[0] - g[1] * turn[1]; g[1], g[2] = u, v          # from the plane of the big map into this one
        return g
    g_ = np.arange(cx := 512); g_ = ((g_ + .5) / cx - .5) * wide; lo, la = globe(*np.meshgrid(g_, g_)); C0, H0 = (cp.asarray(fn(lo, np.degrees(la), K["seed"]).astype(f4)) for fn in (home, hue)); QM = cp.asarray(np.interp(my, K["y"], K["Q"]).astype(f4))
    kx = cp.asarray((2 * np.pi * np.fft.rfftfreq(n, dx)).astype(f4))[None]; ky = cp.asarray((2 * np.pi * np.fft.fftfreq(n, dx)).astype(f4))[:, None]; k2 = kx ** 2 + ky ** 2; cp.random.seed(K["seed"] + n + int(wide * 100)); k_ = cp.sqrt(k2); amp = cp.where(k_ > 25, cp.maximum(k_, 1.) ** -1.45, 0) * cp.exp(-(k_ * dx / 2.) ** 4) * (math.sqrt(2 * math.pi * .9 * 25 ** .9) / dx); noise = cf.irfft2(cf.rfft2(cp.random.standard_normal((n, n), dtype=cp.float32)) * amp, s=(n, n)).astype(cp.float32); del k_, amp; inv = (-(1 + k2 / K1 ** 2) ** PP / (k2 + 1 / L ** 2)).astype(cp.float32); del k2; cp.get_default_memory_pool().free_all_blocks()
    i0 = int(np.searchsorted(times, t, "right") - 1); i0 = min(max(i0, 0), len(times) - 2); P0, P1 = big(i0), big(i0 + 1); w = (t - times[i0]) / (times[i0 + 1] - times[i0]); fine = (cp.arange(n, dtype=cp.float32) + .5) * m / n - .5; gx, gy = cp.meshgrid(fine, fine); start = [(resample(P0[k], gx, gy) * (1 - w) + resample(P1[k], gx, gy) * w).astype(cp.float32) for k in (0, 3, 4, 5, 6)]; del gx, gy; q = start[0]; C = cp.stack(start[1:]); del start; qo, Co = cp.empty_like(q), cp.empty_like(C); d = cp.empty_like(q); rng = np.random.default_rng(K["seed"] + n); cp.get_default_memory_pool().free_all_blocks()
    to = lambda a: a / dx + n / 2 - .5; born, patch = log; keep_t, keep_f = [], []; own = np.zeros((0, 10)); s0 = dict(w1=.0011, w2=.00028)[which] * get("small", 1.); rate = dict(w1=7000., w2=26000.)[which] * get("many", 1.); inner = dict(w1=.24, w2=0.)[which]; r_ = int(.132 / dx)
    H = [h for h in held()["big"]] + [h for h in held()["hole"]] if which == "w1" else held()["big"]; print(f"{which}: {n} x {n}, {dx:.2e} rad a pixel, from t {t:.3f} to {end:.3f}, ready {time.time() - t0:.1f} s", flush=True)
    def fire(fn, h, R, *more): h = np.asarray(h, f4).reshape(-1, 8); k = len(h); k and fn(((int(-(-(k * (2 * R + 1) ** 2) // 256))) * 256,), (256,), (cp.asarray(h), np.int32(k), q, C, np.int32(n), np.int32(n), np.int32(R), np.int32(0), *more))
    def storms(rows, size):
        """in three groups by size, so that small ones do not cost as much as large ones"""
        r = rows[:, 2] * rows[:, 3]; ok = (np.abs(rows[:, 0] - n / 2) < n / 2 + 3 * r) & (np.abs(rows[:, 1] - n / 2) < n / 2 + 3 * r); rows, r = rows[ok], r[ok]
        if len(rows):
            for lo, hi in ((0, .12), (.12, .35), (.35, 1.01)): g = rows[(r > lo * r.max()) & (r <= hi * r.max())]; len(g) and fire(splat, g, int(3 * (g[:, 2] * g[:, 3]).max()) + 1)
    def clusters(dt):
        """fresh small storms and white tops, born in groups. They belong to the outer rim of the great storm, where it rubs against the belts, and into the torn wake up and to the left of it. Between the eye and the rim there are none: the wind there runs side by side at different speeds and draws everything out into long threads"""
        k = rng.poisson(rate * dt / 9.); each = rng.poisson(9, k); c = np.repeat(np.arange(k), each); e = len(c); x, y = rng.uniform(-.5, .5, (2, k)) * wide; f, d_, kind = rng.uniform(0, 2 * np.pi, k), rng.uniform(.80, 1.25, k), rng.random(k); on = kind < .45; x, y = np.where(on, d_ * np.cos(f) * STORM[0], x), np.where(on, d_ * np.sin(f) * STORM[1], y); on = (kind > .45) & (kind < .80); x, y = np.where(on, rng.uniform(-.50, -.10, k), x), np.where(on, rng.uniform(-.02, .24, k), y)
        live, wild = lively(x, y); keep = rng.random(k) < live; s = np.exp(rng.normal(math.log(s0), .70, e)); s = np.minimum(s, 6 * s0); spread = np.repeat(rng.uniform(4, 16, k) * s0, each); wh = np.repeat(np.where(rng.random(k) < .55, rng.uniform(.4, 1.2, k), 0) * wild, each)
        o = np.zeros((e, 10)); o[:, 0], o[:, 1] = x[c] + rng.standard_normal(e) * spread, y[c] + rng.standard_normal(e) * spread * .6; o[:, 2], o[:, 3] = s, rng.uniform(1, 1.7, e); out = S_(np.hypot(o[:, 0] / STORM[0], o[:, 1] / STORM[1]), .74, .90); o[:, 4] = rng.choice([-1, 1], e) * np.exp(rng.normal(0, .5, e)) * 30. * get("force", 1.) * out; o[:, 5] = wh * rng.uniform(.4, 1.2, e) * out; o[:, 6], o[:, 7] = (rng.normal(0, .10, e) - .06 * o[:, 5]) * out, rng.normal(0, .16, e) * out; o[:, 9] = rng.uniform(.012, .040, e) * dict(w1=1., w2=.6)[which]; return o[keep[c]]
    step, dt, top, last_patch, wait = 0, dx, 0., t, 0.
    while t < end - 1e-7:
        w = (t - times[i0]) / (times[i0 + 1] - times[i0])
        while w > 1 and i0 < len(times) - 2: i0 += 1; P0 = P1; P1 = big(i0 + 1); w = (t - times[i0]) / (times[i0 + 1] - times[i0])
        w = float(min(max(w, 0), 1)); wait += dt
        if step % EACH == 0:                                       # storms change slowly: every few steps is enough
            D = wait; wait = 0.; on = born[(born[:, 8] <= t) & (t < born[:, 8] + born[:, 9])]; now = patch[(patch[:, 8] >= last_patch) & (patch[:, 8] < t)]; last_patch = t
            for rows, k in ((on, None), (now, 1.)):
                if len(rows): a_, b_ = plane(rows[:, 0] + rows[:, 10] * (t - rows[:, 8]), 2 * np.arctan(np.exp(rows[:, 1])) - np.pi / 2); s = rows[:, :8].copy(); s[:, 0], s[:, 1] = to(a_), to(b_); s[:, 2] *= np.cos(BC_) / dx; s[:, 4:8] *= (D / rows[:, 9])[:, None] if k is None else k; storms(s, None)
            own = np.concatenate([own[own[:, 8] < own[:, 9]], clusters(D)])
            if len(own): s = own[:, :8].copy(); s[:, 0], s[:, 1], s[:, 2] = to(own[:, 0]), to(own[:, 1]), own[:, 2] / dx; s[:, 4:8] *= (D / own[:, 9])[:, None]; storms(s, None); own[:, 8] += D
            for h in H:
                a_, b_ = plane(np.array(h["lon"] + h.get("v", 0.) * (t - TEND_)), np.array(np.radians(h["lat"])))
                if max(abs(a_), abs(b_)) < wide / 2 + .1: slow = dict(w1=get("a1", .065), w2=get("a2", .10))[which] if h["kind"] == 0 else h["tc"]; fire(hold, [[to(a_), to(b_), h["a"] / dx, h["b"] / dx, h["q"], 1 - math.exp(-D / h["tq"]), 1 - math.exp(-D / slow), h["kind"]]], int(1.72 * max(h["a"], h["b"]) / dx) + 1, np.float32(D))
        rest((n, n), (32, 8), (q, P0, P1, np.float32(w), d, np.int32(n), np.int32(m))); z = cf.rfft2(d) * inv; u = cf.irfft2(-1j * ky * z, s=(n, n)); v = cf.irfft2(1j * kx * z, s=(n, n)); del z
        if inner and t >= end - SIZES["w2"][2] - .004 and (not keep_t or t >= keep_t[-1] + .003): frame(keep_t, keep_f, t, q, C, u, v, P0, P1, w, n, m, r_)
        if step % 12 == 0: top = float(cp.sqrt((u * u + v * v).max())) + float(cp.sqrt((P0[1] ** 2 + P0[2] ** 2).max())) * dict(w1=1., w2=1.)[which]; dt = min(get("cfl", 3.6) * dx / max(top, .2), .004)
        if step == 0 or "debug" in A and step < 40: print("   ", step, "dt", dt, "top", top, *[f"{k} {float(z.min()):.3g}..{float(z.max()):.3g}" for k, z in (("q", q), ("d", d), ("u", u), ("U", P0[1]), ("V", P0[2]), ("brown", C[0]), ("white", C[1]), ("hue", C[3]), ("noise", noise), ("QM", QM))], u.dtype, noise.dtype, q.dtype, qo.dtype, C.flags.c_contiguous, flush=True)
        dt = min(dt, end - t + 1e-9); K_ = cp.asarray(np.array([math.exp(-dt / TD), 1 - math.exp(-dt / TB), math.exp(-dt / TW), math.exp(-dt / TN), math.sqrt(1 - math.exp(-2 * dt / TN)), 1 - math.exp(-dt / TH)], f4)); r = rng.integers(0, 1 << 30, 2)
        carry2((n, n), (32, 8), (q, C, u, v, P0, P1, np.float32(w), QM, C0, H0, noise, K_, cp.asarray(np.array([to(0.), to(0.), STORM[0] / dx, STORM[1] / dx, CIN * dt], f4)), qo, Co, np.int32(n), np.int32(m), np.int32(cx), np.int32(r[0] % n), np.int32(r[1] % n), np.float32(dt / dx))); q, qo, C, Co = qo, q, Co, C; t += dt; step += 1
        if step % 200 == 0: print(f"  {step} steps, t {t:.4f}, fastest {top:.2f}, own turning {float(d.std()):.2f}, small storms {len(own)}, {time.time() - t0:.0f} s", flush=True)
    if inner: frame(keep_t, keep_f, t, q, C, u, v, P1, P1, 1., n, m, r_)
    O = f"{ROOT}/out/giant/run_{out_}_{which}"; os.makedirs(O, exist_ok=True)
    for k, z in (("q", q), ("brown", C[0]), ("white", C[1]), ("grain", C[2]), ("hue", C[3])): np.save(f"{O}/{k}.npy", cp.asnumpy(z.astype(cp.float16)))
    json.dump(dict(n=n, wide=wide, t=t, steps=step), open(f"{O}/about.json", "w")); print(f"DONE {which}: {step} steps, {time.time() - t0:.0f} s, card {cp.get_default_memory_pool().total_bytes() / 1e9:.1f} GB", flush=True); return np.array(keep_t), keep_f, dx, r_
def frame(T, F, t, q, C, u, v, P0, P1, w, n, m, r):
    """the 7 fields of the middle, for the next finer close-up"""
    s = np.s_[n // 2 - r:n // 2 + r, n // 2 - r:n // 2 + r]; f = (cp.arange(n // 2 - r, n // 2 + r, dtype=cp.float32) + .5) * m / n - .5; gx, gy = cp.meshgrid(f, f); U, V = (z[s] + resample(P0[k], gx, gy) * (1 - w) + resample(P1[k], gx, gy) * w for k, z in ((1, u), (2, v))); T.append(t); F.append(cp.asnumpy(cp.stack([q[s], U, V, C[0][s], C[1][s], C[2][s], C[3][s]]).astype(cp.float16)))
K = pickle.load(open(f"{ROOT}/out/giant/run_{run}/then.pkl", "rb")); TEND_ = K["end"]; log = K["born"], K["patch"]
def from_map(a, b, lon, my, d):
    """the coarser run is the Mercator map: where, and how its wind is turned into this plane"""
    al, be = np.gradient(lon, d, axis=1), np.gradient(my, d, axis=1); s = al ** 2 + be ** 2; return (lon - K["x0"]) / K["dx"], (my - K["y0"]) / K["dx"], (al / s, be / s)
KEEP = f"{ROOT}/out/giant/run_{out_}_w1/then"                    # what w2 needs of w1 (2 GB; all.sh deletes it at the end)
if A.get("only") != "w2":
    T1, F1, dx1, r1 = window("w1", K["t"], np.load(f"{ROOT}/out/giant/run_{run}/then.npy", mmap_mode="r"), from_map, K, log); cp.get_default_memory_pool().free_all_blocks(); F1 = np.stack(F1); pickle.dump((T1, dx1, r1), open(KEEP + ".pkl", "wb")); np.save(KEEP + ".npy", F1)
else: (T1, dx1, r1), F1 = pickle.load(open(KEEP + ".pkl", "rb")), np.load(KEEP + ".npy", mmap_mode="r")
if A.get("only") != "w1": window("w2", T1, F1, lambda a, b, lon, my, d: (a / dx1 + r1 - .5, b / dx1 + r1 - .5, None), K, log)
