"""quick look at the distance field, no Blender: python3 preview_sdf.py out.png"""
import sys, numpy as np
from PIL import Image
import gecko_sdf as S
def trace(cam, tgt, W=400, H=330, fov=26):
    cam = np.array(cam, float); f = S.unit(np.array(tgt, float) - cam); r = S.unit(np.cross(f, [0, 0, 1])); u = np.cross(r, f)
    s = np.tan(np.radians(fov / 2)); xs = (np.arange(W) + .5 - W / 2) / (H / 2) * s; ys = -(np.arange(H) + .5 - H / 2) / (H / 2) * s
    X, Y = np.meshgrid(xs, ys); D = f + X.reshape(-1, 1) * r + Y.reshape(-1, 1) * u; D /= np.linalg.norm(D, axis=1, keepdims=True)
    n = len(D); t = np.full(n, np.linalg.norm(cam) - 1.1); act = np.arange(n); hit = np.zeros(n, bool); eye = np.zeros(n, bool)
    def sc(P):
        A = P.copy(); A[:, 0] = np.abs(A[:, 0]); e = S.sph(A, S.EYE_C, S.EYE_R)
        # socket opening: cut the turret with a cone round the axis
        d = S.shape(P); q = A - S.EYE_C; dist = np.linalg.norm(q, axis=1); c = (q @ S.EYE_AX) / np.maximum(dist, 1e-6)
        ang = np.arccos(np.clip(c, -1, 1)); cut = (ang - np.radians(66)) * dist * .8
        near = dist < S.EYE_R * 1.35
        d = np.where(near, S.smax(d, -cut, .006), d)
        up = np.where(near, (q @ np.array([0, 0, 1.])), 1)
        # preview lid
        R = S.eye_frame(); l = q @ R; phi = np.degrees(np.arctan2(l[:, 2], l[:, 1]))
        lid = np.where((phi > 30) | (phi < -62), np.abs(dist - S.EYE_R * 1.035) - .003, 1.0)
        return np.minimum(d, lid), e
    for _ in range(90):
        d, e = sc(cam + D[act] * t[act, None]); m = np.minimum(d, e); h = m < 6e-4
        hit[act[h]] = True; eye[act[h]] = e[h] < d[h]; t[act] += m * .8; act = act[(~h) & (t[act] < 6)]
        if not len(act): break
    img = np.full((n, 3), .82); P = cam + D * t[:, None]; I = np.where(hit)[0]
    N = S.grad(lambda q: np.minimum(*sc(q)), P[I]); L = S.unit([-.5, -.7, 1.]); 
    if cam[1] > 0: L = S.unit([-.5, .5, 1.])
    col = np.tile([.52, .60, .30], (len(I), 1)); A = P[I].copy(); A[:, 0] = np.abs(A[:, 0])
    lam = np.clip(N @ L, 0, 1) * .75 + .22 + .12 * N[:, 2]
    dz = np.abs(A[:, 2] - S.mouth_z(A[:, 0], A[:, 1])); m = (dz < .0025) & (A[:, 1] < S.MOUTH_CORNER_Y); col[m] = [.15, .08, .08]
    e = eye[I]; q = A[e] - S.EYE_C; a = np.degrees(np.arccos(np.clip(q @ S.GAZE / np.linalg.norm(q, axis=1), -1, 1)))
    c = np.where((a < 56)[:, None], [.95, .62, .12], [.93, .9, .8]); c = np.where((a < 33)[:, None], [.05, .04, .04], c); col[e] = c
    img[I] = np.clip(col * lam[:, None], 0, 1); img[I[e]] += (np.clip((N[e]*((L - D[I[e]])/np.linalg.norm(L - D[I[e]],axis=1,keepdims=True))).sum(1), 0, 1)**80)[:, None]
    return (np.clip(img, 0, 1).reshape(H, W, 3)**.8 * 255).astype(np.uint8)
if __name__ == '__main__':
    c = (0, -.0, .2)
    views = [((0, -3.0, .45), (0, -.3, .25), 14), ((-2.1, -2.2, .9), c, 24), ((-3.2, 0.05, .3), (0, .1, .2), 24), ((-1.6, 2.6, 1.3), c, 24), ((0, -.0001, 3.4), (0, .1, .2), 24), ((0, -2.2, 1.5), (0, -.1, .2), 22)]
    from multiprocessing import Pool
    with Pool(6) as pool: ims = pool.starmap(trace, [(a, b, 400, 330, f) for a, b, f in views])
    Image.fromarray(np.vstack([np.hstack(ims[:3]), np.hstack(ims[3:])])).save(sys.argv[1])
