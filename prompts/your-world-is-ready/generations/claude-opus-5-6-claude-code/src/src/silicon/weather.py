"""Where clouds grow over the big chip, how high, and where thin veils lie. A function of the place only.
Works with numpy and with torch (xp = either). python3 weather.py draws the map without a card."""
import numpy as np

LAYOUT = 11                                      # another number, another day
WIND = 24.0                                      # degrees from +X
TABLE = np.random.default_rng(12).random((512, 512, 3)).astype(np.float32)


def whole(xp, x):
    x = xp.floor(x)
    return (x.long() if hasattr(x, "long") else x.astype(np.int64)) % 512


def sm(xp, x, a, b):
    x = xp.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def soft(xp, P, X, Y, c, k=0):
    u, w = X / c + 37.3 * k, Y / c + 11.7 * k
    f, g = u - xp.floor(u), w - xp.floor(w)
    f, g = f * f * f * (f * (f * 6 - 15) + 10), g * g * g * (g * (g * 6 - 15) + 10)
    i, j = whole(xp, u), whole(xp, w)
    t = P[..., k % 3]
    return (t[i, j] * (1 - f) + t[(i + 1) % 512, j] * f) * (1 - g) + (t[i, (j + 1) % 512] * (1 - f) + t[(i + 1) % 512, (j + 1) % 512] * f) * g


def heap(xp, P, X, Y, c):
    """round heads: 1 in the middle of a cell, 0 in the creases"""
    u, w = X / c, Y / c
    i, j = xp.floor(u), xp.floor(w)
    m = u * 0 + 9.0
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = P[whole(xp, i + a), whole(xp, j + b)]
            m = xp.minimum(m, (i + a + q[..., 0] - u) ** 2 + (j + b + q[..., 1] - w) ** 2)
    return xp.clip(1 - xp.sqrt(m), 0, 1)


def plan(xp, P, X, Y):
    """X, Y in widths of the chip -> wind coordinates, mass 0..1, height of the cloud over its floor, veil 0..1"""
    ca, sa = np.cos(np.radians(WIND)), np.sin(np.radians(WIND))
    A, B = X * ca + Y * sa + 5, -X * sa + Y * ca + 5                          # only positive numbers
    s = lambda a, b, c, k=0: soft(xp, P, a, b, c, k)
    o = LAYOUT * 1.37
    wild = .55 * s(A * .8 + o, B + o, .20, 1) + .32 * s(A * .7 + o, B + o, .085, 2) + .13 * s(A, B, .03, 3)
    bend = .030 * (s(A, B, .22, 4) - .5) + .010 * (s(A, B, .06, 5) - .5)
    street = .5 + .5 * xp.cos(2 * np.pi * (B + bend) / .040)
    grow = sm(xp, wild, .47, .62)
    # clear land from the middle to the lower right, so that the plan of the chip leads the eye
    clear = xp.exp(-(((X - .14) / .17) ** 2 + ((Y + .13) / .16) ** 2))
    grow = grow * (1 - .85 * clear)
    cov = grow * (.27 + .24 * street ** 1.3) + .23 * sm(xp, wild, .37, .49) * street ** 2 * (1 - grow) * (1 - .6 * clear)
    calm = 1 - .94 * xp.exp(-((X ** 2 + Y ** 2) / .030 ** 2))                 # the middle stays open
    over = xp.maximum(xp.abs(X) - .497, xp.abs(Y) - .447)
    end = 1 - sm(xp, over, -.030, -.004)                                      # nothing beyond the edge
    # a few places where everything grows together and high; between them wide flat fields and thin veils
    tower = sm(xp, .6 * s(A * .9 + o, B + 2 * o, .105, 4) + .4 * s(A + o, B + 3 * o, .046, 8), .55, .74) * grow
    cov = (cov + .17 * tower) * calm * end
    # one mass of cloud: heads on heads, drawn out a little along the wind
    wx, wy = s(A, B, .009, 6) - .5, s(A, B, .009, 7) - .5
    U, W = A / 1.25 + .0030 * wx, B + .0030 * wy
    big = (.50 - .22 * tower) * s(U, W, .017, 1) + .22 * tower * s(U, W, .034, 2) + .32 * s(U, W, .0080, 2) + .18 * s(U, W, .0038, 3)
    hp = .38 * heap(xp, P, U, W, .0092) + .29 * heap(xp, P, U + .3, W, .0047) + .20 * heap(xp, P, U, W + .3, .0024) + .13 * heap(xp, P, U + .7, W, .0012)
    m = .90 * (big - .5) + .5 + .66 * (hp - .47)
    c = xp.clip(cov, .05, 1)
    mass = xp.clip((m - (1 - cov)) / c, 0, 1) * (cov > .03)
    ve = .5 * s(A * .45, B, .050, 6) + .3 * s(A * .5, B * 1.3, .018, 7) + .2 * s(A * .6, B * 1.6, .007, 8)
    veil = sm(xp, ve, .53, .82) * sm(xp, wild, .37, .54) * calm * end * (1 - .7 * clear)
    # flat fields: wide, low, with cells like scales, thin towards their rim
    f = .52 * s(A * .55 + o, B + 4 * o, .085, 7) + .30 * s(A * .6, B + o, .030, 3) + .18 * s(U * .8, W, .0085, 4)
    sheet = sm(xp, f, .585, .73) * sm(xp, wild, .40, .54) * (1 - xp.exp(-(X ** 2 + Y ** 2) / .10 ** 2)) * end * (1 - clear) * (1 - .8 * tower)
    # its scales lie in long rolls across it, of very different width
    bent = B + .30 * A + .017 * s(A, B, .024, 3) + .007 * s(A, B, .008, 4)
    roll = .5 + .5 * xp.cos(2 * np.pi * bent / .0115)
    fade = s(A * .7, B, .030, 6)
    scale = .30 * roll * (.35 + 1.0 * fade) + .30 * heap(xp, P, U * .8, W + .5, .0088) + .28 * heap(xp, P, U * .9 + .2, W, .0046) + .12 * heap(xp, P, U + .4, W, .0024)
    return A, B, mass, tower, veil, sheet, scale


