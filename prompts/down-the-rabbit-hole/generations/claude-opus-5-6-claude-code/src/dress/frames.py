"""Finished garment positions for any film frame, from a simulation (numpy only, shared by bake.py and build.py)."""
import json, os, numpy as np
import common as C, garment as G


class Frames:
    def __init__(s, sim, step=.0046, valid=0, sweep='', first=0):
        s.P = np.load(sim if os.path.exists(sim) else sim + '.part.npy', mmap_mode='r'); s.P = s.P[:valid] if valid else s.P
        inf = json.load(open(sim.replace('.npy', '.json'))); s.R = inf['ranges']; s.SK = inf.get('skip', 1); C.BEH = inf.get('beh', 'billow')
        s.sweep = tuple(map(float, sweep.split(':'))) if sweep else None; s.first = first; s.cache = {}
        s.patches = G.skirt_patches({k: (v[1], v[2]) for k, v in s.R.items()}, step)

    def raw(s, layer, i):
        i = min(max(i, 0), len(s.P) - 1); k = (layer, i)
        if k not in s.cache:
            if len(s.cache) > 24: s.cache.pop(next(iter(s.cache)))
            a, nv, nu = s.R[layer]; q = np.asarray(s.P[i, a:a + nv * nu])
            if not np.any(q): raise SystemExit('REFUSED: frame %d is not simulated yet, she would have no skirts' % i)
            s.cache[k] = G.smooth_grid(q.reshape(nv, nu, 3))
        return s.cache[k]

    def at(s, layer, x):
        i = int(np.floor(x + 1e-9)); t = x - i; g = lambda j: s.raw(layer, j)
        if t < 1e-6: return g(i)
        p0, p1, p2, p3 = g(i - 1), g(i), g(min(i + 1, len(s.P) - 1)), g(i + 2)
        return p1 + .5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)))

    @staticmethod
    def whip(t):      # the sudden drop: the simulated upward whip starts at full speed and then holds, so the skirt never turns over
        return t if t < C.T_DROP else C.T_DROP + 1.0 * (1 - np.exp(-(t - C.T_DROP) / 1.0))

    def grid(s, layer, f):
        layer = 'skirt' if layer == 'apron' else layer; f = f + s.first; t = f / 60.
        x = s.sweep[0] + (s.sweep[1] - s.sweep[0]) * (.5 - .5 * np.cos(2 * np.pi * t / C.LOOP)) if s.sweep else (s.whip(t) * 60 / s.SK if C.BEH == 'fall' else f / s.SK)      # to and fro through the best stretch: a perfect loop
        q = G.flutter(G.shape(s.at(layer, x), layer, t), t, .35 if layer == 'petti' else 0)
        if layer == 'skirt':
            q = G.cover(q, s.grid('petti', f - s.first))      # always: the petticoat never shows through the blue
            if C.BEH == 'fall' and t > C.T_LAND - 1:      # and again never below the leaves
                U = np.array([0, -np.sqrt(.5), np.sqrt(.5)]); h = q @ U - (C.GROUND - 1.9 * max(0., C.T_LAND - t) + .008); q = q + U * (np.logaddexp(0, -h / .004) * .004)[..., None]
        return q

    def verts(s, layer, f):
        g = s.grid(layer, f); return np.concatenate([p.verts(g, (f + s.first) / 60.) for p in s.patches[layer]])

    def topology(s, layer):
        F, uv, st, mi, n = [], [], [], [], 0
        for p in s.patches[layer]:
            q = p.faces(); a, b = p.loop_uv(); F.append(q + n); uv.append(a); st.append(b); mi.append(np.full(len(q), p.mat)); n += p.nu * p.nv
        return [np.concatenate(x) for x in (F, uv, st, mi)]
