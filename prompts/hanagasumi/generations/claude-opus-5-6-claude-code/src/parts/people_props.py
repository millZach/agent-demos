"""Things people hold and use, as plain numpy meshes. Every maker returns a list of (V, F, material, colour, uv or None, second colour or None) in its own frame."""
import math
import numpy as np
from people_fig import quads, superbox, tube3, unit, ss, drape
def lathe(R, Z, m=16, at=(0, 0, 0)): a = np.linspace(0, 2 * np.pi, m, endpoint=False); R = np.asarray(R, float); V = np.stack([np.outer(R, np.cos(a)), np.outer(R, np.sin(a)), np.repeat(np.asarray(Z, float)[:, None], m, 1)], -1).reshape(-1, 3) + np.array(at); return V, quads(len(R), m)
def uvc(V, s=1.0): return np.c_[np.arctan2(V[:, 1], V[:, 0]) / 6.283 * s, V[:, 2] * s, 0 * V[:, 0]]
def rod(P, r, m, mat, col, uv=True): V, F = tube3(P, r, m); n = len(P); return V, F, mat, col, np.c_[np.tile(np.linspace(0, .1, m), n), np.repeat(np.linspace(0, 1, n), m), np.zeros(n * m)], None
def bez(K, n): K = np.array(K, float); t = np.linspace(0, 1, n)[:, None]; return ((1 - t) ** 2 * K[0] + 2 * t * (1 - t) * K[1] + t * t * K[2]) if len(K) == 3 else (1 - t) ** 3 * K[0] + 3 * t * (1 - t) ** 2 * K[1] + 3 * t * t * (1 - t) * K[2] + t ** 3 * K[3]
def move(L, R=None, at=(0, 0, 0)): return [((v @ np.asarray(R).T if R is not None else v) + np.array(at), *q) for v, *q in L]

def umbrella(col='8e2b22', ring='d9ccb0', r=.56, lod=0):
    """Paper umbrella; origin at the grip, shaft along +Z."""
    n = {0: 40, 1: 30, 2: 14}[min(lod, 2)]; sub = 4 if lod < 2 else 1; m = n * sub; a = np.linspace(0, 2 * np.pi, m, endpoint=False); q = np.linspace(.03, 1, 12 if lod < 2 else 5); top = .90; sag = .006 * (1 - np.abs(np.sin(a * n / 2))) if lod < 2 else 0 * a; R, A = np.meshgrid(q, a, indexing='ij'); Z = top - .20 * R ** 1.18 - np.abs(sag)[None] * 1.6 * ss(.1, .5, R); V = np.stack([r * R * np.cos(A), r * R * np.sin(A), Z], -1); out = []
    C = np.where(((q[:, None] + 0 * a[None]) > .52) & ((q[:, None] + 0 * a[None]) < .80), 1.0, 0.0); out.append((V.reshape(-1, 3), quads(len(q), m), 'paper', col, np.c_[(A * n / 6.283).ravel(), R.ravel(), C.ravel()], ring)); out.append(rod([(0, 0, -.13), (0, 0, .4), (0, 0, top + .03)], .0085, 8, 'wood', '6b4a2c'))
    V, F = lathe([.001, .030, .034, .010, .001], [top + .035, top + .030, top - .012, top - .004, top - .004], 14); out.append((V, F, 'lacquer', '2a1712', None, None))
    if lod < 2:
        a = np.linspace(0, 2 * np.pi, n, endpoint=False); P0 = np.c_[.02 * np.cos(a), .02 * np.sin(a), np.full(n, top - .012)]; P1 = np.c_[r * .985 * np.cos(a), r * .985 * np.sin(a), np.full(n, top - .20 - .008)]; M = np.c_[r * .5 * np.cos(a), r * .5 * np.sin(a), np.full(n, top - .20 * .5 ** 1.18 - .007)]; B = np.c_[.022 * np.cos(a), .022 * np.sin(a), np.full(n, top - .24)]
        out.append(sticks(np.vstack([P0, M]), np.vstack([M, P1]), .0028, 'wood', 'a8875a')); out.append(sticks(B, M, .0024, 'wood', '9a7a4e')); V, F = lathe([.012, .025, .025, .012], [top - .26, top - .255, top - .225, top - .22], 12); out.append((V, F, 'wood', '5a3a22', None, None))
    return out
