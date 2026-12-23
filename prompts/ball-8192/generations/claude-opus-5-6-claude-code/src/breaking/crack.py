"""The first hair crack in the whole lid (film 36.8 .. 38.6 s).
  import crack
  c = crack.build_crack(M_lid_object)     # object CRACK, child of the lid's parent; follows the lid's shape key 'bow' by itself
  crack.set_run(c, 0 .. 1)                # by hand: how far it has run (0 = nothing to see)
  crack.key_run(c, first=36.8, fps=60)    # or: three quick jumps with rests, on F-curves
The path runs along edges of L pieces (crack_path.json), bent by the same field as the pieces, so the later break agrees with it."""
import bpy, sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE, os.path.join(os.path.dirname(HERE), 'machine')]
import geo, broken_glass as G
from nodes import NT
JUMPS = [(0., .055, 0., .37), (.78, .050, .37, .71), (1.62, .070, .71, 1.)]      # start (s after `first`), how long, from, to

def _soft(P, cut=.0030, rounds=3):
    """rounds the corners of the path a little (at most about 1 mm away from the true edges)"""
    P = np.array(P, float)
    for _ in range(rounds):
        out = [P[0]]
        for a, b in zip(P[:-1], P[1:]): l = np.linalg.norm(b - a); k = min(.25, cut / l); out += [a + (b - a) * k, b - (b - a) * k]
        P = np.array(out + [P[-1]])
    return P
def _sheet(P, start, total, z0, z1, seed, step=.0008, nb=15):
    """closed paper-thin gap along the path; normals point into the gap. -> verts, quads, run (0 .. 1 of the whole crack), ck"""
    rng = np.random.default_rng(seed); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(L[-1] / step); s = np.linspace(0, L[-1], n); C = np.stack([np.interp(s, L, P[:, k]) for k in (0, 1)], 1); T = np.gradient(C, axis=0)
    for _ in range(6): T[1:-1] = (T[:-2] + T[1:-1] * 2 + T[2:]) / 4
    T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); b = np.linspace(0, 1, nb); S, B = np.meshgrid(s, b, indexing='ij')
    lean = .0009 * np.sin(s * 55 + seed) + .0006 * np.sin(s * 131 + 2 * seed); curl = .0004 * np.sin(s * 240 + 1.3 * seed); off = lean[:, None] * (B - .5) * 2 + curl[:, None] * (1 - (2 * B - 1) ** 2); h = np.sqrt(np.maximum(4 * B * (1 - B), 0)) * 5e-6 * np.minimum(1, (L[-1] - S) / .012 + .02)
    c = C[:, None] + N[:, None] * off[..., None]; z = z0 + (z1 - z0) * B; V = np.concatenate([np.dstack([c + N[:, None] * k * h[..., None], z]).reshape(-1, 3) for k in (1, -1)]); i = np.arange(n * nb).reshape(n, nb); m = n * nb; q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    a = np.r_[i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]]; e = np.roll(a, -1); F = np.concatenate([q, q[:, ::-1] + m, np.stack([e, a, a + m, e + m], 1)]); k = len(q) // 2
    if np.cross(V[q[k, 1]] - V[q[k, 0]], V[q[k, 3]] - V[q[k, 0]])[:2] @ N[n // 2] > 0: F = F[:, ::-1]
    front = .010 * (2 * B - 1.25) ** 2 * .6                                           # the front is bowed: the middle of the glass runs ahead
    run = (start + S + front) / total; ck = np.stack([S.ravel(), B.ravel(), np.full(m, (seed * .37) % 1)], 1); return V, F, np.r_[run.ravel(), run.ravel()], np.r_[ck, ck]
def crack_material():
    m = G.glass_material('BRK first crack', crack=True); t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); old = o.inputs[0].links[0].from_socket
    a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'run'; b = t.nodes.new('ShaderNodeAttribute'); b.attribute_type = 'OBJECT'; b.attribute_name = 'front'; g = t.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; t.links.new(a.outputs[2], g.inputs[0]); t.links.new(b.outputs[2], g.inputs[1])
    tr = t.nodes.new('ShaderNodeBsdfTransparent'); x = t.nodes.new('ShaderNodeMixShader'); t.links.new(g.outputs[0], x.inputs[0]); t.links.new(old, x.inputs[1]); t.links.new(tr.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); return m
def build_crack(lid=None, col=None):
    d = json.load(open(os.path.join(HERE, 'crack_path.json'))); M, F = _soft(d['main']), _soft(d['fork']); l = lambda P: float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()); tot = max(l(M), d['fork_at'] + l(F)) + .012; z0, z1 = geo.DEPTH + .00025, geo.DEPTH + geo.LID_T - .00025; V, Q, R, C = [], [], [], []; n = 0
    away = (F[1] - F[0]) / np.linalg.norm(F[1] - F[0]); F = F.copy(); F[0] = F[0] + away * .00035                                 # the fork starts a hair beside the main crack
    for P, st, sd in ((M, 0., 1), (F, d['fork_at'] + .004, 2)): v, f, r, c = _sheet(P, st, tot, z0, z1, sd); V.append(v); Q.append(f + n); R.append(r); C.append(c); n += len(v)
    V = G.warp('L', np.concatenate(V)); Q = np.concatenate(Q); me = bpy.data.meshes.new('CRACK'); me.from_pydata(V.tolist(), [], Q.tolist()); me.shade_smooth(); me.materials.append(crack_material())
    me.attributes.new('run', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(R).astype(np.float32)); me.attributes.new('ck', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.concatenate(C).astype(np.float32).ravel()); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel())
    o = bpy.data.objects.new('CRACK', me); (col or (lid.users_collection[0] if lid else bpy.context.scene.collection)).objects.link(o); o['front'] = 0.; o.shape_key_add(name='Basis', from_mix=False); k = o.shape_key_add(name='bow', from_mix=False); r = np.hypot(V[:, 0], V[:, 1]); W = V.copy(); W[:, 2] += np.where(r < geo.R_IN, (1 - np.minimum(r / geo.R_IN, 1) ** 2) ** 2, 0); k.data.foreach_set('co', W.astype(np.float32).ravel()); k.slider_min, k.slider_max = -1, 1
    if lid is None: o.location = (0, 0, geo.Z0); return o
    o.parent = lid.parent; o.location = lid.location
    if lid.data.shape_keys and 'bow' in lid.data.shape_keys.key_blocks:
        v = k.driver_add('value').driver; v.type = 'SUM'; x = v.variables.new(); x.name = 'b'; x.targets[0].id_type = 'KEY'; x.targets[0].id = lid.data.shape_keys; x.targets[0].data_path = 'key_blocks["bow"].value'
    return o
def set_run(o, x): o['front'] = float(x); o.update_tag(); h = x <= 0; o.hide_render = h if o.hide_render != h else o.hide_render
def run_at(t):
    """how far, t seconds after the first jump"""
    v = 0.
    for a, d, p, q in JUMPS:
        if t >= a: v = p + (q - p) * (1 - (1 - min(1, (t - a) / d)) ** 2)
    return v
def key_run(o, first=36.8, fps=60, frame0=0):
    """film second `first` is frame first * fps + frame0"""
    f0 = first * fps + frame0; o.animation_data_clear()
    for i in range(int((JUMPS[-1][0] + .2) * fps) + 1): o['front'] = run_at(i / fps); o.keyframe_insert('["front"]', frame=f0 + i)
    for h, f in ((True, f0 - 1), (False, f0)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
