"""The old woman and the child on the balcony (deck z = 7.7).
  import people; people.build('haul') -> collection PEOPLE        (0:08, she hauls in the line, the child stands at the pin basket)
                 people.build('home') -> collection PEOPLE_home   (0:53.8, she has stepped out and looks up at the Heron, the child in the doorway)
  blender -b -P src/people.py        builds both and saves /work/atease/people/people.blend
All places are made before, without Blender: people_make (poses out of recordings), people_dress (sewn and simulated clothes), people_parts (all the rest) -> people/data_<moment>.npz."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import kit, sock
from kit import Nodes, srgb
ROOT = os.environ.get('ATEASE', '/work/atease') + '/people'
times = lambda c, k: tuple(min(1., x * k) for x in c[:3]) + (1,)


# ---------------------------------------------------------------- surfaces
def new(name):
    m = bpy.data.materials.get(name)
    if m: return m, None
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, Nodes(m)


def fac(N, name): return N.new('ShaderNodeAttribute', attribute_name=name).outputs['Fac']


def place(N, name='cloth'):
    """pattern place in metres; front and back of a garment get different stains"""
    a = N.new('ShaderNodeVectorMath', operation='ADD'); N.put(a.inputs[0], N.attr(name)); c = N.new('ShaderNodeCombineXYZ'); N.put(c.inputs[2], N.math('MULTIPLY', fac(N, 'side'), 3.7)); N.put(a.inputs[1], c.outputs[0]); return a.outputs[0]


def fabric(name, col, dark=.62, dirt=.35, grime=srgb(70, 58, 44), wool=False, thin=0., edge=.75, border=None, patch=None, stripes=None, coarse=1.):
    """woven cloth, long in use. border = (colour, from, to in metres from the edge) lines along the edge, patch = (x, z, half width, half height, colour)"""
    m, N = new(name)
    if N is None: return m
    r = place(N); big, mid, fib = N.noise(r, 4.5, 6, .62), N.noise(r, 21., 6, .65), N.noise(r, 260. if wool else 420., 5, .7); s1, s2 = N.noise(r, 1., 2, .5, (760. * coarse, 24., 1.)), N.noise(r, 1., 2, .5, (24., 760. * coarse, 1.)); slub = N.math('ADD', s1, s2); raw = fac(N, 'raw')
    c = N.mix(N.step(big, .32, .70), col, times(col, dark)); c = N.mix(N.step(slub, .78, 1.2, 0., .40), c, times(col, .55)); c = N.mix(N.step(fib, .40, .72, 0., .45 if wool else .2), c, times(col, 1.45 if wool else 1.2))
    if stripes: q = N.math('FRACT', N.math('DIVIDE', N.xyz(N.attr('cloth'))[0], stripes[1])); c = N.mix(N.math('MULTIPLY', N.step(N.math('ABSOLUTE', N.math('SUBTRACT', q, .5)), .09, .05), .55), c, stripes[0])
    for b in border or []: c = N.mix(N.math('MULTIPLY', N.step(raw, b[1] - .0012, b[1] + .0012), N.step(raw, b[2] + .0012, b[2] - .0012)), c, b[0])
    h = N.math('ADD', N.math('MULTIPLY', slub, .5), N.math('MULTIPLY', mid, 1.2 if wool else .8)); h = N.math('ADD', h, N.math('MULTIPLY', fib, .45 if wool else .15))
    if patch:
        x, y, z = N.xyz(N.attr('cloth')); w = N.math('MULTIPLY', N.math('SUBTRACT', mid, .5), .012); dx = N.math('SUBTRACT', N.math('ABSOLUTE', N.math('SUBTRACT', x, patch[0])), patch[2]); dz = N.math('SUBTRACT', N.math('ABSOLUTE', N.math('SUBTRACT', y, patch[1])), patch[3]); d = N.math('ADD', N.math('MAXIMUM', dx, dz), w); on = N.math('MULTIPLY', N.step(d, .001, -.001), N.step(fac(N, 'side'), 1.6, 1.4)); c = N.mix(on, c, N.mix(N.step(slub, .8, 1.2), patch[4], times(patch[4], .7))); along = N.math('ADD', x, y); st = N.math('MULTIPLY', N.math('MULTIPLY', N.step(d, -.009, -.007), N.step(d, -.004, -.006)), N.step(N.math('SINE', N.math('MULTIPLY', along, 700.)), .0, .35)); c = N.mix(N.math('MULTIPLY', st, N.step(fac(N, 'side'), 1.6, 1.4)), c, srgb(196, 186, 160)); h = N.math('ADD', h, N.math('MULTIPLY', on, 1.1))
    c = N.mix(N.step(N.noise(r, 8., 6, .7), .55, .74, 0., dirt), c, grime); c = N.mix(N.math('MULTIPLY', N.step(raw, .035, 0., 0., dirt), N.step(mid, .3, .6)), c, grime); c = N.mix(N.step(raw, .0065, .0055, 0., 1. - edge), c, times(col, .35)); h = N.math('ADD', h, N.step(raw, .010, .008, 0., .8))
    b = N.bsdf(c, .92, 0., N.bump(h, .0016 if wool else .0009, .8), Specular_IOR_Level=.15, Sheen_Weight=.28 if wool else .10, Sheen_Roughness=.45, Sheen_Tint=times(col, 2.2))
    if thin:
        t = N.new('ShaderNodeBsdfTranslucent'); N.put(t.inputs[0], c); x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = thin; N.t.links.new(b.outputs[0], x.inputs[1]); N.t.links.new(t.outputs[0], x.inputs[2]); N.out(x)
    else: N.out(b)
    return m


def knitted(name, col, rib=.032, sw=.0066, sh=.0050, all_rib=False):
    """hand-knitted pullover: rows of little V, ribs near the hem"""
    m, N = new(name)
    if N is None: return m
    r = place(N); x, y, z = N.xyz(N.attr('cloth')); mid, big = N.noise(r, 23., 5, .6), N.noise(r, 5., 6, .62); wob = N.math('MULTIPLY', N.math('SUBTRACT', N.noise(r, 60., 3, .5), .5), .0022); xx = N.math('DIVIDE', N.math('ADD', x, wob), sw); u = N.math('ABSOLUTE', N.math('SUBTRACT', N.math('FRACT', xx), .5)); v = N.math('FRACT', N.math('ADD', N.math('DIVIDE', N.math('ADD', y, wob), sh), N.math('MULTIPLY', u, -1.7))); a = N.math('SUBTRACT', 1., N.math('POWER', N.math('ABSOLUTE', N.math('SUBTRACT', N.math('MULTIPLY', v, 2.), 1.)), 2.)); b_ = N.math('SUBTRACT', 1., N.math('POWER', N.math('ABSOLUTE', N.math('SUBTRACT', N.math('MULTIPLY', u, 4.), 1.)), 2.)); st = N.math('MULTIPLY', a, b_)
    ribs = N.step(N.math('SINE', N.math('MULTIPLY', xx, math.pi / 2)), -.35, .35); on = 1. if all_rib else N.step(fac(N, 'raw'), rib + .002, rib - .002); h = N.math('ADD', N.math('MULTIPLY', st, .55), N.math('MULTIPLY', N.math('MULTIPLY', ribs, on), 1.)); fib = N.noise(r, 300., 4, .7)
    c = N.mix(N.step(big, .32, .72), col, times(col, .70)); c = N.mix(N.step(mid, .4, .75, 0., .35), c, times(col, 1.35)); c = N.mix(N.step(h, .45, .02, 0., .72), c, times(col, .30)); c = N.mix(N.step(fib, .45, .75, 0., .35), c, times(col, 1.6)); c = N.mix(N.step(N.noise(r, 8., 6, .7), .58, .76, 0., .3), c, srgb(74, 64, 48)); h = N.math('ADD', h, N.math('MULTIPLY', fib, .25))
    N.out(N.bsdf(c, .94, 0., N.bump(h, .0021, 1.), Specular_IOR_Level=.12, Sheen_Weight=.35, Sheen_Roughness=.4, Sheen_Tint=times(col, 2.4))); return m


def skin(name, img, mul, sat, rough=.5, uneven=.3):
    m, N = new(name)
    if N is None: return m
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img, check_existing=True); t.image.pack() if not t.image.packed_file else 0; N.put(t.inputs[0], N.new('ShaderNodeUVMap', uv_map='uv').outputs[0]); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; N.put(hs.inputs['Color'], t.outputs[0]); q = N.new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); q.inputs[0].default_value = 1.; N.put(q.inputs[6], hs.outputs[0]); q.inputs[7].default_value = (*mul, 1); c = q.outputs[2]
    r = N.attr('rest'); n, f = N.noise(r, 55., 5, .6), N.noise(r, 420., 4, .65); q = N.new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); N.put(q.inputs[0], N.step(n, .38, .72, 0., uneven)); N.put(q.inputs[6], c); q.inputs[7].default_value = (.80, .62, .52, 1); b = N.bsdf(q.outputs[2], N.step(n, .3, .7, rough + .07, rough - .05), 0., N.bump(N.math('ADD', f, N.math('MULTIPLY', n, 1.6)), .00045, .8), Specular_IOR_Level=.4, Subsurface_Weight=.14, Subsurface_Scale=.006); b.inputs['Subsurface Radius'].default_value = (1., .36, .18); N.out(b); return m


def eye(name, iris):
    m, N = new(name)
    if N is None: return m
    a = fac(N, 'iris'); st = N.noise(N.attr('eyeco'), 9., 4, .7); i = N.mix(N.step(st, .35, .68), times(iris, .55), times(iris, 1.9)); i = N.mix(N.step(a, 17., 21., 0., .85), i, times(iris, .2)); c = N.mix(N.step(a, 20.2, 22.2), i, (.42, .38, .34, 1)); c = N.mix(N.step(a, 8.5, 9.5), (.002, .002, .002, 1), c); N.out(N.bsdf(c, .3, 0., None, Coat_Weight=1., Coat_Roughness=.03)); return m


def hair(name, col, tip, rough=.42):
    m, N = new(name)
    if N is None: return m
    h = N.new('ShaderNodeHairInfo'); c = N.mix(N.step(h.outputs['Intercept'], .35, 1.), col, tip); k = N.step(h.outputs['Random'], 0., 1., .55, 1.45); q = N.new('ShaderNodeVectorMath', operation='SCALE'); N.put(q.inputs[0], c); N.put(q.inputs['Scale'], k); N.out(N.bsdf(q.outputs[0], rough, 0., None, Specular_IOR_Level=.4)); return m


def leather(name, col):
    m, N = new(name)
    if N is None: return m
    r = N.attr('rest'); big, mid, fine = N.noise(r, 14., 6, .65), N.noise(r, 60., 6, .65), N.noise(r, 380., 4, .6); z = N.xyz(r)[2]; so = fac(N, 'sole'); c = N.mix(N.step(big, .3, .7), col, times(col, .5)); c = N.mix(N.step(mid, .52, .70, 0., .55), c, times(col, 1.8)); c = N.mix(N.step(z, .045, .008, 0., .35), c, srgb(120, 104, 84)); c = N.mix(so, c, N.mix(big, srgb(58, 46, 36), srgb(92, 78, 62))); N.out(N.bsdf(c, N.step(mid, .3, .7, .52, .75), 0., N.bump(N.math('ADD', N.math('MULTIPLY', fine, .4), mid), .0011, .8), Specular_IOR_Level=.35)); return m


def hemp(name, col=srgb(134, 126, 110)):
    m, N = new(name)
    if N is None: return m
    g = N.new('ShaderNodeTexCoord').outputs['Object']; c = N.mix(N.step(N.noise(g, 30., 5, .6), .3, .7), col, times(col, .55)); N.out(N.bsdf(c, .9, 0., None, Specular_IOR_Level=.15)); return m


def wood(name, col=srgb(118, 106, 90)):
    m, N = new(name)
    if N is None: return m
    g = N.attr('grain'); a, b = N.noise(g, 1., 5, .65, (190., 190., 5.)), N.noise(g, 1., 4, .6, (700., 700., 12.)); c = N.mix(N.step(a, .3, .7), col, times(col, .42)); c = N.mix(N.step(b, .5, .72, 0., .6), c, times(col, .28)); N.out(N.bsdf(c, .85, 0., N.bump(N.math('ADD', a, N.math('MULTIPLY', b, .7)), .0022, .9), Specular_IOR_Level=.2)); return m


def iron(name):
    m, N = new(name)
    if N is None: return m
    g = N.new('ShaderNodeTexCoord').outputs['Object']; a = N.noise(g, 45., 6, .65); c = N.mix(N.step(a, .42, .62), srgb(62, 60, 58), srgb(92, 66, 46)); N.out(N.bsdf(c, N.step(a, .4, .65, .45, .85), N.step(a, .6, .42, 0., .85), N.bump(a, .001, .7))); return m


# ---------------------------------------------------------------- things
def mesh(name, v, f, mat, col, luv=None, sub=0, thick=0., **attrs):
    me = bpy.data.meshes.new(name); f = np.asarray(f, np.int32); v = np.asarray(v, 'f4'); k = f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    if k == 4 and (f[:, 3] == f[:, 2]).any(): tri = f[:, 3] == f[:, 2]; n = np.where(tri, 3, 4); start = np.r_[0, np.cumsum(n)[:-1]]; keep = np.ones(f.size, bool); keep[3::4] = ~tri; loops = f.ravel()[keep]
    else: start = np.arange(len(f)) * k; loops = f.ravel(); keep = np.ones(f.size, bool)
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops.astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', start.astype(np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    if luv is not None: u = me.uv_layers.new(name='uv'); u.data.foreach_set('uv', np.asarray(luv, 'f4')[keep].ravel())
    for n, x in attrs.items():
        x = np.asarray(x, 'f4')
        if x.ndim == 2: x = np.c_[x, np.zeros((len(x), 3 - x.shape[1]), 'f4')].astype('f4'); me.attributes.new(n, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', x.ravel())
        else: me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', x)
    me.materials.append(mat); me.validate(); o = bpy.data.objects.new(name, me); col.objects.link(o)
    if thick: q = o.modifiers.new('thick', 'SOLIDIFY'); q.thickness = thick; q.offset = -1.; q.use_even_offset = False
    if sub: q = o.modifiers.new('fine', 'SUBSURF'); q.levels = q.render_levels = sub; q.use_limit_surface = False
    return o


def strands(name, P, rad, mat, col):
    """hair curves with the same number of points each"""
    n, k = P.shape[:2]; cu = bpy.data.hair_curves.new(name); cu.add_curves([k] * n); cu.points.foreach_set('position', np.asarray(P, 'f4').ravel()); r = np.linspace(rad[0], rad[1], k, dtype='f4'); cu.points.foreach_set('radius', np.tile(r, n)); cu.materials.append(mat); o = bpy.data.objects.new(name, cu); col.objects.link(o); return o


def lathe_z(name, c, prof, mat, col, seg=40):
    a = np.arange(seg) * 2 * np.pi / seg; V = np.array([[c[0] + r * math.cos(t), c[1] + r * math.sin(t), c[2] + z] for r, z in prof for t in a]); k = len(prof); i = np.arange(k * seg).reshape(k, seg); F = np.stack([i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]], 2).reshape(-1, 4); return mesh(name, V, F, mat, col)


def rod(name, p, q, r, mat, col, seg=14, bend=0., rough=0., seed=1):
    p, q = np.asarray(p, float), np.asarray(q, float); d = (q - p) / np.linalg.norm(q - p); e = np.cross(d, [0, 0, 1.]) if abs(d[2]) < .9 else np.cross(d, [1., 0, 0]); e /= np.linalg.norm(e); f = np.cross(d, e); L = np.linalg.norm(q - p); n = max(8, int(L / .012)); t = np.linspace(0, 1, n); a = np.arange(seg) * 2 * np.pi / seg; g = np.random.default_rng(seed); ph = g.uniform(0, 6, 4)
    R = r * (1 + rough * (np.sin(3 * a[None] + 9 * t[:, None] + ph[0]) + .6 * np.sin(5 * a[None] - 23 * t[:, None] + ph[1]))); R[0] *= .82; R[-1] *= .82; c = p + (q - p) * t[:, None] + e * (bend * np.sin(np.pi * t))[:, None]; V = c[:, None] + (e * np.cos(a)[:, None] + f * np.sin(a)[:, None])[None] * R[..., None]; V = np.concatenate([V.reshape(-1, 3), [c[0]], [c[-1]]]); i = np.arange(n * seg).reshape(n, seg); F = np.stack([i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]], 2).reshape(-1, 4); F = np.concatenate([F, [[n * seg, (j + 1) % seg, j, j] for j in range(seg)], [[n * seg + 1, (n - 1) * seg + j, (n - 1) * seg + (j + 1) % seg, (n - 1) * seg + (j + 1) % seg] for j in range(seg)]]); gr = np.concatenate([np.stack([R * np.cos(a)[None], R * np.sin(a)[None], np.repeat((t * L)[:, None], seg, 1)], 2).reshape(-1, 3), [[0, 0, 0]], [[0, 0, L]]]); return mesh(name, V, F, mat, col, grain=gr)


def fairlead(z, col):
    """the hauling end of the line: rope, the small wheel on a pole at the corner post, the coil on the rail"""
    h = hemp('people_rope'); paths = [z[k] for k in z.files if k.startswith('rope_') and k.endswith('_path')]; sock.curves('PEOPLE_rope', sock.plies([np.asarray(p, float) for p in paths], .0021, .030, 3), .00235, h, col) if paths else 0
    c = z['rope_wheel']; ir, wo = iron('people_iron'), wood('people_wood'); lathe_z('PEOPLE_wheel', c, [(0., .016), (.018, .016), (.020, .011), (.052, .009), (.0635, .013), (.0655, .011), (.0565, .0035), (.0562, -.0035), (.0655, -.011), (.0635, -.013), (.052, -.009), (.020, -.011), (.018, -.016), (0., -.016)], ir, col, 56)
    top, bot = c + [0, 0, .024], c - [0, 0, .024]; rod('PEOPLE_axle', bot - [0, 0, .012], top + [0, 0, .012], .0075, ir, col, 12); d = np.array([12.70, -1.60, 8.66]) - c; d = d / np.linalg.norm(d); a = c + d * .105
    for n, p in (('a', top), ('b', bot)): rod('PEOPLE_strap_' + n, p - d * .012, a + (p - c) * .6 + d * .05, .0062, ir, col, 8)
    e = np.array([12.70, -1.60, 8.66]) + d * .16; rod('PEOPLE_pole', a - d * .02, e, .021, wo, col, 18, bend=.006, rough=.035)
    w = []; g = np.random.default_rng(3); m = np.array([12.70, -1.585, 8.655]); u = d; v = np.cross(u, [0, 0, 1.]); v /= np.linalg.norm(v); n = np.cross(u, v)                                         # lashing: crosswise round pole and post
    for sg in (1, -1):
        for j in range(5): t = np.linspace(0, 2 * np.pi, 70); o = (j - 2) * .0092; ax = np.array([0, 0, 1.]) * .72 + sg * u * .62; ax /= np.linalg.norm(ax); p = np.cross(ax, [0, 1., 0]); p /= np.linalg.norm(p); q = np.cross(ax, p); w.append(m + p * (np.cos(t) * .068)[:, None] + q * (np.sin(t) * .072)[:, None] + ax * (o + .0012 * np.sin(3 * t + j))[:, None] + [0, -.004, 0])
    sock.curves('PEOPLE_lashing', sock.plies(w, .0021, .028, 3), .0024, h, col)


LOOK = {}


def looks():
    if LOOK: return LOOK
    linen = srgb(186, 176, 154); wool_ = srgb(106, 100, 86); L = LOOK
    L.update(blouse=fabric('people_blouse', srgb(124, 138, 152), dirt=.18, stripes=(srgb(168, 176, 180), .011), thin=.12), skirt=fabric('people_skirt', srgb(80, 80, 84), wool=True, dirt=.26, dark=.7, border=[(srgb(96, 94, 92), .030, .036)]), apron=fabric('people_apron', linen, dirt=.42, thin=.15), shawl=fabric('people_shawl', wool_, wool=True, dirt=.12, dark=.72, coarse=.6, border=[(srgb(160, 152, 132), .030, .038), (srgb(62, 64, 60), .046, .072), (srgb(160, 152, 132), .080, .085)]), scarf=fabric('people_scarf', srgb(206, 200, 186), dirt=.05, thin=.18, border=[(srgb(120, 130, 142), .016, .019), (srgb(120, 130, 142), .023, .0245)]),
             stocking=fabric('people_stocking', srgb(78, 75, 72), wool=True, dirt=.2), trousers=fabric('people_trousers', srgb(94, 82, 68), wool=True, dirt=.35, patch=(.105, .335, .040, .046, srgb(126, 116, 92))), pullover=knitted('people_pullover', srgb(120, 123, 108)), rib=knitted('people_rib', srgb(120, 123, 108), all_rib=True), boot=leather('people_boot', srgb(58, 49, 42)), lace=hemp('people_lace', srgb(58, 50, 42)), fringe=hair('people_fringe', wool_, times(wool_, 1.25), .9),
             skin_w=skin('people_skin_woman', ROOT + '/tex/skin_woman.png', (.74, .68, .63), .66, .55, .55), skin_c=skin('people_skin_child', ROOT + '/tex/skin_child.png', (.84, .78, .73), .72, .50, .25), eye_w=eye('people_eye_woman', srgb(96, 112, 120)), eye_c=eye('people_eye_child', srgb(92, 74, 48)), hair_w=hair('people_hair_woman', srgb(150, 148, 144), srgb(176, 174, 168)), hair_c=hair('people_hair_child', srgb(66, 55, 45), srgb(100, 86, 70)), brow_c=hair('people_brow_child', srgb(72, 56, 42), srgb(90, 72, 54)), lash=hair('people_lash', srgb(40, 34, 30), srgb(50, 42, 36))); return L


def build(moment='haul', data=None):
    """makes the collection of one moment and links it into the scene"""
    z = np.load(data or f'{ROOT}/data_{moment}.npz'); name = 'PEOPLE' if moment == 'haul' else 'PEOPLE_' + moment; C = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(C); L = looks(); K = {}
    for who in ('woman', 'child'): K[who] = bpy.data.collections.new(f'{name}_{who}'); C.children.link(K[who])
    put = lambda w, n, mat, sub=1, thick=0.: mesh(f'{name}_{w}_{n}', z[f'{w}_{n}_v'], z[f'{w}_{n}_f'], mat, K[w], luv=z[f'{w}_{n}_luv'] if f'{w}_{n}_luv' in z.files else None, sub=sub, thick=thick, **{t: z[f'{w}_{n}_{s}'] for s, t in (('uv', 'cloth'), ('raw', 'raw'), ('side', 'side'), ('rest', 'rest'), ('sole', 'sole'), ('iris', 'iris'), ('eyeco', 'eyeco')) if f'{w}_{n}_{s}' in z.files}); fur = lambda w, n, mat: strands(f'{name}_{w}_{n}', z[f'{w}_{n}_hair'], z[f'{w}_{n}_rad'], mat, K[w])
    put('woman', 'skin', L['skin_w']); put('child', 'skin', L['skin_c']); put('woman', 'eyes', L['eye_w']); put('child', 'eyes', L['eye_c']); put('woman', 'stocking', L['stocking'])
    for n, t in (('blouse', .0012), ('skirt', .0024), ('apron', .0012), ('shawl', .0024), ('scarf', .0011)): put('woman', n, L[n], 1, t)
    for n, m in (('roll_l', 'blouse'), ('roll_r', 'blouse'), ('band', 'apron'), ('knot', 'scarf'), ('knot2', 'shawl'), ('boot_l', 'boot'), ('boot_r', 'boot')): put('woman', n, L[m])
    for n, m in (('fringe', 'fringe'), ('hair', 'hair_w'), ('brow', 'hair_w'), ('lash', 'lash'), ('lace_l', 'lace'), ('lace_r', 'lace')): fur('woman', n, L[m])
    put('child', 'trousers', L['trousers'], 1, .0020); put('child', 'pullover', L['pullover'], 1, .0028)
    for n in ('roll_l', 'roll_r', 'collar'): put('child', n, L['rib'])
    for n, m in (('hair', 'hair_c'), ('brow', 'brow_c'), ('lash', 'lash')): fur('child', n, L[m])
    c0, r0 = sock.COLS, sock.ROWS; sock.COLS, sock.ROWS = 28, 74                       # smaller than its twin on the line: worn, slipped down
    try: sock.knit(z['child_sock_G'].reshape(-1, 3), f'{name}_child_sock', 0., 30000, K['child'])
    finally: sock.COLS, sock.ROWS = c0, r0
    if moment == 'haul': R = bpy.data.collections.new(name + '_rope'); C.children.link(R); fairlead(z, R)
    return C


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); build('haul'); build('home') if os.path.exists(ROOT + '/data_home.npz') else 0; dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for C in bpy.context.scene.collection.children:
        t = 0
        for o in C.all_objects:
            if o.type == 'MESH': e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); t += len(m.loop_triangles); e.to_mesh_clear()
        print(C.name, 'triangles %.2f M' % (t / 1e6), 'hair and yarn points %.2f M' % (sum(len(o.data.points) for o in C.all_objects if o.type == 'CURVES') / 1e6))
    for l in bpy.context.view_layer.layer_collection.children: l.exclude = l.name != 'PEOPLE'                                # only 'haul' is on; PEOPLE_home: switch it on in the outliner, or append it
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/people.blend', compress=True); print('saved %.0f MB' % (os.path.getsize(ROOT + '/people.blend') / 1e6))