def sticks(A, B, r, mat, col, m=4):
    """Many thin straight sticks at once."""
    A, B = np.asarray(A, float), np.asarray(B, float); r = np.broadcast_to(np.asarray(r, float), (2, len(A))) if np.ndim(r) < 2 else np.asarray(r); T = unit(B - A); S = unit(np.cross(T, [.21, .13, .97])); U = np.cross(T, S); a = np.linspace(0, 2 * np.pi, m, endpoint=False); O = np.cos(a)[None, :, None] * S[:, None] + np.sin(a)[None, :, None] * U[:, None]; V = np.concatenate([A[:, None] + O * r[0][:, None, None], B[:, None] + O * r[1][:, None, None]], 1); i = np.arange(len(A))[:, None] * 2 * m + np.arange(m)[None]; j = np.arange(len(A))[:, None] * 2 * m + (np.arange(m)[None] + 1) % m
    return V.reshape(-1, 3), np.stack([i, j, j + m, i + m], -1).reshape(-1, 4), mat, col, None, None
def broom(rg):
    """Bamboo broom: origin at the upper grip, handle down -Z."""
    out = [rod([(0, 0, .28), (0, 0, -.3), (.004, 0, -.95)], .0115, 8, 'wood', 'a88c58')]; n = 120; a = rg.uniform(0, 6.283, n); q = np.sqrt(rg.uniform(0, 1, n)); A = np.c_[.012 * q * np.cos(a), .012 * q * np.sin(a), np.full(n, -.78)]; M = np.c_[.030 * q * np.cos(a), .030 * q * np.sin(a), np.full(n, -1.0)]; B = np.c_[.10 * q * np.cos(a) + .05 + rg.normal(0, .01, n), .055 * q * np.sin(a) + rg.normal(0, .01, n), -1.30 + rg.uniform(-.03, .05, n)]
    out += [sticks(A, M, .0026, 'straw', '8a6c42'), sticks(M, B, .0021, 'straw', '7d6038')]; V, F = lathe([.019, .021, .021, .019], [-.80, -.805, -.86, -.865], 12); out.append((V, F, 'straw', '4a3320', None, None)); return out
def basket(r=.23, h=.20, fill='greens', rg=None, lod=0, cords=True):
    """Woven basket hung by cords; origin at the hook, basket below."""
    rg = rg or np.random.default_rng(0); out = []; z = -.74 if cords else 0.0; m = 24 if lod < 2 else 10; t = np.linspace(0, 1, 7 if lod < 2 else 3); R = r * (.72 + .28 * t ** .7); V, F = lathe(np.r_[.01, R, r * 1.05, r * .97, R[::-1] * .94, .01], np.r_[z, z + h * t, z + h * 1.0, z + h * .98, z + h * t[::-1] + .012, z + .012], m); 
    if lod < 2: n = np.hypot(V[:, 0], V[:, 1]); w = 1 + .018 * np.sin(np.arctan2(V[:, 1], V[:, 0]) * 12 + np.round(V[:, 2] / .03) * np.pi); V[:, :2] *= w[:, None]
    out.append((V, F, 'straw', 'a07c48', np.c_[np.arctan2(V[:, 1], V[:, 0]) / 6.283 * 6, V[:, 2] * 4, 0 * n if lod < 2 else 0 * V[:, 0]], None))
    if cords:
        a = np.arange(4) * np.pi / 2 + .4; out.append(sticks(np.zeros((4, 3)), np.c_[r * np.cos(a), r * np.sin(a), np.full(4, z + h)], .0055, 'straw', '8d7748', 5 if lod < 2 else 3))
    n = {'greens': 26, 'daikon': 9, 'fish': 12, 'fruit': 30, 'cloth': 5}[fill] // (1 if lod < 2 else 3) + 1; q = np.sqrt(rg.uniform(0, .8, n)) * r * .85; a = rg.uniform(0, 6.283, n); C = np.c_[q * np.cos(a), q * np.sin(a), z + h * .75 + rg.uniform(0, .09, n) * (1 - q / r)]
    for i in range(n):
        d = 4 if lod < 2 else 3; cl = rg.uniform(.8, 1.15)
        if fill == 'fruit': V, F = superbox((0, 0, 0), (.036, .036, .033), d, 2); c = 'c8742a'
        elif fill == 'daikon': V, F = superbox((0, 0, 0), (.17, .030, .030), d + 1, 2.4); c = 'dcd6c4'; V[:, 1:] *= (1 - .5 * np.clip(V[:, :1] / .17, 0, 1))
        elif fill == 'fish': V, F = superbox((0, 0, 0), (.13, .016, .032), d + 1, 2.2); c = '7f8b92'
        elif fill == 'cloth': V, F = superbox((0, 0, 0), (.12, .08, .035), d + 1, 4); c = ['3b4c6e', '8a4a3a', 'c9bfa6', '5f7050', '6d4a63'][i % 5]
        else: V, F = superbox((0, 0, 0), (.085, .055, .040), d + 1, 2); V = V * (1 + .25 * np.sin(V[:, :1] * 130 + i) * np.sin(V[:, 1:2] * 170)); c = ['5d7a35', '6f8c3f', '4c6a30'][i % 3]
        y, p = rg.uniform(0, 6.283), rg.uniform(-.35, .35); cy, sy = math.cos(y), math.sin(y); V = np.c_[V[:, 0] * math.cos(p), V[:, 1], V[:, 2] - V[:, 0] * math.sin(p)]; V = np.c_[V[:, 0] * cy - V[:, 1] * sy, V[:, 0] * sy + V[:, 1] * cy, V[:, 2]] + C[i]; out.append((V, F, 'plain', c, None, None))
    return out
