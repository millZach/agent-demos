"""The Last Minute, rooftop and pop. Owner: roof.   build(seg) for 'roof', 'up', 'tick', 'midnight' or 'all';   pose(t).
Needs assets/roof_spray.npz (roof/sculpt.py makes it, processor only, the same every time)."""
from stage import *
import timeline as tl, cam as film_cam
BOT = Vector((.35, -37.5, 132.06)); NECK = BOT + Vector((0, 0, .300)); SNOW_Z = 132.10
CORK1 = Vector((.512, -37.962, 132.505))                 # where the cork hangs
class old_way:
    """while the rooftop is built, every drop is placed by the camera way of the first preview: the frozen spray stays the same to the last drop"""
    def __enter__(s): s.k = film_cam.CLOSER, tl.JOLTS[0]; film_cam.CLOSER = False; tl.JOLTS[0] = (.5, .5)
    def __exit__(s, *a): film_cam.CLOSER, tl.JOLTS[0] = s.k
with old_way(): PATH = [tuple(film_cam.state(t)[0]) for t in [0, 1, 1.6, 2.0] + [2.2 + .12 * i for i in range(20)]]; PATH2 = [tuple(film_cam.state(t)[0]) for t in [51.15 + .1 * i for i in range(12)] + [52.5, 53.5, 54.5, 55.5, 56.0, 56.2, 56.4, 56.6]]   # the way of the camera past the drops, there and back
RIM = Vector((70, 330, 230))                           # the early firework
EARLY = .45                                            # share of the spray that comes out between t = 0 and world time 1
KAPPA = 1.35                                           # how the spray slows down (same number as in sculpt.py)

# ------------------------------------------------------------------ numpy noise
_tab = {}
def vnoise(p, key='n'):
    """smooth noise -1..1 at points p (n, 3)"""
    if key not in _tab: _tab[key] = rng('roof', 'noise', key).uniform(-1, 1, (64, 64, 64)).astype(np.float32)
    T = _tab[key]; p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2]); r = r + w * T[(i[:, 0] + a) & 63, (i[:, 1] + b) & 63, (i[:, 2] + c) & 63]
    return r
def fbm(p, scale, octaves=4, key='n', gain=.5):
    p = np.asarray(p, float) * scale; r = 0; g = 1
    for o in range(octaves): r = r + g * vnoise(p + 17.3 * o, key); p = p * 2.03; g *= gain
    return r
def smooth(x, a, b): k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)
def spline(pts, n):
    """dense smooth profile through points (monotone spacing by length)"""
    P = np.asarray(pts, float); d = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-6) ** .5)]); s = np.linspace(0, d[-1], n); out = np.empty((n, P.shape[1]))
    for k, u in enumerate(s):
        i = min(max(int(np.searchsorted(d, u, 'right')) - 1, 0), len(P) - 2); h_ = d[i + 1] - d[i]; t = (u - d[i]) / h_
        m = lambda j: (P[min(j + 1, len(P) - 1)] - P[max(j - 1, 0)]) / (d[min(j + 1, len(P) - 1)] - d[max(j - 1, 0)])
        out[k] = (2 * t ** 3 - 3 * t * t + 1) * P[i] + (t ** 3 - 2 * t * t + t) * h_ * m(i) + (3 * t * t - 2 * t ** 3) * P[i + 1] + (t ** 3 - t * t) * h_ * m(i + 1)
    return out
def attr(me, name, v, kind='FLOAT'): a = me.attributes.new(name, kind, 'POINT'); a.data.foreach_set('value' if kind == 'FLOAT' else 'vector', np.asarray(v, np.float32).ravel())

