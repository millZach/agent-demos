"""Speed and acceleration round every join between two parts of the movement -> joins.png, plus a table."""
import numpy as np, cv2, sys
from motion_lib import *
JOINS = [("edge to first step", 3.40, 1.3), ("first step to machine gait", 4.45, .9), ("machine gait to captured run", 8.90, 1.6), ("run to trip", 19.0, .5), ("physics start", 19.025, .25), ("fall to lying", 23.3, .6), ("lying to first push", 28.2, .8), ("second push to seated", 30.1, .9), ("seated to scramble", 39.9, .9), ("scramble to climb", 41.10, .7)]
PTS = dict(pelvis=((0, 0, 0), (60, 60, 200)), chest=((0, 0, .1), (200, 90, 40)), head=((0, 0, .06), (40, 150, 40)), hand_R=((0, 0, -.05), (0, 140, 230)), hand_L=((0, 0, -.05), (190, 60, 190)), foot_R=((0, .05, -.05), (110, 110, 110)), foot_L=((0, .05, -.05), (170, 170, 60)))
def main(M, out):
    X = {p: ap(M[:, S.INDEX[p], :, :3], np.broadcast_to(o, (len(M), 3))) + M[:, S.INDEX[p], :, 3] for p, (o, c) in PTS.items()}; V = {p: np.gradient(x, axis=0) * HZ for p, x in X.items()}; A = {p: np.gradient(v, axis=0) * HZ for p, v in V.items()}
    W, H = 460, 190; ims = []
    for nm, t0, w in JOINS:
        a, b = max(int((t0 - w) * HZ), 2), min(int((t0 + w) * HZ), NT - 3); pics = []
        for q, Y, u in (("speed", V, "m/s"), ("accel", A, "m/s2")):
            im = np.full((H, W, 3), 255, np.uint8); y = {p: np.linalg.norm(v[a:b], axis=1) for p, v in Y.items()}; top = max(max(v.max() for v in y.values()), .5) * 1.08; x = np.linspace(34, W - 6, b - a)
            for g in (0, .5, 1): yy = int(H - 18 - g * (H - 40)); cv2.line(im, (34, yy), (W - 6, yy), (225, 225, 225), 1); cv2.putText(im, f"{g*top:.1f}", (2, yy + 4), 0, .32, (90, 90, 90), 1, cv2.LINE_AA)
            k = int(np.interp((t0 * HZ), [a, b], [34, W - 6])); cv2.line(im, (k, 20), (k, H - 18), (120, 120, 255), 1)
            for p, v in y.items(): cv2.polylines(im, [np.round(np.stack([x, H - 18 - v / top * (H - 40)], -1) * 16).astype(np.int32)], False, PTS[p][1], 1, cv2.LINE_AA, 4)
            cv2.putText(im, f"{nm}: {q} {u}, {a/HZ:.2f} to {b/HZ:.2f} s", (6, 13), 0, .38, (0, 0, 0), 1, cv2.LINE_AA)
            if q == "speed":
                for j, p in enumerate(PTS): cv2.putText(im, p, (40 + 58 * j, H - 5), 0, .32, PTS[p][1], 1, cv2.LINE_AA)
            pics.append(im)
        ims.append(np.vstack(pics)); c = slice(max(int(t0 * HZ) - 3, 1), int(t0 * HZ) + 4); f = slice(a, b)
        jump = {p: float(np.linalg.norm(np.diff(A[p][f], axis=0), axis=1).max()) for p in PTS}; w_ = max(jump, key=jump.get); print(f"{nm:30s} largest change of acceleration in one 1/120 s step {jump[w_]:7.1f} m/s2 ({w_} at {a/HZ + np.linalg.norm(np.diff(A[w_][f], axis=0), axis=1).argmax()/HZ:.2f} s); chest acc max {np.linalg.norm(A['chest'][f],axis=1).max():.1f}")
    while len(ims) % 5: ims.append(np.full_like(ims[0], 255))
    cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + 5]) for i in range(0, len(ims), 5)]))
if __name__ == "__main__": main(np.load("M120.npy").astype(float), "joins.png")
