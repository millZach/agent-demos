"""how much would shimmer: draws the same moment twice with different random numbers and compares the finished pictures (no grain).
tools/b lead/seed.py -- <piece> <res> <spp> <noise> <time> [time ...]
A difference of one step of 255 over a whole block of 32 x 32 pixels is about what an eye can see flicker in a dark wall."""
import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *
import timeline as tl, cam, assembly, time as _t
A = sys.argv[sys.argv.index('--') + 1:]; seg, res, spp, noi = A[0], tuple(int(x) for x in A[1].split('x')), int(A[2]), float(A[3]); TT = [float(x) for x in A[4:]]
fresh(60); setup(res, spp, noise=noi); poses = assembly.build(seg); c = camera((0, 0, 0), (0, 1, 0), 80); dyn(c); dynval(c.data, 'lens'); dynval(c.data, 'dof.focus_distance'); low = seg == 'stone'
def campose(t):
    p, q, h = cam.state(t); c.location = p; c.rotation_quaternion = q; c.data.lens = cam.lens(h); fo = cam.focus(t); c.data.dof.use_dof = bool(fo)
    if fo: c.data.dof.focus_distance = fo[0]
fr = [round(t * 60) for t in TT]; ts = sorted({g for f in fr for g in (f - 1, f, f + 1)}); W = dict(roof='city', fall='both', up='both', tick='city', midnight='city').get(seg, 'well'); bake(poses + ([] if low else [campose]), ts, 60); haze(W, None, 2.0 if W == 'city' else 1.0)
if low: from parts import deep; deep.rebase(); cam.BASE = Z_BOTTOM; bake([campose], ts, 60)
sc = bpy.context.scene; sc.render.use_persistent_data = True; O = f'{ROOT}/out/seed'; os.makedirs(O, exist_ok=True); G = {}
for f in fr:
    fo = cam.focus(f / 60); c.data.dof.use_dof = bool(fo)
    if fo: c.data.dof.aperture_fstop = fo[1]
    for s in (1, 2): sc.cycles.seed = s * 101; sc.frame_set(f); sc.render.filepath = f'{O}/{seg}_{f:05d}_{s}.exr'; t0 = _t.time(); bpy.ops.render.render(write_still=True); print(f'[seed] {seg} {f / 60:.2f} s: {_t.time() - t0:.1f} s', flush=True)
    G[f] = cam.grade(f / 60)
code = f'''
import sys; sys.path[:0] = ["{ROOT}/src"]
import numpy as np, cv2, post
for f, (ev, pw, sa) in {G!r}.items():
    a, b = (post.finish(post.read(f"{O}/{seg}_{{f:05d}}_{{s}}.exr"), ev, f, grain=0, power=pw, sat=sa) * 255 for s in (1, 2)); d = (a - b).mean(-1); h, w = d.shape; k = 32; B = d[:h // k * k, :w // k * k].reshape(h // k, k, -1, k).mean((1, 3)); m = np.abs(B); i, j = np.unravel_index(m.argmax(), m.shape)
    print(f"[seed] {seg} {{f / 60:6.2f}} s: mean brightness {{a.mean():.0f}}, pixels differ by {{np.abs(d).mean():.2f}} of 255, worst 0.1 % by {{np.percentile(np.abs(d), 99.9):.0f}}; blocks: mean {{m.mean():.3f}}, worst {{m.max():.2f}} at x {{j * k + 16}} y {{i * k + 16}}, over 1 step: {{(m > 1).mean() * 100:.2f}} %", flush=True)
    e = np.clip(np.abs(d) * 20, 0, 255).astype(np.uint8); cv2.imwrite(f"{O}/{seg}_{{f:05d}}_diff.jpg", cv2.resize(e, (w // 2, h // 2), interpolation=cv2.INTER_AREA))
'''
r = subprocess.run([f'{ROOT}/py/bin/python', '-c', code], capture_output=True, text=True); print(r.stdout, r.stderr[-800:], flush=True)