# ------------------------------------------------------------------ materials
class Mat:
    """short way to write node trees"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.out = s.nt.nodes.new('ShaderNodeOutputMaterial'); s.tc = s.nt.nodes.new('ShaderNodeTexCoord')
        s.obj, s.gen = s.tc.outputs['Object'], s.tc.outputs['Generated']
    def n(s, kind, ins=None, out=0, **props):
        nd = s.nt.nodes.new('ShaderNode' + kind)
        for k, v in props.items(): setattr(nd, k, v)
        for k, v in (ins or {}).items():
            i = nd.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, i)
            else: i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and i.type == 'RGBA' else v
        return nd.outputs[out]
    def math(s, op, a, b=0.0, c=None, clamp=False):
        nd = s.nt.nodes.new('ShaderNodeMath'); nd.operation = op; nd.use_clamp = clamp
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = v
        return nd.outputs[0]
    def ramp(s, f, *stops):
        nd = s.nt.nodes.new('ShaderNodeValToRGB'); s.nt.links.new(f, nd.inputs[0]); e = nd.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (p, c) in enumerate(stops): e[i].position = p; e[i].color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        return nd.outputs[0]
    def noise(s, scale, detail=3, vec=None, rough=.55, dist=0.0, out=0): return s.n('TexNoise', {'Vector': vec or s.obj, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}, out)
    def mixc(s, f, a, b, kind='MIX'):
        nd = s.nt.nodes.new('ShaderNodeMix'); nd.data_type = 'RGBA'; nd.blend_type = kind
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) else v
        return nd.outputs[2]
    def bump(s, h, dist=.001, strength=1.0, normal=None): return s.n('Bump', {'Height': h, 'Distance': dist, 'Strength': strength, **({'Normal': normal} if normal else {})})
    def bsdf(s, **k): return s.n('BsdfPrincipled', {a.replace('_', ' '): v for a, v in k.items()})
    def mix(s, f, a, b): 
        nd = s.nt.nodes.new('ShaderNodeMixShader')
        for i, v in enumerate((f, a, b)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = v
        return nd.outputs[0]
    def attr(s, name, inst=False, out='Fac'): 
        nd = s.nt.nodes.new('ShaderNodeAttribute'); nd.attribute_name = name; nd.attribute_type = 'INSTANCER' if inst else 'GEOMETRY'; return nd.outputs[out]
    def near(s, full, gone):
        """1 close to the camera, 0 further than 'gone' metres: fine bumps fade before they can crawl"""
        cd = s.n('CameraData', out=2); return s.n('MapRange', {'Value': cd, 'From Min': full, 'From Max': gone, 'To Min': 1.0, 'To Max': 0.0})
    def done(s, shader): s.nt.links.new(shader, s.out.inputs[0]); return s.m

def liquid(name, tint=(1.0, .955, .86), rough=0.0):
    m = Mat(name); return m.done(m.n('BsdfGlass', {'Color': tint, 'Roughness': rough, 'IOR': 1.336}))
def film_(m, tint=(1., .975, .92), bump=None):
    """a thin sheet of liquid: you look straight through it, only its shine shows"""
    k = {'Normal': bump} if bump else {}; fr = m.n('Fresnel', {'IOR': 1.336, **k}); return m.mix(m.math('MULTIPLY', fr, 1.1, clamp=True), m.n('BsdfTransparent', {'Color': tint}), m.n('BsdfGlossy', {'Color': (1., 1., 1.), 'Roughness': .025, **k}))
KNOB = dict(glow=.85, base=.035, edge=.80, pit=.62, bump=.0010, streak=3.3, white=1.24, neck=.55)      # neck: how rough the foam on the bottle is, against the jet      # foam: light that wanders through it from behind, light that wanders everywhere, how see-through its edges are
def foamy(name, flying=False):
    """champagne: clear where it is thin and fast, creamy white where it is full of bubbles. flying: whiteness by distance from the mouth.
    Foam is bright because light wanders through it; that is done here by hand (wrap), without noise"""
    m = Mat(name); m.m.cycles.emission_sampling = 'NONE'; den = m.attr('den')
    def knob(k): nd = m.nt.nodes.new('ShaderNodeValue'); nd.name = 'K_' + k; nd.outputs[0].default_value = KNOB[k]; return nd.outputs[0]
    if flying: d_ = m.n('VectorMath', {0: m.obj}, 1, operation='LENGTH'); den = m.math('ADD', den, m.math('MULTIPLY_ADD', d_, -6.4, knob('white')), clamp=True); m.obj = m.attr('rest', out='Vector'); ray = m.n('VectorMath', {0: m.n('VectorMath', {0: m.n('VectorMath', {0: m.obj}, 0, operation='NORMALIZE'), 'Scale': 1.0}, 0, operation='SCALE'), 1: m.n('VectorMath', {0: m.obj, 'Scale': 1.6}, 0, operation='SCALE')}, 0, operation='ADD')      # threads along the flight: the direction counts much, the distance little
    def dome(scale): v = m.n('TexVoronoi', {'Vector': m.obj, 'Scale': scale}); return m.math('SQRT', m.math('SUBTRACT', 1.0, m.math('POWER', m.math('MINIMUM', m.math('MULTIPLY', v, 1.35), 1.0), 2.0)))
    n1 = m.noise(150, 3); d1, d2, d3 = dome(430.), dome(1150.), dome(2500.); nr = m.near(.30, 1.5); h = m.math('ADD', m.math('MULTIPLY', d1, m.ramp(m.noise(170, 2), (.60, 0.0), (.68, 1.1))), m.math('ADD', m.math('MULTIPLY', d2, .40), m.math('MULTIPLY', d3, .22))); b = m.n('Bump', {'Height': h, 'Distance': knob('bump') if flying else m.math('MULTIPLY', knob('bump'), knob('neck')), 'Strength': nr})
    n2 = m.noise(620, 3); pit = m.math('SUBTRACT', 1.0, m.math('MULTIPLY', knob('pit') if flying else m.math('MULTIPLY', knob('pit'), knob('neck')), m.math('SUBTRACT', 1.0, m.math('ADD', m.math('MULTIPLY', d2, .60), m.math('ADD', m.math('MULTIPLY', d3, .20), m.math('MULTIPLY', n2, .40)), clamp=True))))      # darker in the gaps between bubbles
    f = m.math('ADD', m.math('MULTIPLY', den, 1.15), m.math('MULTIPLY', m.math('SUBTRACT', m.noise(15, 5, vec=ray, rough=.68), .56), knob('streak')), clamp=True) if flying else m.math('MULTIPLY_ADD', den, 1.15, m.math('MULTIPLY_ADD', m.noise(95, 4), 1.3, -.72), clamp=True)
    white = m.mix(.62, m.n('BsdfDiffuse', {'Color': m.mixc(pit, (.36, .32, .25), (.985, .97, .93)), 'Normal': b}), m.n('BsdfTranslucent', {'Color': m.mixc(pit, (.50, .40, .25), (1., .97, .89)), 'Normal': b})); fr = m.n('Fresnel', {'IOR': 1.36, 'Normal': b})
    L_ = m.n('CombineXYZ', dict(enumerate((RIM - NECK).normalized()))); wrap = m.math('POWER', m.math('MULTIPLY_ADD', m.n('VectorMath', {0: b, 1: L_}, 1, operation='DOT_PRODUCT'), .62, .38, clamp=True), 1.25)
    e = m.n('AddShader', {0: m.n('Emission', {'Color': (1., .73, .40) if flying else (1., .79, .50), 'Strength': m.math('MULTIPLY', m.math('MULTIPLY', wrap, knob('glow')), pit)}), 1: m.n('Emission', {'Color': (1., .90, .74), 'Strength': m.math('MULTIPLY', knob('base'), pit)})}); white = m.n('AddShader', {0: white, 1: e})
    white = m.mix(m.math('MULTIPLY_ADD', fr, .95, .01, clamp=True), white, m.n('BsdfGlossy', {'Color': (1., 1., 1.), 'Roughness': .06, 'Normal': b}))
    lw = m.nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; soft = m.math('MULTIPLY', m.math('POWER', lw.outputs['Facing'], 2.6), knob('edge')); white = m.mix(soft, white, m.n('BsdfTransparent', {'Color': (1., .985, .95)}))
    clear = m.mix(.66, m.n('BsdfGlass', {'Color': (1., .965, .885), 'Roughness': 0.0, 'IOR': 1.336}), film_(m)) if flying else m.n('BsdfGlass', {'Color': (1., .965, .885), 'Roughness': .01, 'IOR': 1.336}); return m.done(m.mix(f, clear, white))
def bubble(name):
    """one bubble of the foam: a clear skin over white froth"""
    m = Mat(name); fr = m.n('Fresnel', {'IOR': 1.40}); return m.done(m.mix(m.math('MULTIPLY_ADD', fr, .60, .01, clamp=True), m.n('BsdfTransparent', {'Color': (1., 1., 1.)}), m.n('BsdfGlossy', {'Color': (1., 1., 1.), 'Roughness': .035})))
def snowy(name, grain=1.0, tint=(.80, .87, .97)):
    m = Mat(name); nr = m.near(.6, 4.0); a = m.noise(260, 3); b = m.noise(900, 2); c = m.noise(38, 4); wet = m.attr('wet')
    h = m.math('ADD', m.math('MULTIPLY', c, 1.6), m.math('MULTIPLY', nr, m.math('ADD', a, m.math('MULTIPLY', b, .45)))); bm = m.bump(h, .0022 * grain, .85)
    col = m.mixc(wet, m.mixc(m.noise(9, 3), tint, tuple(min(1, x * 1.06) for x in tint)), (.55, .56, .52))
    p = m.bsdf(Base_Color=col, Roughness=m.math('MULTIPLY_ADD', wet, -.45, .62), Normal=bm, Specular_IOR_Level=.35, Sheen_Weight=.15)
    return m.done(m.mix(.22, p, m.n('BsdfTranslucent', {'Color': (.80, .88, 1.), 'Normal': bm})))
def crystal(name, a=.5):
    """loose snow: bright, slightly see-through, with tiny mirrors"""
    m = Mat(name); s = m.mix(a, m.n('BsdfDiffuse', {'Color': (.90, .93, .98)}), m.n('BsdfTranslucent', {'Color': (.90, .94, 1.)})); return m.done(m.mix(.16, s, m.n('BsdfGlossy', {'Color': (1., 1., 1.), 'Roughness': .22})))
def metal(name, col, rough=.3, crumple=0.0, scale=300, wear=None):
    m = Mat(name); n1 = m.noise(scale, 4); r = m.math('MULTIPLY_ADD', n1, .28, rough - .12)
    b = m.bump(m.math('ADD', n1, m.n('TexVoronoi', {'Vector': m.obj, 'Scale': scale * .42}, feature='F1')), .0009 * max(crumple, .02), min(1., .25 + crumple))
    return m.done(m.bsdf(Base_Color=m.mixc(m.noise(scale * .25, 3), col, tuple(c * .72 for c in col)), Metallic=1.0, Roughness=r, Normal=b))

# ------------------------------------------------------------------ flying: the frozen shape at world time 1 plus one number
_w, _ws = [], []
POP, SOFT = .030, .16      # seconds: at midnight the spray and the cork are at full speed within two or three frames, the snow sets off gently
BURST, DRAG = 3.0, 2.1      # how fast the spray spreads after midnight and how soon the air slows it
def off(u, soft=POP):
    """time since midnight, but starting from rest"""
    return u * u / (u + soft)
def drop(g, vt):
    """how far something has fallen that air lets fall at most vt m/s: mist hangs, big drops drop"""
    return vt * g - vt * vt / 9.2 * (1 - math.exp(-9.2 * g / vt))
def fly(o, kind, first=True, vt=7.0):
    """a modifier that moves the points of o from their place at world time 1 to their place at world time w.
    'spray': needs the attribute age;  'snow': needs the attribute vel (m/s)"""
    ng = bpy.data.node_groups.new('fly_' + kind, 'GeometryNodeTree'); N, L = ng.nodes, ng.links
    for io in ('INPUT', 'OUTPUT'): ng.interface.new_socket('Geometry', in_out=io, socket_type='NodeSocketGeometry')
    gi, go, val = N.new('NodeGroupInput'), N.new('NodeGroupOutput'), N.new('ShaderNodeValue'); val.name = 'w'; val.outputs[0].default_value = 1.0
    def m(op, a, b=0.0):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def vec(op, a, b=None, scale=None):
        n = N.new('ShaderNodeVectorMath'); n.operation = op; L.new(a, n.inputs[0])
        if b is not None: L.new(b, n.inputs[1])
        if scale is not None: L.new(scale, n.inputs['Scale'])
        return n.outputs[0]
    def named(name, kind_):
        n = N.new('GeometryNodeInputNamedAttribute'); n.data_type = kind_; n.inputs['Name'].default_value = name; return [x for x in n.outputs if x.enabled and x.name == 'Attribute'][0]
    w = val.outputs[0]; pos = N.new('GeometryNodeInputPosition').outputs[0]; sp = N.new('GeometryNodeSetPosition'); u_ = m('MAXIMUM', m('SUBTRACT', w, 1.0), 0.0); after = m('DIVIDE', m('MULTIPLY', u_, u_), m('ADD', u_, POP if kind == 'spray' else SOFT))
    if kind == 'spray':
        age = named('age', 'FLOAT'); H = lambda x: m('SUBTRACT', 1.0, m('EXPONENT', m('MULTIPLY', x, -KAPPA)))
        aw = m('MAXIMUM', m('SUBTRACT', age, m('MULTIPLY', m('SUBTRACT', 1.0, m('MINIMUM', w, 1.0)), EARLY)), 0.0); k = m('DIVIDE', H(aw), m('MAXIMUM', H(age), 1e-4)); st = N.new('ShaderNodeMapRange'); st.interpolation_type = 'SMOOTHSTEP'; L.new(age, st.inputs['Value']); st.inputs['From Min'].default_value = .13; st.inputs['From Max'].default_value = .34     # the jet at the mouth stands still in shape, like a fountain
        calm = m('ADD', .80, m('MULTIPLY', m('MINIMUM', w, 1.0), .20)); k = m('ADD', m('MULTIPLY', k, st.outputs[0]), m('MULTIPLY', calm, m('SUBTRACT', 1.0, st.outputs[0]))); k0 = k; k = m('ADD', k, m('DIVIDE', m('MULTIPLY', after, BURST), m('ADD', m('MULTIPLY', after, DRAG), 1.0)))
        cx = N.new('ShaderNodeCombineXYZ'); o['vt'] = vt; L.new(m('MULTIPLY', m('SUBTRACT', m('MULTIPLY', after, vt), m('MULTIPLY', m('SUBTRACT', 1.0, m('EXPONENT', m('MULTIPLY', after, -9.2 / vt))), vt * vt / 9.2)), -1.0), cx.inputs[2]); q = vec('ADD', vec('SCALE', pos, scale=k), cx.outputs[0])
        # keep the jet as wide as the mouth where it has only just come out
        ax = N.new('ShaderNodeCombineXYZ'); [setattr(ax.inputs[i], 'default_value', v) for i, v in enumerate(Vector((.30, -.20, .93)).normalized())]; dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(pos, dt.inputs[0]); L.new(ax.outputs[0], dt.inputs[1])
        side = vec('SUBTRACT', pos, vec('SCALE', ax.outputs[0], scale=dt.outputs['Value'])); ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(side, ln.inputs[0]); fit = m('MINIMUM', m('DIVIDE', .0088, m('MAXIMUM', ln.outputs['Value'], 1e-5)), 1.0)
        q = vec('ADD', q, vec('SCALE', side, scale=m('MULTIPLY', fit, m('SUBTRACT', 1.0, k0))))
    else: q = vec('ADD', pos, vec('SCALE', named('vel', 'FLOAT_VECTOR'), scale=m('ADD', m('SUBTRACT', m('MINIMUM', w, 1.0), 1.0), after)))
    L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(q, sp.inputs['Position']); last = sp.outputs[0]
    if kind == 'spray' and 'scl' in o.data.attributes:      # a drop grows as it comes out of the bottle
        g = N.new('ShaderNodeMapRange'); g.interpolation_type = 'SMOOTHSTEP'; L.new(aw, g.inputs['Value']); g.inputs['From Max'].default_value = .05; big_ = m('MAXIMUM', g.outputs[0], m('SUBTRACT', 1.0, st.outputs[0])); sa = N.new('GeometryNodeStoreNamedAttribute'); sa.data_type = 'FLOAT_VECTOR'; sa.domain = 'POINT'; sa.inputs['Name'].default_value = 'scl'
        L.new(last, sa.inputs['Geometry']); L.new(vec('SCALE', named('scl', 'FLOAT_VECTOR'), scale=big_), [i for i in sa.inputs if i.name == 'Value' and i.enabled][0]); last = sa.outputs[0]
    L.new(last, go.inputs[0])
    md = o.modifiers.new('fly', 'NODES'); md.node_group = ng
    if first and len(o.modifiers) > 1: o.modifiers.move(len(o.modifiers) - 1, 0)
    dynval(ng, 'nodes["w"].outputs[0].default_value'); (_ws if kind == 'spray' else _w).append(val); return o

def specks(name, P, size, age, mat, c):
    """the finest drops as true points, not as copies of a ball: a moving frame with 80,000 copies takes far longer to prepare"""
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co', np.asarray(P, np.float32).ravel()); attr(me, 'age', age); attr(me, 'scl', np.repeat(np.asarray(size)[:, None], 3, 1), 'FLOAT_VECTOR'); o = add(name, me, c, NECK, mat=mat)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree'); N, L = ng.nodes, ng.links
    for io in ('INPUT', 'OUTPUT'): ng.interface.new_socket('Geometry', in_out=io, socket_type='NodeSocketGeometry')
    gi, go, mp, sm, na, sx = N.new('NodeGroupInput'), N.new('NodeGroupOutput'), N.new('GeometryNodeMeshToPoints'), N.new('GeometryNodeSetMaterial'), N.new('GeometryNodeInputNamedAttribute'), N.new('ShaderNodeSeparateXYZ')
    na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = 'scl'; L.new([x for x in na.outputs if x.enabled and x.name == 'Attribute'][0], sx.inputs[0]); L.new(sx.outputs[0], mp.inputs['Radius']); L.new(gi.outputs[0], mp.inputs['Mesh']); sm.inputs['Material'].default_value = mat; L.new(mp.outputs[0], sm.inputs['Geometry']); L.new(sm.outputs[0], go.inputs[0])
    md = o.modifiers.new('points', 'NODES'); md.node_group = ng; fly(o, 'spray', vt=.8); return o
def frames(P, dirs, size, key, stretch=None):
    """matrices for scatter(): place, axis (unit vectors), size; stretch: how much longer along the axis"""
    n = len(P); d = np.asarray(dirs, float); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; r = rng('roof', 'frames', key).normal(size=(n, 3)); x = np.cross(d, r); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(d, x)
    s = np.asarray(size, float); st = np.ones(n) if stretch is None else np.asarray(stretch); M = np.zeros((n, 4, 4)); M[:, :3, 0] = x * (s / np.sqrt(st))[:, None]; M[:, :3, 1] = y * (s / np.sqrt(st))[:, None]; M[:, :3, 2] = d * (s * st)[:, None]; M[:, :3, 3] = P; M[:, 3, 3] = 1; return M
def ball(sub=3):
    import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1.0); v = np.array([x.co[:] for x in b.verts]); f = np.array([[q.index for q in p.verts] for p in b.faces]); b.free(); return v, f
def wobbly(key, sub=3, amount=.10, scale=1.1, squash=(1, 1, 1)):
    v, f = ball(sub); return v * (1 + amount * fbm(v + rng('roof', 'wob', key).uniform(0, 30, 3), scale, 2)[:, None]) * np.array(squash), f
def tube(P, r, seg=10, close=False):
    """verts and quads of a tube along points P with radius r (number or list)"""
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,)); T = np.gradient(P, axis=0) if not close else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    u = np.cross(T[0], (0.3, .2, 1.)); u /= np.linalg.norm(u); U = [u]
    for i in range(1, n): u = U[-1] - T[i] * (U[-1] @ T[i]); U.append(u / np.linalg.norm(u))
    U = np.array(U); V = np.cross(T, U); a = np.arange(seg) * 2 * np.pi / seg; v = P[:, None] + r[:, None, None] * (U[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None])
    i = np.arange(n if close else n - 1)[:, None]; j = np.arange(seg)[None]; i2 = (i + 1) % n; j2 = (j + 1) % seg; return v.reshape(-1, 3), np.stack([i * seg + j, i * seg + j2, i2 * seg + j2, i2 * seg + j], -1).reshape(-1, 4)

# ------------------------------------------------------------------ bottle
OUT = [(0, .014), (.026, .008), (.037, .001), (.0425, .0025), (.044, .010), (.044, .06), (.044, .122), (.0436, .136), (.0420, .152), (.0380, .172), (.0315, .195), (.0246, .217), (.0192, .236), (.0162, .253), (.0150, .268), (.0147, .2785)]
RING = [(.0147, .2785), (.0158, .2795), (.0168, .2815), (.0169, .2850), (.0160, .2878), (.0149, .2888)]
LIP = [(.0149, .2888), (.0147, .2950), (.0142, .2985), (.0128, .3000), (.0108, .2996), (.0096, .2975)]
INN = [(.0096, .2975), (.0092, .288), (.0092, .272), (.0104, .254), (.0135, .236), (.0190, .217), (.0262, .195), (.0332, .172), (.0378, .152), (.0398, .136), (.0405, .11), (.0405, .03), (.0385, .018), (.028, .017), (0, .026)]
def outer_r(z): P = np.array(OUT[4:] + RING[1:]); return np.interp(z, P[:, 1], P[:, 0])
def bottle(c, near=True):
    seg = 160; prof = np.concatenate([spline(OUT, 90), spline(RING, 18)[1:], spline(LIP, 18)[1:], spline(INN, 70)[1:]]); v, f = revolve(prof, seg, 'Z'); f = f[:, ::-1]
    g = Mat('bottle_glass'); frost = g.math('MULTIPLY', g.ramp(g.noise(26, 5, rough=.62), (.40, 0.0), (.66, 1.0)), g.ramp(g.n('SeparateXYZ', {0: g.gen}, 2), (.0, 1.0), (.30, .55), (.75, .22), (.9, .06)))
    fine = g.noise(1400, 2); bm = g.bump(fine, .0002, g.near(.4, 1.6)); gl = g.n('BsdfGlass', {'Color': (.33, .47, .17), 'Roughness': g.math('MULTIPLY', frost, .22), 'IOR': 1.52}); hz = g.bsdf(Base_Color=(.70, .77, .82), Roughness=.55, Normal=bm)
    add('bottle', mesh('bottle', v, f, True), c, BOT, mat=g.done(g.mix(g.math('MULTIPLY', frost, .42), gl, hz)))
    wine = [(0, .0262)] + [(r + .0002, z) for r, z in reversed(INN[6:-1])] + [(0, .1955)]; v, f = revolve(spline(wine[1:-1], 50), 96, 'Z'); add('wine', mesh('wine', v, f, True), c, BOT, mat=liquid('wine', (.98, .86, .52)))
    fo = [(r - .0004, z) for r, z in reversed(INN[:7])]; v, f = revolve(spline(fo, 50), 64, 'Z'); fm = foamy('foam_in'); o = add('foam_in', mesh('foam_in', v, f, True), c, BOT, mat=fm); attr(o.data, 'den', np.full(len(v), 1.0))
    # label: matte cream paper, embossed frame and a small pattern, no writing
    a = np.linspace(-1.32, 1.32, 120); z = np.linspace(.030, .112, 60); A, Z = np.meshgrid(a, z); face = math.atan2(-.95, -.12)
    n1 = fbm(np.stack([A.ravel() * 6, Z.ravel() * 130, 0 * A.ravel()], 1), 1., 3, 'paper'); R = .04425 + .00012 * n1.reshape(A.shape) + .0011 * smooth(np.abs(A), 1.18, 1.32) * (.5 + .5 * fbm(np.stack([Z.ravel() * 60, A.ravel() * 0, A.ravel()], 1), 1., 2, 'curl').reshape(A.shape))
    v = np.stack([R * np.cos(A + face), R * np.sin(A + face), Z], -1).reshape(-1, 3); i = (np.arange(59)[:, None] * 120 + np.arange(119)[None]).ravel(); lb = mesh('label', v, np.stack([i, i + 1, i + 121, i + 120], 1), True); attr(lb, 'lu', A.ravel() / 1.32); attr(lb, 'lv', ((Z - .071) / .041).ravel())
    m = Mat('label'); u, w = m.attr('lu'), m.attr('lv'); au, aw = m.math('ABSOLUTE', u), m.math('ABSOLUTE', w)
    def line(d, at, th): return m.math('LESS_THAN', m.math('ABSOLUTE', m.math('SUBTRACT', d, at)), th)
    box_ = m.math('MAXIMUM', m.math('MULTIPLY', au, 1.09), m.math('MULTIPLY', aw, 1.16)); frame = m.math('MAXIMUM', line(box_, .97, .022), line(box_, .88, .007))
    dia = m.math('ADD', m.math('MULTIPLY', au, 1.42), aw); inner = m.math('MAXIMUM', line(dia, .42, .02), line(dia, .33, .008)); lat = m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', u, 1.42), w), 58.)), m.math('SINE', m.math('MULTIPLY', m.math('SUBTRACT', m.math('MULTIPLY', u, 1.42), w), 58.)))
    lat = m.math('MULTIPLY', m.math('GREATER_THAN', lat, .25), m.math('LESS_THAN', dia, .30)); gold = m.math('MAXIMUM', m.math('MAXIMUM', frame, inner), lat, clamp=True); damp = m.ramp(m.noise(30, 4), (.42, 0.0), (.62, 1.0)); fib = m.noise(900, 3)
    b = m.bump(m.math('ADD', gold, m.math('MULTIPLY', fib, .35)), .0003, .8); paper = m.bsdf(Base_Color=m.mixc(m.math('MULTIPLY', damp, .5), (.70, .64, .52), (.47, .42, .33)), Roughness=.78, Normal=b, Specular_IOR_Level=.25); au_ = m.bsdf(Base_Color=(.80, .56, .24), Metallic=1.0, Roughness=.36, Normal=b)
    add('label', lb, c, BOT, mat=m.done(m.mix(m.math('MULTIPLY', gold, .92), paper, au_)))
    # gold foil, torn at the top
    na, nz = 420, 90; a = np.arange(na) * 2 * np.pi / na; k = np.linspace(0, 1, nz); A, K = np.meshgrid(a, k); ring = lambda q, s: np.stack([np.cos(q) * s, np.sin(q) * s], -1)
    edge = .262 + .010 * fbm(np.column_stack([ring(a, 1.6), 0 * a]), 1., 3, 'tear') + .0035 * np.abs(fbm(np.column_stack([ring(a, 9.), 0 * a]), 1., 3, 'tear2')) - .016 * np.exp(-((a - 4.35) / .22) ** 2); bott = .1905 + .0008 * np.sin(3 * a)
    Z = bott + (edge - bott) * K; q = np.column_stack([ring(A.ravel(), 2.2), Z.ravel() * 150]); cr = np.abs(fbm(q, 1.0, 4, 'crumple')) + .45 * np.abs(fbm(q * np.array([1.6, 1.6, .25]), 2.2, 3, 'fold')); lift = smooth(K, .90, 1.0) * (.0008 + .0022 * np.clip(fbm(np.column_stack([ring(A.ravel(), 3.0), 0 * A.ravel()]), 1., 2, 'lift'), 0, 1).reshape(A.shape))
    R = outer_r(Z) + .0004 + .0011 * cr.reshape(A.shape) + lift; v = np.stack([R * np.cos(A), R * np.sin(A), Z], -1).reshape(-1, 3); i = np.arange(nz - 1)[:, None]; j = np.arange(na)[None]; f = np.stack([i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j], -1).reshape(-1, 4)
    gold_m = metal('foil', (.86, .60, .26), .30, .25, 700); add('foil', mesh('foil', v, f, True), c, BOT, mat=gold_m)
    # foam that slides down the neck: bubbles of all sizes (roof/froth.py)
    d = np.load(f'{ROOT}/assets/roof_froth.npz'); fr_ = foamy('foam_run'); o = add('foam_run', mesh('foam_run', d['v'], d['q'], True), c, BOT, mat=fr_); attr(o.data, 'den', d['den']); v, f = ball(3); C, R = d['bc'].astype(float), d['br'].astype(float)
    if near: r = rng('roof', 'skins'); k = r.random(len(C)) < .55; scatter('skins', add('skin_src', mesh('skin_src', v, f, True), c, mat=bubble('skin')), frames(C[k] + np.array(BOT), r.normal(size=(k.sum(), 3)), R[k] * 1.12, 'skins'), c)
    if near:     # condensation: thousands of small flat drops, and snow crystals that stick
        r = rng('roof', 'dew'); n = 5200; z = .012 + .235 * r.random(n) ** .9; a = r.random(n) * 2 * np.pi; R = outer_r(z); keep = ~((np.abs((a - face + np.pi) % (2 * np.pi) - np.pi) < 1.34) & (z > .028) & (z < .114)) & (z < .188); z, a, R = z[keep], a[keep], R[keep]
        s = .00028 * np.exp(r.normal(0, .55, len(z))); s = np.minimum(s, .0017); P = np.stack([R * np.cos(a), R * np.sin(a), z], 1) + np.array(BOT); d = np.stack([np.cos(a), np.sin(a), .25 * np.ones(len(a))], 1); v, f = wobbly('dew', 2, .12, 1.2, (1, 1.1, .55))
        scatter('dew', add('dew_src', mesh('dew_src', v, f, True), c, mat=liquid('water', (1, 1, 1))), frames(P, d, s, 'dew'), c)
        n = 1500; z = .035 + .15 * r.random(n) ** 2.2; a = r.random(n) * 2 * np.pi; keep = fbm(np.stack([np.cos(a) * 2, np.sin(a) * 2, z * 40], 1), 1., 2, 'stick') > .05; z, a = z[keep], a[keep]; R = outer_r(z) + .0004; v, f = wobbly('grain0', 1, .5, 2.)
        scatter('stuck', add('stuck_src', mesh('stuck_src', v, f), c, mat=crystal('snow_stuck')), frames(np.stack([R * np.cos(a), R * np.sin(a), z], 1) + np.array(BOT), r.normal(size=(len(z), 3)), .0005 * np.exp(r.normal(0, .5, len(z))), 'stuck'), c)

def cage(c):
    """the wire cage in the snow: a ring, four legs, a twisted loop"""
    r = rng('roof', 'cage'); P = []; t = np.linspace(0, 2 * np.pi, 60)[:-1]; wire = .00048; ring0 = np.stack([.0125 * np.cos(t), .0125 * np.sin(t), .030 + .0006 * np.sin(4 * t)], 1); low = np.stack([.0170 * np.cos(t) * (1 + .05 * np.sin(3 * t)), .0175 * np.sin(t), .0015 + .0012 * np.sin(2 * t + 1)], 1); P += [tube(ring0, wire, 8, True), tube(low, wire, 8, True)]
    for i in range(4):
        a = i * np.pi / 2 + .3; k = np.linspace(0, 1, 40); tw = 2 * np.pi * 6 * k
        for s in (0, np.pi): R = .0125 + .0048 * k ** .8; P.append(tube(np.stack([R * np.cos(a) + .0005 * np.cos(tw + s), R * np.sin(a) + .0005 * np.sin(tw + s), .030 - .0285 * k + .002 * np.sin(k * 3)], 1), wire * .8, 6))
    k = np.linspace(0, 1, 50); lp = np.stack([.0175 + .016 * np.sin(np.pi * k) + .006 * k, .0055 * np.sin(2 * np.pi * k), .0015 + .010 * np.sin(np.pi * k)], 1); P.append(tube(lp, wire * .9, 6)); v, f = join(P)
    add('cage', mesh('cage', v, f, True), c, (.205, -37.40, SNOW_Z + .014), (1.05, .35, .7), mat=metal('wire', (.62, .60, .56), .28))

# ------------------------------------------------------------------ cork
def cork(c):
    """a used champagne cork. Its own origin is the middle, its axis is Z, the metal cap is up"""
    prof = [(0, -.0232), (.0080, -.0234), (.0128, -.0228), (.0147, -.0205), (.0150, -.0170), (.0144, -.0125), (.0131, -.0070), (.0119, -.0020), (.0115, .0020), (.0120, .0048), (.0142, .0072), (.0160, .0100), (.0166, .0140), (.0164, .0180), (.0150, .0212), (.0115, .0234), (.0060, .0243), (0, .0245)]
    pr = spline(prof, 230); seg = 420; v, f = revolve(pr, seg, 'Z'); f = f[:, ::-1]; rr = np.linalg.norm(v[:, :2], axis=1); ang = np.arctan2(v[:, 1], v[:, 0]); d = v / np.maximum(np.linalg.norm(v * np.array([1, 1, .5]), axis=1), 1e-6)[:, None]; nrm = np.stack([np.cos(ang), np.sin(ang), 0 * ang], 1) * smooth(rr, .004, .012)[:, None]; nrm[:, 2] = np.sign(v[:, 2]) * (1 - smooth(rr, .007, .0135)); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-6)[:, None]
    big = fbm(v, 70., 3, 'cork1') * .00055; pits = fbm(v, 420., 3, 'cork2'); fine = fbm(v, 1300., 2, 'cork3') * .00006; pit = -.0012 * smooth(pits, .50, .95) - .0007 * smooth(fbm(v * np.array([1, 1, .35]), 700., 3, 'cork4'), .42, .85) - .0004 * smooth(fbm(v * np.array([.4, .4, 1]), 1500., 2, 'cork5'), .45, .8)
    dents = -sum(.0010 * np.exp(-(((ang - a + np.pi) % (2 * np.pi) - np.pi) * .015 / .0011) ** 2) * smooth(v[:, 2], .006, .011) for a in (.3, .3 + np.pi / 2, .3 - np.pi / 2, .3 + np.pi)); groove = -.0006 * np.exp(-((v[:, 2] + .0135) / .0004) ** 2) - .0005 * np.exp(-((v[:, 2] + .0185) / .00035) ** 2)
    w = v + nrm * (big + pit + fine + dents + groove)[:, None]; me = mesh('cork', w, f, True); attr(me, 'pit', np.clip(-pit / .0011, 0, 1))
    m = Mat('cork'); z = m.n('SeparateXYZ', {0: m.obj}, 2); wv = m.n('VectorMath', {0: m.obj, 1: m.n('VectorMath', {0: m.n('VectorMath', {0: m.noise(620, 3, out=1), 1: (.5, .5, .5)}, operation='SUBTRACT'), 'Scale': .0030}, operation='SCALE')}, operation='ADD')
    def grains(sc):
        g = m.nt.nodes.new('ShaderNodeTexVoronoi'); m.nt.links.new(wv, g.inputs['Vector']); g.inputs['Scale'].default_value = sc; e = m.nt.nodes.new('ShaderNodeTexVoronoi'); m.nt.links.new(wv, e.inputs['Vector']); e.inputs['Scale'].default_value = sc; e.feature = 'DISTANCE_TO_EDGE'; return m.n('SeparateColor', {0: g.outputs['Color']}), e.outputs[0]
    t1, e1 = grains(360.); t2, e2 = grains(820.); pick = m.ramp(m.noise(260, 2), (.47, 0.0), (.50, 1.0)); tone = m.n('SeparateColor', {0: m.mixc(pick, m.n('CombineColor', {0: t1, 1: t1, 2: t1}), m.n('CombineColor', {0: t2, 1: t2, 2: t2}))}); edge = m.n('SeparateColor', {0: m.mixc(pick, m.n('CombineColor', {0: e1}), m.n('CombineColor', {0: e2}))})
    gran = m.ramp(tone, (0, (.27, .150, .065)), (.2, (.42, .255, .125)), (.55, (.56, .365, .195)), (.85, (.66, .455, .26)), (1, (.74, .54, .33))); gran = m.mixc(m.math('MULTIPLY', m.noise(1500, 4), .5), gran, m.mixc(1.0, gran, (.62, .55, .48), 'MULTIPLY')); fibre = m.ramp(m.noise(120, 6, m.n('Mapping', {0: m.obj, 'Scale': (1., 1., 5.)})), (.3, (.42, .25, .12)), (.5, (.55, .355, .185)), (.7, (.66, .45, .25)))
    disc = m.ramp(m.math('ADD', z, .5), (.4862, 1.0), (.4868, 0.0)); col = m.mixc(disc, gran, fibre); col = m.mixc(m.math('MULTIPLY', m.math('MULTIPLY', m.ramp(edge, (0, 1.0), (.07, 0.0)), m.ramp(m.noise(300, 3), (.35, .15), (.65, .75))), m.math('SUBTRACT', 1.0, disc)), col, (.20, .105, .045)); col = m.mixc(m.math('MULTIPLY', m.attr('pit'), .9), col, (.10, .052, .024)); wet = m.math('MULTIPLY', m.ramp(m.noise(75, 4), (.36, 0.0), (.62, 1.0)), m.ramp(m.math('ADD', z, .5), (.485, 1.0), (.506, .35)))
    col = m.mixc(m.math('MULTIPLY', wet, .55), col, m.mixc(1.0, col, (.52, .42, .36), 'MULTIPLY')); b = m.bump(m.math('ADD', m.math('MULTIPLY', tone, .6), m.math('ADD', m.noise(2600, 3), m.math('MULTIPLY', m.ramp(edge, (0, 0.0), (.08, 1.0)), .6))), .00022, .9)
    o = add('cork', me, c, mat=m.done(m.bsdf(Base_Color=col, Roughness=m.math('MULTIPLY_ADD', wet, -.38, .82), Normal=b, Specular_IOR_Level=.4, Coat_Weight=m.math('MULTIPLY', wet, .55), Coat_Roughness=.12)))
    # metal cap: pressed tin with a rolled rim and a plain raised star
    cp = [(0, .0262), (.0050, .0261), (.0085, .0258), (.0098, .0252), (.0112, .0255), (.0128, .0250), (.0143, .0236), (.0150, .0218), (.0152, .0204), (.0157, .0199), (.0160, .0204), (.0158, .0211)]; v, f = revolve(spline(cp, 90), 220, 'Z'); f = f[:, ::-1]; r2 = np.linalg.norm(v[:, :2], axis=1); a = np.arctan2(v[:, 1], v[:, 0])
    v[:, 2] += .0005 * smooth(np.cos(8 * a) * .5 + .5 - (r2 / .0085) * .9, 0, .15) * (r2 < .0088) - sum(.0009 * np.exp(-(((a - q + np.pi) % (2 * np.pi) - np.pi) * .013 / .0010) ** 2) * smooth(r2, .0095, .013) for q in (.3, .3 + np.pi / 2, .3 - np.pi / 2, .3 + np.pi)); v[:, 2] += .0002 * fbm(v, 160., 3, 'cap')
    p = add('cork_cap', mesh('cork_cap', v, f, True), c, mat=metal('tin', (.80, .58, .28), .26, .06, 500)); p.parent = o
    # champagne on it: drops and a wet film at the lower end
    r = rng('roof', 'corkdew'); n = 130; k = r.integers(0, len(w), n); P = w[k]; s = .00045 * np.exp(r.normal(0, .55, n)); vv, ff = wobbly('dew', 3, .10, 1.2, (1, 1.1, .6)); d = add('corkdew_src', mesh('corkdew_src', vv, ff, True), c, mat=liquid('corkdew')); q = scatter('corkdew', d, frames(P, nrm[k], np.minimum(s, .0016), 'corkdew'), c); q.parent = o
    o.scale = (1.06,) * 3; return dyn(o)

# ------------------------------------------------------------------ snow
def ledge_height(x, y):
    """snow on the cap stone: height of its surface over SNOW_Z (numpy arrays)"""
    p = np.stack([x, y, 0 * x], 1); h_ = .018 * fbm(p, 2.1, 3, 'drift') + .0075 * fbm(p, 8., 4, 'crust') + .0016 * fbm(p, 60., 3, 'grit'); r = np.hypot(x - BOT.x, y - BOT.y); wob = 1 + .16 * fbm(np.stack([np.arctan2(y - BOT.y, x - BOT.x) * 1.3, 0 * x, 0 * x], 1), 1., 2, 'dent')
    h_ = h_ * smooth(r, .03, .30) + .012 * np.exp(-((r / wob - .083) / .022) ** 2) - .034 * (1 - smooth(r / wob, .046, .072)); r2 = np.hypot(x - .215, y + 37.365); h_ -= .007 * np.exp(-(r2 / .02) ** 2); return h_
def ledge_snow(c, seg):
    stone = Mat('ledge_stone'); a = stone.noise(6, 6); b = stone.noise(90, 5); col = stone.mixc(a, (.19, .17, .15), (.33, .31, .28)); col = stone.mixc(stone.ramp(b, (.35, 1.0), (.5, 0.0)), col, (.10, .09, .085)); sm = stone.done(stone.bsdf(Base_Color=col, Roughness=.82, Normal=stone.bump(stone.math('ADD', a, stone.math('MULTIPLY', b, .5)), .006, .8)))
    parts = []
    for i in range(-20, 21): parts.append(box(1.488, .75, .16, (i * 1.5, -37.525, 131.92)))
    parts.append(box(61, .55, 1.0, (0, -37.55, 131.35))); v, f = join(parts); o = add('ledge', mesh('ledge', v, f), c, mat=sm); bevel(o, .012, 3)
    M = snowy('snow_ledge'); 
    def strip(name, xs, ns, fine):
        s = np.linspace(-1, 1, ns); s = np.sign(s) * np.abs(s) ** .92 if fine else s; X, S = np.meshgrid(xs, s); x, q = X.ravel(), S.ravel(); half = .375 + .030 + .022 * fbm(np.stack([x, np.sign(q) * 3., 0 * x], 1), 1.7, 3, 'cornice'); front = q > 0; half = np.where(front, half + .028, half)
        th = np.clip((np.abs(q) - .80) / .20, 0, 1) * np.pi * .86; flat = np.minimum(np.abs(q), .80) / .80; rad = .050; y = -37.525 + np.sign(q) * (flat * (half - rad) + rad * np.sin(th)); drop = rad * (1 - np.cos(th)) * 1.05
        hh = ledge_height(x, y); z = SNOW_Z + hh * np.cos(np.minimum(th, np.pi / 2)) - drop; bulge = .006 * fbm(np.stack([x, y, z], 1), 14., 3, 'edge') * np.sin(np.minimum(th, np.pi / 2)); y = y + np.sign(q) * bulge; v = np.stack([x, y, z], 1); nx = len(xs)
        i = (np.arange(ns - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); o = add(name, mesh(name, v, np.stack([i, i + 1, i + nx + 1, i + nx], 1), True), c, mat=M); r = np.hypot(x - BOT.x, y - BOT.y); spots = smooth(fbm(np.stack([x, y, 0 * x], 1), 55., 2, 'spots'), .62, .75) * np.exp(-(r / .22) ** 2); attr(o.data, 'wet', np.clip(1 - smooth(r, .048, .070) + spots, 0, 1)); return v
    v = strip('snow_near', np.arange(-.75, 1.75, .0038), 260, True); strip('snow_left', np.linspace(-30, -.75, 500), 70, False); strip('snow_right', np.linspace(1.7462, 30, 480), 70, False); return v
def crumbs(c, v):
    """loose grains on top of the crust, and flat crystals that sparkle. They stay where they are, so nothing flickers"""
    r = rng('roof', 'crumbs'); w = np.exp(-((v[:, 0] - .3) / .55) ** 2); k = r.choice(len(v), 42000, p=w / w.sum()); P = v[k] + r.normal(0, .0016, (len(k), 3)) * np.array([1, 1, .25]); s = .00042 * np.exp(r.normal(0, .45, len(k))); M = frames(P, r.normal(size=(len(k), 3)), s, 'crumbs')
    for i in range(3): vv, ff = wobbly(('grain', i), 1, .7, 2.2, (1, .8, .6)); scatter(f'crumbs{i}', add(f'crumb_src{i}', mesh(f'crumb_src{i}', vv, ff), c, mat=bpy.data.materials.get('snow_crumb') or crystal('snow_crumb', .35)), M[i::3], c)
    n = 420; k = r.choice(len(v), n, p=w / w.sum()); s = np.clip(.0024 * np.exp(r.normal(0, .50, n)), .001, .0065); P = v[k] + np.array([0, 0, 1]) * s[:, None] * .15; ok = np.hypot(P[:, 0] - BOT.x, P[:, 1] - BOT.y) > .055; M = frames(P[ok], r.normal(size=(ok.sum(), 3)), s[ok], 'lumps')
    for i in range(3): vv, ff = wobbly(('lump', i), 4, .38, 1.5, (1, .9, .8)); o = add(f'lump_src{i}', mesh(f'lump_src{i}', vv, ff, True), c, mat=crystal('snow_lump', .55) if i == 0 else bpy.data.materials['snow_lump']); scatter(f'lumps{i}', o, M[i::3], c)
    n = 9000; k = r.choice(len(v), n, p=w / w.sum()); a = np.arange(6) * np.pi / 3; hexa = mesh('spark_src', np.stack([np.cos(a), np.sin(a), 0 * a], 1), [tuple(range(6))]); m = Mat('spark'); sp = add('spark_src', hexa, c, mat=m.done(m.mix(.75, m.n('BsdfTranslucent', {'Color': (.9, .95, 1.)}), m.n('BsdfGlossy', {'Color': (1., 1., 1.), 'Roughness': .28}))))
    scatter('sparks', sp, frames(v[k] + np.array([0, 0, .0006]), r.normal(size=(n, 3)) * .9 + np.array([0, -.2, .8]), .00035 * np.exp(r.normal(0, .5, n)), 'sparks'), c)

def path_distance(P):
    """distance of points to the camera's way between the drops"""
    d = np.full(len(P), 9.)
    for W_ in (PATH, PATH2):
        K = [np.array(k) for k in W_]
        for a, b in zip(K[:-1], K[1:]): e = b - a; t = np.clip((P - a) @ e / max(e @ e, 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * e, axis=1))
    return d
