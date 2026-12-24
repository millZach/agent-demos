"""Crash Test: every surface of the film. Import inside Blender:
    import sys; sys.path[:0] = ['/work/crash/src', '/work/crash/look']; import mats
    mats.base('paint_red')              the real finish                      (material 'M paint_red')
    mats.turn('paint_red', 'glass', stay=False)   same finish, able to turn into the zone's material (material 'M paint_red > glass'). stay=True: never turns back
    mats.dress(obj, zone=None)          swaps the stand-in materials of kit.py on an object for the real ones, by name
    mats.prep(obj)                      adds missing attributes rest, cut, rnd, strain (for meshes that did not come from the pipeline)
    mats.set_time(t)                    film second t. Call it every frame; it only touches values that differ
    mats.set_front('glass', x)          same by hand: zone 'glass' is changed up to car x
Everything reads the point attributes rest (car space), cut, rnd, strain. Nothing uses object or world coordinates."""
import bpy, sys, math
if '/work/crash/src' not in sys.path: sys.path.insert(0, '/work/crash/src')
import clock
VER = 1
ZONES = ('glass', 'wood', 'ice', 'butter', 'rubber')

# ------------------------------------------------------------------ a small language for nodes
class V:
    """one output socket with arithmetic"""
    def __init__(s, t, k): s.t, s.k = t, k
    @property
    def vec(s): return s.k.type in ('VECTOR', 'RGBA')
    def _m(a, op, b=None, c=None): return a.t.math(op, a, b, c)
    def __add__(a, b): return a._m('ADD', b)
    def __radd__(a, b): return a._m('ADD', b)
    def __sub__(a, b): return a._m('SUBTRACT', b)
    def __rsub__(a, b): return a.t.math('SUBTRACT', b, a)
    def __mul__(a, b): return a._m('MULTIPLY', b)
    def __rmul__(a, b): return a._m('MULTIPLY', b)
    def __truediv__(a, b): return a._m('DIVIDE', b)
    def __rtruediv__(a, b): return a.t.math('DIVIDE', b, a)
    def __pow__(a, b): return a._m('POWER', b)
    def __neg__(a): return a._m('MULTIPLY', -1)
    def frac(a): return a._m('FRACT')
    def floor(a): return a._m('FLOOR')
    def abs(a): return a._m('ABSOLUTE')
    def sin(a): return a._m('SINE')
    def sqrt(a): return a._m('SQRT')
    def exp(a): return a._m('EXPONENT')
    def min(a, b): return a._m('MINIMUM', b)
    def max(a, b): return a._m('MAXIMUM', b)
    def clamp(a): n = a.t.math('ADD', a, 0.0); n.k.node.use_clamp = True; return n
    @property
    def x(a): return a.t.sep(a)[0]
    @property
    def y(a): return a.t.sep(a)[1]
    @property
    def z(a): return a.t.sep(a)[2]
class T:
    def __init__(s, nt): s.nt = nt; s.L = nt.links; s._sep = {}
    def node(s, kind, **p):
        n = s.nt.nodes.new('ShaderNode' + kind)
        for k, v in p.items(): setattr(n, k, v)
        return n
    def set(s, sock, v):
        if v is None: return
        if isinstance(v, V): s.L.new(v.k, sock)
        elif isinstance(v, (tuple, list)) and sock.type == 'RGBA' and len(v) == 3: sock.default_value = (*v, 1)
        elif sock.type in ('VECTOR', 'RGBA') and not isinstance(v, (tuple, list)): sock.default_value = [v] * len(sock.default_value)
        else: sock.default_value = v
    def math(s, op, a, b=None, c=None):
        vec = any((isinstance(q, V) and q.vec) or isinstance(q, (tuple, list)) for q in (a, b, c))
        if vec and op == 'MULTIPLY' and isinstance(b, V) and not b.vec: n = s.node('VectorMath', operation='SCALE'); s.set(n.inputs[0], a); s.set(n.inputs['Scale'], b); return V(s, n.outputs[0])
        n = s.node('VectorMath' if vec else 'Math', operation=op)
        for i, q in enumerate((a, b, c)):
            if q is not None: s.set(n.inputs[i], q)
        return V(s, n.outputs[0])
    def sep(s, a):
        k = a.k.as_pointer()
        if k not in s._sep: n = s.node('SeparateXYZ'); s.set(n.inputs[0], a); s._sep[k] = [V(s, o) for o in n.outputs]
        return s._sep[k]
    def xyz(s, x, y, z): n = s.node('CombineXYZ'); [s.set(i, v) for i, v in zip(n.inputs, (x, y, z))]; return V(s, n.outputs[0])
    def length(s, a): n = s.node('VectorMath', operation='LENGTH'); s.set(n.inputs[0], a); return V(s, n.outputs['Value'])
    def dot(s, a, b): n = s.node('VectorMath', operation='DOT_PRODUCT'); s.set(n.inputs[0], a); s.set(n.inputs[1], b); return V(s, n.outputs['Value'])
    def step(s, a, b, v, lo=0., hi=1.):
        """smooth step of v from a to b"""
        n = s.node('MapRange', interpolation_type='SMOOTHSTEP', clamp=True); [s.set(n.inputs[i], q) for i, q in enumerate((v, a, b, lo, hi))]; return V(s, n.outputs[0])
    def ramp(s, a, b, v, lo=0., hi=1.): n = s.node('MapRange', clamp=True); [s.set(n.inputs[i], q) for i, q in enumerate((v, a, b, lo, hi))]; return V(s, n.outputs[0])
    def mix(s, f, a, b):
        """colours or numbers"""
        if any((isinstance(q, V) and q.vec) or isinstance(q, (tuple, list)) for q in (a, b)):
            n = s.node('Mix', data_type='RGBA'); s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b); return V(s, n.outputs[2])
        n = s.node('Mix', data_type='FLOAT'); s.set(n.inputs[0], f); s.set(n.inputs[2], a); s.set(n.inputs[3], b); return V(s, n.outputs[0])
    def noise(s, p, scale=1., detail=2., rough=.5, dist=0., col=False):
        n = s.node('TexNoise', noise_dimensions='3D'); s.set(n.inputs['Vector'], p); s.set(n.inputs['Scale'], scale); s.set(n.inputs['Detail'], detail); s.set(n.inputs['Roughness'], rough); s.set(n.inputs['Distortion'], dist); return V(s, n.outputs[1 if col else 0])
    def voro(s, p, scale=1., feature='F1', rand=1.):
        """(distance, colour, position)"""
        n = s.node('TexVoronoi', feature=feature); s.set(n.inputs['Vector'], p); s.set(n.inputs['Scale'], scale); s.set(n.inputs['Randomness'], rand); return [V(s, o) for o in n.outputs[:3]]
    def hash(s, a): n = s.node('TexWhiteNoise', noise_dimensions='1D'); s.set(n.inputs['W'], a); return V(s, n.outputs['Value'])
    def attr(s, name): return s.node('Attribute', attribute_name=name)
    def bump(s, h, dist, strength=1., normal=None): n = s.node('Bump'); s.set(n.inputs['Height'], h); s.set(n.inputs['Distance'], dist); s.set(n.inputs['Strength'], strength); s.set(n.inputs['Normal'], normal); return V(s, n.outputs[0])
    def bsdf(s, kind, **p): n = s.node('Bsdf' + kind) if kind != 'SubsurfaceScattering' else s.node('SubsurfaceScattering'); [s.set(n.inputs[k.replace('_', ' ')], v) for k, v in p.items()]; return V(s, n.outputs[0])
    def pbr(s, **p):
        n = s.node('BsdfPrincipled')
        for k, v in p.items(): s.set(n.inputs[k.replace('_', ' ')], v)
        return V(s, n.outputs[0])
    def mixs(s, f, a, b): n = s.node('MixShader'); s.set(n.inputs[0], f); s.set(n.inputs[1], a); s.set(n.inputs[2], b); return V(s, n.outputs[0])
    def use(s, g, out=0, **p): n = s.node('Group'); n.node_tree = g; [s.set(n.inputs[k], v) for k, v in p.items()]; return V(s, n.outputs[out])
    def light(s, name):
        if not hasattr(s, '_lp'): s._lp = s.node('LightPath')
        return V(s, s._lp.outputs[name])
    def geo(s, name):
        if not hasattr(s, '_ge'): s._ge = s.node('NewGeometry')
        return V(s, s._ge.outputs[name])
    # the four attributes
    def rest(s):
        if not hasattr(s, '_r'): s._r = V(s, s.attr('rest').outputs['Vector'])
        return s._r
    def val(s, name):
        k = '_a' + name
        if not hasattr(s, k): setattr(s, k, V(s, s.attr(name).outputs['Fac']))
        return getattr(s, k)
