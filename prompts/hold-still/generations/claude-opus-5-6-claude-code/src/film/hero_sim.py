"""Hold Still: the fire that makes the scar. A gas simulation on the graphics card (Warp) around the real outline of the trunk, seen through the camera of the film.
../py/bin/python src_s/hero_sim.py out=<folder> dx=.04 t0=12.7 t1=18.3 every=4 w=1280 from=... to=...
One conserved mixture of wood gas and air: it burns where both meet, so the flames are thin sheets as in nature. Every picture is written as <number>.npz: E = light (sum, and sum times heat), T = what the smoke lets through, D = distance; lamps.json = the light it throws."""
import warp as wp, numpy as np, os, sys, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("HS_VIEW", "B")
import film
K = dict(out="out/hero", dx=.04, t0=12.7, t1=18.3, every=4, w=1280, sor=40, conf=.30, buoy=15., tau=.9, decay=.9, zst=.22, seed=3, a=0., b=99., sub=2, wind=1.0, rad="/root/work/holdstill/share/hero_rad.npz", gain=1., stats=1)
for q in sys.argv[1:]: n, v = q.split("=", 1); K[n] = type(K[n])(v)
wp.init(); wp.config.quiet = True; dx = K["dx"]; LO = np.array([-6.4, -7.0, -1.0]); HI = np.array([6.4, 1.4, 10.4]); N = np.round((HI - LO) / dx).astype(int); nx, ny, nz = (int(v) for v in N); print("cells", N, round(nx * ny * nz / 1e6, 1), "M", flush=True)
D_ = np.load(K["rad"]); RT, RZ, RR = D_["t"], D_["z"], D_["R"]; GX, GY, GG = D_["x"], D_["y"], D_["G"]
F3 = wp.array3d(dtype=wp.float32); HOL = math.radians(film.HOLLOW_AZ)


@wp.struct
class G:
    lo: wp.vec3
    dx: wp.float32
    nx: wp.int32
    ny: wp.int32
    nz: wp.int32
    rad: wp.array2d(dtype=wp.float32)
    z0: wp.float32
    dz: wp.float32
    nr: wp.int32
    gnd: wp.array2d(dtype=wp.float32)
    t: wp.float32
    # strengths of the parts that give gas: heap at the wound, litter around the foot, bark, wound; height of the burning bark
    heap: wp.float32
    litter: wp.float32
    bark: wp.float32
    wound: wp.float32
    top: wp.float32
    woundtop: wp.float32
    hol: wp.float32
    zst: wp.float32
    tau: wp.float32


@wp.func
def sam(f: wp.array3d(dtype=wp.float32), p: wp.vec3) -> wp.float32:
    x = wp.clamp(p[0], 0.0, float(f.shape[0]) - 1.001); y = wp.clamp(p[1], 0.0, float(f.shape[1]) - 1.001); z = wp.clamp(p[2], 0.0, float(f.shape[2]) - 1.001)
    i = int(x); j = int(y); k = int(z); a = x - float(i); b = y - float(j); c = z - float(k)
    return ((f[i, j, k] * (1.0 - c) + f[i, j, k + 1] * c) * (1.0 - b) + (f[i, j + 1, k] * (1.0 - c) + f[i, j + 1, k + 1] * c) * b) * (1.0 - a) + ((f[i + 1, j, k] * (1.0 - c) + f[i + 1, j, k + 1] * c) * (1.0 - b) + (f[i + 1, j + 1, k] * (1.0 - c) + f[i + 1, j + 1, k + 1] * c) * b) * a


