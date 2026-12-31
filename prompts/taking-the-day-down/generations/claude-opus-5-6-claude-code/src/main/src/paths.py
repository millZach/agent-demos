"""Where people have walked in the village: packed lanes with the grooves of a sledge, a trail from every door, single tracks across the open snow.
python paths.py      writes data/village_trod.npz: how deep in metres, and how trodden the snow is, every 6 cm"""
import time
import numpy as np, cv2
from scipy.ndimage import gaussian_filter
from layout import *
from noise import fbm
from village import PLAN, LANES, FENCES, lane_dist, rect_dist, PADS

C, AREA = .06, (110., 2316., 240., 186.)          # size of a point; x, y, width, depth of the part of the village in front of the camera


def way(pts, step=.05, soft=1.2):
    """A smooth line through these points, one point every step."""
    p = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.stack([np.interp(np.arange(0, s[-1], step), s, p[:, k]) for k in (0, 1)], 1); n = max(1, int(soft / step)); e = np.vstack([np.repeat(q[:1], n * 3, 0), q, np.repeat(q[-1:], n * 3, 0)]); r = np.stack([gaussian_filter(e[:, k], n, mode='nearest') for k in (0, 1)], 1)[n * 3:-n * 3] if len(q) > 4 else q; return r


def walk(line, g, stride=.68, wide=.13, sway=.10):
    """Prints of one person along a line: x, y, heading, left or right."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; t = np.cumsum(stride * g.uniform(.86, 1.12, max(1, int(s[-1] / stride)))); t = t[t < s[-1] - .1]; d = sway * np.sin(t / g.uniform(3, 6) + g.uniform(0, 6)); x, y = (np.interp(t, s, line[:, k]) for k in (0, 1)); h = np.arctan2(np.interp(t + .2, s, line[:, 1]) - np.interp(t - .2, s, line[:, 1]), np.interp(t + .2, s, line[:, 0]) - np.interp(t - .2, s, line[:, 0])); f = np.where(np.arange(len(t)) % 2, 1, -1)
    o = d + f * wide * g.uniform(.7, 1.25, len(t)); return np.stack([x - np.sin(h) * o, y + np.cos(h) * o, h + f * -.12 + g.normal(0, .07, len(t)), f], 1)


def stamp(P, deep, X0, Y0, N, g, rim=.28):
    """Presses the prints into the snow: a sole, a heel, a little snow pushed up around it."""
    out = np.zeros((N[1], N[0]), np.float32); r = 5; b, a = np.mgrid[-r:r + 1, -r:r + 1] * C
    for (x, y, h, f), dp in zip(P, deep):
        i, j = int((x - X0) / C), int((y - Y0) / C)
        if not (r < i < N[0] - r - 1 and r < j < N[1] - r - 1): continue
        u0, v0 = a - ((x - X0) / C - i - .5) * C, b - ((y - Y0) / C - j - .5) * C; u, v = u0 * np.cos(h) + v0 * np.sin(h), -u0 * np.sin(h) + v0 * np.cos(h); q = np.minimum(np.hypot((u - .05) / .125, v / .062), np.hypot((u + .10) / .062, v / .052)); k = dp * (np.exp(-q**4 * .8) - rim * np.exp(-((q - 1.55) / .42)**2)); w = out[j - r:j + r + 1, i - r:i + r + 1]; out[j - r:j + r + 1, i - r:i + r + 1] = np.where(k > 0, np.maximum(w, k), np.where(w > 0, w, np.minimum(w, k)))
    return out


def door(p, lamps):
    """The spot in front of the steps and the direction one leaves the house. The door of a cottage is left or right of the middle: its lamp hangs .95 m beside it."""
    kind, x, y, face, w, l, seed = p; f = np.radians(face); out = np.array([np.sin(f), np.cos(f)]); side = np.array([-np.cos(f), np.sin(f)]); off = 0.
    if kind == 'cottage': r = lamps[:, :2] - [x, y]; k = np.nonzero((np.abs(r @ out - l / 2 - .22) < .15) & (np.abs(r @ side) < w / 2 + 1) & (np.abs(lamps[:, 3:6]).sum(1) < 1e-6))[0]; assert len(k) == 1, (p, len(k)); off = float(r[k[0]] @ side) - .95
    return np.array([x, y]) + side * off + out * (l / 2 + 1.7), out, side


def main():
    t0 = time.time(); g = np.random.default_rng(77); x0, y0, sx, sy = AREA; d = .3; lamps = np.load(f'{DATA}/village_lights.npz')['lights']; N = (round(sx / C), round(sy / C)); up = lambda a: cv2.resize(a.astype(np.float32), N, interpolation=cv2.INTER_LINEAR); X, Y = np.meshgrid((x0 + (np.arange(round(sx / d)) + .5) * d).astype(np.float32), (y0 + (np.arange(round(sy / d)) + .5) * d).astype(np.float32)); q = lane_dist(X, Y); free = np.min([rect_dist(X, Y, *p[1:]) for p in PADS], 0); lines = [(way(p, .05, 3.), w) for p, w in LANES]; L = np.vstack([l for l, _ in lines]); depth = np.zeros((N[1], N[0]), np.float32); trod = up((1 - ramp_(q, -.55, .25)) * .8)

    def line_mask(ls, wide, soft=1.5): m = np.zeros((N[1], N[0]), np.float32); [cv2.polylines(m, [np.round(np.c_[(l[:, 0] - x0) / C, (l[:, 1] - y0) / C] * 16).astype(np.int32)], False, 1., max(1, int(round(wide / C))), cv2.LINE_AA, 4) for l in ls]; return cv2.GaussianBlur(m, (0, 0), soft)

    # the lanes: hundreds of steps on top of each other, and the runners of a sledge
    P = []
    for l, w in lines:
        for k in range(int(5 + 3 * w)): o = g.uniform(-w * .86, w * .86); t = np.gradient(l, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); e = l + np.c_[-t[:, 1], t[:, 0]] * (o + .35 * np.sin(np.arange(len(l)) * .05 / g.uniform(5, 11) + g.uniform(0, 6)))[:, None]; P.append(walk(e if g.random() < .5 else e[::-1], g))
    P = np.vstack(P); depth = np.maximum(depth, stamp(P, g.uniform(.030, .065, len(P)), x0, y0, N, g, .12)); runs = []
    for l, w in lines[:3]: t = np.gradient(l, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.c_[-t[:, 1], t[:, 0]]; o = .25 * np.sin(np.arange(len(l)) * .05 / 13.); runs += [l + n * (o + s)[:, None] for s in (-.42, .42)]
    r_ = line_mask(runs, .09, .8); depth = depth * (1 - .8 * np.clip(r_, 0, 1)) + .075 * np.clip(r_, 0, 1); n1 = len(P)
    # from every door to the nearest lane
    trails, ends, steps = [], [], []
    for p in PLAN:
        a, out, side = door(p, lamps); ends.append(a); steps.append(a - out * .8); b = L[np.argmin(np.linalg.norm(L - (a + out * 5), axis=1))]; m = a + out * min(3., .4 * np.linalg.norm(b - a)); trails.append(way([a - out * 1.0, a, m, m + (b - m) * .35 + out * g.uniform(.4, 1.3), m + (b - m) * .7 + out * g.uniform(-.5, .8), b], .05, 1.9))
    P = np.vstack([walk(l if k % 2 else l[::-1], g, sway=.16) for l in trails for k in range(4)]); tr = line_mask(trails, .55, 3.); depth = np.maximum(np.maximum(depth, stamp(P, g.uniform(.05, .10, len(P)), x0, y0, N, g, .10)), 0) + .10 * np.clip(tr, 0, 1); trod = np.maximum(trod, .75 * np.clip(tr, 0, 1)); n2 = len(P)
    # single tracks: people who took the short way, deep in fresh snow, and a fox
    who = lambda k: ends[k]; mid = lambda a, b, o: [a, a + (b - a) * .3 + o, a + (b - a) * .7 - o * .4, b]; v_ = lambda *a: np.array(a, float)
    short = [mid(who(1), v_(236.0, 2365.2), v_(1.5, -1.5)), mid(who(2), v_(270., 2380.), v_(3., 1.)), mid(who(15), who(2), v_(-2., 2.)), mid(who(14), who(0), v_(1., -3.)), mid(who(15), v_(262., 2372.), v_(3.5, 0.)), mid(v_(188., 2369.), who(1), v_(0., 2.)), mid(who(3), who(2), v_(0., -2.)), mid(who(5), who(4), v_(1., -2.)), mid(who(1), v_(203., 2331.), v_(3., -3.)), mid(who(2), v_(240., 2322.), v_(-3., 0.)), mid(who(15), v_(255., 2318.), v_(2., 1.))]
    ways = [way(s, .05, 2.) for s in short]; P = np.vstack([walk(w, g, .66, .12, .18) for w in ways] + [walk(w[::-1] + .55, g, .66, .12, .22) for w in ways[::3]]); one = stamp(P, g.uniform(.11, .17, len(P)), x0, y0, N, g, .30); fox = way([(196, 2322), (214, 2333), (222, 2352), (241, 2363), (262, 2349), (290, 2352), (330, 2372)], .05, 2.); F = walk(fox, g, .30, .035, .3); two = cv2.GaussianBlur(stamp(F, np.full(len(F), .07), x0, y0, N, g, .1), (0, 0), .7)
    depth = np.where(np.abs(depth) > .01, depth, one + two); inside = up((free > .35).astype(np.float32)) > .5; depth = np.where(inside, depth, 0); trod = np.where(inside, np.maximum(trod, .5 * np.clip(one / .1, 0, 1)), 0); coarse = cv2.resize(np.maximum(cv2.GaussianBlur(depth, (0, 0), 2.5), 0), (X.shape[1], X.shape[0]), interpolation=cv2.INTER_AREA)
    for q_ in steps: coarse = coarse * np.clip((np.hypot(X - q_[0], Y - q_[1]) - 1.6) / 1.4, 0, 1)          # the stone in front of a door stays under the snow: a corner of it alone looked like a dropped board
    np.savez(f'{DATA}/village_trod.npz', depth=depth.astype(np.float16), trod=(np.clip(trod, 0, 1) * 255).astype(np.uint8), coarse=coarse, area=np.array(AREA), steps=np.array(steps)); print(f'{n1} steps in the lanes, {n2} from the doors, {len(P)} across the snow, {len(F)} of a fox, deepest {depth.max():.2f} m, {time.time()-t0:.1f} s', flush=True)
    import os; cv2.imwrite('out/look/trod.png', np.clip(128 + 700 * depth[::4, ::4][::-1], 0, 255).astype(np.uint8)) if os.path.isdir('out/look') else None


def ramp_(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


if __name__ == '__main__': main()
