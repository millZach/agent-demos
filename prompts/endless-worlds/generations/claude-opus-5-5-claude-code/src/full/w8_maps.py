"""World 8 helper: bakes the pictures the galaxy is painted with (numpy + scipy, no Blender). Everything is seeded.
Usage: python3 full/w8_maps.py [out_dir] [name,name,...] [--half]     default out_dir: <project>/assets/w8
The galaxy maps are log-polar: x = angle (0..2 pi), y = ln r from ln(R0) to ln(R1). A log spiral is a straight line there, and every zoom level gets the same number of pixels."""
import os, sys, math
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from w8_kit import TAU, R0, R1, WIND
HALF = '--half' in sys.argv

def ss(a, b, x): y = np.clip((x - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype('f4')
def enc(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def field(h, w, seed, beta=2.0, lo=2.0, hi=None, aniso=1.0, ang=0.0, sx=1.0):
    """Periodic random field with a power-law spectrum, mean 0 and deviation 1. lo, hi: cycles across the picture's width. aniso stretches it along ang."""
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((h, w)).astype('f4'))
    ky = np.fft.fftfreq(h)[:, None] * w; kx = np.fft.rfftfreq(w)[None] * w * sx; c, s = math.cos(ang), math.sin(ang); a = (kx * c + ky * s) * aniso; b = -kx * s + ky * c; k = np.sqrt(a * a + b * b)
    amp = np.where(k < 1e-9, 0, (k + lo) ** (-beta / 2 - .5))
    if hi: amp = amp * np.exp(-(k / hi) ** 2)
    g = np.fft.irfft2(f * amp, s=(h, w)).astype('f4'); return g / g.std()
def samp(a, y, x, order=1):
    """Read picture a at pixel positions, wrapping sideways and clamping top and bottom."""
    h, w = a.shape[:2]; y = np.clip(y, 0, h - 1.001); x = np.mod(x, w)
    return nd.map_coordinates(a, [y, x], order=order, mode='grid-wrap' if order == 1 else 'nearest')
def ramp(x, stops):
    p = np.array([s[0] for s in stops]); c = np.array([lin(s[1]) for s in stops]); return np.stack([np.interp(x, p, c[:, i]) for i in range(3)], -1).astype('f4')
def save(path, a, gray16=False):
    if gray16: Image.fromarray((np.clip(a, 0, 1) * 65535).astype('u2')).save(path)
    else: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(path)
    print('  map', os.path.basename(path), a.shape, flush=True)

def curl(h, w, seed, parts, sx=1.0):
    """Swirling flow without sources (vx, vy in pixels, deviation 1 for each part before its weight). parts: (beta, lo, hi, weight)"""
    vx = vy = 0
    for i, (b, lo, hi, wt) in enumerate(parts):
        p = field(h, w, seed + i, b, lo, hi, sx=sx); gy, gx = np.gradient(p); s = np.sqrt((gx ** 2 + gy ** 2).mean()); vx = vx + gy / s * wt; vy = vy - gx / s * wt
    return vx.astype('f4'), vy.astype('f4')
def trace(vx, vy, steps, dt, pinch=None):
    """Where each pixel's gas came from after drifting through the flow."""
    h, w = vx.shape; y, x = np.mgrid[0:h, 0:w].astype('f4')
    for _ in range(steps):
        u, v = samp(vx, y, x), samp(vy, y, x); x2, y2 = x - .5 * dt * u, y - .5 * dt * v; u, v = samp(vx, y2, x2), samp(vy, y2, x2); x, y = x - dt * u, y - dt * v
    return y, x

# ---------------------------------------------------------------- the galaxy
def galaxy(out):
    w = 2048 if '--quick' in sys.argv else 3072 if HALF else 6144; h = int(round(w * math.log(R1 / R0) / TAU)); px = w / TAU; s = w / 6144
    y, x = np.mgrid[0:h, 0:w].astype('f4'); th = x / px; lr = math.log(R0) + y / px; r = np.exp(lr); arm = math.atan2(1, WIND)
    warp = field(h, w, 11, 2.6, 3, 60); warp2 = field(h, w, 12, 2.2, 14, 400); big = field(h, w, 13, 2.4, 2, 14, 2.0, arm)
    psi = th - WIND * lr + .24 * warp + .07 * warp2; far = ss(2.5, 9, r); core = 1 - ss(1.0, 7.5, r)
    q = np.mod(psi + math.pi / 2, math.pi) - math.pi / 2              # -pi/2..pi/2 across one arm; positive = the inner, dusty side
    q2 = np.mod(psi + .22 * big + 1.15 + math.pi / 2, math.pi) - math.pi / 2; on2 = ss(-.2, .9, big) * far      # a broken second pair of arms between the main ones
    # stars: a smooth old disc, blue-white clouds on the arms, clusters and a grain of single stars
    vx, vy = curl(h, w, 20, [(3.0, 8, 160, 1.0), (2.6, 30, 700, .8)]); by, bx = trace(vx, vy, 16, 3.4 * s)
    cloud = samp(field(h, w, 31, 1.9, 10, None, 2.0, arm), by, bx); fine = samp(field(h, w, 32, 1.2, 60, None, 1.5, arm), by, bx)
    ridge = np.exp(-((q + .08) / .25) ** 2); broad = np.exp(-((q + .14) / .52) ** 2); arm2 = np.exp(-((q2 + .06) / .24) ** 2) * on2
    body = ridge + .60 * arm2 + .16 * broad; young = body * np.exp(.85 * cloud + .42 * fine - .45) * (.25 + .75 * ss(-1.0, 1.0, cloud + .5 * fine + .8 * ridge))
    old = (.10 + .62 * broad ** 1.3 + .26 * arm2 + .05 * warp + .035 * fine) * (1 + .22 * big) + .62 * core ** 1.5
    rng = np.random.default_rng(5); pts = np.zeros((h, w), 'f4'); pink = np.zeros((h, w), 'f4'); grain = np.zeros((h, w), 'f4')
    prob = (body ** 1.4 * np.exp(1.1 * cloud) * (.2 + far)).ravel(); cdf = np.cumsum(prob, dtype='f8'); cdf /= cdf[-1]
    def drop(n, sig, pw, dst, cdf):       # n soft dots, brightness by a power law
        k = np.searchsorted(cdf, rng.random(n)); t = np.zeros(h * w, 'f4'); np.add.at(t, k, (rng.pareto(pw, n) + .25).clip(0, 30).astype('f4')); t = t.reshape(h, w)
        dst += nd.gaussian_filter(t, sig * s, mode=('nearest', 'wrap')) * (TAU * (sig * s) ** 2)
    drop(60000, 1.3, 1.6, pts, cdf); drop(16000, 2.6, 1.7, pts, cdf); drop(2600, 6.0, 1.8, pts, cdf)
    pr2 = ((np.exp(-((q - .05) / .12) ** 2) + .5 * np.exp(-((q2 - .05) / .12) ** 2) * on2) * np.exp(1.2 * cloud) * (.06 + far)).ravel(); cd2 = np.cumsum(pr2, dtype='f8'); cd2 /= cd2[-1]
    drop(3600, 3.2, 2.0, pink, cd2); drop(1500, 8.0, 2.0, pink, cd2); drop(260, 20.0, 2.4, pink, cd2); pink *= np.exp(.8 * fine - .2)
    del prob, cdf, pr2, cd2, warp2, vx, vy
    flat = np.cumsum(.22 + broad.ravel(), dtype='f8'); flat /= flat[-1]; drop(420000, .62, 1.9, grain, flat)
    warm, blue, rose = ramp(core, [(0, 'f6ead8'), (.4, 'ffe0b4'), (1, 'ffcd92')]), lin('a9c3f2'), lin('cf7f78')
    L = old[..., None] * warm * (.70 + .50 * core)[..., None] + (young * (1.25 - 1.10 * core))[..., None] * ramp(np.clip(.5 + .28 * cloud, 0, 1), [(0, 'd9d3d6'), (.45, 'bccdf0'), (1, 'c9dbff')])
    L += (pts * (.50 - .34 * core))[..., None] * blue + (pink * (.40 - .36 * core))[..., None] * rose + (grain * .28)[..., None] * lin('f4ead9')
    del flat, pts, pink, grain, young, old, body, ridge, cloud, fine, arm2, warp, psi, lr, th
    # dust: a lane on the inner edge of each arm that frays into feathers, and thin threads everywhere else
    vx, vy = curl(h, w, 40, [(3.2, 6, 90, 1.0), (2.8, 24, 420, .9), (2.2, 120, 1500, .5)]); by, bx = trace(vx, vy, 24, 3.2 * s)
    a = samp(field(h, w, 41, 1.7, 8, None, 3.2, arm + .12), by, bx); b = samp(field(h, w, 42, 1.8, 14, None, 3.0, arm - .80), by, bx); cc = samp(field(h, w, 43, 1.25, 50, None, 2.0, arm), by, bx); d = samp(field(h, w, 44, 1.8, 20, None, 2.6, arm + .5), by, bx)
    rid = lambda f, k: np.exp(-np.abs(f) * k); gap = ss(-1.1, .6, big + .5 * a)
    lane = np.exp(-((q - .24 - .07 * a) / (.10 + .05 * gap)) ** 2) * (.35 + .65 * gap) + .55 * np.exp(-((q2 - .22 - .07 * b) / .10) ** 2) * on2
    feather = np.exp(-((q + .05) / .46) ** 2); wide = np.exp(-((q - .36) / .34) ** 2)
    tau = lane * (.75 + 1.7 * rid(a, 1.7) + .7 * cc.clip(-1, 2)) + feather * rid(b, 3.2) * 1.7 * ss(-.6, 1.0, a + .4 * cc) + wide * (.30 + 1.0 * rid(d, 2.2)) * ss(-.9, 1.1, cc + .6 * a) + (.30 + .35 * broad) * (rid(a + .5 * b, 4.0) + rid(d - .4 * a, 4.5)) * ss(-.3, 1.2, cc + .5 * a) + .10 * np.exp(.8 * cc)
    tau = np.clip(nd.gaussian_filter(np.clip(tau * (1 + .3 * cc), 0, None), .6 * s, mode=('nearest', 'wrap')), 0, 4) * (.40 + .60 * ss(.9, 3.6, r))
    L = np.clip(L, 0, None); hi = 3.0; save(f'{out}/galaxy_stars.png', enc(L / hi)[::-1]); save(f'{out}/galaxy_dust.png', (tau / 4)[::-1])
    print('   stars mean %.2f p99 %.2f max %.2f   dust mean %.2f p90 %.2f' % (L.mean(), np.percentile(L[::7, ::7], 99), L.max(), tau.mean(), np.percentile(tau[::7, ::7], 90)))

if __name__ == '__main__':
    import w8_maps2 as M2
    here = os.path.dirname(os.path.abspath(__file__)); av = [a for a in sys.argv[1:] if not a.startswith('--')]; out = av[0] if av else os.path.join(here, '..', 'assets', 'w8'); os.makedirs(out, exist_ok=True)
    jobs = dict(galaxy=galaxy, **M2.JOBS); want = av[1].split(',') if len(av) > 1 else list(jobs)
    for j in want: jobs[j](out)