def pinwheel(): return [rod([(0, 0, -.14), (0, 0, .10), (0, 0, .26)], .0035, 6, 'wood', 'c0a068')]
def wheel(cols=('c23b2e', 'e3d3b0')):
    out = []
    for i in range(8):
        a = i * np.pi / 4; u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 4), indexing='ij'); r = .012 + .085 * u; an = a + v * .62 * (1 - .25 * u); V = np.stack([.028 * np.sin(np.pi * v) * u + .004, r * np.cos(an), r * np.sin(an)], -1).reshape(-1, 3); out.append((V, quads(5, 4, False), 'paper', cols[i % 2], None, None))
    V, F = superbox((.012, 0, 0), (.010, .010, .010), 4, 2); out.append((V, F, 'wood', '6b4a2c', None, None)); return out
def bowl(r=.065, h=.055, col='2b1a14', mat='lacquer'): t = np.linspace(0, 1, 7); V, F = lathe(np.r_[.001, r * np.sin(t * 1.45), r * .93 * np.sin(t[::-1] * 1.45), .001], np.r_[0, h * (1 - np.cos(t * 1.45)) / (1 - math.cos(1.45)), .006 + (h - .004) * (1 - np.cos(t[::-1] * 1.45)) / (1 - math.cos(1.45)), .006], 18); return [(V, F, mat, col, uvc(V), None)]
def flask(col='cfc6b2'): V, F = lathe([.001, .028, .036, .038, .032, .016, .012, .013, .018, .014, .010], [0, 0, .012, .045, .085, .115, .130, .145, .155, .155, .14], 16); return [(V, F, 'lacquer', col, uvc(V), None)]
def cup(col='d6cfbd', r=.022, h=.024): V, F = lathe([.001, r * .6, r * .9, r, r * .92, r * .75, .001], [0, 0, h * .5, h, h, h * .4, h * .35], 14); return [(V, F, 'lacquer', col, uvc(V), None)]
def kettle(): V, F = lathe([.001, .06, .078, .080, .070, .045, .030, .030, .012, .012, .001], [0, 0, .02, .05, .08, .100, .104, .108, .112, .124, .126], 20); h = np.linspace(0, np.pi, 11); return [(V, F, 'lacquer', '1d1b1a', uvc(V), None), rod(np.c_[.062 * np.cos(h), 0 * h, .095 + .085 * np.sin(h)], .0042, 6, 'lacquer', '1d1b1a'), rod([(.070, 0, .055), (.098, 0, .075), (.108, 0, .098)], np.array([.012, .009, .007]), 7, 'lacquer', '1d1b1a')]
def staff(L=1.75): V, F = tube3(np.c_[0 * np.linspace(0, 6.283, 16), .045 * np.sin(np.linspace(0, 6.283, 16)), L + .05 - .052 * np.cos(np.linspace(0, 6.283, 16))], .004, 5, (1, 0, 0)); return [rod([(0, 0, 0), (0, 0, L * .5), (0, 0, L)], .012, 8, 'wood', '5a3d26'), (V, F, 'lacquer', '8a6a30', None, None)]
def bundle(col='4d6a58', r=.15, pat='seigaiha', col2='b8bfa8'):
    """Things tied up in a square cloth."""
    V, F = superbox((0, 0, 0), (r, r * .85, r * .62), 10, 2.8); n = unit(V); V = V + n * (.010 * np.sin(np.arctan2(V[:, 1], V[:, 0]) * 7 + V[:, 2] * 30) * ss(-.3, .8, n[:, 2]))[:, None]; V[:, 2] += r * .55 * np.exp(-(np.hypot(V[:, 0], V[:, 1]) / (r * .3)) ** 2) * (V[:, 2] > 0); out = [(V, F, pat, col, V.copy(), col2)]
    for sg in (-1, 1): v, f = superbox((0, 0, 0), (.055, .022, .012), 5, 2.6); v[:, 2] += .9 * v[:, 0] ** 2 * 6; out.append((v + (sg * .050, sg * .01, r * 1.05), f, pat, col, v.copy(), col2))
    return out
