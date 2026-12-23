"""Render frames of the full-detail build with Cycles. Always go through tools/still.sh, which waits for the shared render lock.
blender -b --factory-startup --python full/still.py -- --frames 30,120 --out out/w1 [--size 720x900] [--samples 64] [--rough 2,3] [--only 1]"""
import bpy, sys, os, time, argparse, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import *
ap = argparse.ArgumentParser(); ap.add_argument('--frames', required=True); ap.add_argument('--out', required=True); ap.add_argument('--size', default='720x900')
ap.add_argument('--samples', type=int, default=64); ap.add_argument('--rough', default='', help='worlds (1-8) to show as rough stand-ins')
ap.add_argument('--only', default='', help='build only these worlds (1-8)'); ap.add_argument('--save', default='', help='save the .blend here'); ap.add_argument('--blur', type=float, default=0.0, help='camera motion blur, shutter in frames (0.5 = film)'); ap.add_argument('--half', type=int, default=0, help='1: render the moment half a frame after each one listed (the in-between frames of the 60 fps film)'); ap.add_argument('--dry', action='store_true', help='build and set up every frame, no render')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
FRAMES = [i for a in A.frames.split(',') for i in (range(int(a.split('-')[0]), int(a.split('-')[1]) + 1) if '-' in a else [int(a)])]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---- the zoom: one steady speed, the next world open from the first frame. TURN=spin, DROP=plunge or swell and ZMELT=0 (glass on the globes) are for comparing
import base
base.ASPECT = (lambda q: int(q[0]) / int(q[1]))(A.size.split('x'))
def steady(old, turn='sway', drop='plunge'):
    """One zoom speed for the whole film (x2.09 a second), also through the lantern (drop='steady', Zach's choice on 2026-12-22). drop='plunge' holds at the lantern just before 0:30 and falls through on the beat; by 0:32 it is back on the steady line.
    turn='sway' rocks 12 degrees each way every 15 s, 'spin' turns 6 degrees a second. The path through space stays the one the worlds were built round, only rounded off where it used to circle on the spot."""
    N = len(old); st = lambda p, q, v: (lambda s: s * s * (3 - 2 * s))(np.clip((v - p) / (q - p), 0, 1)); f = np.arange(N) + .5
    speed = lambda P: 1 - .94 * st(860, 874, f) * (f < 900) + (f >= 900) * P * np.exp(-np.maximum(f - 900, 0) / 7) * (1 - st(930, 950, f))
    if drop == 'swell': speed = lambda P: 1 - .30 * st(836, 866, f) * (1 - st(882, 898, f)) + P * st(884, 900, f) * np.exp(-np.maximum(f - 900, 0) / 7) * (1 - st(930, 950, f))      # never stops: eases to 70 % and is thrown into the flame on the beat
    lo, hi = 0.0, 30.0
    for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if speed(m).sum() < N else (lo, m)
    T = (np.r_[0, np.cumsum(speed(lo))][:N] if drop in ('plunge', 'swell') else np.arange(N)) * 8 / N
    t = np.array([q['tau'] for q in old]); a = np.degrees(np.unwrap(np.radians([q['az'] for q in old]))); e = np.array([q['el'] for q in old])
    x = np.r_[t, 8.0]; a = np.r_[a, a[-1] + (a[0] - a[-1] + 180) % 360 - 180]; e = np.r_[e, e[0]]; lap = a[-1] - a[0]
    g = np.arange(-400, 3600) / 400.0; k = np.exp(-.5 * (np.arange(-60, 61) / 16.0) ** 2); k /= k.sum()      # rounded off over about 0.04 of a world
    sm = lambda v, w: np.interp(T, g[60:-60], np.convolve(np.interp(g % 8, x, v) + w * np.floor(g / 8), k, 'valid')); az, el = sm(a, lap), sm(e, 0.0)
    roll = 12 * np.sin(2 * np.pi * np.arange(N) / (N / 4)) if turn == 'sway' else 6.0 * np.arange(N) / 30
    return [dict(q, tau=float(T[i]), az=float(az[i]), el=float(el[i]), roll=float(roll[i])) for i, q in enumerate(old)]
def midway(Q):
    """The moments half-way between the frames. The 60 fps film is every frame of the 30 fps one, untouched, with one of these after each. The shutter stays open as long as in the others."""
    near = lambda q, p, m: p + (q - p + m / 2) % m - m / 2; N = len(Q); out = []; beat = 60 / 128
    def mid(key, i, m):      # monotone cubic, so nothing overshoots where the zoom hangs at the lantern and lets go
        p = [Q[(i + k) % N][key] for k in (-1, 0, 1, 2)]; p = [p[1] + near(q, p[1], m) - p[1] if m else q for q in p]; a, b, c = np.diff(p); s = lambda x, y: 2 * x * y / (x + y) if x * y > 0 else 0.0
        return (p[1] + p[2]) / 2 + (s(a, b) - s(b, c)) / 8
    for i, q in enumerate(Q):
        t = q['t'] + 1 / 60; out.append(dict(q, t=t, tau=float(mid('tau', i, 8) % 8), az=float(mid('az', i, 360)), el=float(mid('el', i, 0)), roll=float(mid('roll', i, 360)), beats=t / beat, beat=math.exp(-((t / beat) % 1) * 4), speed=(q['speed'] + Q[(i + 1) % N]['speed']) / 2))
    return out
