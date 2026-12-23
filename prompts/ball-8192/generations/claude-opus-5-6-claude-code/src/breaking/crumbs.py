"""Glass crumbs and metal slivers of the burst.
  import crumbs
  data = crumbs.prepare('pieces.npz', real, wall=None)      # numpy only: where, when and how each one leaves. real (F, 3) = real seconds of the three shutter samples; pieces x, q belong to real[:, 1]
  o = crumbs.build(B, data)                                 # B from broken.build_broken(); object CRUMBS, one point per crumb, attribute id
  crumbs.load_frame(o, data, real[f])                       # before every picture, after scene.frame_set. Blur works like in balls.py (Scene Time -.25 / 0 / +.25)
Every path is a formula of real time (throw, up to two bounces on z = 0, then still), so slow motion stays exact."""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import geo
G = 9.81; N_GLASS, N_BRASS, N_STEEL = 4000, 240, 110; KINDS = dict(glass=(0, 12), brass=(12, 18), steel=(18, 22))
def qmul(a, b): w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0); return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)
def qrot(q, v): u = q[..., 1:]; t = 2 * np.cross(u, v); return v + q[..., :1] * t + np.cross(u, t)
def qaxis(a, ang): return np.concatenate([np.cos(ang / 2)[..., None], a * np.sin(ang / 2)[..., None]], -1)
def releases(x, q, t, x0, move=.0004):
    """for each piece: row and real time at which it has moved by `move`, its speed and spin there"""
    F, B = x.shape[:2]; d = np.linalg.norm(x - x0, axis=2); go = d > move; row = np.where(go.any(0), go.argmax(0), -1); T, V, W = np.full(B, np.nan), np.zeros((B, 3)), np.zeros((B, 3))
    for b in range(B):
        i = row[b]
        if i < 0: continue
        i = max(1, i); T[b] = t[i]; dt = 0; j = i
        while j < F - 1 and t[j] - t[i - 1] < 2e-4: j += 1
        dt = max(t[j] - t[i - 1], 1e-9); V[b] = (x[j, b] - x[i - 1, b]) / dt; r = qmul(q[j, b], q[i - 1, b] * [1, -1, -1, -1]); r = r * (1 if r[0] >= 0 else -1); a = 2 * math.acos(min(1, r[0])); s = np.linalg.norm(r[1:]); W[b] = r[1:] / s * a / dt if s > 1e-9 else 0
    return row, T, V, W
