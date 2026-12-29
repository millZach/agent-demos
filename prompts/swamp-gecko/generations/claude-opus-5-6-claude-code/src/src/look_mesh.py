import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; from lib_bl import *
reset(); ob, d = mesh_from_npz('/path/to/gecko/work/mesh.npz'); studio(); cam = new_cam(); print(cycles(24))
COL = {'eye': (.9, .5, .1, 1), 'lid': (.55, .6, .3, 1), 'mouth': (.7, .2, .2, 1), 'tongue': (.9, .4, .4, 1), 'lip': (.5, .3, .25, 1)}
mats = {}
def mat(k):
    if k in mats: return mats[k]
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .5
    w = nt.nodes.new('ShaderNodeWireframe'); w.use_pixel_size = True; w.inputs[0].default_value = .9; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = COL.get(k, (.42, .5, .2, 1)); mx.inputs[7].default_value = (.03, .05, .02, 1); nt.links.new(w.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    ob.data.materials.append(m); mats[k] = len(ob.data.materials) - 1; return mats[k]
for p, q in zip(ob.data.polygons, d['fpart']): p.material_index = mat(next((k for k in COL if str(q).startswith(k)), 'skin'))
ps = []
for v in sys.argv[sys.argv.index('--') + 1].split(','):
    cam_look(cam, *VIEWS[v]); f = f'/path/to/gecko/work/m_{v}.png'; shot(f); ps.append(f)
montage(ps, '/path/to/gecko/work/mesh_look.png')