TY = dict(f='NodeSocketFloat', c='NodeSocketColor', s='NodeSocketShader', v='NodeSocketVector')
def group(name, ins, outs, fn):
    """node group, built once. ins: dict name -> default (number, colour tuple, 's' for a shader); fn(t, inputs) returns the outputs"""
    full = f'CR {name} v{VER}'; g = bpy.data.node_groups.get(full)
    if g: return g
    g = bpy.data.node_groups.new(full, 'ShaderNodeTree')
    for k, d in ins.items():
        i = g.interface.new_socket(k, in_out='INPUT', socket_type=TY['s' if d == 's' else 'c' if isinstance(d, tuple) else 'f'])
        if d != 's': i.default_value = (*d, 1) if isinstance(d, tuple) else d
    for k, ty in outs.items(): g.interface.new_socket(k, in_out='OUTPUT', socket_type=TY[ty])
    t = T(g); gi = g.nodes.new('NodeGroupInput'); go = g.nodes.new('NodeGroupOutput'); r = fn(t, {k: V(t, gi.outputs[k]) for k in ins}); r = r if isinstance(r, (tuple, list)) else [r]
    for k, v in zip(outs, r): t.set(go.inputs[k], v)
    return g

# ------------------------------------------------------------------ the clock inside the shaders
def ctl():
    """the shared control: one value per zone, plus '<zone> stay' for what never turns back"""
    g = bpy.data.node_groups.get('CR CTL') or bpy.data.node_groups.new('CR CTL', 'ShaderNodeTree'); go = next((n for n in g.nodes if n.bl_idname == 'NodeGroupOutput'), None) or g.nodes.new('NodeGroupOutput')
    for k in ZONES + tuple(z + ' stay' for z in ZONES):
        if k not in g.nodes: g.interface.new_socket(k, in_out='OUTPUT', socket_type='NodeSocketFloat'); n = g.nodes.new('ShaderNodeValue'); n.name = k; n.outputs[0].default_value = clock.ZONE[k.split()[0]][1] - .12; g.links.new(n.outputs[0], go.inputs[k])
    return g
def set_front(zone, x):
    """zone: 'glass' or 'glass stay'"""
    ctl(); x = round(float(x), 5)
    for g in bpy.data.node_groups:
        if g.name.startswith('CR CTL') and zone in g.nodes:
            k = g.nodes[zone].outputs[0]
            if abs(k.default_value - x) > 1e-6: k.default_value = x
DONE = dict(rubber=34.4)                                 # these zones must be through by then, earlier than clock.CHANGE says
def front_at(z, t):
    if z in DONE and t < 40.5: p, q = clock.CHANGE[z]; e = min(q, DONE[z]); t = p + (t - p) * (q - p) / (e - p) if t > p else t; t = min(t, 40.4)
    return clock.change(z, t)
def set_time(t):
    t = float(t)
    for z in ZONES: set_front(z, front_at(z, t)); set_front(z + ' stay', front_at(z, min(t, 40.4)))
def front(zone, stay=False):
    """P: 0 = still the real car, 1 = fully the new material; the way between is 24 cm long with an irregular edge. streak = grain-shaped edge for the wood"""
    def f(t, i):
        r = t.rest(); n = t.node('Group'); n.node_tree = ctl(); c = V(t, n.outputs[zone + (' stay' if stay else '')])
        if zone == 'wood':
            q = t.xyz(r.x * 1.3, r.y * 21, r.z * 21); e = (t.noise(q, 1, 2, .6) - .5) * .17
        elif zone == 'rubber': e = (t.noise(r, 5, 1) - .5) * .08
        else: e = (t.noise(r, 8, 3, .55) - .5) * .13
        d = c - r.x; k = d / .12; return t.ramp(-.12, .12, d + e.min(.055).max(-.055) * (1 - k * k).max(0.))        # the unevenness fades out at both ends, so P is exactly 0 and 1 there
    return group('front ' + zone + (' stay' if stay else ''), {}, dict(P='f'), f)

