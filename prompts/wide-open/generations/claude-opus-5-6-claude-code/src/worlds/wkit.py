"""Shared pieces for all seven worlds and the flower: where each world stands, its sky, its sun, and the windows (ray portals) between places.
Used by worlds/ and worlds2/. Metres, z up. Everything about one world is built round ITS OWN origin; put() then moves it to its place.

The trick: every world is a closed ball of sky, 1000 m from the next one. A window is any surface (a petal, a pool, the inside of a shell) whose material sends a ray that
enters pose A on from pose B somewhere else. The camera makes the same jump, so nobody sees a cut."""
import math
import bpy, mathutils
from mathutils import Matrix, Vector, Euler

SKY = 420.0                                                 # radius of a world's ball of sky. Nothing may stick out of it
PLACE = {0: (0, 0, 0), 1: (500, 500, 500), 2: (-500, 500, 500), 3: (500, -500, 500), 4: (-500, -500, 500), 5: (500, 500, -500), 6: (-500, 500, -500), 7: (500, -500, -500)}
SPOT = 2.0                                                  # see sun()


def collection(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c


def put(n, col):
    """Moves everything of a world (built round 0, 0, 0) to its place, by one empty. Call once, at the end of the build."""
    e = bpy.data.objects.new(f"worlds_place{n}", None); col.objects.link(e); e.location = PLACE[n]
    for o in col.all_objects:
        if o.parent is None and o is not e:
            o.parent = e
    return e


# ---- poses and windows ----
def pose(pos, yaw=0, pitch=0, roll=0):
    """A place to look from: x right, y AHEAD, z up. yaw + = right, pitch + = up, roll + = clockwise. Degrees."""
    a, b, c = map(math.radians, (yaw, pitch, roll))
    return Matrix.Translation(pos) @ (Matrix.Rotation(-a, 4, "Z") @ Matrix.Rotation(b, 4, "X") @ Matrix.Rotation(c, 4, "Y"))


def at(n, m):
    """A pose given in world n's own numbers, in scene numbers."""
    return Matrix.Translation(PLACE[n]) @ m


def jump(a, b):
    """The move that takes pose a (scene numbers) to pose b (scene numbers)."""
    return b @ a.inverted()


def aim_window(ob, X, c=None, look=None, k=1.0, s=1.0, slot="w"):
    """Tells one object where its window leads: X = jump(a, b). Every petal can have its own; they share one material.
    c = the middle of the window, look = a point the window is looked at from (only matter when k is not 1).
    k = lens: 1 is a true hole. 4 shows four times as wide a piece of the other world, as a dewdrop does. Must be back at 1 (with s = 1) in the last frames before we fly through.
    s = how much faster places slide by behind it than they would (more depth)."""
    c = Vector(c) if c is not None else ob.matrix_world.to_translation(); look = Vector(look) if look is not None else c - Vector((0, 1, 0))
    q = X.to_3x3().to_euler("XYZ"); ob[slot + "_c"] = [float(v) for v in c]; ob[slot + "_r"] = [float(v) for v in look]; ob[slot + "_o"] = [float(v) for v in X @ c]
    ob[slot + "_e"] = [float(v) for v in q]; ob[slot + "_k"] = [float(k), float(s), 0.0]


def portal(nt, tint=(1, 1, 1), slot="w", turned=False):
    """Adds the window shader to a node tree and returns its output socket. Where it leads is read from each object (aim_window).
    turned: the whole flower stands turned in the scene (in `time`): object property w_t = the turn (XYZ angles) that brings a direction of the scene back into the flower's own axes."""
    N, L = nt.nodes.new, nt.links.new

    def at_(name):
        t = N("ShaderNodeAttribute"); t.attribute_type = "OBJECT"; t.attribute_name = slot + name; return t.outputs["Vector"]

    def vm(op, a, b=None, scale=None):
        n = N("ShaderNodeVectorMath"); n.operation = op; L(a, n.inputs[0])
        if b is not None:
            L(b, n.inputs[1])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs["Scale"].default_value = scale
            else:
                L(scale, n.inputs["Scale"])
        return n.outputs["Value"] if op == "DOT_PRODUCT" else n.outputs[0]
    g = N("ShaderNodeNewGeometry"); c, e = at_("_c"), at_("_e"); ks = N("ShaderNodeSeparateXYZ"); L(at_("_k"), ks.inputs[0]); k, s = ks.outputs[0], ks.outputs[1]
    d = vm("SCALE", g.outputs["Incoming"], scale=-1)
    if turned:
        tw = N("ShaderNodeVectorRotate"); tw.rotation_type = "EULER_XYZ"; L(d, tw.inputs["Vector"]); L(at_("_t"), tw.inputs["Rotation"]); d = tw.outputs[0]
    a = vm("NORMALIZE", vm("SUBTRACT", c, at_("_r"))); along = vm("SCALE", a, scale=vm("DOT_PRODUCT", d, a))
    d = vm("NORMALIZE", vm("ADD", along, vm("SCALE", vm("SUBTRACT", d, along), scale=k)))

    def rot(v):
        r = N("ShaderNodeVectorRotate"); r.rotation_type = "EULER_XYZ"; L(v, r.inputs["Vector"]); L(e, r.inputs["Rotation"]); return r.outputs[0]
    p = N("ShaderNodeBsdfRayPortal"); p.inputs["Color"].default_value = (*tint, 1)
    L(vm("ADD", rot(vm("SCALE", vm("SUBTRACT", g.outputs["Position"], c), scale=s)), at_("_o")), p.inputs["Position"]); L(rot(d), p.inputs["Direction"])
    return p.outputs[0]


def window_material(name):
    """A plain, perfectly clear window. For edges, veins, water and so on mix portal() into your own material."""
    m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(portal(nt), o.inputs["Surface"]); return m


# ---- light ----
def sun(n, col, az, el, strength=4.0, color=(1, .95, .86), size=.53, wide=60, name="sun"):
    """The sun (or a moon) of one world: a lamp far away but INSIDE its ball of sky, so it cannot reach the other worlds. az 0 = ahead (+y), + = right; el = height, degrees.
    strength as for a Blender sun (3 to 6 = daylight at exposure 0). size in degrees. Lights everything within about 150 m of the world's origin."""
    a, b = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))); far = SKY * .93
    l = bpy.data.lights.new(f"worlds{n}_{name}", "SPOT"); l.energy = strength * far * far * 4 * math.pi * SUN_CAL; l.color = color; l.shadow_soft_size = far * math.tan(math.radians(size / 2))
    l.spot_size = math.radians(wide); l.spot_blend = .15; o = bpy.data.objects.new(l.name, l); col.objects.link(o); o.location = d * far; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o


