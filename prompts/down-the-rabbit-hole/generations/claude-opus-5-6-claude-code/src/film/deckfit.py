"""bl deckfit.py -- <film.blend> [layout.json] : the loose things on the library's walkways (book piles, globes, cages, hourglasses, lamps): how near they come to the railing in front of them and to
the bookcases behind them. With a layout file it moves those that touch and writes the file back."""
import bpy, sys, os, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); L = json.load(open(a[1])) if len(a) > 1 else None
LOOSE = ('BK_stack', 'PRP_globe', 'PRP_birdcage', 'PRP_hourglass', 'LAMPV_moderator', 'LAMPV_table'); hull = {}
def points(c):
    """the outline points of an asset seen from above, up to 1 m"""
    if c.name not in hull:
        P = []
        for o in c.all_objects:
            if o.type != 'MESH' or not o.data.vertices: continue
            v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); m = np.array(o.matrix_world); P.append(v @ m[:3, :3].T + m[:3, 3])
        P = np.concatenate(P); P = P[::max(1, len(P) // 60000)]; hull[c.name] = P
    return hull[c.name]
top = {}
for o in bpy.data.objects:
    if o.name.startswith('deck') and o.type == 'MESH': v = np.array([p.co[:] for p in o.data.vertices]); r = np.hypot(v[:, 0], v[:, 1]); top[round(float(v[:, 2].max()), 2)] = (float(r.min()), float(r.max()))
print('DECKS', {k: (round(v[0], 3), round(v[1], 3)) for k, v in sorted(top.items(), reverse=True)})
cases = [(o, points(o.instance_collection)) for o in bpy.data.collections['library'].objects if o.instance_type == 'COLLECTION' and o.name.startswith(('I_JNR_lib_bay', 'I_JNR_lib_glazed', 'I_JNR_lib_arch', 'I_JNR_lib_ladder'))]
CW = []
for o, p in cases:
    m = np.array(o.matrix_world); q = p @ m[:3, :3].T + m[:3, 3]; CW.append((q[:, 2].min(), q[:, 2].max(), np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1]), o.name, q[:, 2]))
for o in bpy.data.objects:                                       # the plain wall counts as furniture too
    if o.type == 'MESH' and o.name.startswith('sh_lib'):
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); m = np.array(o.matrix_world); q = v @ m[:3, :3].T + m[:3, 3]
        CW.append((q[:, 2].min(), q[:, 2].max(), np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1]), o.name, q[:, 2])); print('DECK wall', o.name, 'z %.2f to %.2f, r %.2f to %.2f' % (q[:, 2].min(), q[:, 2].max(), CW[-1][3].min(), CW[-1][3].max()))
RW = []
for o in bpy.data.collections['library'].objects:
    if o.instance_type == 'COLLECTION' and o.name.startswith('I_JNR_lib_rail'):
        m = np.array(o.matrix_world); q = points(o.instance_collection)[::5] @ m[:3, :3].T + m[:3, 3]; RW.append((q[:, 2].min(), np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])))
moved = {}; n = 0; T = []
for c in ('library', 'lamps'):
    for o in bpy.data.collections[c].objects:
        if o.instance_type != 'COLLECTION' or not o.name[2:].startswith(LOOSE): continue
        m = np.array(o.matrix_world); z = m[2, 3]; k = min(top, key=lambda t: abs(t - z))
        if abs(k - z) > 0.05: continue
        q = points(o.instance_collection) @ m[:3, :3].T + m[:3, 3]; mid = math.atan2(m[1, 3], m[0, 3]); r = np.hypot(q[:, 0], q[:, 1]); th = (np.arctan2(q[:, 1], q[:, 0]) - mid + math.pi) % (2 * math.pi) - math.pi
        T.append(dict(o=o, z=k, h=q[:, 2].max() - z, mid=mid, r0=r[q[:, 2] < z + 1].min(), r1=r.max(), t0=th.min(), t1=th.max(), dr=0.0, dt=0.0, lamp=c == 'lamps', rail=top[k][0] + 0.03, rc=math.hypot(m[0, 3], m[1, 3])))
def behind(t):
    """nearest furniture behind it at the place it now has"""
    b = 9.0; who = ''
    for z0, z1, ct, cr, nm, cz in CW:
        if z0 > t['z'] + 0.6 or z1 < t['z'] + 0.05: continue
        d = (ct - t['mid'] - t['dt'] + math.pi) % (2 * math.pi) - math.pi; s = (d > t['t0'] - 0.01) & (d < t['t1'] + 0.01) & (cz > t['z']) & (cz < t['z'] + t['h'])
        if s.any() and cr[s].min() < b: b = float(cr[s].min()); who = nm
    return b, who
def front(t):
    """how far the railing reaches in at the place it now has (its straight pieces stand further in at their ends)"""
    b = 0.0
    for z0, ct, cr in RW:
        if abs(z0 - t['z']) > 0.3: continue
        d = (ct - t['mid'] - t['dt'] + math.pi) % (2 * math.pi) - math.pi; s = (d > t['t0'] - 0.01) & (d < t['t1'] + 0.01)
        if s.any(): b = max(b, float(cr[s].max()))
    return b
def beside(t):
    """another loose thing at the same place"""
    for u in T:
        if u is t or u['z'] != t['z']: continue
        d = (u['mid'] + u['dt'] - t['mid'] - t['dt'] + math.pi) % (2 * math.pi) - math.pi
        if d + u['t0'] < t['t1'] + 0.012 and d + u['t1'] > t['t0'] - 0.012 and u['r0'] + u['dr'] < t['r1'] + t['dr'] + .01 and u['r1'] + u['dr'] > t['r0'] + t['dr'] - .01: return u['o'].name
for t in T:
    if t['lamp']: continue                                   # statics.py finds no lamp in the railing
    b, w = behind(t); s = beside(t); rail = front(t); need = max(0.0, rail + 0.012 - t['r0']); bad = []
    if need > 0: bad.append(f'rail {t["r0"] - rail:+.3f}')
    if t['r1'] + need > b - 0.012: bad.append(f'behind {b - t["r1"]:+.3f} {w}')
    if s: bad.append('beside ' + s)
    if not bad: continue
    t['dr'] = need
    for j in range(200):                                     # step along the walkway, a little to one side and the other, until it stands free
        t['dt'] = (0.04 * ((j + 1) // 2) * (1 if j % 2 else -1)) / t['rc']
        t['dr'] = max(0.0, front(t) + 0.012 - t['r0'])
        if t['r1'] + t['dr'] < behind(t)[0] - 0.012 and not beside(t): break
    else: bad.append('NO PLACE')
    print(f'DECK {t["o"].name:26s} z {t["z"]:7.2f} {"; ".join(bad)} -> out {t["dr"]:.3f} m, along {t["dt"] * t["rc"]:+.2f} m'); moved[t['o'].name] = (float(t['dr']), float(t['dt']))
print('DECK', len(T), 'things,', len(moved), 'to move')
if L:
    from mathutils import Matrix, Vector
    for p in L['pieces']:
        if p[3] in moved:
            dr, dt = moved[p[3]]; m = Matrix((p[2][0:4], p[2][4:8], p[2][8:12], p[2][12:16])); d = Vector((m[0][3], m[1][3], 0)).normalized() * dr
            m = Matrix.Rotation(dt, 4, 'Z') @ Matrix.Translation(d) @ m; p[2] = [round(float(x), 7) for r in m for x in r]
    L['nudged'] = {k: [round(x, 4) for x in v] for k, v in moved.items()}; json.dump(L, open(a[1], 'w')); print('DECK written', a[1])
