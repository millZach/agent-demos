"""Grass Stains: renders frames of the film to linear EXR (post.py turns them into phone footage).
blender -b --factory-startup -t 12 --python-exit-code 3 -P src/film.py -- --frames 0:1440:1 --size 2560x1440 --spp 64 --out out/x [--quality final] [--parts grass,clocks,valley] [--density 55] [--skip] [--png]"""
import bpy, sys, os, time, argparse, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix
import robot, skeleton as S, terrain, wind, camera as C
from timeline import FPS, T
ap = argparse.ArgumentParser(); A = ap.add_argument
A("--frames", default="0:1440:30"); A("--size", default="1280x720"); A("--spp", type=int, default=48); A("--out", default="out/film"); A("--quality", default="final"); A("--parts", default="grass,clocks,valley"); A("--density", type=float, default=55); A("--skip", action="store_true"); A("--png", action="store_true"); A("--dry", action="store_true"); A("--exposure", type=float, default=0.0); A("--noise", type=float, default=0.02); A("--cache", default=C.CACHE)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:]); W, H = map(int, a.size.split("x")); OVER = 1.05
FR = sorted({f for p in a.frames.split(",") for f in (range(*[int(x) for x in p.split(":")]) if ":" in p else [int(p)])}); os.makedirs(a.out, exist_ok=True); ext = "png" if a.png else "exr"
path = lambda f: os.path.abspath(f"{a.out}/{f:04d}.{ext}")
if a.skip: FR = [f for f in FR if not (os.path.exists(path(f)) and os.path.getsize(path(f)) > 1000)]
if not FR: print("nothing to do"); sys.exit(0)
t0 = time.time(); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
c = sc.cycles; c.device = "GPU"; c.samples = a.spp; c.use_adaptive_sampling = True; c.adaptive_threshold = a.noise; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 5; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 4.0; c.caustics_reflective = c.caustics_refractive = False; c.seed = 0
sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = int(round(W * OVER / 2)) * 2, int(round(H * OVER / 2)) * 2; sc.render.resolution_percentage = 100