def prepare(pieces, real, wall=None, seed=11, n_glass=N_GLASS):
    d = np.load(pieces) if isinstance(pieces, (str, os.PathLike)) else pieces; names = [str(n) for n in d['names']]; x, q = np.asarray(d['x'], float), np.asarray(d['q'], float); real = np.asarray(real, float); t = real[:, 1] if real.ndim == 2 else real; rng = np.random.default_rng(seed)
    S = {p['name']: p for p in json.load(open(os.path.join(HERE, 'shapes.json')))['pieces']}; O = {o['name']: o for o in json.load(open(os.path.join(HERE, 'outlines.json')))}; x0 = np.array([S[n]['com'] for n in names]) + [0, 0, geo.Z0]; row, T, V, W = releases(x, q, t, x0); R = dict(p=[], v=[], t=[], kind=[], size=[])
    def emit(b, local, vel, kind, size):
        i = max(row[b], 1); p = x[i, b] + qrot(q[i, b], local); R['p'].append(p); R['v'].append(V[b] + np.cross(W[b], p - x[i, b]) + vel); R['t'].append(T[b] + rng.exponential(.0012)); R['kind'].append(kind); R['size'].append(size)
    ed = []; wt = []
    for b, n in enumerate(names):                                                      # every crack edge of every released glass piece
        if n not in O or row[b] < 0: continue
        P = np.array(O[n]['outer']); Q = np.roll(P, -1, 0); l = np.linalg.norm(Q - P, axis=1); r = np.hypot(*((P + Q) / 2).T); rim = geo.LID_R if n[0] == 'L' else geo.FLOOR_R; near = np.linalg.norm((P + Q) / 2 - geo.pol(.12, 0), axis=1)
        for k in np.nonzero((l > 2e-4) & (r < rim - 2e-4))[0]: ed.append((b, P[k], Q[k], O[n]['z0'], O[n]['z1'])); wt.append(l[k] * ((1 + 2.5 * math.exp(-near[k] / .05)) if n[0] == 'L' else .55))
    if ed:
        wt = np.array(wt) / sum(wt)
        for k in rng.choice(len(ed), n_glass, p=wt):
            b, a, c, z0, z1 = ed[k]; f = rng.random(); e = (c - a) / np.linalg.norm(c - a); o = np.array([e[1], -e[0], 0]); z = [z0, z1][rng.random() < (.62 if names[b][0] == 'L' else .4)] if rng.random() < .75 else rng.uniform(z0, z1); size = min(.0005 * rng.random() ** -.62, .0040); size = size if size < .0039 else rng.uniform(.0005, .002)
            loc = np.append(a + (c - a) * f, z) + o * rng.uniform(.0002, .0008) - S[names[b]]['com']; h = rng.exponential(.28) * (.0012 / max(size, .0006)) ** .3; emit(b, loc, o * h * rng.uniform(.2, 1.4) + rng.normal(0, .5, 3) * h + [0, 0, rng.normal(0, .15)], int(rng.integers(*KINDS['glass'])), size)
    N = {n: i for i, n in enumerate(names)}; ends = [n for n in ('R3', 'R0', 'R1', 'R2') if n in N and row[N[n]] >= 0]
    if ends:
        first = min(T[N[n]] for n in ends)
        for _ in range(N_BRASS):                                                       # brass: from the torn ends of wall and rail
            n = ends[int(rng.choice(len(ends), p=np.array([.7, .1, .1, .1][:len(ends)]) / sum([.7, .1, .1, .1][:len(ends)])))]; b = N[n]; a0 = {'R3': rng.choice([342., 342., 351., 362.6, 305.]), 'R0': 160., 'R1': rng.choice([160., 230.]), 'R2': rng.choice([230., 305.])}[n]; p = geo.pol(.193 if a0 in (342., 351., 362.6) else .175, math.radians(a0)); s = rng.exponential(.5)
            emit(b, np.array([*p, rng.uniform(.002, .058)]) - S[n]['com'], rng.normal(0, 1, 3) * s + [0, 0, .2], int(rng.integers(*KINDS['brass'])), rng.uniform(.0012, .0045))
    bo = [b for n, b in N.items() if n[0] == 'B' and row[b] >= 0]
    for _ in range(N_STEEL if bo else 0):                                             # steel: from the necks of the bolts
        b = bo[int(rng.integers(len(bo)))]; s = S[names[b]]; a = rng.uniform(0, 6.28); emit(b, np.array([s['axis_xy'][0] + .0035 * math.cos(a), s['axis_xy'][1] + .0035 * math.sin(a), .0638]) - s['com'], np.array([math.cos(a), math.sin(a), 0]) * rng.exponential(.8) + rng.normal(0, .25, 3), int(rng.integers(*KINDS['steel'])), rng.uniform(.0007, .0025))
    D = {k: np.array(v) for k, v in R.items()}; n = len(D['t']); D['v'] = np.clip(D['v'], -14, 14); rest = D['size'] * .22                                                   # height of the middle when it lies flat
    ax = rng.normal(size=(n, 3)); D['axis'] = ax / np.linalg.norm(ax, axis=1)[:, None]; D['spin'] = rng.lognormal(3.2, .8, n) * (.0015 / np.maximum(D['size'], .0006)) ** .5; q0 = rng.normal(size=(n, 4)); D['q0'] = q0 / np.linalg.norm(q0, axis=1)[:, None]; D['yaw'] = rng.uniform(0, 6.28, n); D['id'] = np.arange(n); legs = []                      # throw pieces: start time, place, speed
    p, v, t0 = D['p'].copy(), D['v'].copy(), D['t'].copy(); p[:, 2] = np.maximum(p[:, 2], rest)
    for k in range(3):
        tf = (v[:, 2] + np.sqrt(v[:, 2] ** 2 + 2 * G * np.maximum(p[:, 2] - rest, 0))) / G; legs.append((t0, p, v)); pe = p + v * tf[:, None]; pe[:, 2] = rest; vz = np.abs(v[:, 2] - G * tf); t0 = t0 + tf; p = pe; e = rng.uniform(.18, .36, n) * (.7 if k else 1); f = rng.uniform(.35, .65, n)
        v = np.stack([v[:, 0] * f + rng.normal(0, .06, n) * vz, v[:, 1] * f + rng.normal(0, .06, n) * vz, vz * e], 1)
    D['legs'] = legs; D['t_rest'] = t0; D['p_rest'] = p; D['v_rest'] = v * [.6, .6, 0]; D['slide'] = rng.uniform(.03, .09, n); D['rest'] = rest; return D
