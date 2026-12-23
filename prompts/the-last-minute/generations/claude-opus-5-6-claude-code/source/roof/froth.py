"""Foam on the mouth and neck of the bottle, made of real bubbles of many sizes: assets/roof_froth.npz (processor only, half a minute). Bottle coordinates, metres."""
import sys, time; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute', '/root/work/lastminute/parts']
from common import *
import openvdb as vdb, roof
V = .00042; lo = np.array([-.031, -.031, .168]); hi = np.array([.031, .031, .322]); n = np.ceil((hi - lo) / V).astype(int); r = rng('froth', 1)
def add_blobs(E, P, R, k):
    """soft union: every blob adds exp(-k (distance - R))"""
    for p, q in zip(P, R):
        m = q + 5.0 / k; a = np.maximum(np.floor((p - m - lo) / V).astype(int), 0); b = np.minimum(np.ceil((p + m - lo) / V).astype(int) + 1, n)
        if (b <= a).any(): continue
        g = [((np.arange(a[i], b[i]) + .5) * V + lo[i] - p[i]) ** 2 for i in range(3)]; d = np.sqrt(g[0][:, None, None] + g[1][None, :, None] + g[2][None, None, :]) - q; E[a[0]:b[0], a[1]:b[1], a[2]:b[2]] += np.exp(-k * d)
def surface(F):
    g = vdb.FloatGrid(-1.0); g.copyFromArray(np.clip(F * 800, -1, 1).astype(np.float32), tolerance=1e-4); v, q = g.convertToQuads(0.0); return np.asarray(v, float) * V + lo + V * .5, np.asarray(q)[:, ::-1]
P, R = [], []
for i in range(46): a = r.uniform(0, 6.283); q = r.uniform(.0085, .0165); P.append((q * math.cos(a), q * math.sin(a), r.uniform(.2975, .3065) - (q - .0085) * .35)); R.append(r.uniform(.0028, .0058))
S = [(4.42, .098, .92), (5.02, .062, .66), (5.62, .034, .60), (3.72, .074, .80), (3.2, .030, .60), (.2, .084, .8), (.95, .040, .6), (1.65, .096, .8), (2.4, .046, .7), (6.15, .054, .62), (4.72, .022, .8)]
for i, (a0, L, s) in enumerate(S):
    u = 0.0; ph = r.uniform(0, 6.28)
    while u < L:
        k = u / L; a = a0 + .16 * math.sin(u * 60 + ph) * k + r.normal(0, .05); z = .299 - u; q = s * (.0040 - .0016 * k + (.0022 if L - u < .0055 else 0)) * r.uniform(.72, 1.22); rr = float(roof.outer_r(min(z, .288))) + q * .22; P.append((rr * math.cos(a), rr * math.sin(a), z)); R.append(q); u += q * .55
        if r.random() < .5: b = a + r.normal(0, .22); q2 = q * r.uniform(.35, .7); P.append((rr * math.cos(b), rr * math.sin(b), z + r.normal(0, .002))); R.append(q2)
# drips that hang free from the collar of foam at the mouth
for a, out_, L in ((4.62, .0030, .017), (5.35, .0036, .026), (3.95, .0034, .013), (6.05, .0030, .019), (.5, .0034, .022), (1.9, .0032, .015), (2.9, .0034, .024)):
    for u in np.linspace(0, 1, 26): q = .0021 * (1 - u) ** .8 + .00062 + (.00125 * math.exp(-((u - .97) / .085) ** 2)); rr = .0158 + out_ * min(1, u * 3) ** .6; P.append((rr * math.cos(a + .05 * u), rr * math.sin(a + .05 * u), .2985 - u * L)); R.append(q)
E = np.zeros(n, np.float32); add_blobs(E, np.array(P), np.array(R), 1500.); F = np.log(np.maximum(E, 1e-9)) / 1500.; v, q = surface(F); print('body', len(v))
# bubbles sit in the surface: few big ones, very many small ones
m = 420; k = r.choice(len(v), m); rad = .00050 * r.random(m) ** -.40; rad = np.minimum(rad, .0021); ce = np.array([0, 0, 1.0]); out = v[k] * np.array([1, 1, 0]); out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]; C = v[k] - out * (rad * .35)[:, None] + r.normal(0, .0002, (m, 3)); E2 = np.zeros(n, np.float32); add_blobs(E2, C, rad, 9000.); F = np.maximum(F, np.log(np.maximum(E2, 1e-9)) / 9000.)
v, q = surface(F); rr = np.hypot(v[:, 0], v[:, 1]); depth = rr - roof.outer_r(np.minimum(v[:, 2], .288)); print('with bubbles', len(v), len(q))
big = rad > .00085; np.savez('/root/work/lastminute/assets/roof_froth.npz', v=v.astype(np.float32), q=q.astype(np.int32), den=np.clip(.16 + depth / .0040, .12, 1).astype(np.float32), bc=C[big].astype(np.float32), br=rad[big].astype(np.float32)); print('saved, big bubbles', big.sum())