def reflector(name, col, pos, target, light, wide=24, color=(1, .87, .70), size=.7):
    """Soft light on somebody's face, as from a white cloth held up beside the way. light = as sun strength, at the target. Its cone only reaches the head and chest."""
    p, q = Vector(pos), Vector(target); d = p - q; l = bpy.data.lights.new(name, "SPOT"); l.energy = light * d.length_squared * 4 * math.pi; l.color = color; l.shadow_soft_size = size; l.spot_size = math.radians(wide); l.spot_blend = 1.0
    o = bpy.data.objects.new(name, l); col.objects.link(o); o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.visible_camera = False; return o


SUN_CAL = 1.0


def ball(name, col, r=SKY, seg=64):
    """The ball of sky, seen from inside."""
    import bmesh
    me = bpy.data.meshes.new(name); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg // 2, radius=r); bmesh.ops.reverse_faces(b, faces=b.faces)
    for f in b.faces:
        f.smooth = True
    b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o


def sky(n, col, stops, strength=1.0):
    """A sky by height: stops = [(height -1 (straight down) to 1 (straight up), (r, g, b)), ...], linear colours. Returns (object, material, node tree, colour socket, emission node)
    so that clouds, stars or moons can be mixed in before the emission."""
    o = ball(f"worlds{n}_sky", col); m = bpy.data.materials.new(o.name); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    tc = N("ShaderNodeTexCoord"); nz = N("ShaderNodeVectorMath"); nz.operation = "NORMALIZE"; L(tc.outputs["Object"], nz.inputs[0]); nz.name = "dir"
    sx = N("ShaderNodeSeparateXYZ"); L(nz.outputs[0], sx.inputs[0]); mr = N("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1; L(sx.outputs["Z"], mr.inputs[0])
    cr = N("ShaderNodeValToRGB"); L(mr.outputs[0], cr.inputs[0]); e = cr.color_ramp; e.interpolation = "EASE"
    while len(e.elements) < len(stops):
        e.elements.new(.5)
    for k, (h, c) in enumerate(sorted(stops)):
        e.elements[k].position = (h + 1) / 2; e.elements[k].color = (*c, 1)
    em = N("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; L(cr.outputs[0], em.inputs["Color"]); out = N("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"; o.data.materials.append(m); o.visible_shadow = False
    return o, m, nt, cr.outputs[0], em


def surface(name, color=(.8, .8, .8), rough=.5, **more):
    """A Principled material; more = other inputs by name with _ for spaces, e.g. Subsurface_Weight=.3. Returns (material, node tree, principled node)."""
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    for k, v in more.items():
        i = b.inputs[k.replace("_", " ")]; i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and len(i.default_value) == 4 else v
    return m, nt, b


def keys(ob, path, frames, values, index=None):
    """Fast straight-line keyframes: ob = an object, material node tree or other data block, values (frames,) or (frames, parts). path as for keyframe_insert."""
    import numpy as np
    v = np.atleast_2d(np.asarray(values, float).T).T; ad = ob.animation_data or ob.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(ob.name)
        sl = ad.action.slots.new(ob.id_type, ob.name); ad.action_slot = sl
    ch = _bag(ad); f = np.asarray(frames, float)
    for i in range(v.shape[1]):
        j = i if index is None else index
        old = ch.fcurves.find(path, index=j); co = np.stack([f, v[:, i]], 1)
        if old:                                             # one run may hold frames far apart, animate is then called once for each stretch: keep the keys of the others
            m = len(old.keyframe_points); k = np.empty(2 * m); old.keyframe_points.foreach_get("co", k); k = k.reshape(m, 2); k = k[(k[:, 0] < f.min() - 1e-3) | (k[:, 0] > f.max() + 1e-3)]; co = np.concatenate([k, co]); co = co[np.argsort(co[:, 0], kind="stable")]; ch.fcurves.remove(old)
        c = ch.fcurves.new(path, index=j); c.keyframe_points.add(len(co)); c.keyframe_points.foreach_set("co", co.ravel()); c.keyframe_points.foreach_set("interpolation", np.ones(len(co), int)); c.update()


def _bag(ad):
    a = ad.action; lay = a.layers[0] if a.layers else a.layers.new("L"); st = lay.strips[0] if lay.strips else lay.strips.new(type="KEYFRAME"); return st.channelbag(ad.action_slot, ensure=True)
