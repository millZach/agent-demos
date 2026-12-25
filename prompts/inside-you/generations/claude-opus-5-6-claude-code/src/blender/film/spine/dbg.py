"""dbg.py: a small test picture on the processors, outside the queue of the card. DBG=base shows the plain colour of the hero's membrane"""
import sys, os, runpy; R = '/root/work/insideyou'; sys.path[:0] = [f'{R}/film', f'{R}/lead']
import bpy, look; old = look.settings
def settings(*a, **k): r = old(*a, **k); bpy.context.scene.cycles.device = 'CPU'; bpy.context.scene.cycles.denoiser = 'OPENIMAGEDENOISE'; return r
look.settings = settings
if os.environ.get('DBG'):
    import importlib
    def hook():
        import scene_spine as q; at = q.at
        def at2(st, t):
            at(st, t); m = q.sf.mat(st, 'neuron_membrane')
            if m.get('dbg'): return
            m['dbg'] = 1; n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); print('late', n['late'].outputs[0].default_value, 'close', n['close'].outputs[0].default_value, 'spec', p.inputs['Specular IOR Level'].is_linked, 'coat', p.inputs['Coat Weight'].is_linked, 'sss', p.inputs['Subsurface Weight'].default_value, [round(x, 3) for x in p.inputs['Subsurface Radius'].default_value], p.inputs['Subsurface Scale'].default_value, flush=True)
            if os.environ['DBG'] == 'base': e = n.new('ShaderNodeEmission'); l.new(p.inputs['Base Color'].links[0].from_socket, e.inputs[0]); u = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); l.new(e.outputs[0], u.inputs['Surface'])
            if os.environ['DBG'] == 'nospec': [l.remove(p.inputs[k].links[0]) for k in ('Specular IOR Level', 'Coat Weight') if p.inputs[k].is_linked]; p.inputs['Specular IOR Level'].default_value = 0; p.inputs['Coat Weight'].default_value = 0
        q.at = at2
    sys.modules.pop('stage', None); imp = importlib.import_module
    def imp2(name, *a):
        r = imp(name, *a)
        if name == 'scene_spine': hook()
        return r
    importlib.import_module = imp2
runpy.run_path(f'{R}/film/stage.py', run_name='__main__')
