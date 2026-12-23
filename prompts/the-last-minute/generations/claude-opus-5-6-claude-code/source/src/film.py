"""The Last Minute: puts the parts together and renders any piece of the film. Owner: the lead.
blender -b --factory-startup -P src/film.py -- --t0 16 --t1 18 --fps 30 --res 1280x720 --spp 64 --out out/rough [--block] [--every 2 --first 0] [--at 18.4]"""
import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *
import timeline as tl, cam, argparse, importlib, traceback
a = argparse.ArgumentParser(); a.add_argument('--t0', type=float); a.add_argument('--t1', type=float); a.add_argument('--at', type=float, nargs='*'); a.add_argument('--fps', type=int, default=60); a.add_argument('--res', default='1280x720'); a.add_argument('--spp', type=int, default=64); a.add_argument('--noise', type=float, default=.03)
a.add_argument('--out', default='out/test'); a.add_argument('--block', action='store_true'); a.add_argument('--seg', default=''); a.add_argument('--plain', action='store_true'); a.add_argument('--every', type=int, default=1); a.add_argument('--first', type=int, default=0); a.add_argument('--redo', action='store_true'); a.add_argument('--keep', action='store_true'); a.add_argument('--shutter', type=float, default=.5); a.add_argument('--stand', default='', help='parts to replace with stand-ins'); a.add_argument('--cams', default='', help='try other cameras at the first --at time: x,y,z,yaw,pitch,width,roll; several split by /'); a.add_argument('--haze', type=float, default=0); a.add_argument('--ev', type=float, default=0); a.add_argument('--hook', default='', help='python file run after the build, for tests'); a = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
if a.at: frames = [round(t * a.fps) for t in a.at]
else: frames = [f for f in range(math.ceil(a.t0 * a.fps - 1e-6), math.ceil(a.t1 * a.fps - 1e-6)) if f % a.every == a.first]
out = f'{ROOT}/{a.out}'; os.makedirs(out, exist_ok=True); name = lambda f: f'{out}/{f:05d}'
if not a.redo: frames = [f for f in frames if not os.path.exists(name(f) + '.jpg')]
if not frames: print('nothing to do'); sys.exit(0)
SEG = a.seg
ORDER = ['roof', 'fall', 'well', 'swap', 'years', 'dive', 'stone', 'rise', 'new', 'up', 'tick', 'midnight']; CUT = [4.6, 7.86, 15.9, 24.1, 31.9, 35.4, 37.7, 40.1, 48.4, 51.8, 56.0, 99]     # which build shows which moment
def seg_of(t): return SEG or next(s for s, c in zip(ORDER, CUT) if t < c)
groups = {}
for f in frames: groups.setdefault(seg_of(f / a.fps), []).append(f)
WHERE = dict(roof='city', fall='both', up='both', tick='city', midnight='city')      # the air: see stage.haze
for seg, fr in groups.items():
    fresh(a.fps); res = tuple(int(x) for x in a.res.split('x')); setup(res, a.spp, noise=a.noise, shutter=a.shutter); poses = []
    bpy.context.scene.render.use_persistent_data = os.environ.get('PERSIST', '1') == '1'      # keeps what does not change on the card: 7.4 s instead of 11.5 s a frame, same picture
    if a.block:
        from parts import block; block.build(seg); poses.append(block.pose)
    else:
        import assembly; poses += assembly.build(seg, a.stand.split(','))
    c = camera((0, 0, 0), (0, 1, 0), 80); dyn(c); dynval(c.data, 'lens'); dynval(c.data, 'dof.focus_distance')
    def campose(t):
        p, q, h = cam.state(t); c.location = p; c.rotation_quaternion = q; c.data.lens = cam.lens(h); fo = cam.focus(t); c.data.dof.use_dof = bool(fo)
        if fo: c.data.dof.focus_distance = fo[0]
    ts = sorted({g for f in fr for g in (f - 1, f, f + 1)}); cam.BASE = 0.0; low = seg == 'stone'
    bake(poses + ([] if low else [campose]), ts, a.fps); exec(open(f'{ROOT}/{a.hook}').read()) if a.hook else None; haze(WHERE.get(seg, 'well'), a.haze or None, 2.0 if WHERE.get(seg) == 'city' else 1.0)
    if low: from parts import deep; deep.rebase(); cam.BASE = Z_BOTTOM; bake([campose], ts, a.fps)      # the bottom of time is drawn near height 0, see cam.BASE
    if a.cams:
        for i, k in enumerate(a.cams.split('/')):
            x, y, z, yaw, pitch, h, ro = map(float, k.split(',')); q = Quaternion((0, 0, 1), math.radians(yaw) - math.pi / 2) @ Quaternion((1, 0, 0), math.pi / 2 + math.radians(pitch)) @ Quaternion((0, 0, 1), math.radians(ro)); c.animation_data_clear(); c.data.animation_data_clear(); c.location = (x, y, z); c.rotation_quaternion = q; c.data.lens = cam.lens(h); c.data.dof.use_dof = False; variant(i) if 'variant' in globals() else None; render(f'{a.out}/v{i}', fr[0], cam.grade(fr[0] / a.fps)[0] + a.ev, power=cam.grade(fr[0] / a.fps)[1], sat=cam.grade(fr[0] / a.fps)[2])
        continue
    if a.plain:                                                   # solid shading, a fraction of a second for a picture: only to judge how things move
        sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False; sc.display.render_aa = '5'; sc.render.use_motion_blur = False; sc.render.use_compositing = False; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
        for m in bpy.data.materials:
            n = next((n for n in (m.node_tree.nodes if m.node_tree else []) if n.type in ('BSDF_PRINCIPLED', 'EMISSION')), None); q = n and (n.inputs.get('Base Color') or n.inputs.get('Color'))
            if q: k = [min(1, max(.03, x) ** .6) for x in q.default_value[:3]]; m.diffuse_color = (*k, 1)
        for f in fr: t0 = time.time(); sc.frame_set(f); sc.render.filepath = name(f) + '.jpg'; bpy.ops.render.render(write_still=True); print(f'[plain] {f} {time.time() - t0:.2f} s', flush=True)
        continue
    # Blender keeps the scene on the card between pictures. One fault comes with that: a thing that has just come to rest is drawn without its light for exactly one picture (seen on the hatch doors at 6.40 s).
    # So before every picture: what moved while the last picture was taken and stands perfectly still in this one? If there is anything, this picture starts from a fresh scene
    sc = bpy.context.scene; keep = sc.render.use_persistent_data; n = len(bpy.data.objects); kind = np.array([o.type in ('MESH', 'LIGHT', 'CURVE') for o in bpy.data.objects]); before = None
    def where(t): sc.frame_set(math.floor(t), subframe=t - math.floor(t)); m = np.empty(n * 16, np.float32); bpy.data.objects.foreach_get('matrix_world', m); return m.reshape(n, 16)
    def moving(f): m = where(f); h = np.empty(n, bool); bpy.data.objects.foreach_get('hide_render', h); return ((where(f - a.shutter / 2) != m) | (where(f + a.shutter / 2) != m)).any(1) & kind, ~h
    for f in fr:
        fo = cam.focus(f / a.fps); c.data.dof.use_dof = bool(fo)
        if fo: c.data.dof.aperture_fstop = fo[1]
        if keep:
            now, shown = moving(f); rest = before & ~now & shown if before is not None else np.zeros(n, bool); before = now & shown; sc.render.use_persistent_data = not rest.any()
            if rest.any(): print(f'[film] {f} starts from a fresh scene:', int(rest.sum()), 'things came to rest,', ', '.join(bpy.data.objects[int(i)].name for i in np.nonzero(rest)[0][:4]), flush=True)
        ev, pw, sa = cam.grade(f / a.fps); render(name(f), f, ev + a.ev, power=pw, sat=sa); (settle(), os.remove(name(f) + '.exr')) if not (a.at or a.keep) else None
    settle()