@wp.func
def lim(f: wp.array3d(dtype=wp.float32), p: wp.vec3, v: wp.float32) -> wp.float32:
    x = wp.clamp(p[0], 0.0, float(f.shape[0]) - 1.001); y = wp.clamp(p[1], 0.0, float(f.shape[1]) - 1.001); z = wp.clamp(p[2], 0.0, float(f.shape[2]) - 1.001); i = int(x); j = int(y); k = int(z)
    a = wp.min(wp.min(wp.min(f[i, j, k], f[i + 1, j, k]), wp.min(f[i, j + 1, k], f[i + 1, j + 1, k])), wp.min(wp.min(f[i, j, k + 1], f[i + 1, j, k + 1]), wp.min(f[i, j + 1, k + 1], f[i + 1, j + 1, k + 1])))
    b = wp.max(wp.max(wp.max(f[i, j, k], f[i + 1, j, k]), wp.max(f[i, j + 1, k], f[i + 1, j + 1, k])), wp.max(wp.max(f[i, j, k + 1], f[i + 1, j, k + 1]), wp.max(f[i, j + 1, k + 1], f[i + 1, j + 1, k + 1])))
    return wp.clamp(v, a, b)


@wp.func
def vel(u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), p: wp.vec3) -> wp.vec3:
    return wp.vec3(sam(u, p + wp.vec3(0.5, 0.0, 0.0)), sam(v, p + wp.vec3(0.0, 0.5, 0.0)), sam(w, p + wp.vec3(0.0, 0.0, 0.5)))


@wp.func
def back(u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), p: wp.vec3, h: wp.float32) -> wp.vec3:
    m = p - 0.5 * h * vel(u, v, w, p); return p - h * vel(u, v, w, m)


@wp.func
def trunk_r(g: G, x: wp.float32, y: wp.float32, z: wp.float32) -> wp.float32:
    a = wp.atan2(x, y) / 6.2831853; a = (a - wp.floor(a)) * 720.0; i = int(a) % 720; fa = a - wp.floor(a); b = wp.clamp((z - g.z0) / g.dz, 0.0, float(g.nr) - 1.001); k = int(b); fb = b - float(k); i1 = (i + 1) % 720
    return (g.rad[i, k] * (1.0 - fb) + g.rad[i, k + 1] * fb) * (1.0 - fa) + (g.rad[i1, k] * (1.0 - fb) + g.rad[i1, k + 1] * fb) * fa


@wp.func
def ground_z(g: G, x: wp.float32, y: wp.float32) -> wp.float32:
    a = wp.clamp((x + 8.0) * 10.0, 0.0, float(g.gnd.shape[0]) - 1.001); b = wp.clamp((y + 10.0) * 10.0, 0.0, float(g.gnd.shape[1]) - 1.001); i = int(a); j = int(b); c = a - float(i); d = b - float(j)
    return (g.gnd[i, j] * (1.0 - d) + g.gnd[i, j + 1] * d) * (1.0 - c) + (g.gnd[i + 1, j] * (1.0 - d) + g.gnd[i + 1, j + 1] * d) * c


@wp.func
def place(g: G, i: wp.float32, j: wp.float32, k: wp.float32) -> wp.vec3:
    return g.lo + wp.vec3(i + 0.5, j + 0.5, k + 0.5) * g.dx


