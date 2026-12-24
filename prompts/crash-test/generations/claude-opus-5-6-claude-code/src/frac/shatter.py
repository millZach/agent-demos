"""Breaks the glass, wood and ice zones into pieces. py/bin/python frac/shatter.py [parts ...] [--zones glass wood ice] [--jobs 10]
Every object becomes a closed solid, is cut at the zone borders and then split again and again by planes (each piece in two), which gives a natural order of cracking:
big plates first (level 1), then smaller ones (level 2), then splinters (leaves). Result: cache/frac/<zone>.npz"""
import sys, os, json, time, zlib, argparse; os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); sys.path.insert(0, '/work/crash/src')
import numpy as np, manifold3d as m3
from multiprocessing import Pool
import clock as ck
ROOT = '/work/crash'; OUT, INN, SIDE, CUT = 0, 1, 2, 3          # classes 3..6: 3 = cut at the zone border, 4 = between big plates, 5 = between smaller ones, 6 = between splinters
SKIN = dict(glass=.008, wood=.014, ice=.020, butter=.03, rubber=.02, steel=.004)           # how thick a sheet gets in each zone (window glass keeps its own)
WHOLE = ('dummy', 'peg', 'piston', 'wheel', 'steer', 'valve', 'plug')                       # objects of these groups are never cut at a zone border: the middle decides
def seed(*k): return np.random.default_rng(zlib.crc32(repr(k).encode()))
def solid(V, T, N3, kind, thick):
    """closed triangles + per triangle: source triangle, class, corner normals"""
    v = V.astype(np.float64)
    if kind == 'solid': return v, T, np.arange(len(T)), np.zeros(len(T), int), N3
    vn = np.zeros_like(v); a, b, c = v[T[:, 0]], v[T[:, 1]], v[T[:, 2]]; fn = np.cross(b - a, c - a)
    for i in range(3): np.add.at(vn, T[:, i], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); n = len(v); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); src = np.tile(np.arange(len(T)), 3)
    key = np.sort(e, 1); k = key[:, 0].astype(np.int64) * n + key[:, 1]; u, inv, cnt = np.unique(k, return_inverse=True, return_counts=True); rim = cnt[inv] == 1; eb, sb = e[rim], src[rim]
    lo = T[:, ::-1] + n; s1 = np.stack([eb[:, 1], eb[:, 0], eb[:, 0] + n], 1); s2 = np.stack([eb[:, 1], eb[:, 0] + n, eb[:, 1] + n], 1)
    TT = np.concatenate([T, lo, s1, s2]); S = np.concatenate([np.arange(len(T)), np.arange(len(T)), sb, sb]); C = np.concatenate([np.full(len(T), OUT), np.full(len(T), INN), np.full(2 * len(sb), SIDE)])
    vv = np.concatenate([v, v - vn * thick]); f = np.cross(vv[TT[:, 1]] - vv[TT[:, 0]], vv[TT[:, 2]] - vv[TT[:, 0]]); f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-15)
    NN = np.repeat(f[:, None], 3, 1); NN[:len(T)] = N3; NN[len(T):2 * len(T)] = -N3[:, ::-1]; return vv, TT, S, C, NN
def manifold(v, T, NN, C, MT):
    """every corner carries its normal, class and finish as extra channels; the library interpolates them along the cuts"""
    rid = m3.Manifold.reserve_ids(1); n = len(T); P = np.concatenate([v[T].reshape(-1, 3), NN.reshape(-1, 3), np.repeat(C, 3)[:, None], np.repeat(MT, 3)[:, None]], 1).astype(np.float32); first = np.full(len(v), -1); tv = T.reshape(-1); u, i = np.unique(tv, return_index=True); first[u] = i; to = first[tv]; fr = np.arange(3 * n); d = to != fr
    m = m3.Manifold(m3.Mesh(P, np.arange(3 * n, dtype=np.uint32).reshape(-1, 3), merge_from_vert=fr[d].astype(np.uint32), merge_to_vert=to[d].astype(np.uint32), run_index=np.array([0, 3 * n], np.uint32), run_original_id=np.array([rid], np.uint32)))
    return m, rid
