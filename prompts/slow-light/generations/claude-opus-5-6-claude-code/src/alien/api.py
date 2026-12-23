"""The listener for a Blender scene.

    import sys; sys.path.insert(0, "<project>/alien"); import api as alien
    us = alien.load()                                  # full detail; alien.load("shadow", detail="low") is a light copy that only throws shadows
    us.pose("raise_hand", halo_R=-.5)                  # a named pose, with any value changed
    us.pose(neck=10, pitch=8, blink=.4)                # or values on top of standing
    us.pose(alien.mix("stand", "raise_hand", .3))      # part of the way between two poses
    us.pose("stand", frame=1); us.pose("raise_hand", frame=30)      # with keys
    face.pool_light()                                  # for the copy the pool shows: light from the sunlit stones and the water
    us.first_person()                                  # hide our own face from the camera, keep its shadow and reflection
    camera.matrix_world = us.eye.matrix_world          # the eyes: looks where the creature looks

Load one copy for each moment the light shows: us now, our shadow three seconds ago, our reflection. Copies share nothing but the file.
Values, all listed in pose.STAND: amounts run 0..1 (halo 1 open 0 folded, halo_L/_R added to it; blink, haw, lips, sip, breath, throat, nostrils, curl_*, spread_*, shrug_*), angles are degrees
(pelvis, bend, neck, neck_curl, pitch, yaw, roll, chest_turn, heading, eye_yaw, eye_pitch), places are centimetres in the creature's own space (hand_*, foot_*, eye_at, x y z).
Looking straight down needs pelvis + bend + neck + neck_curl - pitch = 90."""
import bpy, concurrent.futures, math, os, pathlib, sys
import numpy as np
from mathutils import Matrix, Vector
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import pose as solver
from pose import POSES, STAND, mix
LIB = pathlib.Path(os.environ.get("ALIEN_LIB") or HERE.parent / "assets" / "alien.blend").resolve(); CM = .01; last = None
FACE = ("head", "feelers", "bristles", "fur_head", *(f"{k}_{s}" for s in "RL" for k in ("halo", "fuzz", "eye", "iris", "lens", "grain", "tear", "haw")))
COATS, HANDS = [], concurrent.futures.ThreadPoolExecutor(8)
class Hairs:
    """One coat of hair: three points each, every hair on its own two bones. Moved here and not by Blender's armature and nodes, which took many seconds a picture."""
    STEP = 40000
    def __init__(s, o, names):
        d = o.data
        if "moved" in o: raise ValueError(f"{o.name} is not at rest any more: load a new copy")
        at = {n: i for i, n in enumerate(names)}; own = np.array([at[n] for n in o["bones"].split(",")]); P, H = np.empty(len(d.points) * 3, "f4"), np.empty(len(d.curves) * 3, "f4"); d.attributes["position"].data.foreach_get("vector", P); d.attributes["hang"].data.foreach_get("vector", H); H = H.reshape(-1, 3); s.o, s.rest, s.a, s.b, s.w = o, P.reshape(-1, 3, 3), own[H[:, 0].astype(int)], own[H[:, 1].astype(int)], H[:, 2, None, None].copy(); o["moved"] = 1
    def put(s, M):
        """M: how every bone moved from rest, 4x4, metres."""
        P = np.empty_like(s.rest)
        def some(i): q = slice(i, i + s.STEP); w = s.w[q]; m = M[s.a[q]] * (1 - w) + M[s.b[q]] * w; P[q] = s.rest[q] @ m[:, :3, :3].transpose(0, 2, 1) + m[:, None, :3, 3]
        list(HANDS.map(some, range(0, len(s.a), s.STEP))); d = s.o.data; d.attributes["position"].data.foreach_set("vector", P.ravel()); d.update_tag()
@bpy.app.handlers.persistent
def comb_all(*_):
    """Before every picture, and after every change of frame, all coats go where their bones are."""
    for q in list(COATS):
        try: q.comb()
        except ReferenceError: COATS.remove(q)          # that copy is gone
