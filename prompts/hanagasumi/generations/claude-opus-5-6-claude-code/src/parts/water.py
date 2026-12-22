"""All moving water: lake, moat, the stepped canal and its falls, the two outfalls and the great falls off the rim, the crag and islet falls, foam, drops and mist.
Water is real moving geometry wherever it breaks up. Patterns ride along with the flow: every place knows `tau`, the seconds since the water passed a fixed point, and a pattern is read at tau - t."""
from kit import *
import water_fx as X
CLOCKS = []                                                                    # shader inputs that follow film time
WIND = math.radians(22)                                                        # the way the breeze blows (polar), roughly from the sun
LIPS = [L.R0 + L.RW * k + L.RW - .95 for k in range(L.RN)] + [199.78]           # canal: where each terrace pours over its wall; the last one is the headwall at the lake
POOLS = [float(L.level(L.R0 + L.RW * k + 3)) - .8 for k in range(L.RN)] + [12.2, L.WATER]      # canal: water level of each terrace, the last reach, the lake
VLIP = 2.5
SMALL = dict(FLOAT='value', FLOAT_VECTOR='vector')

# ---------------------------------------------------------------- helpers
def clock(n): v = n('ShaderNodeValue'); CLOCKS.append((v.outputs[0], None)); return v.outputs[0]
def dial(n, fn): v = n('ShaderNodeValue'); CLOCKS.append((v.outputs[0], fn)); return v.outputs[0]
def vmath(n, op, a, b=None, **k): return n('ShaderNodeVectorMath', {0: a, **({1: b} if b is not None else {}), **k}, operation=op)
def smooth(n, a, b, x): return n('ShaderNodeMapRange', {0: x, 1: a, 2: b}, interpolation_type='SMOOTHSTEP').outputs[0]
def xyz(n, x=0.0, y=0.0, z=0.0): return n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z}).outputs[0]
def split(n, v): return n('ShaderNodeSeparateXYZ', {0: v}).outputs
def noise(n, v, scale, detail=3.0, rough=.55, dist=0.0, w=None):
    q = {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}
    return n('ShaderNodeTexNoise', q if w is None else {**q, 'W': w}, noise_dimensions='3D' if w is None else '4D').outputs[0]
def image(name, A, half=True):
    """numpy (rows, columns, 2..4) -> float image"""
    h, w, c = A.shape; q = np.ones((h, w, 4), 'f4'); q[..., :c] = A; im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.use_half_precision = half; im.pixels.foreach_set(q.ravel()); im.update(); return im
def put(me, **arrays):
    """Write co and attributes of an existing mesh."""
    for k, v in arrays.items():
        v = np.ascontiguousarray(v, 'f4').ravel()
        if k == 'co': me.vertices.foreach_set('co', v)
        else: a = me.attributes[k]; a.data.foreach_set(SMALL[a.data_type], v)
    me.update()
def quads(nr, nc): i = np.arange((nr - 1) * nc).reshape(-1, nc)[:, :-1].ravel(); return np.c_[i, i + 1, i + 1 + nc, i + nc]
def cloud(W, name, n, mat):
    """n round drops in one object. Set co, r, velocity with put()."""
    me = bpy.data.meshes.new(f'water_{name}'); me.vertices.add(n)
    for a, k in (('r', 'FLOAT'), ('velocity', 'FLOAT_VECTOR')): me.attributes.new(a, k, 'POINT')
    g = bpy.data.node_groups.new(me.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = NT(g); gi, go = N('NodeGroupInput'), N('NodeGroupOutput')
    r = next(o for o in N('GeometryNodeInputNamedAttribute', {'Name': 'r'}, data_type='FLOAT').outputs if o.enabled); p = N('GeometryNodeMeshToPoints', {'Mesh': gi.outputs[0], 'Radius': r}); g.links.new(N('GeometryNodeSetMaterial', {'Geometry': p.outputs[0], 'Material': mat}).outputs[0], go.inputs[0])
    ob = bpy.data.objects.new(me.name, me); ob.modifiers.new('drops', 'NODES').node_group = g; return W.link(ob)
def ground(W, x, y):
    """The finished ground if the terrain part is there, else the map."""
    if 'terrain' in W.cols and any(o.name.startswith('terrain_crag') for o in W.cols['terrain'].objects): import terrain_map as T; return T.ground(x, y)
    return L.height(x, y)
def skin(W, P, half, smax, step=.25, names=None):
    """The outline of the real rock along a line: height of the highest rock at or beyond each distance from P[0] (minus 900 past the last rock). None if there is no terrain."""
    if 'terrain' not in W.cols: return None
    P = np.asarray(P, 'f4'); d = P[1] - P[0]; d /= np.hypot(*d); S, Z = [], []
    for o in W.cols['terrain'].objects:
        if o.type != 'MESH' or o.modifiers or not len(o.data.vertices) or (names and not any(n in o.name for n in names)): continue
        co = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); a = (co[:, :2] - P[0]) @ d; b = (co[:, 0] - P[0][0]) * -d[1] + (co[:, 1] - P[0][1]) * d[0]; k = (np.abs(b) < half) & (a > -1) & (a < smax); S.append(a[k]); Z.append(co[k, 2])
    S, Z = np.concatenate(S) if S else np.zeros(0), np.concatenate(Z) if Z else np.zeros(0)
    if len(S) < 20: return None
    n = int(smax / step); top = np.full(n + 1, -900.0); np.maximum.at(top, np.clip((S / step).astype(int), 0, n), Z); top = np.maximum.accumulate(top[::-1])[::-1]; m = int((top > -899).sum()); h = np.hanning(11)[1:-1]; top[:m] = np.convolve(np.pad(top[:m], 4, 'edge'), h / h.sum(), 'valid'); return np.arange(n + 1) * step, top

# ---------------------------------------------------------------- materials
SHOT = ''; MIRROR = {'fly_in': 3.0, 'finale': 3.0}      # from high above real water mirrors only 7 % of the sky and the lake went black; these two shots get about 30 %
def surface(n, N, depth, deep, clear, foam=None, rough=.035, white=(.70, .71, .69, 1)):
    """Water seen from above: mirror by angle, clear where shallow, its own dark colour where deep. The light that goes in is let through so the bed is lit."""
    lp = n('ShaderNodeLightPath'); cam = lp.outputs['Is Camera Ray']; tint = n.mix(n.math('SUBTRACT', 1, n.math('EXPONENT', n.math('MULTIPLY', depth, -.9))), (1, 1, 1, 1), clear)
    through = n('ShaderNodeMixShader', {0: cam, 1: n('ShaderNodeBsdfTransparent', {0: tint}), 2: n('ShaderNodeBsdfRefraction', {'Color': tint, 'Roughness': 0.0, 'IOR': 1.333, 'Normal': N})})
    murk = n.math('SUBTRACT', 1, n.math('EXPONENT', n.math('MULTIPLY', depth, -1.05))); body = n('ShaderNodeMixShader', {0: murk, 1: through, 2: n('ShaderNodeBsdfDiffuse', {'Color': deep})})
    sh = n('ShaderNodeMixShader', {0: n('ShaderNodeFresnel', {'IOR': MIRROR.get(SHOT, 1.333), 'Normal': N}), 1: body, 2: n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1, 1), 'Roughness': rough, 'Normal': N})})
    if foam is not None: sh = n('ShaderNodeMixShader', {0: foam, 1: sh, 2: n('ShaderNodeBsdfDiffuse', {'Color': white, 'Normal': N})})
    return sh
def drops_mat(W, name='drops', col=(.86, .87, .86, 1)):
    return W.mat(name, lambda n: n('ShaderNodeMixShader', {0: .42, 1: n('ShaderNodeBsdfDiffuse', {'Color': col}), 2: n('ShaderNodeBsdfTranslucent', {'Color': col})}))
