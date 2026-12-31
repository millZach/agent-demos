"""Quick look at cloth without Blender and without the card: several turns side by side, soft light from above and one hard light from the side with its shadow.
    peek.show("name", [(V, faces, (r, g, b)), ...], yaws=(180, 90, 0), px=520)   -> out/crowd2/name.jpg"""
import math
import os
import sys

sys.path.insert(0, "/root/worlds/src")
from woman import env                                                   # noqa: F401
import numpy as np
from numba import njit


@njit(fastmath=True)
def raster(P, N, C, T, Z, I, A):
    h, w = Z.shape
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, x1, y1, x2, y2 = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]
        d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-12:
            continue
        for y in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
            for x in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                u = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / d
                v = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / d
                if u < -1e-6 or v < -1e-6 or u + v > 1 + 1e-6:
                    continue
                z = P[a, 2] * (1 - u - v) + P[b, 2] * u + P[c, 2] * v
                if z > Z[y, x]:
                    Z[y, x] = z
                    for k in range(3):
                        I[y, x, k] = N[a, k] * (1 - u - v) + N[b, k] * u + N[c, k] * v
                        A[y, x, k] = C[a, k] * (1 - u - v) + C[b, k] * u + C[c, k] * v


def tris(Q):
    Q = np.asarray(Q, np.int64)
    if Q.shape[1] == 3:
        return Q
    k = Q[:, 2] != Q[:, 3]
    return np.concatenate([Q[:, :3], Q[k][:, [0, 2, 3]]])


def view(V, T, C, N, yaw, px, box, tilt=14.0, light=(.75, .5, .55)):
    a, b = math.radians(yaw - 180), math.radians(tilt)                  # 180 = face to the camera
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    # the camera looks along -Y of the turned person: picture x = -X (mirror free), picture up = Z
    F = np.array([[-1, 0, 0], [0, math.sin(b) * -1, math.cos(b)], [0, math.cos(b), math.sin(b)]]) @ R      # right, up, towards the camera
    x0, x1, z0, z1 = box
    w, h = int((x1 - x0) * px), int((z1 - z0) * px)
    Q, M = V @ F.T, N @ F.T
    P = np.stack([(Q[:, 0] - x0) * px, (z1 - Q[:, 1]) * px, Q[:, 2]], 1)
    Z, I, A = np.full((h, w), -1e9), np.zeros((h, w, 3)), np.zeros((h, w, 3))
    raster(P, M, C, T, Z, I, A)
    I /= np.linalg.norm(I, axis=2)[..., None] + 1e-9
    I[I[..., 2] < 0] *= -1
    L = np.array(light) / np.linalg.norm(light)
    # shadow of the hard light: the same drawing seen from the light
    e1 = np.cross([0, 1, 0], L); e1 /= np.linalg.norm(e1); e2 = np.cross(L, e1)
    S = np.stack([Q @ e1, Q @ e2, Q @ L], 1)
    lo = S[:, :2].min(0) - .02
    ps = px * .6
    sz = ((S[:, :2].max(0) - lo + .02) * ps).astype(int) + 2
    Zs, d1, d2 = np.full((sz[1], sz[0]), -1e9), np.zeros((sz[1], sz[0], 3)), np.zeros((sz[1], sz[0], 3))
    raster(np.c_[(S[:, :2] - lo) * ps, S[:, 2]], M, C, T, Zs, d1, d2)
    yy, xx = np.nonzero(Z > -1e8)
    W = np.stack([xx / px + x0, z1 - yy / px, Z[yy, xx]], 1) + I[yy, xx] * .006
    s = np.stack([W @ e1, W @ e2, W @ L], 1)
    q = ((s[:, :2] - lo) * ps).round().astype(int)
    q = np.clip(q, 0, np.array([sz[0], sz[1]]) - 1)
    lit = np.zeros((h, w)); lit[yy, xx] = np.where(Zs[q[:, 1], q[:, 0]] > s[:, 2] + .004, .0, 1.0)
    dif = np.clip((I * L).sum(2), 0, 1) * lit
    up = np.array([0, math.cos(b), math.sin(b)])
    sky = .5 + .5 * (I * up).sum(2)
    out = A * (dif[..., None] * np.array([2.2, 2.0, 1.75]) + sky[..., None] * np.array([.42, .5, .62]))
    out = out / (1 + out * .35)
    im = np.where((Z > -1e8)[..., None], out, .16)
    return (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def show(name, M, yaws=(180, 90, 0), px=520, box=(-.50, .50, -.05, 1.62), tilt=14.0, light=(.75, .5, .55)):
    from PIL import Image
    from crowd2.sew import normals
    V, T, C, m = [], [], [], 0
    for v, q, c in M:
        t = tris(q)
        c = np.asarray(c, float)
        V.append(np.asarray(v, float)); T.append(t + m); C.append(np.broadcast_to(c[:, :3] if c.ndim == 2 else c, (len(v), 3)))
        m += len(v)
    N = np.concatenate([normals(v, t - t.min() if False else tris(q)) for v, t, (_, q, _) in zip(V, T, M)])
    V, T, C = np.concatenate(V), np.concatenate(T), np.concatenate(C)
    im = np.concatenate([view(V, T, C, N, y, px, box, tilt, light) for y in yaws], 1)
    p = f"/root/worlds/out/crowd2/{name}.jpg"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.fromarray(im).save(p + ".tmp", "JPEG", quality=92)
    os.replace(p + ".tmp", p)
    print("PEEK", p, im.shape[1], "x", im.shape[0], flush=True)


if __name__ == "__main__":
    from crowd2 import cast2, form
    for i in sys.argv[1:]:
        d = np.load(f"/root/worlds/cache/crowd2/form_{i}.npz")
        show(f"peek_form_{i}", [(form.pose(form.stand(cast2.CAST[i]), d["V"], d["W"]), d["Q"], (.36, .33, .30))])
