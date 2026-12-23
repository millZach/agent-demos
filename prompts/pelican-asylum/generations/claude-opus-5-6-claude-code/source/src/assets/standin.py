"""A stand-in cartoon until the real one arrives: the real pair's own parts, swollen and flat coloured."""
import bpy
import numpy as np

from . import geo, mats
from .transform import mesh_points


@mats.cached
def candy():
    t = mats.Tree('standin_candy')
    p = t.principled(Base_Color=t.attr('col').outputs['Color'], Roughness=0.22, Coat_Weight=0.8, Coat_Roughness=0.04)
    t.surface(p)
    return t.m


TONES = (('skin', (0.93, 0.92, 0.90), 0.030), ('bill', (1.0, 0.36, 0.03), 0.014), ('pouch', (1.0, 0.50, 0.06), 0.014), ('leg', (1.0, 0.33, 0.02), 0.010),
         ('eye', (0.05, 0.03, 0.02), 0.012), ('tubes', (0.02, 0.50, 0.50), 0.007), ('blades', (0.02, 0.50, 0.50), 0.007), ('tyre', (0.90, 0.62, 0.30), 0.006),
         ('rim', (0.80, 0.84, 0.90), 0.005), ('leather', (0.62, 0.20, 0.06), 0.008), ('chainset', (0.75, 0.80, 0.88), 0.004),
         ('bar', (0.80, 0.84, 0.90), 0.005), ('grips', (0.62, 0.20, 0.06), 0.006))


def build(root, bike_root, rider):
    top = geo.empty('toon', root)
    pairs = []
    for src in list(bike_root.children_recursive) + list(rider.root.children_recursive):
        if src.type != 'MESH':
            continue
        hit = next((q for q in TONES if q[0] in src.name.lower().split('_', 1)[-1] and len(src.data.vertices) > 300), None)
        if hit is None:
            continue
        me = src.data.copy()
        me.materials.clear()
        me.materials.append(candy())
        kind = 'bike' if src.name.startswith('bike') else 'bird'
        ob = geo.link(bpy.data.objects.new('toon_%s_%s' % (kind, src.name), me), parent=top)
        geo.set_attr(me, 'col', np.tile(np.array(hit[1]), (len(me.vertices), 1)), 'FLOAT_COLOR')
        pairs.append((ob, src, hit[2]))

    def at(t):
        bpy.context.view_layer.update()
        inv = np.array(top.matrix_world.inverted())
        for ob, src, fat in pairs:
            M = inv @ np.array(src.matrix_world)
            p = mesh_points(src) + mesh_points(src, 'no') * fat
            geo.set_verts(ob, p @ M[:3, :3].T + M[:3, 3])
    at(0.0)
    return dict(root=top, objects=[p[0] for p in pairs], at=at)
