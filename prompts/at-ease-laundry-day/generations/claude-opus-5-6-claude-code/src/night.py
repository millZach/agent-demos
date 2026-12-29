"""Night for the whole film: the sky goes dark blue, the bright gap becomes the moon behind torn clouds, windows light up one after the other.
  N = Night(); after land.weather(...): N.draw(n, lit)      n = 0 day .. 1 night, lit = 0..1 how far the evening is in the windows
  shutters(q): only a part of the windows is shut for the night, the others stay warm and bright."""
import math
import bpy, numpy as np
say = lambda *a: print('[night]', *a, flush=True)
P = dict(sky=.28, tint=(.74, .87, 1.10), moon=.62, moonsoft=5., mooncol=(.84, .90, 1.), haze=.22, win=1.0, expo=.60)
WARM = (1., .50, .17)
mix = lambda a, b, k: a + (b - a) * k
step = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., x)))


def _tint(tree, node):
    """a multiplication on the way into the colour of a background or emission node"""
    s = node.inputs['Color']; l = s.links[0].from_socket; m = tree.nodes.new('ShaderNodeVectorMath'); m.operation = 'MULTIPLY'
    tree.links.new(l, m.inputs[0]); tree.links.new(m.outputs[0], s); m.inputs[1].default_value = (1, 1, 1); return m.inputs[1]


def _windows():
    """every room box gets the place of its lamp and its own moment; curtains take those of the nearest room"""
    rng = np.random.default_rng(31); n = 0; places = []; done = set()            # several houses share one mesh: places are in the house's own axes
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('VIL_house'): continue
        me = o.data; names = [m.name if m else '' for m in me.materials]
        if 'VIL_room' not in names or me.name in done: continue
        done.add(me.name)
        F = len(me.polygons); mi = np.empty(F, 'i'); me.polygons.foreach_get('material_index', mi); c = np.empty(F * 3, 'f'); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3); room = np.flatnonzero(mi == names.index('VIL_room'))
        fv = [tuple(me.polygons[int(f)].vertices) for f in room]; box = {}                     # a box = five faces on the same eight points; other rooms (the attic) stay dark
        root = {}
        def top(v):
            while root.setdefault(v, v) != v: v = root[v]
            return v
        for q in fv:
            for v in q[1:]: root[top(v)] = top(q[0])
        for f, q in zip(room, fv): box.setdefault(top(q[0]), []).append(int(f))
        box = [b for b in box.values() if len(b) == 5]
        at = np.zeros((F, 3), 'f'); on = np.full(F, 9., 'f'); pw = np.zeros(F, 'f'); C = []
        for r in box:                                                                          # back, two sides, floor, ceiling
            m = c[r].mean(0); back = c[r[0]]; front = 2 * (c[r[1:]].mean(0)) - back
            q = back + (front - back) * rng.uniform(.25, .55); q = q + (c[r[1]] - c[r[1:3]].mean(0)) * rng.uniform(-.5, .5); q[2] = c[r[3:5], 2].mean() + rng.uniform(-.1, .35)
            t = rng.random(); w = rng.uniform(.55, 1.15); at[r], on[r], pw[r] = q, t, w; C.append((m, q, t, w)); n += 1
            if t < 2: places.append((front, front - back, t, w))
        if 'VIL_curtain' in names and C:
            cu = np.flatnonzero(mi == names.index('VIL_curtain')); M = np.array([x[0] for x in C]); j = np.linalg.norm(c[cu][:, None] - M[None], axis=2).argmin(1)
            for f, i in zip(cu, j): at[f], on[f], pw[f] = C[i][1], C[i][2], C[i][3]
        for nm, ty, v, key in (('lamp_at', 'FLOAT_VECTOR', at.ravel(), 'vector'), ('lamp_on', 'FLOAT', on, 'value'), ('lamp_pw', 'FLOAT', pw, 'value')):
            a = me.attributes.new(nm, ty, 'FACE'); a.data.foreach_set(key, v)
    say('windows with a room:', n, 'in', len(done), 'kinds of house'); return places


