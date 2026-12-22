"""Light, sky, sea of clouds, air and colour grade. The clouds and the sky picture are baked beforehand into assets/ by sky_bake/."""
import os, ctypes
import mathutils
from kit import *
import sky_far as F
P = dict(sun=6.4, sunc=(1.0, .53, .22), soft=.9, sky=.10, sel=3.5, skc=(1.08, .79, .84), glow=1.0, lobes=((9.0, .30, (1.0, .42, .16)), (70.0, .55, (1.0, .50, .18)), (700.0, 1.6, (1.0, .62, .28)), (6000.0, 5.0, (1.0, .72, .40))), amb=2.2, ambc=(.95, .96, 1.10), bounce=(.46, .33, .32), exp=.26, look='AgX - Medium High Contrast', hlen=9000.0, hmax=.9, cool=(.52, .37, .43), warm=(1.32, .74, .39), csun=(1.8, .80, .26), camb=(.29, .27, .47), cfw=1.0, chaze=9000.0, disc=30.0, near=1, mid=1, prec='HALF', step=(16.0, 50.0), few=8, belt=16.0, bloom=.5, beams=.25, vig=.15, csat=1.2)
for q in filter(None, os.environ.get('SKYP', '').split(';')): k, v = q.split('='); P[k] = v if k in ('look', 'prec') else tuple(map(float, v.split(','))) if ',' in v else float(v)      # quick trials only: SKYP="sun=6;exp=.5"
SV = tuple(map(float, SUN))
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets')

def light(W):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy, s.data.color, s.data.angle = P['sun'], P['sunc'], math.radians(P['soft']); s.rotation_euler = mathutils.Vector(SUN).to_track_quat('Z', 'Y').to_euler(); W.link(s); W.sky_sun = s.data
def world(W):
    """Sky colours in nodes, clouds from a strip baked by sky_bake/pano.c (red = share lit by the sun, green = by the sky, blue = cover)."""
    sc = bpy.context.scene; wd = sc.world = bpy.data.worlds.new('sky')
    if not wd.node_tree: wd.use_nodes = True
    wd.node_tree.nodes.clear(); n = NT(wd.node_tree); M = n.math; d = n('ShaderNodeTexCoord').outputs['Generated']; x, y, z = n('ShaderNodeSeparateXYZ', {0: d}).outputs
    # a sunset sky (sun at 'sel' degrees) stretched upwards so that its glow sits round our higher sun; mirrored below the horizon
    k = math.sin(math.radians(P['sel'])) / math.sin(math.radians(L.SUN_EL)); za = M('MAXIMUM', M('ABSOLUTE', z), .03); up = n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: M('MULTIPLY', za, M('MULTIPLY_ADD', za, 1 - k, k))})
    s = n('ShaderNodeTexSky', {0: up}, sky_type='MULTIPLE_SCATTERING', sun_disc=False, sun_elevation=math.radians(P['sel']), sun_rotation=math.radians(L.SUN_AZ), air_density=1.0, aerosol_density=1.6, ozone_density=1.6, altitude=1500); c = n.mix(1.0, s, tuple(P['sky'] * v for v in P['skc']) + (1,), 'MULTIPLY')
    t = n('ShaderNodeVectorMath', {0: d, 1: SV}, operation='DOT_PRODUCT').outputs['Value']; hz = n.mix(M('POWER', n('ShaderNodeMapRange', {0: t, 1: -1.0, 2: 1.0}).outputs[0], 5.0), P['cool'] + (1,), P['warm'] + (1,)); t = n('ShaderNodeMapRange', {0: t, 1: 0.0, 2: 1.0}).outputs[0]
    base = n.mix(M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('ABSOLUTE', z), -P['belt'])), .85), c, hz)      # the lowest sky takes the colour of the haze, so far things melt into it
    sky = base
    for e, k, col in P['lobes']: sky = n.mix(1.0, sky, n.mix(1.0, col + (1,), M('MULTIPLY', M('POWER', t, e), k * P['glow']), 'MULTIPLY'), 'ADD')      # the sun's glow: wide and orange to narrow and pale
    az = M('DIVIDE', M('ARCTAN2', x, y), 2 * math.pi); el = M('MULTIPLY', M('ARCSINE', z), 180 / math.pi); im = bpy.data.images.load(os.path.join(ASSETS, 'pano.exr'), check_existing=True); im.colorspace_settings.name = 'Non-Color'; tx = n('ShaderNodeTexImage', {0: n('ShaderNodeCombineXYZ', {0: az, 1: n('ShaderNodeMapRange', {0: el, 1: -6.0, 2: 42.0}).outputs[0]})}, image=im, extension='REPEAT', interpolation='Linear')
    cs, ca, cc = n('ShaderNodeSeparateColor', {0: tx.outputs[0]}).outputs; fw = M('MULTIPLY_ADD', M('POWER', t, 6.0), P['cfw'], 1.0); cloud = n.mix(1.0, n.mix(1.0, P['csun'] + (1,), M('MULTIPLY', cs, fw), 'MULTIPLY'), n.mix(1.0, P['camb'] + (1,), ca, 'MULTIPLY'), 'ADD'); full = n.mix(1.0, n.mix(cc, sky, (0, 0, 0, 1)), cloud, 'ADD')
    disc = n('ShaderNodeMapRange', {0: t, 1: math.cos(math.radians(.44)), 2: math.cos(math.radians(.24))}, interpolation_type='SMOOTHSTEP').outputs[0]; full = n.mix(1.0, full, n.mix(1.0, (1.0, .78, .50, 1), M('MULTIPLY', disc, P['disc']), 'MULTIPLY'), 'ADD')
    lp = n('ShaderNodeLightPath'); fill = n('ShaderNodeValue'); fill.outputs[0].default_value = P['amb']; W.sky_fill = fill.outputs[0]; amb = n.mix(1.0, n.mix(n('ShaderNodeMapRange', {0: z, 1: -.02, 2: -.22}).outputs[0], base, P['bounce'] + (1,)), n.mix(1.0, P['ambc'] + (1,), fill, 'MULTIPLY'), 'MULTIPLY');      # from below comes the light of the cloud sea
    see = M('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray'])
    n('ShaderNodeOutputWorld', {0: n('ShaderNodeBackground', {0: n.mix(see, amb, full), 1: 1.0})}); wd.cycles.sampling_method = 'AUTOMATIC'
