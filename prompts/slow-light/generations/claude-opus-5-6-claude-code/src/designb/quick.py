"""Fast grey pictures and black outlines of quad meshes, about a second each, without Blender. For judging shape only; the film's own light is in src/look.py.

    im = picture([(V, F)], camera(at, target, mm=50, w=900, h=900))     sun, sky light from 40 directions with real shadows, ground at z = 0
    im = picture(meshes, ortho(centre, toward, height=10, w=900, h=900))
    m  = outline(meshes, cam)                                           black on white
    save("x.jpg", sheet([im, ...], cols=2, names=[...]))"""
import math, pathlib, sys
import cv2, numpy as np, numba as nb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); from sculpt import unit, normals
SUN = np.array([-math.sin(math.radians(25)) * math.cos(math.radians(30)), -math.cos(math.radians(25)) * math.cos(math.radians(30)), .5])       # towards the film's sun, viewer looking along +Y

def camera(at, target, mm=50, w=900, h=900, up=(0, 0, 1)):
    f = unit(np.subtract(target, at)); r = unit(np.cross(f, up)); u = np.cross(r, f); return dict(o=np.asarray(at, float), R=np.stack([r, u, f]), s=mm / 36 * max(w, h), w=w, h=h, flat=False)
def ortho(centre, look, height=10, w=900, h=900, up=(0, 0, 1)):
    """look: direction we look along; height: metres from top to bottom of the picture."""
    f = unit(np.asarray(look, float)); up = (0, 1, 0) if abs(f[2]) > .98 else up; r = unit(np.cross(f, up)); u = np.cross(r, f); return dict(o=np.asarray(centre, float) - f * 60, R=np.stack([r, u, f]), s=h / height, w=w, h=h, flat=True)
def _project(c, V, ss=1):
    Q = (V - c["o"]) @ c["R"].T; W, H, s = c["w"] * ss, c["h"] * ss, c["s"] * ss
    if c["flat"]: return np.column_stack([W / 2 + Q[:, 0] * s, H / 2 - Q[:, 1] * s, 100 - Q[:, 2]])
    z = np.where(Q[:, 2] > .02, Q[:, 2], np.nan); return np.column_stack([W / 2 + Q[:, 0] / z * s, H / 2 - Q[:, 1] / z * s, 1 / z])
@nb.njit(parallel=True, fastmath=True, cache=True)
def _raster(X, T, W, H, full):
    Z = np.zeros((H, W), np.float32); ID = np.full((H, W) if full else (1, 1), -1, np.int32); BC = np.zeros((H, W, 2) if full else (1, 1, 2), np.float32); nb_ = 24
    for q in nb.prange(nb_):
        y0, y1 = q * H // nb_, (q + 1) * H // nb_
        for t in range(len(T)):
            a, b, c = T[t, 0], T[t, 1], T[t, 2]; ay, by, cy = X[a, 1], X[b, 1], X[c, 1]; lo, hi = min(ay, by, cy), max(ay, by, cy)
            if not (hi >= y0 and lo <= y1): continue
            ax, bx, cx = X[a, 0], X[b, 0], X[c, 0]; l, r = min(ax, bx, cx), max(ax, bx, cx)
            if r < 0 or l > W: continue
            A = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(A) < 1e-12: continue
            i0, i1, j0, j1 = max(y0, int(math.ceil(lo - .5))), min(y1 - 1, int(math.floor(hi - .5))), max(0, int(math.ceil(l - .5))), min(W - 1, int(math.floor(r - .5)))
            for i in range(i0, i1 + 1):
                y = i + .5
                for j in range(j0, j1 + 1):
                    x = j + .5; u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / A; v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / A
                    if u < -1e-6 or v < -1e-6 or u + v > 1.000001: continue
                    z = X[a, 2] * (1 - u - v) + X[b, 2] * u + X[c, 2] * v
                    if z > Z[i, j]:
                        Z[i, j] = z
                        if full: ID[i, j] = t; BC[i, j, 0] = u; BC[i, j, 1] = v
    return Z, ID, BC
@nb.njit(parallel=True, fastmath=True, cache=True)
def _light(P, N, col, L, R, o, s, size, M, power, bias, out):
    """Add one directional light with its shadow map to every pixel."""
    H, W = P.shape[:2]
    for i in nb.prange(H):
        for j in range(W):
            if P[i, j, 2] < -9e5: continue
            nl = N[i, j, 0] * L[0] + N[i, j, 1] * L[1] + N[i, j, 2] * L[2]
            if nl <= 0: continue
            x, y, z = P[i, j, 0] + N[i, j, 0] * bias - o[0], P[i, j, 1] + N[i, j, 1] * bias - o[1], P[i, j, 2] + N[i, j, 2] * bias - o[2]
            a, b, d = size / 2 + (R[0, 0] * x + R[0, 1] * y + R[0, 2] * z) * s, size / 2 - (R[1, 0] * x + R[1, 1] * y + R[1, 2] * z) * s, 100 - (R[2, 0] * x + R[2, 1] * y + R[2, 2] * z)
            vis = 0.0
            for p in range(-1, 2):
                for q in range(-1, 2):
                    m, n = int(b + p * .7), int(a + q * .7)
                    if m < 0 or n < 0 or m >= size or n >= size or M[m, n] <= d + bias: vis += 1 / 9
            for c in range(3): out[i, j, c] += col[i, j, c] * power[c] * nl * vis
