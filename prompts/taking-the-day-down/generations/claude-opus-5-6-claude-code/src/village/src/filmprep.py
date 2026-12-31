"""The moving silk made ready for Blender. The land is sorted once for the whole shot: A always lies in the day, N always in the night, and C changes, so both halves of it are drawn
(which one is seen is decided for every ray in scene.py: whatever is seen through the silk is day). What differs from picture to picture is little: where there is silk straight above, and the calm shape of the cloth.
python filmprep.py <movement> [still=1] [keep=1]     reads data/pull/<movement>, writes data/film_<movement>/     still=1: camera of the still, to compare; keep=1: the refined cloth is there already
python filmprep.py <movement> shapes=1     afterwards, without the card
step=2     every second picture of the movement only (30 a second, for rough versions); since= until=     only these seconds of the film (the number in the name of a picture counts sixtieths of a second)
as=<name>     another name for the folder data/film_<name>, for the parts of a long movement (SHOT= says which look: ridge, lake)
of=<movement> first=<picture>     (both calls) a movement made by retime.py: pictures before `first` are taken over from the other film, and so are the heights of all trees"""
import glob, json, os, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context
import numpy as np, cv2, warp as wp
from scipy.ndimage import label, maximum_filter
from scipy.sparse import csr_matrix
from layout import *
from land import *
from sheet import faces, normals
from cover import lake_dist, ramp
import creases, packed

NEAR = {'lake': (-760., 1150., 1440., 1010., 1.25)}.get(SHOT, (-1100., 60., 2560., 1280., 1.25))          # the fine map, round the place of this part of the film: x0, y0, size x, size y, cell
REACH = 1200.          # land farther behind the silk than this stays night, although it is seen through it
EVERY = 4              # one picture in so many decides what changes
CREASE = float(os.environ.get('CREASE', '.22'))          # how high the creases of the tight cloth stand, as a share of the space between them


@wp.kernel
def ask(p: wp.array(dtype=wp.vec3), bits: wp.array(dtype=int), m: wp.uint64, eye: wp.vec3, f: wp.vec3, r: wp.vec3, wide: float, far: float, up: float):
    """1: day at some time, 2: night at some time. Asked twice, for the camera (is there silk in front of it?) and for the light (is there silk above it?)."""
    i = wp.tid(); q = p[i]; v = eye - q; d = wp.length(v); v = v / d; above = wp.mesh_query_ray(m, q - wp.vec3(0., 0., 2.), wp.vec3(0., 0., 1.), up).result; front = above; z = -wp.dot(v, f) * d
    if z > 20. and wp.abs(wp.dot(v, r)) * d < wide * z: front = wp.mesh_query_ray(m, q + v * 3., v, wp.min(far, d)).result
    b = bits[i]
    if above or front: b = b | 1
    if not (above and front): b = b | 2
    bits[i] = b


@wp.kernel
def roof(m: wp.uint64, L: Land, x0: float, y0: float, dx: float, dy: float, n: int, up: float, o: wp.array2d(dtype=float)):
    """How much of this spot has silk straight above it."""
    j, i = wp.tid(); s = float(0.)
    for b in range(n):
        for a in range(n):
            x = x0 + (float(i) + (float(a) + .5) / float(n)) * dx; y = y0 + (float(j) + (float(b) + .5) / float(n)) * dy
            if wp.mesh_query_ray(m, wp.vec3(x, y, height(L, x, y) - 4.), wp.vec3(0., 0., 1.), up).result: s = s + 1.
    o[j, i] = s / float(n * n)


@wp.kernel
def over_water(m: wp.uint64, x0: float, y0: float, d: float, o: wp.array2d(dtype=float)):
    """How high the silk hangs above the lake, in metres (63.75: higher, or none)."""
    j, i = wp.tid(); q = wp.mesh_query_ray(m, wp.vec3(x0 + (float(i) + .5) * d, y0 + (float(j) + .5) * d, -1.), wp.vec3(0., 0., 1.), 70.); o[j, i] = wp.min(q.t - 1., 63.75) if q.result else 63.75


@wp.kernel
def lie_down(x: wp.array2d(dtype=wp.vec3), L: Land, gap: wp.array2d(dtype=float)):
    """While it moves, the cloth keeps a little distance from everything (the wider its net, the more). On the water it has to lie for real."""
    j, i = wp.tid(); p = x[j, i]; c = wp.smoothstep(.9, .1, p[2] - gap[j, i])
    if c > 0. and height(L, p[0], p[1]) < .04: x[j, i] = p - wp.vec3(0., 0., (gap[j, i] - .22) * c)


@wp.kernel
def headroom(m: wp.uint64, p: wp.array(dtype=wp.vec3), up: float, o: wp.array(dtype=float)):
    i = wp.tid(); q = wp.mesh_query_ray(m, p[i] - wp.vec3(0., 0., 2.), wp.vec3(0., 0., 1.), up)
    if q.result: o[i] = wp.min(o[i], q.t - 2.)