def sheet_mat(W):
    """Falling water: glassy where it is whole, white where it tears, holes where it runs thin."""
    def b(n):
        t = clock(n); u, tau, sd = split(n, n.attr('flow', out='Vector')); v = n.math('SUBTRACT', tau, t); cov, wh, soft = n.attr('cov'), n.attr('wh'), n.attr('soft')
        fine = noise(n, xyz(n, n.math('MULTIPLY', u, 7.0), n.math('MULTIPLY', v, 5.5), sd), 1.0, 5, .62, .35); hair = noise(n, xyz(n, n.math('MULTIPLY', u, 34.0), n.math('MULTIPLY', v, 9.0), n.math('ADD', sd, 9)), 1.0, 3, .6)
        q = n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', fine, .5), 1.9), n.math('MULTIPLY', n.math('SUBTRACT', hair, .5), .9)); a = n.math('MULTIPLY', smooth(n, .16, n.math('MULTIPLY_ADD', soft, .85, .60), n.math('ADD', cov, q)), n.math('MULTIPLY_ADD', soft, -.32, 1.0)); w = smooth(n, .25, 1.0, n.math('ADD', wh, n.math('MULTIPLY', q, 1.0)))
        N = n('ShaderNodeBump', {'Strength': .85, 'Distance': .06, 'Height': n.math('ADD', fine, n.math('MULTIPLY', hair, .5))}).outputs[0]; col = n.mix(smooth(n, .30, .66, n.math('ADD', n.math('MULTIPLY', fine, .55), n.math('MULTIPLY', hair, .45))), (.36, .42, .43, 1), (.80, .80, .78, 1))
        white = n('ShaderNodeMixShader', {0: .30, 1: n('ShaderNodeBsdfDiffuse', {'Color': col, 'Normal': N}), 2: n('ShaderNodeBsdfTranslucent', {'Color': col, 'Normal': N})}); glass = n('ShaderNodeMixShader', {0: n('ShaderNodeFresnel', {'IOR': 1.333, 'Normal': N}), 1: n('ShaderNodeBsdfTransparent', {0: (.50, .66, .60, 1)}), 2: n('ShaderNodeBsdfGlossy', {'Roughness': .08, 'Normal': N})})
        return a, n('ShaderNodeMixShader', {0: n.math('MULTIPLY_ADD', w, .90, .05), 1: glass, 2: white})
    return W.mat('sheet', b)
