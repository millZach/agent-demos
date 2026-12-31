"""The wall from far away (21.4 to 23.4 s), put together from the small linear pictures of the rooms (bake.py). No Blender: torch on the card.
    ./W -m 4 -t 4 -p src/wall/far.py 21.5:1280x720:w215 22.3:1280x720:w223[:ss=3,blur=12,exr,rule=city,near=11,odd=.5]
    ./W -m 4 -t 4 -p src/wall/far.py film=21.2:23.97:30:960x540:12     many pictures (a seventh word "plain": without the table of even.py): raw/move1/wall/f#####.jpg (12 = moments in the open shutter). Between 21.2 and 21.45 s it goes over from the pictures of Blender (raw/move1real/wall)
    ./W -m 4 -t 4 -p src/wall/far.py same=22.0       is a picture the same, whatever was drawn before it?
JPG to out/wall (look of the film through cache/wall/look_lut.npz), EXR (linear) to raw/wall.

What happens, for every point of the picture:
  1. ray through the camera of the film (with its lean from 21.75 s on) onto the front plane of the wall -> room (i, j), place in its cell
  2. the room's picture is taken from the two nearest directions across and the two nearest up and down; the depth in the cards shifts them to the right direction (parallax)
  3. life: every room was drawn at a few seconds (MOMENTS); the two around t are mixed. Every room has its own delay in them. Then common/rooms.light() says which rooms are on
  4. from 22.0 to 23.1 s the colours of the rooms turn into the colours of the rule and the rooms become brighter and simpler: grains of light, as the chip draws them
  5. light of lit neighbours on the copper between the rooms, a trace of glow round the light"""
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, "/root/worlds/src")
from common import film, rooms                                      # noqa: E402
from common.card import card                                        # noqa: E402
from wall import rooms_city, scene, tint                            # noqa: E402
from wall.exr import exr                                            # noqa: E402

ROOT = "/root/worlds"
CW, CH = 384, 218
ASPECT = rooms.PITCH[1] / rooms.PITCH[0]
VA, VB = (-.44, 0, .44), (-.26, 0, .26)
MOMENTS = (21.3, 21.5, 21.7, 21.9, 22.3)                             # as in bake.py
NM = len(MOMENTS)
LEVELS = [(218, 384), (110, 192), (56, 96), (28, 48), (14, 24), (7, 12)]


def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- the look of the film
_lut = {}


def tone(a):
    """the look of the film: linear torch picture [h, w, 3] -> 0..1 as in the JPGs of common/look"""
    if not _lut:
        z = np.load(f"{ROOT}/cache/wall/look_lut.npz")
        _lut["T"] = torch.tensor(z["T"], device=a.device).permute(3, 0, 1, 2)[None]
        _lut["r"] = float(z["lo"]), float(z["hi"])
    lo, hi = _lut["r"]
    x = (torch.log2(a.clamp(min=2 ** lo)) - lo) / (hi - lo) * 2 - 1
    g = x.flip(-1)[None, None]                                      # grid_sample wants the last axis first
    return F.grid_sample(_lut["T"], g, mode="bilinear", padding_mode="border", align_corners=True)[0, :, 0].permute(1, 2, 0)


