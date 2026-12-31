"""The silk in motion. It already slides when the picture starts, catches on the towers of the ridge, pulls tight and stands up like a tent,
slips free tower by tower, and the slack runs away through it as one long wave. Metres and seconds, true gravity.
python pull.py [n=1025] [tag=a] [key=value ...]     writes data/pull/<tag>/x_0000.npy ... (60 a second) and meta.npz"""
import json, os, sys, time
import numpy as np, warp as wp
from scipy.ndimage import gaussian_filter, zoom, maximum_filter, minimum_filter
from layout import *
from land import *
from noise import gnoise
from cover import lake_dist
from silk import sheet, solve, folds, woods, tips, ramp, SPARE, PULL, CATCH
import thorns

wp.config.quiet = True; wp.init(); wp.set_module_options({"enable_backward": False}); dev = 'cuda:0'; FPS = 60

# What can be tried from the command line. Times count from the first picture.
PAR = dict(n=1025, tag='a', pre=.8, dur=5., sub=8, its=2, start=175., leadsoft=30.,          # start: how far behind the ridge the hem is at the first picture
           v0=112., creep=22., v1=190., brake=.45, go=.5,                     # speed it is pulled at: before, while it is caught, after; seconds in which the pull gives way and comes back
           grip0=1000., grip1=1700., servo=14.,                                # whoever pulls holds the cloth this far from the hem; everything nearer only follows through its own threads
           f0=400., f1=18., f2=500., brk=600., near2=1., high=30., still=1,                              # how hard the pull may be (m/s2 on every metre held): before, while caught, after; how hard it may brake; how much of it the near cloth feels directly after the slip; a tower gets hold only of cloth less than this far above its tip; still=1: old stretch is taken out without turning into speed
           cling=12., cl0=650., cl1=1200., hug=10., over=11.,                                    # air cannot get under miles of cloth in a moment, so far from the hem it does not leave the ground (1/s); this far in it begins, and is complete; the same for the near cloth before it is caught; how far around it a treetop carries the cloth
           give=.08, rest=1.0,                                                 # far away the threads may be this much longer or shorter than they are, so that the sheet can glide over any land; seconds to settle before it starts to move
           rough=6., edge=55.,                                                 # the last metres of the cloth drag over jagged rock (1/s), as long as the towers hold it
           wave=85., wlen=280., wgo=290., wstart=130., wsoft=4., crest=1., side=3.,              # the slack: height, length and speed of the wave that runs away when the towers let go, where it starts (m past the ridge), how closely the cloth follows the air under it (1/s), how far its crest is from a straight line (0 to 1); what keeps the sheet from shrinking sideways at its edges (1/s2)
           mu=.08, cd0=.12, cd1=.010, keep=.9997, stiff=1., bend=.05, kc=.6, smooth=.02,
           lead='-560:33,-425:59,-205:41,-62:36,128:66,262:20,468:36',               # how far ahead (or behind) the hem runs in front of each tower
           free='128:2.70,262:2.82,468:2.88,-205:2.94,-425:3.00,-560:3.04,-62:3.18', gives='', hold=1., ease=.15,
           thorns=0, pad=4.5, sink=.30, climb=.95, vm=90., longer=0., wider=0., each=1)                             # 1: caught on the horns of thorns.py, which go through the cloth just inside its hem; how far the cloth stays off a horn before that; seconds in which it sinks down around the horn, and in which it is dragged up again to the tip before it slips off; speed of the pull while only the last horn holds; how much longer the sheet is at its far end than the one of the still, and how much wider on the left (m); each=4: only every fourth picture is kept, enough to look at (all of them fill the disk: 4.5 GB for six seconds)
kv = dict(a.split('=', 1) for a in sys.argv[1:]) if __name__ == '__main__' else {}
for k_, v_ in PAR.items(): kv[k_] = type(v_)(kv[k_]) if k_ in kv else v_
p_ = lambda k: kv[k]
pairs = lambda s: {float(a.split(':')[0]): float(a.split(':')[1]) for a in s.split(',') if a}


# ---------- one step ----------
@wp.struct
class Now:
    servo: float
    speed: float
    most: float
    least: float
    near: float
    g: float
    cd0: float
    cd1: float
    keep: float
    cling: float
    hug: float
    rough: float
    wave: float
    wlen: float
    wgo: float
    wstart: float
    wsoft: float
    crest: float
    side: float
    ra: float
    rb: float
    dt: float
    mu: float
    gust: float
    t: float
    top: float
    water: float
    sink: float
    stick: float