# ------------------------------------------------------------------ the five new materials
def tired(t, unbent=6):
    """1 when a ray has had enough: 8 bent hits and then some straight ones"""
    return t.math('GREATER_THAN', t.light('Ray Depth'), 7.5) * t.math('GREATER_THAN', t.light('Transparent Depth'), unbent - .5)
def late(t): return t.math('GREATER_THAN', t.light('Ray Depth'), 7.5)
def rest_light(t, c):
    """after 8 bent and 6 straight hits a ray ends here with the mean light of the hall inside a heap of pieces: never black, and much cheaper than following it on"""
    n = t.node('Emission'); t.set(n.inputs['Color'], c); return V(t, n.outputs[0])
def g_glass():
    def f(t, i):
        r, cut, st = t.rest(), t.val('cut'), t.val('strain'); back = t.geo('Backfacing'); L = t.light('Ray Length')
        # colour from the way the ray went inside (Beer's law without a volume): green-grey, clear when thin, deep at the edges
        dens = i['Density'] * (1 + cut * .6); sig = t.math('SUBTRACT', (1, 1, 1), i['Tint'])
        inside = t.math('MULTIPLY', sig, (-1, -1, -1)) * (L.min(.5) * dens * 34)
        x, y, z = t.sep(inside); col = t.mix(back, (1, 1, 1), t.xyz(x.exp(), y.exp(), z.exp()))
        h = t.noise(r, i['Ripple'], 1) * 1.0
        ripple = t.noise(t.xyz(r.x * 1.0, r.y * 1.4, r.z * 3), 60, 2, .5, .8)                                    # arcs of a fresh break
        nrm = t.bump(t.mix(cut, h * .0014 * i['Wave'], ripple * .0012), 1.0, 1.0)
        drops = t.step(.38, .60, t.noise(r, 170, 3, .7)); breath = i['Fog'] * (.35 + .65 * drops); rough = (i['Rough'] + breath * .22 + st * .15).min(.6)
        fc0 = t.node('LayerWeight'); fc0.inputs['Blend'].default_value = .5; rim = (V(t, fc0.outputs['Facing']) ** 3.) * i['Edge'] * (1 - i['Fog']); col = col * (1 - rim * .88)
        gl = t.bsdf('Glass', Color=t.mix(i['Fog'], col, col * t.mix(back, i['Fogtint'], (1, 1, 1))), Roughness=rough, IOR=1.5, Normal=nrm)
        # dust, breath and the white bruises of crushed glass
        spots = t.step(.62, .80, t.noise(r, 90, 3, .7)); haze = (.010 + spots * .018) * (1 - t.math('GREATER_THAN', t.light('Ray Depth'), .5)) * (1 - i['Edge'])
        white = t.bsdf('Diffuse', Color=(.78, .82, .82)); br = t.step(.35, .9, st + (t.noise(r, 140, 2) - .5) * .5) * .65
        gl = t.mixs((haze + breath * .11 + br).min(.85), gl, white)
        # shadows and bounced light go straight through, darker where the surface is seen edge-on; after 8 hits the ray runs on unbent through 6 more surfaces, then ends in the mean light of the hall, so glass never turns black
        fc = t.node('LayerWeight'); fc.inputs['Blend'].default_value = .5; e = V(t, fc.outputs['Facing']) ** 3
        thru = t.bsdf('Transparent', Color=t.mix(e, t.mix(i['Fog'], (.93, .955, .94), (.80, .81, .80)), (.42, .50, .46)))
        easy = t.light('Is Shadow Ray').max(t.light('Is Diffuse Ray'))
        return t.mixs(tired(t) * (1 - easy), t.mixs(easy.max(late(t)), gl, thru), rest_light(t, (.085, .097, .092)))
    return group('glass', dict(Tint=(.835, .935, .895), Density=1., Rough=0., Wave=1., Ripple=5., Edge=.12, Fog=0., Fogtint=(1, 1, 1)), dict(S='s'), f)

def g_wood():
    def f(t, i):
        r, cut, st, rnd = t.rest(), t.val('cut'), t.val('strain'), t.val('rnd')
        # boards of about 13 cm, glued edge to edge, each from another part of the tree
        u = t.mix(i['Boards'].min(1), 0.0, t.mix((i['Boards'] - 1).max(0), r.z, r.y)); k = u / .131 + .37; b = k.floor(); hb = t.hash(b + i['Seed']); e = (k.frac() - .5).abs()
        seam = t.step(.488, .4965, e) * i['Boards'].min(1)
        yc, zc = hb * .5 - .25, t.hash(b * 1.7 + 31 + i['Seed'])
        w = t.noise(t.xyz(r.x * .50 + hb * 40, r.y * 3.0, r.z * 3.0), 1.6, 1.6, .42, col=True); wx, wy, wz = t.sep(w)
        dy = r.y * .55 + yc + (wx - .5) * .17; dz = (k.frac() - .5) * .131 * i['Boards'].min(1) + r.z * (1 - i['Boards'].min(1)) + (zc - .5) * .09 + (wy - .5) * .16
        rad = (dy * dy * .30 + dz * dz + .00002).sqrt(); ring = rad / (.0095 * i['Ring']) + (wz - .5) * .8; q = ring.frac()
        late = t.step(.30, .90, q) * t.step(1.0, .93, q); late = late * (.45 + .55 * t.hash(ring.floor() + b * 7))
        fib = t.noise(t.xyz(r.x * 5, r.y * 260, r.z * 260), 1, 3, .65); fine = t.noise(t.xyz(r.x * 22, r.y * 900, r.z * 900), 1, 1, .5); pore = t.step(.60, .70, fine) * (.35 + .65 * late)
        blotch = t.noise(t.xyz(r.x * 1.1, r.y * 6, r.z * 6), 1.5, 3, .6)
        tone = (late * .62 + (fib - .5) * .75 + (blotch - .5) * .55 + pore * .30 + (hb - .5) * .30 + .10).clamp()
        col = t.mix(tone, i['Light'], i['Dark']); col = t.mix(seam * .75, col, i['Dark'] * .25)
        # fresh break: pale long fibres, rough
        fb = t.noise(t.xyz(r.x * 9, r.y * 420, r.z * 420), 1, 3, .7); fb2 = t.noise(t.xyz(r.x * 14, r.y * 90, r.z * 90), 1, 2, .6)
        raw = t.mix(t.step(.35, .70, fb), t.mix(.55, i['Light'], (.80, .62, .40)), t.mix(.35, i['Light'], (.42, .26, .13)))
        edge = (cut + t.step(.55, 1.0, st + (fib - .5) * .7)).min(1)
        h = t.mix(edge, (0 - late) * .00010 - pore * .00010 - seam * .0009 + fib * .00010, fb * .0016 + fb2 * .004)
        n = t.bump(h, 1.0, 1.0)
        return t.pbr(Base_Color=t.mix(edge, col, raw), Roughness=t.mix(edge, i['Rough'] + (fib - .5) * .18 + pore * .2, .9), Specular_IOR_Level=t.mix(edge, .5, .15), Coat_Weight=(1 - edge) * i['Oil'], Coat_Roughness=.16, Coat_IOR=1.45, Normal=n)
    return group('wood', dict(Light=(.50, .27, .115), Dark=(.17, .068, .024), Rough=.42, Oil=.35, Boards=0., Ring=1., Seed=0.), dict(S='s'), f)

