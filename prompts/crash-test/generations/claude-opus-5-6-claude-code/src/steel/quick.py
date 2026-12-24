"""Own small ray tracer (Warp): fast honest pictures of the crash in the same job as the solver, no Blender, no second wait in the queue.
quick.py <raw_run|final> <proxy|real> <out name> <times a,b,c | a:b:n> [cam] [WxH] [columns, 0 = mp4 clip at 30 fps]"""
import sys, os, pickle, subprocess, numpy as np, warp as wp, cv2
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../src'); C = H + '/../cache/steel'; O = H + '/../out/steel'; os.makedirs(O, exist_ok=True)
COL = dict(paint_red=(.42, .008, .015, 1), paint_white=(.7, .7, .66, 1), chrome=(.8, .8, .82, 2), stainless=(.6, .6, .6, 2), tire=(.025, .025, .026, 0), whitewall=(.65, .63, .6, 0), chassis=(.03, .03, .032, 0), iron=(.10, .10, .12, 0), aluminum=(.5, .5, .5, 2), headlamp=(.75, .8, .82, 1), brass=(.5, .35, .12, 2), seal=(.015, .015, .015, 0), dark=(.02, .02, .02, 0), lamp_amber=(.7, .25, .02, 1), lamp_clear=(.7, .7, .7, 1))
CAM = dict(low=((.9, -2.6, .7), (.55, -.3, .6), 32), near=((.75, -1.75, .85), (.25, -.55, .6), 40), top=((.7, -1.3, 2.3), (.25, -.1, .6), 32), above=((.45, -.01, 3.2), (.45, 0, .5), 32), far=((3.4, -3.6, 1.6), (.4, -.1, .5), 40))
@wp.func
def env(o: wp.vec3, d: wp.vec3, rough: float):
    """the light hall: four long lamp strips at z 4.6, grey surroundings"""
    c = 0.10 + 0.10 * wp.max(d[2], 0.0)
    if d[2] > 0.02:
        t = (4.6 - o[2]) / d[2]; q = o + t * d
        for i in range(4):
            y = -3.2 + 2.1333 * float(i); e = 0.04 + rough * t; c += 5.0 * wp.smoothstep(0.275 + e, 0.275 - e, wp.abs(q[1] - y)) * wp.smoothstep(6.0 + e, 6.0 - e, wp.abs(q[0] - 3.0))
    return c
