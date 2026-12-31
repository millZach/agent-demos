"""Builds the scene in Blender and draws it.
blender -b --factory-startup --python-exit-code 1 --python src/scene.py -- tag=_t w=1280 spp=64 out=out/look/a [save=file.blend] [x=..] [crop=x0,x1,y0,y1]
Moving pictures, prepared by filmprep.py:  ... -- film=<movement> w=2560 spp=128 [from=1] [to=301] [every=1] [pick=1,40,90] [stop=540]     writes out/film_<movement>/e_0001.exr ..., skips what is there, stops after so many seconds"""
import glob, math, os, sys, time
import bpy, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import *
from sky import equirect, sky, dome
import packed

kv = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}; g = lambda k, d: type(d)(kv.get(k, d)); t0 = time.time()
LOOKS = {'band': dict(scour=1., crumbs=.18, rockpale=1.3, dense=.68, bandlight=3400., ledge=.50, faces=1., star=.56, elev=9., sun=3.4, sunsilk=2.2, az=-60., fill=.50, through=.46, open=.72, openfar=.72, slant0=1.25, hem=.85, sew=.34, double=.62, sheen=.12, press=.20, slub=.14, lines=.04, gloss=.46, pitch_w=.34, holes=.16),
         'lake': dict(satin=.13, shine=.12, damp=.08, afloat=.2, daybody=.10, daymirror=1.1, sheen=.14, gloss=.46, open=.36, openfar=.66, pitch_w=.26, holes=.14, slub=.65, hem=5., sew=.65, slant0=1.5, sunsilk=7., gild=.7, fill=.60),
         'race': dict(scour=1., crumbs=.18, rockpale=1.3, ledge=.50, faces=1., star=.46, open=.50, openfar=.68, pitch_w=.34, holes=.14, slub=.5, hem=3.6, sew=.6, sewn=.5, slant0=1.5, fill=.80, fillwarm=.6),
         'moon': dict(ledge=.50, faces=1., patchy=7., star=.34, amb=3.7, lampsnow=6., window=15.),
         'village': dict(fillwarm=1., fill=.95, open=.58, openfar=.68, pitch_w=.13, holes=.12, slub=.5, hem=3.2, sew=.5, sewn=.42, slant0=1.45, lampsnow=2.2)}; [kv.setdefault(k, v) for k, v in LOOKS.get(SHOT, {}).items()]      # what differs from the first still
HIGH = SHOT in ('band', 'moon', 'race')          # up on the summit: broken rock with small ledges, swept by the wind
FILM = kv.get('film'); [kv.setdefault(k, v) for k, v in (dict(ripple=.4, calm=.05, inlake=8., lakeglow=.12) if SHOT == 'ridge' else dict(inlake=2.7, inclose=.6, lakeglow=.03, ruffle=.05) if SHOT == 'lake' else dict(inlake=1.)).items() if FILM]; B = f'{DATA}/film_{FILM}' if FILM else f"{DATA}/build{kv.get('tag', TAG)}"; W = g('w', 1280); say = lambda *a: print('[scene]', *a, f'{time.time()-t0:.1f} s', flush=True)
for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras): [c.remove(o) for o in list(c)]
S = bpy.context.scene


# ---------- small helpers for materials ----------
class Tree:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial'); s.geo = s.t.nodes.new('ShaderNodeNewGeometry')
    def put(s, sock, v): s.t.links.new(v, sock) if isinstance(v, bpy.types.NodeSocket) else setattr(sock, 'default_value', v)
    def n(s, kind, inp=None, out=0, **kw):
        o = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(o, k, v)
        for k, v in (inp or {}).items(): s.put(o.inputs[k], v)
        return o.outputs[out]
    def m(s, op, a, b=0., c=0.): return s.n('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op)
    def add(s, a, b): return s.m('ADD', a, b)
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def step(s, v, lo, hi, a=0., b=1.): return s.n('ShaderNodeMapRange', {0: v, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type='SMOOTHSTEP')
    def mix(s, f, a, b, blend='MIX'):
        o = s.t.nodes.new('ShaderNodeMix'); o.data_type = 'RGBA'; o.blend_type = blend; s.put(o.inputs[0], f); s.put(o.inputs[6], a if isinstance(a, bpy.types.NodeSocket) else (*a, 1)); s.put(o.inputs[7], b if isinstance(b, bpy.types.NodeSocket) else (*b, 1)); return o.outputs[2]
    def attr(s, name): return s.n('ShaderNodeAttribute', out=2, attribute_name=name, attribute_type='GEOMETRY')
    def noise(s, size, detail=4., rough=.55, vec=None, distort=0.): return s.n('ShaderNodeTexNoise', {'Vector': s.geo.outputs['Position'] if vec is None else vec, 'Scale': 1. / size, 'Detail': detail, 'Roughness': rough, 'Distortion': distort})
    def bump(s, h, dist, strength=1., normal=None):
        i = {'Height': h, 'Distance': dist, 'Strength': strength}
        if normal is not None: i['Normal'] = normal
        return s.n('ShaderNodeBump', i)
    def shmix(s, f, a, b): return s.n('ShaderNodeMixShader', {0: f, 1: a, 2: b})
    def shadd(s, a, b): return s.n('ShaderNodeAddShader', {0: a, 1: b})


def faces(T, base, sizes=((4.2, .60), (1.5, .46), (.5, .30))):
    """Rock does not weather smooth like clay, it breaks: every piece, from boulder to fist, gets a tilt of its own."""
    pos = T.geo.outputs['Position']; vec = lambda op, a, b, **k: T.n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op, **k)
    for size, tilt in sizes:
        bent = vec('MULTIPLY_ADD', T.n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': .8 / size, 'Detail': 3.}, out=1), (size * 1.1,) * 3); T.put(bent.node.inputs[2], T.n('ShaderNodeMapping', {0: pos, 2: (.30, -.22, .5), 3: (1., 1., .58)}))
        piece = T.n('ShaderNodeTexVoronoi', {'Vector': bent, 'Scale': 1. / size}, out=1); lean = vec('MULTIPLY', vec('SUBTRACT', piece, (.5, .5, .5)), (tilt * g('faces', 1.),) * 3); base = vec('NORMALIZE', vec('ADD', base, lean), (0., 0., 0.))
    return base


def pale(T, col): k = g('rockpale', 1.); return col if k == 1 else T.mix(1., col, (k,) * 3, 'MULTIPLY')          # a lighter stone, so that its shape can still be read at night


SHOOT = np.load(f'{B}/film.npz') if FILM else None; HAIR = 1e-4


def above(T):
    """Is there silk straight above this spot in this picture? Fine around the ridge, coarser everywhere else."""
    pos = T.geo.outputs['Position']; vec = lambda op, a, b: T.n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op); at = []
    for stem, (x0, y0, sx, sy) in (('near', [float(v) for v in SHOOT['near'][:4]]), ('mid', LEVELS['mid'][:4])):
        im = bpy.data.images.get(stem)
        if im is None: im = bpy.data.images.load(f'{B}/{stem}_0001.png'); im.name = stem; im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Non-Color'
        tx = T.t.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.extension = 'EXTEND'; u = tx.image_user; u.frame_start, u.frame_offset, u.frame_duration, u.use_auto_refresh = 1, 0, len(SHOOT['files']), True; uv = vec('MULTIPLY', vec('SUBTRACT', pos, (x0, y0, 0.)), (1 / sx, 1 / sy, 0.)); T.put(tx.inputs[0], uv); at.append((uv, tx.outputs[0]))
    e = T.t.nodes.new('ShaderNodeSeparateXYZ'); T.put(e.inputs[0], at[0][0]); inside = T.mul(T.m('COMPARE', e.outputs[0], .5, .498), T.m('COMPARE', e.outputs[1], .5, .498)); return T.n('ShaderNodeMix', {0: inside, 2: at[1][1], 3: at[0][1]})


def solid(T, day):
    """The changing land is there twice, by day and, a hair nearer to the camera, by night. A look from the camera meets the night first and stops there, unless it has come through the silk: so the edge of the light and the hem are one line in every picture. All other light asks whether there is silk above."""
    lp = T.t.nodes.new('ShaderNodeLightPath').outputs; front = T.sub(1., T.geo.outputs['Backfacing']); up = above(T)
    if day: T.mat.use_transparent_shadow = False; return T.m('MAXIMUM', lp['Is Camera Ray'], T.mul(up, front))
    return T.n('ShaderNodeMix', {0: lp['Is Camera Ray'], 2: T.mul(T.sub(1., up), front), 3: T.m('LESS_THAN', lp['Transparent Depth'], .5)})


def ground(name, day, twin=False):
    """Snow where it can lie, broken rock where it cannot, forest floor, and the lake."""
    T = Tree(name); pos = T.geo.outputs['Position']; true = T.geo.outputs['True Normal']; dist = T.n('ShaderNodeCameraData', out=2); far = T.step(dist, 900., 5000.)
    n2, n3 = T.noise(5., 6., .62), T.noise(150., 4.); close = SHOT in ('village', 'lake'); away = T.step(dist, *((260., 1100.) if close else (1300., 3000.))); broken = T.noise(80., 11., .64)          # far off, broken edges and layers have to be larger than a point of the picture
    snow = T.step(T.add(T.attr('snow'), T.add(T.mul(T.sub(n2, .5), .75), T.add(T.mul(T.mul(T.sub(broken, .5), away), 1.9), T.mul(T.mul(T.m('MAXIMUM', T.sub(T.noise(430., 6., .62, None, .5), .47), 0.), away), g('patchy', 0.))))), .36, .64)
    if HIGH: snow = T.mul(snow, T.step(T.n('ShaderNodeSeparateXYZ', {0: T.geo.outputs['Normal']}, out=2), .32, .54))          # seen from close by, snow does not hang on walls
    if g('scour', 0.): snow = T.mul(snow, T.m('MAXIMUM', T.step(T.add(T.noise(3.6, 7., .66, None, .5), T.mul(T.sub(T.noise(.5, 3., .6), .5), .12)), .40, .50), T.step(dist, 330., 520.)))          # the wind has swept the rocks up here, stone looks through
    # rock: layered, stained, cracked. The facets come from the real shape.
    st = T.n('ShaderNodeMapping', {0: pos, 2: (.35, -.28, .4), 3: (.30, .30, 1.)}); r1 = T.noise(8., 9., .64, st, .8); r2 = T.noise(46., 5., .55)
    ramp = T.t.nodes.new('ShaderNodeValToRGB'); layers = T.noise(95., 11., .66, T.n('ShaderNodeMapping', {0: pos, 2: (.30, -.22, .4), 3: (.22, .22, 1.)}), .5); T.put(ramp.inputs[0], T.n('ShaderNodeMix', {0: away, 2: T.add(T.mul(r1, .66), T.mul(r2, .42)), 3: T.add(T.mul(layers, .80), T.mul(broken, .28))})); e = ramp.color_ramp.elements; e[0].position, e[0].color = .36, (.050, .046, .044, 1); e[1].position, e[1].color = .74, (.33, .285, .24, 1); q = e.new(.54); q.color = (.155, .137, .122, 1)
    rockb = T.bump(T.add(r1, T.mul(T.noise(1.7, 6., .68, st), .45)), 2.6, .8, faces(T, true) if HIGH else true); rockb = T.bump(T.noise(34., 6., .6), 20., T.mul(far, .8), rockb); rockb = T.bump(layers, 85., T.mul(away, .9), rockb)
    if close: rockb = T.bump(T.noise(27., 9., .68, st, .6), 17., T.mul(T.step(dist, 140., 520.), .85), rockb)          # walls that stand a few hundred metres away in the shade need relief of their own
    rock = T.n('ShaderNodeBsdfPrincipled', {'Base Color': pale(T, ramp.outputs[0]), 'Roughness': .85, 'Specular IOR Level': .22, 'Normal': rockb})
    drift = T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., .5), 3: (.35, 1., 1.)}); snb = T.bump(T.add(T.noise(3.2, 5., .55, drift), T.add(T.mul(T.noise(16., 5., .55, drift), 2.6), T.mul(T.noise(44., 5., .55), 5.))), .45 if SHOT == 'moon' else .75, T.sub(1., T.mul(far, .7))); snb = T.bump(T.noise(48., 5., .55), 7., T.mul(far, .7), snb); snb = T.bump(T.noise(520., 9., .60, None, .6), 150., T.mul(T.step(dist, 5500., 9500.), .5), snb)
    fo = T.attr('forest'); floor = T.mix(T.mul(fo, T.add(.35, T.mul(far, .5))), T.mix(T.step(n3, .35, .7), (.78, .81, .86), (.86, .875, .90)), T.mix(n2, (.030, .036, .024), (.075, .075, .055)))
    if day and SHOT != 'band': beyond = T.mul(T.step(dist, 5200., 6600.), .8); floor = T.mix(beyond, floor, (.90, .70, .44))
    if day and SHOT == 'band': floor = T.mix(.85, floor, (.90, .68, .40))
    if SHOT == 'village': sole, trod = steps(T); snb = T.bump(T.mul(sole, -1.), g('steps', 1.), 1., snb); floor = T.mix(T.m('MINIMUM', T.add(T.mul(trod, g('trod', .55)), T.mul(T.m('MAXIMUM', sole, 0.), 3.)), .9), floor, T.mix(1., floor, (.60, .63, .70), 'MULTIPLY'))          # packed snow is greyer, and little light falls into a footprint
    sn = T.n('ShaderNodeBsdfPrincipled', {'Base Color': floor, 'Roughness': .58, 'Specular IOR Level': .22, 'Normal': snb}); sh = T.shmix(snow, rock, sn)
    rip = T.bump(T.add(T.noise(2.2, 3., .5, T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., .3), 3: (.5, 1., 1.)})), T.mul(T.noise(19., 3.), 2.)), .05, g('ripple', .7)); wide_ = T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., .12), 3: (.55, 1., 1.)}) if SHOT == 'moon' else None; breeze = T.step(T.noise(300., 4., .55, wide_), .30, .62, .45, 1.) if SHOT == 'moon' else 1.; ruffle = T.bump(T.mul(breeze, T.add(T.noise(13., 3., .55, wide_), T.mul(T.noise(4.6, 2., .5, wide_), .30))), g('ruffle', .72), 1., T.n('ShaderNodeCombineXYZ', {2: 1.})) if SHOT == 'moon' else None; calm = g('calm', .085)          # seen from the summit: one sheet of water, ruffled by the wind, more here and less there
    water = T.n('ShaderNodeBsdfPrincipled', {'Base Color': (.010, .022, .030, 1.), 'Roughness': calm, 'IOR': 1.33, 'Specular IOR Level': .6, **({'Specular Tint': (.70, .85, 1., 1.), 'Normal': ruffle} if SHOT == 'moon' else {'Normal': rip})}); water = T.shadd(water, T.n('ShaderNodeEmission', {'Color': (.16, .36, .90, 1.), 'Strength': g('deep', .03)})) if SHOT == 'moon' else water
    if SHOT == 'ridge' and day and FILM: long_ = T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., -.35), 3: (.22, 1., 1.)}); gleam = T.mul(T.add(.62, T.mul(T.sub(T.noise(26., 5., .62, long_, .4), .5), 2.2)), g('lakegold', .46)); water = T.shadd(water, T.n('ShaderNodeEmission', {'Color': (1., .64, .27, 1.), 'Strength': T.m('MAXIMUM', gleam, .05)}))          # under the silk the lake is gold: it mirrors the bright cloth above it. Without this it lay there as a dark hole.
    sh = T.shmix(T.attr('lake'), sh, water)          # under the moon the lake keeps the blue of the night
    if SHOT in ('village', 'moon', 'lake'): sh = T.shadd(sh, T.n('ShaderNodeEmission', {'Color': T.mix(.25, WARM, (1., .74, .42)), 'Strength': T.mul(T.mul(T.attr('glow'), g('lampsnow', 1.5)), T.add(.75, T.mul(n2, .5)))}))
    if twin or day and not FILM: sh = T.shmix(solid(T, day) if twin else strip(T) if SHOT == 'band' else T.attr('day'), T.n('ShaderNodeBsdfTransparent'), sh)
    T.t.links.new(sh, T.out.inputs[0]); T.mat.cycles.emission_sampling = 'NONE'; return T.mat