@wp.kernel
def solids(g: G, s: wp.array3d(dtype=wp.uint8), src: wp.array3d(dtype=wp.float32)):
    i, j, k = wp.tid(); p = place(g, float(i), float(j), float(k)); gz = ground_z(g, p[0], p[1]); r = wp.sqrt(p[0] * p[0] + p[1] * p[1]); R = trunk_r(g, p[0], p[1], p[2]); d = r - R; h = p[2] - gz
    if d < 0.0 or h < 0.0:
        s[i, j, k] = wp.uint8(1); src[i, j, k] = 0.0; return
    s[i, j, k] = wp.uint8(0); st = wp.rand_init(11); az = wp.atan2(p[0], p[1]); da = az - g.hol; da = da - 6.2831853 * wp.floor(da / 6.2831853 + 0.5); sd = da * r; q = 0.0
    n1 = wp.noise(st, wp.vec4(p[0] * 1.7, p[1] * 1.7, p[2] * 1.7, g.t * 1.1)); n2 = wp.noise(st, wp.vec4(p[0] * 4.6 + 9.0, p[1] * 4.6, p[2] * 4.6, g.t * 2.3)); n = 0.5 + 0.9 * n1 + 0.6 * n2
    R0 = trunk_r(g, p[0], p[1], gz + 0.25); dr = r - R0
    # heap of fallen branches and bark that has gathered at the foot
    e = wp.exp(-(sd * sd) / 2.2) * wp.exp(-wp.max(dr - 0.25, 0.0) * wp.max(dr - 0.25, 0.0) / 0.35); hh = 0.08 + 0.42 * e
    if wp.abs(h - hh) < 1.1 * g.dx and dr < 1.7: q = wp.max(q, g.heap * wp.smoothstep(0.15, 0.6, e) * wp.clamp(n * 1.25 + 0.15, 0.0, 1.0))
    # needles and twigs around the foot
    if h < 1.6 * g.dx and dr < 2.0: q = wp.max(q, g.litter * wp.smoothstep(1.7, 0.4, dr) * wp.smoothstep(0.50, 0.85, 0.5 + 0.55 * n1 + 1.0 * n2))
    # the bark itself, up to a rising height, in patches
    if d < 1.7 * g.dx:
        lim_ = g.top * wp.exp(-sd * sd / 14.0) * (0.75 + 0.8 * n1)
        q = wp.max(q, g.bark * wp.smoothstep(lim_, 0.55 * lim_, h) * wp.smoothstep(0.40, 0.80, n))
        wd = 0.16 + 0.55 * wp.exp(-h / 1.5)
        if wp.abs(sd) < 2.0 * wd: q = wp.max(q, g.wound * wp.smoothstep(2.0 * wd, 0.8 * wd, wp.abs(sd)) * wp.smoothstep(g.woundtop, 0.6 * g.woundtop, h) * wp.clamp(n * 1.3, 0.0, 1.0))
    src[i, j, k] = wp.clamp(q, 0.0, 1.0)


@wp.kernel
def adv(u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), f: wp.array3d(dtype=wp.float32), o: wp.array3d(dtype=wp.float32), off: wp.vec3, h: wp.float32):
    i, j, k = wp.tid(); p = wp.vec3(float(i), float(j), float(k)) - off; o[i, j, k] = sam(f, back(u, v, w, p, h) + off)


@wp.kernel
def fix(u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), f: wp.array3d(dtype=wp.float32), a: wp.array3d(dtype=wp.float32), o: wp.array3d(dtype=wp.float32), off: wp.vec3, h: wp.float32, s: wp.float32):
    i, j, k = wp.tid(); p = wp.vec3(float(i), float(j), float(k)) - off; b = back(u, v, w, p, h) + off; r = sam(a, back(u, v, w, p, -h) + off); o[i, j, k] = lim(f, b, a[i, j, k] + 0.5 * s * (f[i, j, k] - r))


@wp.func
def heat(z: wp.float32, a: wp.float32, zst: wp.float32, tau: wp.float32) -> wp.float32:
    t = wp.min(z / zst, 1.0) * (1.0 - 0.35 * wp.max(z - zst, 0.0) / (1.0 - zst)); return t * (0.35 + 0.65 * wp.exp(-a / (1.6 * tau)))


@wp.kernel
def feed(g: G, Z: wp.array3d(dtype=wp.float32), W: wp.array3d(dtype=wp.float32), src: wp.array3d(dtype=wp.float32), s: wp.array3d(dtype=wp.uint8), dt: wp.float32, decay: wp.float32):
    i, j, k = wp.tid()
    if s[i, j, k] == wp.uint8(1):
        Z[i, j, k] = 0.0; W[i, j, k] = 0.0; return
    z = Z[i, j, k] * wp.exp(-decay * dt); w = W[i, j, k] * wp.exp(-decay * dt) + z * dt; q = src[i, j, k]
    if q > 0.02 and q > z: w = w * wp.max(z, 0.001) / q; z = q
    Z[i, j, k] = z; W[i, j, k] = wp.max(w, 0.0)


