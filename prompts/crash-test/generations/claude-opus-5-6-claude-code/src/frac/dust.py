"""The small stuff: glass grains, wood slivers, ice powder. They leave the pieces of frac/move.py at the moment these break and fly in straight lines, on the way back they take the same road (clock.there). frac/hit.py lets them bounce off everything solid (cache/frac/hit_dust_<zone>.npy).
build(collection, args, material) -> object with pose(t, intact)"""
import numpy as np, os, zlib, json
import clock as ck, move
rng = lambda *key: np.random.default_rng(zlib.crc32(repr(key).encode()))
SPEC = dict(glass=dict(n=90000, size=(.0011, .0052), flat=(1, .8, .45), v=(.02, .17), fin='window'), wood=dict(n=26000, size=(.004, .034), flat=(1, .055, .03), v=(.02, .13), fin='vinyl_white'), ice=dict(n=70000, size=(.0009, .0050), flat=(1, .85, .7), v=(.012, .10), fin='window'))
OCT = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); TRI = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
class Grains:
    """when, where and how fast every grain leaves (numpy only)"""
    def __init__(s, zone, z):
        c = SPEC[zone]; r = rng('dust', zone); n = c['n']; area = np.maximum(z.rad, .004) ** 1.3 * np.where(z.dummy | z.eaten, 0, 1); f = s.f = r.choice(z.n, n, p=area / area.sum()); s.zone, s.z = zone, z
        which = r.random(n); te = np.where(which < .5, z.t3[f], z.tr[f]) + r.exponential(.15, n) * (which > .3); s.te = np.minimum(te, 39.9); t_of = np.zeros(z.n)
        # place of the mother piece when the grain leaves it: a few looks at the pieces in time order are exact enough
        P = np.empty((n, 3)); order = np.argsort(s.te); 
        for q in np.array_split(order, 60): t = s.te[q]; tm = float(np.median(t)); C, Q = z.pose(tm); off = r.normal(size=(len(q), 3)); off *= (r.random(len(q)) ** .33 / np.linalg.norm(off, axis=1))[:, None] * np.minimum(z.rad[f[q]], .05)[:, None]; P[q] = C[f[q]] + off
        s.P0 = P; out = z.out[f]; sp = c['v'][0] * (c['v'][1] / c['v'][0]) ** (r.random(n) ** 1.3); d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; s.V = (out * r.uniform(.2, 1.3, n)[:, None] + d * .75) * sp[:, None] * np.where(z.rho[f] > .6, 1, .45)[:, None]; s.V[:, 0] -= .05 * r.random(n); s.k = .10 + .25 * r.random(n)
        s.size = c['size'][0] * (c['size'][1] / c['size'][0]) ** (r.random(n) ** 1.8); sh = OCT[None] * np.array(c['flat']) * (1 + r.uniform(-.45, .45, (n, 6, 1))) + r.uniform(-.16, .16, (n, 6, 3)) * np.array(c['flat']); s.shape = sh * s.size[:, None, None] * .5
        s.w = r.normal(size=(n, 3)) * (1.1 if zone != 'wood' else .7); a = r.normal(size=(n, 4)); s.q0 = a / np.linalg.norm(a, axis=1)[:, None]
        s.n = n; s.rad = np.minimum(s.size * (.30 if zone == 'wood' else .38), .009); s.t0 = float(s.te.min()); s.sim = None; h = f"{move.ROOT}/cache/frac/hit{os.environ.get('HIT', '')}"
        if z.hit and os.path.exists(f'{h}_dust_{zone}.npy'): s.sim = (np.load(f'{h}_dust_{zone}.npy', mmap_mode='r'), *json.load(open(h + '.json'))[:2])
class Dust(Grains):
    def __init__(s, zone, z, coll, material):
        import bpy; super().__init__(zone, z); n, c, f, r = s.n, SPEC[zone], s.f, rng('dust2', zone)
        me = s.me = bpy.data.meshes.new('dust_' + zone); s.o = bpy.data.objects.new('dust_' + zone, me); coll.objects.link(s.o); T = (TRI[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3).astype(np.int32); m = len(T); me.vertices.add(n * 6); me.loops.add(m * 3); me.loops.foreach_set('vertex_index', T.ravel()); me.polygons.add(m); me.polygons.foreach_set('loop_start', np.arange(m, dtype=np.int32) * 3); me.update(calc_edges=True); me.materials.append(material(c['fin'], zone))
        for name, kind, field, data in (('rest', 'FLOAT_VECTOR', 'vector', np.repeat(z.fc[f] * [0, 1, 1] + [ck.ZONE[zone][1] + .01, 0, 0], 6, 0)), ('cut', 'FLOAT', 'value', np.ones(n * 6)), ('rnd', 'FLOAT', 'value', np.repeat(r.random(n), 6))): me.attributes.new(name, kind, 'POINT').data.foreach_set(field, np.ascontiguousarray(data, np.float32).ravel())
    def pose(s, t, intact, h=0):
        """h: half the exposure for motion blur, 0 = none"""
        hide = bool(intact or t < s.t0)
        if s.o.hide_render != hide: s.o.hide_render = hide
        if hide: return
        at = lambda q: s.at(float(ck.W(q))); s.me.attributes['position'].data.foreach_set('vector', at(t).ravel())          # t: film seconds, at() takes scene seconds
        if h or 'velocity' in s.me.attributes: v = s.me.attributes.get('velocity') or s.me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); v.data.foreach_set('vector', ((at(t + h) - at(t - h)) / np.float32(2 * h) if h else np.zeros((len(s.me.vertices), 3), np.float32)).ravel())
        s.me.update(); s.me.update_tag()
    def at(s, t):
        tt = float(ck.there(t)); u = np.maximum(tt - s.te, 0); fly = move.g(u, s.k)[:, None]; sc = np.where(tt > s.te, np.minimum(1, (tt - s.te) / .05), 0.)
        if s.sim: d, t0, fps = s.sim; k = min(max((tt - t0) * fps, 0.), len(d) - 1.0001); i = int(k); P = np.asarray(d[i], float) * (1 - k + i) + np.asarray(d[i + 1], float) * (k - i)
        else: P = s.P0 + s.V * fly; P[:, 2] -= .5 * 9.81 * ck.SLOW ** 2 * u ** 2; P[:, 0] = .003 + np.logaddexp(0, (P[:, 0] - .003) / .012) * .012; P[:, 2] = np.maximum(P[:, 2], .002)
        M = move.qmat(move.qmul(move.qrot(s.w * fly), s.q0)); X = np.einsum('nij,nkj->nki', M, s.shape * sc[:, None, None]) + P[:, None]; return X.astype(np.float32)
class All:
    def __init__(s, d): s.d = d
    def pose(s, t, intact, h=0): [k.pose(t, intact, h) for k in s.d]
def build(coll, A, material, zones): return All([Dust(b.zone, b.z, coll, material) for b in zones])
