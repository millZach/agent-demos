"""Hold Still: outline of the trunk's foot while the scar burns open, for the fire simulation.   blender -b --factory-startup -P src_s/hero_rad.py
share/hero_rad.npz: t (seconds), R[t, compass (720), height], z heights, G ground heights on a net x, y"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film, ground, trunk_field as F
t = np.round(np.arange(12.0, 18.91, .1), 3); z = np.arange(-1.2, 11.01, .04); az = np.radians(np.arange(720) * .5); A, Z = np.meshgrid(az, z, indexing="ij"); R = np.empty((len(t), len(az), len(z)), np.float32)
for i, s in enumerate(t):
    P = F.surface(film.year(float(s)), A.ravel().astype(float), Z.ravel().astype(float), .03, at=True, threads=8)[0].reshape(len(az), len(z), 3); R[i] = np.hypot(P[..., 0], P[..., 1])
x, y = np.arange(-8, 8.01, .1), np.arange(-10, 4.01, .1); X, Y = np.meshgrid(x, y, indexing="ij"); G = np.asarray(ground.height(X.ravel(), Y.ravel()), np.float32).reshape(X.shape)
np.savez_compressed("/root/work/holdstill/share/hero_rad.npz", t=t, R=R, z=z, x=x, y=y, G=G); k = 398
print("RAD", R.shape, "foot of the hollow at 199 degrees:", [(float(t[i]), [round(float(R[i, k, j]), 2) for j in (30, 40, 55, 80, 120)]) for i in range(0, len(t), 8)], "ground at the trunk", round(float(ground.height(np.array([-.9]), np.array([-2.7]))[0]), 2), flush=True)
