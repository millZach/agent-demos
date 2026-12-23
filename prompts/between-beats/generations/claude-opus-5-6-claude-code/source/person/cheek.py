"""person/out/cheek.npz for the skin builder: the smooth cheek round the target in view space.  py/bin/python person/cheek.py"""
import numpy as np, pose, ictface
from scipy.ndimage import gaussian_filter
from scipy.interpolate import CloughTocher2DInterpolator
v = pose.she(); T = pose.tri(); N = pose.normals(v, T); front = np.zeros(len(v), bool); front[np.unique(T[(N[T].mean(1)[:, 2] > .05)])] = True
m = front & (np.abs(v[:, 0]) < 6.5) & (np.abs(v[:, 1]) < 6.5); m[9409:] = False
g = np.arange(-40, 40.01, .5); X, Y = np.meshgrid(g, g); f = CloughTocher2DInterpolator(v[m, :2] * 10, v[m, 2] * 10); Z = f(X, Y); k = np.isfinite(Z); print("known", k.mean())
from scipy.interpolate import NearestNDInterpolator
Z = np.where(k, Z, NearestNDInterpolator(v[m, :2] * 10, v[m, 2] * 10)(X, Y)); r = np.hypot(X, Y); s = gaussian_filter(Z, 3.0); w = np.clip((34 - r) / 8, 0, 1); Z = Z * (1 - w) + s * w     # the scan's own small facets are ironed out where the skin patch lies
import os, tex
neutral = ictface.mix(pose.ids(), {}).astype(float); from scipy.interpolate import LinearNDInterpolator as LI, NearestNDInterpolator as NN
Q = LI(v[m, :2] * 10, neutral[m])(X, Y); bad = ~np.isfinite(Q[..., 0]); Q[bad] = NN(v[m, :2] * 10, neutral[m])(X, Y)[bad]
C = tex.paint(Q.reshape(-1, 3).astype(np.float32), None, neutral, False)[0].reshape(*Z.shape, 3); np.save(f"{ictface.HERE}/out/cheek_colour.npy", C); print("mean colour within 25 mm", C[r < 25].mean(0))
col = np.broadcast_to(np.array([.56, .335, .245], np.float32), (*Z.shape, 3)).copy()
if os.path.exists(f"{ictface.HERE}/out/cheek_colour.npy"):
    col = np.load(f"{ictface.HERE}/out/cheek_colour.npy")
i = len(g) // 2; gy, gx = np.gradient(Z, .5); print("z at target (mm)", Z[i, i], "slope", gx[i, i], gy[i, i], "range within 25 mm", Z[r < 25].min(), Z[r < 25].max())
np.savez(f"{ictface.HERE}/out/cheek.npz", x=g, y=g, z=Z.astype(np.float32), known=k, albedo=col, note="z[row=y, col=x], mm, view space. albedo linear RGB of the skin without freckles",
         sss_radius_mm=np.array([1.55, .52, .26]), sss_weight=1.0, sss_anisotropy=.8, ior=1.4, roughness=.46, specular=.5, wet_roughness=.12, up=pose.UP)
