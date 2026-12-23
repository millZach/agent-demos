"""World 3 helper: water, sunlight and materials.
The water is in every material's haze: it takes the red out first, then fades things into blue-green that is light above and deep below, and it carries slanting shafts of light.
One patterned sheet, never seen, stands between the sun and the reef and throws the moving net of light. Net, shafts and haze all scale with the distance they are seen at."""
from w1_mats import H
from w3_geo import *
SUN = dict(sun_dir=(35, -60)); _a, _b = (math.radians(q) for q in SUN['sun_dir'])
LD = np.array([-math.sin(_b) * math.sin(_a), math.cos(_b) * math.sin(_a), -math.cos(_a)]); AX = face_to(-LD)            # the way the light goes; axes of the sheet
WATER = [(-1.0, (.006, .036, .050)), (-.55, (.013, .080, .100)), (-.20, (.026, .150, .172)), (0.0, (.050, .245, .265)), (.12, (.105, .375, .380)), (.32, (.270, .620, .600)), (1.0, (.70, .95, .90))]

def image(name, A):
    """Grey numpy tile -> Blender image."""
    A = np.asarray(A, 'f4'); n, m = A.shape; im = bpy.data.images.new(name, n, m, float_buffer=True, is_data=True); im.pixels.foreach_set(np.concatenate([np.repeat(A.T[..., None], 3, 2), np.ones((m, n, 1), 'f4')], -1).astype('f4').ravel()); im.update(); im.pack(); return im