def air(W): W.haze_len.outputs[0].default_value, W.haze_max.outputs[0].default_value = P['hlen'], P['hmax']; W.haze_cool.outputs[0].default_value, W.haze_warm.outputs[0].default_value = P['cool'] + (1,), P['warm'] + (1,)
def cloudmat(W, name, sigma):
    """Clouds with the light baked in: the grids hold density, sunlight and skylight, so the volume only absorbs and glows, and renders without noise."""
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); n = NT(m.node_tree); M = n.math; a = lambda k: n.attr(k)
    t = n('ShaderNodeVectorMath', {0: n('ShaderNodeNewGeometry').outputs['Incoming'], 1: tuple(-v for v in SV)}, operation='DOT_PRODUCT').outputs['Value']; fw = M('POWER', n('ShaderNodeMapRange', {0: t, 1: 0.0, 2: 1.0}).outputs[0], 6.0)      # clouds glow more when we look towards the sun
    sun = n.mix(1.0, P['csun'] + (1,), M('MULTIPLY', M('MULTIPLY', a('d'), a('s')), M('MULTIPLY_ADD', fw, P['cfw'], 1.0)), 'MULTIPLY'); amb = n.mix(1.0, P['camb'] + (1,), M('MULTIPLY', a('d'), a('a')), 'MULTIPLY'); c = n.mix(1.0, sun, amb, 'ADD')
    f = M('SUBTRACT', 1.0, M('EXPONENT', M('DIVIDE', n('ShaderNodeCameraData').outputs['View Distance'], -P['chaze']))); w = M('POWER', n('ShaderNodeMapRange', {0: t, 1: -1.0, 2: 1.0}).outputs[0], 5.0); hz = n.mix(1.0, n.mix(w, W.haze_cool.outputs[0].default_value, W.haze_warm.outputs[0].default_value), a('d'), 'MULTIPLY')
    e = n('ShaderNodeEmission', {0: n.mix(f, c, hz), 1: sigma}); ab = n('ShaderNodeVolumeAbsorption', {'Color': (0, 0, 0, 1), 'Density': M('MULTIPLY', a('d'), sigma)}); n('ShaderNodeOutputMaterial', {'Volume': n('ShaderNodeAddShader', {0: e, 1: ab})}); m.cycles.volume_step_rate = 1.0; m.cycles.emission_sampling = 'NONE'; return m