STEPS = None


def steps(T):
    """Footprints and lanes of the village: how deep in metres, and how trodden."""
    global STEPS; q = np.load(f'{DATA}/village_trod.npz'); a = [float(v) for v in q['area']]
    if STEPS is None: de, tr = q['depth'].astype(np.float32), q['trod'].astype(np.float32) / 255; STEPS = bpy.data.images.new('Where people have walked', de.shape[1], de.shape[0], float_buffer=True, alpha=False); STEPS.colorspace_settings.name = 'Non-Color'; STEPS.pixels.foreach_set(np.dstack([np.clip(de, 0, 1), np.clip(-de, 0, 1), tr, de * 0 + 1]).ravel()); STEPS.pack()
    tx = T.t.nodes.new('ShaderNodeTexImage'); tx.image = STEPS; tx.extension = 'CLIP'; tx.interpolation = 'Cubic'; T.put(tx.inputs[0], T.n('ShaderNodeVectorMath', {0: T.n('ShaderNodeVectorMath', {0: T.geo.outputs['Position'], 1: (a[0], a[1], 0.)}, operation='SUBTRACT'), 1: (1 / a[2], 1 / a[3], 0.)}, operation='MULTIPLY')); e = T.t.nodes.new('ShaderNodeSeparateXYZ'); T.put(e.inputs[0], tx.outputs[0]); return T.sub(e.outputs[0], e.outputs[1]), e.outputs[2]


def strip(T):
    """Daylight under the last band, worked out at every point of the picture: 1 straight below the cloth, 0 beside it."""
    q = np.load(f'{DATA}/strip.npz'); n = len(q['left']); im = bpy.data.images.new('Edges of the band', n, 1, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.stack([q['left'], q['right'], q['left'] * 0, q['left'] * 0 + 1], 1).astype(np.float32).ravel()); im.pack()
    rel = T.n('ShaderNodeVectorMath', {0: T.geo.outputs['Position'], 1: tuple(float(v) for v in q['S'])}, operation='SUBTRACT'); dot = lambda v: T.n('ShaderNodeVectorMath', {0: rel, 1: (float(v[0]), float(v[1]), 0.)}, out=1, operation='DOT_PRODUCT'); N = float(q['N']); s, u = T.add(dot(q['d']), N), dot(q['r'])
    t = T.m('DIVIDE', T.m('LOGARITHM', T.add(1., T.m('DIVIDE', T.m('MAXIMUM', s, 0.), 40.)), math.e), math.log1p((float(q['end']) + N) / 40)); tx = T.t.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.extension = 'EXTEND'; tx.interpolation = 'Linear'; T.put(tx.inputs[0], T.n('ShaderNodeCombineXYZ', {0: t, 1: .5})); e = T.t.nodes.new('ShaderNodeSeparateXYZ'); T.put(e.inputs[0], tx.outputs[0])
    under = T.mul(T.mul(T.mul(T.step(T.sub(u, e.outputs[0]), -.7, .7), T.step(T.sub(e.outputs[1], u), -.7, .7)), T.step(s, 0., .6)), T.step(s, 420., 110.))
    wide = T.add(g('soft', 90.), T.mul(T.m('MINIMUM', T.m('MAXIMUM', s, 0.), 5200.), g('spread', .060))); off = T.m('DIVIDE', T.sub(u, T.mul(T.add(e.outputs[0], e.outputs[1]), .5)), wide); glow = T.mul(T.m('EXPONENT', T.mul(T.mul(off, off), -1.)), T.mul(T.mul(g('glowk', .16), T.step(s, 120., 900.)), T.step(s, 11000., 3500.)))          # high above the land the band only warms it, without an edge
    return T.m('MAXIMUM', under, glow)


def stone(name, day, twin=False, horn=False):
    """The carved ridge: grey-brown rock with lighter broken faces, damp streaks, and snow on every ledge that can hold it. horn: the steep one the silk hangs on, broken into large faces of its own, else it looked as smooth as a road from above."""
    T = Tree(name); pos = T.geo.outputs['Position']; N = T.geo.outputs['Normal'] if horn != 1 else faces(T, T.geo.outputs['Normal'], ((10., .66), (4.2, .56), (1.7, .40))); up = T.attr('up') if horn != 1 and (HIGH or FILM and g('calmrock', 1) and os.path.exists(f'{B}/rock_N_up.npy')) else T.n('ShaderNodeSeparateXYZ', {0: N}, out=2); n1, n2 = T.noise(9., 5., .6), T.noise(1.3, 5., .6)
    st = T.n('ShaderNodeMapping', {0: pos, 2: (.23, -.16, .6), 3: (1., 1., .22)}); streak = T.noise(3.4, 6., .62, st); flat_ = .34 if HIGH else .12; layer = T.noise(5., 5., .6, T.n('ShaderNodeMapping', {0: pos, 2: (.30, -.22, .4), 3: (flat_, flat_, 1.)}))
    ramp = T.t.nodes.new('ShaderNodeValToRGB'); T.put(ramp.inputs[0], T.add(T.mul(streak, .40), T.add(T.mul(layer, .36), T.mul(n1, .32)))); e = ramp.color_ramp.elements; e[0].position, e[0].color = .36, (.060, .055, .052, 1); e[1].position, e[1].color = .72, (.40, .345, .29, 1); q = e.new(.52); q.color = (.185, .163, .145, 1)
    rockb = T.bump(T.add(T.noise(.62, 7., .66), T.mul(T.noise(.11, 3., .6), .22)), g('grit', .16), .8, faces(T, N, ((.55, .26), (.22, .22)))) if HIGH else T.bump(T.add(n2, T.mul(T.noise(.35, 4., .65), .35)), .5, .75, N if horn == 1 else None); rock = T.n('ShaderNodeBsdfPrincipled', {'Base Color': pale(T, ramp.outputs[0]) if not horn else T.mix(1., ramp.outputs[0], (1.35 if horn == 1 else g('spirestone', 1.12),) * 3, 'MULTIPLY'), 'Roughness': .86, 'Specular IOR Level': .22, 'Normal': rockb})
    crumbs = T.mul(T.sub(T.noise(.34, 3., .6), .5), g('crumbs', .30)) if HIGH else 0.; snow = T.step(T.add(T.add(up, crumbs), T.add(T.mul(T.sub(n1, .5), .34), T.mul(T.sub(n2, .5), .22))), g('ledge', .66) - (.06 if horn == 1 else 0.), g('ledge', .66) + (.20 if HIGH else .10)); grain = {} if SHOT == 'ridge' else {'Normal': T.bump(T.add(T.noise(2.4, 5., .58, T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., .5), 3: (.45, 1., 1.)})), T.mul(T.noise(.55, 4., .6), .30)), .42, .85)}; sn = T.n('ShaderNodeBsdfPrincipled', {'Base Color': (.84, .86, .89, 1.), 'Roughness': .6, 'Specular IOR Level': .2, **grain})
    if horn == 2: lean_ = T.n('ShaderNodeVectorMath', {0: T.geo.outputs['Normal'], 1: (-.12, -.62, .55)}, operation='DOT_PRODUCT', out=1); high = T.step(T.n('ShaderNodeSeparateXYZ', {0: pos}, out=2), g('rimelow', 212.), g('rimehigh', 280.)); snow = T.m('MAXIMUM', snow, T.mul(T.mul(high, g('rimed', .50)), T.step(T.add(lean_, T.add(T.mul(T.sub(n1, .5), 1.3), T.mul(T.sub(n2, .5), .9))), g('rime', .30), g('rime', .30) + .30)))          # a breath of rime on the faces towards the wind, only where it stands free: after the slip its tip has to be seen before the dark forest
    if horn == 1:          # rime has grown on it against the wind (from where the camera comes), more towards the tip: bare rock was so dark that nobody saw the tip stand free after the slip
        lean_ = T.n('ShaderNodeVectorMath', {0: T.n('ShaderNodeVectorMath', {0: T.geo.outputs['Normal'], 1: N}, operation='ADD'), 1: (-.10, -.38, .22)}, operation='DOT_PRODUCT', out=1); high = T.step(T.n('ShaderNodeSeparateXYZ', {0: pos}, out=2), g('rimelow', 205.), g('rimehigh', 275.)); snow = T.m('MAXIMUM', snow, T.mul(T.step(T.add(T.add(lean_, T.mul(T.sub(n1, .5), 1.1)), T.add(T.mul(T.sub(n2, .5), 1.5), T.mul(high, .30))), g('rime', .60), g('rime', .60) + .22), g('rimed', .52)))
    sh = T.shmix(snow, rock, sn)          # wind has worked on the snow of the ledges
    if twin or day and not FILM: sh = T.shmix(solid(T, day) if twin else T.attr('day'), T.n('ShaderNodeBsdfTransparent'), sh)
    T.t.links.new(sh, T.out.inputs[0]); T.mat.cycles.emission_sampling = 'NONE'; return T.mat