@wp.func
def hsh(i: int, j: int, k: int): n = i * 374761393 + j * 668265263 + k * 1440662683; n = (n ^ (n >> 13)) * 1274126177; n = (n ^ (n >> 15)) * 1103515245; return float((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1.


@wp.func
def soft3(p: wp.vec3):
    i = int(wp.floor(p[0])); j = int(wp.floor(p[1])); k = int(wp.floor(p[2])); f = wp.vec3(p[0] - float(i), p[1] - float(j), p[2] - float(k)); u = wp.vec3(f[0] * f[0] * (3. - 2. * f[0]), f[1] * f[1] * (3. - 2. * f[1]), f[2] * f[2] * (3. - 2. * f[2])); r = float(0.)
    for q in range(8): x = q & 1; y = (q >> 1) & 1; z = q >> 2; r = r + hsh(i + x, j + y, k + z) * (u[0] if x == 1 else 1. - u[0]) * (u[1] if y == 1 else 1. - u[1]) * (u[2] if z == 1 else 1. - u[2])
    return r


@wp.func
def swell(x: float, y: float, N: Now, bx: wp.array(dtype=float), bt: wp.array(dtype=float)):
    """The air that was under the tent, on its way: height (m) and how fast it rises (m/s) at one place. It sets off at each tower when that tower lets go."""
    c = x * .989 - y * .150; s = x * .150 + y * .989 - (N.ra + N.rb * c); n = bx.shape[0]; t0 = bt[0]
    for k in range(n - 1):
        if c >= bx[k]: u = wp.clamp((c - bx[k]) / (bx[k + 1] - bx[k]), 0., 1.); u = u * u * (3. - 2. * u); t0 = bt[k] * (1. - u) + bt[k + 1] * u
    a = N.t - t0
    if a <= 0. or N.wave <= 0.: return wp.vec2(0., 0.)
    d = (s - N.wstart - N.wgo * a - N.crest * (78. * wp.sin(c / 250. + 1.9) + 30. * wp.sin(c / 96. + .4))) / N.wlen
    if wp.abs(d) >= 1.: return wp.vec2(0., 0.)
    g = N.wave * (1. + N.crest * (.30 * wp.sin(c / 185. + .7) + .16 * wp.sin(c / 78. + 2.1))) * wp.smoothstep(0., .45, a) * wp.smoothstep(40., 150., s); q = .5 + .5 * wp.cos(3.14159 * d); return wp.vec2(g * q, g * .5 * 3.14159 * wp.sin(3.14159 * d) * N.wgo / N.wlen)


@wp.kernel
def push(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), now: wp.array(dtype=Now), on: wp.array2d(dtype=float), grip: wp.array2d(dtype=float), G: Land, far: wp.array2d(dtype=float), hem: wp.array2d(dtype=float), bx: wp.array(dtype=float), bt: wp.array(dtype=float), line: wp.array2d(dtype=float), rim: wp.array2d(dtype=float)):
    """Gravity, the pull, and the air, which slows whatever moves broadside through it. The pull goes the same way for the whole sheet, along its surface: the threads fan out, and pulling each one its own way would tear the sheet sideways."""
    j, i = wp.tid(); N = now[0]; n0 = x.shape[0]; n1 = x.shape[1]
    ja = wp.max(j - 1, 0); jb = wp.min(j + 1, n0 - 1); ia = wp.max(i - 1, 0); ib = wp.min(i + 1, n1 - 1); a = x[jb, i] - x[ja, i]; b = x[j, ib] - x[j, ia]; th = wp.normalize(a); nn = wp.normalize(wp.cross(b, a)); q = v[j, i]
    way = wp.vec3(.150, .989, 0.); way = wp.normalize(way - nn * wp.dot(way, nn)); acc = wp.vec3(0., 0., -N.g) + way * (wp.max(grip[j, i], N.near) * wp.clamp(N.servo * (N.speed - wp.dot(q, way)), -N.least, N.most))
    air = q - wp.vec3(.15, .989, 0.) * (.35 * N.speed); vn = wp.dot(air, nn); lift = 1. - on[j, i]; acc = acc - nn * (vn * (N.cd0 + N.cd1 * wp.abs(vn)) * lift)
    cl = wp.max(N.cling * far[j, i], N.hug); s = x[j, i]; b_ = swell(s[0], s[1], N, bx, bt); f_ = b_[0] / wp.max(N.wave, 1.); acc[2] = acc[2] + N.wsoft * wp.min(1., 3. * f_) * (b_[1] - q[2]); cl = cl * (1. - wp.min(1., 4. * f_))
    if rim[j, i] > 0.: acc = acc - wp.vec3(.989, -.150, 0.) * (rim[j, i] * (N.side * (s[0] * .989 - s[1] * .150 - line[j, i]) + 2.5 * (q[0] * .989 - q[1] * .150)))
    if N.rough * hem[j, i] > 0.: h = height(G, s[0], s[1]); acc = acc - q * (N.rough * hem[j, i] * wp.clamp(1. - (s[2] - h) / 14., 0., 1.))
    if N.water > 0. and s[2] < 1.6:          # on the lake the wet hem is dragged, the cloth behind it only glides
        lx = (s[0] + 60.) / 430.; ly = (s[1] - 1640.) / 360.
        if lx * lx + ly * ly < 1.12: acc = acc - wp.vec3(q[0], q[1], 0.) * (N.water * (.06 + .94 * hem[j, i]))
    if N.stick > 0. and s[2] < 16.:          # wet silk sticks to the lake: whatever comes near the water is drawn down and stays; here and there the wind gets under it and holds it up
        lx = (s[0] + 60.) / 430.; ly = (s[1] - 1640.) / 360.
        if lx * lx + ly * ly < 1.05: z_ = wp.smoothstep(-.42, .10, soft3(wp.vec3(line[j, i] / 105., float(j) / 60., 5.3))) * (1. - far[j, i]); acc[2] = acc[2] - z_ * (N.stick * wp.clamp(s[2] / 1.5, 0., 1.) + 9. * wp.max(q[2], 0.))
    if cl > 0.:
        e = 7.; h = height(G, s[0], s[1]); g = wp.normalize(wp.vec3(height(G, s[0] - e, s[1]) - height(G, s[0] + e, s[1]), height(G, s[0], s[1] - e) - height(G, s[0], s[1] + e), 2. * e)); up = wp.dot(q, g)
        if up > 0.: acc = acc - g * (up * cl * wp.exp(-wp.max(0., s[2] - h) / 60.))
    if N.sink > 0.: up_ = s[2] - height(G, s[0], s[1]); acc[2] = acc[2] - N.sink * wp.clamp(up_ / 18., 0., 1.) * (1. - far[j, i]) * (1. - wp.min(1., 3. * f_))          # wet and heavy it comes down to the ground sooner than thin silk would
    if N.gust > 0.: s = x[j, i]; acc = acc + nn * (N.gust * lift * (soft3(wp.vec3(s[0] / 46. - 1.3 * N.t, s[1] / 46. - 2.6 * N.t, s[2] / 46. + .8 * N.t)) + .6 * soft3(wp.vec3(s[0] / 19. + 2.1 * N.t, s[1] / 19. - 5. * N.t, s[2] / 19.))))
    q = q * N.keep + acc * N.dt; s_ = wp.length(q)
    if s_ > N.top: q = q * (N.top / s_)
    p[j, i] = x[j, i] + q * (N.dt * w[j, i])


@wp.kernel
def link(p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), L: wp.array2d(dtype=float), dj: int, di: int, mj: int, oj: int, mi: int, oi: int, sj: int, si: int, kp: float, kc: float, give: wp.array2d(dtype=float), slim: wp.array2d(dtype=float), fs: float):
    """One family of threads; visited so that no two threads of a turn share a point."""
    a, b = wp.tid(); j = (a // sj) * mj + a % sj + oj; i = (b // si) * mi + b % si + oi; j2 = j + dj; i2 = i + di
    if j >= p.shape[0] or i >= p.shape[1] or j2 >= p.shape[0] or i2 >= p.shape[1] or i2 < 0: return
    wa = w[j, i]; wb = w[j2, i2]; ws = wa + wb
    if ws == 0.: return
    d = p[j2, i2] - p[j, i]; l = wp.length(d); r = L[j, i]; g = give[j, i]
    if l < 1e-6: return
    k = kp
    if l > r: r = r * (1. + g); k = kp if l > r else 0.
    else: r = r * (1. - .35 * g) * (1. - fs * slim[j, i]); k = kc if l < r else 0.          # slim: cloth drawn together at the point where it hangs; the net is too coarse for its many small folds, so it may become narrower there (creases.py draws them)
    if k == 0.: return
    c = d * (k * (l - r) / l / ws); p[j, i] = p[j, i] + c * wa; p[j2, i2] = p[j2, i2] - c * wb


@wp.kernel
def pick(p: wp.array2d(dtype=wp.vec3), c: wp.array2d(dtype=wp.vec3), o: wp.array2d(dtype=wp.vec3), s: int): j, i = wp.tid(); c[j, i] = p[j * s, i * s]; o[j, i] = c[j, i]


@wp.kernel
def far_link(c: wp.array2d(dtype=wp.vec3), L: wp.array2d(dtype=float), dj: int, di: int, oj: int, oi: int, k: float):
    """Points far apart can never be farther from each other than the cloth between them is long. This is how a pull crosses miles of cloth at once."""
    a, b = wp.tid(); j = a * (1 + dj) + oj * dj; i = b * (1 + di) + oi * di; j2 = j + dj; i2 = i + di
    if j2 >= c.shape[0] or i2 >= c.shape[1]: return
    d = c[j2, i2] - c[j, i]; l = wp.length(d); r = L[j, i]
    if l <= r: return
    e = d * (.5 * k * (l - r) / l); c[j, i] = c[j, i] + e; c[j2, i2] = c[j2, i2] - e


@wp.kernel
def spread(p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), c: wp.array2d(dtype=wp.vec3), o: wp.array2d(dtype=wp.vec3), s: int):
    j, i = wp.tid(); a = float(j) / float(s); b = float(i) / float(s); J = wp.min(int(a), c.shape[0] - 2); I = wp.min(int(b), c.shape[1] - 2); u = a - float(J); v = b - float(I)
    d = ((c[J, I] - o[J, I]) * (1. - v) + (c[J, I + 1] - o[J, I + 1]) * v) * (1. - u) + ((c[J + 1, I] - o[J + 1, I]) * (1. - v) + (c[J + 1, I + 1] - o[J + 1, I + 1]) * v) * u; p[j, i] = p[j, i] + d * w[j, i]