def stream_mat(W):
    """Running water: ripples and lacy foam carried by the flow."""
    def b(n):
        t = clock(n); f = n.attr('flow', out='Vector'); u, tau, sd = split(n, f); v = n.math('MULTIPLY', n.math('SUBTRACT', tau, t), 1.5); foam = n.attr('foam'); still = n('ShaderNodeNewGeometry').outputs['Position']
        c = xyz(n, u, v, sd); a1 = noise(n, c, 3.2, 5, .62, .4); a2 = noise(n, vmath(n, 'MULTIPLY', c, (1.0, .45, 1)).outputs[0], 7.5, 3, .6, .6); st = noise(n, still, 4.5, 2, .5, .3)
        cell = n('ShaderNodeTexVoronoi', {'Vector': vmath(n, 'ADD', c, n('ShaderNodeTexNoise', {'Vector': c, 'Scale': 2.2, 'Detail': 2.0}).outputs[1]).outputs[0], 'Scale': 4.2}, feature='DISTANCE_TO_EDGE').outputs[0]; lace = n.math('SUBTRACT', .5, n.math('MULTIPLY', smooth(n, 0, .22, cell), .75))
        big = noise(n, vmath(n, 'MULTIPLY', c, (1.0, .5, 1)).outputs[0], .9, 3, .55, .5); m = smooth(n, .46, 1.05, n.math('ADD', n.math('MULTIPLY', foam, n.math('MULTIPLY_ADD', big, 1.5, .12)), n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', a1, .5), 1.5), n.math('MULTIPLY', lace, .38))))
        N = n('ShaderNodeBump', {'Strength': .8, 'Distance': .05, 'Height': n.math('ADD', n.math('MULTIPLY', st, .55), n.math('ADD', n.math('MULTIPLY', a2, .5), n.math('MULTIPLY', m, .35)))}).outputs[0]
        return surface(n, N, n.attr('depth'), (.018, .040, .032, 1), (.45, .72, .60, 1), m, .06)
    return W.mat('stream', b)
def mist_mat(W):
    def b(n):
        p = n.attr('card', out='Vector'); r = vmath(n, 'LENGTH', p).outputs['Value']; s = n.attr('seed', 'INSTANCER'); a = n.attr('tint', 'INSTANCER'); q = noise(n, vmath(n, 'ADD', p, xyz(n, n.math('MULTIPLY', s, 37), n.math('MULTIPLY', s, 91), n.math('MULTIPLY', clock(n), .22))).outputs[0], 1.25, 4, .6, .3)
        k = n.math('MULTIPLY', n.math('POWER', n.math('SUBTRACT', 1, n.math('MINIMUM', r, 1)), 1.3), smooth(n, .34, .72, q)); return n.math('MULTIPLY', n.math('MULTIPLY', k, a), 1.7, 0), n('ShaderNodeBsdfDiffuse', {'Color': (.88, .88, .87, 1), 'Normal': xyz(n, *map(float, SUN))})
    return W.mat('mist', b)

# ---------------------------------------------------------------- mist
class Mist:
    """Soft cards that face the camera. Each one is born, drifts, swells and fades, over and over."""
    def __init__(s): s.rows = []
    def add(s, pos, vel, life, size, grow, alpha, rg):
        n = len(pos); s.rows.append(np.c_[pos, np.broadcast_to(vel, (n, 3)), np.broadcast_to(life, n), rg.random(n), np.broadcast_to(size, n), np.broadcast_to(grow, n), np.broadcast_to(alpha, n), rg.random(n)])
    def build(s, W):
        if not s.rows: return
        A = np.vstack(s.rows).astype('f4'); A = A[W.seen(A[:, :3], A[:, 8] * A[:, 9] + 6)]
        if not len(A): return
        q = np.arange(10) * math.tau / 10; V = np.c_[np.cos(q), np.sin(q), q * 0].astype('f4'); card = W.mesh('card', V, [list(range(10))], [mist_mat(W)], proto=True, attrs={'card': ('FLOAT_VECTOR', 'POINT', V)}); ob = W.instances('mist', [card], A[:, :3], 1.0, tint=np.zeros(len(A)))
        ob.data.attributes.new('seed', 'FLOAT', 'POINT').data.foreach_set('value', A[:, 11]); ob.visible_shadow = ob.visible_diffuse = False
        def tick(fr):
            age = np.mod(fr['t'] / A[:, 6] + A[:, 7], 1); p = A[:, :3] + A[:, 3:6] * (age * A[:, 6])[:, None]; d = fr['cam']['pos'] - p; l = np.linalg.norm(d, axis=1); rot = np.c_[np.zeros(len(A)), np.arccos(np.clip(d[:, 2] / l, -1, 1)), np.arctan2(d[:, 1], d[:, 0])]; sz = A[:, 8] * (1 + (A[:, 9] - 1) * age)
            ob.data.attributes['tint'].data.foreach_set('value', (A[:, 10] * np.sin(np.pi * age) ** 1.2 * L.ss(1.0, 3.5, l / np.maximum(sz, .01))).astype('f4')); W.move_instances(ob, p, rot, np.repeat(sz[:, None], 3, 1))
        W.tick.append(tick)

# ---------------------------------------------------------------- lake and moat
def fixed_rings(W):
    """Things standing in the lake that send out small rings."""
    x, y, yaw = L.WATER_TORII; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); R = [(x + a * c - b * s, y + a * s + b * c, q, w, g) for sg in (-1, 1) for a, b, q, w, g in ((sg * 5.9, 0, 1.3, .19, 3.0), (sg * 6.02, 4.15, .55, .13, 1.8), (sg * 6.02, -4.15, .55, .13, 1.8))]
    for dx, dy, a, l in L.DOCKS:
        for d in np.arange(1.2, l, 2.9):
            for side in (-1.08, 1.08): px, py = dx + d * math.cos(a) - side * math.sin(a), dy + d * math.sin(a) + side * math.cos(a); R.append((px, py, .14, .07, .8)) if L.lake(px, py) < -1 else None
    mid = np.mean([q[1] + (q[2] - q[1]) / 2 for q in L.SHOTS if q[0] == W.shot] or [30]) / L.FPS
    for i in range(len(L.MOORED)): p = L.boat_pose(i, mid, True); R += [(p[0] + d * math.cos(p[3]), p[1] + d * math.sin(p[3]), .8, .055, 1.2) for d in (-2, 2)]
    for i, b in enumerate(L.BOATS):
        if b[4] < .3: p = L.boat_pose(i, mid); R += [(p[0] + d * math.cos(p[3]), p[1] + d * math.sin(p[3]), .8, .07, 1.7) for d in (-2, 2)]
    return R
def wind_material(W, name, deep, clear, calm, breeze, extras):
    """Shared by lake and moat. Two sizes of the same live ripple picture, breeze patches that drift, plus extras(n, position, t) -> extra slope vector and slick factor."""
    def b(n):
        t = clock(n); P = n('ShaderNodeNewGeometry').outputs['Position']; px, py, _ = split(n, P)
        def tex(size, turn_by): m = n('ShaderNodeMapping', {'Vector': P, 'Scale': (1 / size, 1 / size, 1), 'Rotation': (0, 0, turn_by)}); q = n('ShaderNodeTexImage', {'Vector': m.outputs[0]}, interpolation='Cubic'); W.ripple_nodes.append(q); return q
        a = split(n, tex(W.ripple_size[0], 0).outputs[0]); q = tex(W.ripple_size[1], 0); z2 = split(n, q.outputs[0])[2]; w2 = q.outputs[1]; ca, sa = math.cos(WIND), math.sin(WIND)
        along, across = n.math('ADD', n.math('MULTIPLY', px, ca), n.math('MULTIPLY', py, sa)), n.math('SUBTRACT', n.math('MULTIPLY', py, ca), n.math('MULTIPLY', px, sa))
        g = noise(n, xyz(n, n.math('MULTIPLY', n.math('SUBTRACT', along, n.math('MULTIPLY', t, .9)), .020), n.math('MULTIPLY', across, .062), n.math('MULTIPLY', t, .02)), 1.0, 4, .55, .7); gust = smooth(n, .49, .68, g)
        extra, slick = extras(n, P, px, py, t); amp = n.math('MULTIPLY', n.math('MULTIPLY_ADD', gust, breeze - calm, calm), slick)
        s = vmath(n, 'SCALE', xyz(n, n.math('ADD', a[0], n.math('MULTIPLY', z2, .8)), n.math('ADD', a[1], n.math('MULTIPLY', w2, .8))), Scale=amp).outputs[0]; s = vmath(n, 'ADD', s, extra).outputs[0] if extra is not None else s
        N = vmath(n, 'NORMALIZE', vmath(n, 'SUBTRACT', (0, 0, 1), s).outputs[0]).outputs[0]; foam = None
        if name == 'lake': fo = n.attr('foam'); fv = vmath(n, 'ADD', P, xyz(n, n.math('MULTIPLY', t, -.35), n.math('MULTIPLY', t, -.7), 0)).outputs[0]; foam = smooth(n, .55, 1.0, n.math('ADD', fo, n.math('MULTIPLY', n.math('SUBTRACT', noise(n, fv, 2.6, 5, .65, .5), .5), 1.5)))
        return surface(n, N, n.attr('depth'), deep, clear, foam, .03)
    return W.mat(name, b)
def lake_extras(W):
    def f(n, P, px, py, t):
        total, slick = None, 1.0; add = lambda v: v if total is None else vmath(n, 'ADD', total, v).outputs[0]
        for i, (img, box, v) in W.wakes.items():
            c, s = dial(n, lambda fr, i=i: math.cos(L.boat_pose(i, fr['t'])[3])), dial(n, lambda fr, i=i: math.sin(L.boat_pose(i, fr['t'])[3])); dx, dy = n.math('SUBTRACT', px, dial(n, lambda fr, i=i: L.boat_pose(i, fr['t'])[0])), n.math('SUBTRACT', py, dial(n, lambda fr, i=i: L.boat_pose(i, fr['t'])[1]))
            bx, by = n.math('ADD', n.math('MULTIPLY', dx, c), n.math('MULTIPLY', dy, s)), n.math('SUBTRACT', n.math('MULTIPLY', dy, c), n.math('MULTIPLY', dx, s)); uv = xyz(n, n.math('DIVIDE', n.math('SUBTRACT', bx, box[0]), box[1] - box[0]), n.math('DIVIDE', n.math('SUBTRACT', by, box[2]), box[3] - box[2]))
            q = split(n, n('ShaderNodeTexImage', {'Vector': uv}, image=img, extension='CLIP', interpolation='Cubic').outputs[0]); total = add(xyz(n, n.math('SUBTRACT', n.math('MULTIPLY', q[0], c), n.math('MULTIPLY', q[1], s)), n.math('ADD', n.math('MULTIPLY', q[0], s), n.math('MULTIPLY', q[1], c)))); slick = n.math('MULTIPLY', slick, n.math('SUBTRACT', 1, n.math('MULTIPLY', q[2], .85)))
        img, box, om = W.rings; uv = xyz(n, n.math('DIVIDE', n.math('SUBTRACT', px, box[0]), box[1] - box[0]), n.math('DIVIDE', n.math('SUBTRACT', py, box[2]), box[3] - box[2])); q = n('ShaderNodeTexImage', {'Vector': uv}, image=img, extension='CLIP', interpolation='Cubic'); z = split(n, q.outputs[0]); c, s = dial(n, lambda fr: math.cos(om * fr['t'])), dial(n, lambda fr: math.sin(om * fr['t']))
        total = add(xyz(n, n.math('ADD', n.math('MULTIPLY', z[0], c), n.math('MULTIPLY', z[2], s)), n.math('ADD', n.math('MULTIPLY', z[1], c), n.math('MULTIPLY', q.outputs[1], s))))
        for x, y, t0 in W.fish:                                                # a fish touches the surface: one packet of rings running out
            d = vmath(n, 'SUBTRACT', P, (x, y, L.WATER)).outputs[0]; r = vmath(n, 'LENGTH', d).outputs['Value']; age = dial(n, lambda fr, t0=t0: max(fr['t'] - t0, 0)); e = n.math('SUBTRACT', r, n.math('MULTIPLY', age, .55)); env = n.math('MULTIPLY', n.math('EXPONENT', n.math('MULTIPLY', n.math('MULTIPLY', e, e), -5.0)), dial(n, lambda fr, t0=t0: .28 * max(1 - (fr['t'] - t0) / 4.5, 0) ** 1.5 * float(fr['t'] > t0)))
            total = add(vmath(n, 'SCALE', vmath(n, 'NORMALIZE', d).outputs[0], Scale=n.math('MULTIPLY', env, n.math('SINE', n.math('MULTIPLY', e, 21.0)))).outputs[0])
        return total, slick
    return f
def lake(W):
    near = W.shot in ('lake', 'free'); st = .5 if near or W.shot == 'canal' else 1.0; x, y = np.arange(-146, 126, st), np.arange(-160, -28, st); XX, YY = np.meshgrid(x, y); l = L.lake(XX, YY); gz = ground(W, XX.ravel(), YY.ravel()).reshape(XX.shape); k = ((l < .9) | ((gz < L.WATER + .1) & (l < 7) & (L.outfall(XX, YY) > 2))).ravel(); V, F = grid(x, y, np.full(XX.shape, L.WATER)); F = F[k[F].any(1)]; use = np.unique(F); new = np.zeros(len(V), int); new[use] = np.arange(len(use)); V, F = V[use], new[F]
    dep = np.clip(L.WATER - gz.ravel()[use], .0, 6); r, a = L.polar(V[:, 0], V[:, 1]); um = r * np.abs(np.radians(L.adiff(a, L.river_angle(r)))); fo = 1.15 * np.exp(-np.abs(r - 202) / 3.4) * L.ss(6.0, 3.0, um - np.clip(r - 202, 0, 12) * .35)
    half = 1024 if near else 512; W.ripple_nodes, W.ripple_size = [], (17.3, 5.9 * (half // 512))
    b1 = [(6, .15), (3, .3), (1.5, .6), (.75, 1), (.38, 1), (.2, .5), (.1, .15)]; R1 = X.Ripples(half, 17.3, 5, WIND, b1); R2 = X.Ripples(512, 5.9, 6, WIND + .5, [(2, .2), (1, .5), (.5, 1), (.25, 1), (.12, .6), (.06, .2)]); W.wakes, W.fish = {}, []
    shots = {q[0]: q[1] / L.FPS for q in L.SHOTS}; t0 = shots.get(W.shot, 0.0)
    if near:
        kinds = {}
        for i, (kind, bx, by, h, v) in enumerate(L.BOATS):
            if v < .3: continue
            size = {'ferry': (14, 3.0), 'cargo': (10, 2.2)}.get(kind, (7, 1.35)); key = (v, size);
            if key not in kinds: A, box = X.wake(v, *size); kinds[key] = (image(f'wake{len(kinds)}', A), box)
            W.wakes[i] = (*kinds[key], v)
        W.fish = [(43.5, -112.5, t0 - .6), (31, -105, t0 + .7), (51, -99, t0 + 1.5)]
    box, px = ((-20, 104, -140, -58), .10) if near else ((-146, 126, -160, -28), .25); A, om = X.standing_rings(fixed_rings(W), box, px); W.rings = (image('rings', A), (box[0], box[0] + A.shape[1] * px, box[2], box[2] + A.shape[0] * px), om)
    del A, gz, XX, YY, l; m = wind_material(W, 'lake', (.012, .034, .028, 1), (.38, .70, .56, 1), .016, .085, lake_extras(W)); W.mesh('lake', V, F, [m], True, attrs={'depth': ('FLOAT', 'POINT', dep.astype('f4')), 'foam': ('FLOAT', 'POINT', fo.astype('f4'))})
    moat(W); old = []
    def tick(fr):
        a = R1.slopes(fr['t']); b = R2.slopes(fr['t']); b = np.tile(b, (half // 512, half // 512, 1)); im = image('ripples', np.concatenate([a, b], -1))
        for q in W.ripple_nodes: q.image = im
        while old: bpy.data.images.remove(old.pop())
        old.append(im)
    W.tick.append(tick)
def moat(W):
    st = .5 if W.near([(*L.C, L.MOAT_Z)])[0] < 150 else 1.0; x = np.arange(L.C[0] - 60, L.C[0] + 60.1, st); y = np.arange(L.C[1] - 60, L.C[1] + 60.1, st); XX, YY = np.meshgrid(x, y); q = L.sq(XX, YY); k = ((q > 49.9) & (q < 60.3) & (np.hypot(XX - L.C[0], YY - L.C[1]) < 67.4)).ravel(); V, F = grid(x, y, np.full(XX.shape, L.MOAT_Z)); F = F[k[F].all(1)]
    m = wind_material(W, 'moat', (.013, .030, .014, 1), (.30, .52, .26, 1), .006, .022, lambda n, P, px, py, t: (None, 1.0)); use = np.unique(F); new = np.zeros(len(V), int); new[use] = np.arange(len(use)); W.mesh('moat', V[use], new[F], [m], True, attrs={'depth': ('FLOAT', 'POINT', np.full(len(use), 3.2, 'f4'))})

# ---------------------------------------------------------------- the stepped canal
def canal_xy(r, um): a = np.radians(L.river_angle(r)) + um / r; return L.C[0] + r * np.cos(a), L.C[1] + r * np.sin(a)
class Canal:
    NU, DT, NT = 256, .0125, 400
    def __init__(s, W):
        s.W = W; sh = (s.NT, s.NU); du = 8.4 / s.NU; s.C = .55 * X.comets(sh, s.DT, du, 1, 9, .13, .20) + .45 * X.comets(sh, s.DT, du, 2, 1.6, .42, .45); s.R = X.pnoise(sh, (40, 26), 3, 5) * 1.5; s.S = X.pnoise(sh, (90, 70), 4, 3) * 1.5; s.B = X.pnoise(sh, (30, 15), 5, 6, .72) * 1.5; s.u = np.linspace(-1, 1, s.NU)
        s.mist = W.mist; s.stream, s.sheet, s.drop = stream_mat(W), sheet_mat(W), drops_mat(W); s.stones(); tau = 0.0
        for k in range(L.RN + 1): tau = s.pool(k, tau)
    def detail(s, r, z):
        """Column step and row step for something at distance r along the canal."""
        x, y = canal_xy(r, 0.0); p = [(x, y, z)]; d = float(s.W.near(p)[0]); see = bool(s.W.seen(p, 9)[0]); return (1, .05, see) if d < 34 and see else (2, .09, see) if d < 75 and see else (4, .22, see) if d < 700 and see else (8, .5, False)
    def stones(s):
        rg = np.random.default_rng(41); s.rocks = [[] for _ in range(L.RN + 1)]
        for k in range(L.RN + 1):
            r0, r1 = (62, LIPS[0]) if k == 0 else (LIPS[k - 1] + 3.6, LIPS[k])
            for i in range(18):
                r = rg.uniform(r0, r1); hw = float(L.river_width(r)) / 2; side = rg.random() < .72; u = rg.choice([-1, 1]) * (hw - rg.uniform(.0, .5)) if side else rg.uniform(-.8, .8) * hw; s.rocks[k].append((r, u, rg.uniform(.22, .6) * (1.15 if side else .8)))
            s.rocks[k] += [(LIPS[k] - .1, float(u) * (hw - .5), rg.uniform(.20, .36)) for u in rg.uniform(-1, 1, rg.integers(1, 4))]      # stones on the lip split the fall
    def pool(s, k, tau0):
        W = s.W; r1 = LIPS[k]; r0 = 58.6 if k == 0 else L.R0 + L.RW * k - .9; z0 = float(POOLS[k]); step, dr, live = s.detail((r0 + r1) / 2, z0); cs, dr2, _ = s.detail(r1, z0); step, dr = max(min(step, cs), 2), min(dr, dr2)
        r = np.linspace(r0, r1, int((r1 - r0) / dr) + 1); u = s.u[::step]; nr, nc = len(r), len(u); land = (LIPS[k - 1] + VLIP * math.sqrt(2 * (POOLS[k - 1] - .1 - z0) / 9.81)) if k else -99.0; dl = r - land
        q = L.ss(2.6, 0, r1 - r); z = z0 - .10 * q ** 1.5; steep = np.zeros(nr); v = 1.35 + (VLIP - 1.35) * L.ss(5, 0, r1 - r)
        tau = tau0 + np.r_[0, np.cumsum(np.diff(r) / ((v[1:] + v[:-1]) / 2))]; hw = L.river_width(r) / 2 + .22; UM = u[None] * hw[:, None]; RR = np.repeat(r[:, None], nc, 1); x, y = canal_xy(RR, UM); TAU = tau[:, None] + .25 * np.abs(u[None]) ** 3 * (1 + (tau - tau0)[:, None] * .3)
        foam = np.zeros((nr, nc)); bump = np.zeros((nr, nc)); rg = np.random.default_rng(100 + k)
        if k: foam += (1.15 * np.exp(-np.abs(dl) / 1.2) + np.where(dl > 0, .52 * np.exp(-dl / 4.5), .4 * np.exp(dl / 2)))[:, None]
        for rr, uu, rad in s.rocks[k]:
            d, e = r[:, None] - rr, UM - uu; near = np.exp(-(d ** 2 + e ** 2) / (rad * 1.5) ** 2); w = rad * (.8 + .25 * np.clip(d, 0, 6)); trail = L.ss(-.05, .45, d) * np.exp(-np.clip(d, 0, None) / (1.1 + 2.2 * rad)) * np.exp(-(np.abs(e) - w * .55) ** 2 / (.14 + .06 * np.clip(d, 0, 9)) ** 2); foam += .30 * near + .60 * trail * (.6 + steep[:, None]); bump += .07 * near * np.tanh(-d / (.7 * rad)) + .03 * trail
        foam += (.12 * L.ss(2.5, 0, r1 - r))[:, None] + .16 * np.abs(u[None]) ** 6; q = X.pnoise((nr, nc), (max(1.5 / dr, 4), max(1.2 / (8 / nc), 4)), 300 + k, 3); bump += .045 * q * (1 + 2.5 * steep[:, None]); nz = (z[:, None] + bump).astype('f4')
        co = np.stack([x, y, nz], -1).reshape(-1, 3).astype('f4'); foam = np.clip(foam, 0, 1.6); depth = np.clip(.42 + .25 * X.pnoise((nr, nc), (max(3 / dr, 4), nc / 4), 500 + k, 3), .12, .9); flow = np.stack([UM, TAU, np.full(UM.shape, k * 3.7)], -1)
        ob = W.mesh(f'pool{k}', co, quads(nr, nc)[:, ::-1], [s.stream], True, attrs={'flow': ('FLOAT_VECTOR', 'POINT', flow.astype('f4')), 'foam': ('FLOAT', 'POINT', foam.astype('f4')), 'depth': ('FLOAT', 'POINT', depth.astype('f4'))})
        boil = (.10 * np.exp(-np.abs(dl) / 1.0) + .045 * np.exp(-np.clip(dl, 0, None) / 4) * (dl > -1.5) if k else np.zeros(nr)) + .012; boil = (boil * L.ss(.05, .9, r1 - r))[:, None].astype('f4')
        if live or s.W.shot == 'canal':
            def tick(fr):
                t = fr['t']; a = X.rows(s.B, (tau - t) / s.DT)[:, ::step]; b = X.rows(s.B, (tau * .4 - t * .75) / s.DT + 77)[:, ::-step][:, :nc]; c = co.copy(); c[:, 2] += (boil * (np.abs(a + b) * .9 + a * .4)).ravel(); put(ob.data, co=c)
            W.tick.append(tick)
        s.bed(k, r0 if k else 64, r1, z0, z, r, live and dr < .1); s.weir(k)
        s.fall(k, r1, float(z[-1]), float(POOLS[k + 1]), tau[-1], hw[-1], np.interp(s.u, u, bump[-1]))
        if k: nm = 13; x, y = canal_xy(land + rg.uniform(-.5, 1.5, nm), rg.uniform(-.95, .95, nm) * hw[0]); drop = float(POOLS[k - 1] - z0); s.mist.add(np.c_[x, y, z0 + rg.uniform(.0, .8, nm)], np.array([.20, .06, .36]) * rg.uniform(.5, 1.6, (nm, 1)), rg.uniform(2.5, 5, nm), rg.uniform(.8, 1.6, nm) * (drop / 6) ** .5, 2.1, rg.uniform(.22, .46, nm), rg)
        return tau[-1]
    def bed(s, k, r0, r1, z0, z, r, fine):
        """Stones: the ones that stand out of the water, and close to the camera the cobbles under it."""
        rg = np.random.default_rng(700 + k); R = np.array(s.rocks[k]); n = len(R); zz = np.interp(R[:, 0], r, z); x, y = canal_xy(R[:, 0], R[:, 1]); W = s.W
        if not hasattr(s, 'stone'): s.stone = [stone(W, j) for j in range(6)]
        P, S, O, K, T = [np.c_[x, y, zz - R[:, 2] * rg.uniform(.05, .5, n)]], [R[:, 2:] * rg.uniform(.8, 1.3, (n, 3)) * (1, 1, .85)], [np.c_[rg.uniform(-.25, .25, (n, 2)), rg.uniform(0, 6.3, n)]], [rg.integers(0, 6, n)], [rg.uniform(.45, 1, n)]
        if fine: m = int((r1 - r0) * 34); q = rg.uniform(r0, r1, m); uu = rg.uniform(-1, 1, m) * L.river_width(q) / 2; sz = rg.lognormal(-1.95, .42, m); x, y = canal_xy(q, uu); P.append(np.c_[x, y, np.interp(q, r, z) - .14 - sz * .55 - rg.random(m) ** 2 * .30]); S.append(sz[:, None] * rg.uniform(.8, 1.35, (m, 3)) * (1, 1, .7)); O.append(np.c_[rg.uniform(-.4, .4, (m, 2)), rg.uniform(0, 6.3, m)]); K.append(rg.integers(0, 6, m)); T.append(rg.uniform(.0, .42, m))
        W.instances(f'stones{k}', s.stone, np.vstack(P), np.vstack(S), np.vstack(O), np.concatenate(K), np.concatenate(T))
    def weir(s, k):
        """The wet rock wall the water pours over: big stones set in rough courses."""
        rg = np.random.default_rng(1300 + k); r = LIPS[k]; hw = float(L.river_width(r)) / 2 + .2; zt, zb = POOLS[k] - .20, (POOLS[k + 1] - .5 if k < L.RN else 11.2); P, S, O = [], [], []; z = zt
        while z > zb:
            h = rg.uniform(.40, .72); u = -hw + rg.uniform(-.3, .2)
            while u < hw + .2: w = rg.uniform(.55, 1.25); P.append((r - .42 + (zt - z) * .055 + rg.uniform(-.10, .10) * min((zt - z) + .2, 1), u + w / 2, z - h / 2)); S.append((.46 * rg.uniform(.9, 1.15), w * .60, h * .66)); O.append((rg.normal(0, .10), rg.normal(0, .10), rg.normal(0, .12) + (math.pi if rg.random() < .5 else 0))); u += w * .94
            z -= h * .92
        P, S, O = np.array(P), np.array(S), np.array(O); x, y = canal_xy(P[:, 0], P[:, 1]); O[:, 2] += math.radians(float(L.river_angle(r))); n = len(P); s.W.instances(f'weir{k}', s.stone, np.c_[x, y, P[:, 2]], S, O, rg.integers(0, 6, n), rg.uniform(.35, .85, n))
    def fall(s, k, r_lip, z_lip, z_low, tau0, hw, lipbump):
        """Three torn sheets one behind the other, and the drops they shed."""
        W = s.W; step, _, live = s.detail(r_lip + 1.5, (z_lip + z_low) / 2); T = math.sqrt(2 * (z_lip - z_low + .35) / 9.81); dt = {1: .0062, 2: .010, 4: .018, 8: .04}[step]; a = np.arange(0, T + dt, dt); u = s.u[::step]; nr, nc = len(a), len(u); ang = math.radians(float(L.river_angle(r_lip))); out = np.array([math.cos(ang), math.sin(ang)]); rg = np.random.default_rng(900 + k); w = (a / T)[:, None]
        q = X.pnoise((8, s.NU), (8, 60), 60 + k, 4)[0]; q = np.maximum(1 + 1.3 * (q - q.mean()), .42); UM = s.u * hw
        for rr, uu, rad in s.rocks[k]:
            if abs(rr - r_lip) < .6: q = q - 1.25 * np.exp(-((UM - uu) / (rad * 1.05)) ** 4)
        q0 = np.clip(q / max(float(np.clip(q, 0, 2).mean()), .3), 0, 1.8); q = q0[::step][None]; F = quads(nr, nc)[:, ::-1]; sheets = []
        for j, (off, sp, thr, tw) in enumerate(((-.12, .84, .34, .7), (0, 1, .28, 1.0), (.10, 1.13, .72, 1.2))):
            um = (s.u * hw)[::step]; flow = np.stack([np.repeat(um[None], nr, 0), np.repeat((tau0 + a)[:, None], nc, 1), np.full((nr, nc), 20 + k * 5 + j * 1.3)], -1); z = np.zeros((nr * nc, 3), 'f4')
            ob = W.mesh(f'fall{k}_{j}', z, F, [s.sheet], True, attrs={'flow': ('FLOAT_VECTOR', 'POINT', flow.astype('f4')), 'cov': ('FLOAT', 'POINT', z[:, 0]), 'wh': ('FLOAT', 'POINT', z[:, 0]), 'soft': ('FLOAT', 'POINT', np.repeat(.25 * w ** 2, nc).astype('f4')), 'velocity': ('FLOAT_VECTOR', 'POINT', z)}); sheets.append((ob, off, sp, thr, tw, um, j))
        shift = lambda j: 31 * k + 133 * j
        def shape(t, P=None):
            for ob, off, sp, thr, tw, um, j in sheets:
                at = (tau0 + a - t) / s.DT + shift(j); C = X.rows(np.roll(s.C, 57 * j + 23 * k, 1), at)[:, ::step]; R = X.rows(np.roll(s.R, 91 * j, 1), at)[:, ::step]; D = X.rows(s.S, at * .8 + 50 * j)[:, ::step]; vz = 9.81 * a[:, None]; vo = VLIP * sp; n = np.hypot(vz, vo); d = (.015 * L.ss(.02, .15, w) + .20 * w ** 1.2) * (C * .45 + R * .55 - .25) * tw + off * L.ss(0, .35, w); m = um[None] * (1 - .035 * w) + D * .22 * w ** 1.3 * tw
                o = VLIP * sp * a[:, None] + d * vz / n; h = z_lip - .5 * vz * a[:, None] + d * vo / n + lipbump[::step][None] * (1 - L.ss(0, .25, w)); x, y = canal_xy(np.full(nc, r_lip), um); x = x[None] + out[0] * o - out[1] * (m - um[None]); y = y[None] + out[1] * o + out[0] * (m - um[None])
                cov = q * (.55 + .5 * C) * (1.35 - .55 * w) - thr - .5 * L.ss(.90, 1.0, np.abs(um / hw))[None] * w - (.55 * L.ss(.12, 0, w) if j else 0); wh = .08 + .80 * L.ss(.10, .85, w) + .30 * (C - 1) * (.25 + w); put(ob.data, co=np.stack([x, y, h], -1), cov=np.clip(cov, -1, 2), wh=np.clip(wh, 0, 1.5), velocity=np.stack([np.broadcast_to(out[0] * vo, h.shape), np.broadcast_to(out[1] * vo, h.shape), np.broadcast_to(-vz, h.shape)], -1))
        shape(0.0)
        if not live: return
        W.tick.append(lambda fr: shape(fr['t'])); n = {1: 95000, 2: 42000, 4: 12000}.get(step, 0); n = int(n * min((z_lip - z_low) / 6 + .2, 1)); base = {1: .0062, 2: .0120, 4: .028}[step]; far = step == 4 and float(W.near([(*map(float, canal_xy(r_lip, 0.0)), z_lip)])[0]) > 180; n, base = (4000, .045) if far else (n, base)
        # drops: born where the bursts are thickest, so they ride with the sheets
        dens = (np.roll(s.C, 57 + 23 * k, 1) ** 1.6 * q0[None] ** 1.3).ravel().astype(float); idx = rg.choice(dens.size, n, p=dens / dens.sum()); ph = ((idx // s.NU) + rg.random(n)) * s.DT; um = (s.u[idx % s.NU] + rg.normal(0, .01, n)) * hw; TP = s.NT * s.DT; ph = ph - tau0 - shift(1) * s.DT
        f = rg.normal(1.0, .10, n); g = rg.normal(0, .13, (n, 3)); rad = base * rg.lognormal(0, .45, n); vb = np.abs(rg.normal(0, 1.5, n)) + .4; side = rg.normal(0, .9, (n, 2)); bx, by = canal_xy(np.full(n, r_lip), um); ob = cloud(W, f'drops{k}', n, s.drop); drop = z_lip - z_low; ph, um, f, g, rad, vb, side, bx, by = (np.asarray(q, 'f4') for q in (ph, um, f, g, rad, vb, side, bx, by))
        def drops(fr):
            age = np.mod(fr['t'] + ph, TP); vz0 = g[:, 2] * 2; tl = (vz0 + np.sqrt(vz0 ** 2 + 2 * 9.81 * drop)) / 9.81; b = age - tl; fly = b < 0; aa = np.minimum(age, tl); o = VLIP * f * aa + g[:, 0] * aa + np.where(fly, 0, side[:, 0] * b + .5 * b); sd = g[:, 1] * aa * 1.2 + np.where(fly, 0, side[:, 1] * b); z = z_lip + vz0 * aa - 4.905 * aa ** 2 + np.where(fly, 0, vb * b - 4.905 * b * b); dead = z < z_low - .05
            r = np.where(dead | (age < .16), 0, rad * np.where(fly, L.ss(.12, .5, age / tl), .8)); vv = np.where(fly, vz0 - 9.81 * aa, vb - 9.81 * b); put(ob.data, co=np.stack([bx + out[0] * o - out[1] * sd, by + out[1] * o + out[0] * sd, z], -1), r=r, velocity=np.stack([out[0] * VLIP * f, out[1] * VLIP * f, vv], -1))
        W.tick.append(drops)
        m = int(n * .55); j = rg.choice(dens.size, m, p=dens / dens.sum()); um2 = (s.u[j % s.NU] + rg.normal(0, .03, m)) * hw; life = rg.uniform(.35, .95, m); p2 = rg.random(m); up = life * 4.905; vo, vs = rg.normal(.9, 1.0, m) * .9, rg.normal(0, .75, m); land = VLIP * math.sqrt(2 * drop / 9.81) + rg.normal(0, .18, m); cx, cy = canal_xy(np.full(m, r_lip), um2); r2 = base * .85 * rg.lognormal(0, .5, m); ob2 = cloud(W, f'splash{k}', m, s.drop); life, p2, up, vo, vs, land, cx, cy, r2 = (np.asarray(q, 'f4') for q in (life, p2, up, vo, vs, land, cx, cy, r2))
        def splash(fr):
            c = fr['t'] / life + p2; g = np.floor(c); b = (c - g) * life; jit = .7 + .3 * np.sin(g * 12.9 + p2 * 50); o = land + vo * jit * b; sd = vs * jit * b; vz = up * jit - 9.81 * b; z = z_low + up * jit * b - 4.905 * b * b + .04
            put(ob2.data, co=np.stack([cx + out[0] * o - out[1] * sd, cy + out[1] * o + out[0] * sd, z], -1), r=np.where(z < z_low - .03, 0, r2), velocity=np.stack([out[0] * vo - out[1] * vs, out[1] * vo + out[0] * vs, vz], -1))
        W.tick.append(splash)
def stone(W, j):
    """A water-worn stone, about 1 m in radius."""
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); V = np.array([v.co for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); rg = np.random.default_rng(j + 5)
    for _ in range(13): d = rg.normal(size=3) * (1, 1, .8); d /= np.linalg.norm(d); h = V @ d; c = rg.uniform(.55, .86); V = V - np.outer(np.clip(h - c, 0, None) * .93, d)
    V = V * (1 + .05 * L.fbm(V[:, 0] * 2.2 + j * 7, V[:, 1] * 2.2 + V[:, 2] * 1.7, j, 4))[:, None] * rg.uniform(.75, 1.15, 3)
    def b(n):
        t = n.attr('tint', 'INSTANCER'); P = n('ShaderNodeTexCoord').outputs['Object']; g = n('ShaderNodeNewGeometry'); up = split(n, g.outputs['Normal'])[2]; a = noise(n, P, 3.0, 6, .65, .3); w = noise(n, g.outputs['Position'], 1.7, 3); fine = noise(n, P, 14.0, 4, .7); base = n.mix(smooth(n, .32, .70, n.math('ADD', n.math('MULTIPLY', a, .6), n.math('MULTIPLY', fine, .4))), (.016, .016, .015, 1), (.115, .110, .098, 1)); base = n.mix(n.math('MULTIPLY', w, .35), base, (.055, .045, .03, 1)); moss = n.math('MULTIPLY', smooth(n, .35, .9, n.math('ADD', up, n.math('MULTIPLY', n.math('SUBTRACT', a, .5), 1.3))), smooth(n, .5, .8, t))
        return n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(moss, base, (.055, .085, .022, 1)), 'Roughness': n.math('MULTIPLY_ADD', moss, .4, .42), 'Coat Weight': .22, 'Coat Roughness': .16, 'Normal': n('ShaderNodeBump', {'Strength': .8, 'Distance': .07, 'Height': n.math('ADD', a, n.math('MULTIPLY', fine, .3))}).outputs[0]})
    return W.mesh(f'stone{j}', V, F, [W.mat('stone', b)], True, proto=True)

# ---------------------------------------------------------------- long falls: off the rim, off the side islands, down the crag
class LongFall:
    """Follows the ground to the edge, slides over and breaks up in the air. Near the top it is torn sheets, further down veils made of drops, then drifting spray."""
    def __init__(s, W, name, P, s0, ground, width, v0, stop, seed, drops, rad, gap=.3, spread=1.0, sheets=3, vmax=42.0, wind=.5, melt=.55, tau0=0.0, dcol=.10, hold=6.5, spring=False, plume=0, rub=.22):
        rg = np.random.default_rng(seed); d = np.arange(0, 60, .1); g = np.array([ground(q) for q in d]); s.path = X.descend(lambda q: np.interp(q, d, g), v0, gap, dt=.01, stop=stop, vmax=vmax, slow=rub); S, Z, SP, AIR = s.path; n = S.size; T = n * .01; s.T, s.end = T, (S[-1], Z[-1]); at = lambda q: X.along(P, s0 + np.asarray(q))
        i0 = int(np.argmax(AIR > .5)); mid = at(S[i0])[0]; top = np.array([mid[0], mid[1], Z[i0]]); pts = np.c_[at(S[::15])[0], Z[::15]]; s.live = bool(W.seen(pts, width * 2.5).any()); dist = float(W.near(pts).min()); s.top = top
        if not s.live: return                                                  # nothing of it in the picture: build nothing
        NT_, NU = max(int((T + 1.5) / .02), 200), 128; DT = .02; du = width / NU
        C = .5 * X.comets((NT_, NU), DT, du, seed, 14 / width, width * .045, .5) + .5 * X.comets((NT_, NU), DT, du, seed + 1, 3.5 / width, width * .13, 1.1); R = X.pnoise((NT_, NU), (45, 22), seed + 2, 5) * 1.5; D = X.pnoise((NT_, NU), (90, 60), seed + 3, 4) * 1.5; TP = NT_ * DT; uu = np.linspace(-1, 1, NU); lip = np.clip(1 + .8 * X.pnoise((8, NU), (8, 40), seed + 4, 4)[0] * 2, .05, 2)
        airT = np.minimum(np.cumsum(AIR) * .01, 1.35 * np.sqrt(np.clip(Z[i0] - Z, 0, None) / 4.9) + .08); coarse = 1 if dist < 420 else 2
        # torn sheets for the first part
        last = int(np.argmax(airT > hold)) or n - 1; ii = np.arange(0, last, 3 if dist < 420 else 6); a = ii * .01; W0 = width / 2; pc, dirs = at(S[ii]); nr, u = len(ii), uu[::coarse]; nc = len(u); w = np.clip(airT[ii] / hold, 0, 1)[:, None]; tang = np.stack([-dirs[:, 1], dirs[:, 0]], -1); rk = (1 - L.ss(.0, .5, airT[ii]))[:, None]; white = L.ss(1.5, 9, SP[ii])[:, None] * .55 + .10 + .40 * (1 - rk); Q = X.pnoise((nr, nc), (max(nr / 9, 4), nc / 5), seed + 9, 5) * 1.5; way = np.cumsum(SP) * .01; taper = .22 + .78 * L.ss(0, 11, way) if spring else np.ones(n); W1 = W0 * taper[ii][:, None]; ragged = 1.6 + 2.6 * X.pnoise((8, NU), (8, 26), seed + 6, 4)[0][::coarse]; born = 1.6 * L.ss(1.6, 0, way[ii][:, None] - ragged[None]) if spring else 0; mat, keep = sheet_mat(W), []; wx = np.array([math.cos(WIND), math.sin(WIND)]) * wind
        for j in range(sheets):
            um = np.broadcast_to(u[None] * W1, (nr, nc)); flow = np.stack([um * .55, np.repeat((tau0 + a)[:, None], nc, 1) * .8, np.full((nr, nc), seed + j * 1.7)], -1); z = np.zeros((nr * nc, 3), 'f4'); keep.append((W.mesh(f'{name}_sheet{j}', z, quads(nr, nc)[:, ::-1], [mat], True, attrs={'flow': ('FLOAT_VECTOR', 'POINT', flow.astype('f4')), 'cov': ('FLOAT', 'POINT', z[:, 0]), 'wh': ('FLOAT', 'POINT', z[:, 0]), 'soft': ('FLOAT', 'POINT', np.repeat(L.ss(.05, .7, w), nc).astype('f4'))}), j))
        def shape(t):
            for ob, j in keep:
                q = (a - t * .8 / .8) / DT + 211 * j; c = X.rows(np.roll(C, 37 * j, 1), q)[:, ::coarse]; r = X.rows(np.roll(R, 19 * j, 1), q)[:, ::coarse]; dd = X.rows(D, q)[:, ::coarse]; amp = (.03 + width * .22 * w ** 1.2 * spread); o = amp * (c * .4 + r * .7 - .3) + (j - 1) * .20 * width * w * spread; m = u[None] * W1 * (1 + .55 * w * spread + .10 * Q * rk) + dd * width * .34 * w ** 1.3 * spread
                blow = (wx * (airT[ii] ** 1.8 * .16 * .55)[:, None])[:, None]; xy = pc[:, None] + blow + dirs[:, None] * (o * (AIR[ii] > .5)[:, None])[..., None] + tang[:, None] * m[..., None]; zz = Z[ii][:, None] + amp * .25 * r * (1 - w) + .02 * j + .12 * Q * rk; cov = .55 * Q * rk - born + lip[::coarse][None] * (.45 + .6 * c) * (1.45 - .5 * w) - .22 - .22 * j - .62 * L.ss(.35, 1, w) - 1.5 * L.ss(.62, 1, w) ** 1.5 - .7 * L.ss(.70, 1, np.abs(u))[None]
                put(ob.data, co=np.stack([xy[..., 0], xy[..., 1], zz], -1), cov=np.clip(cov, -1.5, 2), wh=np.broadcast_to(white + .2 * (c - 1), zz.shape))
        shape(0.0)
        W.tick.append(lambda fr: shape(fr['t']))
        # veils of drops
        N = int(drops); dens = (C ** 1.7 * lip[None]).ravel().astype(float); idx = rg.choice(dens.size, N, p=dens / dens.sum()); row, colm = idx // NU, idx % NU; ph = (row + rg.random(N)) * DT; u0 = uu[colm] * W0 * .96; drift = D[row, colm]; drift2 = np.roll(D, 40, 1)[row, colm]; fine = rg.random(N) ** 1.6; hard = rg.normal(size=(N, 3)); f = 1 - .30 * fine; r = rad * rg.lognormal(0, .35, N) * (1 - .35 * fine)
        death = np.where(rg.random(N) < melt, rg.uniform(.25, 1.0, N), 2.0) * T; ph, u0, drift, drift2, fine, hard, f, r, death = (np.asarray(q, 'f4') for q in (ph, u0, drift, drift2, fine, hard, f, r, death)); ob = cloud(W, f'{name}_drops', N, drops_mat(W)); LX, LY = at(S)[0].T.astype('f4'); Z4, SP4, AT4, TP4 = Z.astype('f4'), SP.astype('f4'), airT.astype('f4'), taper.astype('f4'); dirL = at(S[i0])[1]; tn = np.array([-dirL[1], dirL[0]]); tl = i0 * .01
        def veil(fr):
            age = np.mod(fr['t'] + ph, TP); e = np.where(age > tl, tl + (age - tl) * f, age); q = np.clip(e / .01, 0, n - 1.001); i = q.astype(int); k = (q - i).astype('f4'); look = lambda A: A[i] * (1 - k) + A[i + 1] * k; b = look(AT4) / f; g1 = .20 * b ** 1.25 * width ** .5 * spread; g2 = .045 * b ** 1.45 * (1 + 1.6 * fine) * spread; dr = b ** 1.8 * .16 * (.25 + fine)
            m = u0 * look(TP4) + drift * g1 + hard[:, 0] * g2; o = drift2 * g1 * .7 + hard[:, 1] * g2; z = look(Z4) + hard[:, 2] * g2 * 1.2; x, y = look(LX) + tn[0] * m + dirL[0] * o + wx[0] * dr, look(LY) + tn[1] * m + dirL[1] * o + wx[1] * dr
            size = r * L.ss(0, .9, b) * L.ss(1.0, .86, age / death) * L.ss(0, .06, 1 - e / T); put(ob.data, co=np.stack([x, y, z], -1), r=size, velocity=np.stack([x * 0, y * 0, -look(SP4)], -1))
        W.tick.append(veil)
        # spray drifting beside and below
        fv = np.clip(-np.gradient(np.asarray(Z[i0:n], float)), 0, None) ** 1.5 + 1e-9; q = i0 + rg.choice(len(fv), int(12 * min(T / 6, 1.4)), p=fv / fv.sum()); b = airT[q]; pos = np.c_[at(S[q])[0] + wx * (b ** 1.8 * .16)[:, None] + rg.normal(0, .25, (len(q), 2)) * (width * .5 + b * .5)[:, None], Z[q]]; sz = (.45 * width + .85 * b) * rg.uniform(.7, 1.3, len(q)); W.mist.add(pos, np.c_[wx[0] * rg.uniform(1, 3, len(q)), wx[1] * rg.uniform(1, 3, len(q)), -SP[q] * .30], rg.uniform(3, 6, len(q)), sz, 1.7, dcol * rg.uniform(1.2, 2.6, len(q)), rg)
        if plume:                                                              # the finest spray, carried off along the cliff
            q = rg.integers(int(i0 + 120), n, plume); b = airT[q]; far = rg.uniform(.8, 3.2, plume) * (b ** 1.7 * .16); pos = np.c_[at(S[q])[0] + (wx * far[:, None]) + rg.normal(0, .5, (plume, 2)) * width * .5, Z[q] + rg.uniform(-4, 8, plume)]
            W.mist.add(pos, np.c_[wx[0] * rg.uniform(.8, 2.0, plume), wx[1] * rg.uniform(.8, 2.0, plume), rg.uniform(-3.5, -.6, plume)], rg.uniform(5, 9, plume), rg.uniform(.7, 1.3, plume) * width * (.5 + b * .16), 1.8, rg.uniform(.12, .28, plume), rg)
def outfalls(W):
    big = 430000 if W.shot in ('fly_in', 'finale', 'free') else 60000; m = stream_mat(W)
    for i, (P, w) in enumerate(zip(L.OUTFALLS, L.OUT_W)):
        full = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()); s = np.arange(4, full, .25); xy, dr = X.along(P, s); h = ground(W, *xy.T); e = L.edge(*xy.T); rim = np.where(e < 14)[0]; top = rim[0] + int(np.argmax(h[rim[0]:rim[0] + 60])); s1 = s[top]; a = int(np.argmax(L.lake(*xy.T) > .3)); s = s[a:top + 1]; xy, dr, h = xy[a:top + 1], dr[a:top + 1], h[a:top + 1]
        z = np.maximum(L.WATER - .04 - .1 * L.ss(0, 8, s - s[0]), h + .24); z = np.convolve(np.pad(z, 6, 'edge'), np.hanning(13) / np.hanning(13).sum(), 'valid'); v = .7 + 2.0 * L.ss(14, 0, s1 - s); tau = np.r_[0, np.cumsum(np.diff(s) / v[1:])]; nc = 40; u = np.linspace(-1, 1, nc); hw = w / 2 + .75; tn = np.stack([-dr[:, 1], dr[:, 0]], -1); p = xy[:, None] + tn[:, None] * (u * hw)[None, :, None]; q = X.pnoise((len(s), nc), (10, 8), 80 + i, 3)
        fo = .34 * L.ss(9, 0, s1 - s)[:, None] + .30 * np.abs(u[None]) ** 8 + .16 * q; W.mesh(f'channel{i}', np.concatenate([p, (z[:, None] + .02 * q)[..., None]], -1).reshape(-1, 3), quads(len(s), nc)[:, ::-1], [m], True, attrs={'flow': ('FLOAT_VECTOR', 'POINT', np.stack([np.broadcast_to(u * hw, q.shape), np.repeat(tau[:, None], nc, 1), np.full(q.shape, 50.0 + i)], -1).astype('f4')), 'foam': ('FLOAT', 'POINT', np.clip(fo, 0, 1).astype('f4')), 'depth': ('FLOAT', 'POINT', np.broadcast_to(np.clip(z - h, .1, 1.5)[:, None], q.shape).astype('f4'))})
        c0, dd = X.along(P, s1); g = skin(W, (c0, c0 + dd), 1.4, 26, names=['ground', 'top', 'under'])
        def rock(q, P=P, s1=s1, g=g):
            if g: return float(np.interp(q, g[0], g[1]))
            c = X.along(P, s1 + q)[0]; return float(L.height(*c)) if L.edge(*c) > -.6 else -900.0
        LongFall(W, f'great{i}', P, s1, rock, w + .9, 2.7, -188, 200 + 10 * i, big * (1.0 if i == 0 else .62), .069, gap=.24, spread=1.8, wind=2.6, tau0=tau[-1], plume=20, dcol=.13)
def side_falls(W):
    wide = W.shot in ('fly_in', 'finale', 'free')
    for i, name, ang, w in ((0, 'pagoda3', -52, 2.6), (1, 'shrine', -118, 2.2)):
        cx, cy, cz, a, b, dep, _ = L.ISLETS[i]; d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); lip = 1 / math.hypot(d[0] / a, d[1] / b); g = skin(W, (np.array([cx, cy]), np.array([cx, cy]) + d), 1.6, lip * 1.7, names=[f'islet{i}'])
        S, Z = g if g else (np.array([0, lip, lip + .1]), np.array([cz, cz, -900.0])); edge = float(S[np.where(Z > cz - 1.5)[0][-1]]); p0 = np.array([cx, cy]) + d * (edge - 5); P = np.array([p0, p0 + d * 60]); LongFall(W, name, P, 0.0, lambda q, S=S, Z=Z, e=edge: float(np.interp(q + e - 5, S, Z, right=-900.0)), w, 1.8, cz - 165, 300 + 10 * i, *((90000, .055) if wide else (24000, .10)), gap=.14, sheets=2, wind=1.6, spread=1.2, dcol=.10, spring=True)
    c = np.array([-42.0, 206.0]); d = np.array([math.cos(math.radians(-53)), math.sin(math.radians(-53))]); g = skin(W, (c, c + d), 1.5, 40, names=['crag0'])      # out of a cleft in the crag, then sheer down to the back of the moat
    if g: S, Z = g; S, Z = np.r_[S, 60], np.r_[np.maximum(Z, L.MOAT_Z - .1), L.MOAT_Z - .1]
    else: S = np.arange(0, 60, .25); Z = np.array([float(L.height(*(c + d * q))) for q in S]); Z = np.maximum(np.maximum.accumulate(Z[::-1])[::-1], L.MOAT_Z - .1)
    s0 = float(S[np.where(Z > 134)[0][-1]]) - 1.5 if (Z > 134).any() else 12.0; P = np.array([c + d * s0, c + d * (s0 + 60)]); land = lambda k: float(L.sq(*(P[0] + d * X.descend(lambda q: float(np.interp(q + s0, S, Z)), 1.7, .25, dt=.02, stop=L.MOAT_Z + .05, vmax=42, slow=k)[0, -1]))); rub = min((.3, .5, .8, 1.2, 1.8, 2.6, 4.0, 6.0), key=lambda k: abs(land(k) - 55.5)); f = LongFall(W, 'crag', P, 0.0, lambda q: float(np.interp(q + s0, S, Z)), 2.2, 1.7, L.MOAT_Z + .05, 330, *((220000, .028) if W.shot in ('finale', 'free') else (110000, .036)), gap=.25, sheets=3, wind=.25, melt=.45, spread=.55, dcol=.10, hold=3.9, spring=True, rub=rub)
    e = X.along(P, f.end[0])[0]; rg = np.random.default_rng(77); W.mist.add(np.c_[e + rg.normal(0, 1.8, (12, 2)), L.MOAT_Z + rg.uniform(.3, 4, 12)], np.array([.4, .2, .5]) * rg.uniform(.5, 1.5, (12, 1)), rg.uniform(3, 6, 12), rg.uniform(1.8, 3.8, 12), 2.0, rg.uniform(.22, .42, 12), rg); print('  crag fall lands at', e.round(1), 'squarish radius', float(L.sq(*e)))

def build(W):
    global SHOT; SHOT = W.shot; CLOCKS.clear(); W.mist = Mist(); lake(W); Canal(W); outfalls(W); side_falls(W); W.mist.build(W)
    def tick(fr):
        for sock, fn in CLOCKS: sock.default_value = fr['t'] if fn is None else fn(fr)
    W.tick.append(tick)