def parcel(col='7a5a38', s=(.17, .11, .10)): V, F = superbox((0, 0, 0), s, 4, 14); return [(V, F, 'wood', col, V.copy(), None), rod([(s[0] * 1.01, 0, -s[2]), (s[0] * 1.01, 0, s[2] * 1.02), (0, 0, s[2] * 1.03), (-s[0] * 1.01, 0, s[2] * 1.02), (-s[0] * 1.01, 0, -s[2])], .004, 5, 'straw', 'a68e58')]
def fan(col='b8402f', col2='e6d4a8', open_=130, r=.21):
    """Folding fan; origin at the rivet, opening round +X in the XY plane."""
    n = 16; a = np.radians(np.linspace(-open_ / 2, open_ / 2, 2 * n + 1)); q = np.array([.36, .5, .66, .82, 1.0]) * r; Rr, A = np.meshgrid(q, a, indexing='ij'); Z = .0035 * np.where(np.arange(2 * n + 1) % 2, 1, -1)[None] * (Rr / r); V = np.stack([Rr * np.cos(A), Rr * np.sin(A), Z], -1).reshape(-1, 3); g = np.clip((Rr / r - .36) / .64, 0, 1); out = [(V, quads(len(q), 2 * n + 1, False), 'paper', col, np.c_[A.ravel() * 0, Rr.ravel() / r, (g > .62).ravel() * 1.0], col2)]
    b = a[::2]; out.append(sticks(np.zeros((len(b), 3)), np.c_[r * .97 * np.cos(b), r * .97 * np.sin(b), 0 * b], .0022, 'wood', 'caa56a')); return out
def shamisen():
    """Origin at the middle of the body, neck along +X, skin side +Z."""
    out = []; V, F = superbox((0, 0, 0), (.098, .090, .044), 9, 7); out.append((V, F, 'lacquer', '5a2418', V.copy(), None))
    for z in (.0452, -.0452): V, F = superbox((0, 0, z), (.090, .082, .0012), 7, 8); out.append((V, F, 'plain', 'e2d8c2', None, None))
    V, F = superbox((.40, 0, .034), (.36, .0135, .011), 5, 8); out.append((V, F, 'lacquer', '3a1a12', None, None)); P = np.c_[np.linspace(.75, .86, 6), 0 * np.arange(6), .034 - .06 * np.linspace(0, 1, 6) ** 1.8]; out.append(rod(P, np.array([.012, .014, .015, .014, .012, .008]), 8, 'lacquer', '3a1a12'))
    out.append(sticks([(.77, -.05, .03), (.795, .05, .026), (.82, -.05, .018)], [(.77, .02, .03), (.795, -.02, .026), (.82, .02, .018)], .0055, 'wood', '1d1512', 6)); y = np.array([-.006, 0, .006]); out.append(sticks(np.c_[np.full(3, -.088), y, np.full(3, .050)], np.c_[np.full(3, .77), y * .8, np.full(3, .050)], .0010, 'paper', 'd8cfa8', 3)); V, F = superbox((-.055, 0, .050), (.006, .018, .004), 3, 5); out.append((V, F, 'wood', 'b08850', None, None)); return out