@wp.kernel
def snag(p: wp.array2d(dtype=wp.vec3), uv: wp.array(dtype=wp.vec2), to: wp.array(dtype=wp.vec3), k: wp.array(dtype=float), s: int):
    """A tower holds one spot of the cloth, wherever that spot lies between the points of the net."""
    m = wp.tid()
    if k[m] <= 0.: return
    a = uv[m][0] / float(s); b = uv[m][1] / float(s); J = wp.clamp(int(a), 0, p.shape[0] - 2); I = wp.clamp(int(b), 0, p.shape[1] - 2); u = a - float(J); v = b - float(I)
    w0 = (1. - u) * (1. - v); w1 = (1. - u) * v; w2 = u * (1. - v); w3 = u * v; q = p[J, I] * w0 + p[J, I + 1] * w1 + p[J + 1, I] * w2 + p[J + 1, I + 1] * w3; d = (to[m] - q) * (k[m] / (w0 * w0 + w1 * w1 + w2 * w2 + w3 * w3))
    p[J, I] = p[J, I] + d * w0; p[J, I + 1] = p[J, I + 1] + d * w1; p[J + 1, I] = p[J + 1, I] + d * w2; p[J + 1, I + 1] = p[J + 1, I + 1] + d * w3


@wp.kernel
def reach(D: wp.array3d(dtype=float), m: int, at: wp.vec2, E: wp.array2d(dtype=float), F: wp.array2d(dtype=float), G: wp.array2d(dtype=float)):
    """How long the cloth is between the spot a tower holds and every other point, measured along the cloth itself."""
    j, i = wp.tid(); dj = float(j) - at[0]; di = float(i) - at[1]; n = 160; r = float(0.); J1 = E.shape[0] - 2; I1 = E.shape[1] - 2
    for k in range(n):
        u = (float(k) + .5) / float(n); a = at[0] + dj * u; b = at[1] + di * u; J = wp.clamp(int(a), 0, J1); I = wp.clamp(int(b), 0, I1); r = r + wp.sqrt(wp.max(0., E[J, I] * di * di + 2. * F[J, I] * di * dj + G[J, I] * dj * dj)) / float(n)
    D[m, j, i] = r


@wp.kernel
def tether(p: wp.array2d(dtype=wp.vec3), D: wp.array3d(dtype=float), to: wp.array(dtype=wp.vec3), k: wp.array(dtype=float)):
    """Nothing can be farther from the tip of a tower that holds the cloth than the cloth between them is long. This stops the sheet without any springing back."""
    j, i = wp.tid()
    for m in range(k.shape[0]):
        if k[m] <= 0.: continue
        d = p[j, i] - to[m]; l = wp.length(d); r = D[m, j, i] + .05
        if l > r: p[j, i] = p[j, i] - d * (k[m] * (l - r) / l)


@wp.kernel
def touch(p: wp.array2d(dtype=wp.vec3), x: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), L: Land, gap: wp.array2d(dtype=float), now: wp.array(dtype=Now), on: wp.array2d(dtype=float), G: Land, far: wp.array2d(dtype=float), bx: wp.array(dtype=float), bt: wp.array(dtype=float)):
    j, i = wp.tid()
    if w[j, i] == 0.: return
    q = p[j, i]; f = far[j, i]; h = gap[j, i]; on[j, i] = on[j, i] * .9
    if f < 1.: h = h + height(L, q[0], q[1]) * (1. - f)
    if f > 0.: h = h + height(G, q[0], q[1]) * f
    b_ = swell(q[0], q[1], now[0], bx, bt)
    if q[2] >= h + b_[0]: return
    if b_[0] > .5: q[2] = h + b_[0]; p[j, i] = q; return
    on[j, i] = 1.; e = .8; n = wp.vec3(0., 0., 0.)
    if f < 1.: n = n + wp.normalize(wp.vec3(height(L, q[0] - e, q[1]) - height(L, q[0] + e, q[1]), height(L, q[0], q[1] - e) - height(L, q[0], q[1] + e), 2. * e)) * (1. - f)
    if f > 0.: e = 5.; n = n + wp.normalize(wp.vec3(height(G, q[0] - e, q[1]) - height(G, q[0] + e, q[1]), height(G, q[0], q[1] - e) - height(G, q[0], q[1] + e), 2. * e)) * f
    n = wp.normalize(n); n = wp.normalize(wp.vec3(n[0], n[1], wp.max(n[2], .30))); dep = (h - q[2]) * n[2]; q = q + n * dep
    m = q - x[j, i]; m = m - n * wp.dot(m, n); s = wp.length(m)
    if s > 1e-7: q = q - m * wp.min(1., now[0].mu * dep / s)
    p[j, i] = q


@wp.func
def spike(A: wp.array2d(dtype=wp.vec3), B: wp.array(dtype=wp.vec4), m: int, x: float, y: float, pad: float):
    """How high the surface of a horn is at one place."""
    n = A.shape[1]; z = float(-1e9)
    for q in range(n):
        k = n - 1 - q; a = A[m, k]; e = a[2] + pad - wp.sqrt((x - a[0]) * (x - a[0]) + (y - a[1]) * (y - a[1]))
        if e > 0.:
            z = B[m][0] + B[m][1] * float(k)
            if k < n - 1: b = A[m, k + 1]; e2 = b[2] + pad - wp.sqrt((x - b[0]) * (x - b[0]) + (y - b[1]) * (y - b[1])); z = z + B[m][1] * wp.clamp(e / wp.max(e - e2, 1e-4), 0., 1.)
            else: z = z + wp.min(e, pad)
            break
    return z


