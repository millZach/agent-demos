"""The two chosen cristae on the slice plane, in nm of the mitochondrion's field (film frame G = (nm - CEN) / 100). J: hook, K: plain edge beside it."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
CEN = np.array([800., 60, 20]); TIP = np.array([432., 60., 34.])          # edge of the hook on the slice plane
CURVE = dict(J=[(-34, 82), (-20, 41), (0, 0), (14, -38), (13, -84), (-22, -122), (-68, -112), (-96, -66), (-104, 0), (-101, 90), (-92, 190), (-85, 280)],     # x, z from the edge backwards; the first two points lie beyond it
             K=[(44, 58), (64, 0), (80, -56), (92, -108), (98, -170), (100, -250), (100, -330)])
def bend(y):
    """how far the sheets have moved towards -x at depth y (nm behind the slice): straight at the slice, then leaning away"""
    y = np.maximum(np.asarray(y, float), 0); k, s = 38., .62; return s * (y - k * (1 - np.exp(-y / k)))
def slope(y): y = np.maximum(np.asarray(y, float), 0); return .62 * (1 - np.exp(-y / 38.))
def dense(nm):
    p = np.array(CURVE[nm], float); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; c = CubicSpline(k, p); t = np.linspace(0, k[-1], 6000); q = c(t); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; tip = s[np.argmin(np.linalg.norm(q - p[2], axis=1))]
    g = np.gradient(q, axis=0); return q, tip - s, g / np.linalg.norm(g, axis=1)[:, None]                                       # points, outline coordinate (positive beyond the edge), direction
def sheet(nm, X, Y, Z):
    q, e, g = dense(nm); d = Y - CEN[1]; x = X - TIP[0] + bend(d); z = Z - TIP[2]; t = cKDTree(q); r, i = t.query(np.stack([x.ravel(), z.ravel()], 1), workers=16); i = i.reshape(x.shape); a, b = x - q[i, 0], z - q[i, 1]
    w = a * g[i, 1] - b * g[i, 0]; E = e[i] - (a * g[i, 0] + b * g[i, 1]); far = r.reshape(x.shape) > 75; return np.where(far, 99., w), E
def box(nm): p = np.array(CURVE[nm], float) + TIP[[0, 2]]; return (p[:, 0].min() - 210, -200, p[:, 1].min() - 60), (p[:, 0].max() + 70, 320, p[:, 1].max() + 60)
def pocket():
    """no other crista in these balls: the free matrix through which we look"""
    r = []
    for y in range(-160, 170, 30):
        x = TIP[0] - bend(y); r += [(x + 4, CEN[1] + y, TIP[2] + 34, 74), (x + 84, CEN[1] + y, TIP[2] + 24, 76), (x - 48, CEN[1] + y, TIP[2] + 20, 40), (x - 40, CEN[1] + y, TIP[2] - 62, 62), (x - 52, CEN[1] + y, TIP[2] - 20, 62)]
    return np.array(r, float)
def ridge(first, pitch, n):
    """points on the edge every pitch nm from `first` nm behind the slice, and the direction of the edge"""
    y = np.linspace(-1, 400, 8000); x = TIP[0] - bend(y); s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; s0 = np.interp(first, y, s); yy = np.interp(s0 + pitch * np.arange(n), s, y); d = np.stack([-slope(yy), np.ones(n), np.zeros(n)], 1)
    return np.stack([TIP[0] - bend(yy), CEN[1] + yy, np.full(n, TIP[2] + 7.)], 1), d / np.linalg.norm(d, axis=1)[:, None]
def off_ridge(p, nm=None):
    """distance from the edges of J and K, for depths near the slice"""
    p = np.asarray(p, float); d = p[:, 1] - CEN[1]; x = p[:, 0] - TIP[0] + bend(d); z = p[:, 2] - TIP[2]; r = np.hypot(x, z)
    if nm is None: r = np.minimum(r, np.hypot(x - 80, z + 56))
    return np.where((d > -60) & (d < 230), r, 1e3)
