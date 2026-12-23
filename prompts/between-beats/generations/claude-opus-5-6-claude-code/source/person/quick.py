"""Clay contact sheets without a graphics card (own small rasterizer), for choosing the face.
py/bin/python person/quick.py modes 0 10 | rand SEED SIZE w0 w1 .. | files name"""
import sys; sys.path[:0] = ["/root/work/beats/person"]
import numpy as np, numba as nb, cv2, ictface


def tris(lo, hi):
    return np.array([[f[0], f[i], f[i + 1]] for f in ictface.faces(lo, hi) for i in range(1, len(f) - 1)], np.int32)


T = np.vstack([tris(0, 11144), tris(21496, 24692), tris(25304, 26384)]); TM = np.concatenate([np.zeros(len(tris(0, 11144)), int), np.ones(len(tris(21496, 24692)), int), np.full(len(tris(25304, 26384)), 2)])


@nb.njit(cache=False)
def raster(P, N, T, TM, H, W, L):
    z = np.full((H, W), -1e9, np.float32); im = np.full((H, W, 3), .06, np.float32); al = ((.55, .42, .36), (.35, .32, .3), (.03, .025, .02))
    for t in range(len(T)):
        a, b, c = P[T[t, 0]], P[T[t, 1]], P[T[t, 2]]; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9:
            continue
        for y in range(max(0, int(min(a[1], b[1], c[1]))), min(H, int(max(a[1], b[1], c[1])) + 2)):
            for x in range(max(0, int(min(a[0], b[0], c[0]))), min(W, int(max(a[0], b[0], c[0])) + 2)):
                u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d
                if u < 0 or v < 0 or u + v > 1:
                    continue
                q = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
                if q > z[y, x]:
                    z[y, x] = q; n = N[T[t, 0]] * (1 - u - v) + N[T[t, 1]] * u + N[T[t, 2]] * v; n = n / (np.sqrt((n * n).sum()) + 1e-9); k = max(0, (n * L).sum() * .85 + .15); f = .16 + .06 * n[1]
                    h = L + np.array([0, 0, 1.]); h = h / np.sqrt((h * h).sum()); s = .12 * max(0, (n * h).sum()) ** 24
                    for i in range(3):
                        im[y, x, i] = al[TM[t]][i] * (k * 1.1 + f) + s
    return im


L = np.array([-.80, .42, .43]); L /= np.linalg.norm(L)


def head(v, yaw=0, pitch=0, size=420, w=30.):
    v = (v - np.array([0, -1.5, 2.])).astype(float); y, p = np.radians(yaw), np.radians(pitch); R = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]]) @ np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]]); v = v @ R.T
    n = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); N = np.zeros_like(v)
    for i in range(3):
        np.add.at(N, T[:, i], n)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; H = int(size * 1.2); W = size; k = W / w * 110 / (110 - v[:, 2]); P = np.stack([W / 2 + v[:, 0] * k, H / 2 - v[:, 1] * k, v[:, 2]], 1)
    im = raster(P, N, T, TM, H, W, L); return (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]


def head2(v, w, H=560, far=212.5):
    """view space picture, w cm wide"""
    v = np.asarray(v, float); n = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); N = np.zeros_like(v)
    for i in range(3):
        np.add.at(N, T[:, i], n)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; W = H * 16 // 9; k = W / w * far / (far - v[:, 2]); P = np.stack([W / 2 + v[:, 0] * k, H / 2 - v[:, 1] * k, v[:, 2]], 1); im = raster(P, N, T, TM, H, W, L)
    im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1].copy(); cv2.drawMarker(im, (W // 2, H // 2), (0, 0, 255), cv2.MARKER_CROSS, 12, 1); return im


def sheet(rows, path):
    im = np.vstack([np.hstack(r) for r in rows]); cv2.imwrite(path, im, [cv2.IMWRITE_JPEG_QUALITY, 90]); print(path, im.shape)


def label(im, s):
    im = im.copy(); cv2.putText(im, s, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1, cv2.LINE_AA); return im


if __name__ == "__main__":
    A = sys.argv[1:]; D = "/root/work/beats/look/person/"
    import os; os.makedirs(D, exist_ok=True)
    if A[0] == "modes":
        a, b = int(A[1]), int(A[2]); rows = []
        for k in (-1.7, 1.7):
            for yaw in (0, 60):
                rows.append([label(head(ictface.mix(np.eye(100)[i] * k), yaw, size=230, w=27), f"{i} {k:+}") for i in range(a, b)])
        sheet(rows, D + f"q_modes{a}.jpg")
    if A[0] == "rand":
        bias = np.array([float(x) for x in A[3:]]); rows = [[], [], [], []]
        for i in range(12):
            w = np.random.default_rng(int(A[1]) + i).normal(size=100) * float(A[2]); w[:len(bias)] += bias; v = ictface.mix(w); r = i // 6 * 2
            rows[r].append(label(head(v, 0, size=300, w=27), str(int(A[1]) + i))); rows[r + 1].append(head(v, 40, size=300, w=27))
        sheet(rows, D + f"q_rand{A[1]}.jpg")