def arrays(m): g = m.to_mesh(); return np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts).astype(int), g
def size(m): b = np.array(m.bounding_box()); return b[:3], b[3:]
def unit(a): return a / max(np.linalg.norm(a), 1e-12)
def frame(m, sheet):
    """main directions of a piece: for sheets (along x in the sheet, across, normal), else principal axes"""
    p, t, _ = arrays(m); a = p[t[:, 0]]; f = np.cross(p[t[:, 1]] - a, p[t[:, 2]] - a); c = p.mean(0)
    if sheet:
        # the two big sides of a plate: the direction with most area
        w, q = np.linalg.eigh((f / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-15)).T @ f); n = q[:, np.argmax(np.abs(w))].real; x = np.array([1., 0, 0]); x = x - n * (x @ n)
        if np.linalg.norm(x) < .35: x = np.cross(n, [0, 1., 0]); x = x if np.linalg.norm(x) > .3 else np.cross(n, [0, 0, 1.])
        x = unit(x); y = np.cross(n, x); B = np.stack([x, y, n])
    else:
        w, q = np.linalg.eigh(np.cov((p - c).T) + np.eye(3) * 1e-12); B = q[:, ::-1].T
    e = (p - c) @ B.T; return c, B, e.min(0), e.max(0)
RULE = dict(glass=dict(l1=.34, l2=.13, leaf=(.018, .085), long=2.3, tilt=.10, jit=.38), wood=dict(l1=.62, l2=.30, leaf=(.02, .055), long=11., tilt=.22, jit=.035), ice=dict(l1=.40, l2=.19, leaf=(.045, .15), long=1.35, tilt=.38, jit=.5))
def split(m, zone, sheet, r):
    """one crack: returns two or more pieces"""
    R = RULE[zone]; c, B, lo, hi = frame(m, sheet); e = hi - lo
    if zone == 'wood':       # along the grain (x) unless the piece is long for its width; breaks across the grain are steep
        x = np.array([1., 0, 0]); n = B[2] if sheet else unit(r.normal(size=3)); p, _, _ = arrays(m); L = np.ptp(p[:, 0]); y = unit(np.cross(n, x)) if np.linalg.norm(np.cross(n, x)) > .2 else np.array([0, 1., 0]); q = (p - c) @ y; Wd = np.ptp(q)
        if not sheet and np.ptp((p - c) @ np.cross(x, y)) > Wd: y = np.cross(x, y); q = (p - c) @ y; Wd = np.ptp(q)
        if L > R['long'] * Wd or (Wd < .02 and L > .12): k = unit(x + y * r.normal(0, .55) + n * r.normal(0, .5)); o = r.uniform(-.28, .28) * L
        else: k = unit(y + x * r.normal(0, R['jit']) + n * r.normal(0, R['tilt'])); o = r.uniform(-.2, .2) * Wd
    elif sheet:
        a = 0 if e[0] > R['long'] * e[1] * r.lognormal(0, .25) else 1; b = 1 - a; k = unit(B[a] + B[b] * r.normal(0, R['jit']) + B[2] * r.normal(0, R['tilt'])); o = r.uniform(-.22, .22) * e[a]
    else: a = int(np.argmax(e)); k = unit(B[a] + B[(a + 1) % 3] * r.normal(0, .4) + B[(a + 2) % 3] * r.normal(0, .4)); o = r.uniform(-.2, .2) * e[a]
    out = []
    for h in m.split_by_plane(tuple(k), float(k @ c + o)): out += [d for d in h.decompose() if not d.is_empty()]
    return out
def measure(m, zone):
    lo, hi = size(m); e = np.sort(hi - lo); return e