@wp.func
def pt(x: wp.array2d(dtype=wp.vec3), j: int, i: int):
    """A point of the net, also just beyond its edge."""
    n0 = x.shape[0]; n1 = x.shape[1]; a = wp.clamp(j, 0, n0 - 1); b = wp.clamp(i, 0, n1 - 1); p = x[a, b]
    if j < 0: p = p * 2. - x[1, b]
    elif j >= n0: p = p * 2. - x[n0 - 2, b]
    if i < 0: p = p * 2. - x[a, 1]
    elif i >= n1: p = p * 2. - x[a, n1 - 2]
    return p


@wp.kernel
def finer(x: wp.array2d(dtype=wp.vec3), o: wp.array2d(dtype=wp.vec3)):
    """Twice as many points each way, on smooth lines through the old ones."""
    j, i = wp.tid(); J = j // 2; I = i // 2; s = wp.vec3(0., 0., 0.); w = wp.vec4(-1. / 16., 9. / 16., 9. / 16., -1. / 16.); u = wp.vec4(0., 1., 0., 0.); wj = u; wi = u
    if j % 2 == 1: wj = w
    if i % 2 == 1: wi = w
    for a in range(4):
        if wj[a] == 0.: continue
        for b in range(4):
            if wi[b] != 0.: s = s + pt(x, J + a - 1, I + b - 1) * (wj[a] * wi[b])
    o[j, i] = s


@wp.kernel
def under(x: wp.array2d(dtype=wp.vec3), L: Land, gap: float, o: wp.array2d(dtype=float)):
    """How far the cloth has to be lifted to lie on the rock, asked at sixteen places of every square of the net."""
    j, i = wp.tid(); a = x[j, i]; b = x[j, i + 1]; c = x[j + 1, i]; d = x[j + 1, i + 1]; m = float(0.); q = (a + b + c + d) * .25
    if q[2] - height(L, q[0], q[1]) > 3. + 1.5 * wp.length(d - a): return
    for v in range(4):
        for u in range(4): s = float(u) * .25; t = float(v) * .25; p = (a * (1. - s) + b * s) * (1. - t) + (c * (1. - s) + d * s) * t; m = wp.max(m, height(L, p[0], p[1]) + gap - p[2])
    if m > 0.: wp.atomic_max(o, j, i, m); wp.atomic_max(o, j, i + 1, m); wp.atomic_max(o, j + 1, i, m); wp.atomic_max(o, j + 1, i + 1, m)


@wp.kernel
def widen(a: wp.array2d(dtype=float), o: wp.array2d(dtype=float)):
    """A lifted spot takes its surroundings along, softly."""
    j, i = wp.tid(); n0 = a.shape[0]; n1 = a.shape[1]; s = float(0.); k = float(0.)
    for y in range(-3, 4):
        for x in range(-3, 4): w = wp.exp(-float(x * x + y * y) / 4.5); s = s + w * a[wp.clamp(j + y, 0, n0 - 1), wp.clamp(i + x, 0, n1 - 1)]; k = k + w
    o[j, i] = wp.max(a[j, i], s / k)


@wp.kernel
def lift(x: wp.array2d(dtype=wp.vec3), a: wp.array2d(dtype=float)): j, i = wp.tid(); x[j, i] = x[j, i] + wp.vec3(0., 0., a[j, i])


def refine(files, B, L, dev, gap=.22, first=1, of='', Q=None, hold=(), LH=None, rests=None):
    """From the net that was moved to the net that is drawn: four times the points, and clear of the rock between them too."""
    out, worst, moved = [], 0., 0; np.save(f'{B}/base.npy', np.array(files)); X = np.load(files[0]); n = X.shape[0]; m = 2 * n - 1; x, o = wp.zeros((n, n), dtype=wp.vec3, device=dev), wp.zeros((m, m), dtype=wp.vec3, device=dev); a, b = (wp.zeros((m, m), dtype=float, device=dev) for _ in range(2)); io = ThreadPoolExecutor(4); jobs = []
    if hold: pile, RR, PH, BK, FAN = wp.zeros((m, m), dtype=wp.vec3, device=dev), *(wp.array(Q[q], dtype=float, device=dev) for q in ('fan_r', 'fan_p', 'back')), wp.array(creases.fan(), dtype=wp.vec3, device=dev)
    for k, p in enumerate(files):
        if k + 1 < first: out.append(f'{DATA}/film_{of}/x_{k + 1:04d}.npy'); continue
        x.assign(np.load(p)); wp.launch(finer, (m, m), [x, o], device=dev)
        if rests is not None: wp.launch(lie_down, (m, m), [o, L, rests], device=dev)
        for h in hold:          # the creases that run to the point where it hangs (creases.py)
            T = int(os.path.basename(p)[2:-4]) / 60; tight = creases.pull_at(h, T)
            if tight > .003: wp.launch(creases.raise_, (m, m), [o, pile, RR, PH, BK, FAN, tight, CREASE, 26., 330.], device=dev); wp.copy(o, pile)
        Lk = LH if LH is not None and int(os.path.basename(p)[2:-4]) / 60 < min(h['film'] for h in hold) - .01 else L          # until it goes through the cloth the horn is a rock like any other
        for r in range(3):
            a.zero_(); wp.launch(under, (m - 1, m - 1), [o, Lk, gap, a], device=dev); wp.launch(widen, (m, m), [a, b], device=dev); wp.launch(widen, (m, m), [b, a], device=dev)
            if r == 0: q = a.numpy(); worst = max(worst, float(q.max())); moved = max(moved, int((q > .01).sum()))
            wp.launch(lift, (m, m), [o, a], device=dev)
        while len(jobs) > 8: jobs.pop(0).result()
        q = f'{B}/x_{k + 1:04d}.npy'; out.append(q); jobs.append(io.submit(packed.save, q, o.numpy().copy(), p))
    [j.result() for j in jobs]; print(f'refined to {m} x {m}; laid on the rock: at most {moved} points of a picture, by up to {worst:.2f} m', flush=True); return out


