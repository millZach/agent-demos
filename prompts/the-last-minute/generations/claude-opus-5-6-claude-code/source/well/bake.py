import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *
from parts import well, well_smear
fresh(60); well.build('dive', rows=(1910, 1910), drums=True, real=False, lights=False); well.pose(34.)
kb = lambda k: int(next(l for l in open('/proc/self/status') if l.startswith(k)).split()[1]) / 1e6
print(f'[bake] memory now {kb("VmRSS"):.2f} GB, peak {kb("VmHWM"):.2f} GB', flush=True)
if kb('VmHWM') > 1.9: print('[bake] too big for a light slot'); sys.exit(4)
f = well.S['fake']; f.default_value = 52.
for m in bpy.data.materials:        # the lamps themselves are drawn as lines: here only what they light
    if m.name.split('.')[0] in ('lens', 'opal', 'milk', 'flame', 'well_warm', 'warm', 'well_flame') and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION':
                for l in list(n.inputs[1].links): m.node_tree.links.remove(l)
                n.inputs[1].default_value = 0.
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
well_smear.bake(a or None)
print(f'[bake] done, peak {kb("VmHWM"):.2f} GB', flush=True)
