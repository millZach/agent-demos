"""The net of a movement (not refined) and the needle as plain shapes, close up from the camera of the film. Gold: the silk's upper side, orange: its lower side, red: the hem, blue: the spot it hangs from, grey: the needle.
.venv/bin/python tools/needle.py g4 out/look/needle.jpg 4.8,4.9,... [half=130] [side=0]      side=1: from the left, straight across the pull; side=2: from the right      cx= cy= middle in the picture 1920 x 1080 (without: the tip)"""
import os, sys, numpy as np, cv2
sys.path.insert(0, 'src'); os.environ.setdefault('SHOT', 'ridge'); os.environ.setdefault('FLY', 'whole'); from layout import *
from multiprocessing import get_context
tag, out, ts = sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[3].split(',')]; kv = dict(a.split('=', 1) for a in sys.argv[4:]); PW, PH = int(kv.get('w', 640)), int(kv.get('h', 480)); TIP = np.array([-70.5, 558.5, 284.2])


def one(t):
    import warp as wp, json
    wp.config.quiet = True; wp.init(); import packed; X = np.load(f'{DATA}/pull/{tag}/x_{int(round(t * 60)):04d}.npy').astype(np.float32) if not kv.get('film') else np.ascontiguousarray(packed.load(sorted(__import__('glob').glob(f'{DATA}/film_{kv["film"]}/x_*.npy'))[int(round((t - float(kv.get('since', 0))) * 30))])[:700, 700:1340]).astype(np.float32); n = X.shape[1]; rows_ = X.shape[0]; q = np.load(f'{DATA}/spire.npz'); HV, HF = q['V'].astype(np.float32), q['F'].astype(np.int32); side = int(kv.get('side', 0)); c = flight(t); uv = next(h['uv'] for h in json.loads(str(np.load(f'{DATA}/pull/{tag}/meta.npz')['hold'])) if h.get('horn')); uv = uv if not kv.get('film') else [uv[0] * 2, uv[1] * 2 - 700]; half = float(kv.get('half', 130))
    if side: s = -1. if side == 1 else 1.; f = np.array([-s, 0., -.12]); f /= np.linalg.norm(f); eye = TIP - f * 900. - [0, 0, 20]; r = np.array([0., s, 0.]); u = np.cross(r, f); k_ = half / 900.; cx = cy = 0.; scale = 1.
    else: r, u, f = cam_axes(c); eye = np.array(c['pos'], np.float64); k_ = None
    v = TIP - eye; z = v @ f
    if side: X0 = lambda gx, gy: f + gx * k_ * r + gy * k_ * u
    else: q_ = 18 / c['lens']; cx, cy = float(kv.get('cx', ((v @ r) / z / q_ + 1) * 960)), float(kv.get('cy', (1 - (v @ u) / z / (q_ * 9 / 16)) * 540 + 20)); X0 = lambda gx, gy: f + ((cx + gx * half) / 960 - 1) * q_ * r + (1 - (cy - gy * half) / 540) * q_ * 9 / 16 * u
    gx = (np.arange(PW) + .5 - PW / 2) / (PW / 2); gy = -(np.arange(PH) + .5 - PH / 2) / (PW / 2); D = np.stack([X0(a, b) for b in gy for a in gx]) if False else (X0(gx[None, :, None], gy[:, None, None])); D = (D / np.linalg.norm(D, axis=2, keepdims=True)).reshape(-1, 3).astype(np.float32); eye = eye.astype(np.float32)
    m = np.hypot(X[..., 0] - TIP[0], X[..., 1] - TIP[1]) < float(kv.get('reach', 420)); g = m[:-1, :-1] | m[1:, 1:]; j, i = np.nonzero(g); a = j * n + i; F = np.concatenate([np.stack([a, a + 1, a + n + 1], 1), np.stack([a, a + n + 1, a + n], 1)]).astype(np.int32); used, inv = np.unique(F, return_inverse=True); V = X.reshape(-1, 3)[used]; F = inv.reshape(-1, 3).astype(np.int32); row, colm = (used // n).astype(np.float32), (used % n).astype(np.float32)
    M = wp.Mesh(points=wp.array(V, dtype=wp.vec3, device='cpu'), indices=wp.array(F.ravel(), dtype=int, device='cpu')); N = wp.Mesh(points=wp.array(HV, dtype=wp.vec3, device='cpu'), indices=wp.array(HF.ravel(), dtype=int, device='cpu'))
    import raycast_cpu as R
    d0, f0, b0 = R.cast(M, eye, D); d1, f1, b1 = R.cast(N, eye, D); L = np.array(sun_dir()); L = L / np.linalg.norm(L); img = np.tile(np.float32([.12, .13, .17]), (len(D), 1))
    def shade(V, F, fi): p = V[F[fi]]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    hh = d1 >= 0; nn = shade(HV, HF, f1[hh]); rock = np.float32([.42, .46, .55]) * (.35 + .65 * np.abs(nn @ np.array([.3, -.8, .5])))[:, None]; img[hh] = rock
    hit = (d0 >= 0) & ((d1 < 0) | (d0 < d1)); nn = shade(V, F, f0[hit]); front = (nn * D[hit]).sum(1) < 0; lam = .30 + .70 * np.abs(nn @ np.array([.55, -.45, .70])); col = np.where(front[:, None], np.float32([.98, .76, .38]), np.float32([.88, .42, .18])) * lam[:, None]; rr = (row[F[f0[hit]]] * b0[hit]).sum(1); cc = (colm[F[f0[hit]]] * b0[hit]).sum(1); col[rr < .9] = (.95, .05, .05); col[np.hypot(rr - uv[0], cc - uv[1]) < 1.6] = (.1, .3, 1.); img[hit] = col * (.82 if True else 1) + img[hit] * .18
    im = (np.clip(img.reshape(PH, PW, 3)[..., ::-1], 0, 1) * 255).astype(np.uint8); cv2.putText(im, f'{t:.2f} s', (8, 24), 0, .7, (255, 255, 255), 2); return im


if __name__ == '__main__':
    with get_context("spawn").Pool(min(len(ts), int(kv.get("n", 6)))) as pool: T = pool.map(one, ts, chunksize=1)
    cols = int(kv.get('cols', 4))
    while len(T) % cols: T.append(T[0] * 0)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); cv2.imwrite(out, np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [1, 90]); print('written', out)
