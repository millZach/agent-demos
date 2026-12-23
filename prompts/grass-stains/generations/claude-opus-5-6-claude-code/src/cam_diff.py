"""Where does a new camera differ from the one in use?  python src/cam_diff.py <new folder>"""
import numpy as np, sys
a, b = np.load("../cache/camera.npz"), np.load(sys.argv[1] + "camera.npz")
for n in a.files:
    d = np.abs(a[n].astype(float) - b[n].astype(float)).reshape(len(a[n]), -1).max(1); w = np.where(d > 0)[0]; print(f"{n:8s} first change at frame {w[0] if len(w) else '-'}; before 1200: {d[:1200].max():.1e}, before 1272: {d[:1272].max():.1e}, largest {d.max():.3f}")
s, t = np.load("../cache/stamps_friend.npy"), np.load(sys.argv[1] + "stamps_friend.npy"); print("footprints", s.shape, t.shape, np.abs(s - t).max() if s.shape == t.shape else "differ")
f = -b["R"][:, :, 2]; w = np.degrees(np.arccos(np.clip((f[1:] * f[:-1]).sum(1), -1, 1))) * 30; print("turn after 42.6 s, deg/s, every half second:", w[1278::15].round(1))
