"""life.py : golden dust over the lake and birds round the great ribs, both geometry nodes that run on film time (value node `time`)"""
import bpy, math
import numpy as np
import mats
from look import lin


def tree(name):
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); return g, look_nt(g)


def look_nt(g):
    import look
    return look.NT(g)


def host(name, g, col):
    me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0)], [], []); o = bpy.data.objects.new(name, me); col.objects.link(o); m = o.modifiers.new(name, 'NODES'); m.node_group = g; return o


def rnd(t, kind, a, b, seed):
    r = t.n('FunctionNodeRandomValue', data_type=kind); q = lambda c, nm: [x for x in c if x.name == nm and x.enabled][0]
    q(r.inputs, 'Min').default_value = a; q(r.inputs, 'Max').default_value = b; r.inputs['Seed'].default_value = seed; return [x for x in r.outputs if x.enabled][0]



def dust(col, n=900):
    m, t = mats.new('E_dust'); at = t.n('ShaderNodeAttribute', attribute_name='tone', attribute_type='INSTANCER'); c = t.mix(at.outputs['Fac'], lin('#ffb95e'), lin('#fff0c0')); mats.finish(t, c, None, 1.05)
    g, t = tree('DUST'); T = t.n('ShaderNodeValue'); T.name = T.label = 'time'; T = T.outputs[0]
    B = (90.0, 60.0, 11.0); p = t.n('GeometryNodePoints'); p.inputs['Count'].default_value = n; r0 = rnd(t, 'FLOAT_VECTOR', (0, 0, 0), B, 1); v = rnd(t, 'FLOAT_VECTOR', (.15, -.10, .02), (.55, .12, .10), 2)
    q = t.v('ADD', r0, t.v('SCALE', v, s=T)); q = t.v('MODULO', q, B); q = t.v('MODULO', t.v('ADD', q, B), B)
    edge = t.v('MINIMUM', q, t.v('SUBTRACT', B, q)); e = t.n('ShaderNodeSeparateXYZ'); t.l(edge, e.inputs[0]); fade = t.m('MULTIPLY', t.m('MINIMUM', t.m('MINIMUM', t.m('DIVIDE', e.outputs[0], 3.0), t.m('DIVIDE', e.outputs[1], 3.0)), t.m('DIVIDE', e.outputs[2], .8)), 1.0, clamp=True)
    ph = rnd(t, 'FLOAT', 0.0, 6.28, 3); w = t.n('ShaderNodeCombineXYZ')
    for i, (f, a) in enumerate(((.7, .35), (.5, .3), (.9, .18))): t.l(t.m('MULTIPLY', t.m('SINE', t.m('ADD', t.m('MULTIPLY', T, f), t.m('MULTIPLY', ph, 1.0 + i))), a), w.inputs[i])
    pos = t.v('ADD', t.v('ADD', q, w.outputs[0]), (-32, -22, .12)); sp = t.n('GeometryNodeSetPosition'); t.l(p.outputs[0], sp.inputs[0]); t.l(pos, sp.inputs['Position'])
    st = t.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT'); st.inputs['Name'].default_value = 'tone'; t.l(sp.outputs[0], st.inputs[0]); t.l(rnd(t, 'FLOAT', 0.0, 1.0, 5), st.inputs['Value'])
    ic = t.n('GeometryNodeMeshIcoSphere'); ic.inputs['Radius'].default_value = 1; ic.inputs['Subdivisions'].default_value = 2; sm = t.n('GeometryNodeSetMaterial'); t.l(ic.outputs[0], sm.inputs[0]); sm.inputs['Material'].default_value = m
    size = t.m('MULTIPLY', t.m('MULTIPLY', t.m('POWER', rnd(t, 'FLOAT', .35, 1.0, 4), 2.2), .021), fade); size = t.m('MULTIPLY', size, t.m('ADD', .75, t.m('MULTIPLY', t.m('SINE', t.m('ADD', t.m('MULTIPLY', T, 2.1), t.m('MULTIPLY', ph, 5.0))), .25)))
    ca = t.n('GeometryNodeInputActiveCamera'); oi = t.n('GeometryNodeObjectInfo', transform_space='RELATIVE'); t.l(ca.outputs[0], oi.inputs[0]); cd = t.v('DISTANCE', pos, oi.outputs['Location'])
    size = t.m('MULTIPLY', size, t.m('MULTIPLY', t.m('DIVIDE', cd, 13.0), 1.0, clamp=True))          # never a big dot right before the lens
    io = t.n('GeometryNodeInstanceOnPoints'); t.l(st.outputs[0], io.inputs['Points']); t.l(sm.outputs[0], io.inputs['Instance']); t.l(size, io.inputs['Scale']); o = t.n('NodeGroupOutput'); t.l(io.outputs[0], o.inputs[0]); return host('dust', g, col)


