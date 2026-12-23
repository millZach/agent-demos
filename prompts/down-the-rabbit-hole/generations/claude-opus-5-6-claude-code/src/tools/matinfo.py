import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
for m in bpy.data.materials:
    if any(k in m.name.lower() for k in a) and m.node_tree:
        obs = [o.name for o in bpy.data.objects if o.type == 'MESH' and any(s.material == m for s in o.material_slots)]
        print('MAT', m.name, obs[:8])
        for n in m.node_tree.nodes:
            if n.type.startswith('BSDF') or n.type in ('BUMP', 'TEX_NOISE', 'TEX_IMAGE', 'MIX', 'VALTORGB', 'MAP_RANGE', 'MIX_SHADER', 'FRESNEL', 'LAYER_WEIGHT'):
                print('   ', n.type, n.name, (n.image.name if n.type == 'TEX_IMAGE' and n.image else ''), {i.name: (('<' + i.links[0].from_node.name + '.' + i.links[0].from_socket.name + '>') if i.is_linked else (round(i.default_value, 4) if isinstance(i.default_value, (int, float)) else [round(x, 3) for x in i.default_value])) for i in n.inputs if hasattr(i, 'default_value') and not isinstance(getattr(i, 'default_value', None), str) and (i.is_linked or n.type.startswith('BSDF') and i.name in ('Base Color', 'Metallic', 'Roughness', 'IOR', 'Alpha', 'Specular IOR Level', 'Coat Weight', 'Coat Roughness', 'Coat IOR', 'Sheen Weight', 'Sheen Roughness', 'Transmission Weight', 'Subsurface Weight') or n.type in ('BUMP',))})
