"""The tower with its spire, the silk and the land as plain shapes from the camera of the film. brown: land, grey: carved rock, blue: the spire, gold: silk.
SHOT=ridge FLY=whole .venv/bin/python tools/spireview.py g4 out/look/spire.jpg 146,166,196,232 [spire=data/spire.npz] [half=150] [kind=1] [silk=1] [cx=] [cy=]      kind=1: coloured by what it is, 0: like stone in evening light"""
import os, sys, numpy as np, cv2
sys.path.insert(0, 'src'); from layout import *
from multiprocessing import get_context
tag, out, ks = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(',')]; kv = dict(a.split('=', 1) for a in sys.argv[4:]); B = f'{DATA}/film_{tag}'; PW, PH = int(kv.get('w', 640)), int(kv.get('h', 640)); MID = np.array([-62., 578.])


def close(V, F, R=130.): m = np.hypot(*(V[:, :2] - MID).T) < R; f = F[m[F].all(1)]; u, i = np.unique(f, return_inverse=True); return V[u].astype(np.float32), i.reshape(f.shape).astype(np.int32)
def tri(F): return F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def parts():
    P = []
    for n in sorted(os.listdir(B)):
        if n.endswith('_v.npy') and (n.startswith('land_') or n.startswith('rock_')) and 'far' not in n and 'mid' not in n:
            if 'thorns' in n and 'spire' in kv: continue
            v, f = close(np.load(f'{B}/{n}'), tri(np.load(f'{B}/{n[:-6]}_f.npy')));
            if len(f): P.append((v, f, (.42, .33, .24) if n.startswith('land') else (.30, .42, .70) if 'thorns' in n else (.55, .55, .55), n))
    if 'spire' in kv:
        q = np.load(kv['spire']); P.append((q['V'].astype(np.float32), q['F'].astype(np.int32), (.30, .42, .70), 'spire'))
        if 'gone' in q.files: from spire import goes; P = [(p[0], p[1][~goes(p[0][p[1]].mean(1), q['gone'])], *p[2:]) if p[3].startswith('rock') else p for p in P]
        if 'landcut' in q.files: P = [(lowered(p[0], q['landcut']), *p[1:]) if p[3].startswith('land') else p for p in P]
    return P


def inside(c, b): return ((c > b[0]) & (c < b[1])).all(1)
def lowered(v, q): from spire import lower; return lower(v, q)


def one(k):
    import warp as wp, packed, raycast_cpu as R
    wp.config.quiet = True; wp.init(); t = (k - 1) / 30; c = flight(t); r, u, f = cam_axes(c); eye = np.array(c['pos'], np.float32); q = 18 / c['lens']
    def px(P): v = P - eye; z = v @ f; return ((v @ r) / z / q + 1) * 960, (1 - (v @ u) / z / (q * 9 / 16)) * 540, z
    a = np.array([[-66., 570., 245.]]); x_, y_, _ = px(a); cx, cy, half = float(kv.get('cx', x_[0])), float(kv.get('cy', y_[0])), float(kv.get('half', 150)); P = parts()
    if kv.get('silk', '1') != '0':
        X = packed.load(str(np.load(f'{B}/film.npz')['files'][k - 1])); x, y, z = px(X.reshape(-1, 3)); ok = ((z > 5) & (abs(x - cx) < half * 1.5) & (abs(y - cy) < half * 1.5)).reshape(X.shape[:2]); g = ok[:-1, :-1] | ok[1:, 1:]; j, i = np.nonzero(g); n1 = X.shape[1]; a = j * n1 + i
        if len(a): F = np.concatenate([np.stack([a, a + 1, a + n1 + 1], 1), np.stack([a, a + n1 + 1, a + n1], 1)]); used, inv = np.unique(F, return_inverse=True); P.append((X.reshape(-1, 3)[used].astype(np.float32), inv.reshape(-1, 3).astype(np.int32), (.95, .72, .35), 'silk'))
    sx = (cx + (np.arange(PW) + .5 - PW / 2) / (PW / 2) * half) / 960 - 1; sy = 1 - (cy + (np.arange(PH) + .5 - PH / 2) / (PW / 2) * half) / 540; D = f + sx[None, :, None] * q * r + sy[:, None, None] * q * 9 / 16 * u; D = (D / np.linalg.norm(D, axis=2, keepdims=True)).reshape(-1, 3).astype(np.float32); best = np.full(len(D), 1e9); img = np.tile(np.float32([.12, .13, .17]), (len(D), 1)); L = np.array(sun_dir()); L = L / np.linalg.norm(L)
    for v, fa, col, name in P:
        M = wp.Mesh(points=wp.array(v, dtype=wp.vec3, device='cpu'), indices=wp.array(fa.ravel(), dtype=int, device='cpu')); d, fi, b = R.cast(M, eye, D); hit = (d >= 0) & (d < best)
        if not hit.any(): continue
        best[hit] = d[hit]; p = v[fa[fi[hit]]]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); n = n * -np.sign((n * D[hit]).sum(1, keepdims=True)); s = .30 + .45 * np.clip(n[:, 2] * .5 + .5, 0, 1) + .55 * np.clip(n @ np.array([-.55, -.60, .58]), 0, 1); base = np.array(col if kv.get('kind', '1') != '0' or name == 'silk' else (.40, .40, .43)); cc = base * s[:, None]
        if kv.get('kind', '1') == '0' and name != 'silk': sn = np.clip((n[:, 2] - .62) / .1, 0, 1)[:, None]; cc = cc * (1 - sn) + sn * np.array([.80, .84, .92]) * s[:, None]
        img[hit] = cc
    im = (np.clip(img.reshape(PH, PW, 3)[..., ::-1], 0, 1) * 255).astype(np.uint8); cv2.putText(im, f'{t:.2f} s  {k}', (8, 24), 0, .7, (255, 255, 255), 2); return im


if __name__ == '__main__':
    with get_context('spawn').Pool(min(len(ks), 6)) as pool: T = pool.map(one, ks, chunksize=1)
    cols = int(kv.get('cols', 4))
    while len(T) % cols: T.append(T[0] * 0)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); cv2.imwrite(out, np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [1, 90]); print('written', out)