@wp.kernel
def thorn(p: wp.array2d(dtype=wp.vec3), x: wp.array2d(dtype=wp.vec3), A: wp.array2d(dtype=wp.vec3), B: wp.array(dtype=wp.vec4), state: wp.array(dtype=int), hole: wp.array(dtype=wp.vec3), size: wp.array(dtype=wp.vec2), pad: float, now: wp.array(dtype=Now), on: wp.array2d(dtype=float)):
    """The horns. 0: the cloth still lies over it like a hood. 1: it has gone through; what is inside the hole stays inside the rock, everything else has to go around it. 2: it has slipped off."""
    j, i = wp.tid(); q = p[j, i]; n = A.shape[1]
    for m in range(A.shape[0]):
        f = A[m, n // 2]
        if wp.abs(q[0] - f[0]) > 26. or wp.abs(q[1] - f[1]) > 26. or q[2] > B[m][2] + pad + 1.: continue
        if state[m] == 1:
            h = (q[2] - B[m][0]) / B[m][1]
            if h < 0. or h > float(n - 1): continue
            k = wp.min(int(h), n - 2); u = h - float(k); a = A[m, k] * (1. - u) + A[m, k + 1] * u; dx = q[0] - a[0]; dy = q[1] - a[1]; d = wp.sqrt(dx * dx + dy * dy); r = a[2] + .30
            if d >= r: continue
            dj = (float(j) - hole[m][0]) * size[m][1]; di = (float(i) - hole[m][1]) * size[m][0]
            if dj * dj + di * di < hole[m][2] * hole[m][2]: continue
            if dj < 0. and wp.abs(di) < 1.6 * hole[m][2]: dx = dx - .150 * .6 * r; dy = dy - .989 * .6 * r; d = wp.sqrt(dx * dx + dy * dy)          # the band of the hem goes around the side towards us
            d = wp.max(d, 1e-3); q = wp.vec3(a[0] + dx / d * r, a[1] + dy / d * r, q[2]); g = q - x[j, i]; q = wp.vec3(q[0], q[1], q[2] - .25 * g[2]); on[j, i] = 1.
        else:
            w = pad if state[m] == 0 else .3; z = spike(A, B, m, q[0], q[1], w)
            if q[2] >= z: continue
            e = .5; nn = wp.vec3(wp.max(spike(A, B, m, q[0] - e, q[1], w), q[2] - 30.) - wp.max(spike(A, B, m, q[0] + e, q[1], w), q[2] - 30.), wp.max(spike(A, B, m, q[0], q[1] - e, w), q[2] - 30.) - wp.max(spike(A, B, m, q[0], q[1] + e, w), q[2] - 30.), 2. * e); nn = wp.normalize(nn); nn = wp.normalize(wp.vec3(nn[0], nn[1], wp.max(nn[2], .30))); dep = wp.min((z - q[2]) * nn[2], 3.); q = q + nn * dep; on[j, i] = 1.
            if state[m] == 0 and q[2] > B[m][2] - 16.: g = q - x[j, i]; c = g[0] * .989 - g[1] * .150; q = q - wp.vec3(.989, -.150, 0.) * (.97 * c)          # its rough top lets the cloth run on, but not slip off sideways
    p[j, i] = q


@wp.kernel
def furrow(p: wp.array2d(dtype=wp.vec3), ic: wp.array2d(dtype=float), tip: wp.array(dtype=wp.vec3), k: wp.array(dtype=float), o: wp.array2d(dtype=wp.vec2)):
    """The tip of a horn has dug into the weave: it runs through the cloth along one line of it, the one that goes the way of the pull. Here: how far every row lies beside the tip on that line, and how far ahead of it."""
    m, j = wp.tid(); o[m, j] = wp.vec2(0., 1e6)
    if k[m] <= 0.: return
    c = ic[m, j]; i = wp.clamp(int(c), 0, p.shape[1] - 2); u = c - float(i); e = p[j, i] * (1. - u) + p[j, i + 1] * u - tip[m]; o[m, j] = wp.vec2(e[0] * .989 - e[1] * .150, e[0] * .150 + e[1] * .989)


@wp.kernel
def stay(p: wp.array2d(dtype=wp.vec3), ic: wp.array2d(dtype=float), k: wp.array(dtype=float), o: wp.array2d(dtype=wp.vec2), lu: wp.array2d(dtype=float)):
    """... and the cloth around the tip is moved back onto it, sideways only, so that it runs on over the rock but cannot slip off to one side."""
    j, i = wp.tid()
    for m in range(k.shape[0]):
        if k[m] <= 0.: continue
        q = o[m, j]; s = wp.abs(q[1])
        if s > 60.: continue
        d = wp.abs(float(i) - ic[m, j]) * lu[j, i]
        if d > 42.: continue
        c = wp.clamp(q[0], -1.5, 1.5) * k[m] * wp.smoothstep(60., 10., s) * wp.smoothstep(42., 5., d); p[j, i] = p[j, i] - wp.vec3(.989, -.150, 0.) * c


@wp.kernel
def done(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), now: wp.array(dtype=Now)): j, i = wp.tid(); v[j, i] = (p[j, i] - x[j, i]) / now[0].dt; x[j, i] = p[j, i]


@wp.kernel
def calm(v: wp.array2d(dtype=wp.vec3), o: wp.array2d(dtype=wp.vec3), k: float):
    """Neighbours pull each other along: takes the tremble out of the net, not the movement."""
    j, i = wp.tid(); a = v[wp.max(j - 1, 0), i] + v[wp.min(j + 1, v.shape[0] - 1), i] + v[j, wp.max(i - 1, 0)] + v[j, wp.min(i + 1, v.shape[1] - 1)]; o[j, i] = v[j, i] * (1. - k) + a * (.25 * k)


