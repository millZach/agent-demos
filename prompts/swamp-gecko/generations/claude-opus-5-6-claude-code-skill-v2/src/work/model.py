"""Assemble the game mesh and its single glTF-friendly material from the saved stages."""
import pickle, numpy as np, bpy
from bl import *
def material(tex=f'{ROOT}/work', size=''):
    m = bpy.data.materials.new('GeckoSkin'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 0; b.inputs['Specular IOR Level'].default_value = .5; m.use_backface_culling = True
    def tx(n, data, y):
        im = bpy.data.images.load(f'{tex}/{n}.' + ('png' if 'normal' in n else 'jpg'), check_existing=False); im.name = n; im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.location = (-900, y); t.label = n; return t
    c, n, o = tx('gecko_basecolor', False, 400), tx('gecko_normal', True, -350), tx('gecko_orm', True, 20); L = nt.links.new
    L(c.outputs[0], b.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); s.location = (-560, 20); L(o.outputs[0], s.inputs[0]); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = (-560, -350); L(n.outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal'])
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat'); g.nodes.new('NodeGroupInput'); q = nt.nodes.new('ShaderNodeGroup'); q.node_tree = g; q.location = (-250, 260); L(s.outputs[0], q.inputs['Occlusion']); return m
def gecko():
    D = pickle.load(open(f'{ROOT}/work/retopo.pkl', 'rb')); ob = mesh_from('Gecko', D['V'], D['F']); me = ob.data; me.uv_layers.new(name='UVMap'); me.uv_layers[0].uv.foreach_set('vector', np.load(f'{ROOT}/work/uv.npz')['uv'].astype(np.float32).ravel()); me.materials.append(material()); return ob, D