@wp.kernel
def trace(mesh: wp.uint64, nor: wp.array(dtype=wp.vec3), fnor: wp.array(dtype=wp.vec3), idx: wp.array(dtype=wp.vec3i), col: wp.array(dtype=wp.vec4), eye: wp.vec3, fx: wp.vec3, fy: wp.vec3, fz: wp.vec3, W: int, Hh: int, SS: int, img: wp.array2d(dtype=wp.vec3)):
    j, i, s = wp.tid(); rs = wp.rand_init(17, (j * W + i) * 64 + s); px = (float(i) + (float(s % 2) + 0.5) / 2.0) / float(W) - 0.5; py = 0.5 * float(Hh) / float(W) - (float(j) + (float(s // 2) + 0.5) / 2.0) / float(W)
    d = wp.normalize(fz + px * fx + py * fy); o = eye; out = wp.vec3(0.0); thr = wp.vec3(1.0, 1.0, 1.0)
    for b in range(3):
        q = wp.mesh_query_ray(mesh, o, d, 20.0); t = 20.0; kind = -1; n = wp.vec3(0.0, 0.0, 1.0); c = wp.vec4(0.42, 0.42, 0.41, 0.0)
        if q.result:
            t = q.t; kind = 0; f = idx[q.face]; n = wp.normalize(q.u * nor[f[0]] + q.v * nor[f[1]] + (1.0 - q.u - q.v) * nor[f[2]]); fnn = fnor[q.face]
            if wp.dot(n, fnn) < 0.3: n = fnn
            c = col[q.face]
        if d[2] < 0.0 and -o[2] / d[2] < t: t = -o[2] / d[2]; kind = 1; n = wp.vec3(0.0, 0.0, 1.0); c = wp.vec4(0.42, 0.42, 0.41, 0.0)
        if d[0] < 0.0 and -o[0] / d[0] < t: t = -o[0] / d[0]; kind = 2; n = wp.vec3(1.0, 0.0, 0.0); c = wp.vec4(0.42, 0.31, 0.19, 0.0)
        if kind < 0: out += wp.cw_mul(thr, wp.vec3(1.0, 1.0, 1.0) * env(o, d, 0.0)); break
        p = o + t * d
        if wp.dot(n, d) > 0.0: n = -n
        if c[3] < 1.5:
            r1 = wp.randf(rs) * 6.2832; r2 = wp.sqrt(wp.randf(rs)); u = wp.normalize(wp.cross(n, wp.vec3(0.31, 0.77, 0.55))); w = wp.cross(n, u); l = wp.normalize(u * (r2 * wp.cos(r1)) + w * (r2 * wp.sin(r1)) + n * wp.sqrt(1.0 - r2 * r2))
            amb = 0.0; h1 = wp.mesh_query_ray(mesh, p + n * 0.002, l, 5.0)
            if not h1.result: amb = 0.35 if (l[0] < 0.0 and p[0] + l[0] * 3.0 < 0.0) or l[2] < 0.0 else 0.55
            k = int(wp.randf(rs) * 3.99); lp = wp.vec3(-3.0 + 12.0 * wp.randf(rs), -3.2 + 2.1333 * float(k) + 0.55 * (wp.randf(rs) - 0.5), 4.6); lv = lp - p; ll = wp.length(lv); lv = lv / ll; dirl = 0.0; nl = wp.dot(n, lv)
            if nl > 0.0 and lp[0] > 0.0:
                h2 = wp.mesh_query_ray(mesh, p + n * 0.002, lv, ll)
                if not h2.result: dirl = nl * lv[2] * 34.0 / (ll * ll)
            out += wp.cw_mul(thr, wp.vec3(c[0], c[1], c[2])) * (amb + dirl) * 0.8
        fr = 0.04 + 0.96 * wp.pow(1.0 - wp.min(wp.abs(wp.dot(n, d)), 1.0), 5.0)
        if c[3] > 1.5: thr = wp.cw_mul(thr, wp.vec3(c[0], c[1], c[2]))
        elif c[3] > 0.5: thr = thr * fr
        else: thr = thr * fr * 0.15
        if thr[0] < 0.004: break
        d = wp.normalize(d - 2.0 * wp.dot(d, n) * n); o = p + n * 0.002
    img[j, i] += out / float(SS)
def look(X, T, tri, cols, out, times, cam='low', res=(1280, 720), columns=0, SS=16):
    dev = 'cuda:0'; n = X.shape[1]; used = np.arange(len(tri)); idx = wp.array(tri.astype(np.int32), dtype=wp.vec3i, device=dev); col = wp.array(cols.astype(np.float32), dtype=wp.vec4, device=dev); W, Hh = res; e, t, lens = [np.array(k, float) for k in CAM[cam]]; fz = t - e; fz /= np.linalg.norm(fz); fx = np.cross(fz, [0, 0, 1]); fx /= np.linalg.norm(fx); fy = np.cross(fx, fz); s = 36 / lens; ims = []; vid = None
    for tm in times:
        i = int(np.clip(np.searchsorted(T, tm) - 1, 0, len(T) - 2)); k = float(np.clip((tm - T[i]) / (T[i + 1] - T[i]), 0, 1)); p = (np.asarray(X[i]) * (1 - k) + np.asarray(X[i + 1]) * k).astype(np.float32)
        fn = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]); vn = np.stack([sum(np.bincount(tri[:, j], fn[:, c], n) for j in range(3)) for c in range(3)], 1); vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]; fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
        m = wp.Mesh(wp.array(p, dtype=wp.vec3, device=dev), wp.array(tri.ravel().astype(np.int32), dtype=int, device=dev)); img = wp.zeros((Hh, W), dtype=wp.vec3, device=dev)
        wp.launch(trace, (Hh, W, SS), [m.id, wp.array(vn.astype(np.float32), dtype=wp.vec3, device=dev), wp.array(fn.astype(np.float32), dtype=wp.vec3, device=dev), idx, col, wp.vec3(*e), wp.vec3(*(fx * s)), wp.vec3(*(fy * s)), wp.vec3(*fz), W, Hh, SS, img], device=dev)
        a = img.numpy() * 1.1; a = a * (2.51 * a + .03) / (a * (2.43 * a + .59) + .14); a = (np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1].copy()
        if columns: cv2.putText(a, '%.2f' % tm, (8, 24), 0, .7, (255, 255, 255), 2); ims.append(a)
        else:
            if vid is None: vid = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{Hh}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '21', '-pix_fmt', 'yuv420p', '-threads', '6', f'{O}/{out}.mp4'], stdin=subprocess.PIPE)
            vid.stdin.write(a.tobytes())
    if vid: vid.stdin.close(); vid.wait()
    if columns:
        ims += [ims[-1] * 0] * (-len(ims) % columns); cv2.imwrite(f'{O}/{out}.jpg', np.vstack([np.hstack(ims[i:i + columns]) for i in range(0, len(ims), columns)]), [1, 88])
def tcols(names, mid): return np.array([COL.get(k, (.3, .3, .3, 0)) for k in names])[mid]
def loadraw(run, name):
    d = np.load(f'{C}_raw/raw_{run}/sim.npz'); I = pickle.load(open(f'{C}_raw/raw_{run}/sim.pkl', 'rb'))['info']; m = [q['mat'] if isinstance(q['mat'], str) else q['main'] for q in I]; T = np.load(f'{C}_raw/raw_{run}/t.npy'); X = np.load(f'{C}_raw/raw_{run}/x.npy', mmap_mode='r'); return X, T, d['F'], tcols(m, d['tp'])
def loadfinal(k=''): D = f'{H}/../cache_final/steel_{k}' if k else C; d = np.load(D + '/mesh.npz'); return np.load(D + '/pos.npy', mmap_mode='r'), np.load(D + '/t.npy'), d['tris'], tcols([str(k) for k in d['mats']], d['mat'])
if __name__ == '__main__':
    a = sys.argv[1:]; D = loadfinal(a[0][6:]) if a[0].startswith('final') else loadraw(a[0], a[1]); outs, ts = a[2], a[3]; times = np.linspace(*[f(i) for f, i in zip((float, float, int), ts.split(':'))]) if ':' in ts else [float(i) for i in ts.split(',')]
    wp.init()
    for cam in (a[4] if len(a) > 4 else 'low').split('+'): look(*D, outs + ('' if cam == 'low' else '_' + cam), times, cam, tuple(int(i) for i in (a[5] if len(a) > 5 else '640x360').split('x')), int(a[6]) if len(a) > 6 else 3, int(a[7]) if len(a) > 7 else 16)
