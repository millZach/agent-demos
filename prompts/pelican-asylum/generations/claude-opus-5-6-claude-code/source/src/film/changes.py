"""What a frame changes: meshes sent again, by size. No card needed. -- <frame> [count]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, stage
import bpy
f = int(sys.argv[sys.argv.index('--') + 1]); n = int(sys.argv[sys.argv.index('--') + 2]) if len(sys.argv) > sys.argv.index('--') + 2 else 2
build.setup_scene((480, 270), 1, 0.02, gpu=False)
what = stage.passes(f)[0][0]
film = build.Film(stage.needs(f / 60, what))
film.apply(f, what)
def shown():
    dg = bpy.context.evaluated_depsgraph_get()
    return {o.name for o in bpy.context.view_layer.objects if not o.hide_render and any(not c.hide_render for c in o.users_collection)}
def size(me):
    return len(me.vertices) if isinstance(me, bpy.types.Mesh) else len(me.points) if hasattr(me, 'points') else 0
bpy.context.view_layer.update(); before = shown()
counts = {m.name: size(m) for k in (bpy.data.meshes, bpy.data.hair_curves) for m in k}
print('CHECK whole scene: %.2f M points in %d meshes, %d objects shown' % (sum(counts.values()) / 1e6, len(counts), len(before)), flush=True)
seen = {}
def note(sc, dg):
    for u in dg.updates:
        if u.is_updated_geometry and isinstance(u.id, (bpy.types.Mesh, bpy.types.Curves)): seen[u.id.name] = 1
        elif isinstance(u.id, (bpy.types.Material, bpy.types.World, bpy.types.ShaderNodeTree)): seen['~' + u.id.name] = 1
bpy.app.handlers.depsgraph_update_post.append(note)
for k in range(1, n + 1):
    seen.clear(); t = time.time(); film.apply(f + k, what); t = time.time() - t
    bpy.context.view_layer.update(); after = shown()
    now = {m.name: size(m) for q in (bpy.data.meshes, bpy.data.hair_curves) for m in q}
    moved = sorted(((now.get(x, 0), x) for x in seen if x[0] != '~'), reverse=True)
    print('CHECK frame +%d posed in %.1f s: %d meshes changed, %.2f M points; materials %s' % (k, t, len(moved), sum(v for v, _ in moved) / 1e6, ' '.join(x for x in seen if x[0] == '~')[:200]), flush=True)
    print('CHECK    largest: ' + ', '.join('%s %.0fk' % (x, v / 1e3) for v, x in moved[:16]), flush=True)
    print('CHECK    OTHER SIZE: ' + ', '.join('%s %d>%d' % (x, counts.get(x, 0), now.get(x, 0)) for x in {**counts, **now} if counts.get(x, 0) != now.get(x, 0))[:500], flush=True)
    print('CHECK    CAME %s WENT %s' % (' '.join(sorted(after - before))[:300], ' '.join(sorted(before - after))[:300]), flush=True)
    before, counts = after, now