def shape(xp, P, X, Y, vc):
    """height of the clouds over their flat floor, out of their own width: all half balls that fit into the footprint, pressed flat
    except where towers grow. X, Y = a regular grid with step vc. -> height, 1 / cos of its slope, size 0..1 (0 = a shred)"""
    A, B, mass, tower, veil, sheet, scale = plan(xp, P, X, Y)
    foot = mass > .09
    R = int(.0085 / vc)
    inf = float((R + 1) ** 2)
    d = xp.where(foot, foot * 0 + inf, foot * 0 + 0.0)
    for ax in (0, 1):                                                         # distance to the rim, squared; one direction after the other
        d0, d = d, d + 0
        for i in range(1, R + 1):
            d = xp.minimum(d, xp.minimum(xp.roll(d0, i, ax), xp.roll(d0, -i, ax)) + i * i)
    for ax in (0, 1):                                                         # the half balls
        d0, d = d, d + 0
        for i in range(1, R + 1):
            d = xp.maximum(d, xp.maximum(xp.roll(d0, i, ax), xp.roll(d0, -i, ax)) - i * i)
    r = xp.sqrt(xp.clip(d, 0, None)) * vc * (mass > .05)
    gain = .70 + .55 * soft(xp, P, A, B, .0065, 5)                            # some heads rise higher than others
    top = .0019 + .0011 * soft(xp, P, A, B, .05, 6) + .0056 * tower ** 1.3
    h = top * xp.tanh(r * gain / top)
    size = sm(xp, r, .0007, .0034)
    cell = sm(xp, scale + .30 * sheet, .40, .80)                              # near the rim only single scales are left
    low = .0026 * cell * (.35 + .65 * sheet) * (sheet > .01)
    size = xp.where(low > h, (.08 + .50 * sheet) * cell, size)
    h = xp.maximum(h, low)
    gx = (xp.roll(h, -1, 0) - xp.roll(h, 1, 0)) / (2 * vc)
    gy = (xp.roll(h, -1, 1) - xp.roll(h, 1, 1)) / (2 * vc)
    return h, xp.sqrt(1 + xp.clip(gx * gx + gy * gy, 0, 9)), size


if __name__ == "__main__":
    import sys
    from PIL import Image
    v = float(sys.argv[2]) if len(sys.argv) > 2 else .0008
    x0, x1, y0, y1 = (float(k) for k in sys.argv[3].split(",")) if len(sys.argv) > 3 else (-.5, .5, -.45, .45)
    X, Y = np.meshgrid(np.arange(x0, x1, v, np.float32), np.arange(y1, y0, -v, np.float32))
    h, steep, size = shape(np, TABLE, X, Y, v)
    veil = plan(np, TABLE, X, Y)[4]
    print("cover", round(float((h > 0).mean()), 3), "highest", h.max(), "part of shreds", round(float((size[h > 0] < .3).mean()), 3))
    gy, gx = np.gradient(h, v)
    light = np.clip(.62 + .30 * gx - .22 * gy, .15, 1) * (.35 + .65 * size) * (h > 0)
    Image.fromarray((np.maximum(light, veil * .22) * 255).astype(np.uint8)).save(sys.argv[1], quality=92)
