"""Where the time goes when one thing moves: Cycles' own log of the second and third picture. -- <frame>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, stage
import bpy
from assets import render
f = int(sys.argv[sys.argv.index('--') + 1])
build.setup_scene((480, 270), 1, 0.02)
sc = bpy.context.scene; sc.cycles.use_denoising = False
what = stage.passes(f)[0][0]
film = build.Film(stage.needs(f / 60, what))
film.apply(f, what)
ob = next(o for o in sc.objects if o.type == 'MESH' and not o.hide_render and len(o.data.vertices) < 500)
out = '/tmp/steps%d.exr' % os.getpid()
print('STEP first', flush=True); render.render(out)
ob.location.x += 0.001
print('STEP one small object moved', flush=True); print('CHECK %.2f s' % render.render(out), flush=True)
film.apply(f + 1, what)
print('STEP next frame', flush=True); print('CHECK %.2f s' % render.render(out), flush=True)
film.apply(f + 2, what)
print('STEP next frame', flush=True); print('CHECK %.2f s' % render.render(out), flush=True)