def volume(W, file, mat, step, at=(0, 0, 0), size=1.0, yaw=0.0):
    v = bpy.data.volumes.get(file)
    if not v: v = bpy.data.volumes.new(file); v.filepath = os.path.join(ASSETS, file + '.vdb'); v.materials.append(mat); v.render.space = 'WORLD'; v.render.step_size = step; v.render.precision = P['prec']
    ob = W.link(bpy.data.objects.new(file, v)); ob.location, ob.scale, ob.rotation_euler = at, np.broadcast_to(size, 3), (0, 0, yaw); ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False; return ob
WIND = np.array([1.5, .6, 0])
# loose shreds of cloud that pass between camera and island: file, place at the start of the shot, size, turn, speed
SHREDS = {'fly_in': [(0, (196, -236, -62), 1.0, .5, (9, -3, 1)), (1, (250, -300, -40), .62, 1.0, (-7, 3, 1)), (2, (40, -268, -52), 1.1, .1, (8, 2, 0))], 'finale': [(1, (40, -330, 52), .9, .2, (7, 2, 0)), (0, (330, -250, 84), 1.1, 1.1, (-4, 3, 0)), (2, (-60, -300, -40), 1.3, .2, (6, 2, 0))]}
def sea(W):
    """The sea of clouds and its loose shreds, as volumes baked by sky_bake/sea.c. Everything drifts with film time."""
    cy = bpy.context.scene.cycles; cy.volume_biased = True; cy.volume_max_steps = 256; cy.adaptive_min_samples = int(P['few']); m = cloudmat(W, 'sea', .11); move = []; k = '' if W.shot == 'free' else '_' + W.shot      # these copies hold only what the camera of that shot sees
    if W.shot in ('fly_in', 'street', 'pagoda', 'finale', 'free'): move += [(volume(W, 'clouds_near' + k, m, P['step'][0]), np.zeros(3), WIND, 0)] if W.shot != 'street' and P['near'] else []; move += [(volume(W, 'clouds_mid' + k, m, P['step'][1]), np.zeros(3), WIND, 0)] if P['mid'] else []
    def tick(fr):
        for ob, at, v, t0 in move: ob.location = at + v * (fr['t'] - t0)
    W.tick.append(tick)
