"""cloth_in.py : everything the cloth solver needs, read once from share/master.blend -> tmp/master/cloth_in.npz"""
import bpy, numpy as np, json
R = '/root/work/anime/'
bpy.ops.wm.open_mainfile(filepath=R + 'share/master.blend')
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
names = [str(n) for n in np.load(R + 'share/body_master.npz')['names']]
out = dict(names=np.array(names), head=np.array([rig.data.bones[n].head_local for n in names]), tail=np.array([rig.data.bones[n].tail_local for n in names]))
d = [b for b in rig.data.bones if b.name.startswith('dyn_')]
out.update(dn=np.array([b.name for b in d]), dh=np.array([b.head_local for b in d]), dt=np.array([b.tail_local for b in d]), dm=np.array([b.matrix_local.to_3x3() for b in d]), dp=np.array([b.parent.name for b in d]))
for o in bpy.data.objects:
    if o.type != 'MESH' or not any(m.type == 'ARMATURE' for m in o.modifiers):
        continue
    me = o.data
    V = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    G = np.zeros((len(V), len(names)), 'f4')
    ix = {g.index: (names.index(g.name) if g.name in names else -1) for g in o.vertex_groups}
    nm = {g.index: g.name for g in o.vertex_groups}
    pin = np.zeros(len(V), 'f4'); other = np.zeros(len(V))
    for i, v in enumerate(me.vertices):
        for g in v.groups:
            j = ix.get(g.group, -1)
            if j >= 0: G[i, j] = g.weight
            elif nm.get(g.group) == 'pin': pin[i] = g.weight
            else: other[i] += g.weight
    print(o.name, len(V), 'mods', [(m.name, m.type) for m in o.modifiers], 'eye' if np.allclose(np.array(o.matrix_world), np.eye(4)) else 'MOVED', 'weights', G.sum(1).min().round(3), G.sum(1).max().round(3), 'other', other.max().round(2), [m.use_deform_preserve_volume for m in o.modifiers if m.type == 'ARMATURE'])
    if o.name in ('robe', 'underrobe', 'mantle'):
        F = np.empty(len(me.polygons) * 4, 'i4'); me.polygons.foreach_get('vertices', F)
        out[o.name + '_v'], out[o.name + '_g'], out[o.name + '_pin'], out[o.name + '_f'] = V, G, pin, F.reshape(-1, 4)
    elif len(V) < 40000:
        out['body_' + o.name + '_v'], out['body_' + o.name + '_g'] = V, G
np.savez(R + 'tmp/master/cloth_in.t.npz', **out)
import os
os.replace(R + 'tmp/master/cloth_in.t.npz', R + 'tmp/master/cloth_in.npz')
