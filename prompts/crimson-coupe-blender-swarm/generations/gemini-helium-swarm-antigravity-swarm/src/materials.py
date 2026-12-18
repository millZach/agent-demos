"""Photorealistic PBR material library for the crimson mid-engine coupe (Blender 5.2.1 LTS).

Round 2 Calibration (grounded in Round 1 AgX renders & neon-judge #27 + wheels-brakes #28):
- paint_crimson: deeper saturated blood-ruby/magma crimson (mean RGB ~125-148),
  ZERO grainy Voronoi glitter aliasing, silky liquid-glass clearcoat.
- roof_gloss_black / trim_gloss_black / carbon_satin: deep obsidian stealth black
  that holds rich dark tone with silky sheen instead of blowing out chrome-white.
- glass_windshield / glass_rear_engine: clean cool sage-green / lightly smoked
  transparent architectural glass (12-28% soft Fresnel cap) revealing full cabin!
- glass_lens_clear: ultra-clear invisible polycarbonate lens (3-14% reflection cap).
- taillight_red_led / drl_white: bold saturated ruby-red C-loop & crisp icy-white DRLs.
- wheel_alloy_silver / wheel_barrel_dark / brake_caliper_yellow: crisp forged silver,
  deeper gunmetal center cap/barrel, warm canary-gold clearcoat calipers.
"""

from __future__ import annotations

import math
import bpy


CANONICAL_KEYS: tuple[str, ...] = (
    "paint_crimson",
    "paint_crimson_dark",
    "roof_gloss_black",
    "carbon_satin",
    "grille_matte_black",
    "trim_gloss_black",
    "glass_windshield",
    "glass_rear_engine",
    "glass_lens_clear",
    "drl_white",
    "projector_chrome",
    "taillight_red_led",
    "taillight_housing_dark",
    "wheel_alloy_silver",
    "wheel_barrel_dark",
    "tire_rubber",
    "brake_rotor_steel",
    "brake_hat_dark",
    "brake_caliper_yellow",
    "exhaust_titanium",
    "exhaust_soot",
    "interior_leather_dark",
    "interior_trim_silver",
    "mirror_glass",
    "engine_bay_dark",
    "wiper_rubber",
)


