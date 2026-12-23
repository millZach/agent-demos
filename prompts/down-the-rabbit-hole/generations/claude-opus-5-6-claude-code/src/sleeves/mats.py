"""Cloth of Alice's sleeves: the same blue cotton as DRS_blue_plain in the dress, thinner to light, with the sleeve's own seam and cuff stitches."""
import bpy
BLUE, BLUE2 = (.0116, .0762, .515, 1), (.024, .118, .585, 1); GRIME = (.012, .030, .110, 1); WEAVE = '/root/work/alice/tex/drs_weave/weave.png'


class N:
    def __init__(s, name):
        s.m = bpy.data.materials.get('SLV_' + name) or bpy.data.materials.new('SLV_' + name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.x = 0
    def n(s, kind, inp=None, **kw):
        q = s.t.nodes.new(kind); s.x += 40; q.location = (s.x, 0)
        for k, v in kw.items(): setattr(q, k, v)
        for k, v in (inp or {}).items(): s.set(q.inputs[k], v)
        return q
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, a, b=0.0):
        q = s.n('ShaderNodeMath', operation=op); s.set(q.inputs[0], a); s.set(q.inputs[1], b); return q.outputs[0]
    def add(s, *a):
        r = a[0]
        for b in a[1:]: r = s.math('ADD', r, b)
        return r
    def mul(s, a, b): return s.math('MULTIPLY', a, b)
    def ramp(s, v, a, b, lo=0.0, hi=1.0):
        q = s.n('ShaderNodeMapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': lo, 'To Max': hi}); q.interpolation_type = 'SMOOTHSTEP'; return q.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        q = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.set(q.inputs[0], f); s.set(q.inputs[6], a); s.set(q.inputs[7], b); return q.outputs[2]
    def noise(s, vec, scale, detail=3, rough=.55, dist=0.0): return s.n('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}).outputs[0]
    def scale(s, v, k):
        q = s.n('ShaderNodeVectorMath', operation='MULTIPLY'); s.set(q.inputs[0], v); s.set(q.inputs[1], k); return q.outputs[0]
    def sep(s, v): return s.n('ShaderNodeSeparateXYZ', {0: v}).outputs


def gain(k):
    """the dress's own brightness knob; when both files are in one scene the director turns DRS_blue_gain and SLV_blue_gain alike"""
    g = bpy.data.node_groups.get('SLV_blue_gain')
    if not g:
        g = bpy.data.node_groups.new('SLV_blue_gain', 'ShaderNodeTree'); g.interface.new_socket('gain', in_out='OUTPUT', socket_type='NodeSocketFloat'); v = g.nodes.new('ShaderNodeValue'); v.name = v.label = 'gain'; v.outputs[0].default_value = 1.0
        o = g.nodes.new('NodeGroupOutput'); g.links.new(v.outputs[0], o.inputs[0])
    q = k.t.nodes.new('ShaderNodeGroup'); q.node_tree = g; return q.outputs[0]


def cloth(name, dyed=True, trans=.40, crease=.7, seam=False, stitch=(), soil=.3):
    k = N(name); uv = k.n('ShaderNodeUVMap', uv_map='metre').outputs[0]; st = k.sep(k.n('ShaderNodeUVMap', uv_map='st').outputs[0]); i = bpy.data.images.load(WEAVE, check_existing=True); i.colorspace_settings.name = 'Non-Color'
    q = k.n('ShaderNodeTexImage', {'Vector': k.scale(uv, (1 / .2048, 1 / .2048, 1))}); q.image = i; wv = k.sep(q.outputs[0])
    big = k.noise(uv, 7, 3, .6); mid = k.noise(uv, 38, 4, .6, .6); c = k.mix(k.ramp(big, .35, .68), BLUE if dyed else (.775, .745, .675, 1), BLUE2 if dyed else (.83, .81, .755, 1))
    c = k.mix(1.0, c, k.n('ShaderNodeCombineColor', {0: k.ramp(wv[1], 0, 1, .90, 1.08), 1: k.ramp(wv[1], 0, 1, .90, 1.075), 2: k.ramp(wv[1], 0, 1, .885, 1.065)}).outputs[0], 'MULTIPLY')
    g = k.ramp(wv[0], .1, .75, .72, 1.03); c = k.mix(1.0, c, k.n('ShaderNodeCombineColor', {0: g, 1: g, 2: g}).outputs[0], 'MULTIPLY')
    c = k.mix(k.mul(k.ramp(mid, .5, .78), soil * .35), c, GRIME if dyed else (.42, .33, .22, 1))
    if dyed: c = k.scale(c, gain(k))
    h = k.add(k.mul(wv[0], .000045), k.mul(wv[2], .00003))
    r1 = k.math('ABSOLUTE', k.math('SUBTRACT', k.noise(uv, 26, 3, .5, 1.1), .5)); r2 = k.math('ABSOLUTE', k.math('SUBTRACT', k.noise(uv, 75, 2, .5, 1.6), .5))
    h = k.add(h, k.mul(k.ramp(r1, 0, .09, 1, 0), .00030 * crease), k.mul(k.ramp(r2, 0, .10, 1, 0), .00011 * crease), k.mul(k.noise(uv, 45, 3, .5), .0007 * crease))
    px = k.sep(uv)
    def row(d, along, at):
        a = k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', d, at)), .0002, .0006, 1, 0); b = k.math('LESS_THAN', k.math('FRACT', k.math('DIVIDE', along, .0024)), .68); wide = k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', d, at)), 0, .0026, 1, 0)
        return k.add(k.mul(k.mul(a, b), .00020), k.mul(wide, k.mul(k.noise(uv, 330, 1), -.0008)))
    if seam: h = k.add(h, k.mul(k.ramp(st[0], 0, .0009, 1, 0), -.0006), k.mul(k.ramp(st[0], .0055, .0065, 1, 0), .00025), k.mul(k.ramp(st[0], .012, 0), k.mul(k.noise(k.scale(uv, (.3, 1, 1)), 170, 2), .0010)))
    for y in stitch: h = k.add(h, row(px[1], px[0], y))
    bmp = k.n('ShaderNodeBump', {'Strength': 1.0, 'Distance': 1.0, 'Height': h}).outputs[0]
    pr = k.n('ShaderNodeBsdfPrincipled', {'Base Color': k.scale(c, (1.2,) * 3) if dyed and trans > .3 else c, 'Roughness': .86, 'Specular IOR Level': .14 if dyed else .22, 'Sheen Weight': .09 if dyed else .18, 'Sheen Roughness': .45, 'Sheen Tint': (.38, .55, 1, 1) if dyed else (1, .97, .92, 1), 'Normal': bmp}).outputs[0]
    lt = k.n('ShaderNodeVectorMath', operation='ADD', inp={0: k.scale(c, (2.4, 2.3, 1.7)), 1: (.03, .055, .08)}).outputs[0] if dyed else c      # light that has come through one layer is paler
    tl = k.n('ShaderNodeBsdfTranslucent', {'Color': lt, 'Normal': bmp}).outputs[0]
    k.set(k.n('ShaderNodeOutputMaterial').inputs[0], k.n('ShaderNodeMixShader', {0: trans, 1: pr, 2: tl}).outputs[0]); return k.m


