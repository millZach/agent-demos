"""Tries several finishes on one raw frame, side by side.  python tests/grades.py out/open.npz look/still/grades.jpg"""
import pathlib, sys, numpy as np, cv2
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "finish"), str(R / "src")]
import finish as F
z = np.load(sys.argv[1]); c = z["rgb"].astype("f4"); W = 1280; q = c.shape[1] // W; h, w = c.shape[0] // q * q, W * q; c = c[:h, :w].reshape(h // q, q, W, q, 3).mean((1, 3)).astype("f4"); T = np.load(R / "tex" / "tone.npz"); print({k: T[k].shape for k in T.files})
lum = lambda c: (c * np.array([.2126, .7152, .0722], "f4")).sum(-1, keepdims=True)
def show(c, ev, sat, con, cool, look="medium", ed=.30, warm=0.0, v=.035):
    c = F.veil(c, v) * F.edge(*c.shape[:2], ed); c = F.grade(c, sat, con, .18, cool)
    if warm: l = lum(c); k = np.clip((l - .12) / .5, 0, 1) * warm; c = c * (1 + k * np.array([.06, .0, -.10], "f4"))
    return F.tone(c.astype("f4"), T[look].astype("f4"), float(T["lo"]), float(T["hi"]), 2.0 ** ev)
rows = [("now", dict(ev=-.05, sat=1.22, con=1.18, cool=.7)), ("softer", dict(ev=.10, sat=1.12, con=1.05, cool=.5, ed=.22)), ("filmic", dict(ev=.18, sat=1.18, con=1.10, cool=1.0, ed=.22, warm=1.0, v=.06)), ("rich", dict(ev=.0, sat=1.30, con=1.26, cool=1.2, ed=.22, warm=1.0, v=.05)), ("bright", dict(ev=.35, sat=1.20, con=1.22, cool=1.0, ed=.2, warm=.6, v=.05)), ("quiet", dict(ev=.05, sat=1.0, con=1.12, cool=.8, ed=.22, v=.05))]
out = []
for n, k in rows: o = (np.clip(show(c, **k), 0, 1) * 255).astype("u1").copy(); cv2.putText(o, n, (12, 700), 0, .9, (255, 255, 255), 2); out.append(o); print(n, o.mean(axis=(0, 1)).round(1))
s = np.concatenate([np.concatenate(out[i:i + 2], 1) for i in range(0, len(out), 2)], 0); pathlib.Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True); print(cv2.imwrite(sys.argv[2], s[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92]), s.shape)
