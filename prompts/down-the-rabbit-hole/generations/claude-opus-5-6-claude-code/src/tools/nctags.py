"""pictures that feed bump, normal, roughness or displacement but are tagged as colour; and which formats they have"""
import bpy, collections
COL = {'Base Color', 'Color', 'Subsurface Radius', 'Emission Color', 'Specular Tint', 'Sheen Tint', 'Transmission Color'}
bad = collections.defaultdict(set); seen = {}
def walk(nt, sock, uses, use, depth=0):
    for l in sock.links:
        n = l.from_node; k = (n.name, use)
        if k in seen_local: continue
        seen_local.add(k)
        if n.type == 'TEX_IMAGE': uses[n.name].add((use, l.from_socket.name)); continue
        for i in n.inputs: walk(nt, i, uses, use)
for m in bpy.data.materials:
    if not m.node_tree: continue
    nt = m.node_tree; uses = collections.defaultdict(set)
    for n in nt.nodes:
        for i in n.inputs:
            use = {'BUMP': 'bump', 'NORMAL_MAP': 'normal', 'DISPLACEMENT': 'disp'}.get(n.type) if i.name in ('Height', 'Color') else ('rough' if n.type == 'BSDF_PRINCIPLED' and i.name in ('Roughness', 'Metallic', 'Coat Roughness') else None)
            if use: seen_local = set(); walk(nt, i, uses, use)
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            cs = n.image.colorspace_settings.name; u = {x[0] for x in uses.get(n.name, ())}
            if ('normal' in u and cs != 'Non-Color') or (('bump' in u or 'disp' in u) and cs != 'Non-Color' and any(k in n.image.name.lower() for k in ('nor', 'disp', 'height', 'bump'))): bad[(n.image.name, cs, tuple(sorted(u)))].add(m.name)
for k, v in sorted(bad.items()): print('BADTAG', k, len(v), sorted(v)[:3])
print('NCDONE', len(bpy.data.materials))