def needles(day=None):
    """Dark needles, lighter tips, a little old snow on top of the branches. day: which half of a changing tree."""
    T = Tree('Conifer' if day is None else f'Conifer by {"day" if day else "night"}'); rnd = T.n('ShaderNodeObjectInfo', out=5); out_ = T.attr('out'); up = T.n('ShaderNodeSeparateXYZ', {0: T.geo.outputs['Normal']}, out=2)
    col = T.mix(out_, (.012, .017, .010), T.mix(rnd, (.036, .056, .026), (.062, .068, .030))); white = T.mul(T.step(T.m('ABSOLUTE', up), .55, .9), T.step(T.add(T.noise(3.1, 3.), T.mul(rnd, .22)), .47, .62)); col = T.mix(T.mul(white, g('dust', .80)), col, (.74, .77, .82))
    sh = T.shmix(.18, T.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .72, 'Specular IOR Level': .2}), T.n('ShaderNodeBsdfTranslucent', {'Color': col})); sh = sh if day is None else T.shmix(solid(T, day), T.n('ShaderNodeBsdfTransparent'), sh); T.t.links.new(sh, T.out.inputs[0]); return T.mat


def silk():
    """Thin silk: threads that catch the light, gaps you can see through, a doubled hem with stitches."""
    T = Tree('Silk'); back, side, along, fade = (T.attr(k) for k in ('back', 'side', 'along', 'fade')); dist = T.n('ShaderNodeCameraData', out=2); pos = T.geo.outputs['Position']
    near = T.step(dist, 1500., 420.); edge = T.m('MINIMUM', back, side); on = T.step(T.sub(back, side), -2., 2.)     # 0: hem along the ridge, 1: hem that runs off
    run = T.add(T.mul(along, T.sub(1., on)), T.mul(back, on))                                                        # metres along whichever hem is nearer
    HW = g('hem', 4.4); hem = T.step(edge, HW, HW - .5); hem = T.mul(hem, T.step(dist, 900., 300., .22, 1.)) if SHOT == 'band' else hem; lip = T.mul(T.step(edge, 0., .5), T.step(edge, 1.3, .6))
    sw = g('sew', 1.); seam = T.mul(T.step(edge, HW - 1.1 - .35 * sw, HW - 1.1 - .20 * sw), T.step(edge, HW - 1.1 + .35 * sw, HW - 1.1 + .20 * sw)); dash = T.m('PINGPONG', run, 1.05 * sw); stitch = T.mul(T.mul(seam, T.step(dash, .42 * sw, .56 * sw)), g('sewn', 1.))
    if SHOT == 'village': hook = [float(v) for v in np.load(f'{DATA}/village_lights.npz')['hook']]; free = T.step(T.n('ShaderNodeVectorMath', {0: pos, 1: tuple(hook)}, out=1, operation='DISTANCE'), 9., 30.); stitch = T.mul(stitch, free)          # where the weathercock holds it the hem is pulled into one cord: no single stitch to be seen there
    # weave: warp and weft, only where it can be seen
    PI = g('pitch_w', .80); near = near if SHOT == 'ridge' else T.step(T.m('DIVIDE', PI * 2560 * g('lens', CAM['lens']) / 36, dist), 2.7, 4.8); wx, wy = (T.add(.5, T.mul(.5, T.m('COSINE', T.mul(v, 2 * math.pi / PI)))) for v in (along, back)); near = T.mul(near, free) if SHOT == 'village' else near; weave = T.mul(T.sub(T.mul(T.sub(1., wx), T.sub(1., wy)), .25), near);      # the holes between the threads
    thread = lambda a, b, w, l, z: T.noise(1., 2., .5, T.n('ShaderNodeCombineXYZ', {0: T.m('DIVIDE', a, w), 1: T.m('DIVIDE', b, l), 2: z})); slub = T.add(T.mul(T.add(thread(along, back, 2.4, 190., 1.), thread(back, along, 2.0, 130., 5.)), .32), T.mul(T.add(thread(along, back, 9., 700., 9.), thread(back, along, 8., 420., 13.)), .18))
    # creases finer than the net of the cloth carries: they run the way it is pulled, from arm's width at the hem to long swells far off
    crease = lambda w, l, z: T.m('POWER', T.sub(1., T.m('ABSOLUTE', T.mul(T.sub(thread(along, back, w, l, z), .5), 2.6))), 3.); here, there = T.step(edge, 700., 120.), T.step(back, 150., 900.); soak = T.attr('soak') if SHOT == 'lake' else 0.; wet = T.mul(T.attr('wet'), T.m('MINIMUM', T.add(g('damp', .28), T.mul(soak, 1.15)), 1.)) if SHOT == 'lake' else T.attr('wet'); dry = T.sub(1., wet)
    c1, c2, c3, c4 = crease(2.7, 80., 21.), crease(8., 260., 23.), crease(17., 900., 25.), crease(46., 2600., 27.); fine = T.mul(T.add(T.mul(c1, .20), T.mul(c2, .55)), here); broad = T.mul(T.mul(T.add(T.mul(c3, 1.6), T.mul(c4, 4.6)), there), dry); over = T.attr('over') if SHOT == 'lake' else 0.; press = T.bump(T.add(fine, broad), 1., T.mul(g('press', .8), T.sub(1., T.mul(over, g('smooth', .94)))))          # over the water it lies smooth
    # how closed the cloth is: more when seen at a slant, doubled at the hem
    N = T.geo.outputs['Normal']; I = T.geo.outputs['Incoming']; dot = lambda a, b: T.m('ABSOLUTE', T.n('ShaderNodeVectorMath', {0: a, 1: b}, out=1, operation='DOT_PRODUCT'))
    c = T.m('MAXIMUM', dot(N, I), .05); c0 = T.m('MAXIMUM', dot(T.n('ShaderNodeAttribute', out=1, attribute_name='smooth_n', attribute_type='GEOMETRY'), I), .05)
    layers = T.mul(T.m('DIVIDE', c0, c), T.m('MINIMUM', T.m('DIVIDE', 1., c0), T.step(edge, 90., 460., g('slant0', 1.8), g('slant', 1.3)))); layers = T.m('MINIMUM', T.m('MAXIMUM', layers, .35), 9.)
    open_ = T.add(T.add(T.step(edge, 90., 460., g('open', .34), g('openfar', .66)), T.mul(over, g('sheer', .38))), T.add(T.mul(weave, g('holes', .20)), T.mul(T.sub(slub, .5), T.mul(T.mul(g('slub', .75), free if SHOT == 'village' else 1.), T.sub(1., T.mul(over, .6)))))); open_ = T.sub(open_, T.mul(T.add(T.mul(T.mul(c2, here), .10), T.mul(T.mul(T.add(c3, c4), there), g('lines', .15))), dry)); open_ = T.mul(open_, T.sub(1., T.mul(hem, g('double', .72)))); open_ = T.mul(open_, T.sub(1., T.mul(T.step(back, 24., 4.), g('dense', .0)))) if SHOT == 'band' else open_; clear = T.m('POWER', T.m('MAXIMUM', open_, .02), layers); clear = T.mul(clear, T.sub(1., T.mul(stitch, .9)))
    pucker = T.mul(hem, T.noise(1., 2., .5, T.n('ShaderNodeCombineXYZ', {0: T.m('DIVIDE', run, 2.6), 1: T.m('DIVIDE', edge, 7.), 2: 3.})))      # a sewn edge never lies quite flat
    bump = T.bump(T.add(T.mul(weave, -.022), T.add(T.add(T.mul(stitch, .30), T.mul(pucker, 1.1)), T.add(T.mul(lip, .30), T.mul(T.step(edge, HW + .25, HW - .25), .16)))), 1., .8, press)
    col = T.mix(hem, (.95, .80, .555), (.80, .485, .19)); col = T.mix(T.mul(seam, .6), col, (.42, .25, .10)); col = T.mix(stitch, col, (1., .96, .86)); lit = T.mix(.5, col, (1., .80, .50))
    lake_ = None
    if FILM and g('inlake', 5.) != 1.:          # what the water shows of the silk: its lower side gets little light and water mirrors only a quarter of it, so the lake looked like a black hole. The lake sees the silk brighter and more closed than it is.
        lp = T.t.nodes.new('ShaderNodeLightPath').outputs; org = T.n('ShaderNodeVectorMath', {0: T.geo.outputs['Incoming'], 1: T.n('ShaderNodeCombineXYZ', {k: lp['Ray Length'] for k in range(3)}), 2: pos}, operation='MULTIPLY_ADD'); lake_ = T.mul(lp['Is Glossy Ray'], T.m('COMPARE', T.n('ShaderNodeSeparateXYZ', {0: org}, out=2), float(LAKE['z']), 1.5)); gold_ = (1., g('ingold', .84), g('ingold', .84)**3) if SHOT == 'lake' else (1., 1., 1.); k_ = T.n('ShaderNodeCombineXYZ', {k: T.add(1., T.mul(lake_, g('inlake', 5.) * gold_[k] - 1)) for k in range(3)}); col, lit = (T.n('ShaderNodeVectorMath', {0: q, 1: k_}, operation='MULTIPLY') for q in (col, lit)); clear = T.mul(clear, T.sub(1., T.mul(lake_, g('inclose', .75))))
    if SHOT == 'lake': gild = T.mul(T.attr('gilt'), g('gild', .0)); col, lit = T.mix(gild, col, T.mix(1., col, (1., .82, .50), 'MULTIPLY')), T.mix(gild, lit, T.mix(1., lit, (1., .84, .52), 'MULTIPLY'))          # over the water gold comes up through the cloth, where on land it is the white of the snow
    if SHOT == 'lake': col = T.mix(soak, col, T.mix(1., col, (.37, .222, .092), 'MULTIPLY')); lit = T.mix(soak, lit, T.mix(1., lit, (.65, .41, .175), 'MULTIPLY')); col = T.mix(T.mul(stitch, g('thread', .85)), col, (1., .93, .76)); lit = T.mix(T.mul(stitch, g('thread', .85)), lit, (1., .90, .66))          # soaked silk is darker and lets amber light through, the thick thread of the hem stays light
    body = T.shmix(g('through', .46), T.n('ShaderNodeBsdfDiffuse', {'Color': col, 'Roughness': .3, 'Normal': bump}), T.n('ShaderNodeBsdfTranslucent', {'Color': lit, 'Normal': bump}))
    shine = T.n('ShaderNodeBsdfAnisotropic', {'Color': T.mix(soak, (1., .90, .72), (1., .66, .34)) if SHOT == 'lake' else (1., .90, .72, 1.), 'Roughness': T.sub(T.sub(g('gloss', .50), T.mul(over, g('satin', .22))), T.mul(soak, g('soakgloss', .08))), 'Normal': bump})
    fres = T.n('ShaderNodeFresnel', {'IOR': 1.45, 'Normal': bump}); body = T.shmix(T.m('MINIMUM', T.add(T.add(T.add(g('sheen', .11), T.mul(over, g('shine', .20))), T.mul(soak, .10 if SHOT != 'lake' else .04)), T.mul(fres, .5 if SHOT != 'lake' else .34)), .6), body, shine)
    # on the lake the cloth is wet: it darkens and mirrors what stands around it
    flat = T.n('ShaderNodeVectorMath', {0: T.n('ShaderNodeVectorMath', {0: N, 1: (.16, .16, .16)}, operation='MULTIPLY'), 1: (0., 0., .84)}, operation='ADD') if SHOT == 'lake' else None          # the film of water on it lies flatter than the cloth
    rip = T.bump(T.add(T.noise(3.5, 3., .5, T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., .3), 3: (.5, 1., 1.)})), T.mul(T.noise(26., 3.), 2.5)), .009 if SHOT == 'lake' else .022, .7, flat); mir = T.n('ShaderNodeBsdfAnisotropic', {'Color': (1., .80, .50, 1.) if SHOT == 'lake' else (1., .93, .80, 1.), 'Roughness': g('wetgloss', .25) if SHOT == 'lake' else .06, 'Normal': rip}); wetf = T.m('MINIMUM', T.mul(T.n('ShaderNodeFresnel', {'IOR': 1.38, 'Normal': rip}), g('wetshine', .85) if SHOT == 'lake' else 1.5), .92)          # with a mirror as sharp as water the wet hem looked like plastic film
    body = T.shmix(T.mul(wet, T.sub(1., T.mul(stitch, .92))), body, T.shmix(wetf, T.n('ShaderNodeBsdfDiffuse', {'Color': T.mix(soak, (.33, .195, .070) if SHOT == 'lake' else (.40, .28, .135), (.140, .078, .028))}), mir)); clear = T.mul(clear, T.sub(1., T.mul(wet, .62))); clear = T.mul(clear, T.sub(1., T.mul(T.attr('wet'), g('afloat', .0)))) if SHOT == 'lake' else clear; clear = T.mul(clear, T.sub(1., T.mul(soak, .6)))
    clear = T.sub(1., T.mul(T.sub(1., clear), fade)); tint = (1., .925, .76, 1.)
    if FILM and g('plain', 1): tint = T.mix(T.step(T.t.nodes.new('ShaderNodeLightPath').outputs['Transparent Depth'], 1., 4.5), (1., .925, .76), (1., .982, .94))          # three or four layers colour the light, ten do not turn it orange: a gathered bunch far off looked like a pillar of another cloth
    if SHOT == 'ridge' and FILM and os.environ.get('FLY') == 'whole' and g('veil', 1):          # the film begins with what passes for ordinary sunshine: the camera hardly sees the cloth yet, only its light and the soft shadows of its folds. Then it shows, first where it stretches over the horn, from there outwards. The light on the land knows nothing of this.
        sec = T.n('ShaderNodeValue'); sec.node.name = 'film second'; way = T.n('ShaderNodeVectorMath', {0: T.n('ShaderNodeVectorMath', {0: pos, 1: (1., 1., 0.)}, operation='MULTIPLY'), 1: (-70., 558., 0.)}, out=1, operation='DISTANCE'); way = T.m('MINIMUM', way, 900.)
        late = T.step(T.sub(sec, T.m('DIVIDE', way, g('veilpace', 520.))), g('veilfrom', .35), g('veilfrom', .35) + g('veilwide', 1.5)); seen_ = T.add(g('veil0', .07), T.mul(1. - g('veil0', .07), late)); cam_ = T.t.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray']; clear = T.sub(1., T.mul(T.sub(1., clear), T.n('ShaderNodeMix', {0: cam_, 2: 1., 3: seen_}))); tint = T.mix(T.mul(cam_, T.sub(1., T.add(.12, T.mul(.88, late)))), tint, (1., 1., 1.))          # nor does it colour what lies behind it: where it lies double the snow was yellow
    if lake_ is not None: body = T.shadd(body, T.n('ShaderNodeEmission', {'Color': (1., .62, .27, 1.), 'Strength': T.mul(lake_, g('lakeglow', .8))})); T.mat.cycles.emission_sampling = 'NONE'
    if 'show' in kv: T.t.links.new(T.n('ShaderNodeEmission', {'Color': T.n('ShaderNodeCombineXYZ', {0: hem, 1: stitch, 2: T.m('DIVIDE', edge, 50.)})}), T.out.inputs[0]); return T.mat      # to check the hem
    T.t.links.new(T.shmix(clear, body, T.n('ShaderNodeBsdfTransparent', {'Color': tint})), T.out.inputs[0]); return T.mat



