"""tiny helper to write shader node trees as formulas"""
import bpy
class NT:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, kind, out=0, props=None, **inp):
        k = s.t.nodes.new('ShaderNode' + kind)
        for a, b in (props or {}).items(): setattr(k, a, b)
        for a, b in inp.items():
            i = k.inputs[int(a[1:])] if a[0] == '_' and a[1:].isdigit() else k.inputs[a.replace('_', ' ')]; s.put(i, b)
        return k.outputs[out]
    def put(s, i, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else:
            if hasattr(i.default_value, '__len__') and not hasattr(v, '__len__'): v = [v] * len(i.default_value)
            if hasattr(v, '__len__') and len(i.default_value) == 4 and len(v) == 3: v = (*v, 1)
            i.default_value = v
    def m2(s, op, a, b=0., c=None):
        k = s.t.nodes.new('ShaderNodeMath'); k.operation = op; s.put(k.inputs[0], a); s.put(k.inputs[1], b)
        if c is not None: s.put(k.inputs[2], c)
        return k.outputs[0]
    def add(s, a, b): return s.m2('ADD', a, b)
    def sub(s, a, b): return s.m2('SUBTRACT', a, b)
    def mul(s, a, b): return s.m2('MULTIPLY', a, b)
    def pw(s, a, b): return s.m2('POWER', a, b)
    def step(s, x, a, b, c=0., d=1.):
        return s.n('MapRange', props=dict(interpolation_type='SMOOTHSTEP'), Value=x, From_Min=a, From_Max=b, To_Min=c, To_Max=d)
    def mix(s, f, a, b):
        k = s.t.nodes.new('ShaderNodeMix'); k.data_type = 'RGBA'; s.put(k.inputs[0], f); s.put(k.inputs[6], a); s.put(k.inputs[7], b); return k.outputs[2]
    def vec(s, x, y, z): return s.n('CombineXYZ', X=x, Y=y, Z=z)
    def noise(s, v, scale, detail=2., rough=.5, dist=0.): return s.n('TexNoise', Vector=v, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    def bump(s, h, strength=1., normal=None):
        k = s.t.nodes.new('ShaderNodeBump'); s.put(k.inputs['Strength'], strength); s.put(k.inputs['Distance'], 1.); s.put(k.inputs['Height'], h)
        if normal is not None: s.put(k.inputs['Normal'], normal)
        return k.outputs[0]
    def smix(s, f, a, b): return s.n('MixShader', _0=f, _1=a, _2=b)
    def done(s, shader): s.t.links.new(shader, s.out.inputs[0]); return s.m
