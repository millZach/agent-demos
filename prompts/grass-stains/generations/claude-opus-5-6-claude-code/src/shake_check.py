"""How much does the phone shake? Pixels at 1920 wide, movement faster than about 1 swing a second, per part of the film.  python src/shake_check.py"""
import numpy as np
from scipy.signal import butter, sosfiltfilt
from scipy.spatial.transform import Rotation as Q
c = np.load("../cache/camera.npz"); R = Q.from_matrix(c["R"]); F = len(c["R"]); f = 1920 * 26 / 36
w = (R[:-1].inv() * R[1:]).as_rotvec(); a = np.cumsum(np.vstack([[0, 0, 0], w]), 0)      # turn about the phone's own axes
h = sosfiltfilt(butter(2, 1.0, "high", fs=30, output="sos"), a, axis=0); p = sosfiltfilt(butter(2, 1.0, "high", fs=30, output="sos"), c["pos"], axis=0)
for n, s, e in (("standing, gust", 0, 110), ("careful steps", 110, 270), ("run starts", 270, 390), ("full run", 390, 540), ("trip and tumble", 540, 690), ("walks up to it", 690, 930), ("knee", 930, 1070), ("eye", 1070, 1170), ("again, pass", 1170, 1300), ("up the hill", 1300, 1440)):
    x = h[s:e]; print(f"{n:16s} up/down {f * x[:, 0].std():5.1f} px  left/right {f * x[:, 1].std():5.1f} px  roll {np.degrees(x[:, 2].std()):4.2f} deg   place {100 * np.linalg.norm(p[s:e].std(0)):4.1f} cm   largest step between frames {f * np.linalg.norm(w[s:e - 1, :2], axis=1).max():5.0f} px")