WARM = (1., .47, .135)


def houses(name, cut, mask):
    """Materials of the village. cut: None, 'd' (only what lies under the silk) or 'n' (only the rest), decided at every point of the picture."""
    T = Tree(f'House {name}' + (f' {cut}' if cut else '')); pos = T.geo.outputs['Position']; u, v, tone = T.attr('wu'), T.attr('wv'), T.attr('tone'); xy = lambda a, b, c=0.: T.n('ShaderNodeCombineXYZ', {0: a, 1: b, 2: c}); up = T.n('ShaderNodeSeparateXYZ', {0: T.geo.outputs['Normal']}, out=2); P = lambda **k: T.n('ShaderNodeBsdfPrincipled', {a.replace('_', ' '): b for a, b in k.items()}); white = T.n('ShaderNodeTexWhiteNoise', {'W': T.mul(tone, 93.7)}, noise_dimensions='1D'); dusty = T.step(T.add(up, T.mul(T.sub(T.noise(.5, 4.), .5), .5)), .45, .62)
    def boards(width, along, across, dark, light, grey=.35):
        n = T.m('FLOOR', T.m('DIVIDE', across, width)); own = T.n('ShaderNodeTexWhiteNoise', {'W': T.add(n, T.mul(tone, 57.3))}, noise_dimensions='1D'); gap = T.step(T.m('PINGPONG', across, width / 2), .0, .012); grain = T.noise(1., 5., .62, xy(T.mul(along, .9), T.mul(across, 16.), T.mul(own, 40.))); col = T.mix(T.add(T.mul(own, .55), T.mul(grain, .5)), dark, light); col = T.mix(T.mul(T.step(T.noise(1.7, 5., .6), .42, .68), grey), col, (.155, .145, .132)); col = T.mix(gap, (.012, .009, .007), col)
        return P(Base_Color=col, Roughness=.78, Specular_IOR_Level=.25, Normal=T.bump(T.add(T.mul(gap, 1.), T.mul(grain, .22)), .02, .8))
    if name == 'plaster': stain = T.noise(1.6, 6., .62); low = T.step(v, 1.1, .1); col = T.mix(tone, (.60, .52, .41), (.70, .67, .61)); col = T.mix(T.mul(stain, .55), col, (.42, .37, .31)); col = T.mix(T.mul(low, .45), col, (.30, .27, .24)); sh = P(Base_Color=col, Roughness=.92, Specular_IOR_Level=.15, Normal=T.bump(T.noise(.12, 5., .65), .015, .7))
    elif name == 'wood': sh = boards(.19, u, v, (.060, .034, .020), T.mix(tone, (.135, .080, .046), (.20, .118, .066)))
    elif name == 'board': sh = boards(.17, v, u, T.mix(tone, (.10, .058, .032), (.17, .10, .055)), T.mix(tone, (.21, .125, .068), (.30, .19, .105)), .2)
    elif name in ('stone', 'shingle'):
        if name == 'stone': c = T.n('ShaderNodeTexVoronoi', {'Vector': pos, 'Scale': 2.6}, feature='DISTANCE_TO_EDGE'); w = T.n('ShaderNodeTexVoronoi', {'Vector': pos, 'Scale': 2.6}, out=1); joint = T.step(c, .01, .06); col = T.mix(T.n('ShaderNodeSeparateXYZ', {0: w}), (.20, .185, .17), (.36, .335, .30)); col = T.mix(joint, (.42, .39, .35), col); col = T.mix(T.step(tone, .7, .72), col, T.mix(T.noise(.7, 5.), (.30, .275, .245), (.44, .41, .36))); sh = P(Base_Color=col, Roughness=.9, Specular_IOR_Level=.2, Normal=T.bump(T.add(T.mul(joint, .7), T.mul(T.noise(.09, 4.), .3)), .03, .8))
        else: row = T.m('FRACT', T.m('DIVIDE', v, .34)); n = T.m('FLOOR', T.m('DIVIDE', v, .34)); own = T.n('ShaderNodeTexWhiteNoise', {'W': T.add(T.m('FLOOR', T.m('DIVIDE', T.add(u, T.mul(n, .13)), .26)), T.mul(n, 71.))}, noise_dimensions='1D'); col = T.mix(own, (.040, .036, .036), (.085, .078, .078)); col = T.mix(T.step(row, .10, .0), col, (.012, .011, .011)); sh = P(Base_Color=col, Roughness=.62, Specular_IOR_Level=.4, Normal=T.bump(row, .03, .7)); rime = T.mul(T.step(T.noise(1.5, 6., .66), .50, .64), T.step(up, .02, .20)); sh = T.shmix(T.mul(rime, .85), sh, P(Base_Color=(.80, .82, .87, 1.), Roughness=.6))
    elif name == 'snow': sh = P(Base_Color=(.84, .86, .90, 1.), Roughness=.6, Specular_IOR_Level=.22, Normal=T.bump(T.add(T.noise(.55, 5., .55), T.mul(T.noise(3., 3.), 1.6)), .09, .8))
    elif name == 'lit':
        d = T.m('SQRT', T.add(T.m('POWER', T.mul(T.sub(u, .55), 1.3), 2.), T.m('POWER', T.sub(v, .60), 2.))); room = T.add(.62, T.mul(1.15, T.step(d, .62, .04))); cur = T.step(T.m('ABSOLUTE', T.sub(u, .5)), .30, .335); lace = T.step(v, .80, .83); fab = T.add(.62, T.mul(.25, T.m('SINE', T.mul(u, 70.)))); k = T.mul(T.mul(room, T.add(T.mul(cur, T.sub(fab, 1.)), 1.)), T.add(1., T.mul(lace, -.35))); col = T.mix(white, WARM, (1., .60, .24)); see = T.n('ShaderNodeLightPath'); lp = see.node; vis = T.m('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray'])
        sh = T.n('ShaderNodeEmission', {'Color': col, 'Strength': T.mul(T.mul(T.mul(k, tone), g('window', 1.5)), T.add(.06, T.mul(vis, .94)))})
    elif name == 'dark': sh = P(Base_Color=(.012, .014, .018, 1.), Roughness=.07, Specular_IOR_Level=.8)
    elif name == 'paint': r = T.t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; T.put(r.inputs[0], white); e = r.color_ramp.elements; e[0].position, e[0].color = 0., (.030, .085, .050, 1); e[1].position, e[1].color = .34, (.19, .034, .022, 1); q = e.new(.62); q.color = (.120, .066, .036, 1); q = e.new(.84); q.color = (.075, .115, .150, 1); sh = P(Base_Color=T.mix(T.mul(T.noise(.5, 5.), .5), r.outputs[0], (.03, .025, .02)), Roughness=.6)
    elif name == 'iron': sh = P(Base_Color=(.022, .022, .025, 1.), Roughness=.55, Metallic=.5)
    elif name == 'gold': beat = T.add(T.add(T.mul(T.noise(.62, 2.), 1.3), T.mul(T.noise(.16, 3., .5, T.n('ShaderNodeMapping', {0: pos, 3: (1., 1., .42)})), .42)), T.mul(T.noise(.045, 3.), .06)); sh = P(Base_Color=T.mix(T.mul(T.step(T.noise(.30, 5., .62), .46, .66), .7), (.80, .47, .125), (.30, .19, .085)), Roughness=T.add(.30, T.mul(T.noise(.2, 3.), .22)), Metallic=.88, Normal=T.bump(beat, .34, .9))          # beaten copper, gilded long ago
    elif name == 'ice': sh = T.shmix(.45, P(Base_Color=(.70, .80, .92, 1.), Roughness=.12, Specular_IOR_Level=.9), T.n('ShaderNodeBsdfTranslucent', {'Color': (.72, .84, .96, 1.)}))
    else: sh = P(Base_Color=T.mix(T.noise(.8, 4.), (.70, .68, .63), (.52, .50, .46)), Roughness=.6)
    if name in ('wood', 'board', 'stone', 'plaster', 'white', 'paint', 'iron'): sh = T.shmix(T.mul(dusty, .92), sh, P(Base_Color=(.82, .84, .88, 1.), Roughness=.6))        # a little snow stays on everything flat
    if cut: x0, y0, sx, sy, _ = LEVELS['village']; tx = T.t.nodes.new('ShaderNodeTexImage'); tx.image = mask; tx.extension = 'EXTEND'; T.put(tx.inputs[0], T.n('ShaderNodeVectorMath', {0: T.n('ShaderNodeVectorMath', {0: pos, 1: (x0, y0, 0.)}, operation='SUBTRACT'), 1: (1 / sx, 1 / sy, 0.)}, operation='MULTIPLY')); m = T.step(tx.outputs[0], .35, .65); m = m if cut == 'd' else T.sub(1., m); sh = T.shmix(m, T.n('ShaderNodeBsdfTransparent'), sh)
    T.t.links.new(sh, T.out.inputs[0]); T.mat.cycles.emission_sampling = 'NONE'; return T.mat



WAKE = {}


def picture(T, name, a, uv, how='Cubic'):
    """A map of numbers as a texture: rows go up in y."""
    if name not in WAKE: im = bpy.data.images.new(name, a.shape[1], a.shape[0], float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel()); im.pack(); WAKE[name] = im
    t = T.t.nodes.new('ShaderNodeTexImage'); t.image = WAKE[name]; t.interpolation = how; t.extension = 'EXTEND'; T.put(t.inputs[0], uv); e = T.t.nodes.new('ShaderNodeSeparateColor'); T.put(e.inputs[0], t.outputs[0]); return [e.outputs[0], e.outputs[1], e.outputs[2], t.outputs[1]]


