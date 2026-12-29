"""The two people through the film. Numbers with numpy only; Blender is needed from load() on.
  travel(t)     metres the front rope (y = -0.6) has run towards the Ox, moved only by her hands: 0 until 6.5, 8.45 from 14.04
  speed(t)      metres a second      CATCH = seconds at which a hand takes hold, HANDS = 'r' / 'l' for each
  door(t)       turn of VIL_attic_door in degrees (+ = into the attic, 0 = shut)
  load(who)     who = 'A', 'B', 'AB' or '': makes the collections PEOPLE (balcony, 5.2 to 16.71 s), PEOPLE_home (52.4 to 55.95 s) and always
                PEOPLE_rope (small wheel, her end of the rope, pin basket: they are on the balcony the whole film, so load('') for every other second)
  key(K, f0, f1) keys for the things that are whole objects: door, basket.  K may be None
  draw(t)       after every frame_set: all points of this second with their velocities; hides whoever is not on the balcony
  state(t)      dict: who is there, places of heads, hands and feet, where the eyes look, basket, door
Made by people_haul, people_act, people_wear, people_rig, people_things, people_sheet out of recordings (see people/SOURCES.md)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get('ATEASE', '/work/atease') + '/people'; FPS = 60
_z = np.load(HERE + '/people_travel.npz'); _t, _s = _z['t'], _z['s']; CATCH, HANDS = _z['catches'], [str(h) for h in _z['hands']]
def travel(t): s = np.interp(t, _t, _s, left=0., right=float(_s[-1])); return float(s) if np.ndim(t) == 0 else s
def speed(t, e=1 / 240): return (travel(np.asarray(t, float) + e) - travel(np.asarray(t, float) - e)) / (2 * e)
SCENES = {'A': ('PEOPLE', 5.2, 16.71), 'B': ('PEOPLE_home', 52.4, 55.95)}
_sm = lambda x: float(np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)))


def door(t):
    """a push, the leaf runs into the attic and knocks once against its stop; shut again at 16.71"""
    if t < 15.95 or 16.71 <= t < 52.77: return 0.
    if t < 16.71: return 96. * _sm((t - 15.95) / .28) * (1 - _sm((t - 16.42) / .29))
    u = (t - 52.77) / .26; return 100. * (1 - (1 - u) ** 2) if u < 1 else 100. - 5. * abs(np.sin((u - 1) * 5.5)) * np.exp(-(u - 1) * 2.2)


class Person:
    """all points of one person in one scene, for any second"""
    def __init__(s, who, sc):
        s.who, s.sc = who, sc; z = np.load(f'{ROOT}/move/{sc}_{who}.npz'); s.O = {k: z[k] for k in z.files if ':' not in k}; s.z = {k.split(':')[1]: z[k] for k in z.files if ':' in k}; s.film = z['film']; s.n = len(s.film); p = s.z['place']; s.p, s.M = p[:3], p[3:].reshape(3, 3); s.cl = {k[:-3]: np.load(f'{ROOT}/move/{sc}_{who}_{k[:-3]}.npy', mmap_mode='r') for k in s.z if k.endswith('_lo')}; s.hb = int(s.z['headbone'])
        s.lbs = {}
        for k in s.z:
            if k.endswith('_w'): n = k[:-2]; w = s.z[k].astype('f4'); b = np.flatnonzero(w.max(0) > 1e-5); s.lbs[n] = (s.z[n + '_rest_'].astype('f4'), w[:, b] / w[:, b].sum(1, keepdims=True), b)
        s.head = {k[:-5]: s.z[k].astype('f4') for k in s.z if k.endswith('_head')}; s.rides = {k[:-5]: (s.z[k[:-5] + '_at'].astype('f4'), s.z[k[:-5] + '_grp'], s.z[k]) for k in s.z if k.endswith('_ride')}

    def between(s, A, t): k = min(max((t - s.film[0]) * FPS, 0.), s.n - 1.); i = int(k + 1e-6); u = max(k - i, 0.); a = np.asarray(A[i], 'f4'); return a if u < 1e-4 or i + 1 >= s.n else a * (1 - u) + np.asarray(A[i + 1], 'f4') * u

    def at(s, t):
        A = s.between(s.z['mats'], t); o = {}; H = A[s.hb]
        for n, (v, w, b) in s.lbs.items(): Q = np.tensordot(w, A[b], 1); o[n] = np.einsum('nij,nj->ni', Q[..., :3], v) + Q[..., 3]
        R = s.between(s.z['eyes_R'], t); e, i, c = s.z['eyes_rest_'], s.z['eyes_i'], s.z['eyes_c']; q = (e - c[i]) @ R.T + c[i]; o['eyes'] = q @ H[:, :3].T + H[:, 3]
        for n, v in s.head.items(): o[n] = v.reshape(-1, 3) @ H[:, :3].T + H[:, 3]
        for n, (v, g, M) in s.rides.items(): m = s.between(M, t)[g]; o[n] = np.einsum('nij,nj->ni', m[..., :3], v) + m[..., 3]
        for n, x in s.cl.items(): o[n] = s.between(x, t) * (s.z[n + '_sp'] / 65535.) + s.z[n + '_lo']
        return {n: (v @ s.M.T + s.p).astype('f4') for n, v in o.items()}


_T = {}
def things():
    if not _T: z = np.load(HERE + '/people_things.npz'); _T.update({k: z[k] for k in z.files})
    return _T
ARM, TIP = np.array([13.20, -1.62, 8.87]), .68
def basket(t):
    """turn of the iron arm in degrees, place of the hook, direction in which the basket hangs"""
    z = things(); a = float(np.interp(t, z['t'], z['arm'])); d = np.array([np.interp(t, z['t'], z['hang'][:, q]) for q in range(3)]) if t < 16.6 else np.array([0, 0, -1.]); r = np.radians(a); return a, ARM + [-TIP * np.sin(r), -TIP * np.cos(r), 0], d / np.linalg.norm(d)
def rope(t):
    z = things(); k = min(max((t - z['t'][0]) * FPS, 0), len(z['t']) - 1.001); i = int(k); u = k - i; X = z['rope'][i] * (1 - u) + z['rope'][i + 1] * u; X = X[::-1] + [0, 0, 7.7]; d = np.linalg.norm(np.diff(X, axis=0), axis=1); i = int(np.argmax(d > 1e-3)); a = np.radians(np.linspace(178, 298, 14)); arc = np.stack([11.935 + .0605 * np.cos(a), -1.50 + .0605 * np.sin(a), 0 * a + 8.985], 1); X = X.copy(); X[:i + 1] = X[i]; return arc, X
def tube(P, r=.0075, k=8):
    """round tube through points, with the same faces whatever the points do (points lying on each other are allowed)"""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); L = np.linalg.norm(T, axis=1); ok = L > 1e-6
    if not ok.all(): i = np.where(ok, np.arange(len(P)), 0); i = np.maximum.accumulate(i); i[i == 0] = np.argmax(ok); T = T[i]; L = L[i]
    T = T / L[:, None]; A = np.cross(T, [.31, .22, .92]); A /= np.linalg.norm(A, axis=1)[:, None] + 1e-9; B = np.cross(T, A); a = np.arange(k) * 2 * np.pi / k; return (P[:, None] + (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * r).reshape(-1, 3).astype('f4')
def tube_faces(n, k=8): i = np.arange(n * k).reshape(n, k); return np.stack([i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]], 2).reshape(-1, 4)


# ---------------------------------------------------------------- Blender
S = {}
SUB = dict(stocking=1); THICK = dict(blouse=.0012, skirt=.0024, apron=.0012, shawl=.0024, scarf=.0011, trousers=.0020, pullover=.0028)


def load(scenes='AB', fine=1):
    """fine = 0: without the subdivision, for grey tests"""
    import bpy, people, sock, kit
    from kit import srgb
    L = people.looks(); red = people.knitted('people_sock_worn', srgb(150, 34, 28), all_rib=True)
    look = {'woman': dict(skin='skin_w', eyes='eye_w', stocking='stocking', blouse='blouse', skirt='skirt', apron='apron', shawl='shawl', scarf='scarf', roll_l='blouse', roll_r='blouse', band='apron', knot='scarf', knot2='shawl', boot_l='boot', boot_r='boot'), 'child': dict(skin='skin_c', eyes='eye_c', trousers='trousers', pullover='pullover', roll_l='rib', roll_r='rib', collar='rib')}
    fur = {'woman': dict(fringe='fringe', hair='hair_w', brow='hair_w', lash='lash', lace_l='lace', lace_r='lace'), 'child': dict(hair='hair_c', brow='brow_c', lash='lash')}
    for sc in scenes:
        name, a, b = SCENES[sc]; C = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(C); S[sc] = dict(col=C, P={}, ob={})
        for who in ('woman', 'child'):
            K = bpy.data.collections.new(f'{name}_{who}'); C.children.link(K); p = S[sc]['P'][who] = Person(who, sc); O = p.O
            for n, m in {**look[who], **({'sock': None} if who == 'child' else {})}.items():
                q = f'{who}_{n}'; o = people.mesh(f'{name}_{q}', O[q + '_v'], O[q + '_f'], L[m] if m else red, K, luv=O[q + '_luv'] if q + '_luv' in O else None, sub=fine, thick=THICK.get(n, 0.), **{t: O[f'{q}_{s}'] for s, t in (('uv', 'cloth'), ('raw', 'raw'), ('side', 'side'), ('rest', 'rest'), ('sole', 'sole'), ('iris', 'iris'), ('eyeco', 'eyeco')) if f'{q}_{s}' in O}); S[sc]['ob'][who, n] = o; assert len(o.data.vertices) == len(O[q + '_v']), n
            for n, m in fur[who].items(): S[sc]['ob'][who, n] = people.strands(f'{name}_{who}_{n}', O[f'{who}_{n}_hair'], O[f'{who}_{n}_rad'], L[m], K)
        for o in S[sc]['ob'].values(): o.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
    if 'rope' not in S:                                                       # what stays on the balcony the whole film: small wheel, her end of the rope, pin basket
        R = bpy.data.collections.new('PEOPLE_rope'); bpy.context.scene.collection.children.link(R); h = people.hemp('people_rope'); arc, X = rope(5.2)
        class Z(dict):
            files = property(lambda s: list(s))
        people.fairlead(Z(rope_wheel=np.array([11.935, -1.50, 8.985])), R); V = tube(np.concatenate([arc, X])); o = people.mesh('PEOPLE_rope_line', V, tube_faces(len(V) // 8), h, R); o.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); S['rope'] = o
        import props
        before = set(bpy.data.objects); hook = basket(5.2)[1]; props.basket(tuple(hook)); e = S['basket'] = bpy.data.objects.new('PEOPLE_basket', None); R.objects.link(e); e.location = hook; e.rotation_mode = 'QUATERNION'; bpy.context.view_layer.update()
        for o in set(bpy.data.objects) - before - {e}:
            for c in list(o.users_collection): c.objects.unlink(o)
            R.objects.link(o); o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
    try:
        import people_sheet; S['sheet'] = people_sheet.load(S)
    except ImportError: pass
    return S


def key(K, f0, f1):
    import bpy
    from mathutils import Quaternion, Vector
    d = bpy.data.objects.get('VIL_attic_door'); e = S.get('basket')
    for f in range(int(f0), int(f1) + 1):
        t = (f - 1) / FPS
        if d: d.rotation_euler.z = np.radians(door(t)); d.keyframe_insert('rotation_euler', index=2, frame=f)
        if e: a, h, g = basket(t); e.location = h; q = Vector((0, 0, -1)).rotation_difference(Vector(g)); e.rotation_quaternion = Quaternion((0, 0, 1), np.radians(a)) if 0 else q @ Quaternion((0, 0, 1), -np.radians(a + 30)); e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
    for o in (d, e):
        if o and o.animation_data and o.animation_data.action:
            ac = o.animation_data.action
            for c in (ac.fcurves if hasattr(ac, 'fcurves') else [c for l in ac.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]): c.keyframe_points.foreach_set('interpolation', [1] * len(c.keyframe_points)); c.update()


def _arm(t):
    """the iron arm is part of the balcony: its points are turned round the post"""
    import bpy
    o = bpy.data.objects.get('VIL_balcony')
    if o is None or 'basket' not in S: return
    if 'arm' not in S:
        me = o.data; v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); M = np.array(o.matrix_world); w = v @ M[:3, :3].T + M[:3, 3]; i = np.flatnonzero((np.abs(w[:, 0] - 13.2) < .012) & (w[:, 1] < -1.612) & (w[:, 1] > -2.34) & (w[:, 2] > 8.45) & (w[:, 2] < 8.98)); S['arm'] = (me, v, i, w[i], np.linalg.inv(M)); print('iron arm:', len(i), 'points')
    me, v, i, w, I = S['arm']; a = np.radians(basket(t)[0]); c, s = np.cos(a), np.sin(a); d = w - ARM; q = np.stack([c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1], d[:, 2]], 1) + ARM; v[i] = q @ I[:3, :3].T + I[:3, 3]; me.vertices.foreach_set('co', v.ravel()); me.update()


def draw(t):
    e = .25 / FPS
    for sc in SCENES:
        if sc not in S: continue
        name, a, b = SCENES[sc]; on = a <= t <= b; s = S[sc]; off = not on; (s['col'].hide_render != off or s['col'].hide_viewport != off) and (setattr(s['col'], 'hide_render', off), setattr(s['col'], 'hide_viewport', off))
        if not on: continue
        for who, p in s['P'].items():
            x, y, z = p.at(t), p.at(t - e), p.at(t + e)
            for (w, n), o in s['ob'].items():
                if w != who: continue
                d = o.data; (d.points.foreach_set('position', x[n].ravel()) if o.type == 'CURVES' else d.vertices.foreach_set('co', x[n].ravel())); d.attributes['velocity'].data.foreach_set('vector', ((z[n] - y[n]) / (2 * e)).ravel()); (d.update_tag() if o.type == 'CURVES' else d.update())
    if 'rope' in S:
            P = [tube(np.concatenate(rope(q))) for q in (t, t - e, t + e)]; d = S['rope'].data; d.vertices.foreach_set('co', P[0].ravel()); d.attributes['velocity'].data.foreach_set('vector', ((P[2] - P[1]) / (2 * e)).ravel()); d.update(); _arm(t)
    if S.get('sheet'): S['sheet'].draw(t)


def state(t):
    """numbers for the other parts; None where nobody is on the balcony"""
    r = dict(door=door(t), travel=float(travel(t)), basket=basket(min(max(t, 5.2), 16.)))
    for sc, (_, a, b) in SCENES.items():
        if a <= t <= b:
            r['scene'] = sc
            for who in ('woman', 'child'):
                k = ('P', sc, who); p = S[k] if k in S else S.setdefault(k, np.load(f'{ROOT}/act_{who}_{sc}.npz')); i = int(np.clip(round((t - p['t'][0]) * FPS), 0, len(p['t']) - 1)); N = list(p['names']); r[who] = {n: p['P'][i][N.index(n)] + [0, 0, 7.7] for n in ('head', 'hand_l', 'hand_r', 'foot_l', 'foot_r', 'pelvis')}; r[who]['gaze'] = p['gaze'][i]
    return r
