"""Same frame with fewer light bounces, as pictures and times. -- <frame,frame> <res> [samples]; writes out/bounce/."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, stage
import bpy
from assets import render
arg = sys.argv[sys.argv.index('--') + 1:]
frames = [int(v) for v in arg[0].split(',')]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'out', 'bounce'); os.makedirs(out, exist_ok=True)
build.setup_scene(build.size(arg[1]), int(arg[2]) if len(arg) > 2 else 64, 0.02)
what = stage.passes(frames[0])[0][0]
need = set()
for f in frames: need |= set(stage.needs(f / 60, what))
film = build.Film(need)
c = bpy.context.scene.cycles
WAYS = {'0': (8, 4, 4, 6), '1': (6, 3, 3, 6), '2': (5, 2, 3, 4)}
for f in frames:
    film.apply(f, what)
    render.render('/tmp/bounce%d.exr' % os.getpid())
    for way in ('0', '1', '2', '0'):
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = WAYS[way]
        name = os.path.join(out, '%04d%s' % (f, way))
        t = render.render(name + '.exr')
        json.dump({'exposure': 0.45, 'bloom': 0.3, 'seed': f}, open(name + '.json', 'w'))
        print('CHECK %d way %s %s %.1f s %s' % (f, way, WAYS[way], t, build.memory()), flush=True)