def g_ice():
    def f(t, i):
        r, cut, st, rnd = t.rest(), t.val('cut'), t.val('strain'), t.val('rnd'); back = t.geo('Backfacing'); L = t.light('Ray Length'); inc = t.geo('Incoming')
        k = L.min(.6) * i['Density'] * (-1); inside = t.xyz((k * 1.5).exp(), (k * .55).exp(), (k * .30).exp()); col = t.mix(back, (1, 1, 1), inside)
        # what is frozen in, seen at three depths under the surface (moves with the view like real depth)
        def deep(d): return r - inc * d
        def bubbles(d, scale, size, dens):
            p = deep(d); a, c, _ = t.voro(p * (1, 1, .55), scale); cx = t.sep(c)
            return t.step(size, size * .72, a) * t.math('GREATER_THAN', cx[0], 1 - dens) * (.35 + .65 * t.step(size * .35, size * .9, a))
        cloud = t.step(.50, .78, t.noise(deep(.012) * (1, 1, 1.6), 9, 5, .62, .6)); cloud2 = t.step(.46, .62, t.noise(deep(.02), 3.2, 2, .5))
        bub = bubbles(.004, 55, .22, .30).max(bubbles(.011, 85, .26, .40 )).max(bubbles(.018, 150, .30, .5) * .8) * (.25 + .75 * cloud2)
        # healed cracks: thin bright planes
        cr = t.voro(deep(.007) + (t.noise(r, 6, 2, .5, col=True) - (.5, .5, .5)) * .05, 6.5, 'DISTANCE_TO_EDGE')[0]; ck = t.step(.42, .54, t.noise(r, 3.6, 1)); vein = (t.step(.014, .0, cr) * .75 + t.step(.17, .0, cr) * t.step(.40, .75, t.noise(deep(.007), 60, 4, .7)) * .55) * ck
        # the milky body, denser in places; a frosty skin with patches wiped clear
        warp = t.noise(r, 5, 3, .55, col=True) - (.5, .5, .5); wipe = t.step(.50, .60, t.noise(r + warp * .10, 4.2, 3, .5)); pl = t.noise((deep(.010) + warp * .16) * (.55, 1, 1), 7.5, 5, .60)
        milk = (.20 + .72 * t.step(.40, .60, pl)) * (1 - wipe * .80) * i['Cloud'].min(1.5)
        frost = t.step(.53, .64, t.noise(r, 22, 6, .72)) * i['Frost'] * (1 - wipe) * .9; crys = t.voro(r + (t.noise(r, 60, 2, col=True) - (.5, .5, .5)) * .012, 260)[0]
        own = t.mix(t.math('GREATER_THAN', rnd, 0.), 1., t.step(.15, .95, t.hash(rnd * 917)) * .95 + .10); milk = milk * own; frost = frost * own
        # loose pieces that drift close to the lens: clear inside, frost only in patches and at the broken rim, dark edges
        cd = t.node('CameraData'); near = t.step(2.1, 1.0, V(t, cd.outputs['View Distance'])) * t.math('GREATER_THAN', rnd, 0.); milk = milk * (1 - near * .88); frost = (frost * (1 - near * .75)).max(near * .55 * t.step(.64, .74, t.noise(r, 30, 5, .7)))
        fl = t.node('LayerWeight'); fl.inputs['Blend'].default_value = .5; col = col * (1 - near * .75 * V(t, fl.outputs['Facing']) ** 3.)
        fw = (cut * (.12 * (1 - near * .7) + .78 * own * t.step(.36, .58, t.noise(r + t.xyz(rnd * 9, 0, 0), 38, 4, .65)) * (1 - near * .90)) + t.step(.25, .85, st + (t.noise(r, 70, 3) - .5) * .6) * .85).min(.95)
        h = (t.noise(r, 9, 1.5, .45) * .0062 + t.noise(r, 34, 2, .5) * .0011) * (1 - cut) + (t.noise(r, 45, 3, .55, 1.2) * .0045) * cut + crys * .0005 * (frost + fw).min(1)
        n = t.bump(h, 1.0, 1.0)
        gl = t.bsdf('Glass', Color=col, Roughness=(i['Rough'] * (1 - wipe) + frost.min(1) * .25 + cut * .04).min(.5), IOR=1.31, Normal=n)
        wh = t.pbr(Base_Color=t.mix(cut, (.84, .915, .955), (.93, .955, .97)), Roughness=(.07 + frost.min(1) * .4 + cut * .3).min(.7), Specular_IOR_Level=.45, Normal=n); wh = t.mixs(.52, wh, t.bsdf('Translucent', Color=(.88, .95, .985)))
        w = (milk + bub * .60 + cloud * .15 * i['Cloud'] * (1 - near) + vein + frost * .34 + fw).min(.94)
        s = t.mixs(w * (1 - back * .65), gl, wh)
        fc = t.node('LayerWeight'); fc.inputs['Blend'].default_value = .5; e = V(t, fc.outputs['Facing']) ** 2.5
        tr = t.mix(e, (.90, .945, .97), (.55, .66, .73)) * (1 - w * .45); easy = t.light('Is Shadow Ray').max(t.light('Is Diffuse Ray')); return t.mixs(tired(t) * (1 - easy), t.mixs(easy.max(late(t)), s, t.bsdf('Transparent', Color=tr)), rest_light(t, (.130, .150, .162)))
    return group('ice', dict(Density=1., Rough=.015, Cloud=1., Frost=1.), dict(S='s'), f)

