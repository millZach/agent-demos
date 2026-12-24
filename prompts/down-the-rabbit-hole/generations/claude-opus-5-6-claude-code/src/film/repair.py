"""Corrections of 23 December, made on the loaded scene before drawing (shoot.py calls apply()).
1 the watch hangs just beyond her fingertips instead of inside her hand, and leaves at the top when weight returns
2 polished metal gets softer reflections: tiny sharp ones were noise that the noise remover melted into lumps, other ones in every picture
3 two drops of tea and a loose wheel make room for the watch
4 old window glass is nearly flat: its waves broke the reflection of one lamp into a cloud of splinters"""
import bpy, os, re, numpy as np
import timeline as tl, kit
WATCH = [(0.0, 0.2, 0.13, 1.6), (1.0, 0.21, 0.12, 0.62), (2.0, 0.27, 0.3, -0.2), (3.0, 0.3, 0.6, -2.0), (10, 0.4, 1.0, -4.0), (12.6, 0.3, 0.95, -1.7), (14.5, 0.22, 0.74, -0.92), (16.5, 0.27, 0.72, -0.95), (18.5, 0.3, 0.42, -1.5), (20.5, 0.4, 0.9, -1.4), (23, 0.5, 1.0, -2.2), (27, 0.25, 0.7, -0.9), (28.8, 0.1, 0.8, -0.75), (29.9, -0.012, 0.566, -0.035), (30.6, -0.027, 0.544, 0.013), (31.6, -0.032, 0.529, -0.006), (32.6, -0.049, 0.518, -0.052), (33.4, -0.049, 0.528, -0.122), (34.0, -0.049, 0.5780000000000001, -0.072), (35.3, 0.04, 0.7, 0.3)]
SOFT = float(os.environ.get('SOFT', .26))      # least roughness of polished metal
FLOOR = [(r'^CLK_silver', SOFT, .35), (r'^CLK_(brass|bell|steel|blued)', SOFT + .02, .4), (r'^LMP_(brass|burner|reflector|tin)', SOFT + .02, .4), (r'^JNR_(brass|tin)', .36, .5), (r'^PRP_(brass|silver|copper|steel|gold|gilt|tin|pewter)', SOFT + .02, .5)]      # name, least roughness, how much of the fine relief stays
GLASS = {'JNR_glass': .0009, 'LMP_chimney': .0004, 'LMP_pane': .0004}
WOOD = [(r'^JNR_(mahog|mahogp|mahogd|walnut|walnutd|ebony|oak|oak2|string)$', float(os.environ.get('WOODR', .42)), float(os.environ.get('WOODS', .36))), (r'^DIR_board', .5, .28), (r'^CLK_(walnut|walnut_figured|mahogany|oak|ebonised|tavern_lacquer|tavern_panel|dial_tavern)$', .4, .36)]      # least roughness, shine seen face on (it was .45 and a coat of polish)
EDGE = tuple(float(x) for x in os.environ.get('EDGE', '.12,.6').split(','))      # the shine fades out as a board turns edge on (cosine of the angle): there the wood threw the lamps back as white slabs


def watch():
    o = bpy.data.objects.get('CLK_pocketwatch_W_ROOT')
    if not o or 'clear' in o: return
    EYE, _, BODY = tl.eye_path(); k = np.array(WATCH); p = np.c_[tuple(tl.smooth(list(zip(k[:, 0], k[:, i])), .5) for i in (1, 2, 3))]; h = np.radians(BODY); s, c = np.sin(h), np.cos(h)
    W = np.c_[EYE[:, 0] + p[:, 0] * c + p[:, 1] * s, EYE[:, 1] - p[:, 0] * s + p[:, 1] * c, EYE[:, 2] + p[:, 2]]
    for i in range(3):
        fc = next(f for f in kit.fcurves(o) if f.data_path == 'location' and f.array_index == i); n = len(fc.keyframe_points); co = np.empty(2 * n, np.float32); fc.keyframe_points.foreach_get('co', co); f = np.rint(co[0::2]).astype(int); old = co[1::2].copy()
        u = tl.ease((f - 1560) / 60); co[1::2] = old * (1 - u) + W[np.clip(f, 0, tl.N), i] * u; fc.keyframe_points.foreach_set('co', co); fc.update()
    o['clear'] = 1; print('REPAIR watch')


NUDGE = {'I_PRP_tea_b': (-.08, .04, 0), 'I_PRP_tea_c.002': (-.04, -.04, 0), 'I_CLK_debris_greatwheel': (0, -.08, 0)}      # two drops of tea and a wheel hung where the watch now passes


def nudge():
    for n, d in NUDGE.items():
        o = bpy.data.objects.get(n)
        if not o or 'clear' in o: continue
        for fc in [f for f in kit.fcurves(o) if f.data_path == 'location']:
            k = fc.keyframe_points; co = np.empty(2 * len(k), np.float32); k.foreach_get('co', co); co[1::2] += d[fc.array_index]; k.foreach_set('co', co); fc.update()
        o['clear'] = 1; print('REPAIR nudge', n)


def atleast(m, r, name='Roughness'):
    nt = m.node_tree
    for b in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
        q = b.inputs[name]
        if q.is_linked:
            src = q.links[0].from_socket; x = nt.nodes.new('ShaderNodeMath'); x.operation = 'SMOOTH_MAX'; x.inputs[1].default_value = r; x.inputs[2].default_value = .08; nt.links.new(src, x.inputs[0]); nt.links.new(x.outputs[0], q)
        else: q.default_value = max(q.default_value, r)


def faceon(nt):
    """0 for a surface seen edge on, 1 seen from the front"""
    g = nt.nodes.new('ShaderNodeNewGeometry'); d = nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; nt.links.new(g.outputs['Normal'], d.inputs[0]); nt.links.new(g.outputs['Incoming'], d.inputs[1])
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'ABSOLUTE'; nt.links.new(d.outputs['Value'], a.inputs[0])
    r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = EDGE; nt.links.new(a.outputs[0], r.inputs['Value']); return r


def materials():
    log = []
    for m in bpy.data.materials:
        if not m.node_tree: continue
        n0 = re.sub(r'\.\d+$', '', m.name)
        for pat, r, keep in FLOOR:
            if re.match(pat, n0):
                atleast(m, r)
                for n in m.node_tree.nodes:
                    if n.type in ('BUMP', 'NORMAL_MAP') and not n.inputs['Strength'].is_linked: n.inputs['Strength'].default_value *= keep
                log.append(m.name); break
        for pat, r, spec in WOOD:
            if re.match(pat, n0):
                atleast(m, r); log.append(m.name)
                for b in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']: b.inputs['Coat Weight'].default_value = 0; r = faceon(m.node_tree); r.inputs['To Max'].default_value = spec; m.node_tree.links.new(r.outputs['Result'], b.inputs['Specular IOR Level'])
        if n0 == 'LMP_reflector':      # the discs behind the wall lamps were as white as the flame itself
            for b in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
                q = b.inputs['Base Color']; x = m.node_tree.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[7].default_value = (.4, .4, .4, 1)
                if q.is_linked: m.node_tree.links.new(q.links[0].from_socket, x.inputs[6])
                else: x.inputs[6].default_value = q.default_value
                m.node_tree.links.new(x.outputs[2], q)
        if n0 in GLASS:
            for n in m.node_tree.nodes:
                if n.type == 'BUMP': n.inputs['Distance'].default_value = GLASS[n0]; log.append(m.name)
    print('REPAIR materials', len(log), log)


def apply(): watch(); nudge(); materials()