def _glow(name, part):
    """warm light on the walls of the room, brightest near the lamp; the lamp itself is out of sight"""
    m = bpy.data.materials[name]; t = m.node_tree; new = lambda k, **q: (lambda n: [setattr(n, a, b) for a, b in q.items()] and n or n)(t.nodes.new(k))
    def math_(op, a, b=None):
        n = new('ShaderNodeMath', operation=op)
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: t.links.new(x, n.inputs[i])
        return n.outputs[0]
    at, on, pw, geo, v = new('ShaderNodeAttribute', attribute_name='lamp_at'), new('ShaderNodeAttribute', attribute_name='lamp_on'), new('ShaderNodeAttribute', attribute_name='lamp_pw'), new('ShaderNodeTexCoord'), new('ShaderNodeValue')
    d = new('ShaderNodeVectorMath', operation='DISTANCE'); t.links.new(at.outputs['Vector'], d.inputs[0]); t.links.new(geo.outputs['Object'], d.inputs[1]); own = math_('FRACT', math_('ADD', on.outputs['Fac'], new('ShaderNodeObjectInfo').outputs['Random']))
    v.outputs[0].default_value = 0.
    fall = math_('DIVIDE', .55, math_('ADD', math_('POWER', d.outputs['Value'], 2.), .30))
    k = new('ShaderNodeClamp'); t.links.new(math_('MULTIPLY', math_('SUBTRACT', v.outputs[0], math_('MULTIPLY', own, 1.3)), 6.), k.inputs[0])
    e = new('ShaderNodeEmission'); e.inputs[0].default_value = (*WARM, 1.); t.links.new(math_('MULTIPLY', math_('MULTIPLY', fall, k.outputs[0]), math_('MULTIPLY', pw.outputs['Fac'], part)), e.inputs[1])
    o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); s = o.inputs[0].links[0].from_socket; a = new('ShaderNodeAddShader')
    t.links.new(s, a.inputs[0]); t.links.new(e.outputs[0], a.inputs[1]); t.links.new(a.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'
    return v.outputs[0]


class Night:
    def __init__(s, **k):
        s.p = {**P, **k}; w = bpy.data.worlds['LAND_sky'].node_tree
        s.sky = _tint(w, next(n for n in w.nodes if n.type == 'BACKGROUND'))
        h = bpy.data.node_groups['HAZE']; s.haze = _tint(h, next(n for n in h.nodes if n.type == 'EMISSION'))
        s.win, s.places = [], []
        if 'VIL_room' in bpy.data.materials:
            s.places = _windows(); s.win = [_glow('VIL_room', s.p['win']), _glow('VIL_curtain', s.p['win'] * .30)]

    def draw(s, n, lit):
        p = s.p
        # light goes in powers, so that dusk falls evenly for the eye
        for sock, q in ((s.sky, p['sky']), (s.haze, p['haze'])): sock.default_value = [mix(1., c, n) * q ** n for c in p['tint']]
        sun = bpy.data.lights['LAND_sun']; sun.energy *= (1 - n) ** 2
        g = bpy.data.objects['LAND_gap'].data; g.energy *= p['moon'] ** n; g.angle = math.radians(mix(math.degrees(g.angle), p['moonsoft'], n)); g.color = [mix(a, b, n) for a, b in zip(g.color, p['mooncol'])]
        for v in s.win: v.default_value = lit * 1.17                          # the last tenth of the windows stays dark
        bpy.context.scene.view_settings.exposure += p['expo'] * n
        return p['expo'] * n


def shutters(q, share=.42):
    rad = math.radians
    for o in bpy.data.objects:
        if o.name.startswith('VIL_shutter_'):
            a, i = o.name[12:].rsplit('_', 1); h = math.sin((hash_(a) + int(i.split('.')[0]) // 2) * 12.9898) * 43758.5453; h -= math.floor(h)
            k = step(q * 1.45 - .45 * o['delay']) if h < share else 0.
            o.rotation_euler.z = rad(o['base'] - o['side'] * o['open'] * (1 - k))


def hash_(a):
    return sum(ord(c) * (i + 3) for i, c in enumerate(a)) % 997
