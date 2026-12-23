"""Everything that moves stands in the scene up to three times, each copy at the moment its own light shows. This keeps those copies from spoiling each other:
  seen     what the eye looks at. Lit by the sun, shades itself, throws no sun shadow on the land.
  late     an earlier pose that only throws the sun shadow on the land. Shades nothing that moves.
  mirror   the pose the water shows. Lit by the sun, shades itself, visible in mirrors only.
Inside Blender, once, after all copies are loaded:   import moments; moments.link(seen=[...objects], late=[...], mirror=[...])
Poses may change afterwards; the links stay. Things that never move need nothing. Call it again after adding objects.

How: one sun per kind, tied to its own objects by light linking, and the sky is found by bounced rays only (no shadow rays), so a hidden copy can stand exactly inside a visible one.
glow: parts of the mirror copy that should pass light to each other (the halo's glow on the cheeks). They must not coincide with seen parts that catch bounced light."""
import bpy
def _set(name, objs, state):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for o in list(c.objects): c.objects.unlink(o)
    for o in objs: c.objects.link(o)
    for q in c.collection_objects: q.light_linking.link_state = state
    return c
def _see(o, camera, shadow, glossy, diffuse): o.visible_camera, o.visible_shadow, o.visible_glossy, o.visible_diffuse, o.visible_transmission, o.visible_volume_scatter = camera, shadow, glossy, diffuse, diffuse, False
def flat(x):
    """Mesh objects out of any mix of objects, collections, lists and handles that know their objects."""
    if isinstance(x, bpy.types.Object): return [x] if x.type in ("MESH", "CURVES", "CURVE", "POINTCLOUD") else []
    if isinstance(x, bpy.types.Collection): return [o for q in x.all_objects for o in flat(q)]
    if isinstance(x, dict): return [o for q in x.values() for o in flat(q)]
    if hasattr(x, "objects"): q = x.objects; return flat(q() if callable(q) else q)
    return [o for q in (x or []) for o in flat(q)]
HANDS = ("hand", "nails", "cord", "beads", "ring", "fuzz_cord", "tails")
def soft(seen, mirror):
    """Our own two copies at the pool stand almost in the same place. Where one skin lies a hair inside the other, light from the sky cannot reach it and it turns black, with hard edges.
    So only one of them stops bounced light: our image, which is whole and so also darkens itself and passes the halo's glow to its cheeks. Only our real hands still stop it, for the shade under them on the stones.
    seen, mirror: dictionaries of parts by name. Call after link()."""
    hand = lambda k: any(k.startswith(h) for h in HANDS); n = [0, 0]
    for k, o in seen.items():
        if not hand(k): o.visible_diffuse = o.visible_transmission = False; n[0] += 1
    for k, o in mirror.items(): on = not hand(k) and not k.startswith(("fur_", "fuzz_", "feelers", "bristles")); o.visible_diffuse = o.visible_transmission = on; n[1] += on
    print(f"moments: {n[0]} parts of us let bounced light pass, {n[1]} parts of our image stop it")
def link(seen=(), late=(), mirror=(), glow=None, mirrors_seen=True):
    """mirrors_seen: whether seen things also show in the water (fine for far ones, wrong for us at the pool)."""
    V, S, M = (list(dict.fromkeys(flat(q))) for q in (seen, late, mirror)); G = set(flat(glow)) if glow is not None else set(); sun = bpy.data.objects["sun"]; hidden = {o.name for o in V + S + M if o.hide_render}
    for o in V: _see(o, True, True, mirrors_seen, True)
    for o in S: _see(o, False, True, False, False)
    for o in M: _see(o, False, True, True, o in G)
    L = sun.light_linking; L.receiver_collection = _set("sun not on", V + M, "EXCLUDE"); L.blocker_collection = _set("sun not stopped by", V + M, "EXCLUDE")
    for name, own, others in (("seen", V, S + M), ("mirror", M, S + V)):
        o = bpy.data.objects.get(f"sun {name}")
        if not own:
            if o: bpy.data.objects.remove(o)
            continue
        if not o: o = bpy.data.objects.new(f"sun {name}", sun.data.copy()); bpy.context.scene.collection.objects.link(o)
        o.matrix_world = sun.matrix_basis.copy(); q = o.light_linking; q.receiver_collection = _set(f"sun {name} on", own, "INCLUDE"); q.blocker_collection = _set(f"sun {name} not stopped by", others, "EXCLUDE")
    for o in bpy.data.objects:          # matrix_world of a fresh sun is still empty: a copy of that would shine straight down, with backs lit and sides black
        if o.type == "LIGHT" and o.name.startswith("sun") and (o.matrix_basis.to_3x3() @ __import__("mathutils").Vector((0, 0, -1)) - sun.matrix_basis.to_3x3() @ __import__("mathutils").Vector((0, 0, -1))).length > 1e-4: raise RuntimeError(f"{o.name} shines another way than the sun")
    w = bpy.context.scene.world
    if w: w.cycles.sampling_method = "NONE"
    print(f"moments: {len(V)} seen, {len(S)} late, {len(M)} mirrored"); return hidden
