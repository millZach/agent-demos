"""Build all eight worlds and render frames of the zoom.
blender -b --factory-startup --python render.py -- <timeline.json> <out_dir> <frames: 0-1799 | 12,300,..> [WxH] [samples]"""
import bpy, sys, os, json, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from kit import *
import worlds as WD
from worlds import ss

argv = sys.argv[sys.argv.index('--') + 1:]
TL, OUT, SEL = json.load(open(argv[0])), argv[1], argv[2]
W_, H_ = map(int, (argv[3] if len(argv) > 3 else '720x900').split('x'))
SAMPLES = int(argv[4]) if len(argv) > 4 else 16
FR = TL['frames']; NW = 8; LN = math.log(256)
frames = [i for a in SEL.split(',') for i in (range(int(a.split('-')[0]), int(a.split('-')[1]) + 1) if '-' in a else [int(a)])]
os.makedirs(OUT, exist_ok=True)

def cam_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])

def state(f):
    fr = FR[f % len(FR)]; tau = fr['tau'] % NW; i = int(tau) % NW; u = tau - int(tau)
    return fr, i, u

# camera path in each world's own units, so worlds keep the line of sight clear
paths = {k: [] for k in range(NW)}
for fr in FR[::3]:
    for k in range(NW):
        u = (fr['tau'] - k + NW / 2) % NW - NW / 2
        if -.3 <= u <= 1.0: paths[k].append(R * math.exp(-u * LN) * cam_dir(fr['az'], fr['el']))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
t0 = time.time(); Ws = []
for k in range(NW):
    lk = WD.LOOK[k]
    W = World(k, WD.NAMES[k], lk[0], lk[1], lk[2], np.array(paths[k]), sun=lk[3], sun_w=lk[4], amb=lk[5], haze_max=lk[6])
    WD.BUILD[k](W, np.random.default_rng(100 + k))
    W.finish(lambda idx: shell_material(idx, *WD.SHELL[idx]))
    if hasattr(W, 'gears'):
        W.gear_obs = [(W.place(W.objs['proto_gear'], p, sz), sg, sz) for p, sz, sg in W.gears]
    W.movers = [o for n, o in W.objs.items() if n.startswith('movers')]
    print(f'world {k + 1} {W.name}: {W.faces:,} faces, {len(paths[k])} path pts', flush=True)
    Ws.append(W)
print(f'built in {time.time() - t0:.1f}s', flush=True)

# render settings
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples = SAMPLES
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W_, H_, 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
for attr in ('use_shadows', 'use_raytracing'):
    if hasattr(sc.eevee, attr): setattr(sc.eevee, attr, attr == 'use_shadows')
world = bpy.data.worlds.new('amb'); sc.world = world
if not world.node_tree: world.use_nodes = True
bg = world.node_tree.nodes['Background']
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(56)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(48), 0, math.radians(-38)); sun.data.angle = math.radians(1.5)

def lerp(a, b, x): return tuple(np.array(a) * (1 - x) + np.array(b) * x)

def setup(f):
    fr, i, u = state(f)
    d = R * math.exp(-u * LN)
    dirv = cam_dir(fr['az'], fr['el']); pos = d * dirv
    fwd = -dirv; right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    rl = math.radians(fr['roll']); right, up = right * math.cos(rl) + up * math.sin(rl), up * math.cos(rl) - right * math.sin(rl)
    import mathutils
    m = mathutils.Matrix(np.c_[right, up, -fwd].tolist()); cam.matrix_world = mathutils.Matrix.Translation(pos) @ m.to_4x4()
    cam.data.clip_start = d * .02; cam.data.clip_end = d + R * 1.2
    nxt = ss(.72, 1.0, u)  # lighting turns to the next world's as we fall in
    a, b = Ws[i], Ws[(i + 1) % NW]
    sun.data.color = lerp(a.sun, b.sun, nxt); sun.data.energy = a.sun_w * (1 - nxt) + b.sun_w * nxt
    bg.inputs[0].default_value = lerp(a.horizon, b.horizon, nxt)[:3] + (1,); bg.inputs[1].default_value = a.amb * (1 - nxt) + b.amb * nxt
    for k, W in enumerate(Ws):
        lvl = (k - i) % NW
        on = lvl <= 2
        W.col.hide_render = not on
        if not on: continue
        s = S ** lvl; W.root.scale = (s, s, s)
        W.scale_node.outputs[0].default_value = s
        W.offset_node.outputs[0].default_value = max(0.0, d - R * s) if lvl else 0.0
        alpha = 0.0 if lvl == 0 else 1.0
        if lvl == 1:
            g = d / (R * S)  # distance to the next globe, in globe radii
            alpha = float(ss(1.15, 2.3, g) if k == 4 else ss(1.35, 6.5, g))  # the flame stays shut until the drop
        W.alpha.outputs[0].default_value = alpha
        W.shell.hide_render = alpha <= .001
        inner = lvl == 0 or (lvl == 1 and alpha < .999)
        for ob in W.col.objects:
            if ob in (W.root, W.shell): continue
            ob.hide_render = not inner
        for key, (m_, p, glow, pulse) in W.mats.items():
            if glow: p.inputs['Emission Strength'].default_value = glow * (1 + 1.4 * pulse * fr['beat'])
        t = fr['t']
        for j, ob in enumerate(W.movers):
            ob.rotation_euler = (0, 0, (.035 + .012 * j) * t * (-1) ** (k + j))
        if hasattr(W, 'gear_obs'):
            bt = fr['beats']; tick = math.floor(bt) + ss(0, .22, bt % 1)
            for ob, sg, sz in W.gear_obs: ob.rotation_euler = (0, 0, sg * tick * (TAU / 24) * (1 / max(sz, 1e-3)) * .08)
    return fr, i, u, d

if __name__ == '__main__':
    log = open(os.path.join(OUT, 'render_log.txt'), 'a')
    for f in frames:
        sc.render.filepath = os.path.join(OUT, f'f{f:04d}.jpg')
        if os.path.exists(sc.render.filepath) and os.path.getsize(sc.render.filepath) > 5000: continue
        t1 = time.time(); fr, i, u, d = setup(f)
        bpy.ops.render.render(write_still=True)
        msg = f'frame {f} world {i + 1} u={u:.3f} d={d:.4f} {time.time() - t1:.2f}s'
        print(msg, flush=True); log.write(msg + '\n'); log.flush()