@wp.kernel
def curl(u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), o: wp.array3d(dtype=wp.vec3)):
    i, j, k = wp.tid()
    if i < 1 or j < 1 or k < 1 or i > o.shape[0] - 2 or j > o.shape[1] - 2 or k > o.shape[2] - 2:
        o[i, j, k] = wp.vec3(0.0, 0.0, 0.0); return
    o[i, j, k] = 0.25 * wp.vec3((w[i, j + 1, k] + w[i, j + 1, k + 1] - w[i, j - 1, k] - w[i, j - 1, k + 1]) - (v[i, j, k + 1] + v[i, j + 1, k + 1] - v[i, j, k - 1] - v[i, j + 1, k - 1]), (u[i, j, k + 1] + u[i + 1, j, k + 1] - u[i, j, k - 1] - u[i + 1, j, k - 1]) - (w[i + 1, j, k] + w[i + 1, j, k + 1] - w[i - 1, j, k] - w[i - 1, j, k + 1]), (v[i + 1, j, k] + v[i + 1, j + 1, k] - v[i - 1, j, k] - v[i - 1, j + 1, k]) - (u[i, j + 1, k] + u[i + 1, j + 1, k] - u[i, j - 1, k] - u[i + 1, j - 1, k]))


@wp.kernel
def force(g: G, o: wp.array3d(dtype=wp.vec3), Z: wp.array3d(dtype=wp.float32), W: wp.array3d(dtype=wp.float32), f: wp.array3d(dtype=wp.vec3), conf: wp.float32, buoy: wp.float32):
    i, j, k = wp.tid(); z = Z[i, j, k]; a = W[i, j, k] / wp.max(z, 1.0e-4); b = wp.vec3(0.0, 0.0, buoy * heat(z, a, g.zst, g.tau))
    if i > 0 and j > 0 and k > 0 and i < o.shape[0] - 1 and j < o.shape[1] - 1 and k < o.shape[2] - 1:
        n = wp.vec3(wp.length(o[i + 1, j, k]) - wp.length(o[i - 1, j, k]), wp.length(o[i, j + 1, k]) - wp.length(o[i, j - 1, k]), wp.length(o[i, j, k + 1]) - wp.length(o[i, j, k - 1])); l = wp.length(n)
        if l > 1.0e-5: b = b + conf / g.dx * wp.cross(n / l, o[i, j, k]) * wp.smoothstep(0.02, 0.15, z)          # stirring only in and next to the flames
    f[i, j, k] = b


@wp.kernel
def push(g: G, u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), f: wp.array3d(dtype=wp.vec3), s: wp.array3d(dtype=wp.uint8), dt: wp.float32, wind: wp.float32):
    i, j, k = wp.tid(); one = wp.uint8(1); me = s[i, j, k] == one
    if i == 0: u[i, j, k] = u[i + 1, j, k]
    elif me or s[i - 1, j, k] == one: u[i, j, k] = 0.0
    else: u[i, j, k] = u[i, j, k] + 0.5 * dt * (f[i, j, k][0] + f[i - 1, j, k][0])
    if j == 0: v[i, j, k] = wind * wp.min(1.0, 0.35 + 0.12 * float(k) * g.dx)
    elif me or s[i, j - 1, k] == one: v[i, j, k] = 0.0
    else: v[i, j, k] = v[i, j, k] + 0.5 * dt * (f[i, j, k][1] + f[i, j - 1, k][1])
    if k == 0: w[i, j, k] = 0.0
    elif me or s[i, j, k - 1] == one: w[i, j, k] = 0.0
    else: w[i, j, k] = w[i, j, k] + 0.5 * dt * (f[i, j, k][2] + f[i, j, k - 1][2])
    # calm rim: what leaves the box does not come back, and nothing gets faster than real flames do
    m = float(wp.min(wp.min(i, g.nx - 1 - i), wp.min(wp.min(j, g.ny - 1 - j), g.nz - 1 - k))) * g.dx; q = wp.exp(-dt * (0.12 + 9.0 * wp.smoothstep(0.7, 0.0, m)))
    u[i, j, k] = wp.clamp(u[i, j, k] * q, -9.0, 9.0); v[i, j, k] = wp.clamp(wind * 0.6 + (v[i, j, k] - wind * 0.6) * q, -9.0, 9.0); w[i, j, k] = wp.clamp(w[i, j, k] * q, -7.0, 14.0)
    if me: u[i, j, k] = 0.0; v[i, j, k] = 0.0; w[i, j, k] = 0.0


