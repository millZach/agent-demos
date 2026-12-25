"""Meshes of the long twig model. build_long.py [layer ...] -> film/spine/mesh/<layer>.npz (v, t, n). Layers: neuron axon far glia er mito microtubules synapse"""
import sys, os, time; want = set(sys.argv[1:]); from model import *; from scipy.interpolate import CubicSpline
O = '/root/work/insideyou/film/spine/mesh'; os.makedirs(O, exist_ok=True); t0 = time.time()
def go(k): return not want or k in want
def save(name, v, t, n, **k): np.savez(f'{O}/{name}.npz', v=v.astype('f4'), t=t.astype('i4'), n=n.astype('f4')); print(f'{time.time() - t0:.0f} s', report(name, v, t), k, flush=True)
E3 = [(0, -X), (0, X)]
if go('neuron'):
    lo, hi = (-X - .5, -20, -20.5), (X + .5, 20, z0 + .6); v, t = surface(neuron, lo, hi, .085, 900000, 50, VO=sparse(neuron, lo, hi, .085)); print('neuron', len(t), v.min(0), v.max(0), time.time() - t0, flush=True)
    for a, at in E3: v, t = clip(v, t, a, at, np.sign(at))
    V, F, N, b = wall(v, t, neuron, WALL, E3); save('neuron_membrane', V, F, N, thin=b); save('neuron_cytosol', *filling(v, t, neuron, WALL + .008, E3, .05))
if go('hero'):
    lo, hi = (-6, -6, 4.6), (6, 6, z0 + .6); v, t = surface(hero, lo, hi, .045, 330000, 20, VO=sparse(hero, lo, hi, .045)); v, t = clip(v, t, 2, LEDGE, -1); L = labels(len(v), t)[t[:, 0]]; k = np.argmax([v[t[L == i]].reshape(-1, 3)[:, 2].max() if (L == i).any() else -99 for i in range(L.max() + 1)]); v, t = clean(v, t[L == k]); E = [(2, LEDGE)]
    print('hero', len(t), v.min(0), v.max(0), flush=True); V, F, N, b = wall(v, t, hero, WALL, E); save('hero_membrane', V, F, N, thin=b); save('hero_cytosol', *filling(v, t, hero, WALL + .008, E, .0))
if go('axon'):
    E = [(1, -16.0), (1, 16.0)]; lo, hi = (-6.5, -16.6, z0 - 3.2), (5, 16.6, z0 + 7); v, t = surface(fibre, lo, hi, .055, 330000, 20, VO=sparse(fibre, lo, hi, .055))
    for a, at in E: v, t = clip(v, t, a, at, np.sign(at))
    V, F, N, b = wall(v, t, fibre, WALL, E); save('axon_membrane', V, F, N, thin=b); save('axon_cytosol', *filling(v, t, fibre, WALL + .008, E, .05))
def sweep(S, f, sides, step):
    """Mesh along a tube path, laid exactly on the field f."""
    p = np.vstack([S[:, :3], S[-1:, 4:7]]); r = np.r_[S[:, 3], S[-1, 7]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; k = np.arange(0, s[-1], step); c = np.stack([CubicSpline(s, p[:, i])(k) for i in range(3)], 1); r = np.interp(k, s, r)
    T = unit(np.gradient(c, axis=0)); a = unit(np.cross(T, [.03, .02, 1.])); b = np.cross(T, a); g = np.linspace(0, 2 * np.pi, sides, endpoint=False); v = (c[:, None] + r[:, None, None] * (np.cos(g)[None, :, None] * a[:, None] + np.sin(g)[None, :, None] * b[:, None])).reshape(-1, 3)
    i = np.arange(len(c) - 1)[:, None] * sides; j = np.arange(sides)[None]; A, B, C, D = i + j, i + (j + 1) % sides, i + sides + (j + 1) % sides, i + sides + j; t = np.vstack([np.stack([A, C, B], -1).reshape(-1, 3), np.stack([A, D, C], -1).reshape(-1, 3)])
    v = snap(f, v, 4, .25); n = unit(grad(f, v)); m = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); t = t if (m * n[t[:, 0]]).sum() > 0 else t[:, ::-1]
    e = [np.arange(sides), np.arange(sides) + len(v) - sides]; q = len(v); v = np.vstack([v, v[e[0]].mean(0), v[e[1]].mean(0)]); n = np.vstack([n, n[:2]]); return v, np.vstack([t] + [np.c_[x, np.roll(x, -1), np.full(sides, q + i)] for i, x in enumerate(e)]), n
if go('far'):
    A = fib[0]; A = A[A[:, 5] < -15.2]; B = fib[1]; B = B[B[:, 1] > 15.2]; a, b = sweep(A, fibre_raw, 40, .16), sweep(B, fibre_raw, 40, .16); save('axon_far', np.vstack([a[0], b[0]]), np.vstack([a[1], b[1] + len(a[0])]), np.vstack([a[2], b[2]]))
