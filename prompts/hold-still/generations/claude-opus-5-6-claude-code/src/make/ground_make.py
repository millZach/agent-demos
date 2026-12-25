"""once: the ground from the USGS 1 m model (2022 laser scan) and the far mountains from the Copernicus 30 m model -> share/ground.npz"""
import numpy as np, tifffile, os, math
D = "/root/work/holdstill/dl/"; X0, Y0 = 343308.9, 4049899.35          # centre of the trunk as measured in the laser scan (a clean ring 5.55 m wide at 16 m up), UTM 11 north
def tif(p):
    with tifffile.TiffFile(p) as t:
        g = t.pages[0].tags; sx, sy = g[33550].value[:2]; i, j, _, x, y, _ = g[33922].value; return t.pages[0].asarray(), x - i * sx, y + j * sy, sx
R = 1400; a = np.full((2 * R + 1, 2 * R + 1), np.nan, np.float32); gx = np.arange(-R, R + 1)
for f in ("dem405.tif", "dem406.tif"):
    z, x, y, s = tif(D + f); c = np.round((X0 + gx - x) / s - .5).astype(int); r = np.round((y - (Y0 + gx)) / s - .5).astype(int); C, W = np.meshgrid(c, r); ok = (C >= 0) & (C < z.shape[1]) & (W >= 0) & (W < z.shape[0]); v = np.where(ok, z[np.clip(W, 0, z.shape[0] - 1), np.clip(C, 0, z.shape[1] - 1)], np.nan); v[v < 0] = np.nan; a = np.where(np.isnan(a), v, a); print(f, x, y, s, z.shape, ok.mean())
print("holes", np.isnan(a).mean()); a = np.where(np.isnan(a), np.nanmean(a), a)
from scipy.ndimage import map_coordinates
h = lambda x, y: map_coordinates(a, [np.atleast_1d(np.asarray(y, float)) + R, np.atleast_1d(np.asarray(x, float)) + R], order=1)
t = np.radians(np.arange(0, 360, 5)); z0 = float(h(6 * np.sin(t), 6 * np.cos(t)).mean()); print("sea level height at the tree", z0)
for r in (6, 10, 15, 20, 30, 60): print(r, "m:", " ".join(f"{az}:{h(r*math.sin(math.radians(az)), r*math.cos(math.radians(az)))[0] - z0:+.1f}" for az in range(0, 360, 45)), "| 35:", round(float(h(r*math.sin(math.radians(35)), r*math.cos(math.radians(35)))[0]) - z0, 2), "155:", round(float(h(r*math.sin(math.radians(155)), r*math.cos(math.radians(155)))[0]) - z0, 2))
# far mountains, 30 m model: longitude and latitude to local metres (flat map plus the curve of the Earth with refraction)
p = D + "cop.tif"
with tifffile.TiffFile(p) as q: g = q.pages[0].tags; sx, sy = g[33550].value[:2]; tp = g[33922].value; Z = q.pages[0].asarray()
lon0, lat0 = -118.751528, 36.58167; k = 2; Z = Z[::k, ::k]; lon = tp[3] + (np.arange(Z.shape[1]) * k + .5) * sx; lat = tp[4] - (np.arange(Z.shape[0]) * k + .5) * sy
fx = (lon - lon0) * math.cos(math.radians(lat0)) * 111320.; fy = (lat - lat0) * 110980.; xx, yy = np.meshgrid(fx, fy); d2 = xx ** 2 + yy ** 2; F = Z - z0 - d2 / (2 * 6371000. / .87); print("far", Z.shape, F.max(), "at", xx.flat[F.argmax()], yy.flat[F.argmax()])
np.savez_compressed("/root/work/holdstill/share/ground.npz", near=(a - z0).astype(np.float32), R=R, z0=z0, far=F.astype(np.float32), fx=fx, fy=fy)
eye = 74.; best = []
for az in range(0, 360, 10):
    r = np.arange(300, 60000, 60.); px, py = r * math.sin(math.radians(az)), r * math.cos(math.radians(az)); u = np.interp(px, fx, np.arange(len(fx)), left=-1, right=-1); v = np.interp(-py, -fy, np.arange(len(fy)), left=-1, right=-1); g = (u >= 0) & (v >= 0); zz = np.where(g, map_coordinates(F, [np.maximum(v, 0), np.maximum(u, 0)], order=1), -9e3); e = np.degrees(np.arctan2(zz - eye, r)); i = e.argmax(); best.append(f"{az}:{e[i]:.1f}@{r[i]/1000:.1f}km")
print("skyline from the top of the tree (compass:degrees above level@distance)", " ".join(best))
