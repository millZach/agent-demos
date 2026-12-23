"""Meshes that come out a different size, or as different data, from one frame to the next (after modifiers): each makes Cycles
rebuild everything behind it. No card. -- <frame>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, stage
import bpy
f = int(sys.argv[sys.argv.index('--') + 1])
build.setup_scene((480, 270), 1, 0.02, gpu=False)
what = stage.passes(f)[0][0]
film = build.Film(stage.needs(f / 60, what))
def look():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for q in dg.object_instances:
        o = q.object
        if o.type in ('MESH', 'CURVES') and not o.hide_render:
            me = o.data
            out[o.name + ('*' if q.is_instance else '')] = ((len(me.vertices), len(me.loops)) if o.type == 'MESH' else (len(me.points), len(me.curves)), o.original.data.name, len(o.modifiers))
    return out
film.apply(f, what); was = look()
for k in (1, 2, 3):
    film.apply(f + k, what); now = look()
    d = ['%s %s>%s mods %d%s' % (n, was[n][0], now[n][0], now[n][2], ' NEW DATA' if was[n][1] != now[n][1] else '') for n in now if n in was and was[n][:2] != now[n][:2]]
    print('CHECK %d to %d: %d objects, %d differ: %s' % (f + k - 1, f + k, len(now), len(d), '; '.join(d)[:900]), flush=True)
    print('CHECK    came %s went %s' % (sorted(set(now) - set(was))[:20], sorted(set(was) - set(now))[:20]), flush=True)
    was = now
