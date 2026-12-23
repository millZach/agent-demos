"""How bright the whole picture is over time, and whether it ever steps. Two folders of finished pictures above one another (the second may hold only every second picture).
  python take/bright.py out/prev2/png out/mv1/png look/take/bright.jpg
Brightness: middle of all points as light (not as numbers of the file), in per cent of white. Step: how much it changes from one picture to the next, in per cent of what it was; the film's own movement gives slow waves, a fault gives a single spike."""
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
cv2.setNumThreads(1)
def one(f):
    x = cv2.imread(str(f), cv2.IMREAD_REDUCED_COLOR_4).astype("f4") / 255; y = np.where(x < .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4) @ np.array([.0722, .7152, .2126], "f4"); h, w = y.shape; return int(f.stem), float(y.mean()) * 100, float(np.median(y)) * 100, [float(y[a * h // 2:(a + 1) * h // 2, b * w // 2:(b + 1) * w // 2].mean()) * 100 for a in range(2) for b in range(2)]
def read(d):
    with ProcessPoolExecutor(24) as ex: r = sorted(ex.map(one, sorted(pathlib.Path(d).glob("[0-9]*.png")), chunksize=4))
    return np.array([(n - 1) / 30 for n, *_ in r]), np.array([v for _, v, *_ in r]), np.array([q for *_, q in r])
if __name__ == "__main__":
    X = [(d, *read(d)) for d in sys.argv[1:-1] if any(pathlib.Path(d).glob("[0-9]*.png"))]; W, H = 2400, 900; im = np.full((H, W, 3), 255, "u1"); x = lambda t: int(90 + t * (W - 120) / 25); top = max(v.max() for _, _, v, _ in X) * 1.1; cols = ((60, 60, 230), (190, 110, 0), (40, 140, 40))
    for y0, h, name in ((50, 380, "brightness of the whole picture, per cent of white"), (490, 360, "change within a fifteenth of a second, per cent")):
        cv2.putText(im, name, (90, y0 - 10), 0, .8, (0, 0, 0), 2, cv2.LINE_AA); [(cv2.line(im, (x(s), y0), (x(s), y0 + h), (215, 215, 215) if s % 5 else (150, 150, 150), 1), cv2.putText(im, str(s), (x(s) - 8, y0 + h + 24), 0, .6, (90, 90, 90), 1, cv2.LINE_AA)) for s in range(26)]
    for (d, t, v, q), c in zip(X, cols):
        even = np.isclose((t * 15) % 1, 0, atol=.02) | np.isclose((t * 15) % 1, 1, atol=.02); T, V, Q = t[even], v[even], q[even]; near = np.diff(T) < .08; s = np.where(near, 100 * np.diff(V) / V[:-1], 0); sq = np.where(near[:, None], 100 * np.diff(Q, axis=0) / Q[:-1], 0); bend = np.zeros(len(s)); bend[1:-1] = np.abs(s[1:-1] - (s[:-2] + s[2:]) / 2)
        print(f"{d}: {len(t)} pictures, brightness {v.min():.1f} to {v.max():.1f} per cent; middle change {np.median(np.abs(s)):.2f} per cent, largest {np.abs(s).max():.1f} at {T[1:][np.abs(s).argmax()]:.2f} s")
        for i in np.argsort(-bend)[:8]: print(f"   sudden: {T[i + 1]:5.2f} s  {V[i]:.2f} -> {V[i + 1]:.2f} ({s[i]:+.1f} %, before {s[max(i - 1, 0)]:+.1f}, after {s[min(i + 1, len(s) - 1)]:+.1f}); quarters {np.round(sq[i], 1)}")
        cv2.polylines(im, [np.array([(x(a), int(430 - b / top * 380)) for a, b in zip(T, V)], "i4")], False, c, 3, cv2.LINE_AA); cv2.polylines(im, [np.array([(x(a), int(670 - np.clip(b, -12, 12) * 15)) for a, b in zip(T[1:], s)], "i4")], False, c, 2, cv2.LINE_AA)
    cv2.putText(im, "red: " + X[0][0] + ("   blue: " + X[1][0] if len(X) > 1 else ""), (1500, 30), 0, .7, (0, 0, 0), 2, cv2.LINE_AA); cv2.imwrite(sys.argv[-1], im, [1, 90])