# ---------------------------------------------------------------- cards
class Cards:
    def __init__(self, dev):
        self.kinds, self.K, self.M, self.S = scene.plan_far()
        mid = self.K.shape[0] // 2, self.K.shape[1] // 2
        pad = ((320, 320), (290, 290))                              # after 23.6 s more is in the picture than was planned: the plan again, from the other side
        self.K, self.M, self.S = (np.pad(a, pad, "wrap") for a in (self.K, self.M, self.S))
        self.K[self.K < 0] = 0
        self.K[mid[0] + pad[0][0], mid[1] + pad[1][0]] = -1         # there is only one reef
        n, S = len(self.kinds), scene.SEEDS
        self.n, missing = n * S + 1, []
        self.lev = [torch.zeros((self.n * NM * 9, *l, 4), device=dev, dtype=torch.half) for l in LEVELS]
        reef = np.zeros((9, CH, CW, 4), np.float32)
        reef[..., :3] = self.reef()
        for c in range(self.n):
            for q, t in enumerate(MOMENTS):
                if c < n * S:
                    name, s, st = self.kinds[c // S], c % S, f"m{round(t * 100)}"
                    f = next((f for f in (f"{name}_{s}_{st}", f"{name}_0_{st}", f"{name}_{s}_{'a' if t < 21.75 else 'b'}", f"{name}_{s}_a") if os.path.exists(f"{ROOT}/cache/wall/cards/{f}.npz")), None)
                    if f != f"{name}_{s}_{st}":
                        missing.append(f"{name}_{s}_{st}")
                    if f is None:
                        continue
                    z = np.load(f"{ROOT}/cache/wall/cards/{f}.npz")
                    P, T, A = z["P"].astype(np.float32), z["T"], np.zeros_like(reef)
                    if "f" in z.files:                              # brightness factor of today instead of the one it was drawn with
                        P[..., :3] *= scene.factor(name, s) / float(z["f"])
                    for v in range(9):                              # place in the 3 x 3 field of directions
                        a, b = VA[v % 3], VB[v // 3]
                        e = int(np.argmin(np.hypot(T[:, 0] - a, T[:, 1] - b)))
                        A[v, ..., :P.shape[-1]] = P[e]
                else:
                    A = reef
                x = torch.tensor(A).to(dev).permute(0, 3, 1, 2)
                k = (c * NM + q) * 9
                for L, l in zip(self.lev, LEVELS):
                    L[k:k + 9] = (F.adaptive_avg_pool2d(x, l) if l != (CH, CW) else x).permute(0, 2, 3, 1).half()
        if missing:
            print("cards missing (neighbours used):", " ".join(missing), flush=True)
        self.mean = self.lev[2][..., :3].float().mean((1, 2))        # [cards, 3]
        self.reefs = self.even = None
        self.lights = None                                          # table() of tint.py on the card: every repeated room in its own light

    @staticmethod
    def reef():
        """what stands in the reef's opening: the newest picture of the reef from 18.75 s, only for looking"""
        from PIL import Image
        if os.path.exists(f"{ROOT}/cache/wall/reef_1875.npy"):
            return np.load(f"{ROOT}/cache/wall/reef_1875.npy")
        f = scene.reef_picture()
        if f is None:
            return np.zeros((CH, CW, 3))
        a = np.asarray(Image.open(f).convert("RGB").resize((CW, CH), Image.LANCZOS), float) / 255
        return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) * 1.0

    def living(self, to, n):
        """the living reef of this picture on its card, so that it does not freeze when the cards take over (raw/<round>/reef/cards.npz from reef_cards.py, until 21.75 s; after that the last one stays)"""
        f = f"{ROOT}/raw/{to}/reef/cards.npz"
        if self.reefs is None:
            self.reefs = dict(np.load(f)) if to and os.path.exists(f) else {}
            print("LIVING REEF:", len(self.reefs), "pictures" if self.reefs else "pictures, the still of 18.75 s stays (reef_cards.py makes them)", flush=True)
        have = [int(k[1:]) for k in self.reefs if k[0] == "f" and int(k[1:]) <= n]
        if not have:
            return
        m = max(have)                                               # the picture of this moment, or the last one there is
        a = torch.tensor(self.reefs[f"f{m}"].astype(np.float32), device=self.lev[0].device).permute(2, 0, 1)[None]
        h, w = a.shape[2:]
        per = float(self.reefs["W"]) / film.view("room", m / film.FPS)      # points of that picture for one place, middle of copper to middle of copper
        x, y = torch.meshgrid(((torch.arange(CW, device=a.device) + .5) / CW - .5) * per / w * 2, ((torch.arange(CH, device=a.device) + .5) / CH - .5) * per * ASPECT / h * 2, indexing="xy")
        x = F.grid_sample(a, torch.stack([x, y], -1)[None], mode="bicubic", padding_mode="border", align_corners=False).clamp(min=0)
        for L, l in zip(self.lev, LEVELS):
            L[(self.n - 1) * NM * 9:, ..., :3] = (F.adaptive_avg_pool2d(x, l) if l != (CH, CW) else x).permute(0, 2, 3, 1).half()
        self.mean[(self.n - 1) * NM * 9:] = x.mean((0, 2, 3)).to(self.mean)

    def deep(self, l, n, u, v):
        """depth at the nearest point of the card, never mixed: between a body and the wall behind it there is nothing"""
        T = self.lev[l]
        h, w = T.shape[1:3]
        return T.view(-1, 4)[(n * h + (v * h).long().clamp(0, h - 1)) * w + (u * w).long().clamp(0, w - 1), 3].float()

    def take(self, l, n, u, v, ch=slice(0, 3)):
        """bilinear: level, number of card, u to the right 0..1, v down 0..1"""
        T = self.lev[l]
        h, w = T.shape[1:3]
        x, y = (u * w - .5).clamp(0, w - 1.001), (v * h - .5).clamp(0, h - 1.001)
        x0, y0 = x.floor(), y.floor()
        fx, fy = (x - x0)[..., None], (y - y0)[..., None]
        base = (n * h + y0.long()) * w + x0.long()
        T = T.view(-1, 4)
        g = lambda o: T[base + o][..., ch].float()
        return (g(0) * (1 - fx) + g(1) * fx) * (1 - fy) + (g(w) * (1 - fx) + g(w + 1) * fx) * fy


def hit(C, l, c, u, v, ta, tb, a, b, steps):
    """where a ray that enters the room at (u, v) meets what card c shows (drawn from direction a, b, 60 m away): place on the card, and how surely the card sees that point (0..1).
    Walks into the depth in steps until it is behind something, then halves the last step"""
    px, pz = rooms.PITCH

    def at(y):
        k = y / (60 + y)
        X, Z = u - .5 - ta * y / px, v - .5 - tb * y / pz
        return X + (a * 60 / px - X) * k + .5, Z + (b * 60 / pz - Z) * k + .5

    def over(y):
        uu, vv = at(y)
        return y - C.deep(l, c, uu, 1 - vv)

    far_, step = 5.6, 5.6 / steps
    lo, hi, found = torch.full_like(u, far_), torch.full_like(u, far_), torch.zeros_like(u, dtype=torch.bool)
    was = torch.ones_like(found)                                    # in front of everything?
    for k in range(steps + 1):
        o = over(torch.full_like(u, k * step))
        h = was & (o >= 0) & (o < step + .12) & ~found              # further behind than one step: the ray went behind a body this card cannot see past, walk on
        lo, hi, found = torch.where(h, torch.full_like(u, (k - 1) * step), lo), torch.where(h, torch.full_like(u, k * step), hi), found | h
        was = o < 0
    for _ in range(4):
        y = (lo + hi) / 2
        h = over(y) >= 0
        lo, hi = torch.where(h, lo, y), torch.where(h, y, hi)
    uu, vv = at(hi)
    inside = (uu > .002) & (uu < .998) & (vv > .003) & (vv < .997)
    return uu, vv, torch.exp(-(over(hi) / .2) ** 2) * inside * found


# ---------------------------------------------------------------- picture
EVEN = (scene.OVER[1], scene.OVER[1] + .75)                            # the light of the cards begins as the real rooms had it, room by room (even.py), and goes to their own in this time
CHIP = (22.3, 23.2)                                                  # in this time the wall becomes what `silicon` shows of the same rooms at 23.3 s, so that nothing jumps there (measured 12-30, src/joins)
INNER, LIFT, TINT, FLOOR = .619, .12 / 480, (.876, .862, .825), (.0022, .0014, .0014)      # FLOOR: silicon's dark rooms are not quite black
DIE = 5016.0                                                         # rooms across the first chip (silicon/diemap.py, R)


def wide(t):
    """rooms across the picture. The two places count .2 % differently at 23.3 s: the wall gives way before"""
    a = film.view("room", t)
    k = smooth(*CHIP, t)
    return a if k <= 0 else a * (1 - k) + film.view("die", t) * DIE * k


def as_chip(c, t):
    """what silicon/die.py makes of the colour of a lit room: few bright, many dim; .965 = its `power`; INNER = mean of its `inner` (lamp, maker, copper edge) at 23.3 s,
    where the edge grows with the rooms per picture point. TINT: what was left between the two pictures at 23.3 s, measured (src/joins, 12-30)"""
    inner = INNER - .96 * (film.view("die", t) * DIE / 2560 - .1137)
    return c * (c * .55 + .25) * .965 * inner * np.array(TINT)


def camera(t):
    """camera over the wall in rooms: position (x, up, off the wall), lean, half width at distance 1. One unit = PX"""
    d = wide(t) / 2 / film.HALF
    a = np.radians(film.tilt(t))
    return d, np.sin(a), np.cos(a)


def picture(C, t, size, ss=3, rule=rooms, off=(0., 0.), crop=None, place=None):
    """place = (along, across, speed): one ray per point, but everything else (level of the cards, edges, filter) as with 2 x 2, for many moments in the open shutter, see shutter(). Where the ray stands in the point,
    along the flight and across it; speed: how far a place moves in the open shutter, in parts of its distance from the middle. Where it moves by 2 points and more the motion itself covers the point along the flight"""
    dev = C.lev[0].device
    W, H = size[0] * ss, size[1] * ss
    d, sn, cs = camera(t)
    # rooms: arrays over all places
    far_ = [(x * film.HALF, y * film.HALF * H / W) for x in (-1, 1) for y in (-1, 1)]
    hit_ = [(x * k, -sn * d + (sn + y * cs) * k) for x, y in far_ for k in [cs * d / (cs - y * sn)]]
    cy, cx = C.K.shape[0] // 2, C.K.shape[1] // 2
    Rx, Ry = min(cx, int(max(abs(x) for x, _ in hit_) + 3)), min(cy, int(max(abs(z) for _, z in hit_) / ASPECT + 3))
    K, M, S = (a[cy - Ry:cy + Ry + 1, cx - Rx:cx + Rx + 1] for a in (C.K, C.M, C.S))
    I, J = np.meshgrid(np.arange(-Rx, Rx + 1), np.arange(-Ry, Ry + 1))
    on, rgb = rule.light(I, J, t)
    # the dark runs outwards slower than the rule has it: until it has passed, a room keeps its light (lead, 12-30 16:22: a fresh viewer saw it come "like a switch"). From 22.80 s on nothing differs from the rule
    lag = .65 * (1 - np.exp(-np.hypot(I, J) * .024 / .65)) + .28 * rooms._hash(I, J, 9)
    k = np.clip((t - rooms.SHUT - lag) / .12, 0, 1)
    k = k * k * (3 - 2 * k)
    on = on * k + 1 - k
    k_ = int(np.clip(np.searchsorted(MOMENTS, t, "right") - 1, 0, NM - 2))      # the two moments around t and how far it is on the way
    mix = float(np.clip((t - MOMENTS[k_]) / (MOMENTS[k_ + 1] - MOMENTS[k_]), 0, 1))
    states = [(k, w) for k, w in ((k_, 1 - mix), (k_ + 1, mix)) if w > 1e-4]
    n = np.where(K < 0, C.n - 1, K * scene.SEEDS + S)
    m1 = sum(C.mean.view(C.n, NM, 9, 3)[:, k, 4] * w for k, w in states)      # mean colour straight on
    own = m1.cpu().numpy()[n]
    Y = np.array([.2126, .7152, .0722])
    zt = scene.old(t)                                                # what depends on the size of the rooms and not on the clock
    turn = smooth(21.95, 23.0, zt)                                   # own colours -> colours of the rule
    up = np.exp(np.interp(zt, [21.9, 22.4, 23.0, 23.4], np.log([1.0, 1.25, 1.9, 2.6])))   # the smaller, the brighter
    chip = float(smooth(*CHIP, zt))
    want = rgb * .115                                                # mean of a cell in the colour of the rule
    want = want * (1 - chip) + as_chip(rgb, t) / up * chip              # and at last as the chip shows it
    gain = np.ones((C.n, 3), np.float32) if C.even is None else 1 + (C.even - 1) * (1 - smooth(*EVEN, t))
    glow = on[..., None] * (own * gain[n] * (1 - turn) + want * turn) * up
    g = torch.tensor(glow, device=dev, dtype=torch.float32).permute(2, 0, 1)[None]
    k = torch.tensor([.25, .5, .25], device=dev)
    near = F.conv2d(F.pad(g, (1, 1, 1, 1), mode="replicate"), (k[:, None] * k[None])[None, None].repeat(3, 1, 1, 1), groups=3)[0].permute(1, 2, 0)
    T = lambda a, ty=torch.float32: torch.tensor(np.asarray(a), device=dev, dtype=ty)
    on_, n_, mir = T(on), T(n, torch.long), T(1 - 2 * M)
    want_, gain_ = T(want), T(gain)
    lights = None if C.lights is None or turn >= 1 else C.lights[cy - Ry:cy + Ry + 1, cx - Rx:cx + Rx + 1].reshape(-1, 6)
    per = W / wide(t) * (2 if place else 1)                          # points per room
    lod = float(np.clip(np.log2(CW / per), 0, len(LEVELS) - 1.001))
    l0, lf = int(lod), lod - int(lod)
    px_ = 2 if place else ss                                         # rays per point that `per` counts with
    deep = per / px_ > 9
    g85 = 0                                                          # mean of `grain` over a card, for the levels in use
    for st_, w_ in states:
        for l_, f_ in ((l0, 1 - lf), (l0 + 1, lf)):
            if chip > 0 and f_ > .02:
                q_ = (C.lev[l_].view(C.n, NM, 9, -1, 4)[:, st_, 4, :, :3].float() * T(Y)).sum(-1)
                g85 = g85 + w_ * f_ * ((q_ / (m1 * T(Y)).sum(-1)[:, None].clamp(min=1e-4)).clamp(max=14) ** .85).mean(1)
    out = torch.empty((H, W, 3), device=dev, dtype=torch.half)
    sx = ((torch.arange(W, device=dev) + .5 + off[0] * ss) / W * 2 - 1) * film.HALF
    rows = max(1, 1_600_000 // W)
    for y0 in range(0, H, rows):
        sy = (1 - (torch.arange(y0, min(y0 + rows, H), device=dev) + .5 + off[1] * ss) / H * 2) * film.HALF * H / W
        sy = sy - chip * LIFT * 2 * film.HALF                        # light comes out of the depth of a room here, from the surface there
        px, py = torch.meshgrid(sx, sy, indexing="xy")
        if place:
            r = torch.hypot(px, py).clamp(min=1e-6)
            al = place[0] * (1 - ((r * W / 2 / film.HALF * place[2] - .5) / 1.5).clamp(0, 1)) * 2 * film.HALF / W
            ac = place[1] * 2 * film.HALF / W
            px, py = px + (px * al - py * ac) / r, py + (py * al + px * ac) / r
        # ray = forward + px right + py up;  forward = (0, sin, -cos), up = (0, cos, sin) in (x, up, off the wall)
        rn = -cs + py * sn
        ru = sn + py * cs
        s = -cs * d / rn
        x, z = px * s, -sn * d + ru * s                              # on the front plane
        ta, tb = -px / -rn, -ru / -rn                                # towards the camera, per metre of depth
        i, j = torch.floor(x + .5), torch.floor(z / ASPECT + .5)
        u, v = x + .5 - i, z / ASPECT + .5 - j
        q = (j.long() + Ry).clamp(0, 2 * Ry) * (2 * Rx + 1) + (i.long() + Rx).clamp(0, 2 * Rx)
        mi = mir.view(-1)[q]
        nn = n_.view(-1)[q]
        u = (u - .5) * mi + .5
        ta = ta * mi
        col = 0
        wa, wb = (ta / .44).clamp(-1, 1), (tb / .26).clamp(-1, 1)
        ka, kb = (wa > 0).long(), (wb > 0).long()                    # lower one of the two directions: 0 or 1
        fa, fb = (((f - .2) / .6).clamp(0, 1) for f in (wa - (ka - 1).float(), wb - (kb - 1).float()))      # the nearest card does most of the work
        fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
        for state, wst in states:
            acc, full = 0, 0
            for da, db in (((0, 0), (1, 0), (0, 1), (1, 1)) if deep else ((None, None),)):
                if da is None:
                    va, vb, ww = wa.round().long() + 1, wb.round().long() + 1, torch.ones_like(u)
                else:
                    va, vb = ka + da, kb + db
                    ww = (fa if da else 1 - fa) * (fb if db else 1 - fb)
                    if float(ww.max()) <= 1e-3:
                        continue
                c = (nn * NM + state) * 9 + vb * 3 + va
                uu, vv = u, v
                if deep:
                    uu, vv, seen = hit(C, l0, c, u, v, ta, tb, (va - 1).float() * .44, (vb - 1).float() * .26, 24 if per > 45 * px_ else 14)
                    ww = ww * (seen + 1e-3)                          # what this card cannot see is left to the others
                a = C.take(l0, c, uu, 1 - vv)
                if lf > .02:
                    a = a * (1 - lf) + C.take(l0 + 1, c, uu, 1 - vv) * lf
                acc, full = acc + a * ww[..., None], full + ww
            acc = acc / full.clamp(min=1e-6)[..., None]
            col = col + acc * wst
        # colours of the rule
        o = on_.view(-1)[q][..., None]
        lum = (col * T(Y)).sum(-1, keepdim=True) if turn > 0 else None
        col = col * gain_[nn]
        if lights is not None:                                       # on the room's own colours only: they leave with them, the colours of the rule stay as they are
            col = tint.torch_(col, lights[q], tint.inside(u - .5, v - .5, per))
        if turn > 0:
            m = (m1[nn] * T(Y)).sum(-1, keepdim=True)
            grain = (lum / m.clamp(min=1e-4)).clamp(max=14) ** .85
            if chip > 0:
                grain = grain / (1 - chip + chip * g85[nn][..., None])  # so that a room has exactly the light the rule gives it, however fine its picture is
            col = col * (1 - turn) + want_.view(-1, 3)[q] * grain * turn
        col = col * up
        edge = torch.maximum((u - .5).abs() * 2 - .984, ((v - .5).abs() * 2 - .972) * ASPECT)
        cop = (1 - (edge / .010 - .4).abs()).clamp(0, 1)[..., None]
        nb = near.reshape(-1, 3)[q]
        fine = smooth(3.5, 9, per / px_)                             # regular lines of less than two points beat against the picture: they fade, their mean light stays
        dark = (.012 + .014 * smooth(21.9, 22.6, zt)) * fine
        out[y0:y0 + rows] = (col * o + col.clamp(max=.22) * (1 - o).clamp(min=0) * dark * (1 - chip) * T([.7, .9, 1.3]) + (cop * fine + .02 * (1 - fine)) * nb * T([1.0, .62, .38]) * .55 * (1 - chip)).half()
    # filter: soft window over 1.6 points
    r = max(1, int(round(.8 * ss)))
    w = torch.exp(-.5 * ((torch.arange(-r - ss // 2, r + ss // 2 + 1, device=dev) + (0 if ss % 2 else .5)) / ((.473 if place else .42) * ss)) ** 2)      # .473: with one ray per point as wide as .42 with four
    w = w[:-1] if ss % 2 == 0 else w
    w = w / w.sum()
    p = out.float().permute(2, 0, 1)[:, None]
    e = (len(w) - ss) // 2
    p = F.conv2d(F.pad(p, (0, 0, e, len(w) - ss - e), mode="replicate"), w.view(1, 1, -1, 1), stride=(ss, 1))
    p = F.conv2d(F.pad(p, (e, len(w) - ss - e, 0, 0), mode="replicate"), w.view(1, 1, 1, -1), stride=(1, ss))
    return p[:, 0].permute(1, 2, 0) + chip * torch.tensor(FLOOR, device=dev, dtype=torch.float32)


def variant(near, odd):
    """common/rooms.py with another radius of the evenly mixed zone round the reef and fewer single coloured rooms, only to compare"""
    import types
    s = open(rooms.__file__).read()
    assert "/ 27) ** 4" in s and "g > .87" in s
    s = s.replace("/ 27) ** 4", f"/ {near}) ** 4").replace("g > .87", f"g > {1 - .13 * odd}").replace("(g > .80) & (g <= .84)", f"(g > .5) & (g <= {.5 + .04 * odd})").replace("(g > .84) & (g <= .87)", f"(g > .6) & (g <= {.6 + .03 * odd})")
    m = types.ModuleType("rooms_variant")
    exec(compile(s, "rooms_variant", "exec"), m.__dict__)
    return m


def bloom(a, t):
    """light that scatters in the lens: hardly any while rooms are rooms, a little more when they are points"""
    k = .10 * smooth(21.7, 22.8, scene.old(t)) * (1 - smooth(*CHIP, scene.old(t)))         # silicon has none
    if k <= 0:
        return a
    p = a.permute(2, 0, 1)[None]
    h, w = a.shape[:2]
    s = 0
    for f, g in ((2, .5), (6, .3), (24, .2)):                        # soft copies from small pictures
        q = F.adaptive_avg_pool2d(p, (max(2, h * 540 // 1080 // f * 2 // 1 or 2), max(2, w // f)))
        q = F.avg_pool2d(F.pad(q, (1, 1, 1, 1), mode="replicate"), 3, 1)
        s = s + g * F.interpolate(q, (h, w), mode="bicubic", align_corners=False).clamp(min=0)
    return (p * (1 - k) + s * k)[0].permute(1, 2, 0)


# Places of the rays in the point, in thousandths, one for each moment: along the flight, across it. Calculated (cache/joins/even/radial.py) so that they leave no pattern in any direction and at any speed:
# with places in the usual order (golden section and the like) thin bright lines at the edge fall into a comb of 2 to 4 points
PLACES = {48: ([184, 4, -469, -434, 299, 425, 130, 220, -135, 33, -203, -282, -262, -435, 188, 325, 536, -174, 86, -247, -389, 291, 338, 319, -300, -164, 145, 81, 482, -177, -473, -206, -17, 264, -220, 372, -7, 104, -353, -541, 273, -297, 92, 500, -201, 9, 362, -78],
               [-121, 365, -271, 222, -341, 246, -215, 300, -275, 238, -269, 263, -256, 278, -273, 231, -264, 331, -202, 216, -396, 189, -185, 422, -181, 177, -435, 177, -180, 438, -182, 186, -409, 204, -206, 354, -221, 221, -325, 245, -235, 303, -272, 242, -232, 324, -343, 117])}


def shutter(C, t, size, B, ss, rule=rooms):
    """B pictures within the half of a frame in which the shutter is open. ss=1 with 48 moments (film=...:48x1:...): as many rays as 12 moments with 2 x 2, but every ray has its own moment.
    At 2560x1440 a point at the edge moves up to 22 points in that time: 12 moments stood 1.85 apart (lead, 12-30 18:36), 48 stand .46 apart"""
    a = 0
    if ss == 1 and B in PLACES:
        half = .25 / film.FPS
        speed = abs(float(np.log(wide(t + half) / wide(t - half))))
        for b, (al, ac) in enumerate(zip(*PLACES[B])):
            a = a + picture(C, t + ((b + .5) / B * 2 - 1) * half, size, 1, rule, place=(al / 1000, ac / 1000, speed)) / B
        return bloom(a, t)
    for b in range(B):
        dt = ((b + .5) / B - .5) * .5 / film.FPS
        a = a + picture(C, t + dt, size, ss, rule, off=(((b * .618) % 1 - .5) * (B > 1), ((b * .382) % 1 - .5) * (B > 1))) / B
    return bloom(a, t)


def film_(word):
    """film=t0:t1:fps:size:B[:folder]. Takes turns at the card of at most 70 s. With a folder (rough, final) linear EXR go to raw/<folder>_far/wall, and mix.py puts them together with the real rooms; without, JPG to raw/move1/wall"""
    from PIL import Image
    t0, t1, fps, size, B, to, plain = (word.split(":") + ["", ""])[:7]
    B, ss = (int(v) for v in (B.split("x") + ["2"])[:2])             # "12" = 12 moments with 2 x 2 rays, "48x1" = 48 with one
    size, every = tuple(int(v) for v in size.split("x")), film.FPS // int(fps)
    d = f"{ROOT}/raw/{to}_far/wall" if to else f"{ROOT}/raw/move1/wall"
    os.makedirs(d, exist_ok=True)
    ns = [n for n in range(round(float(t0) * film.FPS), round(float(t1) * film.FPS) + 1) if n % every == 0]
    C, lit = None, bool(to) and not plain and tint.ON                # every repeated room in its own light (tint.py). mix.py gives it to the real rooms when it finds this mark
    if lit:
        open(f"{ROOT}/raw/{to}_far/lights", "w").write("tint.py\n")
    elif to and os.path.exists(f"{ROOT}/raw/{to}_far/lights"):
        os.remove(f"{ROOT}/raw/{to}_far/lights")
    while ns:
        with card(small=True):
            a0 = time.time()
            C = C or Cards(torch.device("cuda"))
            if to and not plain and os.path.exists(f"{ROOT}/raw/{to}_far/even.npy"):
                C.even = np.concatenate([np.load(f"{ROOT}/raw/{to}_far/even.npy"), np.ones((1, 3), np.float32)])      # the last card is the reef
            if lit and C.lights is None:
                C.lights = torch.tensor(tint.table(C.K.shape), device=C.lev[0].device)
            k = 0
            while ns and time.time() - a0 < 70:
                n = ns.pop(0)
                t, k = n / film.FPS, k + 1
                C.living(to, n)
                a = shutter(C, t, size, B, ss)
                if to:
                    exr(f"{d}/f{n:05d}.part", a.cpu().numpy())
                    os.replace(f"{d}/f{n:05d}.part", f"{d}/f{n:05d}.exr")
                    continue
                f = tone(a).clamp(0, 1).cpu().numpy() * 255
                w = over(t)
                if w < 1:                                           # still partly the real rooms
                    f = f * w + np.asarray(Image.open(f"{ROOT}/raw/move1real/wall/f{n:05d}.jpg").convert("RGB"), float) * (1 - w)
                Image.fromarray((f + .5).astype(np.uint8)).save(f"{d}/f{n:05d}.jpg", quality=95, subsampling=0)
            print(f"FAR film: {k} pictures in {time.time() - a0:.0f} s, {len(ns)} to go, peak {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)


def over(t):
    """0 = real rooms, 1 = cards"""
    return float(smooth(*scene.OVER, t))


def same(t):
    with card(small=True):
        C = Cards(torch.device("cuda"))
        p = [picture(C, k, (960, 540), 3).clamp(0, 4) for k in (t, t - 1.5, t - .5, t + .5, t)]
        e = (p[0] - p[-1]).abs().amax(2)
        bad = float((e > .02).float().mean())
        print(f"SAME wall (far) {t}: {'YES' if bad < .002 else 'NO'}, {bad * 100:.2f} % of the picture differs, largest {float(e.max()):.3f}", flush=True)


def main():
    from PIL import Image
    for w in list(sys.argv[1:]):
        if w.startswith("film="):
            return film_(w[5:])
        if w.startswith("same="):
            return same(float(w[5:]))
    words = [w.split(":") for w in sys.argv[1:]]
    with card(small=True):
        t0 = time.time()
        C = Cards(torch.device("cuda"))
        print(f"cards {C.n}, {time.time() - t0:.1f} s, {torch.cuda.memory_allocated() / 1e9:.1f} GB", flush=True)
        for w in words:
            t0 = time.time()
            t, size, name = float(w[0]), tuple(int(v) for v in w[1].split("x")), w[2]
            o = dict((x.split("=", 1) + [True])[:2] for x in w[3].split(",")) if len(w) > 3 else {}
            rule = variant(float(o["near"]), float(o.get("odd", 1))) if "near" in o else rooms_city if o.get("rule") == "city" else rooms
            B = int(o.get("blur", 1))
            a = shutter(C, t, size, B, int(o.get("ss", 3 if B == 1 else 2)), rule)
            f = tone(a).clamp(0, 1).cpu().numpy()
            Image.fromarray((f * 255 + .5).astype(np.uint8)).save(f"{ROOT}/out/wall/{name}.jpg", quality=95, subsampling=0)
            if "exr" in o:
                exr(f"{ROOT}/raw/wall/{name}.exr", a.cpu().numpy())
            print(f"FAR {name} {t} {size} rooms across {film.view('room', t):.0f}, mean {float(a.mean()):.3f}, {time.time() - t0:.1f} s, peak {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)


if __name__ == "__main__":
    main()