def g_butter():
    def f(t, i):
        r, cut, st = t.rest(), t.val('cut'), t.val('strain'); rough_in = (cut + t.step(.6, 1, st) * .4).min(1)
        knife = t.noise(t.xyz(r.x * 3.0, r.y * 55, r.z * 55), 1, 2, .55) * .0009 + t.noise(t.xyz(r.x * 6, r.y * 15, r.z * 15), 1, 1) * .0018
        torn = t.noise(r, 70, 5, .62, .4) * .0050 + t.noise(r, 260, 2, .6) * .0012; pits = t.step(.16, .03, t.voro(r, 95)[0]) * .0009
        nn, ng = t.geo('Normal'), t.geo('True Normal'); flat = t.step(.45, .15, t.dot(nn, ng))          # in sharp folds the rounded normals point away from the face and would draw black slits: use the flat ones there
        n = t.bump((t.mix(rough_in, knife, torn) - pits) * (1 - flat), 1.0, 1.0, t.mix(flat, nn, ng))
        tone = t.noise(r, 14, 3, .6); y = t.mix(t.step(.25, .8, tone) * .5, i['Color'], i['Color'] * (1.0, .93, .74)); col = t.mix(i['Set'], (.86, .87, .84), y)
        wet = t.step(.58, .72, t.noise(r, 38, 3, .6))
        return t.pbr(Base_Color=col, Subsurface_Weight=1., Subsurface_Radius=(1., .84, .34), Subsurface_Scale=.014, Roughness=t.mix(rough_in, i['Rough'] - wet * .10, .52), Specular_IOR_Level=.42, Coat_Weight=.12 * (1 - rough_in), Coat_Roughness=.18, Normal=n)
    return group('butter', dict(Color=(.89, .715, .235), Rough=.36, Set=1.), dict(S='s'), f)

def g_rubber():
    def f(t, i):
        r, st = t.rest(), t.val('strain'); mould = t.noise(r, 900, 2, .6); soft = t.noise(r, 22, 2); d = t.step(.45, .8, t.noise(r, 7, 4, .6))
        dust = t.step(.2, 1, t.geo('Normal').z) * .10 + d * .05
        col = t.mix(dust * .30, i['Color'] * (.86 + .28 * t.noise(r, 5, 2)), (.42, .30, .27)); n = t.bump(mould * .00016 + soft * .0010, 1.0, 1.0)
        return t.pbr(Base_Color=col, Roughness=i['Rough'] + (mould - .5) * .10 + d * .05, Specular_IOR_Level=.42, Sheen_Weight=.04, Sheen_Roughness=.45, Sheen_Tint=(1., .75, .7), Subsurface_Weight=.12, Subsurface_Radius=(1., .2, .1), Subsurface_Scale=.004, Normal=n)
    return group('rubber', dict(Color=(.205, .0052, .0085), Rough=.56), dict(S='s'), f)

# ------------------------------------------------------------------ the real finishes
def dusty(t, sh, amount=1., col=(.46, .43, .38)):
    """a trace of hall dust, more on faces that look up"""
    r = t.rest(); up = t.step(.3, 1, t.geo('Normal').z); s = t.noise(r, 6, 5, .65); return t.mixs(((.012 + up * .035) * t.step(.3, .8, s) * amount + t.step(.70, .76, t.noise(r, 420, 1)) * .05 * amount), sh, t.bsdf('Diffuse', Color=col))
def prints(t, scale=13, amount=.30):
    """fingerprints: a mask 0..1"""
    r = t.rest(); d, c, _ = t.voro(r + (t.noise(r, 30, 1, col=True) - (.5, .5, .5)) * .02, scale); cx, cy, cz = t.sep(c); m = t.step(.30, .17, d) * t.math('GREATER_THAN', cx, 1 - amount)
    ridge = ((d + (t.noise(r, 70, 1) - .5) * .16) * 210).sin() * .5 + .5; return m * (.35 + .65 * ridge) * t.step(.35, .6, t.noise(r, 120, 2))
def g_paint():
    def f(t, i):
        r, st, cut = t.rest(), t.val('strain'), t.val('cut')
        peel = t.noise(r, 230, 1) * .000009 + t.noise(r, 60, 1) * .000022; sm = t.step(.52, .75, t.noise(r, 9, 4, .6)); swirl = t.step(.63, .70, t.noise(t.xyz(r.x * 30, r.y * 900, r.z * 900), 1, 1))
        cn = t.bump(peel, 1.0, 1.0); fw = t.node('LayerWeight'); fw.inputs['Blend'].default_value = .5; ed_ = V(t, fw.outputs['Facing']); p = t.pbr(Base_Color=i['Color'] * (1.03 - .62 * ed_ * ed_), Roughness=.5, Specular_IOR_Level=.15, Coat_Weight=1., Coat_IOR=1.5, Coat_Roughness=.012 + sm * .035 + swirl * .02 + st.min(1) * .10, Coat_Normal=cn)
        p = dusty(t, p, .3)
        # damage: cracked, then chipped to grey primer, then to bright bare steel. Only computed where strain or cut is above zero
        q = r + (t.noise(r, 40, 2, col=True) - (.5, .5, .5)) * .016; cells, cc, _ = t.voro(q, 120); ed = t.voro(q, 120, 'DISTANCE_TO_EDGE')[0]; big = t.noise(r, 24, 4, .65)
        lev = st * 1.25 + (big - .5) * .75 + (t.sep(cc)[0] - .5) * .28; chip = t.step(.60, .64, lev) * t.step(.05, .2, st); bare = t.step(.80, .86, lev) * t.step(.05, .2, st); crack = t.step(.055, .02, ed) * t.step(.30, .5, lev) * t.step(.05, .2, st)
        steelc = t.noise(t.xyz(r.x * 40, r.y * 300, r.z * 300), 1, 2); steel = t.pbr(Base_Color=(.55, .55, .56), Metallic=1., Roughness=.26 + steelc * .22, Normal=t.bump(steelc * .0002, 1.))
        prim = t.pbr(Base_Color=(.20, .205, .21), Roughness=.75); h = t.bump((0 - chip) * .0005 - crack * .0004, 1.)
        d = t.mixs(chip, t.mixs(crack, p, prim), t.mixs(bare, prim, steel)); hurt = t.math('GREATER_THAN', st, .02)
        return t.mixs(t.math('GREATER_THAN', cut, .5), t.mixs(hurt, p, d), steel)
    return group('paint', dict(Color=(.215, .0016, .0052)), dict(S='s'), f)