@wp.kernel
def diverg(g: G, u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), s: wp.array3d(dtype=wp.uint8), src: wp.array3d(dtype=wp.float32), d: wp.array3d(dtype=wp.float32), blow: wp.float32):
    i, j, k = wp.tid()
    if s[i, j, k] == wp.uint8(1): d[i, j, k] = 0.0; return
    a = u[i, j, k]; b = v[i, j, k]; c = w[i, j, k]
    if i + 1 < u.shape[0]: a = u[i + 1, j, k] - a
    else: a = 0.0
    if j + 1 < u.shape[1]: b = v[i, j + 1, k] - b
    else: b = 0.0
    if k + 1 < u.shape[2]: c = w[i, j, k + 1] - c
    else: c = 0.0
    d[i, j, k] = a + b + c - blow * src[i, j, k]


@wp.kernel
def relax(p: wp.array3d(dtype=wp.float32), d: wp.array3d(dtype=wp.float32), s: wp.array3d(dtype=wp.uint8), col: wp.int32, om: wp.float32):
    i, j, h = wp.tid(); k = 2 * h + (i + j + col) % 2; one = wp.uint8(1)
    if k >= p.shape[2]: return
    if s[i, j, k] == one:
        p[i, j, k] = 0.0; return
    n = 0.0; a = 0.0
    if i > 0:
        if s[i - 1, j, k] != one: a += p[i - 1, j, k]; n += 1.0
    else: n += 1.0
    if i < p.shape[0] - 1:
        if s[i + 1, j, k] != one: a += p[i + 1, j, k]; n += 1.0
    else: n += 1.0
    if j > 0:
        if s[i, j - 1, k] != one: a += p[i, j - 1, k]; n += 1.0
    if j < p.shape[1] - 1:
        if s[i, j + 1, k] != one: a += p[i, j + 1, k]; n += 1.0
    else: n += 1.0
    if k > 0:
        if s[i, j, k - 1] != one: a += p[i, j, k - 1]; n += 1.0
    if k < p.shape[2] - 1:
        if s[i, j, k + 1] != one: a += p[i, j, k + 1]; n += 1.0
    else: n += 1.0
    if n > 0.0: p[i, j, k] = p[i, j, k] + om * ((a - d[i, j, k]) / n - p[i, j, k])


@wp.kernel
def grad(u: wp.array3d(dtype=wp.float32), v: wp.array3d(dtype=wp.float32), w: wp.array3d(dtype=wp.float32), p: wp.array3d(dtype=wp.float32), s: wp.array3d(dtype=wp.uint8)):
    i, j, k = wp.tid(); one = wp.uint8(1)
    if s[i, j, k] == one: u[i, j, k] = 0.0; v[i, j, k] = 0.0; w[i, j, k] = 0.0; return
    c = p[i, j, k]
    if i > 0:
        if s[i - 1, j, k] == one: u[i, j, k] = 0.0
        else: u[i, j, k] = u[i, j, k] - (c - p[i - 1, j, k])
    else: u[i, j, k] = u[i, j, k] - c
    if j > 0:
        if s[i, j - 1, k] == one: v[i, j, k] = 0.0
        else: v[i, j, k] = v[i, j, k] - (c - p[i, j - 1, k])
    if k > 0:
        if s[i, j, k - 1] == one: w[i, j, k] = 0.0
        else: w[i, j, k] = w[i, j, k] - (c - p[i, j, k - 1])