def flake(key):
    """a cluster of crystals, about 1 unit across: arms and plates stuck together"""
    r = rng('roof', 'flake', key); V, F, n = [], [], 0
    for i in range(int(r.integers(7, 14))):
        q = Quaternion(Vector(r.normal(size=3)).normalized(), r.uniform(0, 6.28)); o = r.normal(0, .20, 3); R = r.uniform(.16, .38)
        for k in range(6):
            a = k * math.pi / 3; u = np.array([math.cos(a), math.sin(a), 0]); p = np.array([-math.sin(a), math.cos(a), 0]); w = R * .10
            for q0, q1, w0, w1, s in ((0, 1, w, w * .5, 0), (.45, .78, w * .7, w * .2, 1), (.45, .78, w * .7, w * .2, -1), (.70, .95, w * .6, w * .2, 1), (.70, .95, w * .6, w * .2, -1)):
                b0 = u * R * q0; dr = u if s == 0 else u * .5 + p * s * .87; b1 = u * R if s == 0 else b0 + dr * R * (q1 - q0); pe = np.cross((0, 0, 1), dr); quad = [b0 - pe * w0, b0 + pe * w0, b1 + pe * w1, b1 - pe * w1]; V += [np.array(q @ Vector(x)) + o for x in quad]; F.append((n, n + 1, n + 2, n + 3)); n += 4
    return mesh(f'flake{key}', V, F)
