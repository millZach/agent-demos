"""The film's colour transform (AgX, Medium High Contrast) as a table and turned round: cache/signs/lut.npz. ./W -m 2 -t 4 src/signs/lut.py
fwd[i,j,k] = display colour (sRGB coded) of the scene colour 2**(-10 + 16*i/(N-1)) ...; inv[i,j,k] = scene colour that gives the display colour i/(M-1) ..."""
import os

import bpy
import numpy as np

from common import look
from signs.spec import CACHE

sc = look.fresh()
N, A, B = 65, -10.0, 6.0
v = 2.0 ** np.linspace(A, B, N)
v[0] = 0
r, g, b = np.meshgrid(v, v, v, indexing="ij")
px = np.stack([r, g, b, np.ones_like(r)], -1).reshape(N, N * N, 4).astype(np.float32)
im = bpy.data.images.new("lut", N * N, N, float_buffer=True)
im.colorspace_settings.name = "Linear Rec.709"
im.pixels.foreach_set(px.ravel())
s = sc.render.image_settings
if hasattr(s, "media_type"):
    s.media_type = "IMAGE"
s.file_format, s.color_depth, s.color_mode = "PNG", "16", "RGB"
p = CACHE + "/lut.png"
im.save_render(p, scene=sc)
q = bpy.data.images.load(p)
q.colorspace_settings.name = "Non-Color"
o = np.empty(len(q.pixels), np.float32)
q.pixels.foreach_get(o)
F = o.reshape(N, N * N, q.channels)[..., :3].reshape(N, N, N, 3).astype(np.float64)
os.remove(p)
print("white 1, 3, 8 ->", [np.round(F[int(round((np.log2(x) - A) / (B - A) * (N - 1)))] [int(round((np.log2(x) - A) / (B - A) * (N - 1)))][int(round((np.log2(x) - A) / (B - A) * (N - 1)))], 3) for x in (.18, 1, 4, 8)])


def f(l):                                                                    # l = log2 of the scene colour, trilinear
    u = np.clip((l - A) / (B - A), 0, 1) * (N - 1)
    i = np.minimum(u.astype(int), N - 2)
    w = u - i
    o = 0
    for c in range(8):
        d = np.array([c >> 2 & 1, c >> 1 & 1, c & 1])
        k = np.prod(np.where(d, w, 1 - w), -1)
        j = i + d
        o = o + k[..., None] * F[j[..., 0], j[..., 1], j[..., 2]]
    return o


M = 33
d = np.linspace(0, 1, M)
D = np.stack(np.meshgrid(d, d, d, indexing="ij"), -1).reshape(-1, 3)
x = np.log2(np.maximum(((D + .02) ** 2.2) * 2.2, 2.0 ** -9))
lam = np.full(len(D), .02)
e = f(x) - D
# what counts: brightness most, then each colour. (With equal weights a yellow that the film cannot show came out as mustard.)
Wm = np.array([[1.0, 0, 0], [0, 1.2, 0], [0, 0, .55], [.45, .85, .10]])
c = ((e @ Wm.T) ** 2).sum(-1)
for it in range(90):
    J = np.stack([(f(x + .12 * np.eye(3)[k]) - f(x - .12 * np.eye(3)[k])) / .24 for k in range(3)], -1)
    J = np.einsum("ab,nbc->nac", Wm, J)
    H = np.einsum("nij,nik->njk", J, J) + (lam[:, None] * .05 + 1e-5)[..., None] * np.eye(3)
    s_ = np.linalg.solve(H, -np.einsum("nij,ni->nj", J, e @ Wm.T)[..., None])[..., 0]
    y = np.clip(x + np.clip(s_, -.8, .8), -9.5, 3.6)
    e2 = f(y) - D
    c2 = ((e2 @ Wm.T) ** 2).sum(-1)
    ok = c2 < c
    x = np.where(ok[:, None], y, x)
    e = np.where(ok[:, None], e2, e)
    c = np.where(ok, c2, c)
    lam = np.where(ok, lam * .5, lam * 4).clip(1e-5, 50)
inv = 2.0 ** x
inv[x <= -9.4] = 0
inv = inv.reshape(M, M, M, 3)
print("left over error, middle and worst", np.sqrt(np.median(c)).round(4), np.sqrt(c.max()).round(3))
for n, q in dict(white=(1, 1, 1), white93=(.94, .94, .94), grey=(.5, .5, .5), red=(.9, .06, .06), yellow=(1, .78, .06), orange=(1, .5, .05), blue=(.1, .3, .9), green=(.05, .5, .25), skyblue=(.4, .7, .95)).items():
    j = np.round(np.array(q) * (M - 1)).astype(int)
    print(n, q, "-> scene", inv[tuple(j)].round(3), "-> seen", f(np.log2(np.maximum(inv[tuple(j)], 1e-6))[None])[0].round(2))
np.savez_compressed(CACHE + "/lut.npz", fwd=F.astype(np.float32), inv=inv.astype(np.float32))