OLD = base.FR; NEW = steady(OLD, os.environ.get('TURN', 'sway'), os.environ.get('DROP', 'steady')); NEW = midway(NEW) if A.half else NEW; base.FR = NEW; MELT = os.environ.get('ZMELT', '1')
need = set()
for f in FRAMES:
    _, i, u = state(f); need |= {i, (i + 1) % 8}      # always both: the next world's globe is in the picture from the first frame
if A.only: need &= {int(a) - 1 for a in A.only.split(',')}
rough = {int(a) - 1 for a in A.rough.split(',') if a}; Ws = {}
globes = importlib.import_module(os.environ.get('GLOBES', 'globes'))   # GLOBES=globes_dev tries out new globe surfaces
base.FR = OLD      # the worlds are built round the original path
for k in sorted(need):
    t0 = time.time(); full = os.path.exists(os.path.join(HERE, f'world{k + 1}.py')) and k not in rough
    W = importlib.import_module(f'world{k + 1}').build() if full else rough_world(k)
    W.finish(globes.GLOBE[k]); Ws[k] = W
    print(f'WORLD {k + 1} {"full" if full else "rough"}: {len(W.col.objects)} objects, built in {time.time() - t0:.1f}s', flush=True)
for k, W in Ws.items(): W.lit = bpy.data.collections.new(f'Lit{k + 1}'); W.lit.children.link(W.col); W.sun_ob.light_linking.receiver_collection = W.sun_ob.light_linking.blocker_collection = W.lit if W.sun_w else None      # sun_w = 0: the world brings its own suns, so the shared one must not make a light group
for k, W in Ws.items(): (Ws.get((k - 1) % 8) or W).lit.children.link(W.shell_col)      # each globe is lit by the sun of the world outside it
base.FR = FR = NEW
# ---- Cycles on the GPU
sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
print('RENDER DEVICE:', [d.name for d in pr.devices if d.use], flush=True); assert any(d.use for d in pr.devices), 'no GPU'
cy = sc.cycles; cy.device = 'GPU'; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.max_bounces = 8; cy.transparent_max_bounces = 40; cy.transmission_bounces = 8
cy.sample_clamp_indirect = 8; cy.caustics_reflective = cy.caustics_refractive = False
w, h = map(int, A.size.split('x')); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'; FOV = float(os.environ.get('FOV', 56)); cam.data.angle = math.radians(FOV)
U_FILL = math.log(R / (RC / math.sin(math.atan(math.tan(math.radians(FOV / 2)) * math.hypot(1, w / h))))) / LN      # from here on the next globe covers the picture into its corners: .897 at 1080x1350, .945 at 1920x1080
# ---- sky light: the current world's sky, turning into the next one's as we fall in
wd = bpy.data.worlds.new('sky'); sc.world = wd
if not wd.node_tree: wd.use_nodes = True
wd.node_tree.nodes.clear(); n = NT(wd.node_tree)
def sky_node():
    mp = n('ShaderNodeMapping', {'Vector': n('ShaderNodeTexCoord').outputs['Generated']}); ev = n('ShaderNodeTexEnvironment', {'Vector': mp.outputs[0]})
    tn = n('ShaderNodeMix', {'Factor': 1.0, 6: ev.outputs[0]}, data_type='RGBA', blend_type='MULTIPLY'); return mp, ev, tn, n('ShaderNodeBackground', {0: tn.outputs[2]})
sk = [sky_node(), sky_node()]; mixw = n('ShaderNodeMixShader', {1: sk[0][3], 2: sk[1][3]}); n('ShaderNodeOutputWorld', {0: mixw})
def set_sky(q, W):
    q[0].inputs['Rotation'].default_value = (0, 0, W.sky_rot); q[1].image = bpy.data.images.load(SKY[W.sky], check_existing=True); q[2].inputs[7].default_value = tuple(W.sky_tint) + (1,); q[3].inputs[1].default_value = W.sky_strength

def cam_pose(d, az, el, roll):
    v = cam_dir(az, el); fwd = -v; rt = np.cross(fwd, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fwd); rl = math.radians(roll)
    rt, up = rt * math.cos(rl) + up * math.sin(rl), up * math.cos(rl) - rt * math.sin(rl)
    return mathutils.Matrix.Translation(d * v) @ mathutils.Matrix(np.c_[rt, up, -fwd].tolist()).to_4x4()