def falling(c, seg):
    r = rng('roof', 'falling'); K = np.array(PATH); P = []
    for box_, dens in (((-1.9, 2.6, -39.6, -35.6, 131.6, 136.8), 75), ((-9, 9, -38.2, -24, 129, 143), 5.0)):
        x0, x1, y0, y1, z0, z1 = box_; n = int((x1 - x0) * (y1 - y0) * (z1 - z0) * dens); P.append(np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n), r.uniform(z0, z1, n)], 1))
    P = np.concatenate(P); vel = np.stack([.10 + r.normal(0, .06, len(P)), -.05 + r.normal(0, .06, len(P)), -.62 + r.normal(0, .12, len(P))], 1); on = (P[:, 2] < 132.14) & (P[:, 1] < -37.1) & (P[:, 1] > -37.95)
    drift = np.array([.10, -.05, -.62]); keep = (path_distance(P) > .055) & ~on & (P[:, 1] > -39.6)
    for q in (.0, .5, 1.0): keep &= np.linalg.norm(P + vel * (q - 1.0) - np.array(PATH[0]), axis=1) > .24
    for q in (0., .5, 1.):      # nothing in the way of the cork
        e = np.array(cork_place(q)[0]); a = np.array(PATH[0]); g = e - a; X = P + vel * (q - 1.0) - a; k = np.clip(X @ g / (g @ g), 0, 1.25); keep &= np.linalg.norm(X - k[:, None] * g, axis=1) > .022 + .045 * np.minimum(k, 1)
    P, vel = P[keep], vel[keep]; s = np.clip(.0034 * np.exp(r.normal(0, .34, len(P))), .0016, .0066); M = frames(P, r.normal(size=P.shape), s, 'falling'); mt = crystal('snow_air', .55); free = np.ones(len(P), bool)
    for t in np.arange(tl.MIDNIGHT, 59, .01): free &= np.linalg.norm(P + vel * off(t - tl.MIDNIGHT, SOFT) - np.array(film_cam.state(t)[0]), axis=1) > .17      # no flake flashes past the lens in a single frame while the camera shoots up
    if tl.OPENING and seg == 'roof':
        for t in np.arange(0, 1.5, 1 / 60): free &= np.linalg.norm(P + vel * (tl.world(t) - 1.0) - open_eye(t), axis=1) > .26
    for i in range(5): j = np.arange(len(P))[i::5]; j = j[free[j]]; o = scatter(f'falling{i}', add(f'flake_src{i}', flake(i), c, mat=mt), M[j], c); attr(o.data, 'vel', vel[j], 'FLOAT_VECTOR'); fly(o, 'snow')
    if tl.OPENING and seg == 'roof':      # flakes that have sunk below the ledge by the time the world stands still
        r = rng('roof', 'falling_low'); n = int(4.5 * 4.0 * 1.35 * 75); P = np.stack([r.uniform(-1.9, 2.6, n), r.uniform(-39.6, -35.6, n), r.uniform(130.25, 131.6, n)], 1); vel = np.stack([.10 + r.normal(0, .06, n), -.05 + r.normal(0, .06, n), -.62 + r.normal(0, .12, n)], 1); keep = path_distance(P) > .055
        for t in np.arange(0, 1.5, 1 / 60): keep &= np.linalg.norm(P + vel * (tl.world(t) - 1.0) - open_eye(t), axis=1) > .26
        P, vel = P[keep], vel[keep]; s = np.clip(.0034 * np.exp(r.normal(0, .34, len(P))), .0016, .0066); M = frames(P, r.normal(size=P.shape), s, 'falling_low')
        for i in range(5): o = scatter(f'falling_low{i}', bpy.data.objects[f'flake_src{i}'], M[i::5], c); attr(o.data, 'vel', vel[i::5], 'FLOAT_VECTOR'); fly(o, 'snow')
    if seg in ('roof', 'fall'): return
    # the camera climbs 34 m after midnight: snow up there too
    r = rng('roof', 'falling_high'); n = 26000; P = np.stack([r.uniform(-6, 7, n), r.uniform(-38.5, -23, n), r.uniform(143, 179, n)], 1); vel = np.stack([.10 + r.normal(0, .06, n), -.05 + r.normal(0, .06, n), -.62 + r.normal(0, .12, n)], 1); keep = np.ones(n, bool)
    for t in np.arange(56.8, 60.01, .02): keep &= np.linalg.norm(P + vel * off(t - tl.MIDNIGHT, SOFT) - np.array(film_cam.state(t)[0]), axis=1) > .17
    P, vel = P[keep], vel[keep]; s = np.clip(.0034 * np.exp(r.normal(0, .34, len(P))), .0016, .0066); M = frames(P, r.normal(size=P.shape), s, 'falling_high')
    for i in range(5): o = scatter(f'falling_high{i}', bpy.data.objects[f'flake_src{i}'], M[i::5], c); attr(o.data, 'vel', vel[i::5], 'FLOAT_VECTOR'); fly(o, 'snow')
