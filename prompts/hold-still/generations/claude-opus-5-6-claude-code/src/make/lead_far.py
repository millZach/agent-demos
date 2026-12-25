"""once: the mountains and the valley around the tree from the Copernicus 30 m model, as one round mesh that gets coarser with distance -> share/far.npz
rings from 900 m to 170 km; heights in metres above the tree's foot, with the curve of the Earth and the bending of light"""
import numpy as np, tifffile, math; from scipy.ndimage import map_coordinates, gaussian_filter
D = "/root/work/holdstill/dl/"; z0 = float(np.load("/root/work/holdstill/share/ground.npz")["z0"]); lon0, lat0 = -118.7514183, 36.5817090; T = {}
for n, la, lo in (("cop", 36, -119), ("cop120", 36, -120), ("cop121", 36, -121), ("cop37", 37, -119)): T[(la, lo)] = tifffile.imread(D + n + ".tif").astype(np.float32); print(n, T[(la, lo)].shape)
az = np.radians(np.arange(0, 360, .1)); r = [900.]
while r[-1] < 170000: r.append(r[-1] * 1.0075 + 6)
r = np.array(r); A, Q = np.meshgrid(az, r); X, Y = np.sin(A) * Q, np.cos(A) * Q; lat = lat0 + Y / 110980.; lon = lon0 + X / (math.cos(math.radians(lat0)) * 111320.); Z = np.zeros_like(X); have = np.zeros(X.shape, bool)
for (la, lo), a in T.items():
    m = (lat >= la) & (lat < la + 1) & (lon >= lo) & (lon < lo + 1); h, w = a.shape
    if m.any(): Z[m] = map_coordinates(a, [(la + 1 - lat[m]) * h - .5, (lon[m] - lo) * w - .5], order=1, mode="nearest"); have |= m
Z = np.where(have, Z, 60.); Z = Z - z0 - Q ** 2 / (2 * 6371000. / .87); np.savez("/root/work/holdstill/share/far.npz", X=X.astype(np.float32), Y=Y.astype(np.float32), Z=Z.astype(np.float32), have=have, height=(Z + z0 + Q ** 2 / (2 * 6371000. / .87)).astype(np.float32)); print(X.shape, "rings", len(r), "covered", have.mean())
e = np.degrees(np.arctan2(Z - 76, Q)); i = e.argmax(0)
for c in range(0, 360, 15): j = c * 10; print(c, round(float(e[i[j], j]), 1), "deg at", round(r[i[j]] / 1000, 1), "km", end=" | ")
