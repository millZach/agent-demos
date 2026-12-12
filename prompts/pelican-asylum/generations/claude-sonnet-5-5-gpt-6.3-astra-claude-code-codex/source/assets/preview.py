"""CPU shape check without a render: splat surface samples through the scene camera into a z-buffer.

Flat vertex colour and one lambert term. Good enough to catch wrong proportions, poke-through and
floating parts while the GPU belongs to somebody else.
"""

import bpy
import numpy as np

from . import geo, render


def preview(path, width=960, height=540, samples=5_000_000, seed=1, skip=('haze', 'water'), parts=False, near=0.1):
    sc = bpy.context.scene
    cam = sc.camera
    rng = np.random.default_rng(seed)
    bpy.context.view_layer.update()
    M = np.array(cam.matrix_world)
    R, o = M[:3, :3], M[:3, 3]
    f = cam.data.lens / cam.data.sensor_width * width
    tris, cols = [], []
    for ob in sc.objects:
        if ob.type not in ('MESH', 'CURVES') or ob.hide_render or any(k in ob.name for k in skip):
            continue
        W = np.array(ob.matrix_world)
        if ob.type == 'MESH':
            me = ob.data
            co, _, tri = geo.mesh_arrays(me)
            col = np.full((len(co), 3), 0.5)
            a = me.attributes.get('col')
            if a:
                c = np.empty(len(co) * 4, np.float32)
                a.data.foreach_get('color', c)
                col = c.reshape(-1, 4)[:, :3]
            elif me.materials and me.materials[0].name.startswith('brass'):
                col[:] = (0.6, 0.4, 0.1)
            co = co @ W[:3, :3].T + W[:3, 3]
            if parts:
                key = ob.name.split('.')[0].split('_')[-1]
                tint = {'pouch': (0.0, 0.8, 0.0), 'ramus': (0.0, 0.1, 0.9), 'skin': (0.8, 0.0, 0.0),
                        'bill': (0.8, 0.7, 0.0), 'lids': (0.8, 0.0, 0.8), 'plumage': (0.0, 0.8, 0.8)}.get(key)
                if tint:
                    col = np.tile(tint, (len(co), 1))
            tris.append(co[tri])
            cols.append(col[tri].mean(1))
        else:
            n = len(ob.data.attributes['position'].data)
            p = np.empty(n * 3, np.float32)
            ob.data.attributes['position'].data.foreach_get('vector', p)
            p = p.reshape(-1, 4, 3) @ W[:3, :3].T + W[:3, 3]
            c = np.empty(n * 4, np.float32)
            ob.data.attributes['col'].data.foreach_get('color', c)
            c = c.reshape(-1, 4, 4)[:, 0, :3]
            if parts:
                c = np.tile((0.9, 0.0, 0.9), (len(c), 1))
            for i in range(3):
                side = np.array((0.0004, 0.0, 0.0004))
                tris.append(np.stack([p[:, i] - side, p[:, i] + side, p[:, i + 1]], axis=1))
                cols.append(c)
    T = np.concatenate(tris)
    C = np.concatenate(cols)
    cen = T.mean(1)
    pc = (cen - o) @ R
    z = -pc[:, 2]
    sx, sy = pc[:, 0] / np.maximum(z, near / 2) * f + width / 2, -pc[:, 1] / np.maximum(z, near / 2) * f + height / 2
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = np.linalg.norm(nrm, axis=1) / 2
    vis = (z > near) & (sx > -80) & (sx < width + 80) & (sy > -80) & (sy < height + 80)
    px_area = np.where(vis, area * (f / np.maximum(z, near)) ** 2, 0)
    want = np.minimum(px_area * 3.0, 4000)
    want *= min(1.0, samples / max(want.sum(), 1))
    count = np.floor(want + rng.random(len(T))).astype(int) * vis
    idx = np.repeat(np.arange(len(T)), count)
    r1, r2 = np.sqrt(rng.random(len(idx))), rng.random(len(idx))
    P = T[idx, 0] * (1 - r1)[:, None] + T[idx, 1] * (r1 * (1 - r2))[:, None] + T[idx, 2] * (r1 * r2)[:, None]
    pc = (P - o) @ R
    z = -pc[:, 2]
    sx = (pc[:, 0] / z * f + width / 2).astype(int)
    sy = (-pc[:, 1] / z * f + height / 2).astype(int)
    ok = (z > near) & (sx >= 0) & (sx < width) & (sy >= 0) & (sy < height)
    idx, z, sx, sy, P = idx[ok], z[ok], sx[ok], sy[ok], P[ok]
    n = geo.norm(nrm)[idx]
    view = geo.norm(o - P)
    n = np.where(np.sum(n * view, axis=1)[:, None] < 0, -n, n)
    key = geo.norm(np.array((-0.5, -0.7, 0.6)))
    shade = 0.30 + 0.75 * np.clip(n @ key, 0, 1) + 0.15 * np.clip(n @ view.mean(0), 0, 1)
    col = np.clip(C[idx] * shade[:, None], 0, 1) ** (1 / 2.2)
    img = np.full((height * width, 3), 0.1)
    order = np.argsort(-z)
    img[(sy * width + sx)[order]] = col[order]
    render.write_png(path, (img.reshape(height, width, 3) * 255).astype(np.uint8))