def shreds(W):
    """The loose shreds as soft pictures that face the camera, two layers deep. As volumes they cost 3 seconds a picture."""
    Q = SHREDS.get(W.shot, [])
    if not Q: return
    Z = np.load(os.path.join(ASSETS, 'shreds.npz')); t0 = next(q[1] for q in L.SHOTS if q[0] == W.shot) / L.FPS; u, v = np.linspace(0, 1, 25), np.linspace(0, 1, 9); U, V = (k.ravel() for k in np.meshgrid(u, v, indexing='ij')); q = (np.arange(24)[:, None] * 9 + np.arange(8)).ravel(); F_ = np.c_[q, q + 9, q + 10, q + 1]; obs = []
    def mat(k):
        im = bpy.data.images.new('shred_' + k, 150, 27, float_buffer=True, alpha=False, is_data=True); im.pixels.foreach_set(np.concatenate([Z[k].transpose(1, 0, 2), np.ones((27, 150, 1))], -1).astype('f4').ravel()); im.pack()
        def build(n):
            M = n.math; c = n('ShaderNodeSeparateColor', {0: n('ShaderNodeTexImage', {0: n('ShaderNodeAttribute', attribute_name='uvw').outputs['Vector']}, image=im, interpolation='Cubic', extension='CLIP').outputs[0]}); t = n('ShaderNodeVectorMath', {0: n('ShaderNodeNewGeometry').outputs['Incoming'], 1: tuple(-v for v in SV)}, operation='DOT_PRODUCT').outputs['Value']; fw = M('POWER', n('ShaderNodeMapRange', {0: t, 1: 0.0, 2: 1.0}).outputs[0], 6.0)
            col = n.mix(1.0, n.mix(1.0, P['csun'] + (1,), M('MULTIPLY', c.outputs[1], M('MULTIPLY_ADD', fw, P['cfw'], 1.0)), 'MULTIPLY'), n.mix(1.0, P['camb'] + (1,), c.outputs[2], 'MULTIPLY'), 'ADD')
            near = n('ShaderNodeMapRange', {0: n('ShaderNodeCameraData').outputs['View Distance'], 1: 18.0, 2: 80.0}, interpolation_type='SMOOTHSTEP').outputs[0]; return M('MULTIPLY', M('MULTIPLY', c.outputs[0], n.attr('clear')), M('MULTIPLY', near, .82)), n('ShaderNodeEmission', {0: col, 1: 1.0})
        return W.mat('shred' + k, build)
    for i, (k, at, size, yaw, vel) in enumerate(Q):
        for j, off in (('b', 20.0), ('a', -20.0)):
            ob = W.mesh(f'shred{i}{j}', np.zeros((225, 3)), F_, [mat(f'k{k}{j}')], True, attrs={'uvw': ('FLOAT_VECTOR', 'POINT', np.c_[U, V, U * 0].astype('f4')), 'clear': ('FLOAT', 'POINT', np.ones(225, 'f4'))}); ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False; obs.append((ob, np.array(at, float), np.array(vel, float), size, off))
    def tick(fr):
        for ob, at, vel, size, off in obs:
            c = at + vel * (fr['t'] - t0); d = c - fr['cam']['pos']; d /= np.linalg.norm(d); r = np.cross(d, [0, 0, 1]); r /= np.linalg.norm(r); up = np.cross(r, d); X = c + d * off * size + r * ((U - .5) * 300 * size)[:, None] + up * ((V - .5) * 54 * size)[:, None]
            ob.data.vertices.foreach_set('co', X.astype('f4').ravel()); ob.data.attributes['clear'].data.foreach_set('value', np.maximum(L.ss(-6, -45, L.edge(X[:, 0], X[:, 1])), L.ss(6, 26, X[:, 2] - 30)).astype('f4')); ob.data.update()
    W.tick.append(tick)
def grade(W):
    sc = bpy.context.scene; v = sc.view_settings; v.view_transform = 'AgX'; v.look = P['look']; v.exposure = P['exp']
    t = bpy.data.node_groups.new('grade', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); n = NT(t); src = n('CompositorNodeRLayers').outputs['Image']
    g = n('CompositorNodeGlare', {0: src}); g.inputs['Type'].default_value = 'Bloom'; g.inputs['Threshold'].default_value = 1.6; g.inputs['Smoothness'].default_value = .5; g.inputs['Strength'].default_value = P['bloom'] * .3; g.inputs['Size'].default_value = .6; g.inputs['Maximum'].default_value = 12.0; g.inputs['Clamp'].default_value = True
    b = n('CompositorNodeGlare', {0: g.outputs[0]}); b.inputs['Type'].default_value = 'Sun Beams'; b.inputs['Threshold'].default_value = 1.1; b.inputs['Smoothness'].default_value = .4; b.inputs['Clamp'].default_value = True; b.inputs['Maximum'].default_value = 5.0; b.inputs['Size'].default_value = .45; b.inputs['Strength'].default_value = 0.0; b.inputs['Tint'].default_value = (1.0, .82, .58, 1)
    def tick(fr):      # soft rays from the sun, only while it is in or near the picture
        c = fr['cam']; f = c['target'] - c['pos']; f = f / np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); z = float(SUN @ f); k = 0.0
        if z > .1: x, y = float(SUN @ r) / z * c['lens'] / 36, float(SUN @ u) / z * c['lens'] / 36 * 16 / 9; k = 1 - float(L.ss(.40, .75, max(abs(x), abs(y)))); b.inputs['Sun Position'].default_value = (x + .5, y + .5)[:len(b.inputs['Sun Position'].default_value)]
        b.inputs['Strength'].default_value = P['beams'] * k; b.mute = k * P['beams'] <= 0
    W.tick.append(tick); h = n('CompositorNodeHueSat', {0: b.outputs[0]}); h.inputs['Saturation'].default_value = P['csat']
    uv = n('CompositorNodeImageCoordinates', {0: src}).outputs['Normalized']; e = n('ShaderNodeVectorMath', {0: uv, 1: (.5, .5, 0)}, operation='SUBTRACT'); r = n('ShaderNodeVectorMath', {0: e, 1: e}, operation='DOT_PRODUCT').outputs['Value']; k = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', r, P['vig'] * 2)); o = n.mix(1.0, h.outputs[0], n('ShaderNodeCombineXYZ', {0: k, 1: k, 2: k}), 'MULTIPLY')
    t.links.new(o, n('NodeGroupOutput').inputs[0]); sc.compositing_node_group = t; sc.render.use_compositing = True; sc.render.compositor_device = 'CPU'