def outside(X, off=25., last=None):
    """Day that lies outside the sheet: left of it and past its far end, where the still has it too. last: the sheet at the end of this part of the film, whatever it has left by then is night."""
    R_, L_, T_ = X[:, -1, :2], (X if last is None else last)[:, 0, :2], X[-1, :, :2]; past = HEM[HEM[:, 1] > R_[-1, 1] + 500]
    left = [(-3e5, -1e4), (-1500, -420), (-1000, -90)] if last is None else [(-3e5, L_[0, 1] - 4000), (L_[0, 0] - 900, L_[0, 1] - 60)]
    return np.vstack([R_[-1:], past, [(-3e5, past[-1, 1] + 1e5)], left, L_[::8] + [off, 0], T_[::8] - [0, 25]])


MAPS = {}


def soft_shape(job):
    """The cloth without its folds, for how closed it looks, and where it lies on the lake."""
    src, dst = job; cv2.setNumThreads(2); X = packed.load(src); S = cv2.GaussianBlur(X, (145, 145), 18. * (X.shape[0] - 1) / 2048, borderType=cv2.BORDER_REPLICATE); n = np.round(normals(S) * 32767).astype(np.int16); more = {}; B = os.path.dirname(dst); byte = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    if os.path.exists(f'{B}/lake_maps.npz'):          # as in the still of the lake: smooth, sheer and golden over open water, darker and heavier where it is soaked from the hem on
        q = MAPS.setdefault(B, dict(np.load(f'{B}/lake_maps.npz'))); a = q['area']; u, v = ((X[..., k] - a[k]) / a[2] - .5 for k in (0, 1)); at = lambda m, out: cv2.remap(m, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=out); inn = -at(q['dist'], 500.); z = X[..., 2]; touch = ramp(inn, -.5, 2) * ramp(z, 2.4, .5); W = q['reach']; b = q['back']
        more = dict(over=byte(ramp(inn, 0, 55)), gilt=byte(ramp(inn + at(q['rough'], 0.), 15, 330)), soak=byte(ramp(inn, -.5, 2) * (.45 + .55 * ramp(z, 7, 1.)) * (.66 * (1 - ramp(b / W, .35, 1.05)) + .34 * (1 - ramp(b / W, .7, 4.6))))); wet = byte(touch)
    else: wet = byte(ramp(-lake_dist(X[..., 0], X[..., 1]), 1, 12))
    np.savez(dst, n=n, wet=wet, **more); return 1


def tidy(dip, snow, few=600, spot=1500, off=((-120., 466.),)):
    """Small flaws that only show when the camera moves: hollows in the snow in which hardly any rock stands (it came out in stripes), and little bare patches of land without a carved rock (smooth dark ovals)."""
    x0, y0, d, nx, ny = grid('hero'); V = np.load(f'{DATA}/rocks.npz')['V']; H = np.load(f'{DATA}/hero.npy'); top = np.full(H.shape, -1e4, np.float32); i = np.clip(((V[:, 0] - x0) / d - .5).round().astype(int), 0, nx - 1); j = np.clip(((V[:, 1] - y0) / d - .5).round().astype(int), 0, ny - 1); np.maximum.at(top, (j, i), V[:, 2]); out = (top - H + dip > .4).ravel()
    l, n = label(dip > .2, np.ones((3, 3))); size = np.bincount(l.ravel(), minlength=n + 1); share = np.bincount(l.ravel(), out, n + 1) / np.maximum(size, 1); gone = (size < few) & (share < .45); near_ = [l[int((y - y0) / d) - 6:int((y - y0) / d) + 7, int((x - x0) / d) - 6:int((x - x0) / d) + 7] for x, y in off]; gone[np.unique(np.concatenate([q.ravel() for q in near_]))] = True; gone[0] = False; dip = np.where(gone[l], 0, dip); m, c = label((snow < .6) & (dip < .2), np.ones((3, 3))); small = np.bincount(m.ravel(), minlength=c + 1) < spot; small[0] = False
    fill = maximum_filter(small[m], 5); print(f'{gone.sum()} hollows without a rock levelled, {small.sum()} bare spots snowed over', flush=True); return dip.astype(np.float32), np.where(fill, 1, snow).astype(np.float32)