class Cloth:
    """X: where it lies now. LU, LV: length of every thread across and along the pull."""
    def __init__(s, X, V, R, SU, SV, GAP, GRIP, FAR, GIVE, HEM_, RIM, L, G, pins=8):
        s.n0, s.n1 = X.shape[:2]; A = lambda a, t=float: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); s.x, s.v = A(X, wp.vec3), A(V, wp.vec3); s.p, s.o = wp.clone(s.x), wp.zeros_like(s.v); s.w = A(np.ones((s.n0, s.n1))); s.gap = A(GAP); s.grip = A(GRIP); s.far = A(FAR); s.give = A(GIVE); s.hem = A(HEM_); s.rim = A(RIM); s.slim = wp.zeros((s.n0, s.n1), dtype=float, device=dev); s.line = A(X[..., 0] * PULL[1] - X[..., 1] * PULL[0]); s.bx = wp.zeros(pins, dtype=float, device=dev); s.bt = wp.zeros(pins, dtype=float, device=dev); s.L = L; s.G = G; s.on = A(np.ones((s.n0, s.n1))); s.fam = {}
        for dj, di, fu, fv in ((0, 1, 1., 0.), (1, 0, 0., 1.), (1, 1, .5, .5), (1, -1, .5, .5), (0, 2, 1., 0.), (2, 0, 0., 1.), (0, 4, 1., 0.), (4, 0, 0., 1.)):
            a = np.zeros((s.n0, s.n1), np.float32); j, i = np.meshgrid(np.arange(s.n0 - dj), np.arange(max(0, -di), s.n1 - max(0, di)), indexing='ij'); q = (j + dj, i + di); a[j, i] = np.maximum(np.linalg.norm(R[j, i] - R[q], axis=-1) * (1 + fu * .5 * (SU[j, i] + SU[q]) + fv * .5 * (SV[j, i] + SV[q])), np.linalg.norm(X[j, i] - X[q], axis=-1)); s.fam[dj, di] = A(a); s.fam[dj, di, 'np'] = a          # never shorter than it lies: the start is a state of rest
        cu = np.pad(np.cumsum((s.fam[0, 1, 'np'] * (1 + GIVE))[:, :-1], axis=1), ((0, 0), (1, 0))); cv = np.pad(np.cumsum((s.fam[1, 0, 'np'] * (1 + GIVE))[:-1], axis=0), ((1, 0), (0, 0))); lu, lv = s.fam[0, 1, 'np'] * (1 + GIVE), s.fam[1, 0, 'np'] * (1 + GIVE); lu[:, -1] = lu[:, -2]; lv[-1] = lv[-2]; a, b = np.gradient(R, axis=1), np.gradient(R, axis=0); cos = (a * b).sum(2) / np.maximum(np.linalg.norm(a, axis=2) * np.linalg.norm(b, axis=2), 1e-6); s.E, s.F, s.Gm = A(lu * lu), A(cos * lu * lv), A(lv * lv); s.D = wp.zeros((pins, s.n0, s.n1), dtype=float, device=dev); s.lv = []; k = 64
        while k >= 2:
            if (s.n0 - 1) // k >= 4: a, b = cu[::k, ::k], cv[::k, ::k]; m = a.shape; s.lv.append((k, wp.zeros(m, dtype=wp.vec3, device=dev), wp.zeros(m, dtype=wp.vec3, device=dev), A(np.diff(a, axis=1, append=0)), A(np.diff(b, axis=0, append=0))))
            k //= 2
        s.uv = wp.zeros(pins, dtype=wp.vec2, device=dev); s.to = wp.zeros(pins, dtype=wp.vec3, device=dev); s.k = wp.zeros(pins, dtype=float, device=dev); s.now = wp.zeros(1, dtype=Now, device=dev); s.graph = None; s.horns = None
        if p_('thorns'): a, b = thorns.table(); s.horns = A(a, wp.vec3), A(b, wp.vec4), wp.zeros(len(a), dtype=int, device=dev), wp.zeros(len(a), dtype=wp.vec3, device=dev), wp.zeros(len(a), dtype=wp.vec2, device=dev); m = len(a); s.ic, s.tipv, s.rk, s.ro = wp.zeros((m, s.n0), dtype=float, device=dev), wp.zeros(m, dtype=wp.vec3, device=dev), wp.zeros(m, dtype=float, device=dev), wp.zeros((m, s.n0), dtype=wp.vec2, device=dev)

    def pins(s, m, on=None): wp.launch(snag, s.k.shape[0], [s.p if on is None else on, s.uv, s.to, s.k, m], device=dev)

    def threads(s, dj, di, kp, kc, on=None):
        p = s.p if on is None else on
        for c in (0, 1):
            if dj == 0: wp.launch(link, (s.n0, s.n1 // 2 + 2), [p, s.w, s.fam[dj, di], 0, di, 1, 0, 2 * di, c * di, 1, di, kp, kc, s.give, s.slim, 1.], device=dev)
            elif di == 0: wp.launch(link, (s.n0 // 2 + 2, s.n1), [p, s.w, s.fam[dj, di], dj, 0, 2 * dj, c * dj, 1, 0, dj, 1, kp, kc, s.give, s.slim, 0.], device=dev)
            else: wp.launch(link, (s.n0 // 2 + 1, s.n1), [p, s.w, s.fam[dj, di], dj, di, 2, c, 1, 0, 1, 1, kp, kc, s.give, s.slim, .6], device=dev)

    def long(s, on):
        """No two points may be farther apart than the cloth between them is long: from miles down to a few metres."""
        s.held(on)
        for m, c, o, lu, lv in s.lv:
            wp.launch(pick, c.shape, [on, c, o, m], device=dev)
            for r in range({64: 24, 32: 10, 16: 6, 8: 4}.get(m, 3)):
                for q in (0, 1): wp.launch(far_link, (c.shape[0], c.shape[1] // 2 + 1), [c, lu, 0, 1, 0, q, 1.], device=dev)
                for q in (0, 1): wp.launch(far_link, (c.shape[0] // 2 + 1, c.shape[1]), [c, lv, 1, 0, q, 0, 1.], device=dev)
            wp.launch(spread, (s.n0, s.n1), [on, s.w, c, o, m], device=dev)
        s.held(on)

    def held(s, on): wp.launch(tether, (s.n0, s.n1), [on, s.D, s.to, s.k], device=dev)

    def measure(s, m, at): wp.launch(reach, (s.n0, s.n1), [s.D, m, wp.vec2(*at), s.E, s.F, s.Gm], device=dev)

    def step(s):
        if p_('still'): s.long(s.x); s.threads(0, 1, 1., 0., s.x); s.threads(1, 0, 1., 0., s.x); s.pins(1, s.x)          # what was left too long by the last step is put right here, where it cannot become speed
        wp.launch(push, (s.n0, s.n1), [s.x, s.v, s.p, s.w, s.now, s.on, s.grip, s.G, s.far, s.hem, s.bx, s.bt, s.line, s.rim], device=dev); s.long(s.p)
        for k in range(p_('its')):
            st, b = p_('stiff'), p_('bend'); s.threads(0, 1, st, p_('kc')); s.threads(1, 0, st, p_('kc')); s.threads(1, 1, .45, .2); s.threads(1, -1, .45, .2)
            if b: s.threads(0, 2, b, b); s.threads(2, 0, b, b); s.threads(0, 4, b * .5, b * .5); s.threads(4, 0, b * .5, b * .5)
            s.pins(1); wp.launch(touch, (s.n0, s.n1), [s.p, s.x, s.w, s.L, s.gap, s.now, s.on, s.G, s.far, s.bx, s.bt], device=dev)
            if s.horns: wp.launch(thorn, (s.n0, s.n1), [s.p, s.x, *s.horns, p_('pad'), s.now, s.on], device=dev); wp.launch(furrow, s.ic.shape, [s.p, s.ic, s.tipv, s.rk, s.ro], device=dev); wp.launch(stay, (s.n0, s.n1), [s.p, s.ic, s.rk, s.ro, s.fam[0, 1]], device=dev); s.pins(1)
        wp.launch(done, (s.n0, s.n1), [s.x, s.v, s.p, s.now], device=dev)
        if p_('smooth'): wp.launch(calm, (s.n0, s.n1), [s.v, s.o, p_('smooth')], device=dev); wp.copy(s.v, s.o)

    def run(s, **now):
        q = Now(); q.top = 420.; [setattr(q, k, float(v)) for k, v in now.items()]; s.now.assign([q])
        if s.graph is None:
            with wp.ScopedCapture(device=dev) as c: s.step()
            s.graph = c.graph
        wp.capture_launch(s.graph)


def glide():
    """The surface the far cloth slides on: it runs over treetops, roofs and rocks, because at this speed cloth only touches what stands highest."""
    import cv2
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2); G = land(pre='canopy_', skip=(*FINE, 'near', 'mid')); up = lambda n: np.load(f'{DATA}/canopy_{n}.npy').astype(np.float32); z = up('near'); x0, y0, d, nx, ny = grid('near')
    for n in FINE:
        a0, b0, e, mx, my = grid(n); q = up(n); m = int(d / e); q = cv2.dilate(q, np.ones((m + 1, m + 1), np.uint8)); i, j = np.meshgrid(np.arange(int(np.ceil((a0 - x0) / d)), int((a0 + mx * e - x0) / d) - 1), np.arange(int(np.ceil((b0 - y0) / d)), int((b0 + my * e - y0) / d) - 1)); a, b = ((x0 + (i + .5) * d - a0) / e - .5).astype(int), ((y0 + (j + .5) * d - b0) / e - .5).astype(int); z[j, i] = np.maximum(z[j, i], q[np.clip(b, 0, my - 1), np.clip(a, 0, mx - 1)])
    r = max(1, int(round(p_('over') / d))); s = cv2.GaussianBlur(cv2.dilate(z, disc(r)), (0, 0), max(1., .8 * r)); w = cv2.GaussianBlur(cv2.dilate(z, disc(8)), (0, 0), 3.); x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); k = 1 - ramp(np.hypot(x - VILLAGE[0], y - VILLAGE[1]), 90, 260); s = s * (1 - k) + np.maximum(w, s) * k
    for _ in range(3): s = s + 1.25 * cv2.GaussianBlur(cv2.dilate(np.maximum(z + .3 - s, 0), disc(2)), (0, 0), 1.2)          # single sharp rocks that still stick out
    G.b = level('near', dev, s.astype(np.float32)); m = up('mid'); G.c = level('mid', dev, cv2.GaussianBlur(cv2.dilate(m, disc(2)), (0, 0), 1.6)); print(f'surface to slide on: {(s-z).mean():.1f} m above the treetops, {100*(s<z).mean():.2f} % below them (at most {(z-s).max():.1f} m)', flush=True); return G


def where(m, h, t, free):
    """The middle of the hole while the horn is in it: down from the tip to where the hem hangs, and at the end up again, in three pulls, each longer than the one before."""
    H, hang = thorns.horn(m)[1], thorns.horn(m)[4]; s = (t - free + p_('climb')) / p_('climb'); up = .16 * float(ramp(s, .0, .22)) + .24 * float(ramp(s, .34, .58)) + .60 * float(ramp(s, .70, 1.)); goal = thorns.axis(m, hang + (H + .4 - hang) * up); return h['from'] + (goal - h['from']) * float(ramp(t, h['at'] - .02, h['at'] + max(p_('sink'), h['ease'])))


# ---------- how it lies at the start ----------
def net(n):
    """Plan of the sheet, as in silk.py, or longer: then the far end stays hidden behind the mountains while the hem still lies on this side of the ridge."""
    m = p_('longer')
    if not m: return sheet(n)
    from silk import outline, walk
    B, R, L_, T = outline(); g = 9. * (1 + m / 5300)**1.15; R = np.vstack([R, [(1160 + .15 * m, 5900 + .99 * m)]]); L_ = np.vstack([L_, [(-4150 - .55 * m, 5900 + .99 * m)]]); T = np.array([L_[-1], R[-1]]); u = np.linspace(0, 1, n); more = p_('wider')
    if more:          # farther to the left with a coarser net, so that its left end never comes into the picture
        a = np.linalg.norm(np.diff(B, axis=0), axis=1).sum(); B = np.vstack([B[0] + np.array([-1., -.64]) * more * np.linspace(1, 0, 60)[:-1, None], B]); L_ = L_ + np.array([-more, -.64 * more]) * (1 - np.linspace(0, 1, len(L_)))[:, None] + np.array([-more, 0.]) * np.linspace(0, 1, len(L_))[:, None]; T = np.array([L_[-1], R[-1]]); b_ = 1.187 * more; w_ = np.interp(u, [0, .10, .17, 1.], [5., 5., 1., 1.]); c_ = np.r_[0, np.cumsum(.5 * (w_[1:] + w_[:-1]))]; u = c_ / c_[-1]          # five times as wide between its threads there
    v = (np.exp(np.linspace(0, 1, n) * np.log(g)) - 1) / (g - 1); b, t, l, r = walk(B, u), walk(T, u), walk(L_, v), walk(R, v); U = u[None, :, None]; w = v[:, None, None]**.85
    return (1 - w) * b[None] + w * t[None] + (1 - U) * (l[:, None] - (1 - w) * b[0] - w * t[0]) + U * (r[:, None] - (1 - w) * b[-1] - w * t[-1])


def laid(n, back_by, L):
    """Laying takes a quarter of a minute, so what has been laid once is kept."""
    import hashlib
    key = hashlib.md5(repr([n, back_by, p_('lead'), p_('leadsoft'), SPARE, p_('longer'), *([p_('wider')] if p_('wider') else []), p_('thorns') and (p_('pad'), sorted(thorns.HORNS.items()), thorns.SHAPE.tolist())]).encode()).hexdigest()[:10]; f = f'{DATA}/pull/lay_{key}.npz'
    if not os.path.exists(f):
        if p_('thorns'): L.a = level('hero', dev, thorns.raise_(np.load(f'{DATA}/canopy_hero.npy').astype(np.float32), p_('pad')), dilate=1)
        q = lay(n, back_by, L); np.savez(f, *q)
    q = np.load(f); return [q[k] for k in q.files]


def lay(n_end, back_by, L):
    """The sheet of the still, moved back against the pull, laid down gently. Returns everything the moving cloth needs."""
    X = None; lead = pairs(p_('lead')); tx = np.array(sorted(lead)); ly = np.array([lead[k] for k in tx])
    n = 257
    while True:
        P = net(n); al_x = P[0, :, 0]; ahead = np.interp(al_x, tx, ly); ahead = gaussian_filter(ahead, n / p_('leadsoft'), mode='nearest'); B0 = np.linalg.norm(P - P[:1], axis=2); P = P + PULL * ((ahead[None] * (1 - ramp(B0, 200, 1400)))[..., None] - back_by)
        back = np.linalg.norm(P - P[:1], axis=2); side = np.linalg.norm(P - P[:, -1:], axis=2); cell = np.linalg.norm(np.diff(P, axis=1, append=P[:, -2:-1]), axis=2); H = heights(L, P[..., 0], P[..., 1]); near = 1 - ramp(back, 60, 900)
        k = max(3, n // 16) | 1; bare = maximum_filter(minimum_filter(H, k, mode='nearest'), k, mode='nearest'); low = 1 - ramp(back, 500, 900); Hs = gaussian_filter(H * (1 - low) + bare * low, n / 60, mode='nearest')          # cut for the land without its towers
        air = folds(P, back, cell) * ramp(back, 90, 520); R = np.dstack([P, Hs + air]); part = {257: .2, 513: .55}.get(n, 1.)
        SU = SPARE[0] * (1 - ramp(back, 30, 150)) + part * SPARE[1] * (1 - ramp(back, 60, 700)) + part * SPARE[2] * (1 - ramp(back, 900, 3000)) + .006; al = np.cumsum(np.r_[0, np.linalg.norm(np.diff(P[0], axis=0), axis=1)])[None] * np.ones((n, 1)); SU = SU * np.clip(1 + 1.1 * gnoise((al / 8.5).astype(np.float32), (back / 170).astype(np.float32), 61) + .8 * gnoise((al / 27).astype(np.float32), (back / 420).astype(np.float32), 62), .1, 3); SV = .004 + .012 * ramp(back, 100, 500)
        GAP = np.clip(.22 * cell, .35, 1.3) + air; G = np.full((n, n), 9.8); W = np.ones((n, n)); W[-1] = 0; W[:, 0] = 0; ROOF = 6 + 400 * np.maximum(1 - ramp(back, 400, 900), 0) + 30.
        if X is None: env = np.maximum(gaussian_filter(H, 5, mode='nearest') + 14, H + 2); X = np.dstack([P, env * near + (H + 3 + air) * (1 - near)])
        else: X = np.dstack([zoom(X[..., k_], n / X.shape[0], order=3, mode='nearest', grid_mode=False) for k_ in range(3)])
        X[-1] = np.c_[P[-1], H[-1] + GAP[-1]]; X[:, 0] = np.c_[P[:, 0], H[:, 0] + GAP[:, 0]]; steps, dt = {257: (1200, .05), 513: (600, .03), 1025: (400, .02), 2049: (300, .013)}[n]
        X, sp = solve(X, W, R, SU, SV, G, GAP, ROOF, L, steps, dt, its=3 if n < 1024 else 2, bend=.10); print(f'laid down {n} x {n}, still moving {sp:.2f} m/s', flush=True)
        if n >= n_end: return X, R, SU, SV, GAP, back, side, al, cell
        n = 2 * n - 1


def main():
    t0 = time.time(); n = p_('n'); out = f"{DATA}/pull/{p_('tag')}"; os.makedirs(out, exist_ok=True); [os.remove(f'{out}/{f}') for f in os.listdir(out)]
    L = land(dilate=dict(hero=2, near=1, mid=1), pre='canopy_'); v0, v1 = p_('v0'), p_('v1'); X, R, SU, SV, GAP, back, side, al, cell = laid(n, p_('start') + v0 * p_('pre'), land(dilate=dict(hero=2, near=1, mid=1), pre='canopy_')); nn = np.cross(np.gradient(X, axis=1), np.gradient(X, axis=0)); nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-6); way = np.array([*PULL, 0.]); th = way - nn * (nn @ way)[..., None]; th /= np.maximum(np.linalg.norm(th, axis=2, keepdims=True), 1e-6)
    G = glide(); C = Cloth(X, th * 0, R, SU, SV, GAP, ramp(back, p_('grip0'), p_('grip1')), ramp(back, p_('cl0'), p_('cl1')), p_('give') * ramp(back, p_('grip0'), p_('grip1')), 1 - ramp(back, .5 * p_('edge'), p_('edge')), 1 - ramp(np.minimum(side, np.linalg.norm(R[..., :2] - R[:, :1, :2], axis=2)), 20, 140), L, G, len(thorns.HORNS) if p_('thorns') else 7); tip = tips(L); hold = []; spear = p_('thorns')
    for m, name in enumerate(thorns.HORNS if spear else ()): q = thorns.tip(m); hold.append(dict(x=q[0], y=q[1], z=q[2] + .5, name=name, keep=thorns.horn(m)[5], at=None, off=None))
    for q in () if spear else tip:
        for t in TEETH:
            if t[:2] in CATCH and np.hypot(q[0] - t[0], q[1] - t[1]) < 26: hold.append(dict(x=q[0], y=q[1], z=q[2] + 1., name=t[0], keep=float(np.clip(.44 * t[2], 15, 44)) * p_('hold'), at=None, off=None))
    freed, gives = pairs(p_('free')), [tuple(float(v) for v in g.split(':')) for g in p_('gives').split(',') if g]; print(f'ready {time.time()-t0:.1f} s, held by', [(h['name'], round(h['keep'])) for h in hold], flush=True)
    F0, F1 = -int(round(p_('pre') * FPS)), int(round(p_('dur') * FPS)); dt = 1. / FPS / p_('sub'); K = len(hold); uv, to, k = np.zeros((K, 2), np.float32), np.zeros((K, 3), np.float32), np.zeros(K, np.float32); state, hole, size = np.zeros(K, np.int32), np.zeros((K, 3), np.float32), np.ones((K, 2), np.float32); loose = None; cols = np.arange(n); acr = np.array([PULL[1], -PULL[0]])
    row = {h['name']: np.abs(back - h['keep']).argmin(0) for h in hold}; look_at = [int(np.abs(back[:, n // 2] - b).argmin()) for b in (150, 400, 800, 1500, 3000)]
    hs = sorted(hold, key=lambda h: h['x'] * PULL[1] - h['y'] * PULL[0]); hc = np.array([h['x'] * PULL[1] - h['y'] * PULL[0] for h in hs]); ha = np.array([h['x'] * PULL[0] + h['y'] * PULL[1] for h in hs]); rb, ra = np.polyfit(hc, ha, 1); C.bx.assign(hc.astype(np.float32)); C.bt.assign(np.array([freed.get(h['name'], 99.) for h in hs], np.float32))
    more = dict(rough=0., side=p_('side'), wave=0., wlen=p_('wlen'), wgo=p_('wgo'), wstart=p_('wstart'), wsoft=p_('wsoft'), crest=p_('crest'), ra=ra, rb=rb)
    calm_ = dict(more, servo=0., speed=0., most=0., least=0., near=0., g=9.8, cd0=2., cd1=0., keep=.97, cling=p_('cling'), hug=0., dt=dt, mu=.05, gust=0., t=0.)
    for f in range(int(p_('rest') * FPS * p_('sub'))): C.run(**calm_)
    X1 = C.x.numpy(); nn = np.cross(np.gradient(X1, axis=1), np.gradient(X1, axis=0)); nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-6); th = way - nn * (nn @ way)[..., None]; th /= np.maximum(np.linalg.norm(th, axis=2, keepdims=True), 1e-6); C.v.assign((th * v0).astype(np.float32)); C.line.assign((X1[..., 0] * PULL[1] - X1[..., 1] * PULL[0]).astype(np.float32)); print(f'settled: moved {np.linalg.norm(X1-X, axis=2).mean():.1f} m on average, {time.time()-t0:.0f} s', flush=True)
    first = 99.
    for f in range(F0, F1 + 1):
        t = f / FPS; Xf = C.x.numpy()
        if f >= 0 and f % p_('each') == 0: np.save(f'{out}/x_{f:04d}.npy', Xf)
        elif f % 15 == 0: np.save(f'{out}/n_{-f:04d}.npy', Xf)          # before the first picture, only to look at
        for m, h in enumerate(hold):
            if h['at'] is None:          # the spot of cloth that will hang on this tower: the thread that runs over its tip, `keep` metres in from the hem. The tower gets hold of it as it comes past.
                q = Xf[row[h['name']], cols]; e = q[:, :2] - np.array([h['x'], h['y']]); s_, c_ = e @ PULL, e @ acr; i = int(np.abs(c_).argmin()); i = min(max(i, 1), n - 2); i2 = i + 1 if (c_[i] < 0) == (c_[i + 1] > 0) else i - 1; u = abs(c_[i]) / max(1e-6, abs(c_[i]) + abs(c_[i2])); ahead = s_[i] * (1 - u) + s_[i2] * u
                above = float((q[i] * (1 - u) + q[i2] * u)[2] - h['z'])
                if f % 15 == 0 and t > .7 and t < 2.6: print(f"~ {t:5.2f} s {h['name']} waits: its cloth is {-ahead:.0f} m short, {above:.0f} m above the tip, {c_[i]:.0f} m to the side", flush=True)
                if ahead >= -v0 / FPS * .5 and abs(c_[i]) < 12 and (above >= p_('high') or ahead > 32): h['at'] = h['off'] = 98.; print(f"{t:5.2f} s misses {h['name']}, {above:.0f} m above its tip, {ahead:.0f} m past it", flush=True); continue
                late = len([q_ for q_ in hold if q_['at'] is not None]) > 2 and t > max(first + .12, max([q_['at'] for q_ in hold if q_['at'] is not None and q_['at'] < 90] or [0]) + .07) and -30 < ahead < 0 and abs(above) < 30 and abs(c_[i]) < 12          # it is nearly there while its neighbours already hold: the swing carries it over
                if ahead >= -v0 / FPS * .5 and abs(c_[i]) < 12 or late: j = int(row[h['name']][i]); h['at'] = t; uv[m] = j, i * (1 - u) + i2 * u; h['from'] = q[i] * (1 - u) + q[i2] * u; to[m] = h['from']; h['ease'] = max(p_('ease'), above / 70., abs(ahead) / 75., -above / 90.); h['back'] = float(back[j, i]); C.measure(m, uv[m]); size[m] = C.fam[0, 1, 'np'][j, i], C.fam[1, 0, 'np'][j, i]; hole[m] = uv[m, 0], uv[m, 1], (thorns.thick(m, thorns.horn(m)[4]) + .2 if spear else 0.); d_ = np.linalg.norm(Xf - h['from'], axis=2) - C.D.numpy()[m]; print(f'      farther than the cloth is long: {100*(d_>.05).mean():.1f} % of all points, at most {d_.max():.1f} m', flush=True); print(f"{t:5.2f} s caught by {h['name']}, {back[j, i]:.0f} m from the hem, {h['from'][2]-h['z']:.0f} m above its tip, {ahead:.1f} m past it", flush=True)
            if h['at'] is not None and h['off'] is None:
                a = min(1., (t - h['at']) / .10 + .15); k[m] = a; to[m] = h['from'] + (np.array([h['x'], h['y'], h['z']]) - h['from']) * float(ramp(t, h['at'] - .02, h['at'] + h['ease'])) if not spear else where(m, h, t, freed.get(h['name'], 99))
                if spear: state[m] = 1
                for name, when, metres in gives:
                    if name == h['name'] and when <= t < when + .12: uv[m, 0] = max(1., uv[m, 0] - metres / 7.2 / max(.3, float(np.linalg.norm(Xf[int(uv[m, 0]) + 1, int(uv[m, 1])] - Xf[int(uv[m, 0]), int(uv[m, 1])]))))
                if t >= freed.get(h['name'], 99) and t > h['at'] + .5: h['off'] = t; k[m] = 0; state[m] = 2; print(f"{t:5.2f} s slips off {h['name']}", flush=True)
        caught = [h for h in hold if h['at'] is not None and h['off'] is None]; gone = [h for h in hold if h['off'] is not None and h['off'] < 90]; C.uv.assign(uv); C.to.assign(to); C.k.assign(k)
        if spear: C.horns[2].assign(state); C.horns[3].assign(hole); C.horns[4].assign(size)
        if gone and loose is None: loose = t
        held = sorted(h['at'] for h in hold if h['at'] is not None and h['at'] < 90); first = held[len(held) // 2] if len(held) > 2 else 99.; hard = p_('f0')
        near0 = 1 - float(ramp(t, first, first + .35)) if held else 1.; more.update(rough=p_('rough') if held and loose is None else 0., wave=p_('wave'))
        near = 1 - float(ramp(t, held[0], held[0] + .30)) if held else 1.          # until it is caught the whole sheet slides as one; then only the far end is pulled
        if t < first: speed = v0
        else: speed = p_('creep') + (v0 - p_('creep')) * float(np.exp(-(t - first) / p_('brake'))); hard = p_('f1')
        if loose is not None and spear:          # one horn after the other lets go, the last one holds alone for a while
            b = float(ramp(t, loose, loose + .6)); last = max(h['off'] or 99. for h in hold) if not caught else 99.; b2 = float(ramp(t, last, last + p_('go'))); speed += (p_('vm') - speed) * b; speed += (v1 - speed) * b2; hard += (.35 * p_('f2') - hard) * b; hard += (p_('f2') - hard) * b2; near = p_('near2') * b2
        elif loose is not None: b = float(ramp(t, loose, loose + p_('go'))); speed += (v1 - speed) * b; hard += (p_('f2') - hard) * b; near = p_('near2') * b
        for s in range(p_('sub')): C.run(servo=p_('servo'), speed=speed, most=hard, least=p_('brk'), near=near, g=9.8, cd0=p_('cd0'), cd1=p_('cd1'), keep=p_('keep'), cling=p_('cling'), hug=p_('hug') * near0, dt=dt, mu=p_('mu'), gust=0., t=t + s * dt, **more)
        if f % 15 == 0:
            v = C.v.numpy(); hem = v[0, n // 16:-n // 16, 1]; q = Xf[0, n // 16:-n // 16]; mid = v[look_at, n // 2, 1]; lift = Xf[look_at[1], n // 8:-n // 8]; lift = lift[:, 2] - heights(L, lift[:, 0], lift[:, 1]); d1 = np.linalg.norm(np.diff(Xf[::8, n // 2], axis=0), axis=1); r1 = np.add.reduceat(np.asarray(C.fam[1, 0, 'np'])[:-1, n // 2], np.arange(0, n - 1, 8)); tight = (d1 / r1).max()
            print(f'{t:5.2f} s pull {speed:4.0f} hem fwd {np.percentile(hem, 5):5.0f} {np.median(hem):5.0f} {np.percentile(hem, 95):5.0f}, up {np.percentile(v[0, :, 2], 5):5.0f} {np.percentile(v[0, :, 2], 95):5.0f} | cloth 150/400/800/1500/3000 m in: {" ".join(f"{a:5.0f}" for a in mid)} | 400 m in it stands {np.median(lift):4.0f} (most {lift.max():4.0f}) m off the ground | longest stretch {tight:.3f} | {len(caught)} hold, {time.time()-t0:.0f} s', flush=True)
        if not np.isfinite(Xf).all(): print('the cloth has burst'); break
    np.savez(f'{out}/meta.npz', back=back.astype(np.float32), side=side.astype(np.float32), along=al.astype(np.float32), cell=cell.astype(np.float32), par=json.dumps(kv), hold=json.dumps([{k_: (v_ if v_ is None else np.asarray(v_, float).tolist()) for k_, v_ in h.items()} for h in hold])); print(f'done {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': main()
