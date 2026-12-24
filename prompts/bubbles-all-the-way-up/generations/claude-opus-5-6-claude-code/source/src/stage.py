"""One place, one camera, one clock. The driver (src/render.py) makes a Stage and hands it to the place's build(st).

Every place is built round the origin = the point the film backs away from. The camera stands on the -y side, looks to +y, z is up, x is right. How wide the view is in your units: st.width(t).
(The place "room" is different: it is the ship in real metres, see src/world.py, and the camera leaves the soap bubble through the window.)"""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix
import path
from world import VIEW, WALL_OUT, BUBBLE_R, PLANET_DIR, ROOT
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
R = lambda a, x: Matrix.Rotation(math.radians(a), 4, x)
smooth = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(min(max((x - a) / (b - a), 0.), 1.))

# ---------------------------------------------------------------- the way out of the ship: from the soap film (still 2) past the girl (still 3) through the window to the hull (still 4) and away
_N = (PLANET_DIR + VIEW).normalized(); _e = VIEW.cross(Vector((0, 0, 1))).normalized(); _f = VIEW.cross(_e)
def _aim(at, look): d = (look - at).normalized(); d = d / -d.dot(VIEW); return d.dot(_e), d.dot(_f)
def _u(D):
    a, b = Vector((-.10, .02)), Vector(_aim(VIEW * .37, Vector((0, .035, .012)))); k = smooth(math.log10(D), -1.9, -.55); w = a.lerp(b, k)
    if D > .37: w = Vector(_aim(VIEW * D, Vector((0, .035, .012)).lerp(Vector((0, WALL_OUT, 0)), smooth(math.log10(D), -.43, .9))))
    return w
TAN = math.tan(math.radians(15))                               # the giant's radius as the soap film shows it from very near
def _where(t):
    """where the middle of the picture lies on the mirrored giant, in radii from its middle (right, up, as one sees it): first deep in the sunlit clouds, then the whole world a little right of the middle, alone in the dark"""
    k = smooth(t, 16.7, 19.1); x, y = .45 - .80 * k, .38 - .40 * k; r = math.radians(path.roll(t)); return Vector((y * math.sin(r) - x * math.cos(r), -x * math.sin(r) - y * math.cos(r)))
def _room(t):
    """-> where the camera is, what it looks at (metres)"""
    D = path.distance("room", t); at = _N * BUBBLE_R * (1 - smooth(math.log10(D), -2.2, -.6)) + VIEW * D; w = _u(D)
    if t < 20.7: w = (_where(t) * TAN).lerp(w, smooth(t, 19.35, 20.7))          # then the look wanders to the right and the second planet comes into view
    d = (-VIEW + _e * w[0] + _f * w[1]).normalized(); far = (at - Vector((0, WALL_OUT, 0))).length if D > .6 else D; return at, at + d * far
def _hit(at, d): b = at.dot(d); return -b - math.sqrt(max(b * b - at.length_squared + BUBBLE_R ** 2, 0.))      # how far away the film is in the middle of the picture
def room_camera(t):
    """before about 17 s we back away along the line of sight, so that the film shrinks towards the middle of the picture like the field on it, and only then begin to look round (found and measured by the builder of skin)"""
    if t > 18: return _room(t)
    T = 16.6 + .12 * math.log1p(math.exp((t - 16.6) / .12)); at, look = _room(T); d = (look - at).normalized(); s = _hit(at, d); k = path.distance("room", t) / path.distance("room", T); return at + d * s * (1 - k), at + d * s
EYE = (.0335, .0965, .0488)                          # the front of her left eye in the cabin (from the girl's builder)
def room_focus(t):
    """distance that is sharp: the soap film, the mirrored planets inside the bubble, from 21.3 to 22.6 s over to her eyes, then the window"""
    D = path.distance("room", t)
    if t < 18: at, look = room_camera(t); return (look - at).length
    at, look = room_camera(t); eye = (Vector(EYE) - at).dot((look - at).normalized()); w = smooth(t, 21.3, 22.6) * (1 - smooth(math.log10(D), -.1, .5)); return (D + .012 * smooth(t, 18.8, 20.2)) * (1 - w) + eye * w

