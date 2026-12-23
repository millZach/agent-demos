"""Fast pictures of the movement: shaded capsules on the soil. No Blender. sheet(M, frames, file, ...) and movie(...)"""
import numpy as np, cv2, sys
from motion_lib import *
COL = dict(pelvis=(120, 170, 215), chest=(130, 185, 230), neck=(120, 150, 180), head=(150, 205, 245), thigh=(110, 165, 215), shin=(105, 150, 190), foot=(170, 190, 200), toes=(190, 210, 220), upperarm=(115, 170, 220), forearm=(100, 150, 195), hand=(180, 200, 215))
LIGHT = nrm(np.array([-0.45, 0.35, 0.85]))
def camera(eye, at, fov, W, H):
    f = nrm(np.asarray(at, float) - eye); r = nrm(np.cross(f, [0, 0, 1.])); u = np.cross(r, f); return dict(e=np.asarray(eye, float), R=np.stack([r, u, f]), k=W / 2 / np.tan(np.radians(fov) / 2), W=W, H=H)
def proj(c, p): q = (np.asarray(p) - c["e"]) @ c["R"].T; z = np.maximum(q[..., 2], 1e-3); return np.stack([c["W"] / 2 + c["k"] * q[..., 0] / z, c["H"] / 2 - c["k"] * q[..., 1] / z], -1), q[..., 2]
def ground(img, c, ctr, half=4.0, step=0.25, fine=None):
    x = np.arange(np.floor((ctr[0] - half) / step), np.ceil((ctr[0] + half) / step) + 1) * step; y = np.arange(np.floor((ctr[1] - half) / step), np.ceil((ctr[1] + half) / step) + 1) * step
    X, Y = np.meshgrid(x, y); Z = TR.height(X, Y); P2, D = proj(c, np.stack([X, Y, Z], -1)); nx = TR.normal(X[:-1, :-1] + step / 2, Y[:-1, :-1] + step / 2); sh = 0.35 + 0.75 * np.clip(nx @ LIGHT, 0, 1) ** 2
    Dm = D[:-1, :-1]; o = np.argsort(-Dm.ravel())
    for i in o:
        a, b = divmod(int(i), len(x) - 1)
        if D[a:a + 2, b:b + 2].min() < 0.1: continue
        q = np.array([P2[a, b], P2[a, b + 1], P2[a + 1, b + 1], P2[a + 1, b]])
        if q[:, 0].max() < 0 or q[:, 0].min() > c["W"] or q[:, 1].max() < 0 or q[:, 1].min() > c["H"]: continue
        m = (int(np.floor(x[b])) + int(np.floor(y[a]))) % 2; col = np.array([70, 130, 95] if m else [60, 112, 82]) * sh[a, b]; cv2.fillConvexPoly(img, np.round(q * 16).astype(np.int32), tuple(float(v) for v in col), cv2.LINE_8, 4)
def shadow(img, c, A):
    lay = np.zeros(img.shape[:2], np.uint8)
    for p in BIG:
        for a, b, r in CAPS[p]:
            w = (np.stack([a, b, (a + b) / 2])) @ A[S.INDEX[p], :, :3].T + A[S.INDEX[p], :, 3]; w = w[[0, 2, 1]]; w[:, 2] = TR.height(w[:, 0], w[:, 1]) + 0.004; q, d = proj(c, w)
            if d.min() < 0.1: continue
            cv2.polylines(lay, [np.round(q * 16).astype(np.int32)], False, 255, max(1, int(2 * r * 0.8 * c["k"] / d.mean())), cv2.LINE_8, 4)
    img[lay > 0] = (img[lay > 0] * 0.62).astype(np.uint8)
