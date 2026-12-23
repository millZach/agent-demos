"""Cloth that has really hung: a sheet is dropped over moving solids with Blender's cloth solver, in a scene of its
own, and only the positions are kept. The film loads them; nothing is simulated while it renders."""

import os
import time

import bpy
import numpy as np
from mathutils import Matrix

from . import geo

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')


def path(name):
    return os.path.abspath(os.path.join(CACHE, name + '.npz'))


def _keyed(ob, matrices, fps):
    ob.rotation_mode = 'QUATERNION'
    last = None
    for f, m in enumerate(matrices, 1):
        loc, rot, scale = Matrix(np.asarray(m).tolist()).decompose()
        if last is not None and rot.dot(last) < 0:
            rot.negate()
        last = rot
        ob.location, ob.rotation_quaternion, ob.scale = loc, rot, scale
        for ch in ('location', 'rotation_quaternion', 'scale'):
            ob.keyframe_insert(ch, frame=f)


def simulate(sheets, solids, frames, fps=24, quality=8, keep=None, verbose=True):
    """sheets: [dict(v, quads, pin (0..1 per vertex), matrices=None, and any of mass, tension, shear, bending, air,
    gap)]. solids: [dict(v, faces, matrices=None, gap)]. Returns, per sheet, positions (kept frames, n, 3) in the
    sheet's own space. keep: which frames (1-based) to return, default the last one only."""
    old = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    sc = bpy.data.scenes.new('drape')
    if bpy.context.window:
        bpy.context.window.scene = sc
    layer = sc.view_layers[0]
    sc.render.fps, sc.frame_start, sc.frame_end = fps, 1, frames
    made, obs = [], []

    def add(name, v, faces, matrices):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.asarray(v).tolist(), [], np.asarray(faces).tolist())
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        if matrices is not None:
            _keyed(ob, matrices, fps)
        made.append(ob)
        return ob

    for k, s in enumerate(solids):
        ob = add('solid%d' % k, s['v'], s['faces'], s.get('matrices'))
        ob.modifiers.new('c', 'COLLISION')
        ob.collision.thickness_outer = s.get('gap', 0.004)
        ob.collision.thickness_inner = 0.03
        ob.collision.cloth_friction = s.get('friction', 8.0)
        ob.collision.damping = 0.6
    for k, s in enumerate(sheets):
        ob = add('sheet%d' % k, s['v'], s['quads'], s.get('matrices'))
        group = ob.vertex_groups.new(name='pin')
        pin = np.asarray(s['pin'], float)
        for w in np.unique(np.round(pin[pin > 0], 3)):
            group.add(np.where(np.abs(pin - w) < 5e-4)[0].tolist(), float(w), 'REPLACE')
        m = ob.modifiers.new('cloth', 'CLOTH')
        c = m.settings
        c.quality = quality
        c.mass = s.get('mass', 0.30)
        c.tension_stiffness = c.compression_stiffness = s.get('tension', 22.0)
        c.shear_stiffness = s.get('shear', 9.0)
        c.bending_stiffness = s.get('bending', 1.2)
        c.tension_damping = c.compression_damping = s.get('damp', 8.0)
        c.shear_damping = s.get('damp', 8.0)
        c.bending_damping = 0.6
        c.air_damping = s.get('air', 1.2)
        c.vertex_group_mass = 'pin'
        c.pin_stiffness = 1.0
        q = m.collision_settings
        q.collision_quality = 4
        q.distance_min = s.get('gap', 0.004)
        q.use_self_collision = s.get('self', True)
        q.self_distance_min = s.get('self_gap', 0.0024)
        q.self_friction = 5.0
        m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
        obs.append(ob)
    keep = [frames] if keep is None else list(keep)
    out = [np.empty((len(keep), len(s['v']), 3), np.float32) for s in sheets]
    t0 = time.time()
    for f in range(1, frames + 1):
        sc.frame_set(f)
        dg = layer.depsgraph
        dg.update()
        if f in keep:
            for o, ob in zip(out, obs):
                me = ob.evaluated_get(dg).data
                me.vertices.foreach_get('co', o[keep.index(f)].reshape(-1))
        if verbose and f % max(frames // 8, 1) == 0:
            print('built cloth frame %d of %d, %.1f s' % (f, frames, time.time() - t0), flush=True)
    if bpy.context.window:
        bpy.context.window.scene = old
    for ob in made:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    bpy.data.scenes.remove(sc)
    return out


def relax(v, quads, rounds=1, keep=None):
    """Take the solver's jitter out of a sheet: a light Laplacian that leaves folds standing."""
    v = np.array(v, float)
    e = np.vstack([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]], quads[:, [3, 0]]])
    e = np.unique(np.sort(e, axis=1), axis=0)
    n = len(v)
    deg = np.bincount(e.ravel(), minlength=n).astype(float)
    for sign in (0.45, -0.47) * rounds:
        s = np.stack([np.bincount(e[:, 0], v[e[:, 1], k], n) + np.bincount(e[:, 1], v[e[:, 0], k], n) for k in range(3)], 1)
        d = s / deg[:, None] - v
        if keep is not None:
            d[keep] = 0
        v += sign * d
    return v