def wake(T):
    """The waves behind the hem, worked out at every point of the picture from the moment the silk left that spot (wake.py): crests along the hem, each length travelling at its own pace, dying down. Returns the slope of the water as a normal."""
    q = np.load(f'{B}/wake.npz'); a = [float(v) for v in q['area']]; pos = T.geo.outputs['Position']; vec = lambda op, a_, b_, **k: T.n('ShaderNodeVectorMath', {0: a_, 1: b_}, operation=op, **k); uv = vec('MULTIPLY', vec('SUBTRACT', pos, (a[0], a[1], 0.)), (1 / a[2], 1 / a[3], 0.)); left, much, sx, sy = picture(T, 'When the silk left the water', q['one'], uv); e1, e2, f1, f2 = picture(T, 'Groups of waves', q['two'], uv)
    age = T.sub(now(T), left); on = T.step(age, 0., .035); slope = 0.
    for i, (k, w, amp, tau) in enumerate(q['waves'].tolist()):
        e = (e1, e2, T.mul(e1, e2), e2)[i % 4]; f = (f1, f2, T.add(f1, f2), T.sub(f2, f1))[i % 4]; th = T.add(T.add(T.mul(left, float(q['speed']) * k), T.mul(age, w)), f); slope = T.add(slope, T.mul(T.mul(T.m('COSINE', th), T.m('EXPONENT', T.mul(age, -1. / tau))), T.mul(e, amp)))
    slope = T.mul(slope, T.mul(T.mul(on, much), -1.)); return vec('NORMALIZE', T.n('ShaderNodeCombineXYZ', {0: T.mul(slope, sx), 1: T.mul(slope, sy), 2: 1.}), (0., 0., 0.))


def now(T): v = T.t.nodes.new('ShaderNodeValue'); v.name = 'film second'; return v.outputs[0]


def low(T):
    """1 where the silk hangs close above this spot of water: there the water keeps its gold, also for a look under the lifted hem."""
    im = bpy.data.images.get('low')
    if im is None: im = bpy.data.images.load(f'{B}/gold_0001.png' if os.path.exists(f'{B}/gold_0001.png') else f'{B}/low_0001.png'); im.name = 'low'; im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Non-Color'
    x0, y0, sx, sy = [float(v) for v in SHOOT['near'][:4]]; tx = T.t.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.extension = 'EXTEND'; u = tx.image_user; u.frame_start, u.frame_offset, u.frame_duration, u.use_auto_refresh = 1, 0, len(SHOOT['files']), True; T.put(tx.inputs[0], T.n('ShaderNodeVectorMath', {0: T.n('ShaderNodeVectorMath', {0: T.geo.outputs['Position'], 1: (x0, y0, 0.)}, operation='SUBTRACT'), 1: (1 / sx, 1 / sy, 0.)}, operation='MULTIPLY')); return T.step(T.mul(tx.outputs[0], 63.75), g('lowfar', 34.), g('lownear', 12.))


def lake_water(day):
    """Clear, deep and dark. What it shows is what stands above it."""
    T = Tree('Water by day' if day else 'Water by night'); pos = T.geo.outputs['Position']; waves = wake(T) if FILM and not day else None; rip = T.bump(T.add(T.noise(1.1, 3., .5, T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., .3), 3: (.45, 1., 1.)})), T.mul(T.noise(4.5, 2.), .8)), .006, .6, waves); a = T.t.nodes.new('ShaderNodeOutputAOV'); a.aov_name = 'water'; a.inputs[1].default_value = 0. if day else 1.
    if FILM and not day and g('ruffle', 0.):          # the sheet that comes down pushes the air out in front of it: for a second or two the water there is rough, and the cloth that hangs above it breaks up into streaks instead of hanging in the lake like a second one (the stars: star_mirror in filmcomp.py)
        s_ = now(T); q_ = T.n('ShaderNodeMapping', {0: T.n('ShaderNodeVectorMath', {0: pos, 1: T.n('ShaderNodeCombineXYZ', {0: T.mul(s_, -1.2), 1: T.mul(s_, -5.)})}, operation='ADD'), 2: (0., 0., math.radians(CAM['yaw'])), 3: (.42, 1., 1.)}); far_ = T.n('ShaderNodeVectorMath', {0: T.n('ShaderNodeVectorMath', {0: pos, 1: (1., 1., 0.)}, operation='MULTIPLY'), 1: (*RUFFLE[:2], 0.)}, operation='DISTANCE', out=1); there_ = T.mul(T.step(far_, RUFFLE[3], RUFFLE[2]), T.mul(T.step(s_, *RUFFLE[4:6]), T.sub(1., T.step(s_, *RUFFLE[6:8])))); rip = T.bump(T.mul(T.add(T.noise(7., 2., .5, q_), T.mul(T.noise(2.6, 2., .5, q_), .4)), there_), g('ruffle', 0.), 1., rip)
    along_ = lambda k: T.n('ShaderNodeMapping', {0: T.n('ShaderNodeMapping', {0: pos, 2: (0., 0., math.radians(CAM['yaw']))}), 3: (k, 1., 1.)}); tongues = lambda: T.add(T.mul(T.sub(T.noise(4.2, 4., .62, along_(.20)), .5), g('tongues', 1.5)), T.mul(T.sub(T.noise(15., 3., .5, along_(.35)), .5), .7))          # the edge of the gold on the waves is no soft shadow, it breaks into tongues of light
    sh = T.n('ShaderNodeBsdfPrincipled', {'Base Color': (.150, .070, .016, 1.) if day else (.006, .015, .030, 1.), 'Roughness': .015, 'IOR': 1.333, 'Specular IOR Level': g('mirror', .72), 'Specular Tint': (1., .66, .30, 1.) if day else (1., 1., 1., 1.), 'Normal': rip}); sh = sh if day else T.shmix(g('glass', .22), sh, T.n('ShaderNodeBsdfAnisotropic', {'Color': (.92, .95, 1., 1.), 'Roughness': .02, 'Normal': rip}))
    if day: q = g('daybody', .06); sh = T.shmix(T.m('MINIMUM', T.mul(T.n('ShaderNodeFresnel', {'IOR': 1.333, 'Normal': rip}), g('daymirror', 1.5)), .95), T.n('ShaderNodeBsdfDiffuse', {'Color': (.19 * q, .095 * q, .024 * q, 1.)}), T.n('ShaderNodeBsdfAnisotropic', {'Color': (1., .76, .40, 1.), 'Roughness': .015, 'Normal': rip})); sh = T.shadd(sh, T.n('ShaderNodeEmission', {'Color': (1., .60, .22, 1.), 'Strength': T.mul(T.n('ShaderNodeFresnel', {'IOR': 1.333, 'Normal': rip}), g('goldwater', .05))})); sh = T.shmix(T.attr('ice'), sh, T.n('ShaderNodeBsdfDiffuse', {'Color': (.80, .79, .77, 1.)})); sh = sh if FILM else T.shmix(T.step(T.add(T.attr('day'), tongues()), .40, .60), T.n('ShaderNodeBsdfTransparent'), sh)          # under the silk the water itself is gold, also where it mirrors a gap of blue
    if FILM:          # there twice, like all land that changes; but where the silk hangs close above, the water is gold also for a look under the lifted hem
        lp = T.t.nodes.new('ShaderNodeLightPath').outputs; front = T.sub(1., T.geo.outputs['Backfacing']); up = above(T)
        if day: T.mat.use_transparent_shadow = False; k_ = T.m('MAXIMUM', lp['Is Camera Ray'], T.mul(up, front))
        else: gold = T.step(T.add(low(T), T.mul(tongues(), T.step(low(T), 0., .02))), .40, .60); k_ = T.n('ShaderNodeMix', {0: lp['Is Camera Ray'], 2: T.mul(T.sub(1., up), front), 3: T.mul(T.m('LESS_THAN', lp['Transparent Depth'], .5), T.sub(1., gold))}); T.put(a.inputs[1], T.mul(k_, T.sub(1., T.attr('ice')))); sh = T.shmix(T.attr('ice'), sh, T.n('ShaderNodeBsdfDiffuse', {'Color': (.78, .81, .86, 1.)}))
        sh = T.shmix(k_, T.n('ShaderNodeBsdfTransparent'), sh)
    T.t.links.new(sh, T.out.inputs[0]); T.mat.cycles.emission_sampling = 'NONE'; return T.mat


def mesh(name, v, f, mat, coll, **attrs):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); fs = f if isinstance(f, tuple) else (f,); at_ = np.cumsum([0] + [q.size for q in fs]); me.loops.add(int(at_[-1])); me.loops.foreach_set('vertex_index', np.concatenate([q.ravel() for q in fs])); me.polygons.add(sum(len(q) for q in fs)); me.polygons.foreach_set('loop_start', np.concatenate([a_ + np.arange(0, q.size, q.shape[1], dtype=np.int32) for a_, q in zip(at_, fs)]).astype(np.int32)); me.update(calc_edges=True); me.shade_smooth()
    for k, a in attrs.items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a)
    me.materials.append(mat); o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


def vec_attr(o, name, a): o.data.attributes.new(name, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.ascontiguousarray(a, np.float32).ravel())
def coll(n): c = bpy.data.collections.new(n); S.collection.children.link(c); return c


def tubes(paths, radius, sides=5):
    """Round threads along lines of points."""
    V, F, k = [], [], 0
    for P_, R_ in zip(paths, radius):
        P_ = np.asarray(P_, float); t = np.gradient(P_, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); a = np.cross(t, [.13, .07, 1.]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(t, a); w = np.linspace(0, 2 * np.pi, sides, endpoint=False); n = len(P_); thin = np.minimum(1, np.minimum(np.arange(n) + 1, np.arange(n)[::-1] + 1) / 4)
        V.append((P_[:, None] + (a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]) * (R_ * thin)[:, None, None]).reshape(-1, 3)); i = (np.arange(n - 1)[:, None] * sides + np.arange(sides)[None]).ravel(); j = (np.arange(n - 1)[:, None] * sides + (np.arange(sides)[None] + 1) % sides).ravel(); F.append(np.stack([i, j, j + sides, i + sides], 1) + k); k += n * sides
    return np.vstack(V).astype(np.float32), np.vstack(F).astype(np.int32)


def yarn(name='Thread'):
    T = Tree(name); T.t.links.new(T.shmix(.4, T.n('ShaderNodeBsdfPrincipled', {'Base Color': (1., .88, .64, 1.), 'Roughness': .5, 'Sheen Weight': .3}), T.n('ShaderNodeBsdfTranslucent', {'Color': (1., .78, .46, 1.)})), T.out.inputs[0]); return T.mat


CD, CN, CS, CX = coll('Day land'), coll('Night land'), coll('Silk'), coll('Lights and camera'); md, mn, ms = ground('Day ground', True), ground('Night ground', False), silk(); ld = lambda f: np.load(f'{B}/{f}.npy')
if FILM:          # A: always day, N: always night, C: changes, so it is there twice
    nearer = bpy.data.objects.new('A hair nearer to the camera', None); CX.objects.link(nearer); nearer.scale = (1 - HAIR,) * 3

    def by_night(o, mat): me = o.data.copy(); me.materials[0] = mat; n = bpy.data.objects.new(o.name + ' by night', me); CN.objects.link(n); n.parent = nearer; n.visible_shadow = False; return n

    for kind, make, keys in (('land', ground, ('snow', 'forest', 'lake', 'glow')), ('rock', stone, ('up',))):
        mats = {'A': make(f'Day {kind}', True), 'N': make(f'Night {kind}', False), 'C': make(f'Changing {kind} by day', True, True)}; other = make(f'Changing {kind} by night', False, True); h_ = 2 if os.path.exists(f'{B}/spire') else 1; HORN = [stone('Horn by day', True, True, h_), stone('Horn by night', False, True, h_)] if kind == 'rock' and SHOT == 'ridge' and g('horn', 1) else None
        for p in sorted(glob.glob(f'{B}/{kind}_[ANC]*_v.npy')): n = os.path.basename(p)[:-6]; z = n[5]; mine = HORN if HORN and n.endswith('thorns') else [mats[z], other]; o = mesh(n, ld(n + '_v'), ld(n + '_f'), mine[0], CN if z == 'N' else CD, **{k: ld(f'{n}_{k}') for k in keys if os.path.exists(f'{B}/{n}_{k}.npy')}); z == 'C' and by_night(o, mine[1])
    shape = np.load(f'{B}/shape_0001.npz'); X_ = packed.load(SHOOT['files'][0]); NET = X_.shape[0]; TEAR, more, SECOND = None, lambda a: a, lambda i: (float(SHOOT['t0']) if 't0' in SHOOT.files else 0.) + i / (float(SHOOT['fps']) if 'fps' in SHOOT.files else 60.)
    if SHOT in ('ridge', 'lake') and g('tear', 1) and os.environ.get('FLY') == 'whole' and SECOND(len(SHOOT['files'])) > 5.3:          # the hole that the needle leaves in it (tear.py)
        import tear; TEAR = tear.Tear(NET); more = TEAR.more; WATER = float(LAKE['z']) if SHOT == 'lake' else None; V_, F_ = tubes(*TEAR.threads(X_, SECOND(0), WATER)); mesh('Loose threads of the tear', V_, F_, yarn('Thread of the tear'), CS); vec_attr(bpy.data.objects['Loose threads of the tear'], 'velocity', V_ * 0)
    mesh('Silk', X_.reshape(-1, 3) if TEAR is None else TEAR.points(X_, SECOND(0)), ld('silk_f') if TEAR is None else TEAR.faces(ld('silk_f')), ms, CS, **{k: more(shape[k].ravel().astype(np.float32) / 255) for k in ('wet', 'over', 'gilt', 'soak') if k in shape.files}, **{k: more(ld('silk_' + k)) for k in ('back', 'side', 'along', 'fade')}); [vec_attr(bpy.data.objects['Silk'], k, np.zeros((len(bpy.data.objects['Silk'].data.vertices), 3), np.float32)) for k in ('smooth_n', 'velocity')]