STEPS = [(-3.15, -42.55, 62), (-2.72, -42.38, 55), (-2.42, -41.92, 60), (-1.98, -41.72, 52), (-1.72, -41.22, 60), (-1.30, -41.02, 54), (-1.02, -40.55, 64), (-.62, -40.32, 58), (-.40, -39.86, 68), (-.04, -39.62, 70), (.06, -39.14, 82), (.34, -39.02, 84), (.20, -38.62, 88), (.47, -38.58, 93), (-.42, -39.42, 130), (-.62, -39.02, 118), (.72, -38.84, 40), (.95, -39.10, 200)]      # boots: from the door to the ledge
def roof_plane(c):
    """snow on the flat roof, with the way somebody walked from the door to the ledge"""
    def patch(name, xs, ys, fine):
        X, Y = np.meshgrid(xs, ys); x, y = X.ravel(), Y.ravel(); p = np.stack([x, y, 0 * x], 1); z = 131.33 + .05 * fbm(p, .8, 4, 'roof') + .010 * fbm(p, 6., 3, 'roof2') + .22 * smooth(y, -38.45, -37.93); z += .10 * np.exp(-((x + .75) ** 2 + (y + 39.2) ** 2) / .16) * 0
        for i, (a, b, deg) in enumerate(STEPS if fine else []):
            q = math.radians(deg); u = (x - a) * math.cos(q) + (y - b) * math.sin(q); w = -(x - a) * math.sin(q) + (y - b) * math.cos(q); w = w * (1 if i % 2 else -1) - .012 * np.sin(u * 9); sole = np.minimum(np.hypot((u - .055) / .098, w / .055), np.hypot((u + .095) / .056, w / .040)); sole = np.minimum(sole, np.hypot(u / .11, w / .038)); wob = sole + .10 * fbm(p + i, 18., 2, 'boot')
            z += -.078 * (1 - smooth(wob, .86, 1.12)) + .017 * np.exp(-((wob - 1.28) / .17) ** 2) + .0045 * (1 - smooth(wob, .75, .95)) * np.sign(np.sin(u * 210)) * (np.abs(w) > .008) - .022 * np.exp(-((u + .19) / .05) ** 2 - (w / .035) ** 2)
        n = len(xs); i = (np.arange(len(ys) - 1)[:, None] * n + np.arange(n - 1)[None]).ravel(); o = add(name, mesh(name, np.stack([x, y, z], 1), np.stack([i, i + 1, i + n + 1, i + n], 1), True), c, mat=M); attr(o.data, 'wet', 0 * z); return np.stack([x, y, z], 1)
    M = snowy('snow_roof'); v = patch('snow_roof', np.arange(-4.4, 2.6, .019), np.arange(-43.4, -37.88, .019), True)
    patch('snow_roof_l', np.linspace(-14, -4.4, 60), np.linspace(-58, -37.88, 120), False); patch('snow_roof_r', np.linspace(2.581, 14, 70), np.linspace(-58, -37.88, 120), False); patch('snow_roof_b', np.linspace(-4.4, 2.6, 50), np.linspace(-58, -43.38, 80), False); return v
def snow_cap(name, c, sx, sy, h, at, key, mat):
    """a soft pillow of snow that lies on something flat"""
    k = 40; u = np.linspace(-1, 1, k); U, W = np.meshgrid(u, u); q = np.maximum(np.abs(U), np.abs(W)); r_ = (np.abs(U) ** 5 + np.abs(W) ** 5) ** .2; g = np.where(r_ > 1, 1 / np.maximum(r_, 1e-6), 1); X, Y = U * g, W * g; e = np.clip(1 - (np.abs(X) ** 5 + np.abs(Y) ** 5), 0, 1); p = np.stack([X.ravel() * sx, Y.ravel() * sy, 0 * X.ravel()], 1)
    z = h * e.ravel() ** .42 * (1 + .30 * fbm(p + 7, 4., 3, key)) - .02 * (q.ravel() > .985); v = np.column_stack([p[:, 0] * (1.04 + .05 * fbm(p, 6., 2, key)), p[:, 1] * 1.04, z]); i = (np.arange(k - 1)[:, None] * k + np.arange(k - 1)[None]).ravel(); o = add(name, mesh(name, v, np.stack([i, i + 1, i + k + 1, i + k], 1), True), c, at, mat=mat); attr(o.data, 'wet', 0 * z); return o
