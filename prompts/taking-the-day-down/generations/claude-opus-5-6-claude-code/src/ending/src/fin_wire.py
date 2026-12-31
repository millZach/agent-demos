"""Cloth and threads drawn without the card, to judge shapes.  python fin_wire.py out.jpg columns width 20.9:21.6:.05 [zoom=x,y,w,h in parts] [seam=1]"""
import sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from fin_time import *
import fin_move as M, fin_thread as H
kv = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); a = [q for q in sys.argv[1:] if '=' not in q]; out, n, w = a[0], int(a[1]), int(a[2]); T = []
for q in a[3:]: p = [float(v) for v in q.split(':')]; T += list(np.arange(p[0], p[1] + 1e-6, p[2])) if len(p) == 3 else p
zx, zy, zw, zh = [float(v) for v in kv.get('zoom', '0,0,1,1').split(',')]; h = int(w * zh / zw * 9 / 16); NET, SN = M.loose_net(500, 40), M.polar(10); M.scrap_attrs(SN); H.cast(); M.sim(); L_ = np.array([-.866, .3, .4])
if 'seam' in kv:
    Tq = np.linspace(.1, 9., 60); Y = M.torn_at(Tq); q = Tq / M.wide(Y); a_ = M.sheet_at(Tq[None], Y[None], T_TEAR)[0]; b = H.Carrier('band'); b_ = b.read(b.shape(T_TEAR), b.index(Tq, Y)); print('gap between scrap and band at the tear, metres: middle', np.median(np.linalg.norm(a_ - b_, axis=1)).round(3), 'largest', np.linalg.norm(a_ - b_, axis=1).max().round(3))
    for t in (20.80, 20.858, 20.862, 20.88): print(t, 'middle of the band 40 m out', b.read(b.shape(t), b.index(4.5, 60.)).round(2), 'scrap', M.scrap(t, SN)[45, ::45].mean(0).round(2))


def draw(t):
    c = cam(t); r, u, f = cam_axes(c); tx = 18 / c['lens']; ty = tx * 9 / 16; im = np.full((h, w, 3), 70, np.uint8); im[..., 0] = 95
    def pr(P): v = P - c['pos']; z = np.maximum(v @ f, .1); return np.stack([((v @ r / z / tx + 1) / 2 - zx) / zw * w, ((1 - v @ u / z / ty) / 2 - zy) / zh * h, z], -1)
    for X, wrap, keep in ((M.loose(t, NET), 0, None), (M.scrap(t, SN), 1, np.clip((SN['h'] + 2.2 * float(ss(t, T_FREE + .05, T_FREE + .9))) / .16 + .5, 0, 1) > .5)):
        if wrap: X = np.concatenate([X, X[:, :1]], 1); keep = np.concatenate([keep, keep[:, :1]], 1)
        p = pr(X); q = np.stack([p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]], 2).reshape(-1, 4, 3); nn = np.cross(X[1:, 1:] - X[:-1, :-1], X[1:, :-1] - X[:-1, 1:]).reshape(-1, 3); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); s = .35 + .65 * np.abs(nn @ L_); ok = np.ones(len(q), bool) if keep is None else keep[:-1, :-1].ravel()
        for i in np.argsort(-q[:, :, 2].mean(1)):
            if ok[i] and np.abs(q[i, :, :2]).max() < 2e4: cv2.fillConvexPoly(im, np.round(q[i, :, :2] * 16).astype(np.int32), (int(120 * s[i]), int(200 * s[i]), int(250 * s[i])), cv2.LINE_AA, 4)
    P, R = H.threads(t)
    for a_, b_ in zip(P, R):
        if b_.max() > 1e-4: cv2.polylines(im, [np.round(np.clip(pr(a_)[:, :2], -2e4, 2e4) * 16).astype(np.int32)], False, (235, 250, 255), 1, cv2.LINE_AA, 4)
    hp = pr(np.array([S + [0, 0, 8.45], S + [0, 0, -14]])); cv2.line(im, *[tuple(int(np.clip(v, -3e4, 3e4)) for v in q_[:2]) for q_ in hp], (20, 20, 20), max(2, int(1.6 / hp[0, 2] / tx / 2 / zw * w)), cv2.LINE_AA); cv2.putText(im, f'{t:.2f}', (6, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); return im


with ThreadPoolExecutor(10) as io: I = list(io.map(draw, T))
I += [I[0] * 0] * (-len(I) % n); cv2.imwrite(out, np.vstack([np.hstack(I[i:i + n]) for i in range(0, len(I), n)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
