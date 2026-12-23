"""raw solver output -> what the Blender side reads: convert.py <sim run> <burst run> <out name> [last frame]
cache/<out>/balls/%05d.npy (N, 30), rigid.npz, pieces.npz, wall.npz, all in world coordinates"""
import sys, json, os, math, numpy as np
from multiprocessing import Pool
sys.path.insert(0, '/root/work/ball'); import geo
A, B, OUT = (f'/root/work/ball/cache/{n}/' for n in sys.argv[1:4]); F1 = int(sys.argv[4]) if len(sys.argv) > 4 else 3720; FB = 2340; Z0 = geo.Z0; COVER = math.radians(112); DRUM = '/root/work/ball/cache/' + {'c': 't1/', 'c2': 't1b/'}.get(sys.argv[1], '-/'); NDRUM = np.load(DRUM + 'rigid.npz')['n'] if os.path.exists(DRUM + 'rigid.npz') else []
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def cover(t): return COVER * (1 - sm((t - 7.35) / 1.5))
def one(f):
    src = (A if f < FB else B) + f'balls/{f:05d}.bin'; dst = OUT + f'balls/{f:05d}.npy'; done = DRUM + f'balls/{f:05d}.npy'
    if f < FB and OUT != DRUM and os.path.exists(done):                        # the drum part never changes: link it
        if os.path.lexists(dst): os.remove(dst)
        os.link(done, dst); n = NDRUM[f]; return 1, int(n), int(n)
    if not os.path.exists(src): return 0, 0, 0
    d = np.fromfile(src, np.float32); N = int(np.frombuffer(d[:1].tobytes(), np.int32)[0]); d = d[1:].reshape(3, N, 14); o = np.zeros((N, 30), np.float32)
    for k in range(3): o[:, k * 8:k * 8 + 8] = d[k, :, :8]; o[:, k * 8 + 2] += Z0
    o[:, 24] = d[1, :, 8]; o[:, 25:29] = d[1, :, 9:13]; al = (d[:, :, 13] > .5).all(0); o[:, 29] = al; np.save(OUT + f'balls/{f:05d}.npy', o); return 1, int(al.sum()), int((d[:, :, 13] > .5).any(0).sum())
if __name__ == '__main__':
    os.makedirs(OUT + 'balls', exist_ok=True)
    with Pool(12) as p: r = p.map(one, range(F1), 16)
    F = sum(a for a, _, _ in r); n = np.array([b for _, b, _ in r[:F]])
    ra = np.fromfile(A + 'rigid.bin', np.float32); ra = ra[:len(ra) // 105 * 105].reshape(-1, 3, 35)[:FB]; rb = np.fromfile(B + 'rigid2.bin', np.float32); rb = rb[:len(rb) // 156 * 156].reshape(-1, 3, 52)[:max(0, F - FB)]
    al = np.zeros((F, 3, 52), np.float32); al[:len(ra), :, :35] = ra[:F]; al[len(ra):len(ra) + len(rb)] = rb; al[:len(ra), :, 35] = 0
    if len(rb): al[:len(ra), :, 36:50] = rb[0, 0, 36:50]
    t = (np.arange(F)[:, None] + np.array([0, .25, .5])) / 60; prop = al[:, :, 36:50].copy(); prop[..., 2] += Z0; prop[..., 9] += Z0
    np.savez(OUT + 'rigid.npz', arm=al[..., 0], gate=al[..., 1], slats=al[..., 2:28], wheels=al[..., 28:32], bow=al[..., 32], cover=cover(t).astype(np.float32), real=np.array([[geo.real_time(x) for x in r] for r in t]), bend=al[..., 35], stool=prop[..., :7], bucket=prop[..., 7:], n=n)
    P = json.load(open('/root/work/ball/breaking/shapes.json'))['pieces']; nb = len(P); pc = np.fromfile(B + 'pieces2.bin', np.float32); pc = pc[:len(pc) // (nb * 21) * nb * 21].reshape(-1, 3, nb, 7)[:F - FB]
    if len(pc): x = pc[..., :3].copy(); x[..., 2] += Z0; np.savez(OUT + 'pieces.npz', names=np.array([p['name'] for p in P]), x=x[:, 1], q=pc[:, 1, :, 3:], x3=x, q3=pc[..., 3:], first_frame=FB)
    w = np.fromfile(B + 'wall2.bin', np.float32); w = w[:len(w) // 372 * 372].reshape(-1, 62, 2, 3)[:F - FB].astype(float)
    if len(w):
        M = w.mean(2); D = np.gradient(M[..., :2], axis=1); D[:, 0] = 2 * (M[:, 1, :2] - M[:, 0, :2]) - D[:, 1]; D[:, -1] = 2 * (M[:, -1, :2] - M[:, -2, :2]) - D[:, -2]; q = np.unwrap(np.arctan2(D[..., 1], D[..., 0]), axis=1); u = w[:, :, 1] - w[:, :, 0]; on = -np.sin(q) * u[..., 0] + np.cos(q) * u[..., 1]
        w0 = float(open('/root/work/ball/lead/wall.txt').read().split()[0]); q0 = geo.theta(math.radians(w0)) - math.pi / 2; q += np.round((q0 - q[:, :1]) / (2 * math.pi)) * 2 * math.pi; s = np.stack([M[..., 0], M[..., 1], q, np.arctan2(on, u[..., 2]), M[..., 2] - .0315, np.ones(q.shape)], -1); np.savez(OUT + 'wall.npz', w=s.astype(np.float32), first_frame=FB)
    ch = np.flatnonzero(np.diff(n)); print('frames', F, 'counts', sorted(set(n.tolist()))[:16], '... last', n[-1], 'pieces', len(pc), 'falls anywhere:', int((np.diff(n) < 0).sum()))