# ---- data
m = np.load(a.cache + "motion.npz"); MO, EAR, IRIS, GAZE = m["M"].astype(float), m["ear"].astype(float), m["iris"].astype(float), m["gaze"].astype(float); CAM = dict(np.load(a.cache + "camera.npz")); CP, CR = CAM["pos"].astype(float), CAM["R"].astype(float)
import meadow
meadow.light(sc); meadow.build(sc, (CP, -CR[:, :, 2]), FR, a.quality, tuple(x for x in a.parts.split(",") if x))
near = min(np.linalg.norm(CP[f] - MO[f, S.INDEX["chest"], :, 3]) for f in FR); D = float(np.clip(a.density * (2.4 / max(near, 1.0)) ** 1.1, 8, a.density)); R = robot.Robot(density=D, ears=min(1.3 * D, 60)); thick = 0.000105 * (a.density / D) ** 0.5
for k in [*R.coats.values(), *[q for e in R.ears for q in e[1]]]: k.radius(thick * (0.62 if "ear" in k.obj.name else 1))
from friend import Friend
FRIEND = Friend(); cam = bpy.data.objects.new("phone camera", bpy.data.cameras.new("phone camera")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = C.SENSOR; cam.data.lens = C.FOCAL / OVER; cam.data.clip_start = 0.02; cam.data.clip_end = 20000; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 6.6 / OVER      # a phone lens: f/1.8 on a small sensor

# ---- coat: wind and movement push it, the ground marks it
rng = np.random.default_rng(2)
for k in R.coats.values(): k.ph = rng.uniform(0, 6.28, k.n); k.gain = rng.uniform(0.75, 1.25, k.n)
def lean_at(f):
    t = f / FPS; g0, g1 = max(f - 2, 0), min(f + 1, len(MO) - 1)
    def lean(k, w, X):
        i = S.INDEX[k.part]; q = k.root; pos = lambda j: q @ MO[j, i, :, :3].T + MO[j, i, :, 3]; v = (pos(g1) - pos(g0)) * FPS / max(g1 - g0, 1); u = 0.5 * (wind.wind(w[:, 0], w[:, 1], t - 0.05) + wind.wind(w[:, 0], w[:, 1], t - 0.12)); h = np.clip((w[:, 2] - terrain.height(w[:, 0], w[:, 1])) / 0.5, 0.15, 1.6) ** 0.3
        air = np.column_stack([u * h[:, None], 0 * t + np.zeros(len(u))]) - v; s = np.linalg.norm(air, axis=1); d = air / np.maximum(s, 1e-6)[:, None]; n = k.nor @ X[:, :3].T; face = 0.35 + 0.65 * np.clip(0.5 - 0.5 * (n * d).sum(1) + 0.25, 0, 1)
        flut = 1 + 0.38 * np.sin((w * (31, 37, 43)).sum(1) - 21 * t * (1 + 0.04 * s) + 0.35 * k.ph) + 0.16 * np.sin((w * (83, -71, 97)).sum(1) + 47 * t + k.ph); return ((1.15 * np.tanh(s / 7.5) * face * flut * k.gain)[:, None] * d + np.array([0, 0, -0.10])) @ X[:, :3]
    return lean
con = np.load(a.cache + "contacts.npz") if os.path.exists(a.cache + "contacts.npz") else None
for k in R.coats.values():
    k.when = np.full(k.n, 1e9); k.final = np.zeros((k.n, 4), "f4")
    if con is None: continue
    s = con["part"] == S.INDEX[k.part]; P, tt = con["point"][s], con["t"][s]
    if not len(P): continue
    j = rng.choice(len(P), min(len(P), 260), replace=False); P, tt = P[j], tt[j]; o = np.argsort(tt); P, tt = P[o], tt[o]; al = np.zeros(k.n)
    q = k.root; nz = sum(np.sin(q @ rng.normal(0, 1, 3) * f_ + rng.uniform(0, 6)) for f_ in (60, 110, 190, 320, 520)) / 2.2
    for b, tb in zip(P, tt): r = np.linalg.norm(q - b, axis=1); x = np.clip(1.25 - r / 0.028 + 0.5 * nz, 0, 1) * 0.35; new = (al < 0.05) & (x > 0.05); k.when[new] = tb; al = al + (1 - al) * x
    mud = 1 / (1 + np.exp(-6 * (sum(np.sin(q @ rng.normal(0, 1, 3) * f_ + rng.uniform(0, 6)) for f_ in (40, 75, 130)) / 1.7 - 0.45)))[:, None]; col = (1 - mud) * np.array([0.13, 0.19, 0.035]) + mud * np.array([0.10, 0.062, 0.035]); k.final[:, :3] = col; k.final[:, 3] = np.clip(al * 0.80, 0, 0.86) * (0.7 + 0.3 * rng.random(k.n))
# seeds that stuck to it
SEEDS = None; sp = a.cache + "seeds_on_robot.npz"
if os.path.exists(sp) and hasattr(meadow, "stuck_seeds"): SEEDS = meadow.stuck_seeds(sc, sp)

def set_frame(f):
    t = f / FPS; R.pose(MO[f], EAR[f], IRIS[f], GAZE[f], lean_at(f)); R.dirt(0.0 if t < 19.1 else 0.62 * min((t - 19.1) / 2.6, 1), float(np.interp(t, [4.2, 10, 19, 22], [0, 0.45, 0.75, 1.0]))); R.marks(float(np.interp(t, [19.3, 20.4], [0, 1])), float(np.interp(t, [T["touch"], T["look_fingers"]], [0, 1])), float(np.interp(t, [T["touch"], T["rub"]], [0, 1])))
    for k in R.coats.values():
        on = k.when <= t; n = int(on.sum())
        if n != getattr(k, "shown", 0): k.shown = n; k.tint[:] = k.final * on[:, None]; k.set_tint()
    fr = CAM["friend"][f]; g = float(terrain.height(CP[f, 0], CP[f, 1])); fw = -CR[f, :, 2]; FRIEND.pose(CP[f], CR[f], float(np.arctan2(fw[0], fw[1])), float(CAM["phase"][f]), float(CAM["speed"][f]), CP[f, 2] - g)
    X = np.eye(4); X[:3, :3] = CR[f]; X[:3, 3] = CP[f]; cam.matrix_world = Matrix(X.tolist()); cam.data.dof.focus_distance = float(CAM["focus"][f]); meadow.update(f)
    if SEEDS is not None: SEEDS(f, MO[f])
im = sc.render.image_settings; sc.view_settings.exposure = a.exposure
if a.png: im.file_format = "PNG"
else: im.file_format = "OPEN_EXR"; im.color_depth = "16"; im.exr_codec = "DWAA"; im.color_mode = "RGB"
print(f"ready in {time.time() - t0:.1f} s, {len(FR)} frames, robot nearest {near:.2f} m, {D:.0f} hairs/cm2, {sum(k.n for k in R.coats.values())} hairs", flush=True)
import resource
for f in FR:
    t1 = time.time(); set_frame(f); bpy.context.view_layer.update(); t2 = time.time(); 
    if a.dry: print(f"frame {f} set {t2 - t1:.2f} s, peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB", flush=True); continue
    sc.render.filepath = path(f)[:-4] + ".part." + ext; bpy.ops.render.render(write_still=True); os.replace(sc.render.filepath, path(f)); print(f"frame {f} set {t2 - t1:.1f} s, drawn {time.time() - t2:.1f} s, peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB", flush=True)
