"""same.py FOLDER PART FRAME...      on the farm: pictures drawn in another way (FOLDER/PART/F.exr) against the final's (out/final/PART/F.exr), both finished. Grain is the same (the seed is the film frame).
Says: mean difference, colour, the largest difference of a field of 32 x 18, how many pixels differ by more than 8 of 255 after a blur of 2 pixels; writes out/same_F.jpg: final, other, difference x 8, and the place with the largest difference at full size."""
import os, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import numpy as np, cv2, finish
d, part = sys.argv[1:3]; cv2.setNumThreads(4)
for f in map(int, sys.argv[3:]):
    a, b = (f"out/final/{part}/{f:04d}.exr", f"{d}/{part}/{f:04d}.exr")
    if not (os.path.exists(a) and os.path.exists(b)): print(f, "MISSING", a if not os.path.exists(a) else b); continue
    a, b = (np.clip(finish.finish(finish.read(q), 60.0, bars=False), 0, 1).astype(np.float32) * 255 for q in (a, b)); e = b - a; s = cv2.GaussianBlur(e, (0, 0), 2); m = np.abs(s).max(2); g = cv2.resize(e, (32, 18), interpolation=cv2.INTER_AREA)
    q = cv2.GaussianBlur(m, (0, 0), 24); y, x = np.unravel_index(q.argmax(), q.shape); x = int(np.clip(x, 320, a.shape[1] - 320)); y = int(np.clip(y, 180, a.shape[0] - 180)); c = np.s_[y - 180:y + 180, x - 320:x + 320]
    print(f"{part} {f}: mean {np.abs(e).mean():.3f}, colour {np.abs(e.mean((0, 1))).max():.3f}, largest field {np.abs(g).max():.2f}, pixels over 8: {100 * (m > 8).mean():.3f} %, over 20: {100 * (m > 20).mean():.4f} %, worst place {x},{y}", flush=True)
    u8 = lambda z: np.clip(z, 0, 255).astype(np.uint8); r = lambda z: cv2.resize(z, (640, 360), interpolation=cv2.INTER_AREA)
    o = np.vstack([np.hstack([r(u8(a)), r(u8(b)), r(u8(m[..., None].repeat(3, 2) * 8))]), np.hstack([u8(a[c]), u8(b[c]), u8(m[c][..., None].repeat(3, 2) * 8)])]); cv2.imwrite(f"out/same_{f}.jpg", o[..., ::-1] if os.environ.get("RGB", "1") == "1" else o, [1, 92])
