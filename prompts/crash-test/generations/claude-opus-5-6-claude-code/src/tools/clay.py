"""WHO=crash-now tools/gate gpu py/bin/python tools/clay.py --t0 15 --t1 24 --fps 10 --cam "film;2.4,-4,1.2,2.4,0,.9,60" --out out/look/clay_a [--wide 960] [--n 16] [--sheet 5]
Quick clay pictures of everything that moves (steel, glass, wood, ice, butter, rubber, the dummy in orange), to judge the movement without Blender. Reads the same movement as the film (HIT=_x for another version of the collisions).
--cam: one or more cameras side by side: film, or x,y,z, looks at x,y,z, lens[, cuts away everything nearer than so many metres]; with "car" in front the place travels with the car. Writes <out>.mp4 and with --sheet n a contact sheet <out>.jpg with n pictures in a row"""
import sys, os, time, argparse, subprocess, mmap; ROOT = '/work/crash'; sys.path[:0] = [ROOT + '/frac', ROOT + '/src']
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[k] = '1'
A = argparse.ArgumentParser(); A.add_argument('--t0', type=float); A.add_argument('--t1', type=float); A.add_argument('--fps', type=float, default=10); A.add_argument('--cam', default='film'); A.add_argument('--out'); A.add_argument('--wide', type=int, default=960); A.add_argument('--n', type=int, default=16); A.add_argument('--sheet', type=int, default=0); A.add_argument('--hide', default='', help='zones not to draw'); A = A.parse_args()
import numpy as np, clock as ck, move, cam; from multiprocessing import Pool; f4 = np.float32; T0 = time.time()
ZN = [k for k in ('glass', 'wood', 'ice') if k not in A.hide]; SO = [k for k in ('steel', 'butter', 'rubber') if k not in A.hide]; Z = {k: move.Zone(k) for k in ZN}; S = {}
for k in SO: c = os.path.realpath(f'{ROOT}/cache/{k}'); d = np.load(c + '/mesh.npz', allow_pickle=True); S[k] = (d['rest'].astype(f4), d['tris'].astype(np.int32), np.load(c + '/t.npy'), np.load(c + '/pos.npy', mmap_mode='r'))
PAL = np.array([(.60, .62, .66), (.62, .80, .86), (.66, .50, .33), (.86, .93, .97), (.93, .82, .45), (.20, .20, .21), (.95, .45, .12), (.95, .15, .10), (.98, .72, .20), (.35, .27, .20)], f4); V0, F, C = [], [], []; n = 0; off = {}
for k in SO: r, tr, _, _ = S[k]; off[k] = n; F.append(tr + n); C.append(np.full(len(r), dict(steel=0, butter=4, rubber=5)[k])); n += len(r)
for k in ZN:
    z = Z[k]; off[k] = n; F.append(z.T.astype(np.int32) + n); c = np.full(z.n, dict(glass=1, wood=2, ice=3)[k])
    if k == 'wood':
        c[z.eaten] = 9
        for nm, ks, _ in z.parts: c[z.di[ks]] = 7 if nm == 'head' else 8 if nm.startswith(('hand', 'fore', 'upper')) else 6
    C.append(c[z.frag]); n += len(z.V)
F = np.concatenate(F); C = np.concatenate(C).astype(np.int32); TS = np.arange(A.t0, A.t1 + 1e-6, 1 / A.fps); K = min(A.n * 2, 40); MEM = np.frombuffer(mmap.mmap(-1, K * n * 12), f4).reshape(K, n, 3)
def solid(k, t):
    r, _, T, P = S[k]; s = float(ck.there(t)) if t > 40 and k == 'steel' else t
    if t < T[0]: return r + np.array([float(ck.D(t)), 0, 0], f4)
    s = min(s, T[-1]); i = int(np.clip(np.searchsorted(T, s, side='right') - 1, 0, len(T) - 2)); a = float(np.clip((s - T[i]) / max(T[i + 1] - T[i], 1e-6), 0, 1)); return P[i].astype(f4) * (1 - a) + P[i + 1].astype(f4) * a
def one(q):
    j, t = q; m = MEM[j % K]
    for k in SO: p = solid(k, t); m[off[k]:off[k] + len(p)] = p
    for k in ZN: p = Z[k].at(t)[0]; m[off[k]:off[k] + len(p)] = p
    return j
nrm = lambda v: v / np.linalg.norm(v); cams = [c.strip() for c in A.cam.split(';')]; W, H = A.wide, A.wide * 9 // 16
def look(c, t):
    if c == 'film': p, q, lens = cam.state(t)[:3]; near = .02
    else:
        travel = c.startswith('car'); v = [float(x) for x in c.replace('car', '').strip(' ,').split(',')]; p, q, lens = np.array(v[:3]), np.array(v[3:6]), v[6]; near = v[7] if len(v) > 7 else .02
        if travel: dx = np.array([float(ck.D(t)), 0, 0]); p, q = p + dx, q + dx
    f = nrm(np.asarray(q, float) - p); r = nrm(np.cross(f, [0, 0, 1])); return np.asarray(p, float), f, r, np.cross(r, f), 18. / lens, near
