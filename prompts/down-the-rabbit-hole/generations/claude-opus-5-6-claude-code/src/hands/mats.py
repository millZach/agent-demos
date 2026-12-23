"""Skin, nail and cotton materials."""
import bpy, os


class G:
    def __init__(self, name):
        old = bpy.data.materials.get(name)
        if old: bpy.data.materials.remove(old)
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.b = self.t.nodes['Principled BSDF']

    def n(self, k, **kw):
        x = self.t.nodes.new('ShaderNode' + k)
        for a, v in kw.items(): setattr(x, a, v)
        return x

    def l(self, a, b):
        self.t.links.new(a, b)

    def attr(self, name, vec=False):
        x = self.n('Attribute', attribute_name=name); return x.outputs['Vector' if vec else 'Fac']

    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket): self.l(v, sock)
        else: sock.default_value = v

    def math(self, op, a, b=0., c=0., clamp=False):
        x = self.n('Math', operation=op, use_clamp=clamp); self.set(x.inputs[0], a); self.set(x.inputs[1], b)
        if op == 'MULTIPLY_ADD': self.set(x.inputs[2], c)
        return x.outputs[0]

    def mix(self, f, a, b, mode='MIX'):
        x = self.n('Mix', data_type='RGBA', blend_type=mode); s = [i for i in x.inputs if i.enabled]
        self.set(s[0], f)
        for k, v in ((s[1], a), (s[2], b)): self.set(k, v if isinstance(v, bpy.types.NodeSocket) else (*v, 1.))
        return [o for o in x.outputs if o.enabled][0]

    def ramp(self, x, lo, hi, a=0., b=1.):
        r = self.n('MapRange', interpolation_type='SMOOTHSTEP'); self.set(r.inputs[0], x)
        for i, v in zip((1, 2, 3, 4), (lo, hi, a, b)): r.inputs[i].default_value = v
        return r.outputs[0]

    def noise(self, vec, scale, detail=2., rough=.5):
        x = self.n('TexNoise'); self.l(vec, x.inputs['Vector']); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough
        return x.outputs[0]

    def bump(self, h, dist, strength=1., nrm=None):
        x = self.n('Bump'); x.inputs['Strength'].default_value = strength; x.inputs['Distance'].default_value = dist; self.l(h, x.inputs['Height'])
        if nrm is not None: self.l(nrm, x.inputs['Normal'])
        return x.outputs[0]