def level(V, F, n):
    """How level the rock is at every point (1: flat, 0: a wall), without the small steps of the grid it was carved in: those came out as stripes of snow."""
    a, b, c = (V[F[:, i]].astype(np.float64) for i in range(3)); q = np.cross(b - a, c - a); N = np.stack([sum(np.bincount(F[:, i], q[:, k], len(V)) for i in range(3)) for k in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); i, j = np.r_[F[:, 0], F[:, 1], F[:, 2]], np.r_[F[:, 1], F[:, 2], F[:, 0]]; A = csr_matrix((np.ones(2 * len(i), np.float32), (np.r_[i, j], np.r_[j, i])), (len(V), len(V))); w = np.maximum(np.asarray(A.sum(1)), 1); N = N.astype(np.float32)
    for _ in range(n): N = (N + 2 * (A @ N) / w) / 3
    return (N[:, 2] / np.maximum(np.linalg.norm(N, axis=1), 1e-6)).astype(np.float32)


def shapes(tag, first=1, name=''):
    """The part that needs no card."""
    t0 = time.time(); B = f'{DATA}/film_{name or tag}'; files = [str(f) for f in np.load(f'{B}/film.npz')['files']]
    with get_context('spawn').Pool(12) as pool: pool.map(soft_shape, [(p, f'{B}/shape_{k + 1:04d}.npz') for k, p in enumerate(files) if k + 1 >= first], chunksize=4)
    print(f'{len(files)} calm shapes, {time.time()-t0:.1f} s', flush=True)


def lake_things(B, Q, n):
    """The surface of the lake, its margin of ice, the maps that tell the cloth how far out over the water it is, and the houses, which all lie in the day as long as we are over the lake."""
    from noise import gnoise
    x0, y0, d, nx, ny = -640., 1180., 2., 560, 460; x, y = np.meshgrid((x0 + np.arange(nx) * d).astype(np.float32), (y0 + np.arange(ny) * d).astype(np.float32)); dl = lake_dist(x, y); ok = dl < 3; c = ok[:-1, :-1] | ok[1:, 1:] | ok[1:, :-1] | ok[:-1, 1:]; j, i = np.nonzero(c); a = j * nx + i; f = np.stack([a, a + 1, a + nx + 1, a + nx], 1); used = np.zeros(x.size, bool); used[f] = True; new = np.cumsum(used) - 1; n_ = lambda w, sd: gnoise(x / w, y / w * 1.6, sd); rough = 80 * n_(95., 996) + 30 * n_(28., 997)
    ice = (1 - ramp(-dl + rough + 8 * n_(7., 998), 15, 150)) * ramp(y, 1700, 1850); np.save(f'{B}/water_v.npy', np.stack([x, y, x * 0], -1).reshape(-1, 3)[used].astype(np.float32)); np.save(f'{B}/water_f.npy', new[f].astype(np.int32)); np.save(f'{B}/water_ice.npy', ice.ravel()[used].astype(np.float32))
    k_ = Q['back'].shape[0]; back = np.ascontiguousarray(np.broadcast_to(Q['back'], (k_, k_)), np.float32); along = np.ascontiguousarray(np.broadcast_to(Q['along'], (k_, k_)), np.float32); m = lambda w, l, sd: gnoise(along / w, back / l, sd); reach = 12. + 5. * m(17., 90, 981) + 2.2 * m(6.5, 60, 982) + .5 * m(2.4, 30, 983); np.savez(f'{B}/lake_maps.npz', area=np.array([x0 - d / 2, y0 - d / 2, d]), dist=dl, rough=rough.astype(np.float32), reach=reach.astype(np.float32), back=back)
    q = np.load(f'{DATA}/village_meshes.npz'); [np.savez(f'{B}/vil_day_{k}.npz', v=q[k + '_v'], f=q[k + '_f'], wu=q[k + '_uv'][:, 0], wv=q[k + '_uv'][:, 1], tone=q[k + '_tone']) for k in sorted({k.rsplit('_', 1)[0] for k in q.files})]; print(f'  lake: {len(f)/1e3:.0f} k squares, houses: {sum(len(q[k]) for k in q.files if k.endswith("_f"))/1e3:.0f} k faces', flush=True)


def main(tag, still=0, keep=0, first=1, of='', step=1, since=-9., until=1e9, name=''):
    wp.config.quiet = True; wp.init(); dev = 'cuda:0'; t0 = time.time(); P, B = f'{DATA}/pull/{tag}', f'{DATA}/film_{name or tag}'; keep or shutil.rmtree(B, ignore_errors=True); os.makedirs(B, exist_ok=True); say = lambda *a: print(*a, f'{time.time()-t0:.1f} s', flush=True)
    Q = dict(np.load(f'{P}/meta.npz')); when = lambda p: int(os.path.basename(p)[2:-4]) / 60; files = [p for p in sorted(glob.glob(f'{P}/x_*.npy')) if since - 1e-6 <= when(p) <= until + 1e-6][::step]; WHEN = [when(p) for p in files]; L = land(dev)
    hold = [h for h in json.loads(str(Q['hold'])) if h.get('uv') and h.get('film') and h.get('horn')] if 'hold' in Q and os.path.exists(f'{P}/fan.npz') else []
    LH = None
    if hold: q = np.load(f'{P}/fan.npz'); Q.update(fan_r=q['r'], fan_p=q['p']); import thorns; LH = land(dev); LH.a = level('hero', dev, thorns.raise_(np.load(f'{DATA}/hero.npy').astype(np.float32), .1))
    if np.load(files[0], mmap_mode='r').shape[0] < 1500:
        k_ = Q['back'].shape[0]; g_ = np.linspace(0, k_ - 1, 2 * k_ - 1, dtype=np.float32); gi, gj = np.meshgrid(g_, g_); Q.update({k: cv2.remap(np.broadcast_to(Q[k], (k_, k_)).astype(np.float32), gi, gj, cv2.INTER_LINEAR) for k in ('back', 'side', 'along', 'fan_r', 'fan_p') if k in Q})
        done_ = sorted(glob.glob(f'{B}/x_*.npy')); rests = wp.array(cv2.resize(np.clip(.22 * Q['cell'], .35, 1.3).astype(np.float32), (2 * k_ - 1,) * 2, interpolation=cv2.INTER_LINEAR), dtype=float, device=dev) if SHOT == 'lake' else None; files = done_ if keep and len(done_) == len(files) else refine(files, B, L, dev, first=first, of=of, Q=Q, hold=hold, LH=LH, rests=rests); say('cloth refined')
    X0 = packed.load(files[0]); n = X0.shape[0]; thin = max(1, (n - 1) // 1024); cams = [dict(CAM) if still else flight(t) for t in WHEN]; halfs = [18 / c['lens'] for c in cams]; half = max(halfs)
    X = X0[::thin, ::thin]; pts = wp.array(X.reshape(-1, 3), dtype=wp.vec3, device=dev); mesh = wp.Mesh(points=pts, indices=wp.array(faces(*X.shape[:2]), dtype=int, device=dev)); UP = 600.
    # is the left edge of the sheet ever in the picture?
    r, u, f = cam_axes(cams[0]); v = X0[:, 0] - np.array(cams[0]['pos']); z = v @ f; k = (z > 10) & (np.abs(v @ r) < half * z) & (np.abs(v @ u) < half * 9 / 16 * z); print(f'left edge of the sheet in the picture: {k.sum()} of {len(k)} points' + (f', from {z[k].min():.0f} m away' if k.any() else ''), flush=True); XE = None if SHOT == 'ridge' else packed.load(files[-1]); ring = outside(X0, 25. if still else 140., XE)

    # ---------- the land of the whole shot ----------
    USE = {'lake': (('village', 3), ('hero', 4), ('peak', 4), ('lake', 1), ('near', 1), ('mid', 1), ('far', 1))}.get(SHOT, (('hero', 1), ('village', 4), ('lake', 2), ('peak', 4), ('near', 1), ('mid', 1), ('far', 1))); COV = {n_: dict(np.load(f'{DATA}/cover_{n_}.npz')) for n_, _ in USE}; at = [np.array(c['pos'][:2]) for c in cams[::20] + cams[-1:]]; ways = [np.radians(c['yaw']) for c in cams[::20] + cams[-1:]]; NEARCUT = 60.
    if 'village' in COV and os.path.exists(f'{DATA}/village_glow.npy'): COV['village']['glow'] = np.load(f'{DATA}/village_glow.npy')
    DIP = np.load(f'{DATA}/hero_dip.npy')
    if SHOT != 'ridge': DIP = DIP * 0          # no carved rock in this part, so the ground does not step back for it
    elif not still: DIP, COV['hero']['snow'] = tidy(DIP, COV['hero']['snow'])

    def seen(x, y, extra=3.):
        s = np.zeros(x.shape, bool)
        for (cx, cy), a in zip(at, ways): dx, dy = x - cx, y - cy; along = dx * np.sin(a) + dy * np.cos(a); across = dx * np.cos(a) - dy * np.sin(a); s |= (np.abs(np.degrees(np.arctan2(across, along))) < np.degrees(np.arctan(half)) + extra) & (along > NEARCUT)
        return s

    def full(lev, x, y, cut=.0): x0, y0, sx, sy, d = LEVELS[lev]; e = np.minimum(np.minimum(x - x0, x0 + sx - x), np.minimum(y - y0, y0 + sy - y)); return e > .05 * sx + cut

    parts, done = [], []          # name, level, step, wanted cells
    for lev, s in USE:
        mine = {'hero': -12, 'lake': -10, 'peak': -10, 'village': -4, 'near': -40, 'mid': -100, 'far': -1e9}[lev]; hole = [(o, {'hero': 6, 'lake': 6, 'peak': 6, 'village': 2, 'near': 20, 'mid': 130}[o]) for o in done]
        parts.append((lev, lev, s, lambda x, y, lev=lev, mine=mine, hole=hole: seen(x, y, 6 if lev in FINE else 3) & (~np.logical_or.reduce([full(o, x, y, c) for o, c in hole]) if hole else True) & full(lev, x, y, mine))); done.append(lev)
    cx, cy = at[len(at) // 2]; fine = [n_ for n_, _ in USE if n_ in FINE and np.hypot(LEVELS[n_][0] + LEVELS[n_][2] / 2 - cx, LEVELS[n_][1] + LEVELS[n_][3] / 2 - cy) < 1500]          # outside the picture, only there to throw shadows and light into it
    for n_ in fine: parts.append((n_ + '_out', n_, 4, lambda x, y, n_=n_: ~seen(x, y, 5) & full(n_, x, y, -12) & ~np.logical_or.reduce([full(o, x, y, 6) for o in fine[:fine.index(n_)]] or [np.zeros(x.shape, bool)])))
    parts.append(('near_out', 'near', 4, lambda x, y: ~seen(x, y, 2) & ~np.logical_or.reduce([full(o, x, y, 14) for o in fine] or [np.zeros(x.shape, bool)]) & full('near', x, y, -40)))
    parts.append(('mid_out', 'mid', 6, lambda x, y: ~seen(x, y, 2) & ~full('near', x, y, 60) & full('mid', x, y, -100) & (np.hypot(x - cx, y - cy) < 11000)))
    plots = []
    for name, lev, s, keep in parts:
        x0, y0, d, nx, ny = grid(lev); x, y = np.meshgrid((x0 + (np.arange(0, nx, s) + .5) * d).astype(np.float32), (y0 + (np.arange(0, ny, s) + .5) * d).astype(np.float32)); k = keep(x, y); k = k[:-1, :-1] | k[1:, 1:] | k[1:, :-1] | k[:-1, 1:]
        if not k.any(): continue
        z = heights(L, x, y).reshape(x.shape); out = (day_mask(x0, y0, nx * d, ny * d, nx, ring, 3 if lev in ('near', *FINE) else 4, True)[::s, ::s] > .5); surf = np.stack([x, y, z], 2); z = z - (DIP[::s, ::s] if lev == 'hero' else 0)
        if SHOT == 'lake': dl_ = lake_dist(x, y); deep = dl_ > -14; k = k & (deep[:-1, :-1] | deep[1:, 1:]); z = z - 2.2 * ramp(-dl_, 0., 7.)          # the ground goes down under the water, which has a surface of its own
        q = dict(name=name, lev=lev, s=s, d=d * s, k=k, v=np.stack([x, y, z], 2).astype(np.float32), out=out, p=wp.array(surf.reshape(-1, 3).astype(np.float32), dtype=wp.vec3, device=dev), bits=wp.zeros(x.size, dtype=int, device=dev)); plots.append(q)
    say(f'{len(plots)} pieces of land, {sum(q["k"].sum() for q in plots)/1e6:.1f} M cells')
    T = np.load(f'{DATA}/trees.npz')['T']; T = T[seen(T[:, 0], T[:, 1], 8) | (np.hypot(T[:, 0] - cx, T[:, 1] - cy) < 700)]; TP = wp.array(np.concatenate([T[:, :3] + [0, 0, 1.], T[:, :3] + np.c_[T[:, 3] * 0, T[:, 3] * 0, T[:, 3] * .95]]).astype(np.float32), dtype=wp.vec3, device=dev); tb = wp.zeros(2 * len(T), dtype=int, device=dev); foot = wp.array(T[:, :3].astype(np.float32), dtype=wp.vec3, device=dev); room = wp.full(len(T), 1e6, dtype=float, device=dev)

    # ---------- every picture: where is silk straight above? ----------
    x0, y0, sx, sy, d = NEAR; near = wp.zeros((int(sy / d), int(sx / d)), dtype=float, device=dev); low = wp.zeros_like(near); mx0, my0, md_, mnx, mny = grid('mid'); mid = wp.zeros((mny // 2, mnx // 2), dtype=float, device=dev); always = cv2.resize(day_mask(mx0, my0, mnx * md_, mny * md_, mnx, outside(X0, 25., XE), 4, True), (mnx // 2, mny // 2), interpolation=cv2.INTER_AREA); io = ThreadPoolExecutor(8); jobs = []
    take = lambda k: [os.path.exists(f'{B}/{q_}') or os.link(f'{DATA}/film_{of}/{q_}', f'{B}/{q_}') for q_ in (f'near_{k + 1:04d}.png', f'mid_{k + 1:04d}.png', f'shape_{k + 1:04d}.npz')]
    for k, p in enumerate(files):
        old = k + 1 < first
        if old: take(k)          # the same file under a second name: never write into it
        if old and k % EVERY: continue
        pts.assign(packed.load(p)[::thin, ::thin].reshape(-1, 3)); mesh.refit()
        if not old:
            wp.launch(roof, near.shape, [mesh.id, L, x0, y0, d, d, 2, UP, near], device=dev); wp.launch(roof, mid.shape, [mesh.id, L, mx0, my0, md_ * 2, md_ * 2, 2, UP, mid], device=dev)
            jobs.append(io.submit(cv2.imwrite, f'{B}/near_{k + 1:04d}.png', np.round(cv2.GaussianBlur(near.numpy(), (0, 0), .8)[::-1] * 255).astype(np.uint8))); 
            if SHOT == 'lake': wp.launch(over_water, near.shape, [mesh.id, x0, y0, d, low], device=dev); jobs.append(io.submit(cv2.imwrite, f'{B}/low_{k + 1:04d}.png', np.round(low.numpy()[::-1] * 4).astype(np.uint8)))
            jobs.append(io.submit(cv2.imwrite, f'{B}/mid_{k + 1:04d}.png', np.round(np.maximum(mid.numpy(), always)[::-1] * 255).astype(np.uint8)))
        if k % EVERY == 0 or k == len(files) - 1:
            r, _, f = cam_axes(cams[k]); a = [mesh.id, wp.vec3(*cams[k]['pos']), wp.vec3(*f), wp.vec3(*r), halfs[k] * 1.04, REACH, UP]; [wp.launch(ask, q['p'].shape[0], [q['p'], q['bits'], *a], device=dev) for q in plots]; wp.launch(ask, 2 * len(T), [TP, tb, *a], device=dev)
        wp.launch(headroom, len(T), [mesh.id, foot, UP, room], device=dev)
    fx0, fy0, fd, fnx, fny = grid('far'); np.save(f'{B}/day_far.npy', day_mask(fx0, fy0, fnx * fd, fny * fd, fnx, outside(X0, 25., XE), 4, True)); [j.result() for j in jobs]; say(f'{len(files)} pictures asked')

    # ---------- sorted ----------
    zones, count = {}, {}
    for q in plots:
        b = q['bits'].numpy().reshape(q['out'].shape); b = np.where(q['out'], 1, b); r = 1 + int(np.ceil((0 if still else 12.) / q['d'])); both = (maximum_filter((b & 1).astype(np.uint8), 2 * r + 1) > 0) & (maximum_filter((b & 2).astype(np.uint8), 2 * r + 1) > 0); zone = np.where(both, 2, np.where(b & 1, 0, 1)).astype(np.uint8); w = zone.shape[1]          # 0 A, 1 N, 2 C; the border is a dozen metres wide on the safe side
        c4 = np.stack([zone[:-1, :-1], zone[:-1, 1:], zone[1:, 1:], zone[1:, :-1]], 2); cell = np.where((c4 == 0).all(2), 0, np.where((c4 == 1).all(2), 1, 2)); cov = COV[q['lev']]; s = q['s']
        if q['name'] == 'hero': zones['hero'] = zone
        for z_, name in enumerate('ANC'):
            j, i = np.nonzero(q['k'] & (cell == z_))
            if not len(j): continue
            a = j * w + i; F = np.stack([a, a + 1, a + w + 1, a + w], 1).astype(np.int32); used = np.zeros(zone.size, bool); used[F.ravel()] = True; new = (np.cumsum(used) - 1).astype(np.int32); stem = f'{B}/land_{name}_{q["name"]}'; np.save(stem + '_v.npy', q['v'].reshape(-1, 3)[used]); np.save(stem + '_f.npy', new[F]); [np.save(f'{stem}_{k_}.npy', cov[k_][::s, ::s].ravel()[used].astype(np.float32)) for k_ in cov]; count[name] = count.get(name, 0) + len(F)
    say('land, millions of cells: ' + ', '.join(f'{k} {v/1e6:.2f}' for k, v in sorted(count.items())))
    if SHOT == 'lake': lake_things(B, Q, X0.shape[0])
    rk = np.load(f'{DATA}/rocks.npz'); V, F = rk['V'], rk['F'] if SHOT == 'ridge' else rk['F'][:0]; UP_ = level(V, F, 6); x0, y0, d, nx, ny = grid('hero'); zv = zones['hero'][np.clip(((V[:, 1] - y0) / d - .5).round().astype(int), 0, ny - 1), np.clip(((V[:, 0] - x0) / d - .5).round().astype(int), 0, nx - 1)]; c3 = zv[F]; cell = np.where((c3 == 0).all(1), 0, np.where((c3 == 1).all(1), 1, 2))
    for z_, name in enumerate('ANC'):
        g = F[cell == z_]
        if len(g): used = np.zeros(len(V), bool); used[g] = True; new = np.cumsum(used) - 1; np.save(f'{B}/rock_{name}_v.npy', V[used]); np.save(f'{B}/rock_{name}_up.npy', UP_[used]); np.save(f'{B}/rock_{name}_f.npy', new[g].astype(np.int32)); print(f'  rock {name}: {len(g)/1e6:.2f} M triangles', flush=True)
    if SHOT == 'ridge' and json.loads(str(np.load(f'{P}/meta.npz')['par'])).get('thorns'):          # the horns the silk hangs on: by day and by night
        q = np.load(f'{DATA}/thorns.npz'); np.save(f'{B}/rock_C_thorns_v.npy', q['V'].astype(np.float32)); np.save(f'{B}/rock_C_thorns_f.npy', q['F'].astype(np.int32)); np.save(f'{B}/rock_C_thorns_up.npy', level(q['V'], q['F'], 6)); print(f'  horns: {len(q["F"])/1e6:.2f} M triangles', flush=True)
    b = tb.numpy().reshape(2, -1); lm = LEVELS['mid']; out = day_mask(*lm[:4], 2048, ring, 2, True)[np.clip(((T[:, 1] - lm[1]) / lm[3] * 2048).astype(int), 0, 2047), np.clip(((T[:, 0] - lm[0]) / lm[2] * 2048).astype(int), 0, 2047)] > .5; b = np.where(out, 1, b[0] | b[1]); room = room.numpy(); h = np.minimum(T[:, 3], (room - .5) / 1.02); short = h < T[:, 3] - .01
    if of:          # the trees of the other film, as tall as they are there
        O = np.concatenate([np.load(f'{DATA}/film_{of}/trees_{n_}.npy') for n_ in 'ANC']); key = lambda q: np.round(q[:, 0] * 50).astype(np.int64) * 10**7 + np.round(q[:, 1] * 50).astype(np.int64); a = key(O); i = np.argsort(a); at_ = np.clip(np.searchsorted(a[i], key(T)), 0, len(a) - 1); same = a[i][at_] == key(T); print(f'  {same.sum()} of {len(O)} trees found again, {len(T) - same.sum()} left out as there; lowest silk over them allows {np.where(same, h - O[i][at_][:, 3], 0).min():.1f} m', flush=True); h = np.where(same, O[i][at_][:, 3], 0.)
    T[:, 4] *= h / T[:, 3]; T[:, 3] = h; ok = h > 3.5
    for name, k in (('A', b == 1), ('N', b == 2), ('C', b == 3)): np.save(f'{B}/trees_{name}.npy', T[ok & k]); print(f'  trees {name}: {(ok & k).sum()}', flush=True)
    print(f'  {short.sum()} trees cut to fit under the silk at its lowest, {(~ok).sum()} left out', flush=True)

    # ---------- the cloth ----------
    n0, n1 = X0.shape[:2]; v = np.linspace(0, 1, n0)[:, None] * np.ones(n1); u = np.ones(n0)[:, None] * np.linspace(0, 1, n1); a = (np.arange(n0 - 1)[:, None] * n1 + np.arange(n1 - 1)[None]).ravel(); np.save(f'{B}/silk_f.npy', np.stack([a, a + 1, a + n1 + 1, a + n1], 1).astype(np.int32))
    for k, val in dict(back=Q['back'], side=Q['side'], along=np.broadcast_to(Q['along'], (n0, n1)), fade=np.clip((1 - v) / .05, 0, 1) * np.clip(u / .02, 0, 1)).items(): np.save(f'{B}/silk_{k}.npy', np.ascontiguousarray(val, np.float32).ravel())
    np.savez(f'{B}/film.npz', files=np.array(files), near=np.array(NEAR), pos=np.array([c['pos'] for c in cams]), yaw=np.array([c['yaw'] for c in cams]), pitch=np.array([c['pitch'] for c in cams]), lens=np.array([c['lens'] for c in cams]), net=np.array([n0, n1]), fps=1. / (WHEN[1] - WHEN[0]) if len(WHEN) > 1 else 60., t0=WHEN[0], times=np.array(WHEN)); say('ready')


if __name__ == '__main__': kv = dict(a.split('=', 1) for a in sys.argv[2:]); shapes(sys.argv[1], int(kv.get('first', 1)), kv.get('as', '')) if 'shapes' in kv else main(sys.argv[1], int(kv.get('still', 0)), int(kv.get('keep', 0)), int(kv.get('first', 1)), kv.get('of', ''), int(kv.get('step', 1)), float(kv.get('since', -9)), float(kv.get('until', 1e9)), kv.get('as', ''))