def roofscape(c):
    """what stands on the roof behind the ledge"""
    r = rng('roof', 'scape'); snow = bpy.data.materials['snow_roof']; iron = Mat('r_iron'); ru = iron.ramp(iron.noise(16, 5), (.46, 0.0), (.60, 1.0)); iron = iron.done(iron.bsdf(Base_Color=iron.mixc(ru, (.045, .048, .052), (.17, .075, .035)), Metallic=iron.math('SUBTRACT', 1.0, ru), Roughness=iron.math('MULTIPLY_ADD', ru, .35, .42), Normal=iron.bump(iron.noise(140, 4), .0008, .6)))
    # brick chimney: every brick is its own piece
    m = Mat('r_brick'); t = m.attr('tone', True); z = m.n('SeparateXYZ', {0: m.n('NewGeometry')}, 2); col = m.ramp(t, (0, (.10, .040, .026)), (.35, (.20, .075, .042)), (.7, (.28, .115, .062)), (1, (.17, .10, .075))); soot = m.math('MULTIPLY', m.n('MapRange', {'Value': z, 'From Min': 132.3, 'From Max': 133.4}), .75); fro = m.ramp(m.noise(9, 5, m.n('NewGeometry')), (.55, 0.0), (.75, .55)); col = m.mixc(fro, m.mixc(soot, m.mixc(m.noise(60, 4), col, (.05, .03, .024)), (.022, .020, .019)), (.55, .58, .62))
    bm_ = m.done(m.bsdf(Base_Color=col, Roughness=.86, Normal=m.bump(m.noise(110, 5), .003, .8))); src = add('brick_src', mesh('brick_src', *box(.215, .102, .065)), c, mat=bm_); bevel(src, .005, 2); apply_mods(src); X0, Y0, LX, LY = 3.25, -42.1, 1.12, .78; ms, tone = [], []
    for k in range(27):
        zc = 131.22 + .0375 + k * .075; g = .045 * (k in (23, 24)) + .085 * (k in (25, 26)); lx, ly = LX + 2 * g, LY + 2 * g; off = .1125 * (k % 2)
        for side in range(4):
            L_ = lx if side < 2 else ly; n = int(L_ / .225); s0 = (L_ - n * .225) / 2
            for j in range(n + 1):
                a = -L_ / 2 + s0 + j * .225 - off * .5 + .056; a = min(max(a, -L_ / 2 + .1075), L_ / 2 - .1075); jx, jy, jr = r.normal(0, .0022, 3); w = Quaternion((0, 0, 1), jr); P_ = (a, (ly / 2 - .051) * (1 if side == 0 else -1), 0) if side < 2 else ((lx / 2 - .051) * (1 if side == 2 else -1), a, 0); w = w if side < 2 else w @ Quaternion((0, 0, 1), math.pi / 2); ms.append(Matrix.Translation(Vector((X0 + jx, Y0 + jy, zc + r.normal(0, .001))) + Vector(P_)) @ w.to_matrix().to_4x4()); tone.append(r.random())
    scatter('bricks', src, ms, c, dict(tone=tone)); mo = Mat('r_mortar'); mo = mo.done(mo.bsdf(Base_Color=mo.mixc(mo.noise(20, 5), (.13, .12, .11), (.30, .28, .26)), Roughness=.95, Normal=mo.bump(mo.noise(180, 4), .004, .9)))
    add('mortar', mesh('mortar', *box(LX - .022, LY - .022, 2.02)), c, (X0, Y0, 132.22), mat=mo); add('crown', mesh('crown', *box(LX + .20, LY + .20, .07)), c, (X0, Y0, 133.275), mat=mo); snow_cap('snow_chimney', c, LX / 2 + .10, LY / 2 + .10, .13, (X0, Y0, 133.305), 'cap1', snow)
    cl = Mat('r_clay'); cl = cl.done(cl.bsdf(Base_Color=cl.mixc(cl.noise(14, 5), (.24, .10, .05), (.07, .045, .035)), Roughness=.8, Normal=cl.bump(cl.noise(90, 4), .002, .6))); v, f = revolve(spline([(.13, 0), (.125, .10), (.105, .30), (.105, .40), (.125, .42), (.125, .46), (.095, .465), (.085, .30), (.085, 0)], 50), 48, 'Z')
    for x in (-.27, .27): add('pot', mesh('pot', v, f, True), c, (X0 + x, Y0 + r.normal(0, .02), 133.30), mat=cl)
    # vent pipe with a cowl
    zi = metal('r_zinc', (.42, .44, .46), .48, .03, 60); v, f = revolve([(.085, 0), (.085, .62), (.105, .625), (.105, .66), (.085, .665), (.085, .70), (.078, .70), (.078, 0)], 48, 'Z'); add('vent', mesh('vent', v, f), c, (-1.75, -40.3, 131.2), mat=zi); v, f = revolve([(.004, .93), (.18, .80), (.184, .79), (.178, .79), (.004, .915)], 48, 'Z'); add('cowl', mesh('cowl', v, f), c, (-1.75, -40.3, 131.2), mat=zi)
    for a in range(3): a = a * 2.094; add('strut', mesh('strut', *tube([(.088 * math.cos(a), .088 * math.sin(a), .60), (.13 * math.cos(a), .13 * math.sin(a), .84)], .005, 8)), c, (-1.75, -40.3, 131.2), mat=iron)
    v, f = revolve(spline([(.004, .165), (.07, .150), (.14, .095), (.185, .03), (.178, .0)], 26), 40, 'Z'); v = v * (1 + .12 * fbm(v, 9., 3, 'cap2')[:, None]); o = add('snow_cowl', mesh('snow_cowl', v, f, True), c, (-1.75, -40.3, 131.99), mat=snow); attr(o.data, 'wet', np.zeros(len(v)))
    # low iron railing with snow on it
    P = []; 
    for y in np.arange(-46.2, -38.0, 1.18): P += [tube([(2.75, y, 131.2), (2.75, y, 132.06)], .014, 10), box(.09, .09, .012, (2.75, y, 131.206))]; v, f = ball(2); P.append((v * .024 + np.array([2.75, y, 132.075]), f))
    for z, w in ((131.62, .009), (132.03, .014)): P.append(tube([(2.75, -46.3, z), (2.75, -42, z - .006), (2.75, -37.95, z)], w, 10))
    v, f = join(P); add('rail', mesh('rail', v, f), c, mat=iron); y = np.arange(-46.3, -37.97, .02); a = np.linspace(-1.9, 1.9, 9); h_ = .013 + .021 * np.clip(fbm(np.stack([y * 0, y, y * 0], 1), 3.2, 3, 'railsnow') + .75, .0, 1.5); v = np.stack([2.75 + np.sin(a)[None] * (.013 + .25 * h_[:, None]), np.repeat(y[:, None], 9, 1), 132.036 + np.cos(a)[None] * h_[:, None] * np.where(np.cos(a) > 0, 1.5, .3)[None]], -1).reshape(-1, 3); i = (np.arange(len(y) - 1)[:, None] * 9 + np.arange(8)[None]).ravel(); o = add('snow_rail', mesh('snow_rail', v, np.stack([i, i + 9, i + 10, i + 1], 1), True), c, mat=snow); attr(o.data, 'wet', np.zeros(len(v)))
    # wooden crate with two glasses, a folded blanket and a paper hat
    wd = Mat('r_wood'); g = wd.noise(14, 6, wd.n('Mapping', {0: wd.obj, 'Scale': (1., 9., 9.)})); wd = wd.done(wd.bsdf(Base_Color=wd.ramp(g, (.3, (.09, .055, .032)), (.5, (.20, .125, .07)), (.7, (.30, .20, .115))), Roughness=.75, Normal=wd.bump(g, .002, .7))); C = Vector((-.80, -39.35, 131.27)); Q = Quaternion((0, 0, 1), .32); B = []
    for k in range(4):
        for y in (-.19, .19): B.append(box(.56, .014, .078, (r.normal(0, .002), y, .045 + k * .088)))
        for x in (-.273, .273): B.append(box(.014, .366, .078, (x, r.normal(0, .002), .045 + k * .088)))
    for k in range(4): B.append(box(.575, .094, .014, (r.normal(0, .003), -.148 + k * .099, .358)))
    for x in (-.255, .255):
        for y in (-.172, .172): B.append(box(.03, .02, .34, (x, y, .175)))
    v, f = join(B); o = add('crate', mesh('crate', v, f), c, C, Q, mat=wd); bevel(o, .002, 2)
    wo = Mat('r_wool'); U = wo.n('SeparateXYZ', {0: wo.obj}, 0); Y = wo.n('SeparateXYZ', {0: wo.obj}, 1); st = lambda v_, k_, w_: wo.math('LESS_THAN', wo.math('FRACT', wo.math('MULTIPLY', v_, k_)), w_); col = wo.mixc(wo.math('MULTIPLY', st(U, 14., .42), .7), (.20, .030, .028), (.035, .028, .030)); col = wo.mixc(wo.math('MULTIPLY', st(Y, 14., .42), .55), col, (.030, .025, .028)); col = wo.mixc(wo.math('MULTIPLY', wo.math('MAXIMUM', st(U, 14., .06), st(Y, 14., .06)), .8), col, (.50, .43, .33)); wv = wo.math('ADD', wo.n('TexWave', {'Vector': wo.obj, 'Scale': 130., 'Distortion': 1.5}, 1), wo.noise(420, 3)); wo = wo.done(wo.bsdf(Base_Color=col, Roughness=.95, Sheen_Weight=.6, Normal=wo.bump(wv, .0014, .9)))
    for k in range(4):
        n1, n2 = 60, 26; a = np.arange(n2) * 2 * np.pi / n2; x = np.linspace(-.155, .155, n1); sy, sz = .115, .0125; p = np.stack([np.repeat(x[:, None], n2, 1), np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .35 * sy + 0 * x[:, None], np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8 * sz + 0 * x[:, None]], -1).reshape(-1, 3); e = 1 - .5 * smooth(np.abs(p[:, 0]), .147, .155); p[:, 2] = p[:, 2] * e + .004 * fbm(p + k, 14., 3, 'fold1') + .013 + k * .0245; p[:, 1] += .004 * fbm(p + 3 * k, 9., 2, 'fold2')
        i = np.arange(n1 - 1)[:, None]; j = np.arange(n2)[None]; f = [tuple(q) for q in np.stack([i * n2 + j, (i + 1) * n2 + j, (i + 1) * n2 + (j + 1) % n2, i * n2 + (j + 1) % n2], -1).reshape(-1, 4)] + [tuple(range(n2)), tuple(range((n1 - 1) * n2, n1 * n2))[::-1]]; add('blanket', mesh('blanket', p, f, True), c, C + Q @ Vector((.095 + r.normal(0, .003), .01, .366)), Q @ Quaternion((0, 0, 1), r.normal(0, .02)), mat=wo)
    gl = Mat('r_glass'); gl = gl.done(gl.n('BsdfGlass', {'Color': (.98, .99, .985), 'Roughness': 0., 'IOR': 1.5})); v, f = revolve(spline([(0, .004), (.030, .003), (.0325, .0015), (.032, .0002), (.02, 0)], 20)[::-1], 64, 'Z'); pr = spline([(0, 0), (.031, .0008), (.032, .002), (.012, .005), (.0042, .013), (.0036, .05), (.0040, .088), (.012, .098), (.034, .112), (.0445, .130), (.0462, .147), (.0455, .1472), (.0436, .130), (.033, .1135), (.010, .101), (0, .0995)], 90); v, f = revolve(pr, 72, 'Z')
    for x, y in ((-.185, .045), (-.115, -.075)): add('coupe', mesh('coupe', v, f, True), c, C + Q @ Vector((x, y, .3655)), mat=gl)
    pa = Mat('r_paper'); A = pa.attr('turn'); H_ = pa.n('SeparateXYZ', {0: pa.obj}, 2); sp_ = pa.math('FRACT', pa.math('ADD', pa.math('MULTIPLY', A, 3.0), pa.math('MULTIPLY', H_, 9.))); col = pa.mixc(pa.math('LESS_THAN', sp_, .5), (.55, .40, .14), (.62, .58, .50)); pa = pa.done(pa.mix(.25, pa.bsdf(Base_Color=col, Roughness=.55, Normal=pa.bump(pa.noise(60, 4), .0012, .7)), pa.n('BsdfTranslucent', {'Color': col})))
    a = np.linspace(0, 2 * np.pi * 1.04, 80); k = np.linspace(0, 1, 30); A_, K_ = np.meshgrid(a, k); R = .062 * (1 - K_) + .0015 + .0012 * (A_ > 2 * np.pi); v = np.stack([R * np.cos(A_), R * np.sin(A_) * (1 + .10 * np.sin(A_ * 2)), .165 * K_ + .003 * np.sin(A_ * 3) * (1 - K_)], -1).reshape(-1, 3); i = (np.arange(29)[:, None] * 80 + np.arange(79)[None]).ravel(); o = add('hat', mesh('hat', v, np.stack([i, i + 1, i + 81, i + 80], 1), True), c, C + Vector((.52, .22, .055)), Euler((1.32, .25, .9)), mat=pa); attr(o.data, 'turn', A_.ravel() / (2 * np.pi)); b, fb = ball(3); pom = add('pompom', mesh('pompom', np.array([[0, 0, .172]]) + b * (.013 * (1 + .5 * fbm(b, 9., 2, 'pom')))[:, None], fb), c, C + Vector((.52, .22, .055)), Euler((1.32, .25, .9)), mat=wo)
    snow_cap('snow_crate', c, .10, .17, .022, C + Q @ Vector((-.16, .0, .364)), 'cap3', snow) if 0 else None
    # the hut with the door: warm light falls out of it
    pl = Mat('r_plaster'); pl = pl.done(pl.bsdf(Base_Color=pl.mixc(pl.noise(3, 6), (.16, .14, .125), (.30, .275, .25)), Roughness=.9, Normal=pl.bump(pl.noise(40, 5), .006, .7))); parts = [box(.18, 2.3, 2.45, (-1.12, 0, 1.22)), box(.18, 2.3, 2.45, (1.12, 0, 1.22)), box(2.42, .16, 2.45, (0, -1.1, 1.22)), box(.66, .16, 2.45, (-.79, 1.1, 1.22)), box(.66, .16, 2.45, (.79, 1.1, 1.22)), box(.95, .16, .40, (0, 1.1, 2.25)), box(2.7, 2.6, .12, (0, 0, 2.50))]; v, f = join(parts); HQ = Quaternion((0, 0, 1), -.55); HP = Vector((-4.35, -44.15, 131.2)); o = add('hut', mesh('hut', v, f), c, HP, HQ, mat=pl); bevel(o, .012, 2)
    add('hut_in', mesh('hut_in', *box(2.0, .02, 2.3, (0, -.6, 1.2))), c, HP, HQ, mat=glow('r_hut_in', (1., .60, .28), .9)); snow_cap('snow_hut', c, 1.36, 1.31, .20, HP + Vector((0, 0, 2.55)), 'cap4', snow).rotation_quaternion = HQ; ld = metal('r_door', (.10, .14, .12), .5, .02, 40); add('hut_door', mesh('hut_door', *box(.94, .045, 2.02, (.47, 0, 1.02))), c, HP + HQ @ Vector((-.47, 1.19, 0)), HQ @ Quaternion((0, 0, 1), 1.75), mat=ld)

# ------------------------------------------------------------------ the spray
def spray(c, seg):
    d = np.load(f'{ROOT}/assets/{SPRAY_FILE}.npz'); sys.path.insert(0, f'{ROOT}/roof'); import sculpt as sc_; o = add('spray', mesh('spray', d['v'], d['q'], True), c, NECK, mat=foamy('spray', True))
    dist = np.linalg.norm(d['v'], axis=1); attr(o.data, 'age', d['age']); attr(o.data, 'den', .55 * fbm(d['v'], 14., 3, 'white')); attr(o.data, 'rest', d['v'], 'FLOAT_VECTOR'); fly(o, 'spray')
    r = rng('roof', 'drops'); src = []
    for i, (sub, am, sq) in enumerate([(3, .05, (1, 1, 1)), (3, .16, (1, 1, 1.15)), (3, .22, (1, .85, 1.1)), (2, .10, (1, 1, 1))]): v, f = wobbly(('drop', i), sub, am, .9, sq); src.append((v, f))
    v, f = ball(3); tail = v.copy(); k = np.clip(v[:, 2], 0, 1); tail[:, :2] *= (1 - .80 * k ** .8)[:, None]; tail[:, 2] += 1.3 * k ** 1.5; src.append((tail, f)); neck = v.copy(); q = v[:, 2]; neck[:, :2] *= (.45 + .75 * np.abs(q) ** 1.2 * np.sqrt(np.maximum(1.05 - q * q, 0)) * 1.7)[:, None]; neck[:, 2] *= 1.9; src.append((neck, f))
    clear = liquid('drops', (1., .985, .95)); S = [add(f'drop_src{i}', mesh(f'drop_src{i}', v, f, True), c, mat=clear) for i, (v, f) in enumerate(src)]
    def cloud(name, n, wide, med, sig, lo, hi, srcs, extra, far=1.0, need_far=0.0):
        rho = np.sqrt(r.random(n)); th = r.random(n) * 2 * np.pi; a = .06 + .94 * r.random(n) ** .75; F = sc_.flow(rho * np.cos(th), rho * np.sin(th), a, wide); H = sc_.h(a)
        F = F * (1 + far * np.abs(r.normal(0, .30, n)) ** 1.5)[:, None] + r.normal(0, 1, (n, 3)) * (extra * H)[:, None]; W_ = F + np.array(NECK); size = np.clip(med * np.exp(r.normal(0, sig, n)), lo, hi)
        ok = (path_distance(W_) > .050 + size) & (np.linalg.norm(W_ - np.array(PATH[0]), axis=1) > .26) & (W_[:, 2] > SNOW_Z + .01) & (np.linalg.norm(F, axis=1) > need_far) & (np.linalg.norm(W_ - np.array(CORK1), axis=1) > .028); F, a, size = F[ok], a[ok], size[ok]; dr = F / np.linalg.norm(F, axis=1)[:, None] + r.normal(0, .25, F.shape); kind = r.integers(0, len(srcs), len(F)); st = np.where(size > .0015, 1 + .25 * np.abs(r.normal(size=len(F))), 1 + .5 * np.abs(r.normal(size=len(F))))
        if name == 'mist' and POINTS: specks(name, F, size * st ** .33, a, mist, c); return
        M = frames(F, dr, size, name, st)
        for i, s in enumerate(srcs): j = kind == i; q = scatter(f'{name}{i}', s, M[j], c); q.location = NECK; attr(q.data, 'age', a[j]); fly(q, 'spray', vt=dict(mist=.8, drops=2.4).get(name, 4.5))
    big = True; cloud('drops', 15000 if big else 4000, 1.12, .00034, .55, .00014, .0030, S[:4], .016, need_far=.05); cloud('edge', 4600 if big else 1200, 1.9, .00062, .78, .00018, .0052, S, .035, 1.6, .10)
    m = Mat('mist'); mist = m.done(m.mix(.22, m.mix(.75, m.n('BsdfDiffuse', {'Color': (.93, .92, .88)}), m.n('BsdfTranslucent', {'Color': (1., .95, .84)})), m.n('BsdfGlossy', {'Color': (1., 1., 1.), 'Roughness': .15}))); v, f = ball(1); ms = add('mist_src', mesh('mist_src', v, f, True), c, mat=mist)
    cloud('mist', 80000 if big else 12000, 1.18, .00013, .35, .00007, .00030, [ms], .024, need_far=.03); trains(c, S, clear, sc_)
    # foam bubbles on the jet
    v = d['v'].astype(float); dist = np.linalg.norm(v, axis=1); wt = np.exp(-(dist / .085) ** 2); k = r.choice(len(v), 4200 if big else 900, p=wt / wt.sum()); rad = np.minimum(.00034 * r.random(len(k)) ** -.34, .0016); vv, ff = ball(2); ok = path_distance(v[k] + np.array(NECK)) > .06; k, rad = k[ok], rad[ok]; fm = foamy('jet_bubbles'); mm = r.random(len(k)) < .90
    for nm, sel, mt, z in (('jetb', mm, fm, 1.0), ('jetskin', ~mm, bubble('jet_skin'), 1.2)):
        bs = mesh(nm + '_src', vv, ff, True); attr(bs, 'den', np.full(len(vv), .95)); q = scatter(nm, add(nm + '_src', bs, c, mat=mt), frames(v[k][sel], r.normal(size=(sel.sum(), 3)), rad[sel] * z, nm), c); q.location = NECK; attr(q.data, 'age', d['age'][k][sel]); fly(q, 'spray')
    haze_of_drops(c, sc_)
    if big: heroes(c, clear); company(c, S)
