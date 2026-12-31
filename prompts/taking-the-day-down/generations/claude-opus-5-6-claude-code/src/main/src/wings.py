"""A skein of cranes for the first seconds of the film, laid over the finished pictures (tools/birds.py), so the birds can be changed without drawing any silk again. We climb past them, and when the silk snaps tight on the horn they break apart."""
import numpy as np

# one crane, wings 2.5 m: right, forward, up in metres. A crane stretches neck and legs.
BODY = [(-.0, 1.02), (.035, .96), (.03, .50), (.115, .24), (.12, -.10), (.05, -.42), (.03, -.98), (.0, -1.04)]
smooth = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))


def crane(beat, amp, lag):
    """Triangles of one bird for one moment of its wing beat."""
    T = []; top = [(x, y, .05 * (abs(y) < .3)) for x, y in BODY]; ring = top + [(-x, y, z) for x, y, z in top[::-1]]; mid = (0., .05, .09)
    for a, b in zip(ring, ring[1:] + ring[:1]): T.append((mid, a, b))
    for a, b in zip(ring, ring[1:] + ring[:1]): T.append(((0., .05, -.10), b, a))
    up = np.radians(9) + amp * np.sin(beat); out = up * .35 + amp * .72 * np.sin(beat - lag) - np.radians(7); c1, s1, c2, s2 = np.cos(up), np.sin(up), np.cos(out), np.sin(out)
    for m in (1., -1.):
        at = lambda d, y: (m * (.08 + (d * c1 if d < .58 else .58 * c1 + (d - .58) * c2)), y, .05 + (d * s1 if d < .58 else .58 * s1 + (d - .58) * s2))          # along the wing: arm, then hand
        lead = [(0, .24), (.30, .30), (.58, .33), (.86, .26), (1.08, .13), (1.24, -.02)]; trail = [(0, -.24), (.30, -.22), (.58, -.20), (.86, -.19), (1.06, -.20), (1.20, -.16)]
        for (d0, y0), (d1, y1), (e0, z0), (e1, z1) in zip(lead[:-1], lead[1:], trail[:-1], trail[1:]): a, b, c, d = at(d0, y0), at(d1, y1), at(e1, z1), at(e0, z0); T += [(a, b, c), (a, c, d)] if m > 0 else [(a, c, b), (a, d, c)]
    return np.array(T, np.float64)          # n x 3 x 3


class Skein:
    """n cranes in a V that fly ahead of us and keep their place in front of the camera, as if we followed them. keys: second, place of the leader in the picture (0 to 1, from the left and from the top), distance in m. wide, back: from one bird to the next in m; aside: how far their way points to the left of ours (degrees). scare: the second of the fright: one after the other they throw themselves to the left and are gone."""
    KEYS = ((-.5, .325, .275, 180.), (1., .335, .222, 168.), (2.2, .318, .172, 154.), (3.2, .290, .148, 140.), (3.8, .272, .215, 131.), (4.5, .258, .345, 122.), (5.4, .265, .425, 114.), (7.5, .30, .47, 110.))

    def __init__(s, flight, axes, n=11, seed=3, keys=KEYS, wide=2.9, back=5.0, aside=-9., pitch=7., scare=5.28):
        from scipy.interpolate import PchipInterpolator
        r = np.random.default_rng(seed); s.n, s.flight, s.axes, s.scare, s.aside, s.pitch = n, flight, axes, scare, np.radians(aside), np.radians(pitch); K = np.array(keys); s.k = PchipInterpolator(K[:, 0], K[:, 1:]); s.place, off = [], []
        for i in range(n): j = (i + 1) // 2 * (1 if i % 2 else -1); j = j if i < n - 2 else -((n - 2) // 2) - 1 - (i - n + 2); s.place.append((j * wide + r.normal(0, .38), -abs(j) * back + r.normal(0, .5), r.normal(0, .35))); off.append(abs(j))          # one arm is longer, as nearly always
        s.place = np.array(s.place); s.hz, s.phase, s.size, s.sway = r.uniform(2.35, 2.75, n), -.6 * np.array(off) + r.normal(0, .4, n), r.uniform(1.0, 1.14, n), r.uniform(0, 6.28, (n, 6)); s.wait = .02 + .30 * r.random(n)**1.3 + .014 * np.array(off)
        q = s.q = np.arange(0, 6, 1 / 240); s.turn = np.radians(-r.uniform(48, 112, n)); s.way = []; s.climb = np.radians(r.uniform(4, 26, n))          # where each one flees to: to the left, up, and it stays behind us
        for i in range(n): go = smooth(q / .8); v = r.uniform(24, 38) * smooth(q / .55); a = s.turn[i] * go; s.way.append(np.cumsum(np.c_[v * np.sin(a), v * (np.cos(a) - 1.) * .8, v * np.sin(s.climb[i])], 0) / 240)
        z = np.arange(-1.5, 9, 1 / 60); y = np.unwrap([np.arctan2(*axes(flight(t))[2][:2]) for t in z]); w = np.exp(-.5 * (np.arange(-60, 61) / 26.)**2); w /= w.sum(); s.zy, s.yaw = z, np.convolve(np.pad(y, 60, 'edge'), w, 'valid')

    def birds(s, t):
        """All triangles at the second t: n x faces x 3 corners x 3."""
        c = s.flight(t); r, u, f = s.axes(c); a, b, far = s.k(t); d = f + r * (2 * a - 1) * 18 / c['lens'] + u * (1 - 2 * b) * 18 / c['lens'] * 9 / 16; lead = np.array(c['pos']) + d / np.linalg.norm(d) * far; h0 = np.interp(t, s.zy, s.yaw) + s.aside; out = []
        for i in range(s.n):
            w = s.sway[i]; e = t - s.scare - s.wait[i]; h = h0 + .05 * np.sin(.9 * t + w[0]); F0, R0 = np.array([np.sin(h0), np.cos(h0), 0.]), np.array([np.cos(h0), -np.sin(h0), 0.]); x, y, z = s.place[i] + (.5 * np.sin(.8 * t + w[1]), .7 * np.sin(.6 * t + w[2]), .4 * np.sin(.9 * t + w[3])); p = lead + R0 * x + F0 * y + (0, 0, z + np.sin(s.pitch) * y); bank = .07 * np.sin(1.1 * t + w[4]); tilt = s.pitch; beat = 2 * np.pi * s.hz[i] * t + s.phase[i]; amp = np.radians(27) * (1 + .18 * np.sin(.8 * t + w[5])); wild = 0.
            if e > 0: m = [np.interp(e, s.q, s.way[i][:, k]) for k in range(3)]; p = p + R0 * m[0] + F0 * m[1] + (0, 0, m[2]); g = smooth(e / .8); h = h + s.turn[i] * g; bank += 1.05 * np.sin(np.pi * np.clip(e / 1.0, 0, 1))**2; wild = min(e / .10, 1.) * np.exp(-e / 2.); beat += 2 * np.pi * s.hz[i] * .75 * 1.5 * (1 - np.exp(-e / 1.5)); tilt = tilt + (s.climb[i] - tilt) * g
            amp = amp + np.radians(20) * wild; F = np.array([np.sin(h) * np.cos(tilt), np.cos(h) * np.cos(tilt), np.sin(tilt)]); R = np.array([np.cos(h), -np.sin(h), 0.]); U = np.cross(R, F); R, U = R * np.cos(bank) + U * np.sin(bank), U * np.cos(bank) - R * np.sin(bank)
            L = crane(beat, amp, .95) * s.size[i]; out.append(p + L[..., :1] * R + L[..., 1:2] * F + L[..., 2:] * U)
        return np.array(out)