def metal(col, rough, scr=1., pr=.16, dirt=0., cast=0.):
    def f(t, i):
        r, st = t.rest(), t.val('strain'); a = t.step(.66, .72, t.noise(t.xyz(r.x * 18, r.y * 700, r.z * 500), 1, 1)); b = t.step(.67, .73, t.noise(t.xyz(r.x * 600, r.y * 25, r.z * 420), 1, 1)); s = (a + b).min(1) * scr
        sm = t.step(.45, .8, t.noise(r, 8, 4, .6)); fp = prints(t, amount=pr) if pr else 0.0; ro = rough + s * .10 + sm * .035 + fp * .11 + st * .12
        h = s * -.00002 + t.noise(r, 10, 1) * .0003 + (t.noise(r, 330, 3, .6) * .0005 * cast if cast else 0.0); g = t.step(.5, .85, t.noise(r, 14, 5, .65)) * dirt
        return dusty(t, t.pbr(Base_Color=t.mix(g, col, (.05, .045, .04)), Metallic=1. if not dirt else 1 - g * .8, Roughness=ro + g * .3, Normal=t.bump(h, 1.)), .8)
    return f
def solid(col, rough, bump=None, spec=.5, dirt=.25, dirtcol=(.05, .045, .04), coat=0., wear=None, sheen=0., metallic=0., dust=.5):
    """everything that is not paint, metal or glass. bump(t, r) returns a height in metres"""
    def f(t, i):
        r = t.rest(); g = t.step(.48, .82, t.noise(r, 11, 5, .65)) * dirt; c = t.mix(g, col, dirtcol); ro = rough + (t.noise(r, 18, 3) - .5) * .16
        if wear: w = t.step(.61, .68, t.noise(t.xyz(r.x * 9, r.y * 50, r.z * 34), 1, 4, .7)) * .7; c = t.mix(w, c, wear); ro = ro + w * .15
        n = t.bump(bump(t, r), 1.) if bump else None
        return dusty(t, t.pbr(Base_Color=c, Roughness=ro, Specular_IOR_Level=spec, Metallic=metallic, Coat_Weight=coat, Coat_Roughness=.08, Sheen_Weight=sheen, Normal=n), dust)
    return f
def lens(tint, dens, rib=0., rough=0.):
    def f(t, i):
        if not rib: return t.use(g_glass(), Tint=tint, Density=dens, Rough=rough, Wave=.2, Ripple=2.6, Edge=.05)       # car windows: only faint waves, 30 to 40 cm long
        # pressed glass with fine upright ribs
        r = t.rest(); L = t.light('Ray Length'); back = t.geo('Backfacing'); sig = tuple(c * -34 * dens + 34 * dens * 0 for c in (1 - tint[0], 1 - tint[1], 1 - tint[2]))
        x, y, z = t.sep(t.xyz(L * sig[0], L * sig[1], L * sig[2])); col = t.mix(back, (1, 1, 1), t.xyz(x.exp(), y.exp(), z.exp()))
        h = ((r.y * (math.pi / rib)).sin().abs()) * rib * .10; gl = t.bsdf('Glass', Color=col, Roughness=rough, IOR=1.5, Normal=t.bump(h, 1.)); easy = t.light('Is Shadow Ray').max(t.light('Is Diffuse Ray')).max(t.math('GREATER_THAN', t.light('Ray Depth'), 8.5)); return t.mixs(easy, gl, t.bsdf('Transparent', Color=tuple(.9 * c for c in tint)))
    return f