def litair(n):
    """Colour of thin smoke or spray: blue in the shade, warm when we look towards the sun."""
    t = n('ShaderNodeVectorMath', {0: n('ShaderNodeNewGeometry').outputs['Incoming'], 1: tuple(-v for v in SV)}, operation='DOT_PRODUCT').outputs['Value']; w = n.math('POWER', n('ShaderNodeMapRange', {0: t, 1: -.2, 2: 1.0}).outputs[0], 3.0); return n.mix(w, (.50, .52, .66, 1), (1.5, 1.0, .62, 1))
def giveback(W):
    """Hand memory that Python and Blender have freed back to the machine before every picture (Linux only)."""
    try: trim = ctypes.CDLL('libc.so.6').malloc_trim
    except OSError: return
    W.tick.append(lambda fr: trim(0) and None)
def build(W): giveback(W); light(W); world(W); air(W); sea(W); shreds(W); F.islands(W); F.smoke(W, litair); grade(W); split(W) if os.environ.get('SKYSPLIT') else steps(W) if os.environ.get('SKYSTEPS') else None
def split(W):
    """Test aid: linear pictures in threes (lamps and haze only, plus skylight, plus sun), so that sky_bake/tryout.py can mix the light afterwards. Name every camera three times."""
    sc, i = bpy.context.scene, [0]; sc.render.use_compositing = False
    def tick(fr): sc.render.image_settings.file_format = 'OPEN_EXR'; W.sky_fill.default_value = P['amb'] if i[0] % 3 else 0.0; W.sky_sun.energy = P['sun'] if i[0] % 3 == 2 else 0.0; i[0] += 1
    W.tick.append(tick)
def steps(W):
    """Test aid: SKYSTEPS="10,34,256,20;16,50,256,0,.05": step sizes (fine grid, coarse grid), the most steps, step in the loose shreds, noise limit, fewest samples (0 = Blender decides); a size of 0 hides that cloud. One setting per still in turn."""
    q, i = [tuple(map(float, k.split(','))) for k in os.environ['SKYSTEPS'].split(';')], [0]
    def tick(fr):
        a, b, m, c, lim, few = (q[i[0] % len(q)] + (.02, 0)[len(q[i[0] % len(q)]) - 4:])[:6]; i[0] += 1; cy = bpy.context.scene.cycles; cy.volume_max_steps = int(m); cy.adaptive_threshold = lim; cy.adaptive_min_samples = int(few); print('STEPS', a, b, m, c, lim, few, flush=True)
        for o in bpy.data.objects:
            if o.type == 'VOLUME': k = b if o.name.startswith('clouds_mid') else a if o.name.startswith('clouds_near') else c; o.hide_render = not k; o.data.render.step_size = k or 9
    W.tick.append(tick)