def birds(col, geo, n=17):
    m, t = mats.new('E_bird'); P = t.n('ShaderNodeNewGeometry').outputs['Position']; mats.finish(t, mats.haze(t, lin('#2a2148'), P, 900, .3))
    # one bird, 1 m half span: body and two bent wings
    V = [(.34, 0, 0), (-.05, .05, .02), (-.36, 0, 0), (-.05, -.05, .02), (-.50, .07, 0), (-.50, -.07, 0)]; F = [(0, 1, 2, 3), (2, 4, 5)]; W = [0] * 6
    for s in (1, -1):
        k = len(V); V += [(.12, .03 * s, .01), (-.14, .03 * s, .01), (.16, .48 * s, 0), (-.10, .50 * s, 0), (-.12, 1.02 * s, 0)]; W += [0, 0, .48, .5, 1.05]; F += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 4)]
    b = geo.obj('_bird', V, F, m, False, col); a = b.data.attributes.new('wing', 'FLOAT', 'POINT'); a.data.foreach_set('value', W); b.hide_render = True; b.hide_viewport = True
    g, t = tree('BIRDS'); T = t.n('ShaderNodeValue'); T.name = T.label = 'time'; T = T.outputs[0]
    p = t.n('GeometryNodePoints'); p.inputs['Count'].default_value = n; a0 = rnd(t, 'FLOAT', 0.0, 6.28, 1); sp = rnd(t, 'FLOAT', .10, .17, 2); R = rnd(t, 'FLOAT', 16.0, 44.0, 3); h = rnd(t, 'FLOAT', 30.0, 66.0, 4); an = t.m('ADD', a0, t.m('MULTIPLY', T, sp))
    c = t.n('ShaderNodeCombineXYZ'); t.l(t.m('ADD', t.m('MULTIPLY', t.m('COSINE', an), t.m('MULTIPLY', R, 1.3)), -66.0), c.inputs[0]); t.l(t.m('ADD', t.m('MULTIPLY', t.m('SINE', an), R), 138.0), c.inputs[1]); t.l(t.m('ADD', h, t.m('MULTIPLY', t.m('SINE', t.m('ADD', t.m('MULTIPLY', T, .6), a0)), 1.5)), c.inputs[2])
    s = t.n('GeometryNodeSetPosition'); t.l(p.outputs[0], s.inputs[0]); t.l(c.outputs[0], s.inputs['Position']); st = t.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT'); st.inputs['Name'].default_value = 'ph'; t.l(s.outputs[0], st.inputs[0]); t.l(rnd(t, 'FLOAT', 0.0, 6.28, 6), st.inputs['Value'])
    ob = t.n('GeometryNodeObjectInfo'); ob.inputs[0].default_value = b; io = t.n('GeometryNodeInstanceOnPoints'); t.l(st.outputs[0], io.inputs['Points']); t.l(ob.outputs['Geometry'], io.inputs['Instance']); t.l(rnd(t, 'FLOAT', .8, 1.35, 7), io.inputs['Scale'])
    ro = t.n('ShaderNodeCombineXYZ'); ro.inputs[0].default_value = -.35; t.l(t.m('ADD', an, math.pi / 2), ro.inputs[2]); er = t.n('FunctionNodeEulerToRotation'); t.l(ro.outputs[0], er.inputs[0]); t.l(er.outputs[0], io.inputs['Rotation'])
    rl = t.n('GeometryNodeRealizeInstances'); t.l(io.outputs[0], rl.inputs[0])
    def attr(nm): x = t.n('GeometryNodeInputNamedAttribute', data_type='FLOAT'); x.inputs[0].default_value = nm; return x.outputs[0]
    w, q = attr('wing'), attr('ph'); beat = t.m('SINE', t.m('ADD', t.m('MULTIPLY', T, 9.0), q)); glide = t.step(t.m('SINE', t.m('ADD', t.m('MULTIPLY', T, .9), t.m('MULTIPLY', q, 3.0))), -.1, .3); f = t.m('ADD', .28, t.m('MULTIPLY', t.m('MULTIPLY', beat, glide), .62)); z = t.n('ShaderNodeCombineXYZ'); t.l(t.m('MULTIPLY', w, f), z.inputs[2])
    s2 = t.n('GeometryNodeSetPosition'); t.l(rl.outputs[0], s2.inputs[0]); t.l(z.outputs[0], s2.inputs['Offset']); o = t.n('NodeGroupOutput'); t.l(s2.outputs[0], o.inputs[0]); return host('birds', g, col)


def build(col, geo):
    c = bpy.data.collections.new('ENV_air'); col.children.link(c); dust(c); birds(c, geo)
