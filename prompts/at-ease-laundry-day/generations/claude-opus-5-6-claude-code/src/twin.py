"""twin.py: Cycles bakes the place of every mesh with one user into the mesh itself and then has to send that mesh again for every picture (about 900 meshes, 1 GB, 8 s).
A mesh with two users is left alone. So every plain mesh with one user gets a second, tiny object deep under the ground: nobody sees it, the mesh stays on the card.
  make(pose, f0, f1): pose(f) puts everything in place for scene picture f; meshes that change by themselves between the two pictures are left as they are."""
import bpy, collections
from mathutils import Matrix
SEEN = set()


def _look(sc, dg=None):
    dg = dg or bpy.context.evaluated_depsgraph_get()
    for u in dg.updates:
        if isinstance(u.id, bpy.types.Object) and u.is_updated_geometry: SEEN.add(u.id.name)


def glows(m):
    if not m or not m.use_nodes: return False
    o = next((n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    if o and o.inputs['Volume'].is_linked: return True
    def deep(t):
        if t.name.startswith('HAZE'): return False                            # every material carries the haze
        for n in t.nodes:
            if n.type == 'EMISSION': return True
            if n.type == 'BSDF_PRINCIPLED':
                e = n.inputs.get('Emission Strength')
                if e and (e.is_linked or e.default_value > 0): return True
            if n.type == 'GROUP' and n.node_tree and deep(n.node_tree): return True
        return False
    return deep(m.node_tree)


def make(pose, f0, f1, bake=True, say=print, also=None):
    H = bpy.app.handlers; pose(f0); bpy.context.view_layer.update(); SEEN.clear()
    H.depsgraph_update_post.append(_look); H.frame_change_post.append(_look)
    pose(f1); bpy.context.view_layer.update()
    if also is not None: pose(also); bpy.context.view_layer.update()              # the picture before f0 too: who leaves the film right after f0 (people, 1231 and 3586) is hidden in f1 and would look like a thing that never moves
    H.depsgraph_update_post.remove(_look); H.frame_change_post.remove(_look); pose(f0)
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; K = collections.Counter(); use = collections.Counter(); T = []
    vis = [o for o in bpy.context.view_layer.objects if o.type == 'MESH' and not o.hide_render]
    for o in vis: use[o.data.name] += 1
    col = bpy.data.collections.new('TWINS'); sc.collection.children.link(col); M = Matrix.Translation((0, 0, -80.)) @ Matrix.Scale(.001, 4)
    for o in vis:
        if o.name in SEEN: K['moves by itself'] += 1; continue
        if use[o.data.name] > 1 and not o.modifiers: K['shared already'] += 1; continue
        if any(glows(s.material) for s in o.material_slots): K['glows'] += 1; continue
        if o.is_instancer or o.particle_systems: K['instancer'] += 1; continue
        if o.modifiers:
            k = '+'.join(sorted(m.type for m in o.modifiers))
            if not bake or any(m.type in ('NODES', 'PARTICLE_SYSTEM') for m in o.modifiers): K['modifier ' + k] += 1; T.append((k, o.name)); continue
            if o.data.shape_keys: K['shapes'] += 1; continue
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = me; K['baked ' + k] += 1
        t = o.copy(); t.name = 'TW_' + o.name; t.animation_data_clear(); t.parent = None; t.constraints.clear(); t.matrix_world = M; col.objects.link(t); K['twin'] += 1
    say('twins:', dict(K)); say('   change by themselves:', sorted(SEEN)[:60], len(SEEN)); say('   left with modifiers:', T[:20]); return K
