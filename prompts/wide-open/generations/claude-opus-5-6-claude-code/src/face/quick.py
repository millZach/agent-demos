"""Pictures of a head in seconds, on the processor, without a graphics card: plain light, no shadows. For judging form, expression and where hairs lie.
  py/bin/python face/quick.py us cup calm,grin [size] [tag] [clay]      -> look/face/quick_<who><tag>.jpg    views: cup front q34 side seat low"""
import math, os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face", f"{HERE}/src"]
import numpy as np
from numba import njit
from PIL import Image
import acting


@njit(fastmath=True, cache=True)
def tris(P, N, C, F, img, zb):
    h, w = zb.shape
    for f in F:
        for a, b, c in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
            if P[a, 2] < .02 or P[b, 2] < .02 or P[c, 2] < .02:
                continue
            x0, y0, x1, y1, x2, y2 = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]; A = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if A == 0:
                continue
            for j in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
                for i in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                    u = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / A; v = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / A
                    if u < 0 or v < 0 or u + v > 1:
                        continue
                    z = P[a, 2] * (1 - u - v) + P[b, 2] * u + P[c, 2] * v
                    if z < zb[j, i]:
                        zb[j, i] = z
                        for k in range(3):
                            img[j, i, k] = (N[a] * C[a, k] * (1 - u - v) + N[b] * C[b, k] * u + N[c] * C[c, k] * v)


@njit(fastmath=True, cache=True)
def lines(P, S, C, img, zb, alpha):
    h, w = zb.shape
    for q in range(P.shape[0]):
        for i in range(P.shape[1] - 1):
            a, b = P[q, i], P[q, i + 1]
            if a[2] < .02 or b[2] < .02:
                continue
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
            if n > 400:
                continue
            for k in range(n):
                t = k / n; x, y, z = int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), a[2] + (b[2] - a[2]) * t
                if 0 <= x < w and 0 <= y < h and z < zb[y, x] + .0004:
                    for c in range(3):
                        img[y, x, c] = img[y, x, c] * (1 - alpha) + C[c] * S[q, i] * alpha


def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.zeros_like(V)
    for i in range(4):
        for k in range(3):
            N[:, k] += np.bincount(F[:, i], n[:, k], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def camera(view):
    """camera place, three axes (right, up, forward) and field of view, in head space (m)"""
    if view == "cup":
        p = np.array([0, .232, -.016]); r, u, f = np.array([-1., 0, 0]), np.array([0, 0, 1.]), np.array([0, -1., 0]); return p, r, u, f, 70
    y, q, d, fov, at = dict(front=(0, 0, 1.15, 16, (0, 0, -.02)), q34=(40, 0, 1.15, 16, (0, -.02, -.02)), side=(88, 0, 1.2, 18, (0, -.05, -.02)), low=(20, -35, 1.1, 17, (0, -.01, -.03)), seat=(12, 4, 1.05, 34, (0, 0, -.06)), mouth=(10, 0, .5, 9, (0, .02, -.066)), eye=(5, 0, .5, 8, (.031, 0, 0)))[view]; y, q = math.radians(y), math.radians(q); d = d * np.array([math.sin(y) * math.cos(q), math.cos(y) * math.cos(q), math.sin(q)]); f = -d / np.linalg.norm(d); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); return np.array(at) + d, r, np.cross(r, f), f, fov


