"""the worlds as pictures for far globes: cards/<world>.exr, 1024 x 1024, linear light, drawn from the front without the glass.
blender -b --factory-startup -P worldcards.py -- --world ice,ginger   (a card)      or  --stand 1  (painted stand-ins for worlds that have no card yet, no card needed)"""
import sys, time; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
W = "/root/work/christmas/"; HERE = W + "film/cards/"; os.makedirs(HERE, exist_ok=True); a = args(world="", stand="0", w="1024", samples="96")
def painted(k):
    n = 1024; y, x = np.mgrid[1:-1:n * 1j, -1:1:n * 1j]; r = np.hypot(x, y); rg = np.random.default_rng(k); c = np.array(COL[WORLDS[k]])
    hz = -.25 + .10 * np.sin(x * 4 + k) + .05 * np.sin(x * 11 + 2 * k); g = np.exp(-((x - .1) ** 2 + (y + .02) ** 2) / .10)[..., None]; sky = .012 + .05 * np.exp(-np.maximum(y - hz, 0) / .5)[..., None] * c; land = np.array([.10, .11, .13]) + .55 * g * c
    im = np.where((y > hz)[..., None], sky, land) + 3.0 * np.exp(-((x - .1) ** 2 + (y + .02) ** 2) / .004)[..., None] * (c * .7 + .3) + .30 * g * c; st = rg.random((n, n)) > .9992; im += (st & (y > hz + .1))[..., None] * .5
    im = im * (r < .99)[..., None]; q = np.ones((n, n, 4), np.float32); q[..., :3] = im; return q[::-1]
def save(q, p):
    n = q.shape[0]; i = bpy.data.images.new("c", n, n, alpha=True, float_buffer=True); i.pixels.foreach_set(q.ravel()); s = bpy.context.scene; f = s.render.image_settings; f.file_format = "OPEN_EXR"; f.color_depth = "16"; f.exr_codec = "DWAA"; i.save_render(p + ".tmp.exr", scene=s); os.replace(p + ".tmp.exr", p)
if a["stand"] == "1":
    s = clean(); s.view_settings.view_transform = "Raw"
    for k in range(NW):
        p = HERE + WORLDS[k] + ".exr"
        if not os.path.exists(p): save(painted(k), p); print("painted", p)
    sys.exit(0)
for nm in a["world"].split(","):
    s = clean(); k = WORLDS.index(nm); moonlight(s); s.collection.children.link(bring(W + f"w_{nm}/world.blend", "WORLD")); f = round((T_ON[k] + 1.4) * FPS) - SHIFT.get(nm, 0); d = bpy.data.cameras.new("front"); d.sensor_width = 36; d.lens = 18 / math.tan(math.asin(.80 / D)); d.clip_start = .1; o = bpy.data.objects.new("front", d); s.collection.objects.link(o); s.camera = o; o.location = (0, -D, 0); o.rotation_euler = (math.pi / 2, 0, 0)
    cycles(s, int(a["samples"]), False); s.render.resolution_x = s.render.resolution_y = int(a["w"]); s.render.film_transparent = True; i = s.render.image_settings; i.file_format = "OPEN_EXR"; i.color_mode = "RGBA"; i.color_depth = "16"; i.exr_codec = "DWAA"; s.render.use_file_extension = False
    s.frame_set(f); t = time.time(); s.render.filepath = HERE + nm + ".tmp.exr"; bpy.ops.render.render(write_still=True); i.file_format = "PNG"; i.color_depth = "8"; bpy.data.images["Render Result"].save_render(HERE + nm + ".png", scene=s); os.replace(HERE + nm + ".tmp.exr", HERE + nm + ".exr"); print("CARD", nm, round(time.time() - t, 1), "s", flush=True)