def _new_material(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        bpy.data.materials.remove(existing, do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    if getattr(mat, "node_tree", None) is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    return mat, nt, out


def _set_in(node: bpy.types.Node, name: str, value) -> None:
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def _mix_rgba(
    nt: bpy.types.NodeTree,
    fac,
    col_a,
    col_b,
    blend_type: str = "MIX",
    clamp: bool = True,
    location: tuple[float, float] = (0, 0),
) -> bpy.types.Node:
    """Blender 4+/5.2 safe RGBA ShaderNodeMix helper."""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.clamp_factor = clamp
    mix.clamp_result = clamp
    mix.location = location

    fac_in = mix.inputs[0]
    a_in = mix.inputs[6]
    b_in = mix.inputs[7]

    if isinstance(fac, bpy.types.NodeSocket):
        nt.links.new(fac, fac_in)
    else:
        fac_in.default_value = float(fac)

    if isinstance(col_a, bpy.types.NodeSocket):
        nt.links.new(col_a, a_in)
    else:
        a_in.default_value = col_a

    if isinstance(col_b, bpy.types.NodeSocket):
        nt.links.new(col_b, b_in)
    else:
        b_in.default_value = col_b

    return mix


def _mix_result(mix_node: bpy.types.Node) -> bpy.types.NodeSocket:
    return mix_node.outputs[2]


def _make_principled(
    name: str,
    base_color=(0.5, 0.5, 0.5, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.4,
    ior: float = 1.5,
    specular_ior: float = 0.5,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.03,
    coat_ior: float = 1.5,
    emission_color=None,
    emission_strength: float = 0.0,
    sheen_weight: float = 0.0,
    sheen_roughness: float = 0.5,
    anisotropic: float = 0.0,
    transmission_weight: float = 0.0,
) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node, bpy.types.Node]:
    mat, nt, out = _new_material(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    _set_in(bsdf, "Base Color", base_color)
    _set_in(bsdf, "Metallic", metallic)
    _set_in(bsdf, "Roughness", roughness)
    _set_in(bsdf, "IOR", ior)
    _set_in(bsdf, "Specular IOR Level", specular_ior)
    _set_in(bsdf, "Coat Weight", coat_weight)
    _set_in(bsdf, "Coat Roughness", coat_roughness)
    _set_in(bsdf, "Coat IOR", coat_ior)
    _set_in(bsdf, "Sheen Weight", sheen_weight)
    _set_in(bsdf, "Sheen Roughness", sheen_roughness)
    _set_in(bsdf, "Anisotropic", anisotropic)
    _set_in(bsdf, "Transmission Weight", transmission_weight)
    if emission_color is not None:
        _set_in(bsdf, "Emission Color", emission_color)
    _set_in(bsdf, "Emission Strength", emission_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf


def _build_crimson_metallic(
    name: str,
    col_face: tuple[float, float, float, float],
    col_mid: tuple[float, float, float, float],
    col_edge: tuple[float, float, float, float],
    col_deep: tuple[float, float, float, float],
    metallic: float = 0.68,
    rough_min: float = 0.14,
    rough_max: float = 0.175,
    coat_weight: float = 1.0,
    coat_roughness: float = 0.022,
    specular_ior: float = 0.50,
    ao_strength: float = 0.52,
) -> bpy.types.Material:
    """Silky liquid-glass metallic crimson clearcoat with deep garnet flop (zero glitter noise)."""
    mat, nt, _out, bsdf = _make_principled(
        name,
        base_color=col_mid,
        metallic=metallic,
        roughness=0.5 * (rough_min + rough_max),
        ior=1.50,
        specular_ior=specular_ior,
        coat_weight=coat_weight,
        coat_roughness=coat_roughness,
        coat_ior=1.52,
    )
    _set_in(bsdf, "Coat Tint", (1.0, 0.96, 0.96, 1.0))

    # Rich view-angle ruby -> blood-crimson -> deep burgundy/garnet flop
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-760, 200)
    lw.inputs["Blend"].default_value = 0.36

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-480, 220)
    cr = ramp.color_ramp
    cr.interpolation = "B_SPLINE"
    e0 = cr.elements[0]
    e0.position = 0.03
    e0.color = col_face
    e1 = cr.elements[1]
    e1.position = 0.90
    e1.color = col_deep
    em = cr.elements.new(0.40)
    em.color = col_mid
    ee = cr.elements.new(0.68)
    ee.color = col_edge
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    # Ambient occlusion deepens creases, intake walls, and wheel arch lips
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (-480, -20)
    ao.inputs["Distance"].default_value = 0.24
    ao_map = nt.nodes.new("ShaderNodeMapRange")
    ao_map.location = (-260, -20)
    ao_map.clamp = True
    ao_map.inputs["From Min"].default_value = 0.12
    ao_map.inputs["From Max"].default_value = 1.0
    ao_map.inputs["To Min"].default_value = 1.0 - ao_strength
    ao_map.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_map.inputs["Value"])

    final_col = _mix_rgba(
        nt,
        ao_map.outputs["Result"],
        col_deep,
        ramp.outputs["Color"],
        blend_type="MIX",
        location=(30, 140),
    )
    nt.links.new(_mix_result(final_col), bsdf.inputs["Base Color"])

    # Ultra-smooth continuous metallic base roughness (NO noisy high-freq Voronoi glitter!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, -200)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, -200)
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.4
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (-160, -180)
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.30
    r_map.inputs["From Max"].default_value = 0.70
    r_map.inputs["To Min"].default_value = rough_min
    r_map.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    return mat


def _build_carbon_satin(name: str) -> bpy.types.Material:
    """Dark stealth satin 2x2 diagonal twill weave carbon fiber."""
    mat, nt, _out, bsdf = _make_principled(
        name,
        base_color=(0.012, 0.013, 0.015, 1.0),
        metallic=0.10,
        roughness=0.34,
        specular_ior=0.32,
        coat_weight=0.35,
        coat_roughness=0.20,
        coat_ior=1.46,
    )
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-920, 0)

    m1 = nt.nodes.new("ShaderNodeMapping")
    m1.location = (-700, 140)
    m1.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    nt.links.new(tc.outputs["Object"], m1.inputs["Vector"])

    m2 = nt.nodes.new("ShaderNodeMapping")
    m2.location = (-700, -140)
    m2.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-45.0))
    nt.links.new(tc.outputs["Object"], m2.inputs["Vector"])

    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.location = (-460, 140)
    w1.wave_type = "BANDS"
    w1.bands_direction = "X"
    w1.inputs["Scale"].default_value = 170.0
    w1.inputs["Distortion"].default_value = 0.0
    nt.links.new(m1.outputs["Vector"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.location = (-460, -140)
    w2.wave_type = "BANDS"
    w2.bands_direction = "X"
    w2.inputs["Scale"].default_value = 170.0
    w2.inputs["Distortion"].default_value = 0.0
    nt.links.new(m2.outputs["Vector"], w2.inputs["Vector"])

    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.location = (-460, 0)
    chk.inputs["Scale"].default_value = 340.0
    nt.links.new(tc.outputs["Object"], chk.inputs["Vector"])

    weave_mix = _mix_rgba(
        nt,
        chk.outputs["Fac"],
        w1.outputs["Color"],
        w2.outputs["Color"],
        blend_type="MIX",
        location=(-200, 40),
    )

    col_mix = _mix_rgba(
        nt,
        _mix_result(weave_mix),
        (0.018, 0.020, 0.023, 1.0),
        (0.040, 0.043, 0.048, 1.0),
        blend_type="MIX",
        location=(40, 140),
    )
    nt.links.new(_mix_result(col_mix), bsdf.inputs["Base Color"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (40, -60)
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.0
    r_map.inputs["From Max"].default_value = 1.0
    r_map.inputs["To Min"].default_value = 0.28
    r_map.inputs["To Max"].default_value = 0.44
    nt.links.new(_mix_result(weave_mix), r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (80, -240)
    bump.inputs["Strength"].default_value = 0.032
    bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(_mix_result(weave_mix), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _build_arch_glass(
    name: str,
    tint_color: tuple[float, float, float, float],
    shadow_tint: tuple[float, float, float, float],
    gloss_color: tuple[float, float, float, float] = (0.78, 0.82, 0.84, 1.0),
    refl_min: float = 0.06,
    refl_max: float = 0.24,
    gloss_rough: float = 0.026,
    fresnel_blend: float = 0.22,
) -> bpy.types.Material:
    """Clean transparent automotive glass with capped Fresnel reflection so cabin stays crystal clear."""
    mat, nt, out = _new_material(name)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (-80, 160)
    transp.inputs["Color"].default_value = tint_color

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (-80, -20)
    glossy.inputs["Color"].default_value = gloss_color
    glossy.inputs["Roughness"].default_value = gloss_rough

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-520, 220)
    lw.inputs["Blend"].default_value = fresnel_blend

    f_map = nt.nodes.new("ShaderNodeMapRange")
    f_map.location = (-280, 220)
    f_map.clamp = True
    f_map.inputs["From Min"].default_value = 0.0
    f_map.inputs["From Max"].default_value = 1.0
    f_map.inputs["To Min"].default_value = refl_min
    f_map.inputs["To Max"].default_value = refl_max
    # Use Facing (smoother & predictable on steep coupe windshields/side glass)
    nt.links.new(lw.outputs["Facing"], f_map.inputs["Value"])

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    mix_glass.location = (180, 120)
    nt.links.new(f_map.outputs["Result"], mix_glass.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_glass.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_glass.inputs[2])

    # Shadow rays pass cleanly into cabin/headlights so interior reads naturally lit
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-80, -220)

    sh_transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    sh_transp.location = (180, -140)
    sh_transp.inputs["Color"].default_value = shadow_tint

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (420, 40)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(sh_transp.outputs["BSDF"], mix_sh.inputs[2])

    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_brake_rotor_steel(name: str) -> bpy.types.Material:
    """Concentric radial brushed carbon-steel brake disc sheen."""
    mat, nt, _out, bsdf = _make_principled(
        name,
        base_color=(0.44, 0.45, 0.47, 1.0),
        metallic=0.96,
        roughness=0.25,
        anisotropic=0.35,
    )
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-660, 0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-480, 0)
    comb.inputs["X"].default_value = 0.0
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Z"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-180, 0)
    wave.wave_type = "RINGS"
    wave.rings_direction = "X"
    wave.inputs["Scale"].default_value = 180.0
    wave.inputs["Distortion"].default_value = 0.5
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(comb.outputs["Vector"], wave.inputs["Vector"])

    col_mix = _mix_rgba(
        nt,
        wave.outputs["Fac"],
        (0.34, 0.35, 0.37, 1.0),
        (0.54, 0.55, 0.57, 1.0),
        blend_type="MIX",
        location=(80, 120),
    )
    nt.links.new(_mix_result(col_mix), bsdf.inputs["Base Color"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (80, -80)
    r_map.clamp = True
    r_map.inputs["To Min"].default_value = 0.20
    r_map.inputs["To Max"].default_value = 0.33
    nt.links.new(wave.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (110, -240)
    bump.inputs["Strength"].default_value = 0.038
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _build_fine_grain_principled(
    name: str,
    base_color: tuple[float, float, float, float],
    metallic: float,
    rough_min: float,
    rough_max: float,
    noise_scale: float,
    bump_strength: float,
    specular_ior: float = 0.35,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.05,
    sheen_weight: float = 0.0,
    sheen_roughness: float = 0.5,
) -> bpy.types.Material:
    mat, nt, _out, bsdf = _make_principled(
        name,
        base_color=base_color,
        metallic=metallic,
        roughness=0.5 * (rough_min + rough_max),
        specular_ior=specular_ior,
        coat_weight=coat_weight,
        coat_roughness=coat_roughness,
        sheen_weight=sheen_weight,
        sheen_roughness=sheen_roughness,
    )
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-660, -80)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, -80)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (-160, 0)
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.25
    r_map.inputs["From Max"].default_value = 0.75
    r_map.inputs["To Min"].default_value = rough_min
    r_map.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -180)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_taillight_red_led(name: str) -> bpy.types.Material:
    """Saturated fiery crimson-red LED C-loop (strength 2.8 eliminates peach/white core)."""
    mat, nt, _out, bsdf = _make_principled(
        name,
        base_color=(0.26, 0.002, 0.001, 1.0),
        metallic=0.0,
        roughness=0.14,
        specular_ior=0.18,
        coat_weight=0.15,
        coat_roughness=0.08,
        emission_color=(1.0, 0.002, 0.001, 1.0),
        emission_strength=2.8,
    )
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, -140)
    lw.inputs["Blend"].default_value = 0.42

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-120, -140)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.05
    cr.elements[0].color = (1.0, 0.0025, 0.001, 1.0)
    cr.elements[1].position = 0.85
    cr.elements[1].color = (0.55, 0.0005, 0.0002, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    """Build and return all 26 canonical PBR materials."""
    mats: dict[str, bpy.types.Material] = {}

    # 1. Final R7 calibration: halfway between R5 & R6 facing luminance + rich garnet flop!
    mats["paint_crimson"] = _build_crimson_metallic(
        "paint_crimson",
        col_face=(0.545, 0.0255, 0.0285, 1.0),
        col_mid=(0.305, 0.0130, 0.0150, 1.0),
        col_edge=(0.118, 0.0046, 0.0056, 1.0),
        col_deep=(0.030, 0.0014, 0.0018, 1.0),
        metallic=0.66,
        rough_min=0.120,
        rough_max=0.148,
        coat_weight=1.0,
        coat_roughness=0.015,
        specular_ior=0.58,
        ao_strength=0.40,
    )

    # 2. Recessed dark crimson (rear blank plate panel, jambs, intake returns)
    mats["paint_crimson_dark"] = _build_crimson_metallic(
        "paint_crimson_dark",
        col_face=(0.145, 0.0040, 0.0050, 1.0),
        col_mid=(0.078, 0.0020, 0.0028, 1.0),
        col_edge=(0.032, 0.0009, 0.0013, 1.0),
        col_deep=(0.012, 0.0004, 0.0006, 1.0),
        metallic=0.58,
        rough_min=0.19,
        rough_max=0.24,
        coat_weight=0.72,
        coat_roughness=0.05,
        specular_ior=0.40,
        ao_strength=0.52,
    )

    # 3. Deep obsidian gloss black roof & pillar canopy (silky sheen, never chrome-white)
    mats["roof_gloss_black"] = _make_principled(
        "roof_gloss_black",
        base_color=(0.004, 0.0045, 0.0055, 1.0),
        metallic=0.04,
        roughness=0.088,
        specular_ior=0.40,
        coat_weight=0.72,
        coat_roughness=0.048,
        coat_ior=1.48,
    )[0]

    # 4. Dark stealth satin 2x2 carbon twill
    mats["carbon_satin"] = _build_carbon_satin("carbon_satin")

    # 5. Matte dark-charcoal mesh grilles, radar pods, rear corner vents (readable 3D slats!)
    mats["grille_matte_black"] = _build_fine_grain_principled(
        "grille_matte_black",
        base_color=(0.021, 0.023, 0.027, 1.0),
        metallic=0.10,
        rough_min=0.54,
        rough_max=0.68,
        noise_scale=500.0,
        bump_strength=0.022,
        specular_ior=0.28,
    )

    # 6. Deep gloss black aero trim, side blades, diffuser surround, spoiler bar
    mats["trim_gloss_black"] = _make_principled(
        "trim_gloss_black",
        base_color=(0.004, 0.0045, 0.0055, 1.0),
        metallic=0.04,
        roughness=0.10,
        specular_ior=0.40,
        coat_weight=0.68,
        coat_roughness=0.05,
        coat_ior=1.48,
    )[0]

    # 7. Windshield & side windows (R8: +4% airy bright pale-sage daylight clarity)
    mats["glass_windshield"] = _build_arch_glass(
        "glass_windshield",
        tint_color=(0.975, 0.995, 0.985, 1.0),
        shadow_tint=(0.998, 1.0, 0.998, 1.0),
        gloss_color=(0.82, 0.85, 0.86, 1.0),
        refl_min=0.022,
        refl_max=0.120,
        gloss_rough=0.024,
        fresnel_blend=0.20,
    )

    # 8. Rear engine hatch glass (lightly smoked airy cool green-grey tint)
    mats["glass_rear_engine"] = _build_arch_glass(
        "glass_rear_engine",
        tint_color=(0.84, 0.89, 0.87, 1.0),
        shadow_tint=(0.95, 0.97, 0.96, 1.0),
        gloss_color=(0.78, 0.82, 0.83, 1.0),
        refl_min=0.045,
        refl_max=0.185,
        gloss_rough=0.026,
        fresnel_blend=0.22,
    )

    # 9. Ultra-clear headlight/taillight outer lens cover
    mats["glass_lens_clear"] = _build_arch_glass(
        "glass_lens_clear",
        tint_color=(0.98, 0.99, 1.0, 1.0),
        shadow_tint=(1.0, 1.0, 1.0, 1.0),
        gloss_color=(0.82, 0.85, 0.88, 1.0),
        refl_min=0.03,
        refl_max=0.14,
        gloss_rough=0.015,
        fresnel_blend=0.20,
    )

    # 10. Crisp cool-white LED DRL blades
    mats["drl_white"] = _make_principled(
        "drl_white",
        base_color=(0.96, 0.98, 1.0, 1.0),
        metallic=0.0,
        roughness=0.10,
        emission_color=(0.94, 0.97, 1.0, 1.0),
        emission_strength=10.5,
    )[0]

    # 11. Bright satin-metallic titanium/chrome headlight internal optics
    mats["projector_chrome"] = _make_principled(
        "projector_chrome",
        base_color=(0.92, 0.93, 0.95, 1.0),
        metallic=0.98,
        roughness=0.11,
    )[0]

    # 12. Bold deep ruby-red glowing C-loop LED taillights
    mats["taillight_red_led"] = _build_taillight_red_led("taillight_red_led")

    # 13. Dark smoked jet-black taillight inner housing
    mats["taillight_housing_dark"] = _make_principled(
        "taillight_housing_dark",
        base_color=(0.004, 0.004, 0.005, 1.0),
        metallic=0.10,
        roughness=0.22,
        specular_ior=0.28,
        coat_weight=0.35,
        coat_roughness=0.10,
    )[0]

    # 14. Bright gleaming machined forged silver wheel alloy
    mats["wheel_alloy_silver"] = _build_fine_grain_principled(
        "wheel_alloy_silver",
        base_color=(0.84, 0.85, 0.87, 1.0),
        metallic=0.92,
        rough_min=0.13,
        rough_max=0.165,
        noise_scale=280.0,
        bump_strength=0.005,
        coat_weight=0.58,
        coat_roughness=0.045,
    )

    # 15. Deeper neutral satin gunmetal barrel & center cap contrast (per #28)
    mats["wheel_barrel_dark"] = _make_principled(
        "wheel_barrel_dark",
        base_color=(0.065, 0.068, 0.075, 1.0),
        metallic=0.84,
        roughness=0.34,
    )[0]

    # 16. Deep satin charcoal vulcanized tire rubber
    mats["tire_rubber"] = _build_fine_grain_principled(
        "tire_rubber",
        base_color=(0.018, 0.019, 0.022, 1.0),
        metallic=0.0,
        rough_min=0.56,
        rough_max=0.72,
        noise_scale=460.0,
        bump_strength=0.028,
        specular_ior=0.28,
    )

    # 17. Radial brushed carbon-steel brake rotor
    mats["brake_rotor_steel"] = _build_brake_rotor_steel("brake_rotor_steel")

    # 18. Dark anodized brake rotor hat
    mats["brake_hat_dark"] = _make_principled(
        "brake_hat_dark",
        base_color=(0.032, 0.035, 0.040, 1.0),
        metallic=0.82,
        roughness=0.35,
    )[0]

    # 19. Rich vivid canary-gold clearcoat brake calipers
    mats["brake_caliper_yellow"] = _make_principled(
        "brake_caliper_yellow",
        base_color=(0.95, 0.60, 0.008, 1.0),
        metallic=0.08,
        roughness=0.19,
        specular_ior=0.54,
        coat_weight=0.90,
        coat_roughness=0.035,
        coat_ior=1.50,
    )[0]

    # 20. Brushed warm titanium/silver rolled exhaust tips
    mats["exhaust_titanium"] = _build_fine_grain_principled(
        "exhaust_titanium",
        base_color=(0.60, 0.56, 0.52, 1.0),
        metallic=0.97,
        rough_min=0.18,
        rough_max=0.25,
        noise_scale=320.0,
        bump_strength=0.010,
    )

    # 21. Matte heat-sooted exhaust interior
    mats["exhaust_soot"] = _make_principled(
        "exhaust_soot",
        base_color=(0.005, 0.005, 0.006, 1.0),
        metallic=0.08,
        roughness=0.88,
        specular_ior=0.16,
    )[0]

    # 22. Charcoal-slate interior leather / Alcantara (crisp readable cabin shading through glass)
    mats["interior_leather_dark"] = _build_fine_grain_principled(
        "interior_leather_dark",
        base_color=(0.066, 0.070, 0.078, 1.0),
        metallic=0.0,
        rough_min=0.48,
        rough_max=0.62,
        noise_scale=380.0,
        bump_strength=0.025,
        specular_ior=0.34,
        sheen_weight=0.32,
        sheen_roughness=0.50,
    )

    # 23. Interior brushed satin aluminum accents & steering 12-o'clock marker
    mats["interior_trim_silver"] = _make_principled(
        "interior_trim_silver",
        base_color=(0.62, 0.64, 0.67, 1.0),
        metallic=0.90,
        roughness=0.25,
    )[0]

    # 24. Automotive mirror silver glass
    mats["mirror_glass"] = _make_principled(
        "mirror_glass",
        base_color=(0.88, 0.90, 0.92, 1.0),
        metallic=1.0,
        roughness=0.015,
    )[0]

    # 25. Cast charcoal mid-engine bay plenum / trough
    mats["engine_bay_dark"] = _build_fine_grain_principled(
        "engine_bay_dark",
        base_color=(0.024, 0.026, 0.030, 1.0),
        metallic=0.64,
        rough_min=0.38,
        rough_max=0.50,
        noise_scale=240.0,
        bump_strength=0.030,
    )

    # 26. Matte EPDM wiper blades
    mats["wiper_rubber"] = _make_principled(
        "wiper_rubber",
        base_color=(0.009, 0.010, 0.012, 1.0),
        metallic=0.0,
        roughness=0.56,
        specular_ior=0.28,
    )[0]

    missing = [k for k in CANONICAL_KEYS if k not in mats]
    if missing:
        raise RuntimeError(f"Missing canonical materials: {missing}")
    return mats
