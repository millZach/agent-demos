"""Bake the index-to-index figure eight into ordinary Blender objects and F-curves.

The path is registered against the *posed* hands of this character. No simulation,
Python driver, image sequence or add-on is required after saving the scene.
"""

from math import cos, sin, tau

import bpy
import numpy as np

from orbit import BEAT, active, ease, path_at

UNIT = 1.49 / 1672.0
ORIGIN = np.array([470.25, 836.0, 0.0])
CENTER = np.array([0.0, 0.0, 1.16])
SIGNS = np.array([1.0, -1.0, -1.0])


def project(points):
    return ORIGIN + (points - CENTER)[..., (0, 2, 1)] * SIGNS / UNIT


def unproject(points):
    return CENTER + (points - ORIGIN)[..., (0, 2, 1)] * SIGNS * UNIT


def dye(label, rgb, gain, halo=False):
    material = bpy.data.materials.new("Orbit   /   " + label)
    material.diffuse_color = (*rgb, 1)
    material.use_nodes = True
    tree = material.node_tree
    n, join = tree.nodes.new, tree.links.new
    tree.nodes.clear()
    emit = n("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*rgb, 1)
    emit.inputs["Strength"].default_value = gain
    end = n("ShaderNodeOutputMaterial")
    end.location = (420, 0)
    if halo:
        # A local falloff on a transparent disk, seen only by the camera.
        pos = n("ShaderNodeTexCoord")
        pos.location = (-860, 180)
        d = n("ShaderNodeVectorMath")
        d.operation = "LENGTH"
        d.location = (-655, 180)
        join(pos.outputs["Object"], d.inputs[0])
        fade = n("ShaderNodeMapRange")
        fade.inputs["From Min"].default_value = 0.0
        fade.inputs["From Max"].default_value = 0.041
        fade.inputs["To Min"].default_value = 1.0
        fade.inputs["To Max"].default_value = 0.0
        fade.clamp = True
        fade.location = (-440, 180)
        join(d.outputs["Value"], fade.inputs["Value"])
        soft = n("ShaderNodeMath")
        soft.operation = "POWER"
        soft.inputs[1].default_value = 3.5
        soft.location = (-200, 180)
        join(fade.outputs[0], soft.inputs[0])
        join(soft.outputs[0], emit.inputs["Strength"])
        add = n("ShaderNodeAddShader")
        add.location = (220, 0)
        air = n("ShaderNodeBsdfTransparent")
        air.location = (0, -140)
        join(air.outputs[0], add.inputs[0])
        join(emit.outputs[0], add.inputs[1])
        join(add.outputs[0], end.inputs["Surface"])
    else:
        join(emit.outputs[0], end.inputs["Surface"])
    return material


def attach(group, title, data=None, material=None, parent=None):
    ob = bpy.data.objects.new(title, data)
    group.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    if material is not None:
        data.materials.append(material)
        ob.visible_shadow = False
        ob.visible_diffuse = False
        ob.visible_glossy = False
        ob.visible_transmission = False
        ob.visible_volume_scatter = False
    return ob


def jewel(group, parent):
    """A pearlescent cut stone, orbiting gold hoops and one falloff card."""
    n = 12
    rings = []
    faces = []
    for j, (r, y) in enumerate(
        ((0.0028, -0.0054), (0.0061, -0.0012), (0.0062, 0), (0.0001, 0.0058))
    ):
        for i in range(n):
            a = tau * (i + (j % 2) * 0.5) / n
            rings.append((r * cos(a), y, r * sin(a)))
            if j:
                k, l = (j - 1) * n + i, (j - 1) * n + (i + 1) % n
                faces.extend([(k, l, k + n), (k + n, l, l + n)])
    faces.extend([list(range(n)), list(reversed(range(3 * n, 4 * n)))])
    model = bpy.data.meshes.new("Table and pavilion")
    model.from_pydata(rings, [], faces)
    model.update()
    attach(
        group, "Orbit   /   opal", model, dye("Pearl", (0.95, 0.78, 1.0), 5.0), parent
    )
    # The halo sits immediately behind the crown, always in its local space.
    halo = bpy.data.meshes.new("Bloom falloff")
    halo.from_pydata(
        [
            (x, 0.001, z)
            for x, z in (
                (-0.042, -0.042),
                (0.042, -0.042),
                (0.042, 0.042),
                (-0.042, 0.042),
            )
        ],
        [],
        [(0, 1, 2, 3)],
    )
    halo.update()
    attach(
        group,
        "Orbit   /   penumbra",
        halo,
        dye("Corolla", (0.65, 0.09, 0.98), 1, True),
        parent,
    )
    for k, rgb in ((-1, (1.0, 0.54, 0.18)), (1, (0.9, 0.64, 1.0))):
        label = "Sun" if k < 0 else "Moon"
        hoop = bpy.data.curves.new("Epicycle   /   " + label, "CURVE")
        hoop.dimensions = "3D"
        hoop.bevel_depth = 0.00057
        hoop.bevel_resolution = 1
        line = hoop.splines.new("POLY")
        line.points.add(47)
        line.use_cyclic_u = True
        for i, p in enumerate(line.points):
            a = tau * i / 48
            p.co = (0.0143 * cos(a), k * 0.0048 * sin(a), 0.0051 * sin(a), 1.0)
        ob = attach(group, "Orbit   /   " + label, hoop, dye(label, rgb, 3.1), parent)
        ob.rotation_euler.y = 0.88 * k


def strand(group, frames, positions, energy, title, color, width, store):
    geo = bpy.data.curves.new(title, "CURVE")
    geo.dimensions = "3D"
    geo.resolution_u = 3
    geo.bevel_depth = width
    geo.bevel_resolution = 1
    geo.twist_mode = "MINIMUM"
    spline = geo.splines.new("NURBS")
    spline.points.add(positions.shape[1] - 1)
    spline.order_u = 3
    spline.use_endpoint_u = True
    attach(group, title, geo, dye(title, color, 2.7))
    channels = []
    for i, p in enumerate(spline.points):
        p.co = (*positions[0, i], 1)
        p.radius = float(energy[0, i])
        channels.extend(
            [
                (p.path_from_id("co"), "Path", positions[:, i]),
                (p.path_from_id("radius"), "Fade", energy[:, i]),
            ]
        )
    store(geo, title + "   /   arc", frames, channels)


def illuminate(scene, rig, frames, body, store):
    group = bpy.data.collections.new("Orbit   /   fingertip choreography")
    scene.collection.children.link(group)
    seconds = (frames.astype("d") - 1) / 60
    b = seconds / BEAT
    phase = tau * seconds / 15
    nails = np.zeros((len(frames), 2, 5, 3))
    deps = bpy.context.evaluated_depsgraph_get()
    for j, f in enumerate(frames):
        scene.frame_set(int(f))
        evaluated = rig.evaluated_get(deps)
        for k, side in enumerate(("R", "L")):
            bone = evaluated.pose.bones["Index3." + side]
            tip = bone.tail + bone.matrix.to_3x3().col[2].normalized() * 0.002
            nails[j, k, 1] = project(np.array(evaluated.matrix_world @ tip))
    loc = unproject(path_at(seconds, nails))
    assert np.allclose(nails[0], nails[-1], atol=0.002)
    carrier = attach(group, "Orbit   /   guiding light")
    carrier.empty_display_type = "SPHERE"
    carrier.empty_display_size = 0.009
    size = (0.95 + 0.12 * body[:, 11] + 0.53 * body[:, 7]) * active(b)
    size = np.maximum(0.00001, size)
    spin = np.column_stack((0 * b, 5 * phase, 0 * b))
    store(
        carrier,
        "Velvet Orbit   /   pearl",
        frames,
        [
            ("location", "Travel", loc),
            ("scale", "Spark", np.repeat(size[:, None], 3, axis=1)),
            ("rotation_euler", "Spin", spin),
        ],
    )
    jewel(group, carrier)
    # Time-lagged points are cyclic indices into the sampled path. Let the
    # tip's speed vary freely without changing the time it takes light to fade.
    lag = np.arange(0, 88)
    age = lag * (seconds[1] - seconds[0])
    history = (np.arange(len(frames))[:, None] - lag[None, :]) % (len(frames) - 1)
    old = b[history]
    alive = active(old) * (0.38 + 0.62 * ease(0.9, 2.1, old) * ease(31.47, 29.88, old))
    alive *= (1 - ease(15.93, 16.65, b) * ease(21.25, 20.61, b))[:, None]
    alive *= 1 - (ease(16.2, 16.8, b) * ease(22.5, 20.7, b))[:, None] * (age > 0.83)
    radius = np.maximum(1e-5, alive * (1 - age / age[-1]) ** 1.42)
    xyz = loc[history]
    strand(
        group, frames, xyz, radius, "Pearl trail", (0.89, 0.22, 0.97), 0.00143, store
    )
    # Rotate two fine strands around a shared, smooth core.
    tangent = np.roll(loc[:-1], 1, axis=0) - np.roll(loc[:-1], -1, axis=0)
    normal = np.column_stack((tangent[:, 2], np.zeros(len(tangent)), -tangent[:, 0]))
    normal /= np.maximum(0.002, np.linalg.norm(normal, axis=1)[:, None])
    normal = normal[history]
    angle = 7.5 * age + 3 * phase[:, None] - 0.4
    offset = normal * np.sin(angle)[..., None]
    offset[..., 1] = -np.cos(angle)
    span = (1 - np.exp(-age * 7)) * (
        0.009 + 0.0029 * np.sin(3 * age - 4 * phase[:, None])
    )
    for k, name, color in (
        (1, "Iris", (0.41, 0.13, 1.0)),
        (-1, "Honey", (1.0, 0.53, 0.22)),
    ):
        strand(
            group,
            frames,
            xyz + k * offset * span[..., None],
            radius,
            name + " trail",
            color,
            0.00059,
            store,
        )
    print("Orbit baked to 3 moving splines and a faceted pearl", flush=True)