def _tris(F): return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]).astype(np.int32)
def _join(meshes):
    V, T, N, C = [], [], [], []; n = 0
    for m in meshes: v, f = m[0], m[1]; V.append(v); T.append(_tris(f) + n); N.append(normals(v, f)); c = m[2] if len(m) > 2 else .26; C.append(np.broadcast_to(np.asarray(c, float).reshape(-1, 1) if np.ndim(c) == 1 and len(np.atleast_1d(c)) == len(v) else np.asarray(c, float), (len(v), 3))); n += len(v)
    return np.concatenate(V), np.concatenate(T), np.concatenate(N), np.concatenate(C)
def _dome(n=40):
    k = np.arange(n) + .5; z = k / n; a = k * 2.39996; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
def picture(meshes, cam, sun=SUN, ground=True, ss=2, sky=40, sun_power=2.5, sky_power=.62, film=False, back=(.62, .64, .67), floor=.22, size=1400, fill=0.0, focus=None):
    """film=True: the slow-light sky, bright behind us and nearly black ahead. Otherwise an even sky, which shows form best."""
    V, T, N, C = _join(meshes); cast = T[np.concatenate([np.full(2 * len(m[1]), len(m) < 4 or m[3]) for m in meshes])]; W, H = cam["w"] * ss, cam["h"] * ss; Z, ID, BC = _raster(np.nan_to_num(_project(cam, V, ss), nan=-1e9), T, W, H, True); hit = ID >= 0
    P = np.full((H, W, 3), -1e6); Nn = np.zeros((H, W, 3)); col = np.zeros((H, W, 3)); t = T[ID[hit]]; u, v = BC[hit][:, :1], BC[hit][:, 1:]; w = 1 - u - v; mix = lambda A: A[t[:, 0]] * w + A[t[:, 1]] * u + A[t[:, 2]] * v; P[hit] = mix(V); Nn[hit] = unit(mix(N)); col[hit] = mix(C)
    j, i = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5); R = cam["R"]; a, b = (j - W / 2) / (cam["s"] * ss), (H / 2 - i) / (cam["s"] * ss)
    if cam["flat"]: O = cam["o"] + a[..., None] * R[0] + b[..., None] * R[1]; D = np.broadcast_to(R[2], O.shape)
    else: D = unit(R[2] + a[..., None] * R[0] + b[..., None] * R[1]); O = np.broadcast_to(cam["o"], D.shape)
    if ground:
        with np.errstate(divide="ignore", invalid="ignore"): k = np.where(D[..., 2] < -1e-4, -O[..., 2] / D[..., 2], -1)
        g = ~hit & (k > 0) & (k < 400); P[g] = (O + D * k[..., None])[g]; Nn[g] = (0, 0, 1); col[g] = floor
    out = np.zeros((H, W, 3)); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; rad = np.linalg.norm(hi - lo) / 2; mid, rad = focus or (mid, rad); sun = unit(np.asarray(sun, float)); lights = [(sun, np.array([1.0, .93, .84]) * sun_power, size)]
    for d in _dome(sky):
        s = .5 + .5 * d @ sun; q = np.array([.75, .85, 1.0]) * (max(s, 0) ** 2.2 * 1.9 + .06) if film else np.array([.92, .97, 1.0]); lights.append((d, q * sky_power * 2 / sky, 420))
    for d, p, sz in lights:
        c = ortho(mid, -d, rad * 2.05, sz, sz); M, _, _ = _raster(_project(c, V), cast, sz, sz, False); _light(P, Nn, col, d, c["R"], c["o"], c["s"], sz, M, p, 2.2 * rad * 2.05 / sz if sz < 1000 else .02, out)
    out += col * fill; h, y = np.array(back), np.clip((D[..., 2] + .25) * 1.2, 0, 1)[..., None]; miss = P[..., 2] < -9e5
    out[miss] = (h * (1 - .35 * y))[miss] if not film else (np.array([.012, .016, .03]) * (1 + 0 * y))[miss]
    if ground: f = np.exp(-np.linalg.norm(P[g] - cam["o"], axis=1) / (260 if not cam["flat"] else 1e9))[:, None]; out[g] = out[g] * f + (h if not film else np.array([.03, .035, .05])) * (1 - f)
    out = cv2.resize(out, (cam["w"], cam["h"]), interpolation=cv2.INTER_AREA); x = out * .95; return (np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
def outline(meshes, cam, ss=4):
    V, T, _, _ = _join(meshes); Z, ID, _ = _raster(np.nan_to_num(_project(cam, V, ss), nan=-1e9), T, cam["w"] * ss, cam["h"] * ss, True); m = cv2.resize((ID >= 0).astype(np.float32), (cam["w"], cam["h"]), interpolation=cv2.INTER_AREA); return np.repeat(((1 - m) ** (1 / 1.6) * 255).astype(np.uint8)[..., None], 3, 2)
def label(im, s, at=(10, 24), size=.55, c=(20, 20, 20)):
    im = im.copy(); cv2.putText(im, s, at, cv2.FONT_HERSHEY_SIMPLEX, size, (255, 255, 255), 3, cv2.LINE_AA); cv2.putText(im, s, at, cv2.FONT_HERSHEY_SIMPLEX, size, c, 1, cv2.LINE_AA); return im
def sheet(ims, cols=2, names=None, gap=6):
    ims = [label(i, n) if n else i for i, n in zip(ims, names or [None] * len(ims))]; rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]; out = []
    for r in rows: h = max(i.shape[0] for i in r); out.append(np.concatenate([np.pad(i, ((0, h - i.shape[0]), (0, gap), (0, 0)), constant_values=255) for i in r], 1))
    w = max(o.shape[1] for o in out); return np.concatenate([np.pad(o, ((0, gap), (0, w - o.shape[1]), (0, 0)), constant_values=255) for o in out], 0)
def save(path, im, q=90): p = pathlib.Path(path); p.parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(p), im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q]); print("picture", p, im.shape[1], "x", im.shape[0])