for p in [] if FILM else sorted(glob.glob(f'{B}/land_*_v.npy')):
    n = os.path.basename(p)[:-6]; day = n.startswith('land_day'); mesh(n, ld(n + '_v'), ld(n + '_f'), md if day else mn, CD if day else CN, **{k: ld(f'{n}_{k}') for k in ('snow', 'forest', 'lake', 'glow') + (('day',) if day else ()) if os.path.exists(f'{B}/{n}_{k}.npy')})
ston = {side: stone(f'{side.title()} rock', side == 'day') for side in ('day', 'night')}
for p in [] if FILM else sorted(glob.glob(f'{B}/rock*_v.npy')): n = os.path.basename(p)[:-6]; side = n.rsplit('_', 1)[1]; mesh(n, ld(n + '_v'), ld(n + '_f'), ston[side], CD if side == 'day' else CN, day=ld(n + '_day'), **({'up': ld(n + '_up')} if HIGH else {}))
if os.path.exists(f'{B}/silk_v.npy'): mesh('Silk', ld('silk_v'), ld('silk_f'), ms, CS, **{k: ld('silk_' + k) for k in ('back', 'side', 'along', 'fade', 'wet', 'soak', 'gilt', 'over') if os.path.exists(f'{B}/silk_{k}.npy')}); vec_attr(bpy.data.objects['Silk'], 'smooth_n', ld('silk_smooth_n'))
if SHOT == 'lake' and FILM: by_night(mesh('Lake by day', ld('water_v'), ld('water_f'), lake_water(True), CD, ice=ld('water_ice')), lake_water(False))
elif SHOT == 'lake': [mesh(f'Lake by {k}', q['v'], q['f'], lake_water(k == 'day'), c_, day=q['day'], ice=ld('water_ice') if k == 'day' else q['day'] * 0) for k, c_ in (('night', CN), ('day', CD)) for q in [np.load(f'{DATA}/water_{k}.npz')]]
HM = {}; veil = None
if os.path.exists(f'{B}/vil_mask.npy'): q = ld('vil_mask').astype(np.float32); veil = bpy.data.images.new('Shade of the silk on the village', q.shape[1], q.shape[0], float_buffer=True, alpha=False); veil.colorspace_settings.name = 'Non-Color'; veil.pixels.foreach_set(np.dstack([q, q, q, q * 0 + 1]).ravel()); veil.pack()
for p in sorted(glob.glob(f'{B}/vil_*_*.npz')):
    side, name = os.path.basename(p)[4:-4].split('_'); cut = side[3] if side.startswith('mix') else None; q = np.load(p); key = (name, cut)
    if key not in HM: HM[key] = houses(name, cut, veil)
    mesh(f'Village {name} {side}', q['v'], q['f'], HM[key], CD if side in ('day', 'mixd') else CN, wu=q['wu'], wv=q['wv'], tone=q['tone'])
say('meshes built')


# ---------- trees: every one stands somewhere on purpose ----------
from conifer import conifer, KINDS
kinds = bpy.data.collections.new('Conifer kinds'); nm = needles()
for i, k in enumerate(KINDS):
    v, f, o_ = conifer(**k); me = bpy.data.meshes.new(f'Conifer {i}'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.attributes.new('out', 'FLOAT', 'POINT').data.foreach_set('value', o_); me.materials.append(nm); kinds.objects.link(bpy.data.objects.new(f'Conifer {i}', me))


def planter(kinds):
    """Geometry nodes: a tree on every point, turned and sized as the point says."""
    N = bpy.data.node_groups.new('Plant trees', 'GeometryNodeTree'); N.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); N.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = N.nodes.new; L = N.links.new; i, o, p, c = n('NodeGroupInput'), n('NodeGroupOutput'), n('GeometryNodeInstanceOnPoints'), n('GeometryNodeCollectionInfo')
    c.inputs['Collection'].default_value = kinds; c.inputs['Separate Children'].default_value = True; c.inputs['Reset Children'].default_value = True; p.inputs['Pick Instance'].default_value = True

    def named(k, t): a = n('GeometryNodeInputNamedAttribute'); a.data_type = t; a.inputs[0].default_value = k; return a.outputs[0]

    L(i.outputs[0], p.inputs['Points']); L(c.outputs[0], p.inputs['Instance']); L(named('kind', 'INT'), p.inputs['Instance Index']); L(named('size', 'FLOAT_VECTOR'), p.inputs['Scale']); e = n('FunctionNodeEulerToRotation'); L(named('turn', 'FLOAT_VECTOR'), e.inputs[0]); L(e.outputs[0], p.inputs['Rotation']); L(p.outputs[0], o.inputs[0]); return N


pl = {None: planter(kinds)}
if FILM:
    for day in (True, False):
        ks = bpy.data.collections.new(f'Conifer kinds by {"day" if day else "night"}'); m_ = needles(day); pl[day] = planter(ks)
        for o in sorted(kinds.objects, key=lambda o: o.name): me = o.data.copy(); me.materials[0] = m_; ks.objects.link(bpy.data.objects.new(f'{o.name} by {"day" if day else "night"}', me))
for name, side, c, half in (('Trees by day', 'A', CD, None), ('Trees in the night', 'N', CN, None), ('Changing trees by day', 'C', CD, True), ('Changing trees by night', 'C', CN, False)) if FILM else (('Trees under the silk', 'day', CD, None), ('Trees in the night', 'night', CN, None)):
    P_ = ld('trees_' + side); me = bpy.data.meshes.new(name); me.vertices.add(len(P_)); me.vertices.foreach_set('co', P_[:, :3].ravel()); w_ = P_[:, 4] / .19; me.attributes.new('size', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([w_, w_, P_[:, 3]], 1).astype(np.float32).ravel()); me.attributes.new('turn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', P_[:, [7, 8, 5]].ravel()); me.attributes.new('kind', 'INT', 'POINT').data.foreach_set('value', P_[:, 6].astype(np.int32)); o = bpy.data.objects.new(name, me); c.objects.link(o); o.modifiers.new('Plant', 'NODES').node_group = pl[half]
    if half is False: o.parent = nearer; o.visible_shadow = False
say('trees planted')


# ---------- light: only where there is silk ----------
rec_land, rec_silk, blk_land, blk_all = (bpy.data.collections.new(n) for n in ('sun reaches: land', 'sun reaches: silk', 'shadow from: land', 'shadow from: land and silk'))
for c, kids in ((rec_land, (CD,)), (rec_silk, (CS,)), (blk_land, (CD, CN)), (blk_all, (CD, CN, CS))): [c.children.link(k) for k in kids]
if SHOT == 'band':      # the strip of day on the plain stays whole: ranges far away throw no shadow across it
    for c in (blk_land, blk_all): c.children.unlink(CD); c.children.unlink(CN); c is blk_all and not g('selfshade', 0) and c.children.unlink(CS); [c.objects.link(o) for k in (CD, CN) for o in k.objects if not o.name.startswith(('land_day_mid', 'land_night_mid', 'land_day_far', 'land_night_far', *(('rocks_horn',) if c is blk_all else ())))]


def sun(name, d, power, color, angle, rec, blk):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = power; l.color = color; l.angle = math.radians(angle); o = bpy.data.objects.new(name, l); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); CX.objects.link(o); o.light_linking.receiver_collection = rec
    if blk: o.light_linking.blocker_collection = blk
    return o


SD = sun_dir(g('elev', SUN_ELEV), g('az', 0.)); warm = (1., .555, .22) if SHOT == 'band' else (1., .585, .25)
if SHOT != 'moon':      # with no silk left there is no daylight
    sun('Daylight on the land', SD, g('sun', 5.2), warm, .8, rec_land, blk_land); sun('Daylight in the silk', SD, g('sunsilk', 5.2), warm, .8, rec_silk, blk_all)
    fw = g('fillwarm', 0.); sun('Day sky on the land', (-.25, .30, .92), g('fill', .72), tuple(a * (1 - fw) + b * fw for a, b in zip((.84, .79, .79), (1.06, .80, .58))), 150., rec_land, blk_land); sun('Day sky on the silk', (-.25, .30, .92), g('fill', .72), (.90, .81, .76), 150., rec_silk, blk_land)
if SHOT == 'band':      # what is left of the day also lights the rock that holds it
    q = np.load(f'{DATA}/silk_band.npz'); X_ = q['X']; at_ = q['back'][:, 0] - float(np.load(f'{DATA}/strip.npz')['N']); rn = bpy.data.collections.new('light of the band reaches: night land'); rn.children.link(CN)
    for s_, p_ in ((-3.6, .20), (5., .8), (14., 1.8), (28., 2.6), (50., 3.4), (85., 4.4)): j_ = int(np.argmin(np.abs(at_ - s_))); l = bpy.data.lights.new(f'Light of the band at {s_:.0f} m', 'POINT'); l.energy = p_ * g('bandlight', 2400.); l.color = (1., .56, .24); l.shadow_soft_size = 5. if s_ > 0 else 2.2; o = bpy.data.objects.new(l.name, l); o.location = X_[j_].mean(0) + (np.array([.36, -.93, 0.]) * 2.6 + np.array([-.6, 0., -1.5]) if s_ < 0 else 0); o.visible_camera = o.visible_glossy = False; CX.objects.link(o); o.light_linking.receiver_collection = rn; o.light_linking.blocker_collection = rn
if SHOT == 'band':      # the hanging corner is turned away from the light, the rest of the band shines on it
    cs = bpy.data.collections.new('light of the band reaches: the silk itself'); cs.children.link(CS); j_ = int(np.argmin(np.abs(at_ + 3.2))); l = bpy.data.lights.new('Light on the corner', 'POINT'); l.energy = g('cornerlight', 230.); l.color = (1., .62, .27); l.shadow_soft_size = 1.; o = bpy.data.objects.new(l.name, l); o.location = X_[j_].mean(0) + np.array([.36, -.93, 0.]) * 4. + np.array([-1.5, 0., .5]); o.visible_camera = o.visible_glossy = False; CX.objects.link(o); o.light_linking.receiver_collection = cs; o.light_linking.blocker_collection = cs
w = bpy.data.worlds.new('Sky lit by the silk'); S.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()


def dome_node(name, f, k):
    e = equirect(f).astype(np.float32); im = bpy.data.images.new(name, 1024, 512, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([e, np.ones(e.shape[:2], np.float32)]).ravel()); im.pack()
    tx = nt.nodes.new('ShaderNodeTexEnvironment'); tx.image = im; bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = k; nt.links.new(tx.outputs[0], bg.inputs[0]); return bg.outputs[0]


