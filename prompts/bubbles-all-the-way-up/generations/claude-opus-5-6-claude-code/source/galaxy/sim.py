"""A disc galaxy that makes its own bar, arms, dust lanes and holes: millions of stars (particle mesh, flat disc with thickness) and gas (isothermal, on a fine grid) in one gravity, plus exploding stars that blow round holes into the gas.
Units: radius of the visible disc = 1, speed of rotation about 1.
  gpu py/bin/python galaxy/sim.py <name> [n=2048] [stars=6] [end=9] [fine=.8,.35] (twice as fine from there to the end) [seed=1] [q=1.1] [disc=.75] [pull=0] [sn=1]   -> out/galaxy/<name>.npz and look/galaxy/<name>.jpg"""
import sys, time, os; sys.path.insert(0, "lib"); import numpy as np, cupy as cp, cv2
cp.get_default_memory_pool().set_limit(size=int((1.9 if os.environ.get("LIGHT") else 6.) * 2 ** 30))        # never crowd out the others on this card
a = sys.argv[1:]; name = a[0]; kw = dict(x.split("=") for x in a[1:]); num = lambda k, d: float(kw.get(k, d)); t_ = time.time(); say = lambda *q: print(f"{time.time() - t_:5.1f}s", *q, flush=True)
L, N, M = 3.2, int(num("n", 2048)), 1024; S = int(num("stars", 6) * 1e6); rng = cp.random.RandomState(int(num("seed", 1))); nr = np.random.default_rng(int(num("seed", 1))); CS = num("cs", .045); H = .22; EPS = num("eps", .018)
C = r'''
#include <cupy/complex.h>
typedef float F;
inline __device__ F lim(F a, F b){ F c=.5f*(a+b); F m=fminf(fabsf(c),2*fminf(fabsf(a),fabsf(b))); return a*b>0? copysignf(m,c):0; }
extern "C" __global__ void deposit(const F* x, unsigned* r, int n, int M, F L){ int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n)return; F u=(x[4*i]/L+.5f)*M-.5f, v=(x[4*i+1]/L+.5f)*M-.5f; int a=floorf(u), b=floorf(v); if(a<0||b<0||a>=M-1||b>=M-1)return; F f=u-a,g=v-b,s=8192; atomicAdd(r+b*M+a,(unsigned)((1-f)*(1-g)*s+.5f)); atomicAdd(r+b*M+a+1,(unsigned)(f*(1-g)*s+.5f)); atomicAdd(r+b*M+M+a,(unsigned)((1-f)*g*s+.5f)); atomicAdd(r+b*M+M+a+1,(unsigned)(f*g*s+.5f)); }      // whole numbers: the sum does not depend on the order, so the same galaxy comes out every time
inline __device__ F bil(const F* A, int M, F u, F v){ int a=floorf(u), b=floorf(v); a=max(0,min(M-2,a)); b=max(0,min(M-2,b)); F f=u-a,g=v-b; return (A[b*M+a]*(1-f)+A[b*M+a+1]*f)*(1-g)+(A[b*M+M+a]*(1-f)+A[b*M+M+a+1]*f)*g; }
extern "C" __global__ void move(F* x, const F* ax, const F* ay, int n, int M, F L, F dt){ int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n)return; F u=(x[4*i]/L+.5f)*M-.5f, v=(x[4*i+1]/L+.5f)*M-.5f; x[4*i+2]+=dt*bil(ax,M,u,v); x[4*i+3]+=dt*bil(ay,M,u,v); x[4*i]+=dt*x[4*i+2]; x[4*i+1]+=dt*x[4*i+3]; }
struct P{F r,u,v;};
inline __device__ P get(const F* U,int N,int x,int y,int d){ x=max(0,min(N-1,x)); y=max(0,min(N-1,y)); long k=(long)y*N+x; F r=U[k]; F a=U[(long)N*N+k]/r,b=U[2l*N*N+k]/r; P p; p.r=r; p.u=d?b:a; p.v=d?a:b; return p; }
inline __device__ void side(P a,P b,P c,F l,F cs,P* lo,P* hi){ P s; s.r=lim(b.r-a.r,c.r-b.r); s.u=lim(b.u-a.u,c.u-b.u); s.v=lim(b.v-a.v,c.v-b.v); P m; m.r=b.r-.5f*l*(b.u*s.r+b.r*s.u); m.u=b.u-.5f*l*(b.u*s.u+cs*cs/b.r*s.r); m.v=b.v-.5f*l*b.u*s.v; m.r=fmaxf(m.r,.2f*b.r); lo->r=fmaxf(m.r-.5f*s.r,1e-7f); lo->u=m.u-.5f*s.u; lo->v=m.v-.5f*s.v; hi->r=fmaxf(m.r+.5f*s.r,1e-7f); hi->u=m.u+.5f*s.u; hi->v=m.v+.5f*s.v; }
inline __device__ void flux(P l,P r,F cs,F* f){ F a=fminf(l.u,r.u)-cs,b=fmaxf(l.u,r.u)+cs; F fl=l.r*l.u, fr=r.r*r.u, gl=fl*l.u+cs*cs*l.r, gr=fr*r.u+cs*cs*r.r; if(a>=0){f[0]=fl;f[1]=gl;} else if(b<=0){f[0]=fr;f[1]=gr;} else { F q=1/(b-a); f[0]=(b*fl-a*fr+a*b*(r.r-l.r))*q; f[1]=(b*gl-a*gr+a*b*(fr-fl))*q; } f[2]=f[0]*(f[0]>0?l.v:r.v); }
extern "C" __global__ void sweep(const F* U, F* W, int N, int d, F l, F cs){ int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y; if(x>=N||y>=N)return; P p[5]; for(int i=0;i<5;i++) p[i]=d?get(U,N,x,y+i-2,1):get(U,N,x+i-2,y,0); P lo[3],hi[3]; for(int i=0;i<3;i++) side(p[i],p[i+1],p[i+2],l,cs,lo+i,hi+i); F f[3],g[3]; flux(hi[0],lo[1],cs,f); flux(hi[1],lo[2],cs,g); long k=(long)y*N+x,q=(long)N*N; F r=p[2].r, m=r*p[2].u, t=r*p[2].v; r-=l*(g[0]-f[0]); m-=l*(g[1]-f[1]); t-=l*(g[2]-f[2]); if(r<2e-6f){ F s=2e-6f/fmaxf(r,1e-9f); if(r>1e-9f){m*=s;t*=s;} else {m=2e-6f*p[2].u;t=2e-6f*p[2].v;} r=2e-6f; } W[k]=r; W[q+k]=d?t:m; W[2*q+k]=d?m:t; }
extern "C" __global__ void pull(F* U, const F* ax, const F* ay, const F* ic, int N, int M, F L, F dt){ int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y; if(x>=N||y>=N)return; long k=(long)y*N+x,q=(long)N*N; F u=(x+.5f)/N*M-.5f,v=(y+.5f)/N*M-.5f; F X=((x+.5f)/N-.5f)*L,Y=((y+.5f)/N-.5f)*L,R=sqrtf(X*X+Y*Y); F r=U[k]; U[q+k]+=dt*r*bil(ax,M,u,v); U[2*q+k]+=dt*r*bil(ay,M,u,v); F w=fminf(1.f,fmaxf(0.f,(R-1.42f)/.12f))*fminf(1.f,dt*30); if(w>0) for(int j=0;j<3;j++) U[j*q+k]+=w*(ic[j*q+k]-U[j*q+k]); }
extern "C" __global__ void boom(F* U, const F* e, int N, F L){ F x0=e[0],y0=e[1],R=e[2],V=e[3]; F h=L/N; int c=(int)(R/h)+1, w=2*c+1; int X0=(int)((x0/L+.5f)*N), Y0=(int)((y0/L+.5f)*N); long q=(long)N*N; for(int j=blockIdx.x*blockDim.x+threadIdx.x;j<w*w;j+=gridDim.x*blockDim.x){ int x=X0+j%w-c,y=Y0+j/w-c; if(x<1||y<1||x>=N-1||y>=N-1)continue; F dx=((x+.5f)/N-.5f)*L-x0,dy=((y+.5f)/N-.5f)*L-y0,d=sqrtf(dx*dx+dy*dy)+1e-7f,r=d/R; if(r>1)continue; long k=(long)y*N+x; F rho=U[k],a=dx/d,b=dy/d,now=(U[q+k]/rho-e[4])*a+(U[2*q+k]/rho-e[5])*b,want=V*(r<.7f?r/.7f:cosf((r-.7f)*5.236f)); if(now<want){ U[q+k]+=rho*(want-now)*a; U[2*q+k]+=rho*(want-now)*b; } } }
inline __device__ F cub(const F* A,int M,F u,F v){ int a=floorf(u),b=floorf(v); F f=u-a,g=v-b; F wx[4]={((-.5f*f+1)*f-.5f)*f,(1.5f*f-2.5f)*f*f+1,((-1.5f*f+2)*f+.5f)*f,(.5f*f-.5f)*f*f},wy[4]={((-.5f*g+1)*g-.5f)*g,(1.5f*g-2.5f)*g*g+1,((-1.5f*g+2)*g+.5f)*g,(.5f*g-.5f)*g*g}; F s=0; for(int j=0;j<4;j++){ int y=max(0,min(M-1,b+j-1)); F q=0; for(int i=0;i<4;i++) q+=wx[i]*A[(long)y*M+max(0,min(M-1,a+i-1))]; s+=wy[j]*q; } return s; }
inline __device__ void flow(const F* U,int N,F L,F X,F Y,F* vx,F* vy){ F u=(X/L+.5f)*N-.5f,v=(Y/L+.5f)*N-.5f; long q=(long)N*N; F r=fmaxf(bil(U,N,u,v),1e-9f); *vx=bil(U+q,N,u,v)/r; *vy=bil(U+2*q,N,u,v)/r; }
extern "C" __global__ void trace(const F* D, F* E, const F* U, int n, int N, F L, F dt){ int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y; if(x>=n||y>=n)return; F X=((x+.5f)/n-.5f)*L,Y=((y+.5f)/n-.5f)*L,a,b; flow(U,N,L,X,Y,&a,&b); flow(U,N,L,X-.5f*dt*a,Y-.5f*dt*b,&a,&b); F P=X-dt*a,Q=Y-dt*b,u=(P/L+.5f)*n-.5f,v=(Q/L+.5f)*n-.5f; long k=(long)y*n+x,q=(long)n*n; E[k]=cub(D,n,u,v)+P-X; E[q+k]=cub(D+q,n,u,v)+Q-Y; }
extern "C" __global__ void fastest(const F* U, F* out, int N){ int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y; if(x>=N||y>=N)return; long k=(long)y*N+x,q=(long)N*N; F v=fmaxf(fabsf(U[q+k]),fabsf(U[2*q+k]))/U[k]; int m=(y/16)*(N/16)+x/16; if(((x|y)&1)==0) atomicMax((unsigned int*)out+m,*(unsigned int*)&v); }
'''
C = C.replace("#include <cupy/complex.h>\n", ""); K = cp.RawModule(code=C, options=("-use_fast_math", "-std=c++14")); fn = {k: K.get_function(k) for k in ("deposit", "move", "sweep", "pull", "boom", "fastest", "trace")}; I, FL = np.int32, np.float32
def run2(k, n, *q): fn[k]((n // 32 + 1, n // 8 + 1), (32, 8), q)
def ip(x, a, b): return cp.interp(cp.asarray(x, cp.float64).ravel(), cp.asarray(a, cp.float64), cp.asarray(b, cp.float64)).reshape(x.shape).astype(cp.float32)
def run1(k, n, *q): fn[k]((n // 256 + 1,), (256,), q)
# ---------------------------------------------------------------- gravity: halo and bulge stand still, stars and gas pull each other
g1 = (cp.arange(M, dtype=cp.float32) + .5) / M * L - L / 2; gx, gy = cp.meshgrid(g1, g1); gr = cp.hypot(gx, gy) + 1e-6; f = num("disc", .75) ** 2; SIG0 = f / .774 / np.pi / H; VH2 = num("halo", 1.02) - f - .04; RC = num("rc", .26); MB, AB = num("bulge", .055), .055
hal = -VH2 * gr / (gr ** 2 + RC ** 2) - MB * gr / (gr ** 2 + AB ** 2) ** 1.5; hx, hy = hal * gx / gr, hal * gy / gr
k1 = cp.fft.fftfreq(2 * M, 1 / (2 * M)).astype(cp.float32) * L / M; kx, ky = cp.meshgrid(k1, k1); green = cp.fft.rfft2(-1 / cp.sqrt(kx ** 2 + ky ** 2 + EPS ** 2)).astype(cp.complex64) * (L / M) ** 2; del kx, ky
def gravity(sig):
    p = cp.fft.irfft2(cp.fft.rfft2(sig, (2 * M, 2 * M)) * green)[:M, :M].astype(cp.float32); h = L / M; ax = cp.zeros_like(p); ay = cp.zeros_like(p); ax[:, 1:-1] = -(p[:, 2:] - p[:, :-2]) / (2 * h); ay[1:-1] = -(p[2:] - p[:-2]) / (2 * h); ax += hx; ay += hy
    return cp.ascontiguousarray(ax), cp.ascontiguousarray(ay)
GAS = num("gas", .10); RG = num("rg", .42); mass = 2 * np.pi * SIG0 * H * H * (1 - np.exp(-1.18 / H) * (1 + 1.18 / H))
# ---------------------------------------------------------------- start: a smooth, cool, turning disc
u = rng.random_sample(S); tab = np.linspace(0, 1.18, 4000); cum = 1 - np.exp(-tab / H) * (1 + tab / H); r = ip(u * cum[-1], cum, tab); ph = rng.random_sample(S) * 2 * np.pi; X = cp.zeros((S, 4), cp.float32); X[:, 0] = r * cp.cos(ph); X[:, 1] = r * cp.sin(ph); pm = mass / S / (L / M) ** 2
def stars(): d = cp.zeros((M, M), cp.uint32); run1("deposit", S, X, d, I(S), I(M), FL(L)); return d.astype(cp.float32) * FL(pm / 8192)
def gasM(U): k = N0 // M; return U[0].reshape(M, k, M, k).mean((1, 3))
N0 = N; h1 = (cp.arange(N, dtype=cp.float32) + .5) / N * L - L / 2; x, y = cp.meshgrid(h1, h1); rr = cp.hypot(x, y) + 1e-6; sg = GAS * SIG0 * cp.exp(-rr / RG) * (1 - .85 * cp.exp(-(rr / .12) ** 2)) + 3e-5; sg = cp.where(rr > 1.25, sg * cp.exp(-((rr - 1.25) / .1) ** 2) + 3e-5, sg)
U = cp.stack([sg, sg, sg]).astype(cp.float32); ax, ay = gravity(stars() + gasM(U)); ar = (ax * gx + ay * gy) / gr; b = (gr / L * 2 * 512).astype(int).ravel(); keep = b < 512; prof = cp.bincount(b[keep], -ar.ravel()[keep], 512) / cp.maximum(cp.bincount(b[keep], minlength=512), 1); rp = (cp.arange(512) + .5) / 512 * L / 2; prof, rp = prof.get(), rp.get(); vc = np.sqrt(np.maximum(prof * rp, 1e-4)); vc = np.convolve(np.pad(vc, 4, "edge"), np.ones(9) / 9, "valid"); om = vc / rp; kap = np.sqrt(np.maximum(2 * om / rp * np.gradient(rp * rp * om, rp), .05)); say("speed of rotation at .1 .25 .5 1:", *[round(float(np.interp(q, rp, vc)), 2) for q in (.1, .25, .5, 1.)])
v = ip(r, rp, vc); sr = num("q", 1.1) * 3.36 * SIG0 * cp.exp(-r / H) / ip(r, rp, kap); sr = cp.minimum(sr, .55 * v); sp = sr * ip(r, rp, kap / (2 * om)); vm = cp.sqrt(cp.maximum(v * v - sr * sr * (2 * r / H - 1 + 0 * r) + sr * sr - sp * sp, .02)); e1, e2 = rng.standard_normal(S, cp.float32), rng.standard_normal(S, cp.float32); vr, vp = sr * e1, vm + sp * e2; X[:, 2] = vr * cp.cos(ph) - vp * cp.sin(ph); X[:, 3] = vr * cp.sin(ph) + vp * cp.cos(ph); del u, ph, v, sr, sp, vm, e1, e2, vr, vp, r
vg = ip(rr, rp, vc); U[1] = -sg * vg * y / rr; U[2] = sg * vg * x / rr; IC = U.copy(); W = cp.empty_like(U); say("start", S, "stars, gas", N)
# ---------------------------------------------------------------- a gas that is never quite calm: small whirls push it all the time (threads, feathers)
def whirls(lo, hi, seed):
    w = cp.random.RandomState(seed).standard_normal((M, M), cp.float32); k = cp.fft.fftfreq(M, L / M).astype(cp.float32); kx, ky = cp.meshgrid(k[:M // 2 + 1], k); kk = cp.hypot(kx, ky) + 1e-6; A = cp.fft.rfft2(w) * kk ** -2.2 * cp.exp(-(kk * lo) ** 2) * (1 - cp.exp(-(kk * hi) ** 2)); u, v = cp.fft.irfft2(A * 1j * ky, (M, M)), cp.fft.irfft2(-A * 1j * kx, (M, M)); s = cp.sqrt((u * u + v * v).mean()); return cp.ascontiguousarray((u / s).astype(cp.float32)), cp.ascontiguousarray((v / s).astype(cp.float32))
STIR = num("stir", 0.); wx, wy = whirls(num("small", .02), num("wide", .12), 11) if STIR else (None, None)
# ---------------------------------------------------------------- run
def picture(tag):
    s = stars(); k = N // 2048 or 1; n = N // k; g = U[0].reshape(n, k, n, k).mean((1, 3)); i = int(n * (.5 - 1.1 / L)); g = g[i:n - i, i:n - i]; g = cp.log10(g / SIG0 * 300 + .1); im = cp.clip((g + .3) / 2.6, 0, 1) * 255; im = im.astype(cp.uint8).get()[::-1]; im = np.repeat(im[..., None], 3, 2).copy()
    if ny: y = Y[:ny].get(); h = n / L; q = ((y[:, :2] / L + .5) * n - i).astype(int); age = t - yb[:ny]; ok = (q > 0).all(1) & (q < im.shape[0] - 1).all(1) & (ym[:ny] > 3); q, age = q[ok], age[ok]; im[im.shape[0] - 1 - q[:, 1], q[:, 0]] = np.where((age < .08)[:, None], [120, 90, 255], [255, 170, 90])
    cv2.imwrite(f"look/galaxy/{name}_{tag}.jpg", im, [1, 93])
os.makedirs("out/galaxy", exist_ok=True); os.makedirs("look/galaxy", exist_ok=True); END, FINE = num("end", 9), sorted([float(q) for q in kw.get("fine", ".5").split(",") if float(q) > 0], reverse=True); t = 0.; step = 0; DN = .004; tn = 0.; shot = 0; every = num("every", 1.)
YOUTH, GROUPS, SNR = num("youth", .6), num("groups", 40000), num("sn", 1); Y = cp.zeros((90000, 4), cp.float32); yb = np.zeros(90000, np.float32); ym = np.zeros(90000, np.float32); ny = 0; todo = []; booms = np.zeros((0, 5), np.float32); BIG = [float(q) for q in kw.get("big", "").split(",") if q] or [.42, .36, .31, .26, .21, .17]        # todo: explosions to come (time, group, radius, speed); BIG: when the large holes begin, before the end
ORIG = [float(q) for q in kw.get("origins", ".6,.2").split(",")]; came = {}                      # how long before the end we begin to follow where the gas comes from
def birth():
    """groups of stars are born where the gas is dense, and go on as stars: out of the lane, ahead of the arm. Their explosions follow later, so the holes lie beside the lane, not on it"""
    global ny
    n = min(nr.poisson(GROUPS / YOUTH * DN), len(yb) - ny)
    if n == 0: return
    g = U[0][::2, ::2] / SIG0; h2 = (cp.arange(N // 2, dtype=cp.float32) * 2 + .5) / N * L - L / 2; r = cp.hypot(h2[None], h2[:, None]); m = GAS * cp.exp(-r / RG); q = cp.maximum(g / m - 1.9, 0) ** 1.1 * m ** .75 * (1 - .93 * cp.exp(-(r / .17) ** 4)) * cp.clip((1.15 - r) / .2, 0, 1); c = cp.cumsum(q.ravel().astype(cp.float64)); i = cp.searchsorted(c, cp.asarray(nr.random(n)) * c[-1]); i = cp.minimum(i, len(c) - 1); iy, ix = i // (N // 2) * 2, i % (N // 2) * 2; d = U[0][iy, ix]
    Y[ny:ny + n] = cp.stack([(ix + cp.asarray(nr.random(n))) / N * L - L / 2, (iy + cp.asarray(nr.random(n))) / N * L - L / 2, U[1][iy, ix] / d + cp.asarray(nr.normal(0, .012, n)), U[2][iy, ix] / d + cp.asarray(nr.normal(0, .012, n))], 1).astype(cp.float32); m = np.minimum((1 - nr.random(n)) ** (-1 / 1.15), 300); yb[ny:ny + n] = t; ym[ny:ny + n] = m
    for j in np.nonzero(nr.random(n) < SNR * .012 * m ** .6)[0]: todo.append((t + nr.uniform(.022, .07), ny + j, min(.0030 * m[j] ** .22 * np.exp(abs(nr.normal(0, .45))), .016), num("kick", .20) * nr.uniform(.6, 1.2)))
    ny += n
def large():
    """a few large holes that touch: neighbours along the arm go off one after the other"""
    y = Y[:ny].get(); r = np.hypot(y[:, 0], y[:, 1]); age = t - yb[:ny]; ok = np.nonzero((age < .12) & (r > .26) & (r < .82) & (ym[:ny] > 6))[0]
    if len(ok) == 0: return
    p = nr.choice(ok); R = nr.uniform(.017, .030); q = [p]
    for _ in range(nr.integers(1, 4)): d = np.hypot(*(y[ok, :2] - y[q[-1], :2]).T); far = np.min([np.hypot(*(y[ok, :2] - y[k, :2]).T) for k in q], 0); c = ok[(d > 2.6 * R) & (d < 4.4 * R) & (far > 2.4 * R)]; q += [nr.choice(c)] if len(c) else []
    for j, k in enumerate(q):
        for b in range(5): todo.append((t + j * nr.uniform(0, .03) + b * .016, k, R * nr.uniform(.8, 1.15) * (1 + .12 * b), num("bigkick", .20) * nr.uniform(.8, 1.1)))
while t < END:
    if FINE and t > END - FINE[0]:
        U = cp.repeat(cp.repeat(U, 2, 1), 2, 2); IC = cp.repeat(cp.repeat(IC, 2, 1), 2, 2); W = cp.empty_like(U); N *= 2; N0 = N; FINE.pop(0); say("finer gas", N)
    if step % 25 == 0: o = cp.zeros((N // 16) * (N // 16), cp.float32); run2("fastest", N, U, o, I(N)); vmax = min(float(o.max()), 6.); dt = .42 * (L / N) / (vmax + CS)
    if not np.isfinite(vmax): say("blew up"); sys.exit(1)
    l = FL(dt * N / L); o = (0, 1) if step % 2 == 0 else (1, 0)
    for d in o: run2("sweep", N, U, W, I(N), I(d), l, FL(CS)); U, W = W, U
    run2("pull", N, U, ax, ay, IC, I(N), I(M), FL(L), FL(dt)); t += dt; step += 1
    if t >= tn + DN:
        tn += DN; run1("move", S, X, ax, ay, I(S), I(M), FL(L), FL(DN))
        if ny: run1("move", ny, Y, ax, ay, I(ny), I(M), FL(L), FL(DN))
        ax, ay = gravity(stars() + gasM(U))
        if STIR and t > END - 1.2: a_, b_, f_ = int(nr.integers(M)), int(nr.integers(M)), nr.normal() * STIR * DN ** .5; run2("pull", N, U, cp.ascontiguousarray(cp.roll(wx, (a_, b_), (0, 1))), cp.ascontiguousarray(cp.roll(wy, (a_, b_), (0, 1))), IC, I(N), I(M), FL(L), FL(f_))
        for q in ORIG:
            if t > END - q:
                if q not in came: came[q] = cp.zeros((2, 2048, 2048), cp.float32)
                E = cp.empty_like(came[q]); run2("trace", 2048, came[q], E, U, I(2048), I(N), FL(L), FL(DN)); came[q] = E
        if t > END - YOUTH: birth()
        while BIG and t > END - BIG[0]: BIG.pop(0); large() if SNR else None
        now = [e for e in todo if e[0] <= t < e[0] + .024]; todo = [e for e in todo if t < e[0] + .024]
        for t0, k, R, V in now:                                                                  # one after the other: they overlap
            p = Y[k].get(); fn["boom"]((16,), (256,), (U, cp.asarray(np.array([p[0], p[1], R * (1 + .12 * round((t - t0) / DN)), V, p[2], p[3]], np.float32)), I(N), FL(L)))
            if t - t0 < DN: booms = np.r_[booms, np.array([[p[0], p[1], R, V, t]], np.float32)]
    if t > shot * every: picture(f"{shot:02d}"); shot += 1; say(f"t {t:.2f} step {step} vmax {vmax:.2f} groups {ny} holes {len(booms)}")
picture("end"); fix = lambda q: cp.clip(cp.rint(q * (65536 / 4.)), -32768, 32767).astype(cp.int16).get()
np.savez(f"out/galaxy/{name}.npz", gas=(U[0] / SIG0).astype(cp.float16).get(), stars=X[:, :2].astype(cp.float32).get(), young=np.c_[Y[:ny].get(), t - yb[:ny], ym[:ny]].astype(np.float32), booms=booms, L=L, t=t, sig0=SIG0, vc=vc, rp=rp, **{f"came{i}": fix(came[q]) for i, q in enumerate(ORIG)}, origins=np.array(ORIG)); say("saved", name, "groups", ny, "holes", len(booms))