grain = lambda s, h: (lambda t, r: t.noise(r, s, 2, .6) * h)
def leather(t, r): return t.voro(r + (t.noise(r, 200, 1, col=True) - (.5, .5, .5)) * .002, 620, 'DISTANCE_TO_EDGE')[0].min(.25) * .0009 + t.noise(r, 25, 2) * .0012
def weave(t, r): return ((r.x + r.z * .7) * 2600).sin() * ((r.y + r.z * .7) * 2600).sin() * .00025 + t.noise(r, 60, 2) * .001
def casting(t, r): return t.noise(r, 380, 3, .65) * .0007 + t.noise(r, 60, 2) * .0008
WOODS = dict(cherry=((.46, .205, .080), (.150, .050, .018)), walnut=((.135, .070, .036), (.034, .016, .009)), ash=((.70, .54, .345), (.36, .225, .115)), maple=((.62, .42, .23), (.36, .20, .095)), beech=((.60, .36, .175), (.30, .145, .058)), mahog=((.30, .098, .042), (.085, .024, .011)), oak=((.50, .315, .155), (.20, .105, .045)))
G = (.835, .935, .895)
#          name: (how the real finish is made, glass (tint, density, rough, wave), wood (kind, boards 0 none 1 across z 2 across y, ring, oil, rough), ice (density, rough, cloud, frost), butter (colour, rough), rubber (colour, rough))
def table():
    B0, B1, B2 = (.90, .700, .245), (.92, .79, .40), (.85, .655, .205); R0, R1, R2, R3 = (.205, .0052, .0085), (.29, .030, .028), (.050, .0075, .0085), (.26, .0105, .0115)
    gl, dk, sm = (G, 1., 0., 1.), ((.72, .78, .77), 2., .0, .5), ((.90, .96, .93), .7, 0., .3); ir = ((.84, .95, .91), .55, .0, .9)
    i0, i1, i2, i3 = (1., .015, 1., 1.), (2.2, .03, .75, .6), (.8, .0, .45, .35), (1., .04, 1.15, 1.2)
    return dict(paint_red=(None, gl, ('cherry', 1, 1., .45, .38), i0, (B0, .36), (R0, .56)), paint_white=(None, ((.86, .955, .92), 1., .0, 1.), ('ash', 2, 1.1, .4, .40), i3, (B1, .36), (R1, .58)),
        chrome=(metal((.86, .87, .89), .018), sm, ('maple', 0, .8, .8, .26), i2, (B1, .26), (R3, .46)), stainless=(metal((.60, .60, .61), .20, 1.5, .10), sm, ('maple', 0, .8, .5, .34), i2, (B1, .30), (R3, .50)),
        window=(lens((.86, .955, .925), .8), sm, ('ash', 0, .7, .6, .3), i2, (B1, .3), (R3, .5)), headlamp=(lens((.95, .975, .97), .5, .006), sm, ('ash', 0, .7, .6, .3), i2, (B1, .3), (R3, .5)),
        lamp_red=(lens((.93, .02, .015), 1.6, .0045, .02), ((.93, .60, .58), 1., 0., .5), ('mahog', 0, .8, .7, .3), i2, (B2, .3), ((.34, .004, .006), .38)), lamp_amber=(lens((.96, .52, .05), 1.6, .0045, .02), sm, ('oak', 0, .8, .7, .3), i2, (B2, .3), (R3, .45)), lamp_clear=(lens((.94, .95, .94), 1., .0045, .02), sm, ('ash', 0, .8, .7, .3), i2, (B1, .3), (R1, .5)),
        tire=(solid((.017, .017, .018), .60, grain(500, .0005), .35, .5, (.10, .09, .078), wear=(.055, .052, .048)), dk, ('walnut', 0, 1., .25, .5), i1, (B2, .42), (R2, .66)), whitewall=(solid((.60, .585, .545), .52, grain(400, .0004), .4, .55, (.20, .185, .165), wear=(.16, .155, .15)), ((.86, .92, .90), 1.6, .07, .6), ('ash', 0, 1., .3, .45), i3, (B1, .40), (R1, .62)),
        seal=(solid((.012, .012, .013), .55, grain(500, .0003), .35), dk, ('walnut', 0, .7, .3, .5), i1, (B2, .4), (R2, .62)), chassis=(solid((.020, .020, .022), .45, casting, .5, .5, (.09, .075, .060)), dk, ('walnut', 0, 1., .3, .48), i1, (B2, .42), (R2, .60)),
        iron=(solid((.085, .097, .125), .44, casting, .5, .55, (.022, .018, .015), metallic=.25), ir, ('walnut', 0, 1.1, .3, .46), i1, (B2, .42), (R2, .58)), aluminum=(metal((.62, .63, .65), .30, .6, 0, .4, 1.), ((.88, .95, .925), .6, .0, .8), ('oak', 0, .8, .35, .42), i0, (B1, .36), (R3, .54)),
        piston=(metal((.62, .63, .65), .30, .6, 0, .4, 1.), ((.88, .945, .92), 1.1, .035, 1.5), ('oak', 0, .8, .35, .42), i0, (B1, .36), (R3, .54)),       # pistons, pins, rings, rods: frosted in the glass zone, see turn()
        brass=(metal((.62, .41, .15), .24, 1., 0, .4), ((.94, .925, .80), 1.4, .0, .5), ('beech', 0, .7, .6, .32), i2, (B2, .3), (R3, .5)),
        vinyl_white=(solid((.66, .635, .575), .40, leather, .45, .3, (.28, .24, .19)), ((.86, .93, .91), 1.4, .05, 1.5), ('ash', 0, 1., .35, .42), i3, (B1, .38), (R1, .60)), vinyl_red=(solid((.165, .0065, .0095), .38, leather, .45, .25), gl, ('mahog', 0, 1., .4, .40), i0, (B0, .38), (R0, .58)),
        cloth_dark=(solid((.036, .031, .033), .92, weave, .2, .3, (.10, .095, .09), sheen=.3), dk, ('walnut', 0, .9, .15, .55), i1, (B2, .45), (R2, .7)), dash_red=(solid((.13, .0035, .0062), .30, grain(700, .00015), .5, .2, coat=.3), gl, ('mahog', 0, 1.1, .7, .30), i0, (B0, .34), (R0, .52)),
        steer_white=(solid((.68, .655, .59), .22, grain(60, .0002), .5, .3, (.30, .25, .18), coat=.4), ((.86, .955, .92), 1., 0., .4), ('ash', 0, .6, .8, .28), i3, (B1, .3), (R1, .5)), carpet=(solid((.095, .0075, .0095), 1., grain(900, .004), .1, .4, (.10, .07, .06), sheen=.4), ((.70, .82, .79), 2., .12, 2.), ('mahog', 0, 1., .1, .6), i0, (B0, .45), (R0, .7)),
        gauge=(solid((.014, .014, .016), .14, None, .5, .1, coat=.5), dk, ('walnut', 0, .6, .8, .26), i1, (B2, .3), (R2, .45)), dummy_yellow=(solid((.74, .40, .022), .43, grain(650, .00022), .5, .35, (.23, .13, .03), wear=(.62, .44, .16)), ((.95, .93, .72), 1.2, .02, .6), ('beech', 0, .62, .35, .40), i0, (B0, .38), (R0, .56)),
        dummy_dark=(solid((.028, .028, .030), .5, grain(500, .0003), .45, .3, (.09, .08, .07)), dk, ('walnut', 0, .6, .5, .38), i1, (B2, .4), (R2, .6)), belt=(solid((.11, .11, .115), .78, weave, .3, .3, sheen=.2), dk, ('walnut', 0, .5, .2, .5), i1, (B2, .42), (R2, .62)),
        sticker_yellow=(solid((.80, .50, .018), .42, None, .45, .15), ((.94, .92, .70), 1.6, .02, .5), ('ash', 0, .5, .4, .38), i3, (B1, .36), (R3, .55)), sticker_black=(solid((.015, .015, .015), .42, None, .45, .15), dk, ('walnut', 0, .5, .4, .38), i1, (B2, .4), (R2, .58)), dark=(solid((.008, .008, .008), .9, None, .2, .2), dk, ('walnut', 0, 1., .1, .6), i1, (B2, .45), (R2, .7)))
WHITE = (.74, .725, .665)
def tone(name):
    from kit import FINISH
    return FINISH.get(name, FINISH['aluminum'])[0]