def plectrum(): V = np.array([(0, -.010, -.004), (0, .010, -.004), (.10, .014, -.003), (.17, .048, -.001), (.17, -.048, -.001), (.10, -.014, -.003)], float); W = V.copy(); W[:, 2] *= -1; return [(np.vstack([V, W]), np.array([(5, 4, 3, 2), (0, 5, 2, 1), (8, 9, 10, 11), (7, 8, 11, 6), (0, 1, 7, 6), (1, 2, 8, 7), (2, 3, 9, 8), (3, 4, 10, 9), (4, 5, 11, 10), (5, 0, 6, 11)]), 'lacquer', 'd9cba6', None, None)]
def rice_ball(): V, F = superbox((0, 0, 0), (.036, .036, .016), 7, 2.6); a = np.arctan2(V[:, 1], V[:, 0]); r = 1 + .16 * np.cos(3 * a - np.pi / 2); V[:, :2] *= r[:, None]; W, G = superbox((0, -.020, 0), (.015, .019, .0172), 4, 6); return [(V, F, 'plain', 'e8e4d8', None, None), (W, G, 'plain', '1a2018', None, None)]
def dango():
    out = [rod([(-.03, 0, 0), (.05, 0, 0), (.14, 0, 0)], .0016, 4, 'wood', 'd0b078')]
    for x, c in ((.05, 'd98a9a'), (.083, 'ece6d4'), (.116, '93a860')): V, F = superbox((x, 0, 0), (.017, .016, .016), 5, 2); out.append((V, F, 'plain', c, None, None))
    return out
def plate(col='53313a', r=.075): V, F = lathe([.001, r * .7, r, r * .97, r * .68, .001], [0, 0, .012, .014, .004, .004], 20); return [(V, F, 'lacquer', col, uvc(V), None)]
def lunchbox(rg, open_=True, tiers=1, col='17110f', in_='8c1f18'):
    """Lacquer box, 22 cm square, with food in four parts when open."""
    out = []; s, h, z = .11, .058, 0.0
    for k in range(tiers):
        for x, y, w, d in ((-s, 0, .006, s), (s, 0, .006, s), (0, -s, s, .006), (0, s, s, .006)): V, F = superbox((x, y, z + h / 2), (w, d, h / 2 - .0012), 3, 14); out.append((V, F, 'lacquer', col, None, None))
        V, F = superbox((0, 0, z + .006), (s, s, .005), 3, 14); out.append((V, F, 'lacquer', in_ if k == tiers - 1 else col, None, None)); z += h
    if not open_: V, F = superbox((0, 0, z + .006), (s * 1.01, s * 1.01, .008), 5, 12); return out + [(V, F, 'lacquer', col, None, None)]
    z -= h; out += [(*superbox((0, 0, z + h * .45), (.002, s, h * .35), 3, 10), 'lacquer', in_, None, None), (*superbox((0, 0, z + h * .45), (s, .002, h * .35), 3, 10), 'lacquer', in_, None, None)]
    for qx, qy, kind in ((-1, -1, 'rice'), (1, -1, 'egg'), (-1, 1, 'veg'), (1, 1, 'pink')):
        for i in range(3):
            for j in range(3):
                p = np.array([qx * s / 2 + (i - 1) * .031, qy * s / 2 + (j - 1) * .031, z + .034 + rg.uniform(-.002, .004)])
                if kind == 'rice': V, F = superbox(p, (.0165, .0165, .015), 4, 2.6); c = 'e9e4d6'
                elif kind == 'egg': V, F = superbox(p, (.0145, .0155, .016), 4, 6); c = 'd9a63c'
                elif kind == 'veg': V, F = superbox(p, (.013, .017, .012), 4, 2.4); c = ['4f6d33', 'b5552a', '7d8f45'][(i + j) % 3]
                else: V, F = superbox(p, (.015, .013, .013), 4, 3); c = ['d38a94', 'e6d9cf'][(i + j) % 2]
                out.append((V, F, 'plain', c, None, None))
    return out
