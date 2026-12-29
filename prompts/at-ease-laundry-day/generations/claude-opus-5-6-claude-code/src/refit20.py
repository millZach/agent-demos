"""Camera 19.3 to 22.6: keeps Astra's positions, but turns and zooms so that the falling sock and the rising finger fill the picture together.
Writes flow/camera_clip.json (whole film, only samples inside 19.4..22.6 changed). python3 refit20.py"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from curve import Curve
R = os.environ.get('ATEASE', '/work/atease')
import heron_move
C = json.load(open(R + '/flow/camera.json')); T = np.array([c['t'] for c in C]); A = np.array([[*c['pos'], *c['target'], c['lens']] for c in C])
S0 = Curve(T, A)
d = np.load(R + '/sock/flight.npz'); red = Curve(d['T'], d['P'].astype(float).mean(1))
tip = lambda t: np.array(heron_move.tip(t))[:3, 3]
def axes(f):
    f = f / np.linalg.norm(f); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); return r, np.cross(r, f), f
def px(Q, p, f, l):
    r, u, f = axes(f); L = Q - p; z = L @ f; k = l / 36 * 2560
    return np.array([1280 + L @ r / z * k, 720 - L @ u / z * k])
def aim(Q, p, l, want, f):
    """Direction that puts Q at the wanted place of the picture."""
    for _ in range(60):
        r, u, f = axes(f); e = (px(Q, p, f, l) - want) / (l / 36 * 2560)
        f = f + r * e[0] * .8 - u * e[1] * .8
        if np.abs(e).max() < 1e-7: break
    return f / np.linalg.norm(f)
RIM = np.array([-20.2, -24.6, 8.9])
# second, sock at (x, y) of 2560x1440, lens
KEYS = {'a': [(19.75, (1290, 640), 53.), (20.1, (1290, 480), 36.), (20.45, (1290, 280), 23.), (20.8, (1290, 190), 18.3), (21.2, (1330, 215), 18.3), (21.6, (1440, 340), 19.4), (21.95, (1570, 480), 21.3), (22.2, (1680, 565), 22.6)],
        'b': [(19.7, (1290, 600), 50.), (20.05, (1290, 440), 35.), (20.4, (1290, 305), 24.5), (20.8, (1290, 205), 18.6), (21.2, (1330, 215), 18.3), (21.6, (1440, 340), 19.4), (21.95, (1570, 480), 21.3), (22.2, (1680, 565), 22.6)],
        'c': [(19.6, (1290, 560), 50.), (20.0, (1290, 420), 34.), (20.4, (1290, 330), 24.5), (20.8, (1290, 225), 19.2), (21.2, (1330, 225), 18.5), (21.6, (1440, 340), 19.4), (21.95, (1570, 480), 21.3), (22.2, (1680, 565), 22.6)],
        'e': [(19.5, (1290, 520), 46.), (19.9, (1290, 390), 30.), (20.3, (1290, 300), 22.), (20.75, (1290, 215), 18.7), (21.2, (1330, 215), 18.3), (21.6, (1440, 340), 19.4), (21.95, (1570, 480), 21.3), (22.2, (1680, 565), 22.6)],
        'f': [(19.4, (1290, 470), 42.), (19.85, (1290, 350), 27.5), (20.3, (1290, 285), 21.2), (20.75, (1290, 220), 18.7), (21.2, (1330, 215), 18.3), (21.6, (1440, 340), 19.4), (21.95, (1570, 480), 21.3), (22.2, (1680, 565), 22.6)],
        'd': [(19.5, (1290, 520), 50.), (19.95, (1290, 390), 33.), (20.4, (1290, 345), 24.0), (20.8, (1290, 240), 19.6), (21.2, (1330, 230), 18.7), (21.6, (1440, 340), 19.4), (21.95, (1570, 480), 21.3), (22.2, (1680, 565), 22.6)]}
KEY = KEYS[sys.argv[1] if len(sys.argv) > 1 else 'e']
t_, v_ = [], []
for t, w, lens in KEY:
    q = S0(t); p, f = q[:3], q[3:6] - q[:3]
    D = np.linalg.norm(f)
    g = aim(red(t), p, lens, np.array(w, float), f)
    t_.append(t); v_.append([*(p + g * D), lens])
    print(f'{t:.2f} lens {lens:.1f} (was {q[6]:.1f}) rim of the tower at {px(RIM, p, g, lens).round()} fingertip {px(tip(t), p, g, lens).round()} turned by {np.degrees(np.arccos(np.clip(g @ axes(f)[2], -1, 1))):.1f} degrees')
out = (T < KEY[0][0] - .25) | (T > 22.45)
k = np.r_[T[out], t_]; o = np.argsort(k)
N = Curve(k[o], np.concatenate([A[out][:, 3:], np.array(v_)])[o])(T)
B = A.copy(); inn = (T > 19.0) & (T < 22.9); B[inn, 3:] = N[inn]
# the hold 22.4 to 24.2 never stops completely: a slow push of 16 cm towards the pad, the sock keeps its place in the picture; undone in the pull back
def s5(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1); return x ** 3 * (10 - 15 * x + 6 * x * x)
PUSH = .16 * np.array([-.50, .80, .20]) / np.linalg.norm([-.50, .80, .20])
for i in np.where((T > 22.3) & (T < 25.4))[0]:
    m = s5(22.3, 24.2, T[i]) * (1 - s5(24.15, 25.4, T[i])); p0, g0, l = B[i, :3].copy(), B[i, 3:6] - B[i, :3], B[i, 6]
    Q = red(T[i]) if T[i] < 23.5 else red(23.5)
    if T[i] > 24.2: Q = np.array(tip(T[i])) + red(23.5) - tip(23.5)
    p1 = p0 + PUSH * m; D = np.linalg.norm(g0)
    B[i, :3] = p1; B[i, 3:6] = p1 + aim(Q, p1, l, px(Q, p0, g0, l), g0) * D
# Astra, 2026-12-26: see the black fingertip resting before it tears loose: 3.3 degrees further down and 1.3 mm wider from 20.6 to 20.8
for i in np.where((T > 19.7) & (T < 21.9))[0]:
    m = s5(19.7, 20.6, T[i]) * (1 - s5(20.8, 21.9, T[i])); g0 = B[i, 3:6] - B[i, :3]; D = np.linalg.norm(g0); _, u, f = axes(g0); q = np.radians(3.3 * m)
    B[i, 3:6] = B[i, :3] + (f * np.cos(q) - u * np.sin(q)) * D; B[i, 6] -= 1.3 * m
S = Curve(T, B)
for a, c in zip(C, B): a['pos'], a['target'], a['lens'] = c[:3].round(6).tolist(), c[3:6].round(5).tolist(), round(float(c[6]), 4)
json.dump(C, open(R + '/flow/camera_clip.json', 'w'))
g = np.arange(19, 25.6, 1 / 240)
def turn(S):
    q = S(g); f = q[:, 3:6] - q[:, :3]; f /= np.linalg.norm(f, axis=1, keepdims=True)
    return np.degrees(np.arccos(np.clip((f[1:] * f[:-1]).sum(1), -1, 1))) * 240
a, b = turn(S0), turn(S)
print('fastest turn before', a.max().round(1), 'now', b.max().round(1), 'at', g[b.argmax()].round(2), 'jerkiest step', np.abs(np.diff(b)).max().round(3), 'before', np.abs(np.diff(a)).max().round(3))
for t in np.r_[np.arange(19.6, 20.5, .3), np.arange(20.5, 21.1, .0833), np.arange(21.2, 22.8, .3), 23.5, 24.2]:
    q = S(t); G = np.array([px(x, q[:3], q[3:6] - q[:3], q[6]) for x in d['P'][int(round((t - d['T'][0]) * 60))].astype(float)])
    print(f'{t:.2f} lens {q[6]:.1f} sock at {G.mean(0).round()} size {np.ptp(G, axis=0).round()} finger {px(tip(t), q[:3], q[3:6] - q[:3], q[6]).round()} rim {px(RIM, q[:3], q[3:6] - q[:3], q[6]).round()} far {np.linalg.norm(red(t) - q[:3]):.1f}')