for _h in (bpy.app.handlers.render_pre, bpy.app.handlers.frame_change_post): _h.append(comb_all)
class Listener:
    def __init__(s, name, rig, eye, parts):
        s.name, s.rig, s.eye, s.parts = name, rig, eye, parts; s.rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}; s.par = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}; s.values = dict(STAND); deep = lambda n: 1 + deep(s.par[n]) if s.par[n] else 0; s.order = sorted(s.rest, key=deep); at = {n: i for i, n in enumerate(s.order)}; s.tree = [(n, at.get(s.par[n], -1), np.array(s.rest[n], float), np.linalg.inv(np.array(s.rest[n], float))) for n in s.order]; s.at = None; s.coat = [Hairs(o, s.order) for o in parts.values() if o.type == "CURVES" and "hang" in o.data.attributes]; s.coat and COATS.append(s)
    def moved(s):
        """How every bone moved from its resting place (4x4, metres, in the rig's own space, in the order of s.order), read from the rig as it was just set, without bringing the scene up to date."""
        M = np.empty((len(s.tree), 4, 4)); pb = s.rig.pose.bones
        for i, (n, p, r, q) in enumerate(s.tree): a = r @ np.array(pb[n].matrix_basis) @ q; M[i] = M[p] @ a if p >= 0 else a
        return M.astype("f4")
    def comb(s):
        """Puts every hair of the coat where its bones are now. pose() does it, and so does every picture before it starts, so code that turns the bones itself (take/film.py) has nothing to call."""
        if s.coat:
            M = s.moved(); k = M.tobytes()
            if k != s.at: [q.put(M) for q in s.coat]; s.at = k
        return s
    def pose(s, named=None, frame=None, **values):
        """Named pose (or a dict of values), then single values on top. With frame, sets keys there."""
        v = {**(POSES[named] if isinstance(named, str) else named or {}), **values}; M = solver.pose(**v); s.values = {**STAND, **v}; m = {}
        for n, a in M.items(): q = Matrix(a.tolist()); q.translation *= CM; m[n] = q
        for n, pb in s.rig.pose.bones.items():
            p = s.par[n]; r = s.rest[n]; pb.matrix_basis = r.inverted() @ ((m[p].inverted() @ m[n]) if p else m[n]) @ r
            if frame is not None:
                for ch in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(ch, frame=frame)
        s.comb(); bpy.context.view_layer.update(); return s
    def nose(s, camera=None, show=.105, side=-1.6, light=1.0, tilt=10.5):
        """Not used in the film any more, and nose() does not switch the part on: set hide_render False for that. The dim soft edge of our own muzzle with two or three feelers, at the bottom of our view; only the camera sees it. show = how far it reaches into the picture, a share of its height. side = degrees off the middle, left is minus. light = its own dim light: turn it up or down with the scene.
        With a camera it hangs on that camera and always sits right. Without one it hangs on the eyes and is set for an 18 mm lens tilted `tilt` degrees below where the head looks."""
        o = s.parts.get("muzzle_view")
        if not o: return s
        r = bpy.context.scene.render; w, h = max(r.resolution_x, 1), max(r.resolution_y, 1); half = .5 * (camera.data.sensor_width / camera.data.lens if camera else 2.0) * h / w; edge = -math.degrees(math.atan(half * (1 - 2 * show))) - (0 if camera else tilt)
        o.parent = camera or s.eye; o.matrix_parent_inverse = Matrix(); o.location = (0, 0, 0); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (Matrix.Rotation(math.radians(-side), 3, "Y") @ Matrix.Rotation(math.radians(edge - o["top"]), 3, "X")).to_quaternion(); o["nose_light"] = float(light); return s
    def first_person(s, on=True):
        """Our own face hidden from the camera only. The soft tip of our muzzle (nose()) stays out of the picture: nobody could tell what it was (decided on 22 December)."""
        for k in FACE:
            if k in s.parts: s.parts[k].visible_camera = not on
        if "muzzle_view" in s.parts: s.parts["muzzle_view"].hide_render = s.parts["muzzle_view"].hide_viewport = True
        return s
    def pool_light(s, stones=1.0, water=1.0, halo=False):
        """Light from below for the copy the water shows: sunlit stones left and right of us (warm, each leaves one bright spot in the eye on its side) and the blue the water throws back. Real, but several times stronger than it would be, so that the face holds against the glowing ears.
        Falls on this copy only and shows in no mirror. Stands still at the rim (hangs on the rig's root), so it stays put while the head sinks. Call again to change it."""
        n = f"light on {s.name}"; c = bpy.data.collections.get(n) or bpy.data.collections.new(n)
        for o in list(c.objects): c.objects.unlink(o)
        for k, o in s.parts.items():
            if k != "muzzle_view" and (halo or not k.startswith(("halo", "fuzz"))): c.objects.link(o)
        for k, at, aim, size, watt, col in (("stone R", (.74, .02, -.37), (.02, .33, -.10), (.46, .24), 3.6 * stones, (1.0, .80, .58)), ("stone L", (-.80, .07, -.36), (-.02, .33, -.10), (.52, .22), 3.0 * stones, (1.0, .82, .62)), ("water", (0, .46, -.47), (0, .36, 0), (.95, .75), .5 * water, (.36, .58, 1.0))):
            name = f"{s.name} {k}"; o = bpy.data.objects.get(name)
            if not o: o = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); (s.rig.users_collection[0] if s.rig.users_collection else bpy.context.scene.collection).objects.link(o)
            o.parent = s.rig; o.location = at; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y"); l = o.data; l.shape = "ELLIPSE"; l.size, l.size_y = size; l.energy, l.color = watt, col; o.visible_camera = False; o.light_linking.receiver_collection = c
        return s
    def only(s, camera=True, shadow=True, mirror=True, bounce=True, parts=None):
        """What this copy is for: seen directly, throwing shadows, seen in the water, reached by bounced light."""
        for k, o in s.parts.items():
            if k != "muzzle_view" and (parts is None or k in parts): o.visible_camera, o.visible_shadow, o.visible_glossy, o.visible_diffuse, o.visible_transmission = camera, shadow, mirror, bounce, bounce
        return s
    def objects(s): return [s.rig, s.eye, *s.parts.values()]
