"""clearance proof on the processor, in parts that run side by side: blender ... -P check.py -- lap K OF | gate | static"""
import bpy, sys, math, time, numpy as np
sys.path[:0] = ['/root/work/ball', __import__('os').path.dirname(__import__('os').path.abspath(__file__))]; import geo, machine; ARG = sys.argv[sys.argv.index('--') + 1:]; PART = ARG[0]
from mathutils.bvhtree import BVHTree; from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); O = machine.build(); bpy.context.view_layer.update(); TAU = 2 * math.pi
def geom(n):
    me = O[n].data; a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); M = np.array(O['M_root'].matrix_world.inverted() @ O[n].matrix_world); return a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], [tuple(p.vertices) for p in me.polygons]
G = {n: geom(n) for n in O if O[n].type == 'MESH'}; tree = lambda V, F: BVHTree.FromPolygons(V.tolist(), F, epsilon=0.); BT = {n: tree(*G[n]) for n in G}
def vol(n):
    me = O[n].data; import bmesh; b = bmesh.new(); b.from_mesh(me); op = sum(1 for e in b.edges if not e.is_manifold); v = b.calc_volume(signed=True); b.free(); return v, op
OPEN = []
if PART == 'static':
  for n in ('M_counter_frame', 'M_wall', 'M_base', 'M_floor', 'M_lid', 'M_rail', 'M_arm', 'M_gate', 'M_slat_00', 'M_wheel_0', 'M_bolt_00', 'M_guide_lip', 'M_guide_gate', 'M_drive', 'M_cover_glass', 'M_wall_screws', 'M_rail_screws'): v, op = vol(n); print(f'{n}: volume {v * 1e6:.2f} cm3, open edges {op}'); OPEN.append(n) if op and n != 'M_wheel_0' else None
  print('wall z, r range', np.abs(G['M_wall'][0][:, 2].min()), G['M_wall'][0][:, 2].max(), np.hypot(*G['M_wall'][0][:, :2].T).min(), np.hypot(*G['M_wall'][0][:, :2].T).max())
def near(V, T, best, tag):
    d = min(T.find_nearest(p)[3] for p in V.tolist()); 
    if d < best[0]: best[0], best[1] = d, tag
bad = []; res = {}; VA, FA = G['M_arm']; step = 1; low = VA; t0 = time.time()
rot = lambda V, a: V @ np.array(Matrix.Rotation(a, 3, 'Z')).T
# arm in its own frame stays; everything else turns the other way. Whole-surface overlap test every 0.5 deg
sub = VA[np.random.default_rng(0).choice(len(VA), 5000, False)]; ext = np.concatenate([VA[np.argsort(VA[:, 2])[:150]], VA[np.argsort(-VA[:, 2])[:150]], VA[np.argsort(-np.hypot(VA[:, 0], VA[:, 1]))[:300]]])
for k in (range(int(ARG[1]), 720, int(ARG[2])) if PART == 'lap' else ()):
    arm = k * TAU / 720; T = tree(rot(VA, -arm), FA)
    for n in ('M_floor', 'M_lid', 'M_rail', 'M_wall', 'M_cover', 'M_cover_glass'):
        if T.overlap(BT[n]): bad.append((n, round(math.degrees(arm), 1)))
    if k // int(ARG[2]) % 10 == 0:
        P = rot(np.vstack([sub, ext]), -arm)
        for n in ('M_floor', 'M_lid', 'M_rail', 'M_wall'): near(P, BT[n], res.setdefault('arm - ' + n, [9, 0]), round(math.degrees(arm), 1))
    for i in range(geo.N_SLATS):
        V, F = G[f'M_slat_{i:02d}']; h = geo.slat_height(i, arm)
        if h > .999: d = abs((geo.slat(i)[0][0] * geo.f_dir(arm)[0] + geo.slat(i)[0][1] * geo.f_dir(arm)[1]))
        if h > .999 and (d > .05 or geo.slat(i)[0][0] * geo.e_dir(arm)[0] + geo.slat(i)[0][1] * geo.e_dir(arm)[1] < -.02): continue
        W = V + (0, 0, (h - 1) * geo.DROP)
        if T.overlap(tree(W, F)): bad.append((f'slat {i}', round(math.degrees(arm), 1)))
        near(W, T, res.setdefault('arm - slats', [9, 0]), (i, round(math.degrees(arm), 1), round(h, 2)))
