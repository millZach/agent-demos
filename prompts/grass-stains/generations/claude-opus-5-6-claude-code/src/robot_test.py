"""Pictures of the robot in plain daylight. blender -b -P src/robot_test.py -- out_dir views [width height samples density]"""
import bpy, sys, os, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import robot, skeleton as S
a = sys.argv[sys.argv.index("--") + 1:]; out, views = a[0], a[1].split(","); W, H, SPP = [int(x) for x in (a[2:5] or (1280, 720, 48))]; DEN = float(a[5]) if len(a) > 5 else 30
t0 = time.time(); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
c = sc.cycles; c.device = "GPU"; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; c.max_bounces = 8; c.transparent_max_bounces = 16; sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.image_settings.file_format = "PNG"
try:
    import meadow; meadow.light(sc); LIT = True
except Exception as e:
    print("own light:", repr(e)); LIT = False
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; n = w.node_tree.nodes; sky = n.new("ShaderNodeTexSky"); sky.sun_elevation = np.radians(24); sky.sun_rotation = np.radians(-38); sky.sun_intensity = 0.6
    w.node_tree.links.new(sky.outputs[0], n["Background"].inputs[0]); n["Background"].inputs[1].default_value = 0.10
R = robot.Robot(density=DEN, ears=DEN * 1.3); print("robot built", round(time.time() - t0, 1), "s", sum(k.n for k in R.coats.values()), "hairs")
me = bpy.data.meshes.new("g"); me.from_pydata([(-9000, -9000, 0), (9000, -9000, 0), (9000, 9000, 0), (-9000, 9000, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("g", me); sc.collection.objects.link(g); m = bpy.data.materials.new("g"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.20, 0.19, 0.15, 1); b.inputs["Roughness"].default_value = 0.95; me.materials.append(m)

def pose_stand():
    rx = lambda a: np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); rz = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); ry = lambda a: np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    L = {"chest": rz(0.05), "head": rz(-0.16) @ rx(-0.05) @ ry(0.06), "neck": rx(0.05)}
    for s, k in S.SIDES:
        L["upperarm_" + s] = ry(-k * 0.13) @ rx(0.06); L["forearm_" + s] = rx(0.24 if s == "R" else 0.17); L["thigh_" + s] = rx(0.10) @ ry(-k * 0.03); L["shin_" + s] = rx(-0.17); L["foot_" + s] = rx(0.07) @ ry(k * 0.03)
        for f in S.FINGERS[1:]:
            for i in (1, 2, 3): L[f"{f}{i}_{s}"] = ry(k * (0.16 + 0.05 * S.FINGERS.index(f)))
        L["thumb2_" + s] = ry(k * 0.12)
    M = S.fk(np.zeros(3), L); z = min((M[S.INDEX["foot_" + s], :, :3] @ np.array([0, q, -0.075]) + M[S.INDEX["foot_" + s], :, 3])[2] for s in "RL" for q in (-0.05, 0.1)); M[:, 2, 3] -= z; return M
def pose_hand():
    M = pose_stand(); return M
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.02; cam.data.clip_end = 30000
def look(p, q, f): cam.location = p; cam.rotation_euler = (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = f; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 9.0; cam.data.dof.focus_distance = (Vector(q) - Vector(p)).length
M = pose_stand(); R.pose(M, np.array([[-0.35, 0.05, 0.10], [0.25, -0.02, 0.05]]), np.array([0.55, 0.55]), np.zeros(2)); hd = M[S.INDEX["head"], :, 3] + (0, 0, 0.08); hr = M[S.INDEX["middle1_R"], :, 3]; ch = M[S.INDEX["chest"], :, 3] + (0, 0, 0.1); kn = M[S.INDEX["shin_R"], :, 3]; ft = M[S.INDEX["foot_R"], :, 3]
V = dict(pfront=((0.55, 3.55, 1.05), (0, 0, 0.84), 62), pside=((3.6, 0.35, 1.05), (0, 0, 0.84), 62), pback=((-1.0, -3.45, 1.15), (0, 0, 0.84), 62), phead=((0.30, 0.66, float(hd[2]) + 0.05), tuple(hd + (0.0, 0, 0.060)), 52), phand=((0.50, 0.36, float(hr[2]) + 0.03), tuple(hr + (0, 0, 0.004)), 62), pchest=((0.42, 0.95, float(ch[2]) + 0.10), tuple(ch + (0, 0, .02)), 55), front=((0.0, 3.6, 0.95), (0, 0, 0.82), 58), three=((2.2, 2.7, 1.1), (0, 0, 0.82), 58), side=((3.6, 0.0, 0.95), (0, 0, 0.82), 58), back=((-0.9, -3.4, 1.15), (0, 0, 0.82), 58),
    head=((0.26, 0.62, float(hd[2]) + 0.06), tuple(hd + (0, 0, 0.045)), 50), hand=((0.62, 0.42, float(hr[2]) + 0.02), tuple(hr + (0, 0, 0.0)), 70), palm=((-0.12, 0.40, float(hr[2]) + 0.02), tuple(hr), 60), chest=((0.25, 0.75, float(ch[2]) + 0.05), tuple(ch), 55), knee=((0.55, 0.45, float(kn[2]) + 0.05), tuple(kn), 55), foot=((0.45, 0.62, 0.32), tuple(ft + (0, 0.05, -0.02)), 60), waist=((0.55, -0.75, 1.02), tuple(ch - (0, 0, 0.13)), 50), eye=((0.12, 0.42, float(hd[2]) + 0.02), tuple(hd + (0.04, 0.06, 0.005)), 75))
V["smear"] = ((0.30, 0.42, float(kn[2]) + 0.10), tuple(kn + (0, 0.02, -0.03)), 62)
if "smear" in views: R.marks(1.0, 0.0, 1.0); R.dirt(0.6, 1.0)
os.makedirs(out, exist_ok=True)
for v in views:
    t = time.time(); look(*V[v]); sc.render.filepath = os.path.abspath(f"{out}/{v}.png"); bpy.ops.render.render(write_still=True); print(v, round(time.time() - t, 1), "s", flush=True)
import resource; print("peak GB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)