rec_night = bpy.data.collections.new('starlight reaches: night land'); rec_night.children.link(CN); sun('Starlight', (.62, -.42, .66), g('star', .36), (.53, .67, 1.), 26., rec_night, None)
if SHOT in ('band', 'race'): a_, e_ = math.radians(-22.6), math.radians(6.); sun('Last of the dusk', (math.sin(a_) * math.cos(e_), math.cos(a_) * math.cos(e_), math.sin(e_)), g('dusk', .085), (1., .58, .32), 30., rec_night, rec_night)
def later(name, f, k):
    """The light of the sky. On the way up to the summit it goes over from the wide evening of the village to the little that is left behind the band."""
    if SHOT != 'race': return dome_node(name, lambda d: f(d, 0.), k)
    m_ = nt.nodes.new('ShaderNodeMixShader'); c_ = nt.nodes.new('ShaderNodeValue'); c_.name = 'film second'; q = nt.nodes.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs[1].default_value, q.inputs[2].default_value = 17.0, 19.5; nt.links.new(c_.outputs[0], q.inputs[0]); nt.links.new(q.outputs[0], m_.inputs[0]); nt.links.new(dome_node(name, lambda d: f(d, 0.), k), m_.inputs[1]); nt.links.new(dome_node(name + ', later', lambda d: f(d, 1.), k), m_.inputs[2]); return m_.outputs[0]


wo = nt.nodes.new('ShaderNodeOutputWorld'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(nt.nodes.new('ShaderNodeLightPath').outputs['Is Glossy Ray'], mx.inputs[0]); nt.links.new(later('light of the sky', lambda d, l: dome(d, g('glow', .10), l), g('amb', 2.4)), mx.inputs[1]); nt.links.new(later('mirrored sky', sky, 1.), mx.inputs[2]); nt.links.new(mx.outputs[0], wo.inputs[0])

if SHOT == 'moon':
    a_, e_ = np.radians(MOON['az']), np.radians(MOON['elev']); MD = np.array([np.sin(a_) * np.cos(e_), np.cos(a_) * np.cos(e_), np.sin(e_)]); ml = sun('Moonlight', MD, g('moonlight', 3.0), (.80, .88, 1.), 3., rec_night, rec_night); ml.visible_glossy = False
    mg = sun('Moon on the water', MD, g('moonlight', 3.0) * g('glitter', .062), (.86, .92, 1.), 4., rec_night, rec_night); mg.visible_diffuse = mg.visible_transmission = False          # the glint has a lamp of its own: as strong as the light on the snow it burns the lake out

# ---------- camera ----------
c = dict(CAM); c['pos'] = (g('x', c['pos'][0]), g('y', c['pos'][1]), g('z', c['pos'][2])); c['yaw'] = g('yaw', c['yaw']); c['pitch'] = g('pitch', c['pitch']); c['lens'] = g('lens', c['lens']); r, u, f = cam_axes(c)
cam = bpy.data.cameras.new('Drone'); cam.lens = c['lens']; cam.sensor_width = 36; cam.clip_start = 5; cam.clip_end = 3e5; co = bpy.data.objects.new('Drone', cam); co.matrix_world = Matrix(((r[0], u[0], -f[0], c['pos'][0]), (r[1], u[1], -f[1], c['pos'][1]), (r[2], u[2], -f[2], c['pos'][2]), (0, 0, 0, 1))); CX.objects.link(co); S.camera = co

# ---------- startled birds, for scale ----------
def birds(n, seed, u0, v0, far, spread):
    """A loose flock leaving the ridge. Each about 1.2 m across, wings at different points of the beat."""
    q = np.random.default_rng(seed); V, F, k = [], [], 0; at = np.array(c['pos']) + (f + r * (2 * u0 - 1) * 18 / c['lens'] + u * (1 - 2 * v0) * 18 / c['lens'] * 9 / 16) * far
    for i in range(n):
        a = q.normal(0, 1, 3); a[0] = a[0] * (1 + .5 * (q.random() < .2)); lead = .35 * a[0]; p = at + r * a[0] * spread[0] + u * (a[1] * spread[1] + lead * spread[1]) + f * a[2] * spread[2]; h = np.radians(q.normal(74, 16)); t = np.radians(q.normal(9, 6)); fw = np.array([np.sin(h) * np.cos(t), np.cos(h) * np.cos(t), np.sin(t)]); sd = np.array([np.cos(h), -np.sin(h), 0.]); up = np.cross(sd, fw); s = q.uniform(.66, .92); b = np.radians(q.uniform(-32, 48)); e = b * .4 - np.radians(12)
        w1 = lambda m: (np.cos(b) * .42, np.sin(b) * .42); x1, z1 = np.cos(b) * .44, np.sin(b) * .44; x2, z2 = x1 + np.cos(e) * .62, z1 + np.sin(e) * .62; P = [(0, .46, .02), (.075, .1, 0), (0, .08, .075), (-.075, .1, 0), (0, .08, -.07), (0, -.42, .01), (.10, -.60, 0), (-.10, -.60, 0)]
        for m in (1, -1): P += [(m * .05, .20, .03), (m * .05, -.12, .03), (m * x1, .25, z1), (m * x1, -.12, z1), (m * x2, .0, z2)]
        V.append(np.array([p + s * (a_ * sd + b_ * fw + c_ * up) for a_, b_, c_ in P])); T_ = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4), (5, 6, 7)]
        for m in (8, 13): T_ += [(m, m + 1, m + 3), (m, m + 3, m + 2), (m + 2, m + 3, m + 4)]
        F.append(np.array(T_, np.int32) + k); k += len(P)
    T = Tree('Bird'); T.t.links.new(T.n('ShaderNodeBsdfPrincipled', {'Base Color': (.020, .018, .017, 1.), 'Roughness': .6}), T.out.inputs[0]); return mesh('Birds', np.vstack(V).astype(np.float32), np.vstack(F), T.mat, CN)


def flock(n, seed, u0, v0, far, spread, when, way=74., climb=9., pace=(15., 20.), scare=None, vee=0.):
    """The same loose flock on the wing: returns a function of time. At the moment of the still every bird is where the still has it. Each beats its wings at its own pace, sometimes it glides. scare: the second at which something startles them: one after the other they throw themselves round to the right and beat their wings hard. vee: cranes in formation, so many metres from one to the next: from afar scattered birds looked like dirt on the silk, a V is birds at any size."""
    k_ = flight(when); r_, u_, f_ = cam_axes(k_); q = np.random.default_rng(seed); at = np.array(k_['pos']) + (f_ + r_ * (2 * u0 - 1) * 18 / k_['lens'] + u_ * (1 - 2 * v0) * 18 / k_['lens'] * 9 / 16) * far; B_ = []
    for i in range(n):
        a = q.normal(0, 1, 3); a[0] = a[0] * (1 + .5 * (q.random() < .2)); lead = .35 * a[0]; p = at + r_ * a[0] * spread[0] + u_ * (a[1] * spread[1] + lead * spread[1]) + f_ * a[2] * spread[2]; h = np.radians(q.normal(way, 16)); t = np.radians(q.normal(climb, 6)); s = q.uniform(.66, .92); b = np.radians(q.uniform(-32, 48)); B_.append((p, h, t, s, b))
    g2 = np.random.default_rng(seed + 100); hz, v_, ph, wob = g2.uniform(3.6, 5.2, n), g2.uniform(*pace, n), g2.uniform(0, 6.28, (n, 3)), g2.uniform(.6, 1.4, n)
    if vee:
        h = np.radians(way); t = np.radians(climb); ahead, side_ = np.array([np.sin(h), np.cos(h), 0.]), np.array([np.cos(h), -np.sin(h), 0.]); B_ = []; v_ = np.full(n, float(np.mean(pace))); hz = g2.uniform(2.2, 2.7, n); wob = wob * .22
        for i in range(n):
            j = (i + 1) // 2 * (1 if i % 2 else -1) if i < n - 4 else -(n - 4) // 2 - 1 - (i - n + 4)          # one arm is longer, as nearly always
            B_.append((at + side_ * j * vee + q.normal(0, .10 * vee, 3) - ahead * abs(j) * .82 * vee, h + np.radians(q.normal(0, 1.2)), t, q.uniform(1.12, 1.34), np.radians(q.uniform(-26, 40))))
    F, k = [], 0
    for i in range(n):
        T_ = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4), (5, 6, 7)]
        for m in (8, 13): T_ += [(m, m + 1, m + 3), (m, m + 3, m + 2), (m + 2, m + 3, m + 4)]
        F.append(np.array(T_, np.int32) + k); k += 18

    if scare is not None:          # each bird's own way from then on, worked out in small steps: how far it is from where it would have been
        g3 = np.random.default_rng(seed + 200); start, turn, fast = scare + .03 + .38 * g3.random(n)**1.4, np.radians(g3.normal(62, 15, n)), g3.uniform(1.12, 1.38, n); q_ = np.arange(0, 7, 1 / 120); ease = lambda a, b: (lambda e: e * e * (3 - 2 * e))(np.clip((q_ - a) / (b - a), 0, 1)); go = ease(0., 1.05); SHY = []
        for (p, h, tl, s, b0), t0, tu, fa, v0 in zip(B_, start, turn, fast, v_): a_ = h + tu * go; c0, sp = np.cos(tl), v0 * (1 + (fa - 1) * go); SHY.append(np.cumsum(np.c_[sp * np.sin(a_) * c0 - v0 * np.sin(h) * c0, sp * np.cos(a_) * c0 - v0 * np.cos(h) * c0, 0 * q_ + (sp - v0) * np.sin(tl) + 3.5 * go * np.exp(-q_ / 1.6)], 0) / 120)

    def at_time(t):
        V = []; d = t - when
        for i, (p, h, tl, s, b0) in enumerate(B_):
            away_, wild, bank, more = 0., 0., 0., 0.
            if scare is not None and t > start[i]: e_ = t - start[i]; g_ = float(np.interp(e_, q_, go)); away_ = np.array([np.interp(e_, q_, SHY[i][:, k_]) for k_ in range(3)]); wild = min(e_ / .12, 1.) * np.exp(-e_ / 2.2); bank = .95 * np.sin(np.pi * min(e_ / 1.25, 1.))**2; more = 2 * np.pi * hz[i] * .6 * 1.6 * (1 - np.exp(-e_ / 1.6)); h = h + turn[i] * g_
            h2 = h + .10 * wob[i] * np.sin(.8 * d + ph[i, 0]) - .10 * wob[i] * np.sin(ph[i, 0]); fw = np.array([np.sin(h2) * np.cos(tl), np.cos(h2) * np.cos(tl), np.sin(tl)]); sd = np.array([np.cos(h2), -np.sin(h2), 0.]); up = np.cross(sd, fw); sd, up = sd * np.cos(bank) - up * np.sin(bank), up * np.cos(bank) + sd * np.sin(bank); mid, amp = np.radians(8.), np.radians(40.); w0 = np.arcsin(np.clip((b0 - mid) / amp, -1, 1)); w = w0 + 2 * np.pi * hz[i] * d + more; glide = np.clip(1.5 * np.sin(1.1 * d + ph[i, 1]) + 1.25, .12, 1.); glide = glide if abs(d) > .2 or scare is not None else glide * abs(d) / .2 + (1 - abs(d) / .2); glide = glide + (1.12 - glide) * wild; b = mid + amp * glide * np.sin(w); e = .4 * (mid + amp * glide * np.sin(w - .75 * min(1., abs(d) * 4))) - np.radians(12)
            c_ = p + (fw if scare is None else np.array([np.sin(B_[i][1]) * np.cos(tl), np.cos(B_[i][1]) * np.cos(tl), np.sin(tl)])) * v_[i] * d + away_ + up * (.10 * np.cos(w) * glide) + sd * (.5 * np.sin(.9 * d + ph[i, 2]) - .5 * np.sin(ph[i, 2])); x1, z1 = np.cos(b) * .44, np.sin(b) * .44; x2, z2 = x1 + np.cos(e) * .62, z1 + np.sin(e) * .62; P = [(0, .46 if not vee else .86, .02), (.075, .1, 0), (0, .08, .075), (-.075, .1, 0), (0, .08, -.07), (0, -.42 if not vee else -.62, .01), (.10 if not vee else .04, -.60 if not vee else -.95, 0), (-.10 if not vee else -.04, -.60 if not vee else -.95, 0)]          # a crane stretches neck and legs
            for m in (1, -1): P += [(m * .05, .20, .03), (m * .05, -.12, .03), (m * x1, .25, z1), (m * x1, -.12, z1), (m * x2, .0, z2)]
            V.append(np.array([c_ + s * (a_ * sd + b_ * fw + q_ * up) for a_, b_, q_ in P]))
        return np.vstack(V).astype(np.float32)

    T = Tree('Bird'); T.t.links.new(T.n('ShaderNodeBsdfPrincipled', {'Base Color': (.020, .018, .017, 1.), 'Roughness': .6}), T.out.inputs[0]); o = mesh('Birds', at_time(0.), np.vstack(F), T.mat, CN); o.visible_shadow = False; vec_attr(o, 'velocity', np.zeros((18 * n, 3))); return o.data, at_time          # there is no lamp in this night that could throw the shadow of a bird


