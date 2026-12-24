"""colours of the hero below the neck; every toon() goes through T() so the shadow ray starts outside the ink shell"""
from kit import *
P = look.PAL
def T(name, l, s, d, **k):
    k.setdefault('cast_bias', .014); k.setdefault('soft', .012); k.setdefault('bounce', .08); return look.toon(name, l, s, d, **k)
def glowmat(name, off, on, val=1.0, hot=.8):
    """core and vents: brightness is the one value of node GLOW (0 = dead glass, 1 = lit, 3 = blazing)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); t = look.NT(m.node_tree)
    g = t.n('ShaderNodeValue'); g.name = g.label = 'GLOW'; g.outputs[0].default_value = val
    geo = t.n('ShaderNodeNewGeometry'); f = t.v('DOT_PRODUCT', geo.outputs['Normal'], geo.outputs['Incoming'])
    core = t.m('MULTIPLY', t.step(f, .80, .14), hot)
    c = t.mix(t.m('MULTIPLY', g.outputs[0], 1.0, clamp=True), look.lin(off), t.mix(core, look.lin(on), look.lin('#f2fffb')))
    e = t.n('ShaderNodeEmission'); t.put(e.inputs[0], c); t.put(e.inputs[1], t.m('ADD', .75, t.m('MULTIPLY', g.outputs[0], .45)))
    o = t.n('ShaderNodeOutputMaterial'); t.l(e.outputs[0], o.inputs[0]); return m
def pen(line, dark, a=.55, b=1.1, hi=None, hb=-.7):
    """draws the hollows of cloth: first a darker tone, in the deepest part an ink stroke that tapers by itself"""
    def f(t, c, lit):
        o = t.n('ShaderNodeAttribute', attribute_name='occ').outputs['Fac']
        c = t.mix(t.m('MULTIPLY', t.step(o, a, .06), .85), c, look.lin(dark)); 
        if hi: c = t.mix(t.m('MULTIPLY', t.step(t.m('MULTIPLY', o, -1.0), -hb, .05), .8), c, look.lin(hi))
        return t.mix(t.step(o, b, .08), c, look.lin(line))
    return f
def all_mats():
    D = {}
    D['skin'] = T('hero_skin', P['skin'], P['skin_s'], P['skin_d'], edge=.1, deep_edge=-.72)
    D['tank'] = T('hero_tank', '#454869', '#262842', '#17182c', rim_w=.3, edge=.10, deep_edge=-.35)
    D['vest'] = T('hero_vest', P['vest'], P['vest_s'], P['vest_d'], edge=.05, deep_edge=-.62, bounce=.12, tex=pen('#4a3f78', '#9a8fbd', 1.5, 2.6))
    D['vest_in'] = T('hero_vest_in', '#b9a7bd', '#7a6b9c', '#51467a', rim=.4)
    D['mark'] = T('hero_mark', '#2f9c93', '#2b6f86', '#234d70', rim=.5)
    D['brass'] = T('hero_brass', P['brass'], P['brass_s'], P['brass_d'], spec='#fff6cf', spec_pow=.9, edge=.12, deep_edge=-.4, rim_w=.26, normal='')
    D['leather'] = T('hero_leather', '#6e463b', P['leather_s'], P['leather_d'], edge=.12, rim_w=.36, normal='')
    D['leather2'] = T('hero_leather2', '#8a5a40', '#54323a', '#2f1c2c', edge=.12, rim_w=.36, normal='')
    D['pants'] = T('hero_pants', P['pants'], P['pants_s'], P['pants_d'], edge=.06, deep_edge=-.68, soft=.014, bounce=.03, tex=pen('#1f0e38', '#351a52', 1.6, 4.))
    D['boot'] = T('hero_boot', '#544b5b', P['boot_s'], P['boot_d'], edge=.12, rim_w=.36, normal='')
    D['sole'] = T('hero_sole', '#d9c6ae', '#8d7a90', '#574a6c', edge=.1, normal='')
    D['wrap'] = T('hero_wrap', '#d8c8bb', '#8f82a6', '#5a4f7c', edge=.06)
    D['gaunt'] = T('hero_gaunt', '#47b3a1', P['gaunt_s'], P['gaunt_d'], spec='#c9fff0', spec_pow=.93, edge=.1, deep_edge=-.42, rim_w=.22, normal='')
    D['gaunt2'] = T('hero_gaunt_dark', '#2c7a78', '#184c5c', '#0f2d42', spec='#8fe0d2', spec_pow=.95, edge=.12, deep_edge=-.4, rim_w=.22, normal='')
    D['glove'] = T('hero_glove', '#3b3446', '#231d34', '#141024', edge=.15, rim_w=.3)
    D['chip'] = T('hero_chip', '#a9e6d6', '#5aa0a4', '#3b7486', rim=.5, normal='')
    D['scarf'] = T('hero_scarf', P['scarf'], P['scarf_s'], P['scarf_d'], edge=.04, deep_edge=-.5, soft=.014, bounce=.12, tex=pen('#3a0626', '#720f38', .5, 1.15))
    D['scarf_end'] = T('hero_scarf_end', P['scarf'], P['scarf_s'], P['scarf_d'], edge=.10, deep_edge=-.5, soft=.014, bounce=.12, tex=pen('#4a0a2c', '#8a1240', 1.5, 3.4))
    D['core'] = glowmat('hero_core', '#1b5f66', P['glow'], 1.0)
    D['vent'] = glowmat('hero_vent', '#0f3440', '#6ff5d6', .6, 0.)
    return D
