"""Worn cotton: adds the computed creases (wrinkle.py) to the cloth materials of the dress and the sleeves, whatever file they come from."""
import bpy
CREASE = '/root/work/alice/tex/cloth_creases/creases.exr'; TILE = .32
AMP = {'SLV_sleeve': .60, 'SLV_cuff': .20, 'SLV_white': .12, 'DRS_blue_skirt': .22, 'DRS_blue_plain': .50, 'DRS_white_apron': .34, 'DRS_white_frill': .14, 'DRS_white_plain': .30, 'DRS_white_band': .15, 'DRS_white_petti': .40}


def creases(scale=1.0, amp=None):
    """height in metres added in front of each cloth's bump node; left and right sleeves (object index 1 = left) read different parts of the picture"""
    im = bpy.data.images.load(CREASE, check_existing=True); im.colorspace_settings.name = 'Non-Color'; done = []
    for m in list(bpy.data.materials):
        a = (amp or AMP).get(m.name.split('.')[0])
        if not a or not m.use_nodes: continue
        t = m.node_tree; b = [n for n in t.nodes if n.type == 'BUMP' and n.inputs['Height'].is_linked and not n.get('creased')]
        for n in b:
            old = n.inputs['Height'].links[0].from_socket; new = t.nodes.new
            uv = new('ShaderNodeUVMap'); uv.uv_map = 'metre'; oi = new('ShaderNodeObjectInfo'); off = new('ShaderNodeVectorMath'); off.operation = 'SCALE'; off.inputs[0].default_value = (.137, .211, 0); t.links.new(oi.outputs['Object Index'], off.inputs['Scale'])
            ad = new('ShaderNodeVectorMath'); ad.operation = 'ADD'; t.links.new(uv.outputs[0], ad.inputs[0]); t.links.new(off.outputs[0], ad.inputs[1])
            sc = new('ShaderNodeVectorMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = (1 / TILE, 1 / TILE, 1); t.links.new(ad.outputs[0], sc.inputs[0])
            tx = new('ShaderNodeTexImage'); tx.image = im; tx.interpolation = 'Linear'; t.links.new(sc.outputs[0], tx.inputs[0])
            mu = new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = a * scale; t.links.new(tx.outputs[0], mu.inputs[0])
            su = new('ShaderNodeMath'); su.operation = 'ADD'; t.links.new(old, su.inputs[0]); t.links.new(mu.outputs[0], su.inputs[1]); t.links.new(su.outputs[0], n.inputs['Height']); n['creased'] = 1; mu.name = 'crease_amp'
        done.append((m.name, len(b)))
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('SLV_') and ('_L' in o.name): o.pass_index = 1
    print('CREASES', done)


def weave(k=1.35, h=2.0):
    """thicker yarns (k times 0.4 mm) with more relief in the blue cotton: at arm's length the weave stays readable"""
    for m in bpy.data.materials:
        if m.name.split('.')[0] not in ('SLV_sleeve', 'SLV_cuff', 'DRS_blue_skirt', 'DRS_blue_plain') or not m.use_nodes: continue
        t = m.node_tree
        for n in t.nodes:
            if n.type == 'TEX_IMAGE' and n.image and n.image.filepath.endswith('weave.png') and not n.get('k'):
                v = n.inputs[0].links[0].from_node; s = v.inputs[1].default_value; v.inputs[1].default_value = (s[0] / k, s[1] / k, 1); n['k'] = 1
                for l in n.outputs[0].links:
                    for l2 in l.to_node.outputs[0].links:
                        if l2.to_node.type == 'MATH' and l2.to_node.operation == 'MULTIPLY' and not l2.to_node.inputs[1].is_linked and l2.to_node.inputs[1].default_value < .001: l2.to_node.inputs[1].default_value *= h


def tune(crease=1.0, relief=1.0):
    """after creases(): creases times 'crease'; yarns, stitches and small wrinkles of all cloth times 'relief'"""
    for m in bpy.data.materials:
        a = AMP.get(m.name.split('.')[0])
        if not a or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.name == 'crease_amp': n.inputs[1].default_value = a * crease / relief
            if n.type == 'BUMP' and n.get('creased'): n.inputs['Distance'].default_value = relief


def skin(net=1.5, um=45.0, spec=None, tint=0.0):
    """the lines between the skin fields: 'net' fields per millimetre (the hands file has 3.6, smaller than a pixel here), 'um' micrometres deep; 'spec' = shine seen face on; 'tint' = how much redder and darker the lines are"""
    for m in bpy.data.materials:
        if m.name.split('.')[0] != 'HND_skin' or not m.use_nodes: continue
        t = m.node_tree; vo = [n for n in t.nodes if n.type == 'TEX_VORONOI' and n.feature == 'DISTANCE_TO_EDGE'][0]; vo.inputs['Scale'].default_value = net
        for n in t.nodes:
            if n.type == 'BUMP' and n.inputs['Distance'].default_value < 3.5e-5 and not n.get('net'): n.inputs['Distance'].default_value = um * 1e-6; n['net'] = 1
            if spec and n.type == 'MAP_RANGE' and n.outputs[0].is_linked and any(l.to_socket.name == 'Specular IOR Level' for l in n.outputs[0].links): n.inputs['To Min'].default_value = spec
        if tint and not m.get('tint'):
            b = [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'][0]; cell = vo.outputs[0].links[0].to_node; src = b.inputs['Base Color'].links[0].from_socket
            x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; fa = [i for i in x.inputs if i.enabled and i.type == 'VALUE'][0]; ca, cb = [i for i in x.inputs if i.enabled and i.type == 'RGBA'][:2]; cb.default_value = (.86, .66, .60, 1)
            q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; t.links.new(cell.outputs[0], q.inputs[0]); q.inputs[1].default_value = -tint; q.inputs[2].default_value = tint; q.use_clamp = True
            t.links.new(q.outputs[0], fa); t.links.new(src, ca); t.links.new([o for o in x.outputs if o.enabled and o.type == 'RGBA'][0], b.inputs['Base Color']); m['tint'] = 1
        print('SKIN', m.name, net, um, spec, tint, [(n.type, round(n.inputs['Distance'].default_value * 1e6, 1)) for n in t.nodes if n.type == 'BUMP'])
