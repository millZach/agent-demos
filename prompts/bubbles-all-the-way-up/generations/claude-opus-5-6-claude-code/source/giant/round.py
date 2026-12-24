"""Everything round the great storm, finer than the globe can hold it: the same clouds at the same places, their edges torn, with wool along the wind and small heaps of fresh white cloud.
WHO=planck gpu env PYTHONPATH=lib py/bin/python giant/round.py run=n name=e part=w0|o1 [n=8192]      -> out/giant/run_<name>_<part>/*.npy (float16)
w0 = 2.0 radians across (the new outermost close-up), o1 = 1.0 (what lies round the storm in w1). Plane and middle as in near.py. Both know the same small clouds, so one can fade into the other.
How: the weather of the finished globe run is stopped at its last moment. Its clouds are carried back along that wind by a little time, their clean outlines are made soft, and then the wind carries them forward again, now with thousands of small storms in it. So every large form ends exactly where the globe has it, and everything fine is new."""
import json, math, os, sys, time, numpy as np, cupy as cp
from cupyx.scipy import fft as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from belts import *; from flow import SRC; from paint import haze, S
A = dict(a.split("=", 1) for a in reversed(sys.argv[1:]) if "=" in a); get = lambda k, d: type(d)(A.get(k, d)); f4 = np.float32; t0 = time.time(); run = A["run"]; part = A.get("part", "w0"); wide = dict(w0=2., o1=1.)[part]; n = get("n", 8192); dx = wide / n; LONG = get("long", .05); OLD = get("old", .13); seed = get("seed", 5)
K1, PP, L = get("k1", 70.), get("p", .5), 1 / get("aL", 62.); LC_, BC_ = np.radians(LC), np.radians(BC); LINE = get("line", .05)
CODE = r"""
__device__ __forceinline__ float cl(const float* a, float X, float Y, int m){ X=X<0?0:X>m-1.001f?m-1.001f:X; Y=Y<0?0:Y>m-1.001f?m-1.001f:Y; int i=(int)X, j=(int)Y; float f=X-i, g=Y-j; const float *r=a+(size_t)j*m+i, *s=r+m; return (r[0]*(1-f)+r[1]*f)*(1-g)+(s[0]*(1-f)+s[1]*f)*g; }
#define NF 6
// q, brown, white, hue, grain, heaps carried by the great wind W (stands still) and the small one u, v
extern "C" __global__ void go(const float* Z, const float* u, const float* v, const float* W, const float* noise, const float* K, float* Zo, int n, int m, int ox, int oy, float c){
  int i=blockIdx.x*blockDim.x+threadIdx.x, j=blockIdx.y*blockDim.y+threadIdx.y; if(i>=n||j>=n) return; size_t k=(size_t)j*n+i, N=(size_t)n*n, M=(size_t)m*m; float s=(float)m/n;
#define PX(X) (((X)+.5f)*s-.5f)
  float I=PX(i), J=PX(j), a=u[k]+cl(W,I,J,m), b=v[k]+cl(W+M,I,J,m), xm=i-.5f*c*a, ym=j-.5f*c*b; a=cl(u,xm,ym,n)+cl(W,PX(xm),PX(ym),m); b=cl(v,xm,ym,n)+cl(W+M,PX(xm),PX(ym),m); float X=i-c*a, Y=j-c*b;
  X=X<2?2:X>n-4?n-4:X; Y=Y<2?2:Y>n-4?n-4:Y; int i0=(int)floorf(X), j0=(int)floorf(Y); float px[TAPS], py[TAPS], o[NF]; w6(X-i0,px); w6(Y-j0,py); for(int l=0;l<NF;l++) o[l]=0;
  for(int y=0;y<TAPS;y++){ size_t r=(size_t)(j0-2+y)*n+i0-2; for(int l=0;l<NF;l++){ float p=0; for(int x=0;x<TAPS;x++) p+=px[x]*Z[l*N+r+x]; o[l]+=py[y]*p; } }
  float r=fmaxf(fabsf(i+.5f-n/2),fabsf(j+.5f-n/2))/n, w=1-st(r,.460f,.492f); o[0]*=K[0]*w; o[4]=o[4]*K[1]+K[2]*noise[(size_t)((j+oy)&(n-1))*n+((i+ox)&(n-1))]; o[5]*=K[3]*w; for(int l=0;l<NF;l++) Zo[l*N+k]=o[l];
}
// rows: x, y, r, long, strength, heap, brown, hue
extern "C" __global__ void drop(const float* S, int n, float* Z, int nx, int R){
  long id=(long)blockIdx.x*blockDim.x+threadIdx.x; int w=2*R+1; long per=(long)w*w; if(id>=n*per) return; const float* p=S+(id/per)*8; int r=id%per, i=(int)floorf(p[0])+r%w-R, j=(int)floorf(p[1])+r/w-R; if(j<0||j>=nx||i<0||i>=nx) return;
  float a=(i-p[0])/(p[2]*p[3]), b=(j-p[1])/p[2], d=a*a+b*b; if(d>9.f) return; float e=expf(-d); size_t k=(size_t)j*nx+i, N=(size_t)nx*nx; atomicAdd(Z+k, p[4]*e*(1.f-.45f*d)); atomicAdd(Z+5*N+k, p[5]*e); atomicAdd(Z+N+k, p[6]*e); atomicAdd(Z+3*N+k, p[7]*e);
}
__device__ __forceinline__ void cub(float t, float* w){ w[0]=-.5f*t+t*t-.5f*t*t*t; w[1]=1-2.5f*t*t+1.5f*t*t*t; w[2]=.5f*t+2*t*t-1.5f*t*t*t; w[3]=-.5f*t*t+.5f*t*t*t; }
extern "C" __global__ void take(const float* a, const float* X, const float* Y, float* o, long n, int nx, int ny){
  long id=(long)blockIdx.x*blockDim.x+threadIdx.x; if(id>=n) return; float x=X[id], y=Y[id]; int i=(int)floorf(x), j=(int)floorf(y); float p[4], q[4]; cub(x-i,p); cub(y-j,q); float s=0; for(int m=0;m<4;m++){ int r=j-1+m; r=r<0?0:r>=ny?ny-1:r; float t=0; for(int k=0;k<4;k++){ int c=i-1+k; c=c<0?0:c>=nx?nx-1:c; t+=p[k]*a[(size_t)r*nx+c]; } s+=q[m]*t; } o[id]=s;
}
"""
M_ = cp.RawModule(code=SRC.replace("CIN)", ".62f)") + CODE); go, drop, take = (M_.get_function(k) for k in ("go", "drop", "take"))
E3, N3, C3 = np.array([-np.sin(LC_), np.cos(LC_), 0]), np.array([-np.sin(BC_) * np.cos(LC_), -np.sin(BC_) * np.sin(LC_), np.cos(BC_)]), np.array([np.cos(BC_) * np.cos(LC_), np.cos(BC_) * np.sin(LC_), np.sin(BC_)])
def globe(a, b): s = a * a + b * b; p = (C3 * (4 - s)[..., None] + 4 * (E3 * a[..., None] + N3 * b[..., None])) / (4 + s)[..., None]; return np.arctan2(p[..., 1], p[..., 0]), np.arcsin(p[..., 2])
def at(a, X, Y): o = cp.empty(X.shape, cp.float32); take(((-(-X.size // 256)) * 256,), (256,), (a, X.ravel(), Y.ravel(), o, np.int64(X.size), np.int32(a.shape[1]), np.int32(a.shape[0]))); return o
D = f"{ROOT}/out/giant/run_{run}"; about = json.load(open(f"{D}/about.json")); dm = 2 * np.pi / about["nx"]; row = slice(about["ny"] // 2 - 1900, about["ny"] // 2 + 1900); y0 = 1900          # only the rows this plane can reach
F = {k: cp.asarray(np.load(f"{D}/{k}.npy", mmap_mode="r")[row]).astype(cp.float32) for k in ("brown", "white", "hue", "u", "v")}
for k, e in (("brown", LINE), ("white", 1.6 * LINE), ("hue", 2 * LINE)): z = haze(F[k], get("reach", .0045) / dm, 2.2); F[k] = z + e * cp.tanh((F[k] - z) / e)          # no clean outlines: a thin line may stand out from its surroundings by this much and no more
g = sum(w * cp.hypot(*cp.gradient(haze(F[k], .006 / dm, 2.))) for k, w in (("brown", 1.), ("hue", .5), ("white", .7))); g = haze(g, .022 / dm, 2.); LIVE = g          # where the weather is restless: at the edges of the belts and in the wake
mp = 2048; f = ((np.arange(mp) + .5) / mp - .5) * wide; a, b = np.meshgrid(f, f); lon, lat = globe(a, b); my = np.log(np.tan(np.pi / 4 + lat / 2)); d_ = f[1] - f[0]; al, be = np.gradient(lon, d_, axis=1), np.gradient(my, d_, axis=1); s = al ** 2 + be ** 2; al, be = (cp.asarray((z / s).astype(f4)) for z in (al, be)); X0, Y0 = cp.asarray(((lon + np.pi) / dm - .5).astype(f4)), cp.asarray((my / dm + y0 - .5).astype(f4)); u_, v_ = at(F["u"], X0, Y0), at(F["v"], X0, Y0); W = cp.stack([u_ * al + v_ * be, v_ * al - u_ * be]); live = at(LIVE, X0, Y0); lo, hi = (float(z) for z in cp.percentile(live, cp.asarray([45., 93.]))); live = S(live, lo, hi)
ma = min(n, 4096); g = (cp.arange(ma, dtype=cp.float32) + .5) * mp / ma - .5; gx, gy = cp.meshgrid(g, g); X, Y, P, Q = at(X0, gx, gy), at(Y0, gx, gy), None, None
def ride(X, Y, long, k=24):
    """where the air that is at these places will be after that time, in the great wind that stands still"""
    h = long / k / dm
    for _ in range(k): u, v = at(F["u"], X, Y), at(F["v"], X, Y); x, y = X + .5 * h * u, Y + .5 * h * v; X, Y = X + h * at(F["u"], x, y), Y + h * at(F["v"], x, y)
    return X, Y
uy, ux = cp.gradient(W[0], d_); vy, vx = cp.gradient(W[1], d_); turn = (vx - uy) ** 2; pull = (ux - vy) ** 2 + (vx + uy) ** 2; free = haze(S((pull - turn) / (pull + turn + 4.), -.75, -.10), 5., 2.); del ux, uy, vx, vy, turn, pull          # 0 in the core of a whirl, 1 where the wind only draws things out
XE, YE = ride(X, Y, LONG); XB, YB = ride(X, Y, -OLD * (.30 + .70 * at(free, gx, gy)), 24);          # in a whirl the old streaks would lie in rings, as on a sliced onion: there the clouds are young print(f"{part}: {n} x {n}, {dx:.2e} rad a pixel, fastest great wind {float(cp.hypot(W[0], W[1]).max()):.2f}, ready {time.time() - t0:.1f} s", flush=True)
def cloudy(k0, power, seed_):
    """a field of soft noise on the globe's own map, the same for both parts: no wave longer than k0"""
    cp.random.seed(seed_); h, w = F["u"].shape; z = cf.rfft2(cp.random.standard_normal((h, w), dtype=cp.float32)); ky = cp.fft.fftfreq(h, dm)[:, None].astype(cp.float32) * 2 * np.pi; kx = cp.fft.rfftfreq(w, dm)[None].astype(cp.float32) * 2 * np.pi; k = cp.sqrt(kx ** 2 + ky ** 2); z *= (k / k0) ** 2 / (1 + (k / k0) ** 2) ** (1 + power / 2); r = cf.irfft2(z, s=(h, w)).astype(cp.float32); return r / r.std()
kx = cp.asarray((2 * np.pi * np.fft.rfftfreq(n, dx)).astype(f4))[None]; ky = cp.asarray((2 * np.pi * np.fft.fftfreq(n, dx)).astype(f4))[:, None]; k2 = kx ** 2 + ky ** 2; k_ = cp.sqrt(k2); cp.random.seed(seed + n); amp = cp.where(k_ > 25, cp.maximum(k_, 1.) ** -get("slope", 1.30), 0) * cp.exp(-(k_ * dx / 2.2) ** 4); noise = cf.irfft2(cf.rfft2(cp.random.standard_normal((n, n), dtype=cp.float32)) * amp, s=(n, n)).astype(cp.float32); noise /= noise.std(); del k_, amp; inv = (-(1 + k2 / K1 ** 2) ** PP / (k2 + 1 / L ** 2) * cp.exp(-(cp.sqrt(k2) * dx / 2.6) ** 6)).astype(cp.float32); del k2; cp.get_default_memory_pool().free_all_blocks()
patch = at(S(cloudy(45., 1.1, seed + 40), -1.1, 1.0), X0, Y0); air = (.52 + .48 * patch) * (.78 + .22 * live)          # how strong the wool is: not the same everywhere
N = n * n; Z = cp.zeros((6, n, n), cp.float32); g = (cp.arange(n, dtype=cp.float32) + .5) * ma / n - .5
def up(a, y): gx, gy = cp.meshgrid(g, g[y:y + 1024]); return at(a, gx, gy)
MID = get("mid", 1.); extra = {k: (cloudy(130., 1.35, seed + i) + .8 * cloudy(600., 1.25, seed + 9 + i)) * w * MID for i, (k, w) in enumerate((("brown", .055), ("white", .12), ("hue", .12)))}
for y in range(0, n, 1024):
    xe, ye, xb, yb = (up(z, y) for z in (XE, YE, XB, YB))
    lo_n, la_n = (xb + .5) * dm - np.pi, 2 * cp.arctan(cp.exp((yb + .5 - y0) * dm)) - np.pi / 2; pq = cp.stack([cp.cos(la_n) * cp.cos(lo_n), cp.cos(la_n) * cp.sin(lo_n), cp.sin(la_n)], -1).astype(cp.float32); kk = 2 / (1 + pq @ cp.asarray(C3, cp.float32)); Z[4, y:y + 1024] = at(noise, (kk * (pq @ cp.asarray(E3, cp.float32)) / dx + n / 2 - .5) % n, (kk * (pq @ cp.asarray(N3, cp.float32)) / dx + n / 2 - .5) % n)
    for l, k in ((1, "brown"), (2, "white"), (3, "hue")): Z[l, y:y + 1024] = at(F[k], xe, ye) + at(extra[k], xb, yb) * (.35 + .65 * at(LIVE, xe, ye).clip(lo, hi) / hi)
del extra, XE, YE, XB, YB, X, Y, xe, ye, xb, yb, gx, gy, lo_n, la_n, pq, kk; F.clear(); cp.get_default_memory_pool().free_all_blocks()
# the small clouds and storms: drawn once for the whole of w0, so both parts know the same ones. a, b, r, long, strength, heap, brown, hue, born, life
rng = np.random.default_rng(seed); k = get("groups", 6500); c = np.repeat(np.arange(k), rng.poisson(np.exp(rng.normal(math.log(15.), .6, k)), k)); e = len(c); s0 = get("small", .0009); ca, cb = rng.uniform(-1, 1, (2, k)); size = np.exp(rng.normal(math.log(s0), .70, e)).clip(.45 * s0, 6 * s0); spread = np.repeat(np.exp(rng.normal(math.log(6 * s0), .45, k)), 1)[c]; born = rng.uniform(LONG - .034, LONG - .004, k)[c] + rng.uniform(-.006, .006, e); wh = np.where(rng.random(k) < .62, rng.uniform(.35, 1.1, k), 0)[c]
R_ = np.zeros((e, 10)); R_[:, 0], R_[:, 1] = ca[c] + rng.standard_normal(e) * spread * 1.4, cb[c] + rng.standard_normal(e) * spread * .8; R_[:, 2], R_[:, 3] = size, rng.uniform(1, 1.8, e); R_[:, 4] = rng.choice([-1, 1], e) * np.exp(rng.normal(0, .6, e)) * 30 * get("force", .38); R_[:, 5] = wh * rng.uniform(.3, 1.3, e); R_[:, 6], R_[:, 7] = rng.normal(0, .07, e) - .05 * R_[:, 5], rng.normal(0, .14, e); R_[:, 8] = born; R_[:, 9] = rng.uniform(.010, .030, e)
dark = haze(Z[1, ::n // 1024, ::n // 1024], 14., 2.); dark = S(dark, .26, .46); mapat = lambda a, x, y: cp.asnumpy(at(a, cp.asarray(((x / wide + .5) * mp - .5).astype(f4)), cp.asarray(((y / wide + .5) * mp - .5).astype(f4)))); dist = np.hypot(ca / STORM[0], cb / STORM[1]); keep = (rng.random(k) < np.clip(mapat(live, ca, cb), .03, 1)) & (dist > 1.02); dk = cp.asnumpy(at(dark, cp.asarray(((ca / wide + .5) * 1024 - .5).astype(f4)), cp.asarray(((cb / wide + .5) * 1024 - .5).astype(f4)))); R_[:, 5] *= dk[c]; R_ = R_[keep[c]]; R_ = R_[(np.abs(R_[:, 0]) < wide / 2 + .03) & (np.abs(R_[:, 1]) < wide / 2 + .03)]
TN = get("tn", .06); Zo = cp.empty_like(Z); t, step, dt = 0., 0, dx; to = lambda a: a / dx + n / 2 - .5; wait = 0.; EACH = 3; print(f"  {len(R_)} small clouds, {time.time() - t0:.1f} s", flush=True)
while t < LONG - 1e-7:
    wait += dt
    if step % EACH == 0:
        D_ = wait; wait = 0.; on = (R_[:, 8] <= t) & (t < R_[:, 8] + R_[:, 9]); r = R_[on]
        if len(r):
            h = r[:, :8].copy(); h[:, 0], h[:, 1], h[:, 2] = to(r[:, 0]), to(r[:, 1]), np.maximum(r[:, 2] / dx, .8); h[:, 4:8] *= (D_ / r[:, 9])[:, None]; q = h[:, 2] * h[:, 3]
            for lo_, hi_ in ((0, 6), (6, 18), (18, 1e9)):
                g_ = h[(q > lo_) & (q <= hi_)].astype(f4)
                if len(g_): R = int(3 * (g_[:, 2] * g_[:, 3]).max()) + 1; drop(((-(-(len(g_) * (2 * R + 1) ** 2) // 256)) * 256,), (256,), (cp.asarray(np.ascontiguousarray(g_)), np.int32(len(g_)), Z, np.int32(n), np.int32(R)))
            R_[on, 0] += mapat(W[0], r[:, 0], r[:, 1]) * D_; R_[on, 1] += mapat(W[1], r[:, 0], r[:, 1]) * D_          # a small cloud travels with the wind that carries it
    z = cf.rfft2(Z[0]) * inv; u = cf.irfft2(-1j * ky * z, s=(n, n)).astype(cp.float32); v = cf.irfft2(1j * kx * z, s=(n, n)).astype(cp.float32); del z
    if step % 10 == 0: top = float(cp.sqrt((u * u + v * v).max())); dt = min(get("cfl", 3.6) * dx / (max(top, .15) + float(cp.hypot(W[0], W[1]).max())), .004)
    dt = min(dt, LONG - t + 1e-9); K_ = cp.asarray(np.array([math.exp(-dt / 2.5), math.exp(-dt / TN), math.sqrt(1 - math.exp(-2 * dt / TN)), math.exp(-dt / .12)], f4)); o = rng.integers(0, 1 << 30, 2) % n
    go(((n + 31) // 32 * 32, n), (32, 8), (Z, u, v, W, noise, K_, Zo, np.int32(n), np.int32(mp), np.int32(o[0]), np.int32(o[1]), np.float32(dt / dx))); Z, Zo = Zo, Z; t += dt; step += 1
    if step % 40 == 0: print(f"  {step} steps, t {t:.4f}, own wind {top:.2f}, {time.time() - t0:.0f} s", flush=True)
O = f"{ROOT}/out/giant/run_{A.get('name', run)}_{part}"; os.makedirs(O, exist_ok=True)
for l, k in enumerate(("q", "brown", "white", "hue", "grain", "heap")): np.save(f"{O}/{k}.npy", cp.asnumpy(Z[l].astype(cp.float16)))
np.save(f"{O}/air.npy", cp.asnumpy(air.astype(cp.float16))); json.dump(dict(n=n, wide=wide, steps=step), open(f"{O}/about.json", "w")); print(f"DONE {part}: {step} steps, {time.time() - t0:.0f} s, card {cp.get_default_memory_pool().total_bytes() / 1e9:.1f} GB", flush=True)