def build():
    a = [cloth('sleeve', seam=True), cloth('cuff', trans=.10, crease=.45, stitch=(.0112, .0278), soil=.5), cloth('white', dyed=False, trans=.15, crease=.4, soil=.5)]
    k = N('arm'); k.set(k.n('ShaderNodeOutputMaterial').inputs[0], k.n('ShaderNodeBsdfPrincipled', {'Base Color': (.018, .09, .50, 1), 'Roughness': .9, 'Specular IOR Level': .1}).outputs[0]); a.append(k.m)
    k = N('inside'); k.set(k.n('ShaderNodeOutputMaterial').inputs[0], k.n('ShaderNodeBsdfPrincipled', {'Base Color': (.003, .013, .075, 1), 'Roughness': .9, 'Specular IOR Level': .1}).outputs[0]); return a + [k.m]


def mesh(name, V, F, uv, st, mi, ms):
    import numpy as np
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel().astype('i4')); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i4'))
    m.polygons.foreach_set('material_index', mi.astype('i4'))
    for n, d in (('metre', uv), ('st', st)): m.uv_layers.new(name=n).data.foreach_set('uv', np.asarray(d, 'f4').ravel())
    m.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); m.update(calc_edges=True)
    for x in ms: m.materials.append(x)
    return bpy.data.objects.new(name, m)
