"""A stand-in for motion.npz: the robot as a stiff figure on the right path at the right speeds. Only for testing the camera."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton as S, terrain
from scipy.interpolate import PchipInterpolator as P
t = np.arange(1440) / 30; y = P([0, 3.9, 9, 12, 15, 17, 19, 20.5, 22.6, 39.9, 41.6, 43, 48], [.45, .5, 7.2, 19.5, 36.5, 48.5, 60, 66.5, 69.6, 69.6, 68.3, 64.5, 47.5])(t); x = P([0, 9, 19, 22.6, 39.9, 41.6, 44, 48], [.35, .3, .55, .8, .8, 1.15, 1.6, 1.6])(t)
h = P([0, 19, 20, 22.6, 28, 30.5, 40, 41, 48], [.80, .74, .5, .15, .15, .22, .25, .72, .74])(t); M = np.zeros((1440, len(S.PARTS), 3, 4), "f4"); tz = terrain.height(x, y)
for i in range(1440):
    a = np.pi if t[i] > 22 else 0; R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); M[i] = S.fk(np.array([x[i], y[i], tz[i] + h[i]]), {"pelvis": R})
np.savez(sys.argv[1], M=M, ear=np.zeros((1440, 2, 3), "f4"), iris=np.full((1440, 2), .5, "f4"), gaze=np.zeros((1440, 2), "f4"))