def cloth(w=3.6, d=2.7, rg=None, seed=0):
    """Red felt picnic cloth lying on grass, with soft creases and slightly lifted edges."""
    rg = rg or np.random.default_rng(seed); x, y = np.linspace(-w / 2, w / 2, 91), np.linspace(-d / 2, d / 2, 69); X, Y = np.meshgrid(x, y); Z = .016 + 0 * X
    for i in range(3): c = (i - 1) * w / 3 + .02 * np.sin(Y * 3 + i); Z += .0085 * np.exp(-np.abs(X - c) / .016)       # creases from folding
    Z += .007 * np.exp(-np.abs(Y - .03 * np.sin(X * 2)) / .016)
    for i in range(16): a, p, q, L = rg.uniform(0, 3.14), rg.uniform(-w / 2, w / 2), rg.uniform(-d / 2, d / 2), rg.uniform(.15, .5); u, v = (X - p) * np.cos(a) + (Y - q) * np.sin(a), -(X - p) * np.sin(a) + (Y - q) * np.cos(a); Z += rg.uniform(.008, .020) * np.exp(-(v / .030) ** 2 - (u / L) ** 2)
    e = np.minimum(w / 2 - np.abs(X), d / 2 - np.abs(Y)); Z += .010 * np.exp(-e / .05) * (.5 + .5 * np.sin(X * 7 + Y * 9)) - .012 * np.exp(-e / .015); X = X + .012 * np.sin(Y * 5 + 1) * (np.abs(X) / w * 2) ** 4; Y = Y + .012 * np.sin(X * 4) * (np.abs(Y) / d * 2) ** 4; V = np.stack([X, Y, Z], -1).reshape(-1, 3); F = quads(len(y), len(x), False); W = V.copy(); W[:, 2] -= .006
    return V, F, np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()]
def bench(L=1.5):
    out = []; V, F = superbox((0, 0, .395), (.24, L / 2, .022), 4, 12); out.append((V, F, 'wood', '6d5136', V[:, [1, 0, 2]] * 1.0, None))
    for y in (-L * .4, L * .4):
        for x in (-.18, .18): V, F = superbox((x, y, .19), (.024, .024, .19), 3, 12); out.append((V, F, 'wood', '5d452e', V[:, [2, 0, 1]], None))
        V, F = superbox((0, y, .15), (.17, .014, .020), 3, 12); out.append((V, F, 'wood', '5d452e', None, None))
    x = np.r_[np.linspace(-.27, .27, 22)]; y = np.linspace(-L * .43, L * .43, 30); X, Y = np.meshgrid(x, y); Z = .422 - np.clip(np.abs(X) - .235, 0, 1) * 3.2 + .003 * np.sin(Y * 9 + X * 14); Z = np.where(np.abs(X) > .25, np.maximum(Z, .30), Z); V = np.stack([np.clip(X, -.252, .252), Y, Z], -1).reshape(-1, 3); out.append((V, quads(len(y), len(x), False), 'plain', '8f2a20', None, None)); return out
def spear(L=2.5): V, F = lathe([.013, .024, .026, .020, .001], [L, L + .02, L + .10, L + .20, L + .26], 10); return [rod([(0, 0, 0), (0, 0, L * .5), (0, 0, L)], .0145, 8, 'lacquer', '3b1712'), (V, F, 'plain', '1d1c1e', None, None)]
def tuft(rg, n=26, h=.22):
    """Rice seedlings."""
    a, q = rg.uniform(0, 6.283, n), rg.uniform(0, 1, n); A = np.c_[.012 * q * np.cos(a), .012 * q * np.sin(a), 0 * a]; B = np.c_[.07 * q * np.cos(a), .07 * q * np.sin(a), h * rg.uniform(.7, 1.1, n)]; v, f, *_ = sticks(A, B, np.stack([np.full(n, .0026), np.full(n, .0006)]), 'plain', '7f9f3e', 3); return [(v, f, 'plain', '7f9f3e', None, None)]
