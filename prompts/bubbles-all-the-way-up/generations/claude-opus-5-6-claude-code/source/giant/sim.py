"""The weather of the giant planet, computed on a card: one thin layer of clouds on a turning globe (quasi-geostrophic, one and a half layers), kept alive by thousands of small storms.
WHO=planck gpu env PYTHONPATH=lib py/bin/python giant/sim.py nx=4096 T=8 name=a        -> out/giant/run_<name>/*.npy (float16)
Plane = Mercator map (keeps shapes true): x = longitude, y = ln tan(45 + lat/2), so whirls get smaller towards the poles. Row 0 = south. Unit of length = radius of the planet, of time = radius / speed of the fastest jet.
    q'   what the weather does to the turning of the air; its wind: psi = -q' (1 + k2/K1^2)^p / (k2 + 1/L2). p > 0 gives the small whirls more life, so that every thin streak rolls up again (as fronts do near a surface). The jets U(y) are given. L = reach of a whirl: small, so storms stay small
    T0   brown stuff: slow, follows the belts        T1   white fresh cloud: born in storms, soon gone
    T2   fine texture: always new, drawn out by the wind        T3   hue: -1 blue-grey depth, 0 grey-tan, 1 rust
The run grows: it begins coarse and is made twice as fine at every stage, so the large weather is old and the small weather is new when it ends."""
import json, math, os, pickle, sys, time, numpy as np, cupy as cp
from cupyx.scipy import fft as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from belts import *
A = dict(a.split("=", 1) for a in reversed(sys.argv[1:]) if "=" in a); get = lambda k, d: type(d)(A.get(k, d))
T = get("T", 7.); name = A.get("name", "a"); seed = get("seed", 1); L = 1 / get("aL", 62.); cfl = get("cfl", 2.6); f4 = np.float32; rng = np.random.default_rng(seed); t0 = time.time(); STAGES = [(int(a), float(b)) for a, b in (x.split(":") for x in A.get("stages", "2048:3.5,4096:2,8192:1").split(","))]
K1, PP = get("k1", 70.), get("p", .5); SHARE = 1. if A.get("mode", "globe") == "globe" else .22; PATCH = get("patch", 4000.) * SHARE; ARMS = get("arms", 260.); RATE, STRONG, SIZE = get("rate", 11000.) * SHARE, get("strong", 1.1), get("size", .0055); TB, TW, TN, TH, TD, TJ = get("tb", 1.3), get("tw", .34), get("tn", .20), get("th", .8), get("td", 2.5), get("tj", .7); OUT = f"{ROOT}/out/giant/run_{name}"; os.makedirs(OUT, exist_ok=True); TEND = sum(b for _, b in STAGES); MODE = A.get("mode", "globe"); CIN = get("cin", .62); SAVE = get("save", 0.) if MODE == "globe" else 0.
from flow import SRC
M = cp.RawModule(code=SRC.replace("CIN)", f"{CIN:.4f}f)")); carry, splat, hold = (M.get_function(n) for n in ("carry", "splat", "hold"))
def setup(n):
    """everything that depends on how fine the grid is"""
    global nx, ny, dx, deg, U, Q, Ug, Qg, kx, ky, inv, C0, H0, cx, cy, NOISE, qo, Co, cum, decay
    nx = n; globe = MODE == "globe"; ny = nx * 5 // 8 if globe else nx // 2; dx = 2 * (np.pi if globe else CAP) / nx; y = (np.arange(ny) + .5 - ny / 2) * dx; cx, cy = nx // 8, ny // 8; mid = lambda a: a.reshape(-1, 8).mean(1)
    if globe: deg = np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2); U = wind(deg); be, sh = stiff(deg); Q = np.cumsum(be - sh * np.gradient(np.gradient(U, dx), dx)) * dx; Q -= Q[ny // 2]; lon, d8 = np.meshgrid(np.linspace(-np.pi, np.pi, cx, endpoint=False) + np.pi / cx, mid(deg)); w = wildness(deg)
    else: x = mid((np.arange(nx) + .5) * dx); a, b = np.meshgrid(x, mid(y)); a = (a % CAP) - CAP / 2; north = np.meshgrid(x, mid(y))[0] > CAP; d8 = (90 - np.degrees(2 * np.arctan(np.hypot(a, b) / 2))) * np.where(north, 1, -1); lon = np.arctan2(b, a); U = Q = np.zeros(ny); deg = np.full(ny, 75.); w = np.ones(ny)
    Ug, Qg = cp.asarray(U.astype(f4)), cp.asarray(Q.astype(f4)); C0, H0 = (cp.asarray(a.astype(f4)) for a in (home(lon, d8, seed), hue(lon, d8, seed))); cum = np.cumsum(w); cum /= cum[-1]
    kx = cp.asarray((2 * np.pi * np.fft.rfftfreq(nx, dx)).astype(f4))[None]; ky = cp.asarray((2 * np.pi * np.fft.fftfreq(ny, dx)).astype(f4))[:, None]; k2 = kx ** 2 + ky ** 2; inv = (-(1 + k2 / K1 ** 2) ** PP / (k2 + 1 / L ** 2)).astype(cp.float32)
    cp.random.seed(seed); k_ = cp.sqrt(k2); NOISE = []; amp = cp.where(k_ > 25, (k_ / 25) ** -1.45, 0) * cp.exp(-(k_ * dx / 2.) ** 4)
    for i in range(3): z = cf.irfft2(cf.rfft2(cp.random.standard_normal((ny, nx), dtype=cp.float32)) * amp, s=(ny, nx)).astype(cp.float32); z /= z.std(); NOISE.append(z)
    decay = cp.ones((1, nx // 2 + 1), cp.float32); qo = cp.zeros((ny, nx), cp.float32); Co = cp.zeros((4, ny, nx), cp.float32)
def finer(a, m=2):
    """the same field on a grid twice as fine (through its waves)"""
    h, w = a.shape; z = cf.rfft2(a); Z = cp.zeros((h * m, w * m // 2 + 1), z.dtype); Z[:h // 2, :w // 2] = z[:h // 2, :w // 2]; Z[-(h // 2):, :w // 2] = z[-(h // 2):, :w // 2]; return cf.irfft2(Z, s=(h * m, w * m)).astype(cp.float32) * m * m
toX = lambda lon: (np.asarray(lon) + np.pi) / dx - .5; toY = lambda la: (np.log(np.tan(np.pi / 4 + np.radians(la) / 2))) / dx + ny / 2 - .5
def fire(fn, H, R, *more):
    H = np.asarray(H, f4).reshape(-1, 8); n = len(H)
    if n: fn(((int(-(-(n * (2 * R + 1) ** 2) // 256))) * 256,), (256,), (cp.asarray(H), np.int32(n), q, C, np.int32(nx), np.int32(ny), np.int32(R), np.int32(1), *more))
S = np.zeros((0, 12)); t, n = 0., 0
def born(m, dt):
    """new storms: where the belts are wild, many in the wake of the great storm, some on its arms. Columns: x, y, r, long, strength, white, brown, hue, age, life"""
    globe = MODE == "globe"; k = rng.poisson(m * dt); w, e = (rng.poisson(WAKE["rate"] * dt), rng.poisson(ARMS * dt)) if globe else (0, 0); n = k + w + e; j = np.interp(rng.random(k), cum, np.arange(ny)); x = rng.random(k) * nx; r = np.exp(rng.normal(math.log(SIZE), .45, k)); s = rng.choice([-1, 1], k) * np.exp(rng.normal(0, .5, k)) * 34; wh = np.where(rng.random(k) < .35, rng.uniform(.3, 1.1, k), 0) * white(np.interp(j, np.arange(ny), deg))
    lo = WAKE["lon"][1] - (WAKE["lon"][1] - WAKE["lon"][0]) * rng.random(w) ** 1.5; far = np.minimum((WAKE["lon"][1] - lo) / 14, 1); rw = np.exp(rng.normal(math.log(SIZE * 1.6), .5, w)); sw = np.where(rng.random(w) < .62, -1, 1) * np.exp(rng.normal(0, .4, w)) * 48; ww = np.where(rng.random(w) < .55, rng.uniform(.5, 1.3, w), 0)
    f, q_ = rng.uniform(0, 6.283, e), rng.uniform(.46, .98, e) ** .5 * .97; re = np.exp(rng.normal(math.log(.0042), .35, e)); se = rng.choice([-1, 1], e) * np.exp(rng.normal(0, .4, e)) * 26; we = np.where(rng.random(e) < .5, rng.uniform(.5, 1.2, e), 0)
    a = np.zeros((n, 12)); a[:, 0] = np.r_[x, toX(np.radians(lo)), toX(np.radians(LC)) + q_ * np.cos(f) * STORM[0] / dx]; a[:, 1] = np.r_[j, toY(wake_lat(lo) + rng.standard_normal(w) * (.8 + 1.6 * far)), toY(BC) + q_ * np.sin(f) * STORM[1] / dx]; a[:, 2] = np.r_[r, rw, re] / dx; a[:, 3] = rng.uniform(1., 1.8, n); a[:, 4] = np.r_[s, sw, se] * STRONG; a[:, 5] = np.r_[wh, ww, we]; a[:, 6] = rng.normal(.0, .16, n) - .08 * a[:, 5]; a[:, 7] = rng.normal(0, .22, n); a[:, 9] = rng.uniform(.04, .10, n); return a
def patches(dt):
    """larger clouds that are only a little lighter, darker, bluer or redder: the wind draws them out to streaks and folds them"""
    k = rng.poisson(PATCH * dt); j = np.interp(rng.random(k), cum, np.arange(ny)); a = np.zeros((k, 8)); a[:, 0], a[:, 1], a[:, 2] = rng.random(k) * nx, j, np.exp(rng.normal(math.log(.021), .5, k)).clip(.008, .06) / dx; a[:, 3] = rng.uniform(1., 2.4, k); a[:, 6] = rng.normal(0, .17, k) * band(np.interp(j, np.arange(ny), deg), 1) / .5; a[:, 7] = rng.normal(0, .30, k); return a
KEEP = dict(t=[], f=[], born=[], patch=[]); EVERY = get("every", .0065); WIDE = .56
def note(k, a, when):
    """remembers storms in the units of the globe: x, y in radians of the map, r, long, strength, white, brown, hue, when born, how long it lives, speed"""
    if len(a): b = np.zeros((len(a), 11)); b[:, :8] = a[:, :8]; b[:, 0] = (a[:, 0] + .5) * dx - np.pi; b[:, 1] = (a[:, 1] + .5 - ny / 2) * dx; b[:, 2] *= dx; b[:, 8] = when; b[:, 9] = a[:, 9] if a.shape[1] > 9 else 0; b[:, 10] = np.interp(a[:, 1], np.arange(ny), U); KEEP[k].append(b)
def snap():
    """all fields round the great storm at this moment"""
    i, j, r = int(toX(np.radians(LC))), int(toY(BC)), int(WIDE / dx); w = np.s_[j - r:j + r, i - r:i + r]; KEEP["t"].append(t); KEEP["x0"], KEEP["y0"] = (i - r + .5) * dx - np.pi, (j - r + .5 - ny / 2) * dx; KEEP["f"].append(cp.asnumpy(cp.stack([q[w], (u + Ug[:, None])[w], v[w], *[C[k][w] for k in range(4)]]).astype(cp.float16)))
HELD = held(MODE); wall = get("wall", 460.)
for stage, (grid, long) in enumerate(STAGES):
    if stage: S[:, :3] *= grid / nx; m = grid // nx; q = finer(q, m); C = cp.stack([finer(a, m) for a in C]); qo = Co = None; cp.get_default_memory_pool().free_all_blocks()
    setup(grid); dt, end = cfl * dx / 1.8, t + long
    if not stage: q = cp.zeros((ny, nx), cp.float32); C = cp.zeros((4, ny, nx), cp.float32); C[0], C[3] = (cp.asarray(np.repeat(np.repeat(cp.asnumpy(a), 8, 0), 8, 1)) for a in (C0, H0))
    print(f"{name}: {nx} x {ny}, L 1/{1 / L:.0f}, about {long / dt:.0f} steps, ready {time.time() - t0:.1f} s", flush=True)
    while t < end - 1e-6 and time.time() - t0 < wall:
        keeping = SAVE and stage == len(STAGES) - 1 and t >= TEND - SAVE; new = born(RATE, dt)
        if keeping and not KEEP["t"]: note("born", S[S[:, 8] < S[:, 9]], t - S[S[:, 8] < S[:, 9], 8])
        keeping and note("born", new, t); S = np.concatenate([S[S[:, 8] < S[:, 9]], new]); s = S[:, :8].copy(); s[:, 4:8] *= (dt / S[:, 9])[:, None]; R = int(min(3 * S[:, 2].max() * 1.8, .09 / dx)) if len(S) else 1
        fire(splat, s, R); S[:, 8] += dt; s = patches(dt); keeping and note("patch", s, t); len(s) and fire(splat, s, int(3 * (s[:, 2] * s[:, 3]).max()) + 1); S[:, 0] = (S[:, 0] + np.interp(S[:, 1], np.arange(ny), U) * dt / dx) % nx
        for group in HELD.values():
            H = np.array([[toX(h["lon"] + h.get("v", 0.) * (t - TEND)) % nx if "lon" in h else h["x"] / dx - .5, toY(h["lat"]) if "lat" in h else h["y"] / dx - .5, h["a"] / dx, h["b"] / dx, h["q"], 1 - math.exp(-dt / h["tq"]), 1 - math.exp(-dt / h["tc"]), h["kind"]] for h in group], f4); fire(hold, H, int(1.72 * H[:, 2:4].max()) + 1, np.float32(dt))
        z = cf.rfft2(q); decay[0, 0] = math.exp(-dt / TJ); z *= decay; q = cf.irfft2(z, s=(ny, nx)); z *= inv; u = cf.irfft2(-1j * ky * z, s=(ny, nx)); v = cf.irfft2(1j * kx * z, s=(ny, nx))
        if keeping and (not KEEP["t"] or t >= KEEP["t"][-1] + EVERY): snap()
        if n % 10 == 0: top = float(max(cp.abs(u + Ug[:, None]).max(), cp.abs(v).max())); dt = min(cfl * dx / max(top, .3), .02)
        K = cp.asarray(np.array([math.exp(-dt / TD), 1 - math.exp(-dt / TB), math.exp(-dt / TW), math.exp(-dt / TN), math.sqrt(1 - math.exp(-2 * dt / TN)), 1 - math.exp(-dt / TH)], f4)); r = rng.integers(0, 1 << 30, 3)
        carry((nx, ny), (32, 8), (q, C, u, v, Ug, Qg, C0, H0, NOISE[int(r[0] % 3)], K, cp.asarray(np.array([toX(np.radians(LC)), toY(BC), STORM[0] / dx if MODE == "globe" else -1, STORM[1] / dx, CIN * dt], f4)), qo, Co, np.int32(nx), np.int32(ny), np.int32(cx), np.int32(cy), np.int32(r[1] % nx), np.int32(r[2] % ny), np.float32(dt / dx))); q, qo, C, Co = qo, q, Co, C; t += dt; n += 1
        if n % 250 == 0: print(f"  {n} steps, t {t:.2f}, fastest {top:.2f}, turning {float(q.std()):.1f}, storms {len(S)}, {time.time() - t0:.0f} s", flush=True)
z = cf.rfft2(q) * inv; psi = cf.irfft2(z, s=(ny, nx)); u = cf.irfft2(-1j * ky * z, s=(ny, nx)) + Ug[:, None]; v = cf.irfft2(1j * kx * z, s=(ny, nx))
if KEEP["t"]: u -= Ug[:, None]; snap(); u += Ug[:, None]; np.save(f"{OUT}/then.npy", np.stack(KEEP.pop("f"))); pickle.dump(dict(KEEP, dx=dx, Q=Q, y=(np.arange(ny) + .5 - ny / 2) * dx, end=t, seed=seed, born=np.concatenate(KEEP["born"]), patch=np.concatenate(KEEP["patch"])), open(f"{OUT}/then.pkl", "wb"))
for k, a in (("q", q), ("psi", psi * 100), ("u", u), ("v", v), ("brown", C[0]), ("white", C[1]), ("grain", C[2]), ("hue", C[3])): np.save(f"{OUT}/{k}.npy", cp.asnumpy(a.astype(cp.float16)))
json.dump(dict(nx=nx, ny=ny, L=L, t=t, steps=n, mode=MODE), open(f"{OUT}/about.json", "w")); print(f"DONE {name}: {n} steps, t {t:.2f}, {time.time() - t0:.0f} s, card {cp.get_default_memory_pool().total_bytes() / 1e9:.1f} GB", flush=True)
