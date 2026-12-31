"""Where the spire stands in the picture at a film second: a box in pixels of 1920 x 1080 (left, right, top, bottom), or None."""
import numpy as np
from layout import *


def box(t, edge=14):
    c = flight(t); r, u, f = cam_axes(c); q = 18 / float(c['lens']); a = np.linspace(0, 2 * np.pi, 24, endpoint=False); P = np.concatenate([np.stack([x + R * np.cos(a), y + R * np.sin(a), 0 * a + z], 1) for x, y, R, z in ((-61., 580.5, 35., 151.), (-61., 580.5, 27., 176.), (-61., 579., 21., 200.), (-62., 577., 15., 226.), (-65., 570., 10., 250.), (-70., 559., 5., 287.))]) - np.array(c['pos']); z = P @ f
    if z.min() < 5: return None
    x, y = ((P @ r) / z / q + 1) * 960, (1 - (P @ u) / z / (q * 9 / 16)) * 540; b = [max(0, int(np.floor(x.min() - edge))), min(1920, int(np.ceil(x.max() + edge))), max(0, int(np.floor(y.min() - edge))), min(1080, int(np.ceil(y.max() + edge)))]; return b if b[1] - b[0] > 24 and b[3] - b[2] > 24 else None


def tear_box(T, P, t, path=None, edge=26):
    """The same for the hole that the needle leaves (tear.py). P: all points of the silk. Keeps where its edge and the bunched cloth beside it lie, for tools/paste_hole.py."""
    c = flight(t); r, u, f = cam_axes(c); q = 18 / float(c['lens']); first = T.n * T.n1; e = np.asarray(P[first:], np.float64) - np.array(c['pos']); z = e @ f; x, y = ((e @ r) / z / q + 1) * 960, (1 - (e @ u) / z / (q * 9 / 16)) * 540; at = np.stack([x, y], 1).astype(np.float32); at[z < 5] = np.nan
    k = (np.abs(T.U[T.j]) < 24) & (T.S[T.i] > -9) & (z > 5) & (x > -200) & (x < 2120) & (y > -200) & (y < 1280)
    if k.sum() < 50: return None
    b = [max(0, int(np.floor(x[k].min() - edge))), min(1920, int(np.ceil(x[k].max() + edge))), max(0, int(np.floor(y[k].min() - edge))), min(1080, int(np.ceil(y[k].max() + edge)))]
    if b[1] - b[0] < 24 or b[3] - b[2] < 24: return None
    path and np.savez(path, box=b, at=at, i=T.i.astype(np.int32), j=T.j.astype(np.int32)); return b


BOX = __import__("os").environ.get("BOX")          # a test: only this piece of the picture is drawn, BOX=left,right,top,bottom in points of 1920 x 1080
if BOX: box = lambda t, edge=0: [int(v) for v in BOX.split(",")]


if __name__ == "__main__":
    for k in range(1, 320, 12): b = box((k - 1) / 30); print(k, b, b and f'{(b[1] - b[0]) * (b[3] - b[2]) / 1920 / 1080:.3f} of the picture')