def job(a):
    """one object in one zone -> list of leaves"""
    name, part, zone, sheet, v, T, S, C, NN, M, mover, group, keep = a; r = seed(name, part, zone, 'v1'); res = []
    try: m, rid = manifold(v, T, NN, C, M[S])
    except Exception as ex: return [], f'{part}/{name}: {ex}'
    if m.is_empty() or m.status() != m3.Error.NoError: return [], f'{part}/{name}: {m.status()} ({len(T)} triangles)'
    lo, hi = ck.ZONE[zone][1], ck.ZONE[zone][2]
    if not keep:
        if zone != 'steel': m = m.trim_by_plane((1, 0, 0), lo)
        if zone != 'rubber': m = m.trim_by_plane((-1, 0, 0), -hi)
    if m.is_empty(): return [], None
    R = RULE[zone]; ids = lambda q: set(np.asarray(q.to_mesh().run_original_id).tolist()); stack = [(d, (i,), None, None, 0, {k: 0 for k in ids(d) if k != rid}) for i, d in enumerate(m.decompose())]; vol0 = m.volume()
    while stack:
        p, path, l1, l2, deep, lv = stack.pop(); e = measure(p, zone); big = e[2]; vol = p.volume()
        if vol < 2e-10: continue
        if l1 is None and (big < R['l1'] or 'dummy' in group or 'peg' in group): l1 = path
        if l1 is not None and l2 is None and big < R['l2']: l2 = path
        # target size of the splinters: many small ones, a few big ones; small parts stay whole more often
        t = R['leaf'][0] * (R['leaf'][1] / R['leaf'][0]) ** (zlib.crc32(repr((name, path[:max(1, len(path) - 2)])).encode()) % 1000 / 1000) ** 1.25 if deep else R['leaf'][0]
        width = e[1] if zone == 'wood' else (e[1] + e[2]) / 2
        if zone == 'wood' and not sheet: t = .010 * 3.4 ** (zlib.crc32(repr((name, path[:max(1, len(path) - 2)], 'w')).encode()) % 1000 / 1000)          # lumps of wood end as slender splinters, not blocks
        done = width < t or deep > 26 or (group in ('dummy', 'peg')) or (zone == 'wood' and ((e[2] < .06 and (sheet or width < .02)) or (width < t * 1.5 and e[2] < .35)))
        if done: res.append((p, path, l1 or path, l2 or l1 or path, lv)); continue
        q = split(p, zone, sheet, r)
        if len(q) < 2: q = split(p, zone, sheet, r)
        if len(q) < 2: res.append((p, path, l1 or path, l2 or l1 or path, lv)); continue
        now = 1 if l1 is None else 2 if l2 is None else 3
        stack += [(d, path + (i,), l1, l2, deep + 1, {**lv, **{k: now for k in ids(d) if k != rid and k not in lv}}) for i, d in enumerate(q)]
    # to arrays: faces of the old surface keep the builder's normals, cut faces are flat
    out = []; common = int(M[0])
    for p, path, l1, l2, lv in res:
        g = p.to_mesh(); vp = np.asarray(g.vert_properties); t = np.asarray(g.tri_verts).astype(int); gid = np.asarray(g.run_original_id); ri = np.asarray(g.run_index) // 3; run = np.searchsorted(ri, np.arange(len(t)), side='right') - 1; own = gid[np.clip(run, 0, len(gid) - 1)] == rid
        P = vp[:, :3][t]; fl = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ln = np.linalg.norm(fl, axis=1); ok = ln > 1e-12; fl /= np.maximum(ln, 1e-15)[:, None]; nn = np.repeat(fl[:, None], 3, 1); cls = CUT + np.array([lv.get(int(k), 3) for k in gid])[np.clip(run, 0, len(gid) - 1)]; sm = np.full(len(t), common)
        if vp.shape[1] > 3 and own.any():
            q = vp[t[own]]; k = q[:, :, 3:6]; l = np.linalg.norm(k, axis=2, keepdims=True); nn[own] = np.where(l > .2, k / np.maximum(l, 1e-9), nn[own]); cls[own] = np.round(q[:, :, 6].mean(1)).astype(int); sm[own] = np.round(q[:, :, 7].mean(1)).astype(int)
        out.append((P[ok].astype(np.float32), nn[ok].astype(np.float32), cls[ok].astype(np.int8), sm[ok].astype(np.int16), P.reshape(-1, 3).mean(0), p.volume(), repr(l1), repr(l2)))
    return [(name, part, mover, group, sheet, out)], None
