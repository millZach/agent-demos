"""Everything that moves in the scene besides camera, slice and grey, as a function of the time in seconds. Used inside Blender (numpy only)."""
import numpy as np; D = {}; TAU = 2 * np.pi
HERO = 0                                                            # this motor takes its step in profile at 23.75 s
HERO_STEPS = np.array([18.9, 19.3, 19.6, 20.0, 20.3, 20.7, 21.0, 21.35, 21.7, 22.0, 22.35, 22.7, 23.0, 23.3, 23.75, 24.22, 24.52, 24.88, 25.2, 25.5, 25.86, 26.16, 26.5, 26.9])
def load(O): d = np.load(O + '/crowd.npz'); D.update({k: d[k] for k in d.files}); D['n'] = int(D['hero_n'])
def h(i, k=0): x = np.sin((np.asarray(i) + 1) * 12.9898 + (np.asarray(k) + 3) * 78.233) * 43758.5453; return x - np.floor(x)
def qmul(a, b):
    """quaternions x y z w: first b, then a"""
    ax, ay, az, aw = a[..., 0], a[..., 1], a[..., 2], a[..., 3]; bx, by, bz, bw = b[..., 0], b[..., 1], b[..., 2], b[..., 3]; return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)
def sway(p, t, w):
    """the whole mitochondrion undulates slowly and its waist breathes; w: 1 alive, 0 still"""
    x = p[:, 0]; q = np.array(p, copy=True); r = 1 + .05 * w * np.sin(1.9 * t + .5) * np.exp(-((x + 1.35) / 1.3) ** 2); q[:, 1] = p[:, 1] * r + w * .03 * np.sin(.55 * x - 1.3 * t); q[:, 2] = (p[:, 2] - .1) * r + .1 + w * .075 * np.sin(.40 * x - 1.7 * t + .8); return q
def wob(i, t, c, f=1.):
    """smooth tremble between -1 and 1, one for every molecule i and axis c"""
    return (np.sin(TAU * (f * (.35 + .4 * h(i, c)) * t + h(i, c + 10))) * .5 + np.sin(TAU * (f * (1.1 + .9 * h(i, c + 20)) * t + h(i, c + 30))) * .33 + np.sin(TAU * (f * (2.6 + 1.2 * h(i, c + 40)) * t + h(i, c + 50))) * .17)
REACH = dict(respirasome=.18, ribosome=.18, pdc=.125, hsp60=.13, granule=.19, tom=.08)
def rows(k, t, late=False, front=-9.):
    a = D[k + '.rows']; r = np.array(a, copy=True); n = np.arange(len(a)); outside = k in ('near_a', 'near_b')
    if k + '.keep' in D: r[~D[k + '.keep'], 7] = 0
    if outside or late:
        amp = np.full(len(a), .010) if outside else D[k + '.amp']; j = np.flatnonzero(amp > 0); ij = j + len(a); s = amp[j]; r[j, :3] += np.stack([wob(ij, t, c) for c in range(3)], 1) * s[:, None] * .58; w = np.stack([wob(ij, t, c + 3) for c in range(3)], 1) * (s * 5.5)[:, None]; q = np.c_[w / 2, np.ones(len(j))]; q /= np.linalg.norm(q, axis=1)[:, None]; r[j, 3:7] = qmul(q, a[j, 3:7])
    if late: r[~D[k + '.late'], 7] = 0
    r[a[:, 1] < front - REACH.get(k, .08), 7] = 0                       # wholly in front of the slice
    return r
def stators(pair=True, front=-9.): m = D['motors']; s = np.where(m[:, 1] < front - .16, 0., 1.); s[:2] = 1. if pair else 0.; return np.c_[m, s]
def step(u): u = np.clip(u, 0, 1); return u * u * u * (u * (6 * u - 15) + 10)
def angle(t, n):
    """in degrees: steps of 120 with rests, about one turn a second, every motor for itself. Turns as in making ATP: clockwise seen from the membrane."""
    i = np.arange(n); rate = 2.7 + .6 * h(i, 1); p = t * rate + h(i, 2) * 3; k0 = np.floor(p).astype(int); a = (k0 - 1.) * 120
    for k in (-1, 0, 1): b = k0 + k; a = a + 120 * step((p - b - .30 * h(i, 1000 + b % 97)) / rate / .17); w = (p - b - .30 * h(i, 1000 + b % 97)) / rate - .17; a = a + np.where(w > 0, 7 * np.sin(TAU * 7 * w) * np.exp(-np.maximum(w, 0) / .055), 0)
    s = HERO_STEPS; w = t - s - .10; a[HERO] = 120 * step((t - s + .10) / .20).sum() + np.where(w > 0, 7 * np.sin(TAU * 6 * w) * np.exp(-np.maximum(w, 0) / .07), 0).sum()
    return a + 2.2 * wob(i, t, 5, 2.) + 360 * h(i, 7)
def rotors(t, front=-9.):
    m = D['motors']; a = np.radians(angle(t, len(m))) / 2; z = np.zeros(len(m)); return np.c_[m[:, :3], qmul(m[:, 3:7], np.stack([z, z, np.sin(a), np.cos(a)], 1)), np.where(m[:, 1] < front - .16, 0., 1.)]
if __name__ == '__main__':
    t = np.arange(21, 26.3, 1 / 24); a = np.array([angle(x, 40) for x in t]); v = (a[-1] - a[0]) / (t[-1] - t[0]) / 360; print('turns a second: mean %.2f, %.2f to %.2f; hero %.2f' % (v.mean(), v.min(), v.max(), v[HERO])); print('largest turn between two pictures', np.abs(np.diff(a, axis=0)).max().round(1)); i = int(round((23.75 - 21) * 24)); print('hero around 23.75', a[i - 8:i + 9, HERO].round(0))
