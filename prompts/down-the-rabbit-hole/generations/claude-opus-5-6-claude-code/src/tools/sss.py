import bpy
for m in bpy.data.materials:
    if not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type in ('BSDF_PRINCIPLED', 'SUBSURFACE_SCATTERING'):
            w = n.inputs.get('Subsurface Weight'); v = 1 if w is None else (w.default_value if not w.is_linked else 'linked')
            if v:
                im = {x.image.name + (' [lib]' if x.image.library else '') + (' [packed]' if x.image.packed_file else '') + ' %dx%d' % tuple(x.image.size) for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image}
                print('SSS', m.name, 'lib' if m.library else 'local', v if isinstance(v, str) else round(v, 3), 'users', m.users, sorted(im))