def weld(P, N, cls, sm):
    """corner soup -> shared vertices where position, normal and class agree"""
    k = np.concatenate([np.round(P.reshape(-1, 3) * 2e5), np.round(N.reshape(-1, 3) * 60), np.repeat(cls, 3)[:, None], np.repeat(sm, 3)[:, None]], 1).astype(np.int64)
    h = (k * np.array([73856093, 19349663, 83492791, 2654435761, 40503, 69069, 1299709, 15485863])).sum(1); _, i, inv = np.unique(h, return_index=True, return_inverse=True); return i, inv.reshape(-1, 3)
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('parts', nargs='*', default=['body', 'mech', 'cabin', 'dummy']); A.add_argument('--zones', nargs='*', default=['glass', 'wood', 'ice']); A.add_argument('--jobs', type=int, default=10); A.add_argument('--out', default='frac'); A = A.parse_args(); t0 = time.time()
    os.makedirs(f'{ROOT}/cache/{A.out}', exist_ok=True); jobs = {z: [] for z in A.zones}; mats = []
    for part in A.parts:
        f = f'{ROOT}/cache/parts/{part}'
        if not os.path.exists(f + '.npz'): print('missing', part); continue
        d = np.load(f + '.npz'); J = json.load(open(f + '.json')); V, T, N, M = d['V'], d['T'], d['N'], d['M']; remap = np.array([mats.index(k) if k in mats else (mats.append(k) or len(mats) - 1) for k in J['mats']])
        for o in J['objects']:
            (a, b), (c, e) = o['v'], o['t']; v, t = V[a:b], T[c:e] - a; lo, hi = v[:, 0].min(), v[:, 0].max(); mid = (lo + hi) / 2; keep = any(o['group'].startswith(w) or o['mover'].startswith(w) for w in WHOLE) or hi - lo < .10
            for z in A.zones:
                za, zb = ck.ZONE[z][1], ck.ZONE[z][2]
                if keep and not za <= mid < zb: continue
                if not keep and (hi <= za + .002 or lo >= zb - .002): continue
                if o['group'] in ('dummy', 'peg') or part == 'dummy':
                    if z != 'wood': continue
                if o['mover'].startswith('wheel'): continue
                th = o['thick'] if any('window' in J['mats'][k] for k in np.unique(M[c:e])) else SKIN[z]; vv, tt, S, C, NN = solid(v, t, N[c:e], o['kind'], th); jobs[z].append((o['name'], part, z, o['kind'] == 'sheet', vv, tt, S, C, NN, remap[M[c:e]], o['mover'], 'dummy' if part == 'dummy' and not o['group'] else o['group'], keep))
    with Pool(A.jobs) as pool:
        for z in A.zones:
            js = sorted(jobs[z], key=lambda j: -len(j[5])); V, N, T, CL, MI, F, FC, FV, L1, L2, OB, objs, bad = [], [], [], [], [], [], [], [], [], [], [], [], []; vo = fo = 0; l1s, l2s = {}, {}
            for res, err in pool.imap_unordered(job, js, chunksize=1):
                if err: bad.append(err)
                for name, part, mover, group, sheet, out in res:
                    objs.append(dict(name=name, part=part, mover=mover, group=group, sheet=sheet)); oi = len(objs) - 1
                    for P, n, cls, sm, c, vol, a, b in out:
                        if not len(P): continue
                        i, inv = weld(P, n, cls, sm); V.append(P.reshape(-1, 3)[i]); N.append(n.reshape(-1, 3)[i]); T.append(inv + vo); CL.append(np.repeat(cls, 3)[i]); MI.append(sm); F.append(np.full(len(i), fo, np.int32)); vo += len(i)
                        FC.append(c); FV.append(vol); L1.append(l1s.setdefault((oi, a), len(l1s))); L2.append(l2s.setdefault((oi, a, b), len(l2s))); OB.append(oi); fo += 1
            if not V: print(z, 'nothing', len(js), bad[:5]); continue
            np.savez(f'{ROOT}/cache/{A.out}/{z}.npz', V=np.concatenate(V).astype(np.float32), N=np.concatenate(N).astype(np.float32), T=np.concatenate(T).astype(np.int32), cls=np.concatenate(CL), mat=np.concatenate(MI), frag=np.concatenate(F), fc=np.array(FC, np.float32), fv=np.array(FV, np.float32), l1=np.array(L1), l2=np.array(L2), obj=np.array(OB)); json.dump(dict(objects=objs, mats=mats), open(f'{ROOT}/cache/{A.out}/{z}.json', 'w'))
            print(f'{z}: {len(js)} objects -> {fo} pieces, {len(l1s)} plates, {vo} vertices, {sum(len(t) for t in T)} triangles, {time.time() - t0:.0f} s; not usable: {len(bad)}', bad[:6], flush=True)