def main():
    who, views, faces = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(","); w = int(sys.argv[4]) if len(sys.argv) > 4 else 960; h = w * 9 // 16 if "cup" in views else w * 3 // 4; tag = sys.argv[5] if len(sys.argv) > 5 else ""; clay = "clay" in sys.argv; D = np.load(f"{HERE}/out/face/{who}{os.environ.get('OUT_AS', '')}.npz"); names = [str(x) for x in D["keys"]]; V0 = D["skin_v"].astype(float) / 1000; K = D["skin_k"]; F = D["skin_f"].astype(np.int64); hinge = D["hinge"] / 1000
    import ast, re
    FACES = eval(re.search(r"FACES = (dict\(.*\))", open(f"{HERE}/face/shots.py").read()).group(1))
    if os.path.exists(f"{HERE}/face/_faces.py"):                       # faces to try: FACES.update(name=dict(...))
        exec(open(f"{HERE}/face/_faces.py").read(), dict(FACES=FACES))
    if clay:
        col = np.full((len(V0), 3), .55)
    else:
        im = np.asarray(Image.open(f"{HERE}/out/face/{who}_colour.png").convert("RGB")).astype(float) / 255; fu = np.zeros((len(V0), 2)); fu[F.ravel()] = D["skin_uv"].reshape(-1, 2)[:F.size]; n = im.shape[0]; col = im[np.clip(((1 - fu[:, 1]) * n).astype(int), 0, n - 1), np.clip((fu[:, 0] * n).astype(int), 0, n - 1)] ** 2.2
    out = []
    for f in faces:
        v = FACES[f] if f in FACES else acting.face(who, float(f)); V = V0 + sum(v[k] * K[names.index(k)].astype(float) for k in v if k in names) / 1000; N = normals(V, F); j = math.radians(10 * v.get("jaw", 0)); c, s = math.cos(j), math.sin(j)
        for view in views:
            p, r, u, fw, fov = camera(view)
            if view == "cup" and f not in FACES:
                TI = np.linalg.inv(acting.tip(float(f))); p = TI[:3, :3] @ p + TI[:3, 3]; r, u, fw = TI[:3, :3] @ r, TI[:3, :3] @ u, TI[:3, :3] @ fw
            B = np.stack([r, u, fw]); L = np.array([[.5, .6, .8], [-.8, .3, .4]]) if view != "cup" else np.array([[.55, .8, -.45], [-.7, .5, .3]]); L = L / np.linalg.norm(L, axis=1)[:, None]; k = w / 2 / math.tan(math.radians(fov) / 2)
            proj = lambda q: (lambda e: np.stack([w / 2 + k * e[..., 0] / np.maximum(e[..., 2], .02), h / 2 - k * e[..., 1] / np.maximum(e[..., 2], .02), e[..., 2]], -1))((q - p) @ B.T); shade = lambda N: .16 + .75 * np.clip(N @ L[0], 0, 1) + .35 * np.clip(N @ L[1], 0, 1) + .12 * np.clip(N @ -fw, 0, 1)
            img = np.zeros((h, w, 3)) + (.05 if clay else .02); zb = np.full((h, w), 9.); tris(proj(V), shade(N), col, F, img, zb)
            for q in D.files:
                if (q.startswith("m_") or q in ("shirt_v",)) and q.endswith("_v"):
                    v1 = D[q].astype(float) / 1000
                    if q.startswith("m_low"):
                        e = v1 - hinge; v1 = np.stack([v1[:, 0], hinge[1] + e[:, 1] * c + e[:, 2] * s, hinge[2] - e[:, 1] * s + e[:, 2] * c], 1)
                    f1 = D[q[:-1] + "f"].astype(np.int64); cc = (.75, .7, .6) if "teeth" in q else (.7, .65, .55) if "shirt" in q else (.5, .15, .13); tris(proj(v1), shade(normals(v1, f1)), np.tile(cc, (len(v1), 1)), f1, img, zb)
            for i in range(2):
                o = D["eyes"][i] / 1000; b = D["ball_v"].astype(float) / 1000; rad = np.hypot(b[:, 0], b[:, 2]); cc = np.where((rad[:, None] < .0022) & (b[:, 1:2] > 0), .01, np.where((rad[:, None] < .0058) & (b[:, 1:2] > 0), [.045, .018, .008], [.7, .67, .63])); tris(proj(b + o), shade(normals(b, D["ball_f"].astype(np.int64))), cc, D["ball_f"].astype(np.int64), img, zb)
            if "bald" not in sys.argv:
                for kind, cc, al in (("beard", (.20, .13, .08), .6), ("hair", (.075, .045, .028) if who == "us" else (.13, .09, .06), .5), ("brows", (.03, .018, .012), .5), ("lashes", (.01, .008, .006), .7)):
                    if f"h_{kind}_p" in D.files:
                        P = D[f"h_{kind}_p"].astype(float) / 1000; at = D[f"h_{kind}_i"]; P = P + (V[at] - V0[at])[:, None]; T = np.diff(P, axis=1); T /= np.maximum(np.linalg.norm(T, axis=-1, keepdims=True), 1e-9); S = .35 + 1.5 * np.sqrt(np.clip(1 - (T @ L[0]) ** 2, 0, 1)) ** 6 + .3 * np.sqrt(np.clip(1 - (T @ L[1]) ** 2, 0, 1)) ** 6; lines(proj(P), S, np.array(cc), img, zb, al)
            out.append(Image.fromarray((np.clip(img * 1.25, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)))
    n = min(len(out), 3 if len(out) != 4 else 2); r = (len(out) + n - 1) // n; S = Image.new("RGB", (w * n, h * r)); [S.paste(q, (i % n * w, i // n * h)) for i, q in enumerate(out)]; S.save(f"{HERE}/look/face/quick_{who}{tag}.jpg", quality=92)


if __name__ == "__main__":
    main()