if go('far') or go('arm'):
    S = STEM; k = np.argmin(np.abs(S[:, 1] - 150)); a = S[:k + 6]; f2 = lambda P: Tubes([S], 1.1)(P) + rough(P, 1.1, 7.0, 44) + rough(P, .5, 3.4, 45) + rough(P, .35, 2.0, 36); back_ = sweep(a, f2, 56, .9); y1 = S[k, 1]; lo, hi = (-150, 0, 3), (-10.4, y1, 75); print('arm', flush=True)
    v, t = surface(arm_far, lo, hi, .30, 260000, None, VO=sparse(arm_far, lo, hi, .30, 20, 2.0)); n = unit(grad(arm_far, v)); way = lambda v, t, n: t if (np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) * n[t[:, 0]]).sum() > 0 else t[:, ::-1]; t = way(v, t, n); back_ = (back_[0], way(*back_), back_[2]); save('glia_far', np.vstack([v, back_[0]]), np.vstack([t, back_[1] + len(v)]), np.vstack([n, back_[2]]))
if go('glia'):
    E = [(0, -11.2)]; lo, hi = (-11.8, -9.6, 5), (7.6, 9.6, z0 + 6.5); A, I = shell(glia, lo, hi, .075, 200000, WALL, E); save('glia_membrane', *A); save('glia_cytosol', *filling(*I, glia, .008, E, .04))
if go('er'):
    lo, hi = (-X + .8, -19, -19.5), (X - .8, 19, z0); V, o = sparse(er, lo, hi, .10, 16); V = tidy(V, .10, 1.0, .012); a, s = surface(er, lo, hi, .10, 330000, None, VO=(V, o)); g = lambda P: er(P) + WALL_ER; b, u = surface(g, lo, hi, .10, 270000, None, VO=(tidy(V + WALL_ER, .10, .006, .012), o)); n = unit(grad(er, b)); print('er', len(s), len(u), flush=True)
    save('er_membrane', np.vstack([a, b]), np.vstack([s, u[:, ::-1] + len(a)]), np.vstack([unit(grad(er, a)), -n])); save('er_lumen', b - n * .008, u, n)
if go('heroer'):
    lo, hi = (-3.25, -4.4, 5.2), (4.0, 3.2, z0); f = lambda P: np.maximum(er(P), LEDGE - P[:, 2]); A, I = shell(f, lo, hi, .05, 90000, WALL_ER); save('hero_er_membrane', *A); save('hero_er_lumen', *filling(*I, f, .008))
if go('mito'):
    lo, hi = tuple(bc + (-2.2, -.2, -.8)), tuple(bc + (1.8, 5.6, 2.8)); v, t = surface(mito, lo, hi, .045, 60000, .5); V, F, N, b = wall(v, t, mito, WALL_MITO); save('mito_outer', V, F, N); W, I = shell(mito_in, lo, hi, .035, 120000, .055, (), .3, .9); save('mito_inner', *W); save('mito_matrix', *filling(*I, mito_in, .008))
if go('microtubules'):
    V, F, N = [], [], []; o = 0; S = 26; K = 200; x1 = X - 1.3
    for p, ph in MT:
        s = np.linspace(-x1, x1, K); yz = CubicSpline(p[:, 0], p[:, 1:])(s); a = np.linspace(0, 2 * np.pi, S, endpoint=False) + ph; ro = np.where(np.arange(S) % 2 == 0, .125, .109); ri = np.where(np.arange(S) % 2 == 0, .078, .086); tw = s[:, None] * .1
        for r, sg in ((ro, 1), (ri, -1)): an = a[None] + tw; V.append(np.stack([np.repeat(s[:, None], S, 1), yz[:, :1] + r * np.cos(an), yz[:, 1:] + r * np.sin(an)], -1).reshape(-1, 3)); N.append(sg * np.stack([0 * an, np.cos(an), np.sin(an)], -1).reshape(-1, 3))
        i, j = np.meshgrid(np.arange(K - 1), np.arange(S), indexing='ij'); A_ = (i * S + j).ravel(); B_ = (i * S + (j + 1) % S).ravel(); f = np.vstack([np.c_[A_, B_, B_ + S], np.c_[A_, B_ + S, A_ + S]]); M = K * S; F += [f[:, ::-1] + o, f + o + M]; e = np.arange(S); g = (e + 1) % S; l = M - S
        F += [np.vstack([np.c_[e, g + M, g], np.c_[e, e + M, g + M]])[:, ::-1] + o, np.vstack([np.c_[e + l, g + l, g + M + l], np.c_[e + l, g + M + l, e + M + l]])[:, ::-1] + o]; o += 2 * M
    V, F, N = np.vstack(V), np.vstack(F), np.vstack(N); save('microtubules', V, F if vol(V, F) > 0 else F[:, ::-1], N)
if go('synapse'):
    lo, hi = (hc[0] - 3.2, hc[1] - 3.2, z0 - 3.4), (hc[0] + 3.2, hc[1] + 3.2, z0 + .3); v, t = surface(psd, lo, hi, .015, 520000, .0008, 2); v = apart(v, t); save('psd', v, t, unit(grad(psd, v)))
    lo, hi = (hc[0] - 2.4, hc[1] - 2.4, z0 - .5), (hc[0] + 2.4, hc[1] + 2.4, z0 + 1.3); v, t = surface(zone, lo, hi, .020, 60000, .001, 2); v = apart(v, t); save('release_zone', v, t, unit(grad(zone, v)))
print('done', round(time.time() - t0), 's')