def g_frosted():
    """whitish frosted glass: reads well inside the clear block"""
    def f(t, i):
        r = t.rest(); s = t.pbr(Base_Color=(.93, .95, .94), Transmission_Weight=.25, Roughness=.40 + (t.noise(r, 40, 3) - .5) * .12, IOR=1.5, Coat_Weight=.6, Coat_Roughness=.06, Normal=t.bump(t.noise(r, 420, 2) * .0002, 1.))
        return t.mixs(t.light('Is Shadow Ray') * .45, s, t.bsdf('Transparent', Color=(.90, .93, .92)))
    return group('frosted', {}, dict(S='s'), f)
def finish(name):
    """group with the real finish"""
    if name == 'paint_red': return g_paint(), {}
    if name == 'paint_white': return g_paint(), dict(Color=WHITE)
    fn = table()[name][0]
    def f(t, i):
        s = fn(t, i)
        if name in ('window', 'headlamp', 'lamp_red', 'lamp_amber', 'lamp_clear', 'chrome', 'stainless', 'aluminum', 'brass'): return s
        return s
    return group('real ' + name, {}, dict(S='s'), f), {}
def seed(name): return sum(ord(c) * (i + 3) for i, c in enumerate(name)) % 97 * 1.0
def new(name):
    m = bpy.data.materials.get(name)
    if m and m.get('ver') == VER: return m, None
    if not m: m = bpy.data.materials.new(name)
    m['ver'] = VER; m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = 'NONE'; return m, T(m.node_tree)
def out(t, s): o = t.node('OutputMaterial'); t.L.new(s.k, o.inputs[0])
def base(name):
    m, t = new('M ' + name)
    if t: g, p = finish(name); out(t, t.use(g, **p)); m.diffuse_color = (*tone(name), 1)
    return m
def turn(name, zone, stay=False):
    """stay=True: turns like the others but never turns back"""
    if zone in (None, 'steel'): return base(name)
    m, t = new(f'M {name} > {zone}' + (' stay' if stay else ''))
    if not t: return m
    g, p = finish(name); real = t.use(g, **p); row = table()[name]; P = t.use(front(zone, stay)); r = t.rest(); c0 = tone(name); m.diffuse_color = (*c0, 1)
    fine = lambda s, a: (t.noise(r, s, 3, .65) - .5) * a
    if zone == 'glass':
        ti, de, ro, wa = row[1]; q = P + fine(55, .22) * t.step(0, .2, P) * t.step(1, .8, P)
        fog = t.step(.92, .50, q); left = t.step(.66, .36, q)                                      # the paint goes first, breath stays a moment and fades from the edge
        lum = max(c0); tint = tuple(.35 + .65 * c / max(lum, .02) for c in c0)
        new_ = t.use(g_glass(), Tint=ti, Density=de, Rough=ro, Wave=wa, Edge=.52 if name in ('iron', 'aluminum', 'chassis', 'brass', 'stainless', 'seal', 'tire') else .35 if name == 'chrome' else .12, Fog=fog, Fogtint=t.mix(t.step(.75, .45, q), (1, 1, 1), tint)) if name != 'piston' else t.use(g_frosted()); s = t.mixs(1 - left, real, new_)
    elif zone == 'wood':
        # inside, a splinter is wood from the start: otherwise its sides are bare steel that mirrors the dark while its skin is still paint
        kind, bo, ri, oil, ro = row[2]; li, da = WOODS[kind]; q = t.noise(t.xyz(r.x * 5, r.y * 230, r.z * 230), 1, 3, .7); a = P + (q - .5) * 1.1 * t.step(0, .3, P) * t.step(1, .7, P)
        s = t.mixs(t.step(.44, .56, a).max(t.math('GREATER_THAN', t.val('cut'), .5)), real, t.use(g_wood(), Light=li, Dark=da, Rough=ro, Oil=oil * 1.0, Boards=float(bo), Ring=ri, Seed=seed(name)))
    elif zone in ('ice', 'butter'):
        # frost: feathers of small crystals that run ahead, close up, then clear (ice) or cloud over (butter)
        w = r + (t.noise(r, 35, 3, .6, col=True) - (.5, .5, .5)) * .030; f1 = t.voro(w, 60)[0]; f2 = t.voro(w, 190)[0]; cr = f1 * .6 + f2 * .4 + t.noise(r, 16, 2) * .5
        a = P * 1.75 - cr * .75; cover = t.step(.02, .22, a) if zone == 'ice' else t.step(.02, .30, a)
        fro = t.mixs(.25, t.bsdf('Diffuse', Color=t.mix(t.step(.1, .6, f1), (.86, .90, .925), (.62, .72, .79)), Normal=t.bump(f2 * .0014 + f1 * .0018, 1.)), t.bsdf('Glossy', Color=(.8, .85, .9), Roughness=.45, Normal=t.bump(f2 * .0009, 1.)))
        if zone == 'ice': de, ro, cl, fr = row[3]; new_ = t.use(g_ice(), Density=de, Rough=ro, Cloud=cl, Frost=fr); clear = t.step(.58, .97, P + fine(30, .25) * t.step(1, .9, P))
        else: co, ro = row[4]; new_ = t.use(g_butter(), Color=co, Rough=ro, Set=t.step(.60, 1.0, P)); clear = t.step(.40, .72, P + fine(30, .2) * t.step(1, .9, P))
        s = t.mixs(clear, t.mixs(cover * (.70 + .28 * t.step(.30, .62, t.noise(w, 48, 4, .65))), real, fro), new_)
    else:
        co, ro = row[5]; a = P + fine(18, .30) * t.step(0, .3, P) * t.step(1, .7, P); s = t.mixs(t.step(.15, .85, a), real, t.use(g_rubber(), Color=co, Rough=ro))
    out(t, s); return m
def prep(o):
    """add the four attributes where they are missing: rest = the vertex position"""
    import numpy as np
    me = o.data; n = len(me.vertices)
    if 'rest' not in me.attributes: v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v)
    for k in ('cut', 'rnd', 'strain'):
        if k not in me.attributes: me.attributes.new(k, 'FLOAT', 'POINT')
def dress(o, zone=None, stay=False):
    prep(o)
    for s in o.material_slots:
        n = s.material.name if s.material else 'dark'
        n = n[2:] if n.startswith('M ') else n; n = n.split(' > ')[0].split('.')[0]
        s.material = turn(n, zone, stay)