@wp.func
def shine(z: wp.float32, a: wp.float32, zst: wp.float32, tau: wp.float32) -> wp.vec2:
    """light of the glowing soot, and its heat"""
    q = wp.exp(-a / tau); s = wp.smoothstep(0.55 * zst, 1.15 * zst, z) * (1.0 - 0.72 * wp.smoothstep(1.3 * zst, 0.95, z)) * wp.smoothstep(0.0, 0.13, a); return wp.vec2(s * (0.10 + 0.90 * q) * wp.smoothstep(0.06, 0.40, q), q)


@wp.kernel
def march(g: G, Z: wp.array3d(dtype=wp.float32), W: wp.array3d(dtype=wp.float32), c: wp.vec3, rx: wp.vec3, ry: wp.vec3, rz: wp.vec3, f: wp.float32, wh: wp.vec2, o: wp.array2d(dtype=wp.vec4), od: wp.array2d(dtype=wp.vec2), share: wp.float32):
    y, x = wp.tid(); d = wp.normalize(rx * ((float(x) + 0.5 - wh[0] * 0.5) / f) - ry * ((float(y) + 0.5 - wh[1] * 0.5) / f) - rz); lo = g.lo; hi = g.lo + wp.vec3(float(g.nx), float(g.ny), float(g.nz)) * g.dx; a = 0.05; b = 99.0
    for q in range(3):
        if wp.abs(d[q]) > 1.0e-6: t1 = (lo[q] - c[q]) / d[q]; t2 = (hi[q] - c[q]) / d[q]; a = wp.max(a, wp.min(t1, t2)); b = wp.min(b, wp.max(t1, t2))
    if b <= a: return
    ds = 0.8 * g.dx; st = wp.rand_init(7, y * 4096 + x); t = float(a + ds * wp.randf(st)); E = float(0.0); H = float(0.0); T = float(1.0); DD = float(0.0)
    while t < b and T > 0.02:
        p = c + d * t; i = (p - g.lo) / g.dx - wp.vec3(0.5, 0.5, 0.5); z = sam(Z, i)
        r = wp.sqrt(p[0] * p[0] + p[1] * p[1])
        if r < 6.0:
            if r < trunk_r(g, p[0], p[1], p[2]) - 0.01: break
        if p[2] < ground_z(g, p[0], p[1]) - 0.02: break
        if z > 0.004:
            w = sam(W, i); age = w / wp.max(z, 1.0e-4); s = shine(z, age, g.zst, g.tau); m = wp.min(wp.min(p[0] - lo[0], hi[0] - p[0]), wp.min(p[1] - lo[1], hi[2] - p[2])); e = wp.smoothstep(0.0, 1.2, m) * wp.smoothstep(0.03, 0.22, p[2] - ground_z(g, p[0], p[1]))
            em = s[0] * ds * e; E += T * em; H += T * em * s[1]; DD += T * em * t; sm = 1.6 * wp.smoothstep(0.004, 0.10, z) * z * (1.0 - wp.exp(-age / 0.6)) * e; T = T * wp.exp(-(s[0] * 2.2 * e + sm) * ds)
        t += ds
    o[y, x] = o[y, x] + wp.vec4(E, H, T, DD) * share; od[y, x] = od[y, x] + wp.vec2(1.0, 0.0) * share


