"""Hold Still: sky, sun, camera, render settings. Changed only by the lead.
    import look
    look.start(res=(2560, 1440), spp=256)                       # Cycles on the card, denoiser, passes
    look.sky(az=120, el=35, gain=1.0)                           # real sky with sun; az = compass, el = degrees above the horizon (negative = dusk)
    look.camera(place, target, lens=38, focus=None, fstop=5.6)  # metres, mm; focus=None focuses on the target
    look.render("/root/work/holdstill/<part>/out/x.exr")        # linear EXR with a "Mist" pass
Then make it visible:  /root/work/holdstill/py/bin/python src/finish.py x.exr x.jpg exposure=0 haze=0.0        (see finish.py)
An empty scene: look.empty(). Compass directions as in film.py: 0 = north = +Y, 90 = east = +X."""
import bpy, math, os, json
from mathutils import Vector, Matrix


def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def start(res=(2560, 1440), spp=256, noise=.012, blur=False, shutter=.5, denoise=True, pct=100, mist=(0., 400.), clamp=8.):
    s = bpy.context.scene; r, c = s.render, s.cycles
    r.engine = "CYCLES"; r.resolution_x, r.resolution_y = res; r.resolution_percentage = pct; r.fps = 60
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    c.device = "GPU" if any(d.type == "OPTIX" for d in p.devices) else "CPU"
    c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.adaptive_min_samples = max(16, spp // 4)
    c.use_denoising = denoise; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"
    c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 32; c.volume_bounces = 0
    c.sample_clamp_direct = 0.; c.sample_clamp_indirect = clamp; c.blur_glossy = .5; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True
    c.film_exposure = 1.; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.5
    r.use_motion_blur = blur; r.motion_blur_shutter = shutter; r.motion_blur_position = "CENTER"; r.film_transparent = False; r.use_persistent_data = False
    s.view_settings.view_transform = "Raw"; s.view_settings.look = "None"
    v = s.view_layers[0]; v.use_pass_mist = True
    f = r.image_settings; f.media_type = "MULTI_LAYER_IMAGE"; f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"
    if s.world is None: s.world = bpy.data.worlds.new("HS_sky")
    s.world.mist_settings.start = mist[0]; s.world.mist_settings.depth = mist[1] - mist[0]; s.world.mist_settings.falloff = "LINEAR"
    return s


def sun_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def sky(az=120., el=35., gain=1., sun=1., size=1.2, air=1., dust=1.2, ozone=1., altitude=2100., tint=(1., 1., 1.), up=1.):
    """real sky (many times scattered) with a sun lamp in the matching colour. sun = strength of the sun lamp, size = its width in degrees (soft shadows), up = extra strength of the sky light alone"""
    s = bpy.context.scene; w = s.world or bpy.data.worlds.new("HS_sky"); s.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    t = nt.nodes.new("ShaderNodeTexSky"); t.sky_type = "MULTIPLE_SCATTERING"; t.sun_disc = False; t.sun_elevation = math.radians(el); t.altitude = altitude; t.air_density = air; t.ozone_density = ozone
    for k in ("aerosol_density", "dust_density"):
        if hasattr(t, k): setattr(t, k, dust); break
    t.sun_rotation = math.radians(az)                                      # Blender counts this one clockwise from +Y, like a compass (tested with look_test.py)
    m = nt.nodes.new("ShaderNodeVectorMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = tint; nt.links.new(t.outputs[0], m.inputs[0])
    b = nt.nodes.new("ShaderNodeBackground"); b.name = "HS_sky"; b.inputs[1].default_value = .055 * gain * up; nt.links.new(m.outputs[0], b.inputs[0]); o = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(b.outputs[0], o.inputs[0])
    # colour and strength of the direct sun through the air, simple fit: white-yellow high up, orange to red low down, gone below the horizon
    e = max(el, -.8); mass = 1. / (math.sin(math.radians(max(e, .0))) + .50572 * (max(e, 0.) + 6.07995) ** -1.6364) * math.exp(-altitude / 8000.)
    col = [math.exp(-k * mass) for k in (.075 + .03 * dust, .135 + .045 * dust, .29 + .07 * dust)]; fade = min(max((el + .8) / 1.6, 0.), 1.)
    l = bpy.data.lights.get("HS_sun") or bpy.data.lights.new("HS_sun", "SUN"); q = bpy.data.objects.get("HS_sun")
    if q is None: q = bpy.data.objects.new("HS_sun", l); s.collection.objects.link(q)
    l.energy = 6.2 * gain * sun * fade * max(col); l.color = [x / max(col) for x in col]; l.angle = math.radians(size); q.rotation_euler = sun_dir(az, max(el, .3)).to_track_quat("Z", "Y").to_euler()
    q.hide_render = l.energy <= 0
    return q


def photo_sky(name, az=200., el=None, gain=1., sun=1., size=.9, turn=0., up=1., tint=(1., 1., 1.), dust=1.2):
    """a photographed sky (share/sky, CC0) turned so that its sun stands at compass az, with our own sun lamp in the same place. el: another height for the lamp than in the photograph. turn: turns only the clouds"""
    d = "/root/work/holdstill/share/sky/"; i = json.load(open(d + name + ".json")); el = i["sun_el"] if el is None else el; q = sky(az, el, gain, sun, size, dust=dust); s = bpy.context.scene; nt = s.world.node_tree; nt.nodes.clear()
    t = nt.nodes.new("ShaderNodeTexEnvironment"); t.image = bpy.data.images.load(d + name + ".exr", check_existing=True); t.image.colorspace_settings.name = "Linear Rec.709"; t.interpolation = "Cubic"; c = nt.nodes.new("ShaderNodeTexCoord"); m = nt.nodes.new("ShaderNodeMapping"); nt.links.new(c.outputs["Generated"], m.inputs[0]); nt.links.new(m.outputs[0], t.inputs[0])
    # in Blender's picture of the whole sky the middle looks to +Y turned by 90 degrees: direction u points to compass 270 - ... ; angle = 360 * (u - .5) counted clockwise from -X... found with the sun itself, see below
    want = math.radians(az + turn); have = 2 * math.pi * (i["sun_u"] - .25)                        # u = .25 is compass 0 (+Y) and u grows clockwise
    m.inputs["Rotation"].default_value = (0, 0, want - have)
    v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY"; v.inputs[1].default_value = tint; nt.links.new(t.outputs[0], v.inputs[0]); b = nt.nodes.new("ShaderNodeBackground"); b.name = "HS_sky"; b.inputs[1].default_value = 1.05 * gain * up / i["irr"]; nt.links.new(v.outputs[0], b.inputs[0]); o = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(b.outputs[0], o.inputs[0]); return q


def camera(place, target, lens=35., focus=None, fstop=5.6, roll=0., name="HS_cam"):
    s = bpy.context.scene; o = bpy.data.objects.get(name)
    if o is None: o = bpy.data.objects.new(name, bpy.data.cameras.new(name)); s.collection.objects.link(o)
    c = o.data; c.lens = lens; c.sensor_width = 36.; c.clip_start = .005; c.clip_end = 250000.; v = Vector(target) - Vector(place); o.location = place
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (v.to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_quaternion()
    c.dof.use_dof = fstop is not None
    if fstop is not None: c.dof.focus_distance = focus or v.length; c.dof.aperture_fstop = fstop; c.dof.aperture_blades = 9
    s.camera = o; bpy.context.view_layer.update(); return o


def render(path, info=None):
    s = bpy.context.scene; os.makedirs(os.path.dirname(path), exist_ok=True); s.render.filepath = path; s.render.use_file_extension = False
    c = s.camera; m = c.matrix_world; q = bpy.data.objects.get("HS_sun"); d = q.matrix_world.to_3x3() @ Vector((0, 0, 1)) if q else Vector((0, 0, 1)); v = m.to_3x3().inverted() @ d
    json.dump(dict(lens=c.data.lens, sun_cam=list(v), mist=[s.world.mist_settings.start, s.world.mist_settings.depth], cam=list(m.translation), rot=[list(x) for x in m.to_3x3()], **(info or {})), open(os.path.splitext(path)[0] + ".json", "w"))
    bpy.ops.render.render(write_still=True)
    return path


def mend_pictures():
    """pictures of people whose paths were saved from another folder: look for them where the people are made"""
    import os; n = 0
    for i in bpy.data.images:
        q = i.filepath.replace("\\", "/")
        if i.source == "FILE" and not i.packed_file and "mh/" in q and not os.path.exists(bpy.path.abspath(i.filepath, library=i.library)):
            w = "/root/work/holdstill/folk/" + q[q.index("mh/"):]
            if os.path.exists(w): i.filepath = w; i.reload(); n += 1
            else: print("MISSING picture", q)
    return n


def calm_faces():
    """less red on noses, less grey on shaved cheeks: the two masks of folk_mats.skin work at half strength"""
    for m in bpy.data.materials:
        if m.name.startswith("folk") and "skin" in m.name and m.node_tree and "hs_calm" not in m:
            m["hs_calm"] = 1
            for n in m.node_tree.nodes:
                if n.type != "MATH" or n.operation != "MULTIPLY": continue
                for i in (0, 1):
                    l = n.inputs[i].links
                    if l and l[0].from_node.type == "ATTRIBUTE" and not n.inputs[1 - i].links: k = {"flush": .40, "stub": .45}.get(l[0].from_node.attribute_name); n.inputs[1 - i].default_value *= k if k else 1.


def matt_horses():
    """dark, matt coats as in the photograph of 1913: hair does not shine like lacquer"""
    for m in bpy.data.materials:
        if m.name.startswith(("folk_horse", "folk_mane")) and "eye" not in m.name and m.node_tree and "hs_matt" not in m:
            p = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if p is None: continue
            m["hs_matt"] = 1; nt = m.node_tree; p.inputs["Specular IOR Level"].default_value = .16; p.inputs["Specular Tint"].default_value = (1., .86, .72, 1.); R = p.inputs["Roughness"]
            if R.links: a = R.links[0].from_socket; v = nt.nodes.new("ShaderNodeMapRange"); v.inputs[1].default_value = 0.; v.inputs[2].default_value = 1.; v.inputs[3].default_value = .46; v.inputs[4].default_value = .90; nt.links.new(a, v.inputs[0]); nt.links.new(v.outputs[0], R)
            else: R.default_value = max(R.default_value, .62)
            p.inputs["Sheen Weight"].default_value = .10; p.inputs["Sheen Roughness"].default_value = .45; p.inputs["Sheen Tint"].default_value = (.55, .40, .30, 1.)