def state(D, t):
    """places and turns of all crumbs at real time t. -> p (n,3), q (n,4), there (n)"""
    n = len(D['t']); p = np.empty((n, 3)); s = D['slide']; u = np.clip((t - D['t_rest']) / s, 0, None); w = np.minimum(u, 1); p[:] = D['p_rest'] + D['v_rest'] * (s * (w - w * w / 2))[:, None]
    for k in (2, 1, 0): t0, a, v = D['legs'][k]; te = D['t_rest'] if k == 2 else D['legs'][k + 1][0]; m = t < te; dt = np.maximum(t - t0, 0)[:, None]; c = a + v * dt; c[:, 2] -= .5 * G * dt[:, 0] ** 2; p[m] = c[m]
    p[:, 0] = np.clip(p[:, 0], geo.ROOM_X0 + .01, geo.ROOM_X1 - .01); p[:, 1] = np.clip(p[:, 1], geo.ROOM_Y0 + .01, geo.ROOM_Y1 - .01)
    t1 = D['legs'][1][0]; T = np.maximum(D['t_rest'] + s * .5 - t1, .02); y = np.clip((t - t1) / T, 0, 1); air = np.clip(np.minimum(t, t1) - D['t'], 0, None); ang = D['spin'] * (air + T * (y - y * y / 2)); end = D['spin'] * (np.clip(t1 - D['t'], 0, None) + T / 2)      # spins freely, slows from the first bounce on
    q = qmul(qaxis(D['axis'], ang), D['q0']); qe = qmul(qaxis(D['axis'], end), D['q0']); fl = qaxis(np.tile([0., 0, 1], (n, 1)), D['yaw']); r = qmul(fl, qe * [1, -1, -1, -1]); r = r * np.where(r[:, :1] < 0, -1, 1); a = 2 * np.arccos(np.clip(r[:, 0], -1, 1)); u3 = r[:, 1:] / np.maximum(np.linalg.norm(r[:, 1:], axis=1), 1e-9)[:, None]; q = qmul(qaxis(u3, a * y * y * (3 - 2 * y)), q); there = t >= D['t']; p[~there] = (0, 0, -3); return p, q, there

# ------------------------------------------------------------------ Blender side
def sliver_objects(col, mats):
    """MS_00 .. MS_09: curled shavings, 1 mm long at scale 1; the first six brass, four steel"""
    import bpy, metal, broken
    out = []
    for i in range(10):
        r = np.random.default_rng(900 + i); S = metal.box((.0005, r.uniform(.00006, .00016), r.uniform(.00002, .00005)), .000012, (22, 3, 1), 1); V = S.V[0]; x = V[:, 0] * 1000; w = np.interp(x, np.linspace(-.5, .5, 7), np.r_[.15, r.uniform(.6, 1.2, 5), .1]); V[:, 1] = V[:, 1] * w + .00005 * np.sin(x * r.uniform(4, 9)); a = x * r.uniform(.5, 2.2); R = .001 / max(abs(np.ptp(a)), .3); z = V[:, 2].copy(); V[:, 0] = (R + z) * np.sin(a); V[:, 2] = (R + z) * np.cos(a) - R; tw = x * r.uniform(-1, 1); y, z = V[:, 1].copy(), V[:, 2].copy(); V[:, 1] = y * np.cos(tw) - z * np.sin(tw); V[:, 2] = y * np.sin(tw) + z * np.cos(tw); V -= (V.max(0) + V.min(0)) / 2
        o = broken.soup_object(col, 'MS_%02d' % i, [S], (0, 0, 0), [mats[0 if i < 6 else 1]] * 2, 50); o.location = (0, 0, 0); out.append(o)
    return out