def skin(nmap=None):
    g = G('HND_skin'); b = g.b; r = g.attr('rest', True)              # rest position in millimetres: the pattern rides on the skin
    pink, palm, cre, knu, tip, fold, bed = [g.attr(k) for k in ('pink', 'palm', 'crease', 'knuckle', 'tip', 'fold', 'bed')]
    big = g.noise(r, .055, 2.); mid = g.noise(r, .22, 3., .55); fine = g.noise(r, 1.1, 2.)
    c = g.mix(g.ramp(big, .3, .7), (.690, .425, .305), (.735, .485, .365))
    c = g.mix(g.math('MULTIPLY', palm, .55), c, (.765, .455, .365))
    c = g.mix(g.math('MULTIPLY', pink, g.math('MULTIPLY_ADD', mid, .75, .50), clamp=True), c, (.715, .250, .200))
    c = g.mix(g.math('MULTIPLY', g.ramp(mid, .52, .75), .30), c, (.700, .330, .250))          # blotches of blood under thin skin
    c = g.mix(g.math('MULTIPLY', g.ramp(mid, .48, .28), .22), c, (.780, .590, .440))
    c = g.mix(g.math('MULTIPLY', cre, .20), c, (.600, .260, .185))
    c = g.mix(g.math('MULTIPLY', fold, .36), c, (.700, .255, .205))
    b1 = g.noise(r, .085, 2., .5); c = g.mix(g.math('MULTIPLY', g.ramp(b1, .54, .68), .16), c, (.720, .300, .240)); c = g.mix(g.math('MULTIPLY', g.ramp(b1, .44, .32), .13), c, (.760, .560, .455))      # soft patches a centimetre wide, other ones on each hand
    c = g.mix(g.math('MULTIPLY', g.ramp(fine, .60, .74), .10), c, (.560, .280, .180))
    c = g.mix(g.math('MULTIPLY', g.attr('vein'), .13), c, (.330, .420, .400))                    # two or three veins, barely there
    graze, earth = g.attr('graze'), g.attr('earth')
    gz = g.math('MULTIPLY', graze, g.ramp(g.noise(r, 1.6, 4., .7), .46, .58))
    c = g.mix(g.math('MULTIPLY', gz, .75), c, (.330, .050, .035))
    ea = g.math('MULTIPLY', earth, g.ramp(g.noise(r, .8, 4., .65), .42, .62)); c = g.mix(g.math('MULTIPLY', ea, .55), c, (.130, .075, .045))
    g.l(c, b.inputs['Base Color'])
    b.subsurface_method = 'RANDOM_WALK_SKIN' if hasattr(b, 'subsurface_method') else None
    b.inputs['Subsurface Weight'].default_value = 1.; b.inputs['Subsurface Radius'].default_value = (1., .28, .14); b.inputs['Subsurface Scale'].default_value = .0030
    if 'Subsurface IOR' in b.inputs: b.inputs['Subsurface IOR'].default_value = 1.4
    b.inputs['Subsurface Anisotropy'].default_value = .75
    ro = g.math('MULTIPLY_ADD', mid, .20, .365); ro = g.math('MULTIPLY_ADD', fine, .08, ro); ro = g.math('SUBTRACT', ro, g.math('MULTIPLY', tip, .03)); g.l(ro, b.inputs['Roughness'])
    b.inputs['IOR'].default_value = 1.42; lw = g.n('LayerWeight'); lw.inputs['Blend'].default_value = .5; g.l(g.ramp(lw.outputs['Facing'], .62, .97, .34, .07), b.inputs['Specular IOR Level'])     # little shine at the rim, so that light from behind shows red through the edge
    b.inputs['Sheen Weight'].default_value = 0.; b.inputs['Sheen Roughness'].default_value = .35; b.inputs['Sheen Tint'].default_value = (1., .86, .76, 1)
    # fine relief: polygonal skin fields, stretched lines, pores; fades out on the palm where ridges take over
    vo = g.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); w = g.n('VectorMath', operation='ADD'); nn = g.n('TexNoise'); g.l(r, nn.inputs['Vector']); nn.inputs['Scale'].default_value = .9
    sc = g.n('VectorMath', operation='SCALE'); g.l(nn.outputs[1], sc.inputs[0]); sc.inputs['Scale'].default_value = .6; g.l(r, w.inputs[0]); g.l(sc.outputs[0], w.inputs[1]); g.l(w.outputs[0], vo.inputs['Vector'])
    vo.inputs['Scale'].default_value = 3.6; cell = g.ramp(vo.outputs[0], 0., .34)
    h = g.math('MULTIPLY', cell, g.math('MULTIPLY_ADD', palm, -.75, 1.)); h = g.math('MULTIPLY_ADD', g.noise(r, 6.5, 2., .6), .55, h)
    pv = g.n('TexVoronoi', feature='F1'); g.l(w.outputs[0], pv.inputs['Vector']); pv.inputs['Scale'].default_value = 1.15; h = g.math('MULTIPLY_ADD', g.math('MULTIPLY', g.ramp(pv.outputs[0], .20, .05), g.math('MULTIPLY_ADD', palm, -1., 1.)), -.9, h)     # pores
    h = g.math('MULTIPLY', h, g.math('MULTIPLY_ADD', tip, -.75, 1., clamp=True))
    n1 = None
    if nmap and os.path.exists(nmap):
        im = g.n('TexImage', interpolation='Cubic'); im.image = bpy.data.images.load(nmap, check_existing=True); im.image.colorspace_settings.name = 'Non-Color'; uvn = g.n('UVMap', uv_map='UVMap'); g.l(uvn.outputs[0], im.inputs[0])
        sep = g.n('SeparateColor'); g.l(im.outputs[0], sep.inputs[0]); hm = sep.outputs[0]; n1 = g.bump(hm, .0012, 1.)
        lk = b.inputs['Base Color'].links[0].from_socket; dk = g.ramp(hm, .480, .26); g.l(g.mix(g.math('MULTIPLY', dk, .42), lk, (.560, .205, .140)), b.inputs['Base Color'])
    lk = b.inputs['Base Color'].links[0].from_socket; g.l(g.mix(g.ramp(lw.outputs['Facing'], .60, .98, 0., .45), lk, (.690, .185, .120)), b.inputs['Base Color'])      # blood shows where the flesh is thin and seen edge on
    n2 = g.bump(g.noise(r, .45, 2., .5), .00009, 1., n1); g.l(g.bump(h, .000016, .75, n2), b.inputs['Normal'])
    return g.m