# how low must the gate be for each arm angle: highest height that keeps 0.8 mm to the arm
V, F = G['M_gate']
if PART == 'gate': print('gate: arm angle (deg) -> highest allowed height')
for deg in (np.arange(-8, 6.01, .5) if PART == 'gate' else ()):
    T = tree(rot(VA, -math.radians(deg)), FA); ok = [h for h in np.linspace(0, 1, 41) if min(T.find_nearest(p)[3] for p in (V + (0, 0, (h - 1) * geo.DROP))[::3].tolist()) > .0008 and not T.overlap(tree(V + (0, 0, (h - 1) * geo.DROP), F))]
    print(f'  {deg:5.1f}: {max(ok) if ok else "NONE":}', end='')
for h in (np.linspace(0, 1, 23) if PART == 'static' else ()):
    for names, stat in ((['M_gate'], ('M_floor', 'M_base', 'M_rail', 'M_wall', 'M_guide_gate')), ([f'M_slat_{i:02d}' for i in range(geo.N_SLATS)], ('M_floor', 'M_rail', 'M_guide_lip'))):
        for n in names:
            W = G[n][0] + (0, 0, (h - 1) * geo.DROP); t = tree(W, G[n][1])
            for s in stat:
                if t.overlap(BT[s]): bad.append((n, s, round(h, 2)))
                near(W[::2], BT[s], res.setdefault(f'{n[:6]} - {s}', [9, 0]), round(h, 2))
if PART == 'static':
    for i in range(geo.N_SLATS - 1):
        for d in (0, .4): near(G[f'M_slat_{i:02d}'][0] - (0, 0, d * geo.DROP), BT[f'M_slat_{i + 1:02d}'], res.setdefault('slat - next slat', [9, 0]), i)
    R = geo.WHEEL_AXIS_R
    for k in range(4):
        V, F = G[f'M_wheel_{k}']; near(V[::5], BT['M_wall'], res.setdefault('wheel - wall', [9, 0]), k); near(V[::5], BT['M_counter_frame'], res.setdefault('wheel - frame', [9, 0]), k)
        for s in ('M_wall', 'M_counter_frame'):
            if BT[f'M_wheel_{k}'].overlap(BT[s]): bad.append((f'wheel {k}', s))
    for a_, b_ in (('M_counter_frame', 'M_wall'), ('M_floor', 'M_wall'), ('M_floor', 'M_base'), ('M_lid', 'M_wall'), ('M_spokes', 'M_guide_lip'), ('M_guide_gate', 'M_base'), ('M_legs', 'M_guide_lip'), ('M_floor', 'M_drive_steel'), ('M_rail', 'M_floor'), ('M_counter_frame', 'M_bolt_11'), ('M_counter_frame', 'M_bolt_00'), ('M_counter_frame', 'M_nut_11'), ('M_counter_frame', 'M_nut_00'), ('M_rail_washers', 'M_guide_lip'), ('M_rail_screws', 'M_guide_gate'), ('M_rail_washers', 'M_base'), ('M_rail_screws', 'M_rail'), ('M_wall_screws', 'M_counter_frame'), ('M_wall_screws', 'M_wheel_0'), ('M_wall_screws', 'M_base'), ('M_rail_washers', 'M_spokes')): print(a_, b_, 'overlap' if BT[a_].overlap(BT[b_]) else 'free')
if PART == 'static':
    V = G['M_rail'][0]; bad += OPEN; r_ = np.hypot(V[:, 0], V[:, 1]); print('rail r %.5f .. %.5f, top %.5f' % (r_[V[:, 2] < .0539].min(), r_.max(), V[:, 2].max()))
    from mathutils import Vector
    def through(n, p, d): return BT[n].ray_cast(Vector(p), Vector(d), .02)[0] is None
    ops = [through('M_rail', (*geo.pol(.165, f), z), (*geo.e_dir(f), 0)) for f in geo.rail_slots() for z in (.006, .027, .048)]; webs = [through('M_rail', (*geo.pol(.165, f + math.radians(3.305 / 2)), .027), (*geo.e_dir(f + math.radians(3.305 / 2)), 0)) for f in geo.rail_slots()[:-1]]; print('rail slots open', sum(ops), 'of', len(ops), ', webs open', sum(webs)); bad += ['slots'] * (sum(ops) != len(ops) or sum(webs) > 0)
    so = [through(f'M_slat_{i:02d}', (geo.slat(i)[0][0] + .01 * geo.slat(i)[1][1], geo.slat(i)[0][1] - .01 * geo.slat(i)[1][0], .027), (-geo.slat(i)[1][1], geo.slat(i)[1][0], 0)) for i in range(geo.N_SLATS)]; print('slat slots open', sum(so)); bad += ['slat slots'] * (sum(so) != geo.N_SLATS)
print('\n%s done %.0f s, BAD' % (ARG, time.time() - t0), len(bad), bad[:20]); [print(f'{k}: smallest {v[0] * 1000:.3f} mm at {v[1]}') for k, v in sorted(res.items())]
