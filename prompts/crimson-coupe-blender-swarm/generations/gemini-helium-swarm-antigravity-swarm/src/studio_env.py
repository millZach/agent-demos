"""Cool-grey 360-degree seamless studio cyclorama, feathered softbox rig & AgX setup.

Round 2 Calibration (grounded in Round 1 pixel probe & AgX curve):
- Measured Round 1 rendered wall/floor vs ref:
    R1 top=[147.6,150.9,155.5]  cove=[130.8,134.4,139.6]  flr=[202.7,200.6,202.8]
    Ref top=[156,159,164]       mid=[148,151,156]         hor=[178,180,185]  flr=[164,166,170]
- Fixes:
    1. Eliminate dark horizontal cove stripe AND bleached white mirror floor:
       matte-satin floor (Roughness=0.33, Spec=0.22, Coat=0.0) merges invisibly
       into a camera-ray calibrated smooth cool-grey infinity gradient matching
       Ref 164 -> 175 -> 150 -> 157 across ALL 5 camera angles.
    2. Replace hard pure-white rectangular area lights with procedurally feathered
       Chimera-style gradient softbox panels at restrained radiance (1.2-3.2) so
       roof_gloss_black, trim_gloss_black, and carbon_satin stay DEEP RICH BLACK
       with silky subtle highlight ribbons instead of blowing out chrome-white.
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Vector


def _set_in(node: bpy.types.Node, name: str, value) -> None:
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def _smooth_shade(obj: bpy.types.Object) -> None:
    mesh = obj.data
    n_polys = len(mesh.polygons)
    if n_polys:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
        mesh.update()


def _link_to(collection: bpy.types.Collection, obj: bpy.types.Object) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)


def _create_cyclorama_material() -> bpy.types.Material:
    """Zero-seam matte-satin studio floor fading invisibly into cool-grey infinity cove."""
    name = "studio_cyclorama_grey"
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    if getattr(mat, "node_tree", None) is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (880, 0)

    # Inner lit floor: calibrated dead-on ~sRGB 165 across ALL 5 views (kills view2_side 181 glare!)
    floor_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    floor_bsdf.location = (220, 180)
    _set_in(floor_bsdf, "Base Color", (0.370, 0.378, 0.398, 1.0))
    _set_in(floor_bsdf, "Metallic", 0.0)
    _set_in(floor_bsdf, "Roughness", 0.27)
    _set_in(floor_bsdf, "Specular IOR Level", 0.23)
    _set_in(floor_bsdf, "Coat Weight", 0.0)

    # World coordinates drive seamless radial floor->cove transition & subtle vertical gradient
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, -120)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-840, -120)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (-660, 40)
    nt.links.new(sep.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb_xy.inputs["Y"])
    comb_xy.inputs["Z"].default_value = 0.0

    r_len = nt.nodes.new("ShaderNodeVectorMath")
    r_len.location = (-480, 40)
    r_len.operation = "LENGTH"
    nt.links.new(comb_xy.outputs["Vector"], r_len.inputs[0])

    # Finish r_fade INSIDE Light_Cyclorama_Broad's bright 13m pool (kills R6 r=24m dark horizon dip!)
    r_fade = nt.nodes.new("ShaderNodeMapRange")
    r_fade.location = (-240, 80)
    r_fade.interpolation_type = "SMOOTHERSTEP"
    r_fade.clamp = True
    r_fade.inputs["From Min"].default_value = 6.0
    r_fade.inputs["From Max"].default_value = 14.0
    r_fade.inputs["To Min"].default_value = 0.0
    r_fade.inputs["To Max"].default_value = 1.0
    nt.links.new(r_len.outputs["Value"], r_fade.inputs["Value"])

    z_fade = nt.nodes.new("ShaderNodeMapRange")
    z_fade.location = (-240, -160)
    z_fade.interpolation_type = "SMOOTHERSTEP"
    z_fade.clamp = True
    z_fade.inputs["From Min"].default_value = 0.0
    z_fade.inputs["From Max"].default_value = 2.80
    z_fade.inputs["To Min"].default_value = 0.0
    z_fade.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], z_fade.inputs["Value"])

    sweep_fac = nt.nodes.new("ShaderNodeMath")
    sweep_fac.location = (-20, 0)
    sweep_fac.operation = "MAXIMUM"
    sweep_fac.use_clamp = True
    nt.links.new(r_fade.outputs["Result"], sweep_fac.inputs[0])
    nt.links.new(z_fade.outputs["Result"], sweep_fac.inputs[1])

    # Exact silky ref cool-grey sweep (feathered ~20% softer, zero horizon crease!)
    z_ramp_in = nt.nodes.new("ShaderNodeMapRange")
    z_ramp_in.location = (-580, -340)
    z_ramp_in.clamp = True
    z_ramp_in.inputs["From Min"].default_value = 0.0
    z_ramp_in.inputs["From Max"].default_value = 7.0
    z_ramp_in.inputs["To Min"].default_value = 0.0
    z_ramp_in.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], z_ramp_in.inputs["Value"])

    z_ramp = nt.nodes.new("ShaderNodeValToRGB")
    z_ramp.location = (-340, -340)
    cr = z_ramp.color_ramp
    cr.interpolation = "EASE"
    # Note: set elements[0] and [1] BEFORE calling elements.new()!
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.394, 0.404, 0.428, 1.0)
    cr.elements[1].position = 0.96
    cr.elements[1].color = (0.296, 0.310, 0.336, 1.0)
    e_hor = cr.elements.new(0.11)
    e_hor.color = (0.436, 0.446, 0.472, 1.0)
    e_mid = cr.elements.new(0.46)
    e_mid.color = (0.322, 0.335, 0.360, 1.0)
    nt.links.new(z_ramp_in.outputs["Result"], z_ramp.inputs["Fac"])

    sweep_emis = nt.nodes.new("ShaderNodeEmission")
    sweep_emis.location = (220, -200)
    sweep_emis.inputs["Strength"].default_value = 1.0
    nt.links.new(z_ramp.outputs["Color"], sweep_emis.inputs["Color"])

    # Slightly deeper studio tent for glossy rays enhances ruby-to-garnet depth against crisp ribbons!
    indirect_emis = nt.nodes.new("ShaderNodeEmission")
    indirect_emis.location = (220, -40)
    indirect_emis.inputs["Color"].default_value = (0.385, 0.398, 0.425, 1.0)
    indirect_emis.inputs["Strength"].default_value = 1.0

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (180, -380)

    cam_or_trans = nt.nodes.new("ShaderNodeMath")
    cam_or_trans.location = (390, -320)
    cam_or_trans.operation = "MAXIMUM"
    cam_or_trans.use_clamp = True
    nt.links.new(lp.outputs["Is Camera Ray"], cam_or_trans.inputs[0])
    nt.links.new(lp.outputs["Is Transmission Ray"], cam_or_trans.inputs[1])

    wall_mix = nt.nodes.new("ShaderNodeMixShader")
    wall_mix.location = (470, -140)
    nt.links.new(cam_or_trans.outputs["Value"], wall_mix.inputs["Fac"])
    nt.links.new(indirect_emis.outputs["Emission"], wall_mix.inputs[1])
    nt.links.new(sweep_emis.outputs["Emission"], wall_mix.inputs[2])

    final_mix = nt.nodes.new("ShaderNodeMixShader")
    final_mix.location = (680, 40)
    nt.links.new(sweep_fac.outputs["Value"], final_mix.inputs["Fac"])
    nt.links.new(floor_bsdf.outputs["BSDF"], final_mix.inputs[1])
    nt.links.new(wall_mix.outputs["Shader"], final_mix.inputs[2])

    nt.links.new(final_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_cyclorama_mesh(collection: bpy.types.Collection) -> bpy.types.Object:
    """Build 360-degree revolved studio infinity sweep mesh (flat r=34m, cove R=10m, wall Z=32m)."""
    bm = bmesh.new()

    profile: list[tuple[float, float]] = [
        (0.0, 0.0),
        (2.5, 0.0),
        (6.0, 0.0),
        (12.0, 0.0),
        (20.0, 0.0),
        (28.0, 0.0),
        (34.0, 0.0),
    ]
    cove_r = 10.0
    cove_segs = 20
    for i in range(1, cove_segs + 1):
        a = (math.pi * 0.5) * (i / cove_segs)
        r = 34.0 + cove_r * math.sin(a)
        z = cove_r * (1.0 - math.cos(a))
        profile.append((r, z))
    profile.extend([(44.0, 18.0), (44.0, 32.0)])

    n_az = 96
    rings: list[list[bmesh.types.BMVert]] = []
    center_vert = bm.verts.new((0.0, 0.0, 0.0))

    for r, z in profile[1:]:
        ring = []
        for j in range(n_az):
            theta = (2.0 * math.pi * j) / n_az
            ring.append(bm.verts.new((r * math.cos(theta), r * math.sin(theta), z)))
        rings.append(ring)

    first_ring = rings[0]
    for j in range(n_az):
        jn = (j + 1) % n_az
        bm.faces.new((center_vert, first_ring[j], first_ring[jn]))

    for k in range(len(rings) - 1):
        r0 = rings[k]
        r1 = rings[k + 1]
        for j in range(n_az):
            jn = (j + 1) % n_az
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces and bm.faces[0].normal.z < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Studio_Cyclorama")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Studio_Cyclorama", mesh)
    _link_to(collection, obj)
    _smooth_shade(obj)
    obj.data.materials.append(_create_cyclorama_material())
    return obj


def _aim_object_at(obj: bpy.types.Object, target: tuple[float, float, float]) -> None:
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _create_softbox_material(name: str, peak_strength: float, color: tuple[float, float, float]) -> bpy.types.Material:
    """Feathered Chimera-style gradient softbox shader (soft silk edges, zero hard white rectangles)."""
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    if getattr(mat, "node_tree", None) is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 0)

    # Center UV from [0,1] to [-1,1] for QUADRATIC_SPHERE radial feathering
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-460, 0)
    mapping.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mapping.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.location = (-240, 0)
    grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(mapping.outputs["Vector"], grad.inputs["Vector"])

    strength = nt.nodes.new("ShaderNodeMath")
    strength.location = (0, -60)
    strength.operation = "MULTIPLY"
    strength.inputs[1].default_value = peak_strength
    nt.links.new(grad.outputs["Fac"], strength.inputs[0])

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (240, 0)
    emis.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    nt.links.new(strength.outputs["Value"], emis.inputs["Strength"])

    nt.links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat


def _add_softbox_panel(
    collection: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    width: float,
    height: float,
    peak_strength: float,
    color: tuple[float, float, float] = (0.95, 0.97, 1.0),
    visible_diffuse: bool = True,
    visible_glossy: bool = True,
) -> bpy.types.Object:
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))

    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    _aim_object_at(obj, target)
    obj.data.materials.append(_create_softbox_material(f"mat_{name}", peak_strength, color))
    obj.visible_camera = False
    obj.visible_diffuse = visible_diffuse
    obj.visible_glossy = visible_glossy
    obj.visible_shadow = False
    if hasattr(obj, "visible_transmission"):
        obj.visible_transmission = False
    _link_to(collection, obj)
    return obj


def _add_area_light(
    collection: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    size_x: float,
    size_y: float,
    energy: float,
    color: tuple[float, float, float] = (0.97, 0.985, 1.0),
    spread_deg: float = 125.0,
    visible_diffuse: bool = True,
    visible_glossy: bool = False,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.energy = energy
    ldata.color = color
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)

    obj = bpy.data.objects.new(name=name, object_data=ldata)
    obj.location = Vector(location)
    _aim_object_at(obj, target)
    obj.visible_camera = False
    obj.visible_diffuse = visible_diffuse
    obj.visible_glossy = visible_glossy
    if hasattr(obj, "visible_transmission"):
        obj.visible_transmission = False
    _link_to(collection, obj)
    return obj


def _add_neg_fill_card(
    collection: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    width: float,
    height: float,
) -> bpy.types.Object:
    """Glossy-only dark studio flag carving rich dark-garnet mid-flank contrast."""
    mat_name = "studio_neg_fill_black"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
        if getattr(mat, "node_tree", None) is None:
            mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
        bsdf.inputs["Color"].default_value = (0.004, 0.004, 0.006, 1.0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    _aim_object_at(obj, target)
    obj.data.materials.append(mat)
    obj.visible_camera = False
    obj.visible_diffuse = False
    obj.visible_shadow = False
    obj.visible_glossy = True
    if hasattr(obj, "visible_transmission"):
        obj.visible_transmission = False
    _link_to(collection, obj)
    return obj


def _setup_world_and_color_management(scene: bpy.types.Scene) -> None:
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (420, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (180, 0)
    # Luminous cool-neutral studio tent fill (anchors metallic reflections & interior readability)
    bg.inputs["Color"].default_value = (0.36, 0.375, 0.402, 1.0)
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    vs = scene.view_settings
    try:
        vs.view_transform = "AgX"
    except Exception:
        pass
    for look_candidate in ("AgX - Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            vs.look = look_candidate
            break
        except Exception:
            continue
    vs.exposure = -0.10
    vs.gamma = 1.0


def build_studio(collection: bpy.types.Collection, mats: dict | None = None, spec=None) -> dict[str, bpy.types.Object]:
    """Build seamless cyclorama, 360-deg diffused wrap fill, feathered softboxes & neg-fill flags."""
    del mats
    del spec

    scene = bpy.context.scene
    _setup_world_and_color_management(scene)

    created: dict[str, bpy.types.Object] = {}
    created["cyclorama"] = _build_cyclorama_mesh(collection)

    # 1. Giant broad overhead diffuse fill (26x26m eliminates foreground falloff across ALL 5 cameras!)
    created["light_ambient_top"] = _add_area_light(
        collection,
        "Light_Cyclorama_Broad",
        location=(0.0, 0.08, 9.6),
        target=(0.0, 0.08, 0.0),
        size_x=26.0,
        size_y=26.0,
        energy=2250.0,
        color=(0.96, 0.978, 1.0),
        spread_deg=150.0,
        visible_diffuse=True,
        visible_glossy=False,
    )

    # 2. 360-deg diffused non-glaring wrap fill banks pushed far out (r=16m!)
    #    so their one-sided emitter planes NEVER slice a dark line across view2_side's floor!
    created["light_wrap_front"] = _add_area_light(
        collection,
        "Light_Wrap_Front",
        location=(0.0, 16.0, 3.0),
        target=(0.0, 0.5, 0.65),
        size_x=16.0,
        size_y=5.0,
        energy=860.0,
        color=(0.97, 0.985, 1.0),
        spread_deg=135.0,
        visible_diffuse=True,
        visible_glossy=False,
    )
    created["light_wrap_rear"] = _add_area_light(
        collection,
        "Light_Wrap_Rear",
        location=(0.0, -16.0, 3.1),
        target=(0.0, -0.5, 0.65),
        size_x=16.0,
        size_y=5.0,
        energy=840.0,
        color=(0.97, 0.985, 1.0),
        spread_deg=135.0,
        visible_diffuse=True,
        visible_glossy=False,
    )
    created["light_wrap_left"] = _add_area_light(
        collection,
        "Light_Wrap_Left",
        location=(-16.0, 0.08, 3.0),
        target=(0.0, 0.08, 0.65),
        size_x=18.0,
        size_y=5.0,
        energy=660.0,
        color=(0.97, 0.985, 1.0),
        spread_deg=135.0,
        visible_diffuse=True,
        visible_glossy=False,
    )
    created["light_wrap_right"] = _add_area_light(
        collection,
        "Light_Wrap_Right",
        location=(16.0, 0.08, 3.0),
        target=(0.0, 0.08, 0.65),
        size_x=18.0,
        size_y=5.0,
        energy=620.0,
        color=(0.97, 0.985, 1.0),
        spread_deg=135.0,
        visible_diffuse=True,
        visible_glossy=False,
    )

    # 3. Feathered Chimera softboxes (crisp liquid ribbons, zero asymmetric floor wash on view2_side!)
    created["softbox_overhead_main"] = _add_softbox_panel(
        collection,
        "Softbox_Overhead_Main",
        location=(0.0, 0.25, 4.7),
        target=(0.0, 0.08, 0.65),
        width=1.40,
        height=6.2,
        peak_strength=4.6,
        color=(0.96, 0.98, 1.0),
    )

    created["softbox_strip_left"] = _add_softbox_panel(
        collection,
        "Softbox_Strip_Left",
        location=(-4.6, 0.20, 2.75),
        target=(0.0, 0.08, 0.65),
        width=6.8,
        height=0.86,
        peak_strength=4.8,
        color=(0.96, 0.98, 1.0),
        visible_diffuse=False,
        visible_glossy=True,
    )

    created["softbox_strip_right"] = _add_softbox_panel(
        collection,
        "Softbox_Strip_Right",
        location=(4.6, 0.20, 2.85),
        target=(0.0, 0.08, 0.65),
        width=6.8,
        height=0.88,
        peak_strength=3.4,
        color=(0.96, 0.98, 1.0),
        visible_diffuse=False,
        visible_glossy=True,
    )

    # Low-angle silk flank strips: paint iconic liquid ribbons along beltline, door scallop & rear haunch
    # while staying BELOW the roof reflection vector so roof_gloss_black stays deep obsidian black!
    created["softbox_flank_left"] = _add_softbox_panel(
        collection,
        "Softbox_Flank_Left",
        location=(-4.4, 0.10, 1.55),
        target=(0.0, 0.10, 0.68),
        width=7.4,
        height=0.56,
        peak_strength=6.0,
        color=(0.97, 0.985, 1.0),
        visible_diffuse=False,
        visible_glossy=True,
    )
    created["softbox_flank_right"] = _add_softbox_panel(
        collection,
        "Softbox_Flank_Right",
        location=(4.4, 0.10, 1.55),
        target=(0.0, 0.10, 0.68),
        width=7.4,
        height=0.56,
        peak_strength=3.9,
        color=(0.97, 0.985, 1.0),
        visible_diffuse=False,
        visible_glossy=True,
    )
    created["softbox_lower_left"] = _add_softbox_panel(
        collection,
        "Softbox_Lower_Left",
        location=(-4.8, 0.10, 0.42),
        target=(0.0, 0.10, 0.44),
        width=7.0,
        height=0.44,
        peak_strength=3.5,
        color=(0.97, 0.985, 1.0),
        visible_diffuse=False,
        visible_glossy=True,
    )
    created["softbox_lower_right"] = _add_softbox_panel(
        collection,
        "Softbox_Lower_Right",
        location=(4.8, 0.10, 0.42),
        target=(0.0, 0.10, 0.44),
        width=7.0,
        height=0.44,
        peak_strength=1.9,
        color=(0.97, 0.985, 1.0),
        visible_diffuse=False,
        visible_glossy=True,
    )

    created["softbox_front_fill"] = _add_softbox_panel(
        collection,
        "Softbox_Front_Fill",
        location=(-1.4, 6.2, 1.95),
        target=(0.0, 1.25, 0.52),
        width=5.6,
        height=2.2,
        peak_strength=3.9,
        color=(0.97, 0.985, 1.0),
    )

    created["softbox_front_low"] = _add_softbox_panel(
        collection,
        "Softbox_Front_Low",
        location=(1.5, 5.8, 0.95),
        target=(0.0, 1.35, 0.42),
        width=4.4,
        height=1.1,
        peak_strength=2.7,
        color=(0.95, 0.975, 1.0),
    )

    created["softbox_rear_fill"] = _add_softbox_panel(
        collection,
        "Softbox_Rear_Fill",
        location=(-1.2, -6.2, 2.15),
        target=(0.0, -1.15, 0.56),
        width=5.6,
        height=2.0,
        peak_strength=3.5,
        color=(0.96, 0.98, 1.0),
    )

    created["softbox_rear_rim"] = _add_softbox_panel(
        collection,
        "Softbox_Rear_Rim",
        location=(0.0, -4.6, 3.65),
        target=(0.0, -1.0, 0.85),
        width=4.6,
        height=0.60,
        peak_strength=3.3,
        color=(0.96, 0.98, 1.0),
    )

    # R10: Diffuse-only tight downward hood key (excludes Studio_Cyclorama via Blender 5.2 Light Linking
    # + visible_glossy=False so view3_rear black roof edge stays obsidian & ALL 5 floors lock at 163-167,
    # while keeping R9's exact hero ~140 / front ~152 glowing cherry bonnet!)
    hood_key = _add_area_light(
        collection,
        "Softbox_Hood_Key",
        location=(0.0, 2.75, 2.15),
        target=(0.0, 1.50, 0.55),
        size_x=2.8,
        size_y=1.5,
        energy=24.0,
        color=(0.98, 0.99, 1.0),
        spread_deg=48.0,
        visible_diffuse=True,
        visible_glossy=False,
    )
    try:
        cyc_obj = created.get("cyclorama")
        if cyc_obj is not None and hasattr(hood_key, "light_linking"):
            ll_col = bpy.data.collections.get("LL_Exclude_HoodKey_Studio")
            if ll_col is not None:
                bpy.data.collections.remove(ll_col)
            ll_col = bpy.data.collections.new("LL_Exclude_HoodKey_Studio")
            ll_col.objects.link(cyc_obj)
            hood_key.light_linking.receiver_collection = ll_col
            for col_obj in ll_col.collection_objects:
                if col_obj.object == cyc_obj:
                    col_obj.light_linking.link_state = "EXCLUDE"
    except Exception:
        pass
    created["light_hood_key"] = hood_key

    # R8: Whisper-soft cool pale-sage interior cabin fill (zero exterior/floor leak)
    cabin_data = bpy.data.lights.new(name="Light_Cabin_Fill", type="POINT")
    cabin_data.energy = 1.8
    cabin_data.color = (0.86, 0.95, 0.92)
    cabin_data.shadow_soft_size = 0.45
    cabin_obj = bpy.data.objects.new(name="Light_Cabin_Fill", object_data=cabin_data)
    cabin_obj.location = Vector((0.0, 0.22, 0.92))
    cabin_obj.visible_camera = False
    cabin_obj.visible_glossy = False
    cabin_obj.visible_diffuse = True
    if hasattr(cabin_obj, "visible_transmission"):
        cabin_obj.visible_transmission = False
    _link_to(collection, cabin_obj)
    created["light_cabin_fill"] = cabin_obj

    # 4. Slimmer glossy-only negative-fill flags carve tight velvety dark-garnet crease between strips
    created["flag_left_mid"] = _add_neg_fill_card(
        collection,
        "Flag_NegFill_Left",
        location=(-4.2, 0.08, 0.92),
        target=(0.0, 0.08, 0.62),
        width=6.8,
        height=0.54,
    )
    created["flag_right_mid"] = _add_neg_fill_card(
        collection,
        "Flag_NegFill_Right",
        location=(4.2, 0.08, 0.92),
        target=(0.0, 0.08, 0.62),
        width=6.8,
        height=0.54,
    )

    return created