def trains(c, S, clear, sc_):
    """strings of liquid that are just breaking into rows of drops, with thin threads between some of them"""
    r = rng('roof', 'trains'); P, A, R, D, T = [], [], [], [], []
    for i in range(210):
        rho = r.uniform(.15, 1.0); th = r.uniform(0, 6.283); a0 = r.uniform(.30, .97); da = r.uniform(.05, .20); m = 60; k = np.linspace(0, 1, m); du, dv = r.normal(0, .10, 2); u = rho * math.cos(th) + du * k; w = rho * math.sin(th) + dv * k; a = a0 + da * (k - .5); p = sc_.flow(u, w, a, 1.45); ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        if ln[-1] > .16 or ln[-1] < .012 or path_distance(p + np.array(NECK)).min() < .065: continue
        base = r.uniform(.00035, .0012); x = 0.0; dr = np.gradient(p, axis=0)
        while x < ln[-1]:
            q = base * math.exp(r.normal(0, .35)) * (1 if r.random() < .75 else .45); j = np.interp(x, ln, np.arange(m)); jj = int(j); P.append([np.interp(x, ln, p[:, z]) for z in range(3)]); A.append(np.interp(x, ln, a)); R.append(q); D.append(dr[jj]); x += q * r.uniform(2.6, 5.5)
        if r.random() < .55: e = int(m * r.uniform(.4, 1)); T.append((p[:e], np.maximum(base * .26 * (1 + .8 * np.sin(np.arange(e) * r.uniform(.5, .9) + r.uniform(0, 6))), base * .06), a[:e]))
    P, A, R, D = np.array(P), np.array(A), np.array(R), np.array(D); st = 1 + np.abs(r.normal(0, .35, len(P))); q = scatter('trains', S[0], frames(P, D, R, 'trains', st), c); q.location = NECK; attr(q.data, 'age', A); fly(q, 'spray')
    parts = [tube(p, w, 8) for p, w, _ in T]; v, f = join(parts); o = add('threads', mesh('threads', v, f, True), c, NECK, mat=clear); attr(o.data, 'age', np.concatenate([np.repeat(a, 8) for _, _, a in T])); fly(o, 'spray')
def haze_of_drops(c, sc_):
    """the finest mist: soft bodies that glow in the light behind them. Exact, so no noise; they cast nothing"""
    m = Mat('mist_glow'); m.m['nohaze'] = 1; m.m.cycles.emission_sampling = 'NONE'; lw = m.nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; core = m.math('POWER', m.math('SUBTRACT', 1.0, lw.outputs['Facing']), 2.4); m.obj = m.attr('rest', out='Vector'); wisp = m.ramp(m.noise(17, 4, rough=.6), (.36, .04), (.70, 1.0))
    e = m.n('Emission', {'Color': m.mixc(m.attr('warm'), (.62, .68, .80), (1., .76, .47)), 'Strength': m.math('MULTIPLY', m.math('MULTIPLY', core, wisp), m.math('MULTIPLY', m.attr('thick'), .034))}); m.done(m.n('AddShader', {0: e, 1: m.n('BsdfTransparent')}))
    r = rng('roof', 'mistbodies'); V, F, A, W_, K, n = [], [], [], [], [], 0; b, fb = ball(4)
    for i in range(16):
        rho = math.sqrt(r.random()) * .75; th = r.uniform(0, 6.283); a = .16 + .80 * (i + .5) / 16; p = sc_.flow(np.array([rho * math.cos(th)]), np.array([rho * math.sin(th)]), np.array([a]), 1.0)[0] * .92; s = .030 + .115 * a * r.uniform(.8, 1.15); d = Vector(p).normalized(); R = np.array(d.to_track_quat('Z', 'Y').to_matrix()); v = (b * (1 + .16 * fbm(b + i * 3., 1.3, 2)[:, None]) * np.array([s, s, s * 1.35])) @ R.T + p
        if path_distance(v + np.array(NECK)).min() < .03: s_ = .55; v = (v - p) * s_ + p
        if path_distance(v + np.array(NECK)).min() < .015: continue
        V.append(v); F.append(fb + n); n += len(v); A.append(np.full(len(v), a)); W_.append(np.full(len(v), clamp(.25 + 1.9 * (p[0] - .0) / .25 + r.normal(0, .15)))); K.append(np.full(len(v), (1.25 - .65 * a)))
    V = np.concatenate(V); o = add('mist_glow', mesh('mist_glow', V, np.concatenate(F), True), c, NECK, mat=m.m); attr(o.data, 'age', np.concatenate(A)); attr(o.data, 'warm', np.concatenate(W_)); attr(o.data, 'thick', np.concatenate(K)); attr(o.data, 'rest', V, 'FLOAT_VECTOR'); fly(o, 'spray', vt=.8); ghost(o)
def heroes(c, clear):
    """the drops the camera flies between: real lenses, 4 to 14 mm; the city stands upside down in them. Some have a bubble inside"""
    # their places are kept in roof/heroes.json, so that they stay where they are when the camera changes a little; delete the file to place them anew
    import json; N_ = np.array(NECK); fn = f'{ROOT}/roof/{HEROES}'
    if os.path.exists(fn):
        done = [(np.array(p), s, k) for p, s, k in json.load(open(fn))]; far = [(p, s, k) for p, s, k in done if path_distance(p[None])[0] > .040 + s]
        if len(far) < len(done): print('  big drops too close to the new camera way, left out:', len(done) - len(far))
        done = far
    else: done = place_heroes(); json.dump([([round(float(x), 5) for x in p], s, k) for p, s, k in done], open(fn, 'w'))
    print('  heroes', len(done), 'nearest pass at', round(min(path_distance(p[None])[0] - s for p, s, _ in done) * 100, 1), 'cm')
    for i, (p, s, free) in enumerate(done):
        rr = rng('roof', 'hero', i); F = p - N_; dr = F / np.linalg.norm(F); v, f = ball(5); q = v + rr.uniform(0, 30, 3); am = .034 if free == 2 else .045 if free and i % 3 == 0 else .016; v = v * (1 + am * vnoise(q * .8, 'n')[:, None] + am * .25 * vnoise(q * 1.9, 'n')[:, None]); st = 1 + abs(rr.normal(0, .12 if free else .03)); v = v * np.array([1 / math.sqrt(st), 1 / math.sqrt(st), st]); kind = i % 9 if free == 1 else 0
        if kind == 5: k = np.clip(v[:, 2], 0, 2); v[:, :2] *= (1 - .55 * np.clip(k, 0, 1) ** .9)[:, None]; v[:, 2] += .9 * k ** 1.6
        if kind == 2: b, fb = ball(3); b = b * rr.uniform(.14, .28) + rr.uniform(-.40, .40, 3); f = np.concatenate([f, fb[:, ::-1] + len(v)]); v = np.concatenate([v, b])
        R = np.array(Vector(dr).to_track_quat('Z', 'Y').to_matrix()); w = (v * s) @ R.T + F; o = add(f'hero{i}', mesh(f'hero{i}', w, f, True), c, NECK, mat=clear); attr(o.data, 'age', np.full(len(w), .55 + .4 * rr.random())); fly(o, 'spray')
def place_heroes():
    r = rng('roof', 'heroes', 5); done = []
    c2 = np.array(film_cam.state(2.0)[0])
    def fits(p, s, gap): return np.linalg.norm(p - c2) > .30 and path_distance(p[None])[0] > gap + s and all(np.linalg.norm(p - x) > .016 + s + y for x, y, _ in done) and np.linalg.norm(p - np.array(CORK1)) > .05 + s and np.linalg.norm(p - np.array(PATH[0])) > .26 and p[2] > SNOW_Z + .05
    # hand-placed for the picture at 2.0 s: big round ones between the clock and the spray (metres from the camera, right, up in the frame -1..1, radius)
    cp, cq, cf = film_cam.state(2.0); tx = math.tan(math.radians(cf) / 2)
    for d, x, y, s in ((.36, -.12, .52, .0068), (.40, .12, -.22, .0062), (.47, -.60, .12, .0066), (.44, -.40, -.42, .0058), (.52, .30, .74, .0062), (.43, .80, -.30, .0065), (.58, -.80, .72, .0060)):
        p = np.array(cp + cq @ Vector((x * tx * d, y * tx * d * 9 / 16, -d)))
        if fits(p, s, .045): done.append((p, s, 0))
        else: print('  hero moved out of the way', d, x, y)
    # the big ones that come toward the lens during the flight and pass it: when (s), on which side (degrees), how far from the lens (m), radius
    for t, deg, rad, s in ((2.72, 150, .118, .0088), (2.90, 20, .105, .0098), (3.02, 235, .100, .0084), (3.14, 95, .112, .0112), (3.26, 330, .098, .0090), (3.36, 170, .104, .0105), (3.46, 45, .100, .0086), (3.56, 265, .110, .0098), (3.66, 120, .100, .0092), (3.78, 350, .125, .0110), (51.50, 140, .120, .0100), (51.62, 30, .115, .0090), (51.74, 200, .125, .0095)):
        p0, q0, h0 = film_cam.state(t); a = math.radians(deg); p = np.array(p0 + q0 @ Vector((math.cos(a) * rad, math.sin(a) * rad, 0)))
        if fits(p, s, .048): done.append((p, s, 2))
        else: print('  big drop does not fit', t)
    n0 = len(done); tries = 0
    while len(done) < n0 + 45 and tries < 60000:
        tries += 1; t = r.uniform(2.40, 3.80) if len(done) < n0 + 33 else r.uniform(51.5, 56.0); p0, q0, h0 = film_cam.state(t); near_ = len(done) % 2 == 0; rad = r.uniform(.052, .085) if near_ else r.uniform(.085, .22); a = r.uniform(0, 6.283); p = np.array(p0 + q0 @ Vector((math.cos(a) * rad, math.sin(a) * rad * .8, r.uniform(-.03, .03)))); s = float(np.clip(.0034 * math.exp(r.normal(0, .40)), .0020, .0068))
        if fits(p, s, .043): done.append((p, s, 1))
    return done

HEROES = 'heroes.json'
def over_clock(P, size):
    """drops that would lie over the clock face while it is to be read: 0 to 2 s and 52.2 s to midnight"""
    C = np.array((-34, 62, 170.3)); hit = np.zeros(len(P), bool)
    for t in np.concatenate([np.arange(0, 2.01, 1 / 15), np.arange(52.2, 56.001, 1 / 30)]):
        p, q, h = film_cam.state(float(t)); p = np.array(p); u = C - p; L = np.linalg.norm(u); u /= L; v = P - p; z = v @ u; n = np.linalg.norm(v - z[:, None] * u, axis=1); hit |= (z > 0) & (n < z * 4.9 / L + size)
    return hit
def company(c, S):
    """smaller drops around the way of the camera over the ledge, so that the flight stays full of them after the spray is behind it"""
    r = rng('roof', 'company'); n = 900; t = r.uniform(2.55, 3.85, n); rad = .07 + .42 * r.random(n) ** 1.3; a = r.uniform(0, 6.283, n); W_, big_ = [], np.array([list(o.data.vertices[0].co + o.location) for o in c.objects if o.name.startswith('hero')])
    for i in range(n): p0, q0, _ = film_cam.state(t[i]); W_.append(p0 + q0 @ Vector((math.cos(a[i]) * rad[i], math.sin(a[i]) * rad[i], r.uniform(-.04, .04))))
    W_ = np.array(W_); size = np.clip(.0015 * np.exp(r.normal(0, .45, n)), .0006, .0040); c1 = np.array(film_cam.state(1.55)[0]); u = np.array(Vector((-34, 62, 168))) - c1; u /= np.linalg.norm(u); v = W_ - c1; L = np.linalg.norm(v, axis=1)
    ok = (path_distance(W_) > .052 + size) & (L > .34) & ((v @ u) / L < math.cos(math.radians(4.2))) & (W_[:, 2] > SNOW_Z + .06) & (np.linalg.norm(W_ - np.array(CORK1), axis=1) > .06) & (np.linalg.norm(W_[:, None] - big_[None], axis=2).min(1) > .022)      # the clock stays free in the frozen picture
    for w in np.arange(0, .9, .01): g = off(w); ok &= np.linalg.norm((W_ - np.array(NECK)) * (1 + BURST * g / (1 + DRAG * g)) - [0, 0, drop(g, 4.5)] + np.array(NECK) - np.array(film_cam.state(tl.MIDNIGHT + w)[0]), axis=1) > .08      # nor after midnight
    P = (W_ - np.array(NECK))[ok][:230]; size = size[ok][:230]; kind = r.integers(0, 4, len(P)); M = frames(P, r.normal(size=P.shape), size, 'company', 1 + .12 * np.abs(r.normal(size=len(P)))); print('  company', len(P), 'of', int(ok.sum())); free = ~over_clock(P + np.array(NECK), size); print('  company in front of the clock, left out:', int((~free).sum()))
    for i in range(4): j = (kind == i) & free; q = scatter(f'company{i}', S[i], M[j], c); q.location = NECK; attr(q.data, 'age', r.uniform(.55, .95, j.sum())); fly(q, 'spray', vt=4.5)