def nail():
    g = G('HND_nail'); b = g.b; t, u, r = g.attr('nail_t'), g.attr('nail_u'), g.attr('rest', True)
    n = g.noise(r, .35, 2.)
    c = g.mix(g.ramp(n, .3, .7), (.800, .365, .310), (.830, .425, .365))
    lun = g.math('MULTIPLY', g.ramp(t, .24, .12), g.ramp(g.math('ABSOLUTE', u), .75, .3)); c = g.mix(g.math('MULTIPLY', lun, g.math('MULTIPLY', g.attr('moon'), .50)), c, (.86, .62, .56))
    c = g.mix(g.math('MULTIPLY', g.ramp(t, .78, .90), .35), c, (.770, .310, .255))
    c = g.mix(g.math('MULTIPLY', g.ramp(t, .925, .950), .85), c, (.880, .770, .670))
    c = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(t, .955, .99), g.math('MULTIPLY', g.attr('earth'), .7)), g.ramp(g.noise(r, 1.4, 3.), .35, .6)), c, (.120, .070, .040))
    c = g.mix(g.math('MULTIPLY', g.ramp(g.math('ABSOLUTE', u), .80, 1.), .18), c, (.60, .25, .19))
    g.l(c, b.inputs['Base Color'])
    b.inputs['Subsurface Weight'].default_value = .30; b.inputs['Subsurface Radius'].default_value = (1., .4, .25); b.inputs['Subsurface Scale'].default_value = .0005
    b.inputs['Roughness'].default_value = .34; b.inputs['IOR'].default_value = 1.5; g.l(g.math('MULTIPLY_ADD', g.noise(r, .8, 3.), .16, .28), b.inputs['Roughness'])
    co = g.n('CombineXYZ'); g.l(g.math('MULTIPLY', u, 14.), co.inputs[0]); g.l(g.math('MULTIPLY', t, .8), co.inputs[1])
    g.l(g.bump(g.noise(co.outputs[0], 1.6, 2.), .00005, .22), b.inputs['Normal'])
    return g.m


def cotton():
    g = G('HND_cotton'); b = g.b; uv = g.n('UVMap', uv_map='UVMap'); s = g.n('SeparateXYZ'); g.l(uv.outputs[0], s.inputs[0])   # uv in metres of cloth
    P = 2 * 3.14159265 / .00052
    def thread(x, other, ph):
        a = g.math('SINE', g.math('MULTIPLY', x, P)); c = g.math('SINE', g.math('MULTIPLY_ADD', other, P / 2, ph)); return g.math('MULTIPLY', g.math('ABSOLUTE', a), g.math('MULTIPLY_ADD', c, .25, .75))
    h = g.math('MAXIMUM', thread(s.outputs[0], s.outputs[1], 0.), thread(s.outputs[1], s.outputs[0], 1.57))
    st = g.n('CombineXYZ'); g.l(g.math('MULTIPLY', s.outputs[0], 1500.), st.inputs[0]); g.l(g.math('MULTIPLY', s.outputs[1], 60.), st.inputs[1])
    st2 = g.n('CombineXYZ'); g.l(g.math('MULTIPLY', s.outputs[0], 60.), st2.inputs[0]); g.l(g.math('MULTIPLY', s.outputs[1], 1500.), st2.inputs[1])
    slub = g.math('ADD', g.noise(st.outputs[0], 1., 2.), g.noise(st2.outputs[0], 1., 2.)); big = g.noise(uv.outputs[0], 14., 3.)
    c = g.mix(g.ramp(big, .3, .7), (.640, .500, .235), (.700, .565, .295)); c = g.mix(g.math('MULTIPLY', g.ramp(slub, .85, 1.25), .35), c, (.780, .665, .400))
    c = g.mix(g.math('MULTIPLY', g.attr('soil'), g.ramp(g.noise(uv.outputs[0], 60., 4.), .35, .65)), c, (.330, .230, .110)); g.l(c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .86; b.inputs['Specular IOR Level'].default_value = .25; b.inputs['Sheen Weight'].default_value = .18; b.inputs['Sheen Roughness'].default_value = .45; b.inputs['Sheen Tint'].default_value = (1., .93, .75, 1)
    hh = g.math('MULTIPLY_ADD', slub, .5, h); nr = g.bump(hh, .00012, .55); g.l(nr, b.inputs['Normal'])
    tr = g.n('BsdfTranslucent'); g.l(c, tr.inputs[0]); g.l(nr, tr.inputs['Normal']); mx = g.n('MixShader'); mx.inputs[0].default_value = .27
    o = next(n for n in g.t.nodes if n.type == 'OUTPUT_MATERIAL'); g.l(b.outputs[0], mx.inputs[1]); g.l(tr.outputs[0], mx.inputs[2]); g.l(mx.outputs[0], o.inputs[0])
    return g.m
