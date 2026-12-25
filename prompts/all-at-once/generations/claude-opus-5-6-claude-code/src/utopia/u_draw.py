# ---------------------------------------------------------------- sky, sun, camera, picture
def sky_and_sun():
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); g = G(w.node_tree); d = g.n("ShaderNodeTexCoord").outputs["Generated"]; c = skycol(g, d, HOME, 40.); lp = g.n("ShaderNodeLightPath"); c2 = g.v("MINIMUM", c, (9., 9., 9.)); c = g.mix(lp.outputs["Is Diffuse Ray"], c, c2); g.L(g.n("ShaderNodeBackground", i={0: c, 1: 1.}).outputs[0], g.n("ShaderNodeOutputWorld").inputs[0]); w.cycles.sampling_method = "NONE"
    s = bpy.data.lights.new("sun", "SUN"); s.energy = 44.; s.angle = math.radians(.7); s.color = (1., .745, .47); o = bpy.data.objects.new("sun", s); o.visible_glossy = False; S.collection.objects.link(o); o.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
def set_cam(p, az, up, f, roll=0.): CAM.location = p; e, h = math.radians(up), math.radians(az); d = Vector((math.sin(h) * math.cos(e), math.cos(h) * math.cos(e), math.sin(e))); CAM.rotation_euler = (d.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), -math.radians(roll))).to_euler(); CAM.data.lens = f
sky_and_sun(); CAM = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(CAM); S.camera = CAM; CAM.data.clip_start = .5; CAM.data.clip_end = 300000.; CAM.data.sensor_width = 36.
r = S.render; y = S.cycles; r.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(q, "use", q.type == "OPTIX") for q in pr.devices]; y.device = "GPU"; y.samples = a.spp; y.use_adaptive_sampling = True; y.adaptive_threshold = .015; y.use_denoising = True; y.denoiser = "OPENIMAGEDENOISE"; y.denoising_use_gpu = "4800" not in a.res; y.max_bounces = 8; y.diffuse_bounces = 2; y.glossy_bounces = 3; y.transmission_bounces = 4; y.transparent_max_bounces = 64; y.volume_bounces = 0; y.caustics_reflective = y.caustics_refractive = False; y.sample_clamp_indirect = 8.; y.use_light_tree = False; y.use_animated_seed = True
r.resolution_x, r.resolution_y = map(int, a.res.split("x")); S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = -.90 + a.exp; r.image_settings.file_format = "JPEG"; r.image_settings.quality = int(__import__("os").environ.get("QUAL", 94)); r.use_persistent_data = __import__("os").environ.get("KEEP", "1") == "1" or "4800" in a.res          # the large round ones: no new building per picture, noise removal on the processor
def bloom(k=.10):
    t = bpy.data.node_groups.new("lens", "CompositorNodeTree"); S.compositing_node_group = t; r.use_compositing = True; t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); L_ = t.nodes.new("CompositorNodeRLayers"); L_.scene = S; q = t.nodes.new("CompositorNodeGlare"); o = t.nodes.new("NodeGroupOutput")
    for n_, v_ in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 3.2), ("Smoothness", .7), ("Strength", k), ("Size", .75), ("Saturation", .9)): q.inputs[n_].default_value = v_
    t.links.new(L_.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], o.inputs[0])
if a.fisheye: CAM.data.type = "PANO"; CAM.data.panorama_type = "FISHEYE_EQUIDISTANT"; CAM.data.fisheye_fov = math.radians(a.fisheye)
bloom(); T_ = [q.split("@") for q in a.t.split(",")]                       # --t 2,10 or 10@x/y/z/turn/up/lens for a camera of its own
if __name__ == "__main__":
    if a.frames:                                                           # a run of pictures, with the blur of the camera's own movement
        os.makedirs(a.out if a.out.startswith("/") else ROOT + a.out, exist_ok=True); r.fps = round(a.fps); r.use_motion_blur = a.blur > 0; r.motion_blur_shutter = a.blur or .5; r.motion_blur_position = "CENTER"; bpy.app.handlers.frame_change_pre.append(lambda sc, *_: update((sc.frame_current + sc.frame_subframe) / a.fps)); lo, _, hi = a.frames.partition("-")
        for i in range(int(lo), int(hi or lo) + 1, int(__import__("os").environ.get("STEP", 1))):
            f = f"{a.out}{i:05d}.jpg"; f = f if f.startswith("/") else ROOT + f
            try: os.close(os.open(f + ".mine", os.O_CREAT | os.O_EXCL))
            except FileExistsError: continue
            t1 = time.time(); y.seed = i * 7 + 1; S.frame_set(i); r.filepath = f; bpy.ops.render.render(write_still=True); say("picture", i, "drawn", round(time.time() - t1, 1))
    elif a.place:                                                            # look round inside one place: a picture of the full circle
        for k in (range(10) if a.place == "all" else [int(q) for q in a.place.split("+")]): update(10.); CAM.data.type = "PANO"; CAM.data.panorama_type = "EQUIRECTANGULAR"; CAM.data.latitude_min, CAM.data.latitude_max = -.7, .7; CAM.location = PLACES[k]["c"]; CAM.rotation_euler = (math.pi / 2, 0, 0); r.filepath = f"{ROOT}pano_{k}.jpg"; t1 = time.time(); bpy.ops.render.render(write_still=True); say("place", k, "drawn", round(time.time() - t1, 1))
    else:
        for tt in T_:
            t = float(tt[0]); t1 = time.time(); update(t); own = tt[1].split("/") if len(tt) > 1 else a.cam.split(",") if a.cam else None
            if own: q = [float(v) for v in own]; set_cam(q[:3], *q[3:6])
            f = a.out if len(T_) == 1 else f"{a.out}{t:05.2f}{'_near' if len(tt) > 1 else ''}.jpg"; r.filepath = f if f.startswith("/") else ROOT + f; y.seed = int(t * 60) * 7 + 1; bpy.ops.render.render(write_still=True); say("t", t, "drawn", round(time.time() - t1, 1))
