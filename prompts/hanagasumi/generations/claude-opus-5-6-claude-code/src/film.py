"""Build the island and render pictures of it.
blender -b --factory-startup --python src/film.py -- --out out/x [--frames 0,40,100-120 | --shot lake --at 0,.5,1 | --cam "x,y,z;tx,ty,tz;lens[;fstop]" --t 1.5]
   [--size 960x540] [--samples 48] [--only terrain,sky,trees] [--block town,people | --block all] [--blur .3] [--save x.blend]"""
import bpy, sys, os, time, argparse, importlib, math
HERE = os.path.dirname(os.path.abspath(__file__)); PD = os.path.join(HERE, 'parts'); sys.path[:0] = [HERE, PD]
import numpy as np, mathutils, subprocess
PARTS = ['terrain', 'water', 'castle', 'town', 'trees', 'people', 'boats', 'sky']
ap = argparse.ArgumentParser(); a = ap.add_argument; a('--out', required=True); a('--frames', default=''); a('--shot', default=''); a('--at', default='0,.5,1'); a('--cam', action='append', default=[]); a('--t', type=float, default=1.0); a('--size', default='960x540'); a('--samples', type=int, default=48)
a('--only', default=''); a('--block', default=''); a('--blur', type=float, default=0.0); a('--save', default=''); a('--exposure', type=float, default=0.0); a('--dry', action='store_true'); A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; from kit import *
if A.cam:
    J = []
    for c in A.cam: q = c.split(';'); p, t = (np.array([float(v) for v in s.split(',')]) for s in q[:2]); J.append(dict(pos=p, target=t, lens=float(q[2]) if len(q) > 2 else 30, fstop=float(q[3]) if len(q) > 3 else 0, focus=float(np.linalg.norm(t - p)), name='free', u=.5))
    W = Kit([j['pos'] for j in J], 'free', [j['target'] for j in J], min(j['lens'] for j in J)); FR = [(f'cam{i}', None) for i in range(len(J))]
else:
    if A.shot: s = next(q for q in L.SHOTS if q[0] == A.shot); F = [int(round(s[1] + float(u) * (s[2] - 1 - s[1]))) for u in A.at.split(',')]
    else: F = [i for q in A.frames.split(',') for i in (range(int(q.split('-')[0]), int(q.split('-')[1]) + 1) if '-' in q else [int(q)])]
    k = {L.shot_of(f) for f in F}; assert len(k) == 1, 'frames of one shot at a time: detail near the camera is chosen for the whole shot'; s = L.SHOTS[k.pop()]
    path = [L.camera(f) for f in range(s[1], s[2])]; W = Kit([c['pos'] for c in path], s[0], [c['target'] for c in path], s[5]); FR = [(f'f{f:04d}', f) for f in F]
only = A.only.split(',') if A.only else PARTS; block = PARTS if A.block == 'all' else A.block.split(','); T0 = time.time()
for p in PARTS:
    if p not in only: continue
    t = time.time(); real = p not in block and os.path.exists(os.path.join(PD, p + '.py')); W.begin(p); W.real = real
    if real: importlib.import_module(p).build(W)
    else: import block as B; getattr(B, p)(W)
    print(f'PART {p} {"built" if real else "BLOCK"} {time.time() - t:.1f}s', flush=True)
sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
assert any(d.use for d in pr.devices), 'no graphics card'
cy = sc.cycles; cy.device = 'GPU'; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 4; cy.transparent_max_bounces = 24; cy.volume_bounces = 0; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; sc.render.use_persistent_data = True
w, h = map(int, A.size.split('x')); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.fps = L.FPS; sc.render.image_settings.file_format = 'PNG'
if not sc.view_settings.look or sc.view_settings.look == 'None': sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure += A.exposure
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36; cam.data.clip_start = .05; cam.data.clip_end = 20000; cam.rotation_mode = 'QUATERNION'
def pose(c): f = mathutils.Vector(c['target'] - c['pos']); return mathutils.Vector(c['pos']), f.to_track_quat('-Z', 'Y')
if A.blur: sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = A.blur; sc.render.motion_blur_position = 'CENTER'
def held(): return int(next(q for q in open('/proc/self/status') if q.startswith('VmRSS')).split()[1]) // 1024
try: import gc, ctypes; h0 = held(); gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0); print(f'HELD {h0} MB after building, {held()} MB after giving back what was free', flush=True)
except OSError: pass  # Windows
os.makedirs(A.out, exist_ok=True); print(f'BUILT in {time.time() - T0:.1f}s, {len(bpy.data.objects)} objects, {sum(len(m.polygons) for m in bpy.data.meshes) / 1e6:.2f} M faces stored', flush=True)
for i, (name, f) in enumerate(FR):
    t0 = time.time(); c = J[i] if f is None else L.camera(f); fr = dict(f=f if f is not None else A.t * L.FPS, t=A.t if f is None else f / L.FPS, u=c['u'], shot=c['name'], cam=c)
    cam.animation_data_clear(); sf = 2 + i; last = None
    if A.blur and f is not None:
        for k, df in ((sf - 1, -1), (sf, 0), (sf + 1, 1)):
            s = L.SHOTS[c['shot']]; g = np.clip(f + df, s[1], s[2] - 1); p, q = pose(L.camera(g)); 
            if last is not None and q.dot(last) < 0: q.negate()
            last = q.copy(); cam.location, cam.rotation_quaternion = p, q; cam.keyframe_insert('location', frame=k); cam.keyframe_insert('rotation_quaternion', frame=k)
    sc.frame_set(sf)
    if not (A.blur and f is not None): cam.location, cam.rotation_quaternion = pose(c)
    cam.data.lens = c['lens']; cam.data.dof.use_dof = c['fstop'] > 0; cam.data.dof.focus_distance = c['focus']; cam.data.dof.aperture_fstop = max(c['fstop'], .1)
    for fn in W.tick: fn(fr)
    if i == 0 and A.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
    if A.dry: print('DRY', name, flush=True); continue
    sc.render.filepath = os.path.abspath(os.path.join(A.out, name + '.png')); bpy.ops.render.render(write_still=True); print(f'STILL {name} {time.time() - t0:.1f}s', flush=True)