if FILM and SHOT == 'ridge' and g('birds', 1) and os.environ.get('FLY'): FLOCK = flock(17, 5, .60, .57, 260., (0., 0., 0.), 5.3, 30., 27., (39., 39.), 5.25, 4.6) if os.environ['FLY'] == 'whole' else flock(44, 5, .60, .57, 330., (19., 5.0, 34.), 1.7, 30., 32., (36., 44.))          # they fly on ahead of us and climb out of the picture before we come near: close up they were dark smudges on the silk
else: FLOCK = flock(40, 5, .565, .59, 175., (11., 3.0, 24.), 2.4) if FILM and SHOT == 'ridge' and g('birds', 1) else None
if not FILM and g('birds', 46 if SHOT == 'ridge' else 0): birds(g('birds', 40), 5, .565, .59, 175., (11., 3.0, 24.))


# ---------- threads that have already let go ----------
if os.path.exists(f'{B}/threads.npz'): q = np.load(f'{B}/threads.npz', allow_pickle=True); v_, f_ = tubes(list(q['paths']), q['radius']); mesh('Loose threads', v_, f_, yarn(), CS); say(len(q['paths']), 'threads')


# ---------- the moon: the last scrap of the silk, and its thread ----------
if SHOT == 'moon':
    q = np.load(f'{DATA}/moon.npz', allow_pickle=True); mr = np.array([np.cos(a_), -np.sin(a_), 0.]); mu_ = np.cross(mr, MD); size = MOON['far'] * math.tan(math.radians(MOON['size'] / 2)); put = lambda P_: np.array(c['pos']) + MD * MOON['far'] + size * (P_[:, :1] * mr + P_[:, 1:2] * mu_ - P_[:, 2:3] * MD)

    def glowing(name, bright, col):
        T = Tree(name); T.t.links.new(T.n('ShaderNodeEmission', {'Color': col(T), 'Strength': T.mul(T.attr('e'), bright)}), T.out.inputs[0]); T.mat.cycles.emission_sampling = 'NONE'; return T.mat

    v_, f_ = tubes(list(q['lines']), q['thick'], 7); e_t = np.concatenate([np.repeat(1 - .45 * np.linspace(0, 1, len(l))**.8, 7) for l in q['lines']]).astype(np.float32)
    for o in (mesh('Moon', put(q['v']).astype(np.float32), q['f'], glowing('Moon silk', g('moon', .80), lambda T: T.mix(T.attr('sea'), (1., .985, .945), (.88, .945, 1.06))), CX, e=q['e'], sea=q['sea']), mesh('Its thread', put(v_).astype(np.float32), f_, glowing('Moon thread', g('moon', .80) * .66, lambda T: (1., .965, .89, 1.)), CX, e=e_t)): o.visible_shadow = o.visible_diffuse = False
    say('moon')


# ---------- drawing ----------
S.render.engine = 'CYCLES'; C = S.cycles; P = bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type = 'OPTIX'; P.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in P.devices]; C.device = 'CPU' if os.environ.get('DEV') == 'cpu' else 'GPU'
C.samples = g('spp', 64); C.use_adaptive_sampling = True; C.adaptive_threshold = g('noise', .01); C.use_denoising = g('dn', 1) == 1; C.denoiser = 'OPENIMAGEDENOISE'; C.denoising_use_gpu = g('dngpu', 1) == 1; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.use_light_tree = False; C.max_bounces = 7; C.diffuse_bounces = 4; C.glossy_bounces = 3; C.transmission_bounces = 5; C.transparent_max_bounces = 24; C.sample_clamp_indirect = 6; C.caustics_reflective = C.caustics_refractive = False; C.seed = g('seed', 0); C.use_auto_tile = False
S.render.resolution_x = W; S.render.resolution_y = W * 9 // 16; S.render.resolution_percentage = 100; S.render.film_transparent = True; V = S.view_layers[0]; V.use_pass_z = True; V.use_pass_normal = not FILM; w_ = V.aovs.add() if SHOT == 'lake' else None; w_ and (setattr(w_, 'name', 'water'), setattr(w_, 'type', 'VALUE')); V.cycles.denoising_store_passes = g('store', 0) == 1; S.view_settings.view_transform = 'AgX'
if 'crop' in kv: a = [float(v) for v in kv['crop'].split(',')]; R = S.render; R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = a[0], a[1], 1 - a[3], 1 - a[2]
I = S.render.image_settings
if hasattr(I, 'media_type'): I.media_type = 'MULTI_LAYER_IMAGE'
I.file_format = 'OPEN_EXR_MULTILAYER'; I.color_depth = '32' if g('full', 0) else '16'; I.exr_codec = 'ZIP'
if 'save' in kv: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(kv['save']), compress=True); say('saved', kv['save'])
if 'out' in kv: S.render.filepath = os.path.abspath(kv['out']) + '.exr'; bpy.ops.render.render(write_still=True); say('drawn', kv['out'], 'peak memory', [l.split()[1] for l in open('/proc/self/status') if l.startswith('VmHWM')][0], 'kB,')

# ---------- moving pictures ----------
if FILM:
    # how far away every spot is, as a calm mean over all looks into it: the air in front of it is worked out from this. (The depth Blender writes comes from one look only and jumps about at every edge.)
    V.use_pass_z = False; V.pass_alpha_threshold = 0.
    for n_ in ('far', 'hit'): a_ = V.aovs.add(); a_.name = n_; a_.type = 'VALUE'
    for t_ in [m.node_tree for m in bpy.data.materials if m.node_tree]:
        o_ = t_.nodes.new('ShaderNodeOutputAOV'); o_.aov_name = 'hit'; o_.inputs['Value'].default_value = 1.; o_ = t_.nodes.new('ShaderNodeOutputAOV'); o_.aov_name = 'far'; q = t_.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = 1e-5; t_.links.new(t_.nodes.new('ShaderNodeCameraData').outputs['View Distance'], q.inputs[0]); t_.links.new(q.outputs[0], o_.inputs['Value'])
    N_ = len(SHOOT['files']); OUT_ = kv.get('to_dir', f'{OUT}/film_{FILM}'); os.makedirs(OUT_, exist_ok=True); FPS_ = float(SHOOT['fps']) if 'fps' in SHOOT.files else 60.; T0_ = float(SHOOT['t0']) if 't0' in SHOOT.files else 0.; S.render.fps = int(round(FPS_)); S.frame_start, S.frame_end = 1, N_; S.render.use_persistent_data = True; C.use_animated_seed = True; S.render.use_motion_blur = g('blur', 1) == 1; S.render.motion_blur_shutter = g('shutter', .5); S.render.motion_blur_position = 'CENTER'; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    still = len(set(SHOOT['yaw'].tolist())) == 1
    for k in range(-1, N_ + 1):          # the camera, and the night that stays a hair nearer to it
        c = dict(CAM) if still else flight(T0_ + k / FPS_); r, u, f = cam_axes(c); co.matrix_world = Matrix(((r[0], u[0], -f[0], c['pos'][0]), (r[1], u[1], -f[1], c['pos'][1]), (r[2], u[2], -f[2], c['pos'][2]), (0, 0, 0, 1))); nearer.location = [v * HAIR for v in c['pos']]; [co.keyframe_insert(w_, frame=k + 1) for w_ in ('location', 'rotation_euler')]; nearer.keyframe_insert('location', frame=k + 1); cam.lens = c['lens']; cam.keyframe_insert('lens', frame=k + 1)
    me = bpy.data.objects['Silk'].data; load, frayed = {}, {}; put = lambda n, a: me.attributes[n].data.foreach_set('vector', np.ascontiguousarray(a, np.float32).ravel()); first = time.time(); drawn = 0; SWAY = np.load(f'{B}/trees_C_sway.npy') if g('sway', 1) and os.path.exists(f'{B}/trees_C_sway.npy') else None; LEAN = ld('trees_C')[:, [7, 8, 5]].astype(np.float32) if SWAY is not None else None; WOODS = [bpy.data.objects[n_] for n_ in ('Changing trees by day', 'Changing trees by night')]; CLOCK = [n_ for t_ in [m_.node_tree for m_ in bpy.data.materials] + [w.node_tree] if t_ for n_ in t_.nodes if n_.name.startswith('film second')]; LAMPS = [(bpy.data.lights['Starlight'], .36, .56), (bpy.data.lights['Last of the dusk'], 0., .085)] if SHOT == 'race' else []

    def full(n, m):
        while n.shape[0] < m: n = packed.between(n)
        return n

    def cloth(k):
        if k not in load: [load.pop(j) for j in list(load) if abs(j - k) > 2]; X = packed.load(SHOOT['files'][k]); load[k] = X if TEAR is None else TEAR.points(X, SECOND(k)); frayed[k] = None if TEAR is None else tubes(*TEAR.threads(X, SECOND(k), WATER))[0]; [frayed.pop(j) for j in list(frayed) if abs(j - k) > 2]
        return load[k]

    from turns import Turns; TURNS = Turns()
    for k in [int(v) for v in kv['pick'].split(',')] if 'pick' in kv else range(g('from', 1), min(g('to', N_), N_) + 1, g('every', 1)):
        path = f'{OUT_}/e_{k:04d}.exr'
        if os.path.exists(path) or os.path.exists(f'{OUT_}/p_{k:04d}.png'): continue          # drawn, or already finished and the raw picture thrown away
        if drawn and time.time() - first - TURNS.waited + (time.time() - first - TURNS.waited) / drawn > g('stop', 540): say('time is up'); break
        t1 = time.time(); S.frame_set(k); i = k - 1; a, b = max(i - 1, 0), min(i + 1, N_ - 1); X = cloth(i); put('position', X); put('velocity', (cloth(b) - cloth(a)) * (FPS_ / max(b - a, 1))); q = np.load(f'{B}/shape_{k:04d}.npz'); put('smooth_n', more(full(q['n'].astype(np.float32) / 32767, NET))); [me.attributes[k_].data.foreach_set('value', more(q[k_].ravel().astype(np.float32) / 255)) for k_ in ('wet', 'over', 'gilt', 'soak') if k_ in q.files]; me.update(); [setattr(n_.outputs[0], 'default_value', T0_ + i / FPS_) for n_ in CLOCK]; e_ = min(max((T0_ + i / FPS_ - 16.6) / 2.9, 0.), 1.); [setattr(l_, 'energy', a_ + (b_ - a_) * e_ * e_ * (3 - 2 * e_)) for l_, a_, b_ in LAMPS]
        if TEAR is not None: tm = bpy.data.objects['Loose threads of the tear'].data; [tm.attributes[n_].data.foreach_set('vector', np.ascontiguousarray(v_, np.float32).ravel()) for n_, v_ in (('position', frayed[i]), ('velocity', (frayed[b] - frayed[a]) * (FPS_ / max(b - a, 1))))]; tm.update()
        if SWAY is not None: q = LEAN.copy(); q[:, :2] += SWAY[i]; [(o_.data.attributes['turn'].data.foreach_set('vector', q.ravel()), o_.data.update(), o_.update_tag()) for o_ in WOODS]
        if FLOCK: bm, fly = FLOCK; t_ = T0_ + i / FPS_; bm.attributes['position'].data.foreach_set('vector', fly(t_).ravel()); bm.attributes['velocity'].data.foreach_set('vector', ((fly(t_ + 1 / 240) - fly(t_ - 1 / 240)) * 120).ravel()); bm.update()
        if 'spot' in kv:          # only the part of the picture with the spire is drawn, the rest stays black and is taken from the picture that is there (tools/paste_spot.py)
            from spot import box, tear_box; b_ = tear_box(TEAR, X.reshape(-1, 3), T0_ + i / FPS_, f'{OUT_}/h_{k:04d}.npz') if kv['spot'] == 'hole' else box(T0_ + i / FPS_); R = S.render; R.use_border, R.use_crop_to_border = True, False
            if b_ is None: continue
            R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = b_[0] / 1920, b_[1] / 1920, 1 - b_[3] / 1080, 1 - b_[2] / 1080
        TURNS.take(); t2 = time.time(); S.render.filepath = path[:-4] + '_part.exr'; bpy.ops.render.render(write_still=True); TURNS.done(); os.replace(path[:-4] + '_part.exr', path); drawn += 1; say(f'picture {k}: ready to draw after {t2-t1:.1f} s, drawn in {time.time()-t2:.1f} s,')
    TURNS.free(); say(f'{drawn} pictures, peak memory', [l.split()[1] for l in open('/proc/self/status') if l.startswith('VmHWM')][0], 'kB,')