def pose_near(f, side):
    """Camera one frame before or after f, still in the units of the world that frame f is in."""
    a, b = FR[f % len(FR)], FR[(f + side) % len(FR)]; near = lambda q, p, m: p + (q - p + m / 2) % m - m / 2
    return cam_pose(R * math.exp(-(near(b['tau'], a['tau'], 8) - int(a['tau'] % 8) - 8 * (a['tau'] // 8)) * LN), near(b['az'], a['az'], 360), b['el'], near(b['roll'], a['roll'], 360))
if A.blur: sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = A.blur; sc.render.motion_blur_position = 'CENTER'

def setup(f):
    fr, i, u = state(f)
    if os.environ.get('BIG'): i, u = (i + 1) % 8, u - 1      # size test (tools/sizetest.sh): the same view with the next world at full size instead of shrunk inside this one
    d = R * math.exp(-u * LN); pose = cam_pose(d, fr['az'], fr['el'], fr['roll'])
    if A.blur:      # only the camera is keyed, so everything else stays sharp in its own movement
        cam.animation_data_clear(); cam.rotation_mode = 'QUATERNION'; last = None; sc.frame_set(f + 1)
        for k, m in ((f, pose_near(f, -1)), (f + 1, pose), (f + 2, pose_near(f, 1))):
            lo, q, _ = m.decompose()
            if last is not None and q.dot(last) < 0: q.negate()
            last = q.copy(); cam.location, cam.rotation_quaternion = lo, q; cam.keyframe_insert('location', frame=k); cam.keyframe_insert('rotation_quaternion', frame=k)
        sc.frame_set(f + 1)
    else: cam.matrix_world = pose
    cam.data.clip_start = d * .005; cam.data.clip_end = 400
    a, b = Ws[i], Ws.get((i + 1) % 8); nx = float(ss(.72, 1, u)) if b else 0.0; set_sky(sk[0], a); set_sky(sk[1], b or a); mixw.inputs[0].default_value = nx
    ap_ = a.aperture * (1 - nx) + (b or a).aperture * nx; cam.data.dof.use_dof = ap_ > 0; cam.data.dof.focus_distance = d
    if ap_ > 0: cam.data.dof.aperture_fstop = max(cam.data.lens * 1e-3 / (2 * ap_ * d), 1e-4)
    sc.view_settings.exposure = a.exposure * (1 - nx) + (b or a).exposure * nx
    gh = float(ss(U_FILL + .003, .995, u)) if b else 0.0      # from U_FILL on the next globe fills the picture, so the old world can let go of the light inside it unseen
    for k, W in Ws.items():
        lv = (k - i) % 8; on = lv <= 1 and not (lv == 0 and gh >= 1); W.let_go(1.0 if lv == 0 else 0.0)
        for q in getattr(W, 'v_melt', []): q.outputs[0].default_value = max(gh, float(ss(.25, .80, u)) if MELT == 'grow' else float(MELT)) if lv == 1 else 0.0
        W.col.hide_render = not on; W.sun_ob.hide_render = not on or not W.sun_w; W.shell_col.hide_render = lv != 1
        if not on: continue
        s = S ** lv; W.root.scale = (s,) * 3; W.v_scale.outputs[0].default_value = W.v_unit.outputs[0].default_value = s; W.v_off.outputs[0].default_value = max(0.0, d - R * s) if lv or os.environ.get('BIG') else 0.0
        closed = 0.0
        if lv and W.shell: closed = 0.0; W.v_closed.outputs[0].default_value = closed
        for ob in W.col.objects:
            if ob is not W.root: ob.hide_render = closed > .999
        W.flame = 1 - float(ss(U_FILL - .037, min(U_FILL + .053, .985), u))      # the lantern's flame burns round the open globe until the camera is nearly inside
        W.d_real = d / s      # the camera's true distance in this world's own units; the ticks below are told u = 0 for as long as the world is still inside the last one
        for fn in W.tick: fn(fr, u if lv == 0 else 0.0)
    return i, u, d
os.makedirs(A.out, exist_ok=True)
if A.save: setup(FRAMES[0]); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
for f in FRAMES:
    t0 = time.time(); i, u, d = setup(f)
    if A.dry: print(f'DRY frame {f} world {i + 1} u={u:.3f} old world fade {Ws[i].v_ghost.outputs[0].default_value:.2f}', flush=True); continue
    sc.render.filepath = os.path.abspath(os.path.join(A.out, f'f{f:04d}.png')); bpy.ops.render.render(write_still=True)
    print(f'STILL frame {f} world {i + 1} u={u:.3f} d={d:.3f} {time.time() - t0:.1f}s', flush=True)
