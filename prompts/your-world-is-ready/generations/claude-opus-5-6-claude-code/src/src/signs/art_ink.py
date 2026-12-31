"""The engraving for INK out of parts/ink, and the finished light box. ./W -m 3 -t 2 -p src/signs/art_ink.py"""
import numpy as np

from signs.art_small import ABR, BAR, JOST, LIME, frame_lines, rect
from signs.kit import Art, blur, fbm, lay, lin, load, ss, tubes

q = load("ink")
al = q[..., 3]
k = np.where(al > .5, 1 / np.maximum(al, .5), 0)
tone, line, part = q[..., 0] * k, q[..., 1] * k, q[..., 2] * k
H, W = tone.shape
inside = al > .5
# local density: lines stay about 7 points apart whatever the slope of the number is
gy, gx = np.gradient(line)
same = np.ones_like(inside)
for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1), (2, 0), (0, 2)):
    same &= np.abs(np.roll(np.roll(part, dy, 0), dx, 1) - part) < .02
g = np.hypot(gx, gy)
g = np.where(same & inside, g, 0)
w = (g > 0).astype(np.float32)
g = blur(g, 14) / np.maximum(blur(w, 14), 1e-3)                              # soft
P = 9.0                                                                       # points between lines
lev = np.log2(np.clip(1 / (np.maximum(g, 1e-5) * P), 1e-3, 1e4))
l0 = np.floor(lev)
fr = lev - l0
t = np.clip(tone, 0, 1)
t = np.clip((t - .10) / .78, 0, 1) ** 1.15
n = fbm(H, W, 40, 4, .5, 3) - .5


def lines(freq, dens, off=0.0):
    ph = line * freq + off + n * .10
    d = np.abs((ph % 1) - .5) * 2                                             # 0 in the middle of a line, 1 between
    slope = np.maximum(g * freq * 2, 1e-6)                                    # change of d per point
    return np.clip((dens - d) / slope + .5, 0, 1)


dark = 1 - t
dens = np.clip(dark * 1.12 + .03, 0, 1) * (dark > .06)
A = lines(2.0 ** l0, dens)
B = lines(2.0 ** (l0 + 1), dens)
ink = A * (1 - ss(fr, .35, .65)) + B * ss(fr, .35, .65)
# second set of lines across the first in the dark
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
c = (x * .80 + y * .60 + n * 14) / 8.0
d = np.abs((c % 1) - .5) * 2
cr = np.clip(((dark - .52) * 1.5 - d) / .25 + .5, 0, 1) * (dark > .52)
ink = np.maximum(ink, cr)
ink = np.where(tone < .06, 1.0, ink) * inside
# contour: where the parts end
edge = np.zeros_like(tone)
pa = np.where(inside, part, -1)
for r_, kx in ((1, 1.0), (2, 1.0), (3, .8)):
    for dy, dx in ((r_, 0), (-r_, 0), (0, r_), (0, -r_)):
        edge = np.maximum(edge, (np.abs(np.roll(np.roll(pa, dy, 0), dx, 1) - pa) > .02) * kx)
edge = np.clip(blur(edge.astype(np.float32), 1.0) * 1.3, 0, 1)
ink = np.maximum(ink, edge)
ink = blur(ink.astype(np.float32), .7)

a = Art("ink", "#efe3c8")
X, Y = a.xy
kk = a.W / a.H
a.grad([(0, "#f3e8cf"), (1, "#e6d6b2")])
frame_lines(a, "#17130f", .035, .0065)
frame_lines(a, "#17130f", .050, .0025)
z = np.stack([np.zeros_like(ink)] * 3 + [ink], -1)
p = lay(z, a.W, a.H, a.W * .505, a.H * .375, a.W * .90)
m = np.clip(p[..., 3], 0, 1)
# a little of the ink has not taken on the paper
m = m * (1 - .25 * ss(fbm(a.H, a.W, 9, 2, .5, 5), .70, .9))
a.over("#15110e", m)
a.text("INK", ABR, .228, .5, .902, "#15110e", track=.07)
for x, l1, l2 in ((.180, "TATTOO", "2ND FLOOR"), (.820, "EIGHT ARMS", "NO WAITING")):
    a.text(l1, BAR, .040, x, .800, "#15110e", track=.12, fit=.2)
    a.text(l2, BAR, .040, x, .868, "#8f1a10", track=.12, fit=.2)
    a.over("#15110e", rect(a, x - .085, x + .085, .822, .8245))
a.a = tubes(a.a, 6.5, 4.4, 22, "h", .42, .10, .10, 6)
a.save(peak=.90)
