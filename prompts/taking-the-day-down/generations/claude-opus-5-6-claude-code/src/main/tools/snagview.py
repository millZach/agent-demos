"""The cloth and the horn as plain shapes, close up, picture by picture. Gold: the silk's upper side, orange: its lower side, red: the hem, grey: the horn.
SHOT=ridge FLY=whole .venv/bin/python tools/snagview.py g4 out/look/snag.jpg 157,160,163,... [cx=] [cy=] [half=] (the middle of the view in the picture 1920 x 1080 and half its width; without cx, cy it follows the tip of the horn)"""
import os, sys, numpy as np, cv2
sys.path.insert(0, 'src'); from layout import *
from multiprocessing import get_context
tag, out, ks = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(',')]; kv = dict(a.split('=', 1) for a in sys.argv[4:]); B = f'{DATA}/film_{tag}'; PW, PH = 640, 480


def one(k):
    import warp as wp, packed
    wp.config.quiet = True; wp.init(); S = np.load(f'{B}/film.npz'); X = packed.load(str(S['files'][k - 1])); t = float(S['times'][k - 1]) if 'times' in S.files else (k - 1) / 30; c = flight(t); r, u, f = cam_axes(c); eye = np.array(c['pos'], np.float32); HV, HF = np.load(f'{B}/rock_C_thorns_v.npy').astype(np.float32), np.load(f'{B}/rock_C_thorns_f.npy').astype(np.int32)
    def px(P): v = P - eye; z = v @ f; q = 18 / c['lens']; return ((v @ r) / z / q + 1) * 960, (1 - (v @ u) / z / (q * 9 / 16)) * 540, z
    tip = HV[HV[:, 2].argmax()]; tx, ty, _ = px(tip[None]); cx, cy, half = float(kv.get('cx', tx[0])), float(kv.get('cy', ty[0] + 20)), float(kv.get('half', 130))
    x, y, z = px(X.reshape(-1, 3)); ok = ((z > 5) & (abs(x - cx) < half * 1.5) & (abs(y - cy) < half * 1.4)).reshape(X.shape[:2]); q = ok[:-1, :-1] | ok[1:, 1:]; j, i = np.nonzero(q); n1 = X.shape[1]; a = j * n1 + i; F = np.concatenate([np.stack([a, a + 1, a + n1 + 1], 1), np.stack([a, a + n1 + 1, a + n1], 1)]).astype(np.int32); used, inv = np.unique(F, return_inverse=True); V = X.reshape(-1, 3)[used].astype(np.float32); F = inv.reshape(-1, 3).astype(np.int32); row = (used // n1).astype(np.float32); nrow = X.shape[0]
    from_hem = np.minimum(row, 1e9) if kv.get('hem', '0') == '0' else nrow - 1 - row
    M = wp.Mesh(points=wp.array(V, dtype=wp.vec3, device='cpu'), indices=wp.array(F.ravel(), dtype=int, device='cpu')); N = wp.Mesh(points=wp.array(HV, dtype=wp.vec3, device='cpu'), indices=wp.array(HF[:, [0, 1, 2]].ravel() if HF.shape[1] == 3 else np.concatenate([HF[:, [0, 1, 2]], HF[:, [0, 2, 3]]]).ravel(), dtype=int, device='cpu'))
    sx = (cx + (np.arange(PW) + .5 - PW / 2) / (PW / 2) * half) / 960 - 1; sy = 1 - (cy + (np.arange(PH) + .5 - PH / 2) / (PW / 2) * half) / 540; k_ = 18 / c['lens']; D = f + sx[None, :, None] * k_ * r + sy[:, None, None] * k_ * 9 / 16 * u; D = (D / np.linalg.norm(D, axis=2, keepdims=True)).reshape(-1, 3).astype(np.float32)
    import raycast_cpu as R
    d0, f0, b0 = R.cast(M, eye, D); d1, f1, b1 = R.cast(N, eye, D); L = np.array(sun_dir()); L = L / np.linalg.norm(L); img = np.tile(np.float32([.12, .13, .17]), (len(D), 1))
    def shade(V, F, fi): p = V[F[fi]]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    hit = (d0 >= 0) & ((d1 < 0) | (d0 < d1)); n = shade(V, F, f0[hit]); front = (n * D[hit]).sum(1) < 0; lam = .35 + .65 * np.abs(n @ L); col = np.where(front[:, None], np.float32([.95, .72, .35]), np.float32([.90, .42, .18])) * lam[:, None]; rr = (from_hem[F[f0[hit]]] * b0[hit]).sum(1); col[rr < float(kv.get('rim', 5))] = (.95, .05, .05); img[hit] = col
    hh = (d1 >= 0) & ((d0 < 0) | (d1 <= d0)); n = shade(HV, HF[:, :3], f1[hh] % len(HF)); img[hh] = np.float32([.62, .66, .74]) * (.35 + .65 * np.abs(n @ np.array([.3, -.8, .5])))[:, None]
    im = (np.clip(img.reshape(PH, PW, 3)[..., ::-1], 0, 1) * 255).astype(np.uint8); cv2.putText(im, f'{t:.2f} s  {k}', (8, 24), 0, .7, (255, 255, 255), 2); return im


if __name__ == '__main__':
    with get_context('spawn').Pool(min(len(ks), 8)) as pool: T = pool.map(one, ks, chunksize=1)
    cols = int(kv.get('cols', 4))
    while len(T) % cols: T.append(T[0] * 0)
    cv2.imwrite(out, np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [1, 90]); print('written', out)