# ------------------------------------------------------------------ light
def lights(c):
    """only for the roof: every lamp is linked to this part, the city keeps its own"""
    rim = (RIM - NECK).normalized(); out = []
    out.append(lamp('r_rim', c, NECK + rim * 34, 'POINT', None, 30000, 2.9, (1, .72, .38)))
    out.append(lamp('r_street', c, (-1.5, -31.5, 125.5), 'AREA', (.3, -37.4, 132.3), 1100, 7, (1, .58, .26)))
    out.append(lamp('r_sky', c, (2, -40, 141), 'AREA', (.3, -37.6, 132.2), 800, 9, (.46, .64, 1.0)))
    out.append(lamp('r_door', c, (-3.4, -42.6, 133.5), 'AREA', (.35, -37.6, 132.4), 250, 1.0, (1, .76, .50)))
    wet = bpy.data.collections.get('roof_not_snow') or bpy.data.collections.new('roof_not_snow')
    for o in c.objects:
        if o.type == 'MESH' and not o.name.startswith(('snow_', 'crumb', 'lump', 'spark', 'ledge', 'brick', 'mortar', 'crown', 'hut')) and o.name not in wet.objects: wet.objects.link(o)
    for o in out[1:3]: o.visible_glossy = o.visible_transmission = False      # wide lamps would lie on the drops like white paint
    out.append(lamp('r_glint', c, (2.6, -39.3, 134.9), 'POINT', None, 55, .10, (.80, .90, 1.0))); out.append(lamp('r_glint2', c, (-1.7, -36.2, 134.6), 'POINT', None, 30, .08, (1., .84, .62)))
    for o in out: o.light_linking.receiver_collection = wet if o.name.startswith('r_sky') else c; o.visible_camera = False
    out.append(lamp('r_snow', c, (3.5, -34, 137), 'AREA', (.3, -37.6, 132.2), 165, 5, (.42, .60, 1.0))); out[-1].light_linking.receiver_collection = c; out[-1].visible_camera = out[-1].visible_glossy = out[-1].visible_transmission = False
    return out

# ------------------------------------------------------------------ the two calls
_o = {}; TIMES = 0; SCAPE = True; POINTS = True; SPRAY_FILE = 'roof_spray'
def build(seg='roof', **k):
    import time; T = [time.time()]
    def tick(name):
        T.append(time.time())
        if TIMES: print(f'  {name} {T[-1] - T[-2]:.1f} s', flush=True)
    _o.clear(); _w.clear(); _ws.clear(); c = coll('roof'); keep_ = old_way(); keep_.__enter__(); bottle(c, True); cage(c); tick('bottle'); _o['cork'] = cork(c); tick('cork'); v = ledge_snow(c, seg); tick('ledge')
    crumbs(c, v); tick('crumbs')
    falling(c, seg); tick('falling'); SCAPE and (roof_plane(c), roofscape(c)); tick('roof'); spray(c, seg); tick('spray'); lights(c); keep_.__exit__(); tl.OPENING and seg == 'roof' and opening(c); return c
CHASE = [(0, (.90, 1.75, math.log(.55))), (.22, (.85, 1.70, math.log(.62))), (.50, (.52, .98, math.log(.80))), (.85, (.30, .52, math.log(1.05))), (1.3, (.17, .36, math.log(1.9))), (2.0, (.10, .30, math.log(4.6))), (3.0, (.05, .30, math.log(14.))), (4.2, (.02, .32, math.log(38.)))]
def cork_place(w):
    """where the cork is at world time w. After midnight it first flies on the way it was going, past the right shoulder of the camera; the camera looks up after it and finds it ahead (CHASE: seconds, place in the frame, log of the distance)"""
    d = CORK1 - NECK
    if w <= 1: k = .80 + .32 * w - .12 * w * w; p = NECK + d * k + Vector((.02 * (1 - w), 0, .05 * (1 - w)))
    else:
        u = w - 1; g = off(u); own = CORK1 + Vector((1.5 * g, -4.4 * g, 5.2 * g)); r = film_cam.raw(tl.MIDNIGHT + u); x, y, l = tl.track(u, CHASE); k = math.tan(math.radians(r[5]) / 2); D = math.exp(l); v = Vector((x * k, y * k * 9 / 16, -1)) * D
        q = Quaternion((0, 0, 1), math.radians(r[3] - 90)) @ Quaternion((1, 0, 0), math.radians(90 + r[4])) @ Quaternion((0, 0, 1), math.radians(r[6])); e = min(max((u - .06) / .34, 0), 1); e = e * e * e * (e * (6 * e - 15) + 10); p = own.lerp(Vector(r[:3]) + q @ v, e)
    ax = Vector((.74, -.16, .66)).normalized().to_track_quat('Z', 'Y'); spin = Quaternion(Vector((.55, .80, -.2)).normalized(), -.75 * (w - 1) if w <= 1 else 9.0 * off(w - 1)); return p, spin @ ax @ Quaternion((0, 0, 1), 2.2)
# ------------------------------------------------------------------ the opening: a cork that works its way out, and the pop as one movement that begins at the mouth of the bottle
def open_eye(t):
    """where the camera really is in the first seconds (during build() it is switched to the old way)"""
    k = film_cam.CLOSER; film_cam.CLOSER = tl.OPENING; p = np.array(film_cam.state(float(t))[0]); film_cam.CLOSER = k; return p
def spray_time(w):
    """the clock of the spray. From world time .8 on it is the world's own; before that all of the spray comes out of the bottle after the pop, fast at first, slower and slower"""
    return w - 1.235 * (1 - clamp(w / .8)) ** 4
def first_froth():
    r = rng('roof', 'first_froth'); nu, nv = 420, 72; U, S = np.meshgrid(np.arange(nu) * 2 * np.pi / nu, np.linspace(0, 1, nv), indexing='ij'); wav = lambda a, k: sum(a / (i + 1) * np.sin((i + 2) * U + k + 2.1 * i) for i in range(5))
    h = .0040 * (1 + .34 * wav(1., .4)); run = sum(l * np.exp(-((np.angle(np.exp(1j * (U - a))) / w) ** 2)) for a, w, l in ((-1.95, .34, .0085), (-.75, .22, .0048), (1.4, .4, .0060)))      # tongues
    K = np.array([0, .16, .36, .56, .80, 1.0]); R = np.stack([0 * h + .0080, .0098 + 0 * h, .0126 + .10 * h, .0150 + .46 * h, .0152 + .40 * h, .0143 + 0 * h]); Z = np.stack([.95 * h, 1.28 * h, 1.22 * h, .40 * h - .10 * run, -.0022 - .62 * run, -.0032 - run])
    def through(P): i = np.clip(np.searchsorted(K, S, 'right') - 1, 0, 4); f = (S - K[i]) / (K[i + 1] - K[i]); g = lambda k: np.take_along_axis(P, np.clip(k, 0, 5)[None], 0)[0]; a, b, c_, d = g(i - 1), g(i), g(i + 1), g(i + 2); return b + .5 * f * (c_ - a + f * (2 * a - 5 * b + 4 * c_ - d + f * (3 * (b - c_) + d - a)))
    R, Z = through(R), through(Z); V = np.stack([R * np.cos(U), R * np.sin(U), Z], -1); N = np.cross(np.roll(V, -1, 0) - np.roll(V, 1, 0), np.gradient(V, axis=1)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-12; N *= np.sign((N * (V - np.stack([.0118 * np.cos(U), .0118 * np.sin(U), 0 * Z - .001], -1))).sum(2).mean() + 1e-12)
    from mathutils.kdtree import KDTree
    P = V.reshape(-1, 3); out = np.zeros(len(P))
    for m, rad, amp in ((190, .0024, .00095), (900, .0011, .00036), (3800, .00055, .00014)):      # froth: big bubbles, small ones on top
        t = KDTree(m); [t.insert(P[int(k)], n) for n, k in enumerate(r.integers(0, len(P), m))]; t.balance(); q = np.array([t.find(x)[2] for x in P]); out += amp * np.sqrt(np.maximum(0, 1 - (q / rad) ** 2))
    P = P + N.reshape(-1, 3) * (out * np.minimum(1, 6 * np.minimum(S, 1 - S)).ravel())[:, None]; a, b = np.meshgrid(np.arange(nu), np.arange(nv - 1), indexing='ij'); f = lambda x, y: (x % nu) * nv + y
    me = mesh('lip_seep', P, np.stack([f(a, b), f(a + 1, b), f(a + 1, b + 1), f(a, b + 1)], -1).reshape(-1, 4), True); attr(me, 'den', (.98 - .35 * np.clip((-Z.ravel() - .006) / .006, 0, 1)).astype(np.float32)); return me
def opening(c):
    lip = add('lip', None, c, NECK); dyn(lip); _o['lip'] = lip; S = []
    for o in list(c.objects):      # all that comes out of the bottle hangs on one point at its mouth
        if o is not lip and o.parent is None and (Vector(o.location) - NECK).length < 1e-5: o.parent = lip; o.location = (0, 0, 0); S.append(o)
    foam = add('lip_foam', None, c, NECK); dyn(foam); _o['lip_foam'] = foam
    for n in ('foam_run', 'skins'):
        o = bpy.data.objects.get(n)
        if o: o.location = Vector(o.location) - NECK; o.parent = foam; S.append(o)
    for o in S: dynval(o, 'hide_render')
    _o['burst'] = S
    # the first froth, squeezed out round the cork: a lumpy white ring on the lip that starts to run over at three places
    seep = add('lip_seep', first_froth(), c, NECK, mat=foamy('foam_first')); dyn(seep); dynval(seep, 'hide_render'); _o['seep'] = seep
    # the cork as it is in the neck: squeezed to the width of the glass. It swells within a quarter of a second
    o = _o['cork']; o.shape_key_add(name='Basis'); kb = o.shape_key_add(name='in'); n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); r = np.linalg.norm(v[:, :2], axis=1); k = 1 - smooth(v[:, 2], .0022, .0062); lim = np.minimum(r, .0087 + .15 * np.maximum(0, r - .0087)); v[:, :2] *= (1 + k * (lim / np.maximum(r, 1e-6) - 1))[:, None]; kb.data.foreach_set('co', v.ravel()); _o['squeeze'] = kb; dynval(o.data.shape_keys, 'key_blocks["in"].value')
    dew = bpy.data.objects.get('corkdew')
    if dew: dynval(dew, 'hide_render'); _o['dew'] = dew
    L = bpy.data.objects.get('r_rim')
    if L: _o['rim'] = (L.data, L.data.energy); dynval(L.data, 'energy')
def cork_open(t):
    """the cork from the first picture on: it gives a little five times, turns a little each time, leans more and more, and flies up in an arc to the place where it has always hung"""
    h = creep(min(t, tl.POP_T)); n = sum(ease(t, a - .055, a + .075) for a, _ in tl.CREEP); lean = Quaternion(Vector((.94, .33, 0)).normalized(), math.radians(.5 + .55 * n)); q0 = lean @ Quaternion((0, 0, 1), 2.2 - .55 + .11 * n); p0 = NECK + lean @ Vector((0, 0, h - .0022 * 1.06))
    w = t - tl.POP_T
    if w <= 0: return p0, q0
    w = tl.world(t); s = 1 - (1 - clamp(w / .8)) ** 6; p1, q1 = cork_place(w); up = 1 - (1 - clamp(w / .8)) ** 4
    if q0.dot(q1) < 0: q1 = -q1
    return p0.lerp(p1, s) + Vector((0, 0, .15 * 4 * s * (1 - s))), q0.slerp(q1, up)
creep = tl.creep
def pose_open(t):
    w = float(tl.world(t)); out = bool(w > 0); k = clamp(w / .15); s = max(.02, 1 - (1 - k) ** 3); _o['lip'].scale = (s, s, s); g = ease(w, -.10, .85)
    _o['lip_foam'].scale = (.62 + .38 * g,) * 2 + (.06 + .94 * g,); a = ease(t, .10, 1.02); b = 1 - .14 * ease(w, .30, .80); _o['seep'].scale = ((.58 + .42 * a) * b, (.58 + .42 * a) * b, (.22 + .78 * a) * b)
    for v in _ws: v.outputs[0].default_value = spray_time(max(w, 0))
    for o in _o['burst']:
        if o.hide_render == out: o.hide_render = not out
    hide = bool(t < .10 or w > .85)
    if _o['seep'].hide_render != hide: _o['seep'].hide_render = hide
    _o['squeeze'].value = 1 - ease(w, 0, .25)
    dry = bool(w < .06)
    if 'dew' in _o and _o['dew'].hide_render != dry: _o['dew'].hide_render = dry
    if 'rim' in _o: L, e = _o['rim']; L.energy = e * (.03 + .97 * ease(w, -.42, -.20))
    p, q = cork_open(t); _o['cork'].location = p; _o['cork'].rotation_quaternion = q
def pose(t):
    w = tl.world(t)
    for v in _w + _ws: v.outputs[0].default_value = w
    if 'lip' in _o: pose_open(t)
    elif 'cork' in _o: p, q = cork_place(w); _o['cork'].location = p; _o['cork'].rotation_quaternion = q
