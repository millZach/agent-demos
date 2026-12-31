"""How a place moves: build it once, then only change numbers.

In load(sc, t, q) of your place, everything that moves gets its position through one of these. Each takes a FUNCTION OF THE SECOND.
It is set at once for the second that is being built (so stills need nothing else), and it is remembered:
film/run.py then moves the same scene from picture to picture and adds the motion blur.

    from common import move
    move.obj(ob, f)                     f(t) -> 4x4 matrix in the world (mathutils.Matrix, or numpy 4x4): lids, cups, dolls, heads, whole birds
    move.pts(ob, f)                     f(t) -> (n, 3) points in the object's own space: skin, cloth, wings (mesh) or hair (curves). Always the same number of points.
    move.local(ob, f)                   f(t) -> place (x, y, z) measured from the parent: for what rides on a lid or in a hand and also moves on it (a pointer on a screen). The parent stays.
    move.num(holder, "default_value", f)   any number or colour: a lamp's energy, a socket of a material
    move.call(f)                        f(t) is called for every picture, for what fits nowhere else. Change numbers only.
    move.still(a, b, ob or f)           between second a and b this one stands perfectly still: its function is not asked again (saves time)

The rules (each one has cost us a night before):
 1. f(t) depends on t alone. Not on the last picture, not on a counter, not on random numbers drawn on the way. Whoever starts at any second must get the same picture.
 2. Nothing is made, deleted, renamed, linked or hidden from picture to picture. What is not there yet waits out of sight (move it 100 m down), with the same number of points.
 3. Noise that changes with time: Blender multiplies W by the scale. W = t * speed / scale, otherwise it boils.
 4. Edges that must stay sharp on a mesh that goes through pts(): split them for real (each side its own points). Edges that are only marked sharp turn round as soon as the points move.
 5. Fur and cloth that ride on something use the same f(t) as what carries them.
 6. What drives with the camera must go through here as well, otherwise it smears.
"""
import numpy as np

NOW = [0.0]                                   # the second that is being built
OBJ, PTS, NUM, CALL, STILL, LOC = [], [], [], [], [], []
WIDE = [0]                                    # width of the pictures in points, set by film/run.py before it builds a place; 0 = nobody has said it
MORE = []                                     # objects that a move.call() writes: people/joined.py puts its nets here (for nudge)
FILM = [False]                                # run.py sets this: then every moving mesh carries its speed from the first picture on, so that the look never changes on the way
_last = {}


def begin(t, film=False):
    NOW[0] = float(t)
    FILM[0] = film
    for k in (OBJ, PTS, NUM, CALL, STILL, LOC, MORE):
        k.clear()
    _last.clear()


def _m(x):
    from mathutils import Matrix
    return x.copy() if isinstance(x, Matrix) else Matrix([[float(c) for c in r] for r in x])


def obj(ob, f):
    ob.rotation_mode = "QUATERNION"
    ob.parent = None
    ob.matrix_world = _m(f(NOW[0]))
    OBJ.append((ob, f))
    return ob


def local(ob, f):
    ob.location = [float(x) for x in f(NOW[0])]
    LOC.append((ob, f))
    return ob


def pts(ob, f):
    _write(ob, np.asarray(f(NOW[0]), np.float32), None)
    PTS.append((ob, f))
    return ob


def num(holder, name, f):
    v = f(NOW[0])
    _set(holder, name, v)
    NUM.append((holder, name, f))


def call(f):
    f(NOW[0])
    CALL.append(f)


def still(a, b, what):
    STILL.append((a, b, what))


def _rests(what, t):
    return any(w is what and a < t < b for a, b, w in STILL)


def _set(holder, name, v):
    """writes only what is new: a touched value makes Blender work the thing out again"""
    o = getattr(holder, name)
    try:
        same = np.allclose(np.array(o, float), np.array(v, float), rtol=0, atol=1e-7)
    except (TypeError, ValueError):
        same = o == v
    if not same:
        setattr(holder, name, v)


def _write(ob, P, V):
    d = ob.data
    P = np.ascontiguousarray(P, np.float32)
    if hasattr(d, "vertices"):
        assert len(P) == len(d.vertices), f"{ob.name}: {len(P)} points for a mesh of {len(d.vertices)}"
        d.attributes["position"].data.foreach_set("vector", P.ravel())
    else:
        assert len(P) == len(d.points), f"{ob.name}: {len(P)} points for curves of {len(d.points)}"
        d.points.foreach_set("position", P.ravel())
    if V is not None:
        a = d.attributes.get("velocity") or d.attributes.new("velocity", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.ascontiguousarray(V, np.float32).ravel())
    d.update_tag()
    if hasattr(d, "vertices"):
        d.update()


def keys(n0, n1, fps, sc):
    """rigid things: a key at every picture of the whole stretch, written once.  Between two keys straight on: that is what the blur needs."""
    import bpy
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for ob, f in OBJ:
        last = None
        for n in range(n0, n1 + 1):
            m = _m(f(n / fps))
            p, q, s = m.decompose()
            if last is not None and q.dot(last) < 0:              # the short way round
                q.negate()
            last = q
            ob.location, ob.rotation_quaternion, ob.scale = p, q, s
            for c in ("location", "rotation_quaternion", "scale"):
                ob.keyframe_insert(c, frame=n)
        _straight(ob)
    for ob, f in LOC:
        P = np.array([[float(x) for x in f(n / fps)] for n in range(n0, n1 + 1)])
        for n, q in zip(range(n0, n1 + 1), P):
            ob.location = q
            ob.keyframe_insert("location", frame=n)
        _straight(ob)
        far = np.nonzero(np.abs(np.diff(P, axis=0)).max(1) > 1.0)[0]                       # it comes from out of sight or leaves: a jump, not a flight
        if len(far):
            for c in _curves(ob):
                if c.data_path == "location":
                    for i in far:
                        c.keyframe_points[int(i)].interpolation = "CONSTANT"


def _straight(ob):
    '''every way between two keys straight and even (1 = LINEAR); the wish in the settings is not heard by Blender in the background'''
    for c in _curves(ob):
        c.keyframe_points.foreach_set("interpolation", [1] * len(c.keyframe_points))
        c.update()


def _curves(ob):
    """the curves of an object's own movement, in the old and in the new layout of Blender's actions"""
    a = ob.animation_data.action
    if hasattr(a, "fcurves"):
        return list(a.fcurves)
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]


def step(t, shutter, fps):
    """everything that is not rigid, to second t.  shutter: part of a picture's time in which light falls in (0 = no blur)"""
    h = shutter / fps / 2
    for ob, f in PTS:
        if ob.name in _last and _rests(ob, t):
            if _last[ob.name] != "rests":                          # once more, now with speed zero
                P = np.asarray(f(t), np.float32)
                _write(ob, P, np.zeros_like(P))
                _last[ob.name] = "rests"
            continue
        P = np.asarray(f(t), np.float32)
        V = np.zeros_like(P)
        if h > 0:
            V = (np.asarray(f(t + h), np.float32) - np.asarray(f(t - h), np.float32)) / (2 * h)
        _write(ob, P, V)
        _last[ob.name] = "moves"
    for holder, name, f in NUM:
        _set(holder, name, f(t))
    for f in CALL:
        if not (id(f) in _last and _rests(f, t)):
            f(t)
            _last[id(f)] = "moves"


def says():
    return f"{len(OBJ) + len(LOC)} rigid, {len(PTS)} soft ({sum(len(o.data.vertices) if hasattr(o.data, 'vertices') else len(o.data.points) for o, _ in PTS)} points), {len(NUM)} numbers, {len(CALL)} calls"