def rounds():
    """a slot of the shared memory is only filled again after its picture is done"""
    with Pool(A.n) as pool:
        w = {}; nx = 0; done = 0
        while done < len(TS):
            while nx < len(TS) and nx - done < K: w[nx] = pool.apply_async(one, ((nx, float(TS[nx])),)); nx += 1
            w.pop(done).get(); yield done; done += 1
gen = rounds(); first = next(gen)
import warp as wp; from PIL import Image, ImageDraw; wp.config.quiet = True; wp.init(); dev = 'cuda:0'; V3 = wp.vec3
@wp.kernel
def draw(m: wp.uint64, w: int, h: int, x0: int, p: V3, f: V3, r: V3, u: V3, k: float, near: float, F: wp.array(dtype=int), C: wp.array(dtype=int), pal: wp.array(dtype=V3), img: wp.array(dtype=V3, ndim=2)):
    y, x = wp.tid(); s = wp.rand_init(17, y * w + x); col = V3(0., 0., 0.)
    for a in range(2):
        d = wp.normalize(f + r * (k * (2. * (float(x) + wp.randf(s)) / float(w) - 1.)) + u * (k * float(h) / float(w) * (1. - 2. * (float(y) + wp.randf(s)) / float(h)))); q = wp.mesh_query_ray(m, p + d * near, d, 30.); c = V3(.78, .80, .82)
        if q.result:
            n = q.normal
            if wp.dot(n, d) > 0.: n = -n
            b = p + d * (near + q.t) + n * .0006; o = float(0.); L = wp.normalize(V3(.35, -.6, .75))
            for i in range(6):
                e = wp.normalize(n + wp.sample_unit_sphere_surface(s) * .98); g = wp.mesh_query_ray(m, b, e, .35)
                if not g.result: o += 1. / 6.
            l = wp.max(wp.dot(n, L), 0.)
            if l > 0.:
                g = wp.mesh_query_ray(m, b, L, 6.)
                if g.result: l = 0.
            c = pal[C[F[q.face * 3]]] * (.14 + .58 * o + .55 * l)
        else:
            if d[2] < 0.: z = -p[2] / d[2]; c = V3(.55, .56, .57)
            if d[0] < 0. and -p[0] / d[0] < 12.: c = V3(.66, .67, .69)
        col = col + c * .5
    img[y, x0 + x] = col
idx = wp.array(F.ravel(), dtype=int, device=dev); Cw, pal = wp.array(C, dtype=int, device=dev), wp.array(PAL, dtype=V3, device=dev); img = wp.zeros((H, W * len(cams)), dtype=V3, device=dev); P = wp.array(MEM[0], dtype=V3, device=dev); mesh = None; os.makedirs(os.path.dirname(A.out) or '.', exist_ok=True)
ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W * len(cams)}x{H}', '-r', str(A.fps), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-threads', '4', A.out + '.mp4'], stdin=subprocess.PIPE); sheet = []
def paint(j):
    global mesh
    t = float(TS[j]); P.assign(MEM[j % K]); mesh = None; mesh = wp.Mesh(points=P, indices=idx)
    for i, c in enumerate(cams): p, f, r, u, k, near = look(c, t); wp.launch(draw, (H, W), [mesh.id, W, H, i * W, V3(*p), V3(*f), V3(*r), V3(*u), k, near, idx, Cw, pal, img], device=dev)
    im = Image.fromarray((np.clip(img.numpy(), 0, 1) ** (1 / 1.25) * 255).astype(np.uint8)); ImageDraw.Draw(im).text((8, 6), f'{t:.2f} s', fill=(0, 0, 0)); ff.stdin.write(im.tobytes()); sheet.append(im)
paint(first)
for j in gen: paint(j)
ff.stdin.close(); ff.wait()
if A.sheet: a = A.sheet; w, h = sheet[0].size; q = min(1., 2400 / a / w); w, h = int(w * q), int(h * q); g = Image.new('RGB', (a * w, -(-len(sheet) // a) * h)); [g.paste(m.resize((w, h), Image.LANCZOS), (i % a * w, i // a * h)) for i, m in enumerate(sheet)]; g.save(A.out + '.jpg', quality=88)
print(f'{A.out}: {len(TS)} pictures, {n / 1e6:.1f} M points, {len(F) / 1e6:.1f} M triangles, {time.time() - T0:.0f} s')