@wp.kernel
def lampsum(g: G, Z: wp.array3d(dtype=wp.float32), W: wp.array3d(dtype=wp.float32), s: wp.array3d(dtype=wp.uint8), o: wp.array3d(dtype=wp.float32)):
    i, j, k = wp.tid()
    if s[i, j, k] == wp.uint8(1): return
    z = Z[i, j, k]
    if z > 0.02: wp.atomic_add(o, i // 8, j // 8, k // 8, shine(z, W[i, j, k] / z, g.zst, g.tau)[0] * g.dx * g.dx * g.dx)


sm = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(min(max((v - a) / (b - a), 0.), 1.))
def burn(t):
    """how strongly each part burns at a second of the film"""
    pulse = lambda c, a, b, h: h * sm(c - a, c, t) * (1 - sm(c, c + b, t)); late = sum(pulse(c, .28, .20, .8) for c in (15.95, 16.40, 16.85, 17.30, 17.80))
    hw = sm(13.95, 15.45, t)
    return dict(heap=sm(13.0, 13.5, t) * (1 - sm(14.15, 14.85, t)) , litter=.95 * sm(12.75, 13.1, t) * (1 - sm(13.8, 14.6, t)), bark=.9 * sm(13.3, 13.8, t) * (1 - sm(14.05, 14.8, t)), wound=sm(13.6, 14.1, t) * (1 - .45 * sm(14.5, 15.0, t)) * (1 - sm(14.95, 15.45, t)) + .8 * late, top=.6 + 5.2 * sm(13.2, 14.2, t), woundtop=.8 + 2.4 * hw - 2.1 * sm(15.45, 15.65, t) + 1.3 * sm(15.9, 17.9, t))


def main():
    A = lambda: wp.zeros((nx, ny, nz), dtype=wp.float32)
    u, v, w, u1, v1, w1, t1, t2, Z, W, p, d, src = (A() for _ in range(13)); om, fo = (wp.zeros((nx, ny, nz), dtype=wp.vec3) for _ in range(2)); s = wp.zeros((nx, ny, nz), dtype=wp.uint8); dim = (nx, ny, nz)
    g = G(); g.lo = wp.vec3(*LO); g.dx = dx; g.nx, g.ny, g.nz = nx, ny, nz; g.z0 = float(RZ[0]); g.dz = float(RZ[1] - RZ[0]); g.nr = len(RZ); g.gnd = wp.array(GG, dtype=wp.float32); g.hol = HOL; g.zst = K["zst"]; g.tau = K["tau"]
    dt = 1. / 60. / K["sub"]; h = dt / dx; os.makedirs(K["out"], exist_ok=True); L = {}; t0 = time.time(); off = dict(u=wp.vec3(.5, 0., 0.), v=wp.vec3(0., .5, 0.), w=wp.vec3(0., 0., .5), c=wp.vec3(0., 0., 0.)); hw = (int(K["w"] * 9 / 16), K["w"])
    v.fill_(.4)
    for n in range(int(round(K["t0"] * 60)), int(round(min(K["t1"], K["b"]) * 60)) + 1):
        shot = n % K["every"] == 0 and n >= K["a"] * 60; pic, pd = (wp.zeros(hw, dtype=wp.vec4), wp.zeros(hw, dtype=wp.vec2)) if shot else (None, None)
        for k in range(K["sub"]):
            t = n / 60. + (k - K["sub"] / 2 + .5) * dt; g.t = t; i = np.clip((t - RT[0]) / (RT[1] - RT[0]), 0, len(RT) - 1.001); j = int(i); g.rad = wp.array(RR[j] * (1 - i + j) + RR[j + 1] * (i - j), dtype=wp.float32)
            for a, b in burn(t).items(): setattr(g, a, float(b))
            wp.launch(solids, dim, [g, s, src])
            # everything is carried along by the air
            for f, o, e in ((u, u1, off["u"]), (v, v1, off["v"]), (w, w1, off["w"])): wp.launch(adv, dim, [u, v, w, f, t1, e, h]); wp.launch(fix, dim, [u, v, w, f, t1, o, e, h, .9])
            for f, o in ((Z, d), (W, t2)):
                wp.launch(adv, dim, [u, v, w, f, t1, off["c"], h]); wp.launch(fix, dim, [u, v, w, f, t1, o, off["c"], h, 1.]); wp.copy(f, o)
            u, u1, v, v1, w, w1 = u1, u, v1, v, w1, w
            wp.launch(feed, dim, [g, Z, W, src, s, dt, K["decay"]]); wp.launch(curl, dim, [u, v, w, om]); wp.launch(force, dim, [g, om, Z, W, fo, K["conf"] * dx, K["buoy"]]); wp.launch(push, dim, [g, u, v, w, fo, s, dt, K["wind"]])
            wp.launch(diverg, dim, [g, u, v, w, s, src, d, .45])
            for q in range(K["sor"]): c = 1.0 if q == 0 else 1.85 if q < K["sor"] - 4 else 1.; wp.launch(relax, (nx, ny, nz // 2 + 1), [p, d, s, 0, c]); wp.launch(relax, (nx, ny, nz // 2 + 1), [p, d, s, 1, c])
            wp.launch(grad, dim, [u, v, w, p, s])
            if shot:
                q, yaw, pit, lens = film.view(t); a, e = math.radians(yaw), math.radians(pit); f = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]); r = np.array([math.cos(a), -math.sin(a), 0.]); up = np.cross(r, f)
                wp.launch(march, hw, [g, Z, W, wp.vec3(*q), wp.vec3(*r), wp.vec3(*up), wp.vec3(*(-f)), lens / 36. * hw[1], wp.vec2(float(hw[1]), float(hw[0])), pic, pd, 1. / K["sub"]])
        co = wp.zeros((nx // 8 + 1, ny // 8 + 1, nz // 8 + 1), dtype=wp.float32); wp.launch(lampsum, dim, [g, Z, W, s, co]); c = co.numpy(); X, Y, Q = np.meshgrid(*[LO[a_] + (np.arange(c.shape[a_]) + .5) * 8 * dx for a_ in range(3)], indexing="ij"); row = []
        for x0, x1 in ((-6.4, -2.2), (-2.2, -.6), (-.6, 1.2), (1.2, 6.4)):
            for z0, z1 in ((-1., 1.2), (1.2, 3.2), (3.2, 10.4)): m = (X >= x0) & (X < x1) & (Q >= z0) & (Q < z1); e = float(c[m].sum()); row.append([float((X[m] * c[m]).sum() / e), float((Y[m] * c[m]).sum() / e), float((Q[m] * c[m]).sum() / e), e] if e > 1e-5 else [0., 0., 0., 0.])
        L[n] = row
        if shot:
            o = pic.numpy(); cov = pd.numpy()[..., :1]; np.savez_compressed(f"{K['out']}/{n:06d}.part.npz", E=o[..., 0].astype(np.float16), H=o[..., 1].astype(np.float16), T=(o[..., 2] + 1 - cov[..., 0]).astype(np.float16), D=(o[..., 3] / np.maximum(o[..., 0], 1e-5)).astype(np.float16)); os.replace(f"{K['out']}/{n:06d}.part.npz", f"{K['out']}/{n:06d}.npz")
        if n % 12 == 0 and K["stats"]:
            zz = Z.numpy(); top = np.where((zz > K["zst"] * .7).any((0, 1)))[0]; print(f"{n/60:.2f} {time.time()-t0:.0f} s  light {c.sum():.3f} m3, fastest up {float(w.numpy().max()):.1f} m/s, burning gas up to {LO[2]+ (top.max() if len(top) else 0)*dx:.1f} m, gas {zz.sum()*dx**3:.2f} m3", flush=True)
    json.dump(L, open(f"{K['out']}/lamps.json", "w")); print("done", round(time.time() - t0), "s", flush=True)


main()
