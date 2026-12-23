"""What makes Cycles send the scene again? -- <frame>. One-sample pictures, so that the time is the sending alone."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, stage
import bpy
from assets import render
f = int(sys.argv[sys.argv.index('--') + 1])
build.setup_scene((480, 270), 1, 0.02)
c, sc = bpy.context.scene.cycles, bpy.context.scene
c.use_denoising = False
what = stage.passes(f)[0][0]
film = build.Film(stage.needs(f / 60, what))
def shot(label):
    t = time.time(); dg = bpy.context.evaluated_depsgraph_get(); up = [u for u in dg.updates]; te = time.time() - t
    geo_ = sorted({u.id.name for u in up if u.is_updated_geometry and isinstance(u.id, bpy.types.Object)})
    t = render.render('/tmp/resend%d.exr' % os.getpid())
    print('CHECK %-40s %6.2f s   (updates %d, geometry %d %s)' % (label, t, len(up), len(geo_), ' '.join(geo_[:4])), flush=True)
def go(label, fn): fn(); shot(label)
film.apply(f, what); shot('first'); shot('nothing changed'); shot('nothing changed')
ob = next(o for o in sc.objects if o.type == 'MESH' and not o.hide_render and len(o.data.vertices) < 500)
big = max((o for o in sc.objects if o.type == 'MESH' and not o.hide_render), key=lambda o: len(o.data.vertices))
col = next(g for g in film.groups.values() if not g.hide_render)
def same(o): o.hide_render = o.hide_render
def move(o): o.location = [v + 0.001 for v in o.location]
go('same hide_render on one object', lambda: same(ob))
go('same hide_render on a collection', lambda: same(col))
go('same world', lambda: setattr(sc, 'world', sc.world))
go('one small object moved', lambda: move(ob))
go('camera moved', lambda: move(sc.camera))
go('a lamp changed', lambda: setattr(next(o for o in sc.objects if o.type == 'LIGHT').data, 'energy', 3.0))
go('one small mesh touched', lambda: ob.data.update_tag())
go('largest mesh touched: ' + big.name, lambda: big.data.update_tag())
def hide(o, v): o.hide_render = v
go('one object really hidden', lambda: hide(ob, True))
go('and shown', lambda: hide(ob, False))
go('nothing changed', lambda: None)
for k in (1, 2):
    t = time.time(); film.apply(f + k, what); t = time.time() - t; shot('frame +%d (posed in %.1f s)' % (k, t))
go('nothing changed', lambda: None)