def fish(L=.34):
    """A carp-like fish along +X, nose forward."""
    t = np.linspace(0, 1, 14); m = 12; a = np.linspace(0, 2 * np.pi, m, endpoint=False); h = L * .15 * np.sin(np.pi * t ** .72) ** .8 + .003; w = h * .55; x = L * (.5 - t * .86); V = np.stack([np.repeat(x[:, None], m, 1), w[:, None] * np.cos(a), h[:, None] * np.sin(a)], -1).reshape(-1, 3); out = [(V, quads(14, m), 'lacquer', '8f8a78', None, None)]; b = -L * .36
    T = np.array([(b + .01, 0, .012), (b + .01, 0, -.012), (b - L * .20, .003, -L * .16), (b - L * .12, 0, 0), (b - L * .20, .003, L * .17)]); T = np.vstack([T, (T[0] + T[4]) / 2 + (-.004, 0, .004)]); out.append((T, np.array([(0, 1, 2, 3), (0, 3, 4, 5)]), 'lacquer', '6d6452', None, None)); D = np.array([(L * .08, 0, L * .13), (-L * .15, 0, L * .12), (-L * .17, 0, L * .19), (L * .02, 0, L * .22)]); out.append((D, np.array([(0, 1, 2, 3)]), 'lacquer', '6d6452', None, None)); return out
def duck(rg, hen=False):
    """Mallard floating at the water line z = 0, facing +X."""
    t = np.linspace(0, 1, 13); m = 12; a = np.linspace(0, 2 * np.pi, m, endpoint=False); x = -.17 + .33 * t; w = .078 * np.sin(np.pi * np.clip(t * .93 + .035, 0, 1)) ** .62; z = .030 + .050 * np.clip(.25 - t, 0, 1) * 2.4 + .01 * t; h = .064 * np.sin(np.pi * np.clip(t * .93 + .035, 0, 1)) ** .7; V = np.stack([np.repeat(x[:, None], m, 1), w[:, None] * np.cos(a), z[:, None] + h[:, None] * np.sin(a)], -1).reshape(-1, 3); body, head, bill = ('7d6243', '6d5538', '8a6a2c') if hen else ('9a958a', '1f3f34', 'b08c30'); out = [(V, quads(13, m), 'plain', body, None, None)]
    V, F = tube3(np.array([(.105, 0, .055), (.135, 0, .095), (.140, 0, .130), (.150, 0, .150)]), np.array([.036, .025, .023, .020]), 10); out.append((V, F, 'plain', head if hen else '6a4634', None, None)); V, F = superbox((.158, 0, .152), (.036, .026, .026), 7, 2); out.append((V, F, 'plain', head, None, None)); V, F = superbox((.207, 0, .143), (.028, .012, .006), 4, 3); out.append((V, F, 'plain', bill, None, None))
    for sg in (-1, 1): V, F = superbox((-.02, sg * .062, .055), (.115, .020, .036), 6, 2.2); V[:, 2] += .10 * np.clip(-V[:, 0] - .05, 0, 1); out.append((V, F, 'plain', '55432e' if hen else '7b7468', None, None))
    V, F = superbox((-.185, 0, .082), (.040, .026, .010), 4, 2.4); out.append((V, F, 'plain', '3a3128' if hen else '1b1a1a', None, None)); return out
def paddle(L=3.7): V, F = superbox((-.92, 0, 0), (1.12, .060, .013), 9, 5); V[:, 2] -= .055 * np.clip(-V[:, 0] - .3, 0, 9) ** 1.7; W, G = superbox((.76, 0, .026), (1.14, .023, .020), 9, 6); return [(V, F, 'wood', '6f5638', V.copy(), None), (W, G, 'wood', '7c6242', W.copy(), None), (*superbox((1.80, 0, .05), (.020, .016, .055), 4, 4), 'wood', '5d472e', None, None)] + [(*superbox((x, 0, .013), (.030, .064, .037), 4, 5), 'straw', '9a8455', None, None) for x in (-.24, .06)]