def _nodes(src):
    import bpy
    g = bpy.data.node_groups.new('CrumbNodes', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); L = g.links; nd = lambda k: g.nodes.new(k)
    def named(name, ty): n = nd('GeometryNodeInputNamedAttribute'); n.data_type = ty; n.inputs['Name'].default_value = name; return n.outputs['Attribute']
    def m(op, a, b=0., c=None):
        n = nd('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def mix(ty, f, a, b):
        n = nd('ShaderNodeMix'); n.data_type = ty; s = lambda k: next(x for x in n.inputs if x.enabled and x.name == k); L.new(f, s('Factor')); L.new(a, s('A')); L.new(b, s('B')); return next(x for x in n.outputs if x.enabled)
    fr = nd('GeometryNodeInputSceneTime').outputs['Frame']; t = m('MULTIPLY', m('SUBTRACT', fr, m('FLOOR', m('ADD', fr, .5))), 4.); clamp = lambda x: m('MINIMUM', m('MAXIMUM', x, 0.), 1.); back, fwd = clamp(m('MULTIPLY', t, -1.)), clamp(t)
    three = lambda n, ty, mt: mix(mt, fwd, mix(mt, back, named(n + '1', ty), named(n + '0', ty)), named(n + '2', ty)); col = nd('GeometryNodeCollectionInfo'); col.inputs['Collection'].default_value = src; col.inputs['Separate Children'].default_value = True; col.inputs['Reset Children'].default_value = True
    sp = nd('GeometryNodeSetPosition'); i = nd('GeometryNodeInstanceOnPoints'); gi, go = nd('NodeGroupInput'), nd('NodeGroupOutput'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(three('p', 'FLOAT_VECTOR', 'VECTOR'), sp.inputs['Position']); L.new(sp.outputs[0], i.inputs['Points']); L.new(col.outputs[0], i.inputs['Instance']); i.inputs['Pick Instance'].default_value = True; L.new(named('kind', 'INT'), i.inputs['Instance Index']); L.new(three('q', 'QUATERNION', 'ROTATION'), i.inputs['Rotation']); L.new(named('size', 'FLOAT'), i.inputs['Scale']); L.new(i.outputs[0], go.inputs[0]); return g
def build(B, D, col=None):
    """B: dict from build_broken (GC_00 .. GC_11). The sources go into a collection of their own that is not drawn"""
    import bpy, broken
    M = broken.materials() if 'R0' not in B else dict(tear=B['R0'].data.materials[1], tear_steel=B['B_00h'].data.materials[1] if 'B_00h' in B else broken.materials()['tear_steel']); src = bpy.data.collections.new('crumb_sources')
    for n in sorted(k for k in B if k[:3] == 'GC_'):                                                       # copies, because the originals are hidden
        o = bpy.data.objects.new(n.replace('GC', 'CR'), B[n].data); src.objects.link(o)
    sliver_objects(src, (M['tear'], M['tear_steel'])); n = len(D['t']); me = bpy.data.meshes.new('CRUMBS'); me.vertices.add(n)
    for k in range(3): me.attributes.new('p%d' % k, 'FLOAT_VECTOR', 'POINT'); me.attributes.new('q%d' % k, 'QUATERNION', 'POINT')
    me.attributes.new('id', 'INT', 'POINT').data.foreach_set('value', D['id'].astype(np.int32)); me.attributes.new('kind', 'INT', 'POINT').data.foreach_set('value', D['kind'].astype(np.int32)); me.attributes.new('size', 'FLOAT', 'POINT').data.foreach_set('value', (D['size'] * 1000).astype(np.float32))
    o = bpy.data.objects.new('CRUMBS', me); (col or bpy.context.scene.collection).objects.link(o); o.modifiers.new('crumbs', 'NODES').node_group = _nodes(src); return o
def load_frame(o, D, real3, calm=None):
    me = o.data; S = [state(D, float(t)) for t in real3]; there = S[2][2]; ref = S[0][1]
    PQ = [(np.where(_[:, None], p, np.where(there[:, None], D['p'], p)), np.where((q * ref).sum(1)[:, None] < 0, -q, q)) for p, q, _ in S]
    if calm is not None: c = calm(PQ[0][0], PQ[2][0])[:, None]; PQ = [tuple(np.where(c, m, x) for m, x in zip(PQ[1], s)) for s in PQ]          # see machine/balls.py
    for k, (p, q) in enumerate(PQ): me.attributes['p%d' % k].data.foreach_set('vector', p.astype(np.float32).ravel()); me.attributes['q%d' % k].data.foreach_set('value', q.astype(np.float32).ravel())
    me.update_tag(); me.update(); h = not there.any()
    if o.hide_render != h: o.hide_render = h

def fake():
    """a made-up burst for tests"""
    S = json.load(open(os.path.join(HERE, 'shapes.json')))['pieces']; names = np.array([p['name'] for p in S]); x0 = np.array([p['com'] for p in S]) + [0, 0, geo.Z0]; F = 300; u = np.linspace(0, 1, F); t = .0 + .12 * u ** 2 + 1.1 * np.clip((u - .6) / .4, 0, 1) ** 2; r = np.stack([t - 1e-5, t, t + 1e-5], 1); c = x0 - [*geo.pol(.12, 0), geo.Z0 - .05]; d = np.linalg.norm(c, axis=1); v = c / d[:, None] * 2.6 * np.exp(-d / .25)[:, None] + [0, 0, 1.2]; rel = .002 + d * .02; tt = np.clip(t[:, None] - rel, 0, None); x = x0 + v * tt[..., None]; x[..., 2] -= .5 * G * tt ** 2; x[..., 2] = np.maximum(x[..., 2], .006); q = np.zeros((F, len(S), 4)); a = tt * 9; q[..., 0] = np.cos(a / 2); q[..., 1] = np.sin(a / 2); return dict(names=names, x=x, q=q), r
if __name__ == '__main__':
    import time
    P, r = fake(); t = time.time(); D = prepare(P, r); print('crumbs', len(D['t']), 'prepared %.1f s' % (time.time() - t), 'mm size', np.round(np.percentile(D['size'], [0, 25, 50, 75, 95, 100]) * 1e3, 2), 'lies still after s %.2f .. %.2f' % (D['t_rest'].min(), D['t_rest'].max())); T = np.linspace(0, 2.5, 5001); q0 = None; jump = 0; low = 9; turn = 0; p0 = None
    for a in T[::1]:
        p, q, on = state(D, a); low = min(low, (p[on, 2] - D['rest'][on]).min(initial=9))
        if p0 is not None: m = on & was; jump = max(jump, (np.linalg.norm(p - p0, axis=1)[m]).max(initial=0)); turn = max(turn, (1 - np.abs((q * q0).sum(1)[m])).max(initial=0))
        p0, q0, was = p, q, on
    print('largest move in 0.5 ms: %.2f mm (speed limit 14 m/s = 7 mm x sqrt 3)' % (jump * 1e3), 'lowest above rest height mm %.4f' % (low * 1e3), 'largest turn 1-|dot| %.4f' % turn, 'moving at the end', int((np.linalg.norm(state(D, 6.)[0] - state(D, 5.9)[0], axis=1) > 1e-9).sum()))
