"""stay.py: change things without telling Blender that the scene is a new one. A new object, new data in an object or a touched hide_render (even with the same value) makes it
work out every scattered plant again and send about 1000 meshes to the card, 10 s per picture. Here the objects stay and only their numbers change."""
import bpy, numpy as np


def hide(o, v):
    if bool(o.hide_render) != bool(v): o.hide_render = bool(v)


def attr(q, name, kind, dom, key, v):
    a = q.attributes.get(name) or q.attributes.new(name, kind, dom); a.data.foreach_set(key, np.asarray(v, 'f').ravel())


CAP = {}


def fill(o, name, n, P, rad, rnd, vel, spare):
    """Always the same number of curves and points: a count that changes moves everything behind it in the card's memory, and all of that is built again.
    What is not needed lies on the end of its curve (or behind the camera) with no thickness."""
    n = np.asarray(n, int); P = np.asarray(P, 'f').reshape(-1, 3); rad = np.asarray(rad, 'f').ravel(); key = o.name if o else None; c = CAP.get(key)
    if c is None or len(c) < len(n) or (n > c[:len(n)]).any():
        c = np.maximum(np.ceil(n * 1.05).astype(int) + 3, 0) if spare == 0 else np.full(int(np.ceil((len(n) + 1) / spare)) * spare, int(n.max()) if len(n) else 3)
    m = np.concatenate([n, np.zeros(len(c) - len(n), int)]); a = np.concatenate([[0], np.cumsum(m)])[:-1]; f = np.concatenate([[0], np.cumsum(c)])[:-1]
    k = np.arange(c.sum()) - np.repeat(f, c); real = k < np.repeat(m, c); g = np.repeat(a, c) + np.minimum(k, np.repeat(np.maximum(m - 1, 0), c)); g = np.minimum(g, max(0, len(P) - 1))
    Q = P[g] if len(P) else np.zeros((len(g), 3), 'f'); empty = np.repeat(m == 0, c); Q[empty] = (0, 0, 5.)
    r = np.where(real, rad[g] if len(rad) else 0., 0.); V = None if vel is None else np.where(empty[:, None], 0., np.asarray(vel, 'f').reshape(-1, 3)[g])
    return c, Q, r, None if rnd is None else np.concatenate([np.asarray(rnd, 'f').ravel(), np.zeros(len(c) - len(n), 'f')]), V


def curves(o, name, n, P, rad, rnd, vel, mat, col, spare=None):
    """hair curves object (o = the one from the last picture or None): made once, afterwards only filled again. spare: 0 = some room on every curve, k = as many curves as fill blocks of k"""
    if spare is not None: n, P, rad, rnd, vel = fill(o, name, n, P, rad, rnd, vel, spare)
    n = [int(k) for k in n]
    if o is None:
        q = bpy.data.hair_curves.new(name); q.materials.append(mat); o = bpy.data.objects.new(name, q); col.objects.link(o)
    if spare is not None: CAP[o.name] = np.array(n)
    q = o.data
    if len(q.curves) != len(n) or _len(q) != n:
        if len(q.curves): q.remove_curves()
        if n: q.add_curves(n)
    if n:
        q.points.foreach_set('position', np.asarray(P, 'f').ravel()); q.points.foreach_set('radius', np.asarray(rad, 'f').ravel())
        if rnd is not None: attr(q, 'rnd', 'FLOAT', 'CURVE', 'value', rnd)
        if vel is not None: attr(q, 'velocity', 'FLOAT_VECTOR', 'POINT', 'vector', vel)
    q.update_tag(); return o


def _len(q):
    a = np.empty(len(q.curves), 'i'); q.curves.foreach_get('points_length', a); return a.tolist()


def grid(o, name, P, F, vel, mat, col, smooth=True, room=None):
    """mesh object: same faces, new places; other faces: filled again"""
    if o is None:
        q = bpy.data.meshes.new(name); q.materials.append(mat); o = bpy.data.objects.new(name, q); col.objects.link(o)
    q = o.data; P = np.asarray(P, 'f').reshape(-1, 3)
    if room:                                                                 # room = (points, faces): the rest lies in one point
        nv, nf = room; assert len(P) < nv and len(F) <= nf, (len(P), len(F), room); at = P[:1] if len(P) else np.array([[0, 0, -80.]], 'f')
        P = np.concatenate([P, np.repeat(at, nv - len(P), 0)]); vel = np.concatenate([np.asarray(vel, 'f').reshape(-1, 3), np.zeros((len(P) - len(vel), 3), 'f')]); F = list(F) + [(nv - 1,) * len(F[0]) if 0 else (nv - 4, nv - 3, nv - 2, nv - 1)] * (nf - len(F))
        if len(q.polygons) == nf: q.clear_geometry()                       # which face joins which points may have changed
    if len(q.vertices) != len(P) or len(q.polygons) != len(F):
        q.clear_geometry(); q.from_pydata(P.tolist(), [], F)
        if smooth: q.polygons.foreach_set('use_smooth', [True] * len(q.polygons))
    else: q.vertices.foreach_set('co', P.ravel())
    if len(P): attr(q, 'velocity', 'FLOAT_VECTOR', 'POINT', 'vector', vel)
    q.update(); return o


def cloud(o, name, P, rad, vel, mat, col, room=2048):
    P = np.asarray(P, 'f').reshape(-1, 3); k = int(np.ceil((len(P) + 1) / room)) * room - len(P)
    P = np.concatenate([P, np.tile(P[:1] if len(P) else np.array([[0, 0, -80.]], 'f'), (k, 1))]); rad = np.concatenate([np.asarray(rad, 'f').ravel(), np.zeros(k, 'f')]); vel = np.concatenate([np.asarray(vel, 'f').reshape(-1, 3), np.zeros((k, 3), 'f')])
    if o is None:
        q = bpy.data.pointclouds.new(name); q.materials.append(mat); o = bpy.data.objects.new(name, q); col.objects.link(o)
    q = o.data
    if len(q.points) != len(P): q.resize(len(P))
    if len(P): attr(q, 'position', 'FLOAT_VECTOR', 'POINT', 'vector', P); attr(q, 'radius', 'FLOAT', 'POINT', 'value', rad); attr(q, 'velocity', 'FLOAT_VECTOR', 'POINT', 'vector', vel)
    q.update_tag(); return o