def camera_matrix(place, t):
    y, p = path.drift(t); r = path.roll(t)
    if place == "room":
        at, look = room_camera(t); d = look - at; Q = d.normalized().to_track_quat("Y", "Z").to_matrix().to_4x4(); return Matrix.Translation(look) @ Q @ R(y, "Z") @ R(-p, "X") @ Matrix.Translation((0, -d.length, 0)) @ R(90, "X") @ R(r, "Z")
    return R(path.TURN.get(place, 0.), "Y") @ R(y, "Z") @ R(-p, "X") @ Matrix.Translation((0, -path.distance(place, t), 0)) @ R(90, "X") @ R(r, "Z")

class Stage:
    """st.t0, st.t1    the piece of film being drawn now (build only what this piece can see)
    st.frames, st.fps  its frame numbers; st.time(f) = seconds
    st.width(t), st.dist(t)   width of the view and distance of the camera from the origin, in your units
    st.key(owner, "location", fn)   lets fn(t) drive a property: keys at every half frame, so motion blur is right. index=2 for one channel
    st.value(node_tree, fn)   the same as a Value node's output, for shaders and geometry nodes
    In geometry nodes "Scene Time" gives film seconds + st.shift (Blender counts frames from 0 of the film)."""
    def __init__(s, place, frames, fps, size, blur=.5):
        s.place, s.frames, s.fps, s.size = place, frames, fps, size; s.t0, s.t1 = frames[0] / fps, (frames[-1] + 1) / fps; s.shift = 0.; s.blur = blur; s.scene = sc = bpy.context.scene; sc.render.fps = fps; sc.frame_start, sc.frame_end = frames[0], frames[-1]
        s.grid = [f / 2 for f in range(2 * frames[0] - 2, 2 * frames[-1] + 3)]
    def time(s, f): return f / s.fps
    def width(s, t): return path.width(s.place, t)
    def dist(s, t): return path.distance(s.place, t)
    def key(s, owner, prop, fn, index=-1):
        for f in s.grid:
            v = fn(f / s.fps)
            if index >= 0: getattr(owner, prop)[index] = v
            else: setattr(owner, prop, v)
            owner.keyframe_insert(prop, index=index, frame=f)
    def value(s, tree, fn):
        n = tree.nodes.new("ShaderNodeValue")
        for f in s.grid: n.outputs[0].default_value = fn(f / s.fps); n.outputs[0].keyframe_insert("default_value", frame=f)
        return n.outputs[0]
    def camera(s, layer="all"):
        """layer = front: only what is nearer than the origin, back: only what lies behind it. That way a smaller place can be laid between them"""
        c = bpy.data.cameras.new("film"); o = bpy.data.objects.new("film", c); s.scene.collection.objects.link(o); s.scene.camera = o; o.rotation_mode = "QUATERNION"; c.sensor_width = 36.; c.dof.use_dof = True; last = None
        for f in s.grid:
            t = f / s.fps; M = camera_matrix(s.place, t); q = M.to_quaternion()
            if last and q.dot(last) < 0: q.negate()
            last = q; o.location, o.rotation_quaternion = M.translation, q; D = s.dist(t) if s.place != "room" else room_focus(t); w = s.width(t); c.lens = L = path.lens_of(s.place, t); c.dof.focus_distance = D; c.dof.aperture_fstop = max(L * 1e-3 / max(path.aperture(t) * w, 1e-12), 1e-6)
            c.clip_start, c.clip_end = (D if layer == "back" else D * 1e-3), (D if layer == "front" else D * 1e5)
            for p in ("location", "rotation_quaternion"): o.keyframe_insert(p, frame=f)
            for p in ("lens", "clip_start", "clip_end"): c.keyframe_insert(p, frame=f)
            for p in ("focus_distance", "aperture_fstop"): c.dof.keyframe_insert(p, frame=f)
        s.cam = o; return o
