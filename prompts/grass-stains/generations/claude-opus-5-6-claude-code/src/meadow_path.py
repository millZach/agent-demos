"""The pressed path from above, without Blender: level of every tuft at a frame. python src/meadow_path.py frame out.jpg"""
import numpy as np, cv2, sys, time, meadow_field as field
C = "/work/grass/cache"; t = time.time(); f = int(sys.argv[1]); L = field.Layer("tuft", (-3, 3, -2, 74), .083, 11, lambda x, y: np.ones_like(x)); fu = field.leg_stamps(C); P = field.Press([C + "/stamps_robot.npy", C + "/stamps_friend.npy"], fu); P.bind(L.x, L.y); l, d, _ = P.now(f, np.arange(L.n)); print(len(P.r), "stamps", len(fu), "from legs", L.n, "tufts", round(time.time() - t, 1), "s")
S = 26; im = np.full((int(6 * S), int(76 * S), 3), 40, np.uint8)
for x, y, a in zip(L.x, L.y, l): cv2.circle(im, (int((y + 2) * S), int((3 - x) * S)), 1, (40, 90 + int(150 * a), 60 + int(190 * a)), -1)
n = im.shape[1] // 2; cv2.imwrite(sys.argv[2], np.concatenate([im[:, :n], np.full((6, n, 3), 255, np.uint8), im[:, n:2 * n]]), [1, 90])