def load(name="listener", detail="fine", parts=None, collection=None, cord="R"):
    """Put a copy into the scene. detail: fine or low. parts: only these, by name. cord: the wrist that wears the plaited cord, R or L."""
    global last
    with bpy.data.libraries.load(str(LIB), link=False) as (src, dst): pre = "low_" if detail == "low" else ""; want = [n for n in src.objects if n not in ("listener_rig", "eye_point") and n.startswith("low_") == bool(pre) and (parts is None or n.removeprefix("low_").removesuffix("_lines") in parts) and not (n[:-2] in ("cord", "beads", "ring") and n[-1] != cord)]; dst.objects = ["listener_rig", "eye_point"] + want
    col = bpy.data.collections.new(name); (collection or bpy.context.scene.collection).children.link(col); rig, eye, got = dst.objects[0], dst.objects[1], {}
    for o in dst.objects: col.objects.link(o)
    for o in dst.objects[2:]:
        if "part" in o: got[o["part"]] = o; o.name = f"{name}.{o['part']}"          # what has no part name is fur_body_lines, which only hand/sleeve.py reads
    rig.name, eye.name = name + ".rig", name + ".eye_point"; rig.hide_render = True; last = Listener(name, rig, eye, got); last.first_person(False); return last.pose()
def pose(named=None, who=None, frame=None, **values): return (who or last).pose(named, frame, **values)
