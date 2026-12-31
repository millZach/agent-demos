"""Measures of the cuttlefish at rest (head frame: X to the arms, Y left, Z up, metres). Plain numpy, used by the builders and by the pose."""
import numpy as np

S = 1.25                                         # size of the head, measured from the edge of the mantle at X0
X0 = -.088
EYE = np.array([.0245, .140, .0325])             # left eye, middle of the ball
EYE_R = .0455 * S
OUT = np.array([-.10, .93, .26]); OUT /= np.linalg.norm(OUT)      # looks sideways, a little up and back
# arms from the top (I) to the belly side (IV): angle, length, radius at the root, half width of the skin web in radii
PAIR = [(18, .535, .0405, 1.32), (57, .565, .0435, 1.34), (100, .590, .0455, 1.42), (148, .620, .0480, 1.62)]
RING = (.196, .078, .062, -.012)                 # x, half width, half height, z of the crown
SLOPE = .60
ML = 1.14                                        # length of the mantle


# every arm has a root of its own: a ridge from between the eyes to the crown. Three points and radii (left side)
RIDGE = np.array([[(.030, .0135, .0800, .0080), (.118, .0215, .0660, .0215), (.196, .0240, .0470, .0370)],
                  [(.058, .0480, .0730, .0090), (.132, .0590, .0480, .0250), (.2077, .0654, .0218, .0400)],
                  [(.112, .0930, .0080, .0130), (.158, .0850, -.0090, .0270), (.2098, .0768, -.0228, .0415)],
                  [(.080, .0420, -.0700, .0140), (.140, .0420, -.0680, .0300), (.2034, .0413, -.0646, .0440)]])
BEND = (.082, .225, .020)                        # between these x the head can bend down, neutral at this z


def bend(P, deg):
    """the front of the head with the crown bends down by deg (the eyes stay). P (n,3) at rest"""
    P = np.asarray(P, float)
    if abs(deg) < 1e-6:
        return P.copy()
    x0, x1, z0 = BEND
    g = np.linspace(x0, x1, 160)
    k = np.clip((g - x0) / (x1 - x0), 0, 1)
    b = np.radians(deg) * k * k * (3 - 2 * k)
    dx = g[1] - g[0]
    X = x0 + np.r_[0, np.cumsum((np.cos(b[1:]) + np.cos(b[:-1])) / 2 * dx)]
    Zc = z0 - np.r_[0, np.cumsum((np.sin(b[1:]) + np.sin(b[:-1])) / 2 * dx)]
    x = P[:, 0]
    B = np.interp(x, g, b)
    over = np.maximum(x - x1, 0)
    cx = np.where(x < x0, x, np.interp(x, g, X) + over * np.cos(b[-1]))
    cz = np.where(x < x0, z0, np.interp(x, g, Zc) - over * np.sin(b[-1]))
    h = P[:, 2] - z0
    return np.stack([cx + h * np.sin(B), P[:, 1], cz + h * np.cos(B)], 1)


def turn(D, deg):
    """directions at the crown after the bend"""
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    D = np.asarray(D, float)
    return np.stack([D[..., 0] * c + D[..., 2] * s, D[..., 1], -D[..., 0] * s + D[..., 2] * c], -1)


def taper(t):
    """thickness along an arm (0 root .. 1 tip): stays thick for long, then a fine tip"""
    t = np.clip(t, 0, 1)
    return (1 - t)**.92 * .95 * (1 + .10 * np.sin(np.pi * t)) + .05


def arms():
    """roots, directions, sucker sides, lengths, radii, webs; 0..3 left (I to IV), 4..7 right"""
    B, D, N, L, R, K = [], [], [], [], [], []
    for side in (1, -1):
        for ang, l, r, k in PAIR:
            a = np.radians(ang)
            y, z = side * np.sin(a), np.cos(a)
            b = np.array([RING[0] + .014 * abs(y), RING[1] * y, RING[2] * z + RING[3]])
            d = np.array([1, SLOPE * y, SLOPE * z]); d /= np.linalg.norm(d)
            n = np.array([0, -y, -z]); n -= d * (n @ d); n /= np.linalg.norm(n)      # the side with the suckers looks inwards
            B.append(b); D.append(d); N.append(n); L.append(l); R.append(r); K.append(k)
    return [np.array(q, float) for q in (B, D, N, L, R, K)]