def body(img, c, A, ear=None, parts=None):
    H, W = img.shape[:2]; zb = np.full((H, W), 1e9, np.float32); L = c["R"] @ LIGHT
    def capsule(wa, wb, r, col):
        a, b = c["R"] @ (wa - c["e"]), c["R"] @ (wb - c["e"])
        if min(a[2], b[2]) < 0.08: return
        q = np.array([[W / 2 + c["k"] * v[0] / v[2], H / 2 - c["k"] * v[1] / v[2]] for v in (a, b)]); m = r * c["k"] / min(a[2], b[2]) * 1.1 + 2
        x0, x1 = int(max(0, q[:, 0].min() - m)), int(min(W, q[:, 0].max() + m)); y0, y1 = int(max(0, q[:, 1].min() - m)), int(min(H, q[:, 1].max() + m))
        if x1 <= x0 or y1 <= y0: return
        gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); rd = np.stack([(gx + 0.5 - W / 2) / c["k"], -(gy + 0.5 - H / 2) / c["k"], np.ones(gx.shape)], -1); rl = np.linalg.norm(rd, axis=-1, keepdims=True); rd = rd / rl
        ba = b - a; oa = -a; bb = ba @ ba; bard = rd @ ba; baoa = ba @ oa; rdoa = rd @ oa; oaoa = oa @ oa
        A_ = bb - bard ** 2; B_ = bb * rdoa - baoa * bard; C_ = bb * oaoa - baoa ** 2 - r * r * bb; h = B_ * B_ - A_ * C_
        with np.errstate(all="ignore"): t = (-B_ - np.sqrt(np.maximum(h, 0))) / A_
        y = baoa + t * bard; ok = (h > 0) & (y > 0) & (y < bb); tt = np.where(ok, t, 1e9)
        for e, yy in ((a, 0), (b, 1)):
            oc = -e; B2 = rd @ oc; h2 = B2 * B2 - (oc @ oc - r * r); t2 = np.where(h2 > 0, -B2 - np.sqrt(np.maximum(h2, 0)), 1e9); tt = np.where(~ok & (t2 < tt), t2, tt)
        hit = tt < 1e8; zz = zb[y0:y1, x0:x1]; hit &= tt < zz
        if not hit.any(): return
        P_ = rd * np.where(hit, tt, 1)[..., None]; s = np.clip(((P_ - a) @ ba) / max(bb, 1e-9), 0, 1); N = (P_ - a - s[..., None] * ba) / r; sh = 0.30 + 0.70 * np.clip(N @ L, 0, 1) + 0.12 * np.clip(-N[..., 2], 0, 1)
        im = img[y0:y1, x0:x1]; im[hit] = np.clip(np.array(col) * sh[hit][:, None], 0, 255); zz[hit] = tt[hit]
    for p in CAPS:
        if parts and p not in parts: continue
        M = A[S.INDEX[p]]; k = p.split("_")[0]; col = COL.get(k, (175, 195, 210))
        if p.endswith("_R") and k not in ("foot",): col = tuple(np.array(col) * [0.75, 0.85, 1.05])
        for a, b, r in CAPS[p]: capsule(M[:, :3] @ a + M[:, 3], M[:, :3] @ b + M[:, 3], r, col)
    M = A[S.INDEX["head"]]; w = lambda v: M[:, :3] @ np.array(v, float) + M[:, 3]
    for k in (1, -1): capsule(w((k * 0.034, 0.088, 0.075)), w((k * 0.034, 0.0881, 0.075)), 0.021, (25, 20, 20))
    if ear is not None:
        for i, k in enumerate((1, -1)):
            sw, li, cu = ear[i]; pt = np.array([k * 0.045, -0.005, 0.125]); a = 0.0; d = np.array([k * 0.13, 0, 1.0]); d /= np.linalg.norm(d); col = (140, 190, 235) if k < 0 else (110, 165, 240)
            for j in range(5): R = rx(np.array(li + cu * j / 5 * 1.0)) ; q = pt + R @ d * 0.049; capsule(w(pt), w(q), 0.017 - 0.002 * j, col); pt = q
            R = rx(np.array(li)) @ rz(np.array(-sw)); o = np.array([k * 0.045, -0.005, 0.125]) + rx(np.array(li)) @ d * 0.06; capsule(w(o), w(o + R @ np.array([0, 0.03, 0])), 0.006, (60, 60, 200))
def frame(M, ear, i, cam, text=None, half=3.0, extra=None):
    img = np.zeros((cam["H"], cam["W"], 3), np.uint8); img[:] = (205, 190, 170); A = M[i]; ground(img, cam, A[S.INDEX["pelvis"], :, 3], half); shadow(img, cam, A)
    if extra: extra(img, cam, i)
    body(img, cam, A, None if ear is None else ear[i])
    if text: cv2.putText(img, text, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (20, 20, 20), 1, cv2.LINE_AA)
    return img
VIEWS = dict(side=(3.2, 0.0, 0.5), back=(0.0, -3.4, 1.7), front=(0.6, 3.2, 0.6), q=(-2.2, -2.4, 1.2), sideL=(-3.2, 0.0, 0.5), qf=(2.0, 2.4, 1.0), top=(0.01, -0.3, 4.0), uq=(2.2, 2.4, 1.6))
def sheet(M, ear, frames, file, view="side", W=300, H=260, cols=8, fov=38, scale=1.0, dz=-0.15, fixed=None, fps=30, half=3.0, extra=None):
    ims = []
    for i in frames:
        c = M[i, S.INDEX["pelvis"], :, 3] if fixed is None else np.asarray(fixed, float); at = c + [0, 0, dz]; ims.append(frame(M, ear, i, camera(at + np.array(VIEWS[view]) * scale, at, fov, W, H), f"{i} {i/fps:.2f}s", half, extra))
    while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(file, np.vstack([np.hstack(ims[r:r + cols]) for r in range(0, len(ims), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
def _one(a): k = a[1]; sheet(_S["M"], _S["ear"], *a[0], **k)
_S = {}
def sheets(M, ear, jobs, W=240, H=200, cols=8, **kw):
    """jobs: (frames, file, view) drawn at the same time"""
    from multiprocessing import get_context
    _S.update(M=M, ear=ear); cv2.setNumThreads(1)
    with get_context("fork").Pool(min(len(jobs), 7)) as p: p.map(_one, [((f, o, v), dict(W=W, H=H, cols=cols, **kw)) for f, o, v in jobs], chunksize=1)
def movie(M, ear, f0, f1, file, view="side", W=640, H=480, fov=40, scale=1.0, dz=-0.1, sm=6):
    import subprocess
    c = M[:, S.INDEX["pelvis"], :, 3]; from scipy.ndimage import gaussian_filter1d; cs = gaussian_filter1d(c, sm, axis=0)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-pix_fmt", "yuv420p", "-crf", "24", file], stdin=subprocess.PIPE)
    for i in range(f0, f1): at = cs[i] + [0, 0, dz]; p.stdin.write(frame(M, ear, i, camera(at + np.array(VIEWS[view]) * scale, at, fov, W, H), f"{i} {i/30:.2f}s").tobytes())
    p.stdin.close(); p.wait()
if __name__ == "__main__":
    f = sys.argv[1]; d = np.load(f); M = d["M"].astype(float); ear = d["ear"]; a, b, s = map(int, sys.argv[2].split(":")); sheet(M, ear, range(a, b, s), sys.argv[4], sys.argv[3], *([] if len(sys.argv) < 6 else [int(sys.argv[5]), int(sys.argv[6])]), cols=int(sys.argv[7]) if len(sys.argv) > 7 else 8, scale=float(sys.argv[8]) if len(sys.argv) > 8 else 1.0)
