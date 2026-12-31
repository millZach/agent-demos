"""Paints the front of the eye: iris and W pupil. ./W -m 2 -t 2 -p src/reef/eye_build.py -> cache/reef/eye_col.png eye_aux.png
Coordinates are angles from the axis: h to the front, v up (radians), the picture spans -1.1..1.1"""
import numpy as np
from PIL import Image

from lib import CACHE, cell, fbm, ss

M = 2048
a = (np.arange(M) + .5) / M * 2.2 - 1.1
H, V = np.meshgrid(a, -a, indexing="xy")
P = np.stack([H, V, 0 * H], -1)
wob = fbm(P, 9, 4, 3)
R, T = np.hypot(H, V), np.arctan2(V, H)
# the W: a band whose middle line goes up at both ends and a little up in the middle
x = np.linspace(-.50, .50, 400)
y = .165 * np.abs(x / .5)**2.4 * 1.05 + .085 * np.exp(-(x / .115)**2) - .075
w = .066 + .070 * ss(.22, .46, np.abs(x)) + .014 * np.exp(-((np.abs(x) - .24) / .10)**2)
w *= np.sqrt(np.clip(1 - (np.abs(x) / .505)**10, 0, 1)) * .8 + .2
d = np.full(H.shape, 9.0)
Hd, Vd = H + .010 * wob, V + .012 * fbm(P + 3, 7, 5, 3)
for i in range(0, 400, 2):
    d = np.minimum(d, np.hypot(Hd - x[i], Vd - y[i]) - w[i])
pupil = ss(.006, -.006, d)
rim = np.exp(-np.clip(d, 0, 9) / .035)
out = R / np.sqrt((np.cos(T) * .86)**2 + (np.sin(T) * .78)**2)
fib = fbm(np.stack([T * 7, np.log(R + .1) * 1.4, 0 * T], -1), 6, 7, 5, .6)
net = cell(P + .01 * wob[..., None], 42, 9)
speck = cell(P, 95, 12)
silver = np.stack([.74 + 0 * H, .74 + 0 * H, .56 + 0 * H], -1)
gold = np.array([.46, .33, .12]); green = np.array([.16, .25, .19]); brown = np.array([.085, .052, .034])
c = silver * (1 + .55 * fib[..., None]) * (.80 + .5 * fbm(P, 4, 3, 3)[..., None])
low = ss(.10, -.25, V)[..., None]
c = c * (1 - .45 * (1 - low)) + low * .14
c = c * (1 - .5 * rim[..., None]) + gold * .5 * rim[..., None]
g = ss(.15, .75, R + .25 * wob)[..., None]
c = c * (1 - .55 * g) + green * .55 * g
up = np.clip(ss(.05, .62, V + .10 * wob) + ss(.70, .98, out + .06 * wob), 0, 1)
dots = ss(.62, .30, net[..., 0] + .25 * (1 - up)) * up
c = c * (1 - .72 * up[..., None]) + brown * .72 * up[..., None]
c = c * (1 - .7 * dots[..., None]) + np.array([.030, .018, .013]) * .7 * dots[..., None]
c *= (1 - .35 * ss(.10, .03, net[..., 1] - net[..., 0]) * (1 - up))[..., None]
c += (ss(.22, .10, speck[..., 0]) * (speck[..., 2] > .72) * (1 - up) * .28)[..., None] * np.array([1, .95, .75])
edge = np.exp(-(np.clip(d, 0, 9) / .010)**2)[..., None] * (1 - pupil[..., None])
c = c * (1 - .75 * edge)
c = np.clip(c, 0.004, .9)
p = pupil[..., None]
c = c * (1 - p) + np.array([.0012, .0012, .0016]) * p
s = np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, None)**(1 / 2.4) - .055)
Image.fromarray((np.clip(s, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{CACHE}/eye_col.png")
h = np.clip(.5 + .28 * fib * (1 - up) + .15 * fbm(P, 30, 8, 3), 0, 1) * (1 - pupil) - .0
Image.fromarray((np.clip(np.stack([h, (1 - pupil) * (1 - up), pupil], -1), 0, 1) * 255).astype(np.uint8)).save(f"{CACHE}/eye_aux.png")
print("eye painted")