def shafts(n=256, seed=5):
    """Cross-section of the light under broken water: soft bright spots, seamless."""
    rng = np.random.default_rng(seed); k = np.fft.fftfreq(n, 1 / n); q = np.hypot(k[:, None], k[None, :n // 2 + 1]); F = np.fft.rfft2(rng.normal(size=(n, n))); a = np.fft.irfft2(F * np.exp(-((q - 5) / 3.2) ** 2), (n, n)); b = np.fft.irfft2(F * np.exp(-((q - 15) / 7.0) ** 2), (n, n)); a = a / a.std() + .55 * b / b.std(); return ss(-.35, 1.9, a) ** 1.3

class Sea(World):
    """World whose haze is water. tick sets: v_len (how far you can see), v_oct and v_mix (which size of shafts), time."""
    def _haze(s):
        s.times, s.v_len, s.v_o0, s.v_mix, s.v_d, s.ray_im = [], [], [], [], [], image('W3_rays', shafts())
        def dist(n, m):      # distance through the water, in this world's units; one set of nodes per group, all driven from the same numbers
            sc, of = n('ShaderNodeValue'), n('ShaderNodeValue'); sc.outputs[0].default_value = 1; ln = n('ShaderNodeValue'); ln.outputs[0].default_value = 60; s.v_len.append(ln); return sc, of, m('DIVIDE', m('MAXIMUM', m('SUBTRACT', n('ShaderNodeCameraData').outputs['View Distance'], of), 0), sc), ln
        g = s.haze = bpy.data.node_groups.new('W3_water', 'ShaderNodeTree'); g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader'); n = NT(g); gi, go = n('NodeGroupInput'), n('NodeGroupOutput'); m = lambda op, a, b=0.0: n('ShaderNodeMath', {0: a, 1: b}, operation=op).outputs[0]; vm = lambda op, a, b: n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op)
        s.v_scale, s.v_off, D, ln = dist(n, m); T = m('EXPONENT', m('MULTIPLY', m('DIVIDE', D, ln), -1)); part = m('SUBTRACT', 1, T); fac = m('MULTIPLY', part, n('ShaderNodeLightPath').outputs['Is Camera Ray']); ge = n('ShaderNodeNewGeometry').outputs; back = n('ShaderNodeVectorMath', {0: ge['Incoming']}, operation='NORMALIZE').outputs[0]
        up = m('MULTIPLY', n('ShaderNodeSeparateXYZ', {0: back}).outputs[2], -1); r = n('ShaderNodeValToRGB', {0: m('ADD', m('MULTIPLY', up, .5), .5)}); e = r.color_ramp.elements
        while len(e) < len(WATER): e.new(.5)
        for q, (p, c) in zip(e, WATER): q.position = p * .5 + .5
        for q, (p, c) in zip(r.color_ramp.elements, WATER): q.color = c + (1,)
        left = m('ADD', 1.0, m('MULTIPLY', vm('DOT_PRODUCT', back, (.80, .25, 0)).outputs['Value'], .34))      # a little lighter towards the sun's side
        here = n('ShaderNodeVectorMath', {0: ge['Position'], 3: m('DIVIDE', 1.0, s.v_scale)}, operation='SCALE').outputs[0]; win = n('ShaderNodeTexCoord').outputs['Window']; o0, mx = n('ShaderNodeValue'), n('ShaderNodeValue'); o0.outputs[0].default_value = 1; s.v_o0.append(o0); s.v_mix.append(mx); tm = n('ShaderNodeValue'); s.times.append(tm); tot = None
        for j in range(3):   # three points picked at random along the way through the water: over many samples they add up to smooth shafts
            w = n('ShaderNodeTexWhiteNoise', {'Vector': win, 'W': 1.7 + j * 3.1}, noise_dimensions='4D').outputs; xi = m('DIVIDE', m('ADD', w[0], float(j)), 3.0); t = m('MULTIPLY', m('MULTIPLY', n('ShaderNodeMath', {0: m('SUBTRACT', 1.0, m('MULTIPLY', xi, part)), 1: math.e}, operation='LOGARITHM').outputs[0], -1), ln)
            x = vm('ADD', here, n('ShaderNodeVectorMath', {0: back, 3: m('SUBTRACT', D, t)}, operation='SCALE').outputs[0]).outputs[0]; z = m('MULTIPLY', o0, n('ShaderNodeMix', {0: m('LESS_THAN', n('ShaderNodeSeparateColor', {0: w[1]}).outputs[1], mx), 2: 1.0, 3: .5}).outputs[0])
            q = n('ShaderNodeTexImage', {'Vector': s.ray_uv(n, m, x, z, tm)}, image=s.ray_im).outputs[0]; tot = q if tot is None else m('ADD', tot, q)
        lum = m('MULTIPLY', m('ADD', .48, m('MULTIPLY', tot, 1.75 / 3)), left); em = n('ShaderNodeEmission', {0: r.outputs[0], 1: lum}); g.links.new(n('ShaderNodeMixShader', {0: fac, 1: gi.outputs[0], 2: em}).outputs[0], go.inputs[0])
        # colour filter for everything seen through the water
        g = s.wet = bpy.data.node_groups.new('W3_filter', 'ShaderNodeTree'); g.interface.new_socket('Color', in_out='INPUT', socket_type='NodeSocketColor'); g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor'); n = NT(g); gi, go = n('NodeGroupInput'), n('NodeGroupOutput'); m = lambda op, a, b=0.0: n('ShaderNodeMath', {0: a, 1: b}, operation=op).outputs[0]
        s.f_scale, s.f_off, D, ln = dist(n, m); q = m('MULTIPLY', m('DIVIDE', D, ln), n('ShaderNodeLightPath').outputs['Is Camera Ray']); ex = n('ShaderNodeCombineColor', {i: m('EXPONENT', m('MULTIPLY', q, k)) for i, k in enumerate((-1.05, -.16, -.10))}).outputs[0]; g.links.new(n('ShaderNodeMix', {0: 1.0, 6: gi.outputs[0], 7: ex}, data_type='RGBA', blend_type='MULTIPLY').outputs[2], go.inputs[0])
    @staticmethod
    def ray_uv(n, m, x, z, tm):
        """Where a point sits on the sheet, in tiles: across the light, divided by the size of the shafts."""
        d = lambda a: m('MULTIPLY', n('ShaderNodeVectorMath', {0: x, 1: tuple(a / 1.15)}, operation='DOT_PRODUCT').outputs['Value'], z); return n('ShaderNodeCombineXYZ', {0: m('ADD', d(AX[:, 0]), m('MULTIPLY', tm, .0045)), 1: m('ADD', d(AX[:, 1]), m('MULTIPLY', tm, -.0028))}).outputs[0]
    def see(s, d, t, beat):
        """Set the water for a camera at distance d."""
        for v in s.v_len: v.outputs[0].default_value = 5.2 * d ** .82 * (1 + .38 * float(ss(3, 15, d)))
        L = math.log2(d); k = math.floor(L)
        for v in s.v_o0: v.outputs[0].default_value = 2.0 ** -k
        for v in s.v_mix: v.outputs[0].default_value = L - k          # share of the next size up
        for v in s.v_d: v.outputs[0].default_value = d
        s.v_out.outputs[0].default_value = float(ss(9, 34, d))      # from far out the water is coloured by place, from inside by direction
        for v in s.times: v.outputs[0].default_value = t
        s.f_scale.outputs[0].default_value, s.f_off.outputs[0].default_value = s.v_scale.outputs[0].default_value, s.v_off.outputs[0].default_value; s.beat.outputs[0].default_value = beat

class S3(H):
    """H, with the water's colour filter on every base colour."""
    W = None
    def wet(s, col): return s.n('ShaderNodeGroup', {0: srgb(col) if isinstance(col, str) else col}, node_tree=S3.W.wet).outputs[0]
    def pbr(s, col, rough=.85, nrm=None, metal=0.0, spec=.12, **kw): return super().pbr(s.wet(col), rough, nrm, metal, spec, **kw)
    def thin(s, col, amt=.35, rough=.8, nrm=None): return super().thin(s.wet(col), amt, rough, nrm)
    def tint(s): return s.att('tint', kind='INSTANCER')
    def va(s): return s.att('va')
    def scale_col(s, c, k): return s.n('ShaderNodeVectorMath', {0: c, 3: k}, operation='SCALE').outputs[0]
    def ph(s, off=0.0): return s.m('FRACT', s.m('ADD', s.orn(), off))
# palette of living things: ochre, dusty rose, plum, sand, sea green, rust, cream, slate blue, olive, mauve
LIFE = ['c08a3e', 'b4655c', '74485e', 'c9a878', '7a8a6c', 'a3563a', 'd6c09c', '5f7584', 'bf7a5c', '94687f']

def light_sheet(W, C):
    """The moving net: two layers of the solved caustic slide over each other. Its mesh size follows the distance from the centre, so the net is as fine as the things it falls on."""
    ob = W.mesh('net', np.array([[-62, -62, 0], [62, -62, 0], [62, 62, 0], [-62, 62, 0]], float), np.array([[0, 1, 2, 3]])); m = bpy.data.materials.new('W3_net')
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); n = NT(m.node_tree); h = H(n); tm = n('ShaderNodeValue'); W.times.append(tm); tm = tm.outputs[0]; d = n('ShaderNodeValue'); d.outputs[0].default_value = 10; W.v_d.append(d); W.beat = n('ShaderNodeValue'); o = h.obj(); x = h.xyz(o); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', x[0], x[0]), h.m('MULTIPLY', x[1], x[1])))
    L = h.m('LOGARITHM', h.m('MAXIMUM', r, .20), 2.0); k = h.m('FLOOR', L); f = h.mr(h.m('SUBTRACT', L, k), .15, .85); im = image('W3_caustic', C); tot = []
    for j in (0, 1):
        z = h.m('DIVIDE', 1.0, h.m('MULTIPLY', .62, h.m('POWER', 2.0, h.m('ADD', k, float(j))))); u, v = h.m('MULTIPLY', x[0], z), h.m('MULTIPLY', x[1], z); ko = h.m('MULTIPLY', h.m('ADD', k, float(j)), .37)
        a = n('ShaderNodeTexImage', {'Vector': h.comb(h.m('ADD', h.m('ADD', u, ko), h.m('MULTIPLY', tm, .030)), h.m('ADD', v, h.m('MULTIPLY', tm, .017)))}, image=im).outputs[0]
        b = n('ShaderNodeTexImage', {'Vector': h.comb(h.m('ADD', h.m('SUBTRACT', h.m('MULTIPLY', u, .71), h.m('MULTIPLY', v, .83)), h.m('MULTIPLY', tm, -.024)), h.m('ADD', h.m('ADD', h.m('MULTIPLY', u, .83), h.m('MULTIPLY', v, .71)), h.m('ADD', ko, h.m('MULTIPLY', tm, .021))))}, image=im).outputs[0]
        tot.append(h.m('ADD', h.m('MULTIPLY', h.m('MINIMUM', a, b), .85), h.m('MULTIPLY', h.m('ADD', a, b), .24)))
    c = h.m('ADD', h.m('MULTIPLY', tot[0], h.m('SUBTRACT', 1.0, f)), h.m('MULTIPLY', tot[1], f)); o0, mx = n('ShaderNodeValue'), n('ShaderNodeValue'); W.v_o0.append(o0); W.v_mix.append(mx); ray = []
    for q in (1.0, .5): uv = h.comb(h.m('ADD', h.m('MULTIPLY', x[0], h.m('MULTIPLY', o0, q / 1.15)), h.m('MULTIPLY', tm, .0045)), h.m('ADD', h.m('MULTIPLY', x[1], h.m('MULTIPLY', o0, q / 1.15)), h.m('MULTIPLY', tm, -.0028))); ray.append(n('ShaderNodeTexImage', {'Vector': uv}, image=W.ray_im).outputs[0])
    sh = h.m('ADD', h.m('MULTIPLY', ray[0], h.m('SUBTRACT', 1.0, mx)), h.m('MULTIPLY', ray[1], mx)); pool = h.mr(h.m('DIVIDE', r, d), .10, .58, 1.0, 0.0); far = h.mr(d, 5.0, 14.0); big = h.m('ADD', h.mr(far, 0, 1, .24, .15, False), h.m('MULTIPLY', h.m('MAXIMUM', h.mr(sh, .12, .80, 0, 1.0), h.m('MULTIPLY', pool, 1.08)), h.mr(far, 0, 1, .82, .80, False))); big = h.m('MULTIPLY', big, h.m('SUBTRACT', 1.0, h.m('MULTIPLY', far, h.mr(h.m('DIVIDE', r, d), .30, .85, 0, .38))))
    lit = h.m('MULTIPLY', h.m('MULTIPLY', h.m('ADD', .20, h.m('MULTIPLY', h.m('MINIMUM', c, 3.2), .60)), big), h.m('ADD', .5, h.m('MULTIPLY', W.beat, .035))); n('ShaderNodeOutputMaterial', {0: n('ShaderNodeBsdfTransparent', {0: h.comb(lit, lit, lit)})}); ob.data.materials.append(m)
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = mathutils.Matrix(AX.tolist()).to_quaternion(); ob.location = -LD * 75
    for q in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'): setattr(ob, q, False)
    W.net = ob; return im
def backdrop(W, im):
    """Open water all round, with the underside of the rippled surface showing at the top. Seen from inside only."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=39.6); bmesh.ops.reverse_faces(bm, faces=bm.faces); me = bpy.data.meshes.new('W3_open_water'); bm.to_mesh(me); bm.free(); me.shade_smooth()
    def f(n):
        h = H(n); tm = n('ShaderNodeValue'); W.times.append(tm); ge = n('ShaderNodeNewGeometry').outputs; W.v_out = n('ShaderNodeValue'); nz = lambda q: h.n('ShaderNodeVectorMath', {0: q}, operation='NORMALIZE').outputs[0]; v = h.xyz(nz(h.n('ShaderNodeMix', {0: W.v_out, 4: h.n('ShaderNodeVectorMath', {0: ge['Incoming'], 3: -1.0}, operation='SCALE').outputs[0], 5: nz(h.obj())}, data_type='VECTOR').outputs[1])); up = v[2]; q = h.m('MAXIMUM', h.m('ADD', up, .05), .04); u = h.m('DIVIDE', v[0], q); w = h.m('DIVIDE', v[1], q)
        a = n('ShaderNodeTexImage', {'Vector': h.comb(h.m('ADD', h.m('MULTIPLY', u, .31), h.m('MULTIPLY', tm, .012)), h.m('MULTIPLY', w, .31))}, image=im).outputs[0]; b = n('ShaderNodeTexImage', {'Vector': h.comb(h.m('MULTIPLY', u, .74), h.m('ADD', h.m('MULTIPLY', w, .74), h.m('MULTIPLY', tm, .02)))}, image=im).outputs[0]; net = h.m('MULTIPLY', h.mr(h.m('ADD', h.m('MULTIPLY', a, .6), h.m('MULTIPLY', b, .4)), .5, 4.2), h.mr(up, .05, .50)); t = h.mr(up, -.05, .40)
        em = n('ShaderNodeEmission', {0: h.mix(h.m('MULTIPLY', net, h.m('SUBTRACT', .42, h.m('MULTIPLY', W.v_out, .28))), h.mix(t, h.mix(h.mr(up, -.04, -.80), (.050, .245, .265, 1), (.008, .050, .066, 1)), (.27, .62, .60, 1)), (.66, .94, .89, 1)), 1: 1.0}); return h.m('SUBTRACT', 1.0, ge['Backfacing']), em
    me.materials.append(W.mat('open_water', f)); ob = W.link(bpy.data.objects.new(me.name, me))
    for q in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'): setattr(ob, q, False)
    W.back = ob

def make(W):
    S3.W = W; M = W.M = {}
    def mat(name, f): M[name] = W.mat(name, lambda n: f(S3(n)))
    def live(h, dark=.40, tip='e4d8bd', amt=.62, vary=.35):
        """Colour of a colony: its own from the palette, uneven, dark in the middle and pale at the growing ends."""
        o = h.obj(); t = h.tint(); c = h.pal(h.m('FRACT', t), LIFE); c2 = h.pal(h.m('FRACT', h.m('ADD', t, .31)), LIFE); n1 = h.noise(o, 1.7, 4, .6); c = h.mix(h.m('MULTIPLY', h.mr(n1, .45, .75), vary), c, c2); v = h.va(); c = h.scale_col(c, h.mr(v, -.1, .55, dark, 1.12)); c = h.mix(h.m('MULTIPLY', h.mr(v, .55, 1.05), amt), c, tip); return h.scale_col(c, h.mr(h.orn(), 0, 1, .78, 1.18, False)), o
    def coral(h): c, o = live(h); p = h.vor(o, 34); c = h.scale_col(c, h.mr(p, .0, .5, 1.16, .80)); return h.pbr(c, .9, h.bump(h.m('MULTIPLY', p, -1), .012, .8))
    mat('coral', coral)
    def fan(h): c, o = live(h, .55, 'd9c2b4', .35, .2); return h.thin(c, .30, .9)
    mat('fan', fan)
    def brain(h): o = h.obj(); v = h.va(); c = h.pal(h.m('FRACT', h.tint()), ['b08a5e', 'a67a62', '9c8a64', '8d7a6a', 'b59a6c', '8f8f6c']); c = h.mix(h.mr(h.noise(o, 2.2, 4), .4, .7, 0, .5), c, '7b6a4a'); c = h.mix(h.mr(v, .25, .7), h.scale_col(h.mix(.35, c, '6e5f46'), .74), c); return h.pbr(h.mix(h.mr(v, .85, 1.0, 0, .18), c, 'd8c99c'), .85, h.bump(h.vor(o, 60), .006))
    mat('brain', brain)
    def sponge(h): c, o = live(h, .75, 'd9b27c', .25, .25); w = h.noise(o, 9, 4, .65); return h.pbr(h.scale_col(h.mix(h.m('GREATER_THAN', .0, h.va()), c, h.scale_col(c, .25)), h.mr(w, .3, .7, .7, 1.15)), .95, h.bump(w, .05))
    mat('sponge', sponge)
    def anem(h): t = h.tint(); c = h.pal(h.m('FRACT', t), ['8f9a78', 'b7a583', '7c6f86', 'a8846a']); c = h.scale_col(c, h.mr(h.va(), -.2, .8, .40, 1.0)); return h.thin(h.mix(h.mr(h.va(), .6, 1.0, 0, .8), c, h.pal(h.m('FRACT', h.m('ADD', t, .3)), ['9d6f86', 'd9cfae', 'b98f6d', 'c9c2a4'])), .25, .6)
    mat('anem', anem)
    def kelp(h): r = h.m('FRACT', h.m('ADD', h.rnd(), h.orn())); c = h.ramp(r, [(0, '655c28'), (.35, '8a7836'), (.7, 'a38a48'), (1, '74662f')]); c = h.scale_col(c, h.mr(h.noise(h.obj(), 14, 3), .3, .7, .75, 1.2)); return h.thin(c, .45, .6)
    mat('kelp', kelp)
    def rocky(h, o, k=1.0): a, b = h.noise(o, 1.3 * k, 6, .65), h.noise(o, 4.1 * k, 5, .7); c = h.ramp(a, [(.28, '4c4741'), (.46, '786f60'), (.60, '938570'), (.75, '6d5f5c')]); c = h.mix(h.mr(b, .56, .68, 0, .75), c, '8c5e63'); c = h.mix(h.mr(h.noise(o, 2.3 * k, 5, .7), .56, .70, 0, .7), c, '5f6b48'); return h.mix(h.mr(b, .28, .40, .6, 0), c, '35322e'), a, b
    def rock(h): o = h.obj(); c, a, b = rocky(h, o); return h.pbr(h.scale_col(c, h.mr(h.va(), -.2, .6, .55, 1.1)), .95, h.bump(h.m('ADD', a, h.m('MULTIPLY', b, .5)), .12))
    mat('rock', rock)
    def ground(h):
        g = h.att('lp', 'Vector'); s = h.att('sand'); o = h.obj(); x = h.xyz(o); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', x[0], x[0]), h.m('MULTIPLY', x[1], x[1]))); c, a, b = rocky(h, g, 6.0); f = h.noise(g, 60, 6, .7); c = h.mix(h.mr(f, .55, .72, 0, .55), c, 'b7a98c'); lm = h.noise(g, 24, 5, .65); c = h.mix(h.mr(lm, .54, .66, 0, .75), c, h.ramp(h.noise(g, 3.1, 2), [(.35, '9b6a5a'), (.48, '7d6d45'), (.58, '7a5570'), (.7, '6f7d5d')])); c = h.scale_col(c, h.mr(h.va(), 0, 1, .42, .98))
        n1 = h.noise(g, 5, 5, .6); sc = h.ramp(n1, [(.3, '9a8066'), (.5, 'bb9f80'), (.7, 'd0b898')]); sc = h.mix(h.mr(h.noise(g, 34, 5, .7), .57, .72, 0, .35), sc, '857a5f'); rip = h.m('SINE', h.m('ADD', h.att('rp'), h.m('MULTIPLY', h.noise(g, 9, 3, .5), 26.0))); rip = h.m('POWER', h.m('ADD', .5, h.m('MULTIPLY', rip, .5)), 1.5); amp = h.mr(h.noise(g, 2.6, 2), .36, .58, .25, 1.0); sc = h.scale_col(sc, h.m('ADD', .90, h.m('MULTIPLY', h.m('MULTIPLY', rip, amp), .16))); k = h.mr(h.m('ADD', s, h.m('MULTIPLY', h.m('SUBTRACT', f, .5), .9)), .38, .62)
        ht = h.m('ADD', h.m('MULTIPLY', h.m('MULTIPLY', rip, amp), h.m('MULTIPLY', k, .0042)), h.m('MULTIPLY', h.m('ADD', h.m('MULTIPLY', f, .012), h.m('MULTIPLY', lm, .014)), h.m('SUBTRACT', 1.0, k))); ht = h.m('ADD', ht, h.m('MULTIPLY', h.noise(g, 190, 3, .6), .0012)); nb = h.n('ShaderNodeBump', {'Height': ht, 'Distance': h.m('MULTIPLY', r, h.size()), 'Strength': 1.0}).outputs[0]
        far = h.n('ShaderNodeVectorMath', {0: o}, operation='LENGTH').outputs[1]; mk = h.m('ADD', h.mr(x[2], -9.5, -1.2), h.m('MULTIPLY', h.m('SUBTRACT', lm, .5), .25)); edge = h.m('SUBTRACT', 1.0, h.m('MULTIPLY', h.mr(h.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs[1], .58, .95), h.mr(far, 23.0, 31.0))); return h.m('MULTIPLY', edge, h.m('MULTIPLY', h.m('MINIMUM', h.m('MAXIMUM', mk, 0.0), 1.0), h.mr(far, 39.0, 35.2))), h.pbr(h.mix(k, c, sc), .95, nb)      # the reef goes down into the dark and fades out before it meets the glass
    mat('ground', ground)
    mat('urchin', lambda h: h.pbr(h.mix(h.mr(h.va(), -.3, 1), '17101c', '4a3448'), .5, spec=.3)); mat('star', lambda h: h.pbr(h.mix(h.mr(h.vor(h.obj(), 9), .05, .25), 'd9bd8c', h.pal(h.orn(), ['9c5231', 'b5803f', '7d4552', 'a9683c'])), .85, h.bump(h.vor(h.obj(), 9), -.03))); mat('barn', lambda h: h.pbr(h.mix(h.mr(h.va(), -.4, .9), '3c352d', h.mix(h.noise(h.obj(), 5, 3), 'a99f8a', 'd6ccb4')), .9, h.bump(h.noise(h.obj(), 12, 3), .05)))
    # ---- the clam
    def shell(h):
        o = h.obj(); v = h.va(); a, b = h.noise(o, 9, 6, .65), h.noise(o, 38, 5, .7); c = h.ramp(h.m('ADD', v, h.m('MULTIPLY', h.m('SUBTRACT', a, .5), .5)), [(.10, '6f6350'), (.35, 'a3937a'), (.65, 'cbbd9f'), (1.0, 'e6dcc4')]); alg = h.m('MULTIPLY', h.mr(a, .50, .66), h.mr(v, 1.0, .45)); c = h.mix(h.m('MULTIPLY', alg, .75), c, '5f6745'); c = h.mix(h.mr(b, .58, .70, 0, .6), c, '8f6468'); ly = h.noise(h.map(o, (1, 1, 7)), 11, 5, .65); c = h.mix(h.mr(ly, .46, .66, 0, .55), c, '9a7f63'); c = h.mix(h.mr(h.noise(h.map(o, (1, 1, 5)), 26, 4, .6), .56, .70, 0, .45), c, '6f7358'); c = h.mix(h.mr(h.noise(o, 80, 4, .7), .55, .72, 0, .4), c, '5d523f'); return h.pbr(c, .88, h.bump(h.m('ADD', b, h.m('MULTIPLY', h.noise(o, 130, 4, .7), .6)), .0035), spec=.2)
    mat('shell', shell)
    def pearly(h, o, v, k=1.0):
        """Mother of pearl: cream that turns rose and green as you move round it."""
        fr = h.n('ShaderNodeLayerWeight', {'Blend': .45}).outputs[1]; w = h.noise(o, 3.4 * k, 4, .5, 1.2); s = h.m('ADD', h.m('MULTIPLY', fr, 1.3), h.m('MULTIPLY', w, 1.5)); c = h.ramp(h.m('FRACT', s), [(0, 'e9e1d2'), (.22, 'e3cfc8'), (.42, 'd9d3de'), (.60, 'c9dbd4'), (.80, 'e6dfc8'), (1.0, 'e9e1d2')]); return h.mix(.22, c, 'e9ddcc')
    def nacre(h):
        o = h.obj(); v = h.va(); c = pearly(h, o, v); c = h.mix(.60, c, h.ramp(h.m('FRACT', h.m('ADD', h.m('MULTIPLY', v, 1.7), h.m('MULTIPLY', h.noise(o, 3.2, 4, .55), 1.5))), [(0, 'd9c4a6'), (.20, 'd6ab9f'), (.40, 'b99fb4'), (.58, '9fb9b4'), (.78, 'c3c39c'), (1.0, 'd9c4a6')])); line = h.m('POWER', h.m('ADD', .5, h.m('MULTIPLY', h.m('SINE', h.m('ADD', h.m('MULTIPLY', v, 260), h.m('MULTIPLY', h.noise(o, 5, 2), 7))), .5)), 2.0); c = h.mix(h.mr(v, .84, 1.0, 0, .75), c, 'a98f74'); c = h.mix(h.mr(h.noise(o, 7, 6, .7), .55, .75, 0, .35), c, 'b9a88c'); return h.pbr(h.scale_col(c, h.m('SUBTRACT', 1.0, h.m('MULTIPLY', line, .045))), h.mr(h.noise(o, 12, 3), .3, .7, .16, .34), h.bump(h.m('ADD', h.m('MULTIPLY', line, .12), h.noise(o, 16, 4)), .0022), spec=.6, Coat_Weight=.5, Coat_Roughness=.12)
    mat('nacre', nacre)
    def flesh(h):
        o = h.obj(); v = h.va(); a = h.noise(o, 11, 4, .6); c = h.ramp(h.m('ADD', v, h.m('MULTIPLY', h.m('SUBTRACT', a, .5), .16)), [(.30, 'd2b09c'), (.50, 'b98a7c'), (.66, '8a5c62'), (.80, '5b3d4d'), (.90, '4a3a46'), (.97, '6d7f74'), (1.0, 'b59a62')]); sp = h.vor(h.n('ShaderNodeVectorMath', {0: o, 1: h.scale_col(h.n('ShaderNodeTexNoise', {'Vector': o, 'Scale': 30}).outputs[1], .03)}, operation='ADD').outputs[0], 62); on = h.mr(v, .62, .86); c = h.mix(h.m('MULTIPLY', h.mr(sp, .34, .16), h.m('MULTIPLY', on, .85)), c, h.mix(h.noise(o, 6, 2), '7f9e92', 'c0a873')); ve = h.mr(h.noise(h.map(o, (1, 1, .3)), 46, 4, .6), .52, .66, 0, .35); c = h.mix(h.m('MULTIPLY', ve, h.mr(v, .7, .4)), c, '9b5f5c')
        return h.pbr(c, .42, h.bump(h.m('ADD', h.noise(o, 55, 4, .6), h.m('MULTIPLY', sp, h.m('MULTIPLY', on, -.6))), .0035), spec=.4, Subsurface_Weight=.22, Subsurface_Scale=.012, Subsurface_Radius=(1.0, .45, .32))
    mat('flesh', flesh); mat('dark', lambda h: h.pbr(h.mix(h.noise(h.obj(), 20, 4), '1c1512', '3a2b22'), .7))
    # ---- buildings, gear, people, animals
    def stone(h):
        """Carved coral limestone: cream to rose, stained, greened where it is old."""
        o = h.obj(); k = h.orn(); c = h.mix(h.mr(h.noise(o, .22, 5, .65), .42, .78), h.pal(h.m('FRACT', h.m('ADD', k, h.m('MULTIPLY', h.rnd(), .12))), ['c9a482', 'd3b78c', 'b98470', 'c7a996', 'c08f5e', 'a79a80', 'bf8a7c']), 'd3bb98'); c = h.mix(h.mr(h.noise(o, .9, 6, .7), .52, .72, 0, .55), c, '8a7560'); c = h.mix(h.mr(h.noise(h.map(o, (1, 1, .3)), .55, 5, .7), .54, .70, 0, .5), c, '66704e'); c = h.scale_col(c, h.mr(h.va(), .3, 1.0, .50, 1.10)); return h.pbr(c, .9, h.bump(h.m('ADD', h.noise(o, 3.5, 5, .7), h.vor(o, 5)), .05))
    mat('stone', stone)
    def pearl(h): o = h.obj(); v = h.va(); c = pearly(h, h.map(o, (.09, .09, .09)), v, 1.0); c = h.mix(h.mr(v, .75, .35, 0, .5), c, 'a98e74'); c = h.mix(h.mr(h.noise(o, .5, 5, .65), .55, .72, 0, .45), c, '8f8468'); c = h.n('ShaderNodeMix', {0: .62, 6: c, 7: h.pal(h.m('FRACT', h.tint()), ['f3e9da', 'd9a894', 'e8cf9c', 'b9c4b4', 'f0dcc8', 'c98f7c', 'd8c6b8'])}, data_type='RGBA', blend_type='MULTIPLY').outputs[2]; return h.pbr(c, .28, h.bump(h.noise(o, 1.2, 3), .05), spec=.5, Coat_Weight=.3, Coat_Roughness=.15)
    mat('pearl', pearl)
    def glass(h): fr = h.n('ShaderNodeFresnel', {'IOR': 1.28}).outputs[0]; g_ = h.n('ShaderNodeBsdfGlossy', {'Color': (.85, 1, .98, 1), 'Roughness': .06}).outputs[0]; return h.m('ADD', .06, h.m('MULTIPLY', fr, .85)), h.n('ShaderNodeMixShader', {0: .28, 1: g_, 2: h.pbr('8fb0a6', .4)}).outputs[0]
    mat('glass', glass); mat('float', lambda h: (h.m('ADD', .22, h.m('MULTIPLY', h.n('ShaderNodeFresnel', {'IOR': 1.4}).outputs[0], .75)), h.pbr(h.mix(h.noise(h.obj(), .3, 3), '7fa39a', 'b9c7b0'), .12, spec=.6)))
    def metal(col, hi, green, amt, ro):
        def f(h): o = h.obj(); a = h.noise(o, 1.1, 6, .7); c = h.mix(h.noise(o, .4, 4), col, hi); p = h.mr(a, .60 - amt * .25, .72 - amt * .20); return h.n('ShaderNodeMixShader', {0: p, 1: h.pbr(c, ro, h.bump(h.noise(o, 5, 3), .02), metal=1.0), 2: h.pbr(h.mix(h.noise(o, 3, 4), green, 'a3b39a'), .85)}).outputs[0]
        return f
    mat('brass', metal('8a6a36', 'b8935a', '5f7f70', .45, .34)); mat('copper', metal('8f5538', 'b9785a', '5c8577', .30, .36)); mat('lead', lambda h: h.pbr('3a3d40', .6, metal=.5, spec=.3))
    def window(h, lo, hi, share, st):
        """Few windows are lit, each to its own dim level; the rest are dark water-glass."""
        f = h.m('FRACT', h.m('ADD', h.m('MULTIPLY', h.rnd(), 17.31), h.m('MULTIPLY', h.orn(), 91.7))); on = h.m('LESS_THAN', f, share); z = h.mr(h.m('FRACT', h.m('MULTIPLY', f, 37.7)), 0, 1, lo, hi, False); return h.pbr(h.mix(on, '16272b', '6a4a28'), .2, spec=.5, Emission_Color=h.mix(h.m('FRACT', h.m('MULTIPLY', f, 91.3)), 'ff9c48', 'ffc283'), Emission_Strength=h.m('MULTIPLY', h.m('MULTIPLY', h.m('MULTIPLY', on, z), st), h.mr(h.noise(h.obj(), 1.1, 3), .32, .68, .25, 1.35)))
    mat('lit', lambda h: window(h, .20, 1.0, .27, .90)); mat('litdoor', lambda h: window(h, .5, 1.0, .8, .75)); mat('shade', lambda h: h.pbr('141d1f', .7))
    mat('room', lambda h: h.pbr(h.mix(h.noise(h.map(h.obj(), (.2, .2, .2)), 1.0, 3), 'd8c3a0', 'e6d8c0'), .5, Emission_Color=srgb('ffad62'), Emission_Strength=h.mr(h.rnd(), .25, 1.0, .04, .55)))
    mat('lamp', lambda h: h.pbr('e8c890', .4, Emission_Color=srgb('ffbe78'), Emission_Strength=h.m('MULTIPLY', h.mr(h.orn(), 0, 1, .7, 1.3), 2.6)))
    def ink(name, cols, rough=.85, spec=.15): mat(name, lambda h: h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))), cols), rough, spec=spec))
    ink('suit', ['b99a63', '8c5a3a', 'c9b894', '5b6a6c', 'a5784a', '6e5f48', 'd0c3a4', '7a4a3c']); ink('cloth', ['93452f', 'c9b48c', '6b7a7c', 'b98a44']); ink('skin', ['b98868', '8a5c42', 'd0a482', '6e4632']); ink('hair', ['1c1512', '3a281c', '6a5a4a']); ink('roof', ['5c7f78', '4f6f72', '7a8f80', '8a6a58']); mat('visor', lambda h: h.pbr('0c1518', .08, spec=.8)); mat('moss', lambda h: h.pbr(h.mix(h.noise(h.obj(), 2, 4), '4c5c34', '7d8450'), .9))
    mat('wood', lambda h: h.pbr(h.scale_col(h.mix(h.noise(h.map(h.obj(), (1, 1, .2)), 3, 4), '6b4e34', '9b7a54'), h.mr(h.rnd(), 0, 1, .7, 1.25)), .8)); mat('rope', lambda h: h.pbr(h.mix(h.noise(h.obj(), 4, 3), '6b5a40', '93835f'), .9))
    def tiger(h): o = h.obj(); c = h.mix(h.m('MULTIPLY', h.va(), h.mr(h.noise(o, .7, 4), .25, .5, .6, 1)), 'e0d2b6', h.mix(h.orn(), '8a4a2c', '7a3c30')); c = h.mix(h.mr(h.noise(o, .6, 5, .7), .56, .72, 0, .5), c, '6d7554'); return h.pbr(c, .35, h.bump(h.noise(o, 1.4, 4), .04), spec=.4, Coat_Weight=.3, Coat_Roughness=.2)
    mat('tiger', tiger)
    def skinned(back, belly, spot, k, amt): return lambda h: h.pbr(h.mix(h.mr(h.m('ADD', h.va(), h.m('MULTIPLY', h.m('SUBTRACT', h.noise(h.obj(), k, 4, .65), .5), .6)), .52, .72), h.mix(h.mr(h.vor(h.obj(), k * 2.2), .10, .22, amt, 0), back, spot), belly), .55, h.bump(h.noise(h.obj(), k * 3, 4), .05), spec=.25)
    mat('whale', skinned('2f3b44', 'b9b8aa', '7c8688', .9, .55)); mat('manta', skinned('434b52', 'c9c4b2', '7b807c', 1.1, .5)); mat('turtle', skinned('5d5432', 'b5a573', '8a7a44', 5.0, .8))
    mat('fish', lambda h: h.pbr(h.mix(h.mr(h.va(), .35, .75), h.pal(h.tint(), ['5f6f72', '8a7248', '6f5a4c', '54646c']), 'd0cbb4'), .38, metal=.25, spec=.5)); mat('jelly', lambda h: (h.m('ADD', .16, h.m('MULTIPLY', h.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs[1], .5)), h.thin(h.mix(h.tint(), 'd9c8b4', 'b897a0'), .5, .5)))
    def statue(h): o = h.obj(); c, a, b = rocky(h, o, 1.2); c = h.mix(.55, c, '9b947f'); up = h.xyz(h.n('ShaderNodeNewGeometry').outputs['Normal'])[2]; c = h.mix(h.m('MULTIPLY', h.mr(up, .1, .8), .55), c, 'b7aa88'); c = h.mix(h.mr(h.noise(o, 2.4, 5, .7), .52, .66, 0, .7), c, '5c6842'); return h.pbr(c, .95, h.bump(h.m('ADD', a, h.noise(o, 12, 5, .7)), .06))
    mat('statue', statue); mat('mote', lambda h: (.45, h.n('ShaderNodeEmission', {0: (.55, .72, .66, 1), 1: .55}).outputs[0])); mat('bubble', lambda h: (h.m('ADD', .10, h.m('MULTIPLY', h.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs[1], .85)), h.n('ShaderNodeBsdfGlossy', {'Color': (.9, 1, 1, 1), 'Roughness': .08}).outputs[0]))
    mat('paver', lambda h: h.pbr(h.scale_col(h.mix(h.mr(h.noise(h.obj(), 26, 5, .7), .45, .70, 0, .6), h.pal(h.m('FRACT', h.m('MULTIPLY', h.rnd(), 7.31)), ['8f6656', '5c4d48', 'a08562', '56625f', '7d4f44', 'b09a78']), '857a60'), h.mr(h.rnd(), 0, 1, .78, 1.08)), .6, h.bump(h.noise(h.obj(), 90, 5, .7), .0012), spec=.3))
    def beam(h):
        a = h.n('ShaderNodeAttribute', attribute_name='bm').outputs['Color']; q = h.n('ShaderNodeSeparateColor', {0: a}).outputs; u, v, s = q[0], q[1], q[2]; tm = h.n('ShaderNodeValue'); W.times.append(tm); c = h.m('SUBTRACT', h.m('MULTIPLY', u, 2.0), 1.0); st = h.n('ShaderNodeTexNoise', {'Vector': h.comb(h.m('ADD', h.m('MULTIPLY', u, 5.0), h.m('MULTIPLY', s, 90.0)), h.m('MULTIPLY', tm, .10), h.m('MULTIPLY', v, .35)), 'Scale': 1.0, 'Detail': 3.0}).outputs[0]
        k = h.m('MULTIPLY', h.m('EXPONENT', h.m('MULTIPLY', h.m('MULTIPLY', c, c), -4.0)), h.mr(st, .34, .70)); k = h.m('MULTIPLY', k, h.m('MULTIPLY', h.mr(v, .0, .22), h.mr(v, 1.0, .40))); return h.m('MULTIPLY', k, h.mr(s, 0, 1, .14, .30)), h.n('ShaderNodeEmission', {0: (.44, .86, .80, 1), 1: 1.05})
    mat('beam', beam); M['_pearly'] = pearly; return M
