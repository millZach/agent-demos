"""painted: BLOTTS LINIMENT, an advertisement of the 1940s on a brick wall, over an even older one. ./W -m 3 -t 2 -p src/signs/art_painted.py
painted.png = colour of the wall (not a light), painted_lamps.png = light of its four old lamps on top (0 to 1, surface.py makes it 6 times as strong)."""
import numpy as np
from PIL import Image

from signs.art_small import ABR, ANT, BAR, PLAYI, rect
from signs.fx import blur, fbm, ss
from signs.kit import Art, faults, lin, note, save, seen

a = Art("painted")
W, H = a.W, a.H
ppm = W / 11.0
X, Y = a.xy
r = np.random.default_rng(1947)
x, y = np.meshgrid((np.arange(W) + .5) / ppm, (np.arange(H) + .5) / ppm)                   # metres
# ------------------------------------------------ wall: every sixth course shows the ends of the bricks
ch, L = .0752, .2150
wav = (fbm(H, W, 700, 3, .5, 3) - .5) * .020
c = np.floor((y + wav) / ch).astype(int)
fy = (y + wav) / ch - c
head = c % 6 == 5
l = np.where(head, L / 2, L)
bx = x / l + np.where(c % 2 == 0, 0, .5) + (r.random(400)[c] - .5) * .06
b = np.floor(bx).astype(int)
fx = bx - b
one = lambda k: r.random((400, 260), dtype=np.float32)[np.clip(c, 0, 399), np.clip(b, 0, 259)]      # noqa: E731  one number per brick
n1, n2, n3 = one(1), one(2), one(3)
rough = fbm(H, W, 22, 4, .6, 5)
j = np.minimum(np.minimum(fx, 1 - fx) * l, np.minimum(fy, 1 - fy) * ch) * 1000                       # millimetres from the edge of the brick
joint = 1 - ss(j + (rough - .5) * 5, 3.2, 7.0)
big, mid, fine = fbm(H, W, 900, 6, .55, 7), fbm(H, W, 160, 6, .6, 8), fbm(H, W, 7, 3, .6, 9)
brick = lin("#7d4231") * (1 - n1[..., None]) + lin("#5b2c22") * n1[..., None]
brick = np.where((n2 > .93)[..., None], lin("#3c2523"), brick)
wall = brick * (.70 + .55 * fine + .15 * (rough - .5))[..., None]
wall = wall * (1 - joint[..., None]) + lin("#8d8173") * (.55 + .5 * fine)[..., None] * joint[..., None]
new = ((x > 7.7) & (x < 8.9) & (y > 6.9 + .0) & (y < 8.35))                                           # a window that was bricked up later: bricks without any paint
# ------------------------------------------------ the picture
a.a[:] = lin("#2c4a3e")
a.over("#d9c79a", rect(a, .035, .965, .035, .965))
a.over("#27443a", rect(a, .050, .950, .050, .950))
a.over("#a8301f", rect(a, .050, .950, .395, .600))
a.text("BLOTTS", ABR, .200, .5, .325, "#ecdcae", fit=.82, track=.02)
a.text("LINIMENT", ANT, .125, .5, .5615, "#f0e2b8", fit=.80, track=.06)
a.text("for man, horse & furniture", PLAYI, .042, .5, .690, "#e8d7a6", fit=.80)
a.text("RUB IT IN", ANT, .098, .30, .855, "#e5b24a", fit=.44, track=.03)
a.text("ALL DRUGGISTS", BAR, .034, .30, .920, "#e8d7a6", track=.12, fit=.44)
bot = np.zeros((H, W), np.float32)                                                                    # the bottle, painted with a wide brush
q = Y - .665
k = W / H
cx = .765 * k
half = np.where(q < .035, .030, np.where(q < .075, .024, .024 + .062 * ss(q, .075, .115)))
bot = np.clip((half - np.abs(X - cx)) * H / 2 + .5, 0, 1) * ss(q, .0, .003) * (1 - ss(q, .272, .276))
a.over("#c98a2e", bot)
a.over("#e9c873", bot * np.exp(-((X - cx + .055) / .008) ** 2) * (q > .11) * .8)
a.over("#1f2d28", bot * (q < .035))
a.over("#efe3bd", bot * (np.abs(q - .185) < .040))
a.text("No. 9", ABR, .026, .765, .863, "#a8301f", on=True)
pic = a.a
# ------------------------------------------------ eighty years: faded, washed off the joints first, flaked, an older advertisement comes through
o = Art("painted", "#000000")
o.text("5\u00a2", ABR, .46, .30, .80, "#ffffff", on=True)
o.text("SOAP", ANT, .20, .70, .60, "#ffffff", on=True, rot=0)
ghost = blur(o.a[..., 0], 2) * ss(mid, .36, .62)
g_ = pic.mean(-1, keepdims=True)
pic = (pic * .62 + g_ * .38) * .92 + lin("#b9ab90") * .10
pic = pic * (1 - .30 * ghost[..., None]) + lin("#cdbf9f") * .30 * ghost[..., None]
wear = .52 * big + .30 * mid + .10 * n3 + .16 * fine + .10 * (Y > .80) * ss(Y, .80, 1.0)               # high = gone
keep = 1 - ss(wear, .555, .635)
keep = keep * (1 - joint * (.50 + .45 * ss(mid, .35, .6)))
keep = keep * (.70 + .30 * fine) * (1 - .25 * n2) * np.where(n3 > .965, .15, 1)
keep = np.where(new, 0, keep)
col = wall * (1 - keep[..., None]) + pic * (.80 + .3 * fine)[..., None] * keep[..., None]
streak = fbm(H, W, 90, 5, .6, 21, (14, .35))
soot = ss(streak, .50, .78) * (1 - .55 * Y) * .62 + .35 * np.exp(-Y / .05) + .25 * ss(big, .6, .9)
col = col * (1 - soot[..., None] * .75)
lime = ss(fbm(H, W, 60, 5, .6, 23, (10, .5)), .66, .84) * ss(Y, .25, .6) * .35                         # white bloom that rain draws out of the joints
col = col * (1 - lime[..., None]) + lin("#a99f8e") * lime[..., None]
edge = np.where(new, 0, blur(new.astype(np.float32), 8)) * .5
col = col * (1 - edge[..., None] * .5)
relief = blur(joint, 1.2)
col = col * (1 - .55 * np.clip(np.roll(relief, 2, 0) - relief, -.3, 1))[..., None]                       # lamps stand above: the lower side of every joint is lit, the upper one dark
col = np.clip(col, .004, .8)
# ------------------------------------------------ four lamps on arms over the upper edge, one of them weak
E = np.zeros((H, W), np.float32)
for i, (lx, p) in enumerate(((1.5, 1.0), (4.15, .95), (6.85, .30), (9.5, 1.05))):
    dx, dy, dz = x - lx, y + .55, 1.9
    d2 = dx * dx + dy * dy + dz * dz
    beam = np.clip((dy * .80 + dz * .60) / np.sqrt(d2), 0, 1) ** 2                                     # the shade throws the light down and to the wall
    E += p * dz * beam / d2 ** 1.1
E = E / np.percentile(E, 99.5)
E = np.clip(E, 0, 1) ** .62 * (.94 + .12 * fine)
save("painted_lamps", np.clip(E[..., None] * np.array([1.0, .74, .44], np.float32), 0, 1), gain=0)
save("painted", col, gain=0)
note("texts", "painted", dict(ratio=W / H, inner=a.inner, boxes=a.boxes))
print("\n".join(faults("painted")) or "no text faults", flush=True)
light = col * E[..., None] * np.array([1.0, .74, .44]) * 6.0 + col * .05
note("means", "painted", [float(v) for v in light.mean((0, 1))])
print("mean", light.mean((0, 1)).round(3))
s = max(1, W // 1280)
v = seen(blur(light, .6)[::s, ::s])
Image.fromarray(np.uint8(np.clip(v, 0, 1) * 255 + .5)).save("/root/worlds/out/signs/a_painted.jpg", quality=93)
