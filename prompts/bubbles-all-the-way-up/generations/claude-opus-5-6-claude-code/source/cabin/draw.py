"""The children's drawings, drawn by a wobbly hand in wax crayon and felt pen. py/bin/python cabin/draw.py   writes cabin/tex/draw_<n>.png"""
import cv2, os, sys, math
import numpy as np
from multiprocessing import Pool
ROOT = os.environ.get("PLANCK", "."); OUT = f"{ROOT}/cabin/tex"; TAU = 2 * math.pi
RED, ORANGE, OCHRE, BROWN, SKIN = (.62, .13, .08), (.80, .33, .10), (.74, .50, .24), (.33, .17, .09), (.80, .54, .40)
BLUE, NAVY, SKY, GREEN, MOSS, GREY, BLACK, PINK, VIOLET = (.12, .25, .50), (.06, .10, .24), (.36, .55, .68), (.18, .40, .16), (.33, .45, .20), (.42, .42, .42), (.07, .07, .08), (.78, .42, .42), (.33, .20, .42)


def blurnoise(r, h, w, s): n = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), s); return (n - n.mean()) / n.std()


class Page:
    def __init__(s, w, h, seed, tint=(.80, .765, .68)):
        s.w, s.h = w, h; s.r = r = np.random.default_rng(seed); g = .6 * blurnoise(r, h, w, .9) + .5 * blurnoise(r, h, w, 2.2) + .25 * blurnoise(r, h, w, 6); s.grain = np.argsort(np.argsort(g.ravel()[::7])) if False else 1 / (1 + np.exp(-1.7 * g)); f = blurnoise(r, h, w, 120) * .022 + blurnoise(r, h, w, 18) * .008 + g * .008; s.I = np.clip(np.array(tint, np.float32)[None, None] * (1 + f[..., None]), 0, 1).astype(np.float32)
    def wob(s, P, amp=3., scale=40):
        """a hand that shakes a little"""
        P = np.asarray(P, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(8, int(L[-1] / 6)); t = np.linspace(0, L[-1], n); Q = np.stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])], 1); k = max(3, int(L[-1] / scale) + 2); return Q + np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k), s.r.normal(0, amp, k)) for _ in range(2)], 1)
    def line(s, P, col, w=13, press=.75, wob=3., felt=False):
        Q = s.wob(P, wob) if wob else np.asarray(P, float); k = len(Q); g = int(w * 2 + 14); x0, y0 = np.clip(Q.min(0).astype(int) - g, 0, (s.w - 2, s.h - 2)); x1, y1 = np.clip(Q.max(0).astype(int) + g, (x0 + 2, y0 + 2), (s.w, s.h)); m = np.zeros((y1 - y0, x1 - x0), np.float32); Q = Q - (x0, y0); wd = w * (1 + .16 * np.interp(np.arange(k), np.linspace(0, k, 6), s.r.normal(0, 1, 6)))
        for i in range(k - 1): cv2.line(m, tuple(int(v * 8) for v in Q[i]), tuple(int(v * 8) for v in Q[i + 1]), 1., max(1, int(round(wd[i]))), cv2.LINE_AA, 3)
        s.ink(m, col, press, felt, (slice(y0, y1), slice(x0, x1)))
    def ink(s, m, col, press=.75, felt=False, at=(slice(None), slice(None))):
        if felt: a = cv2.GaussianBlur(m, (0, 0), 1.0) * .86 * (.90 + .1 * s.grain[at])
        else: e = cv2.GaussianBlur(m, (0, 0), 2.0); a = np.clip((e * press * 1.35 - s.grain[at]) * 3.2 + .35, 0, 1) * np.clip(e * 1.4, 0, 1) * (.72 + .22 * press)
        c = np.array(col, np.float32); s.I[at] = s.I[at] * (1 - a[..., None]) + (c * .82 + s.I[at] * c * .35) * a[..., None]
    def fill(s, poly, col, w=17, ang=35, press=.6, gap=.85, over=9, felt=False):
        """scribbled full, line by line, not quite inside the edge"""
        poly = np.asarray(poly, float); a = math.radians(ang + s.r.normal(0, 4)); R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); q = poly @ R.T; y = q[:, 1].min() + w * .3; Z = []; side = 0
        while y < q[:, 1].max():
            n = len(q); xs = []
            for i in range(n):
                p0, p1 = q[i], q[(i + 1) % n]
                if (p0[1] - y) * (p1[1] - y) < 0: xs.append(p0[0] + (y - p0[1]) / (p1[1] - p0[1]) * (p1[0] - p0[0]))
            if len(xs) >= 2: x0, x1 = min(xs) - s.r.normal(-2, over), max(xs) + s.r.normal(-2, over); Z += [(x0, y), (x1, y + s.r.normal(0, w * .25))] if side else [(x1, y), (x0, y + s.r.normal(0, w * .25))]; side ^= 1
            y += w * gap * s.r.uniform(.75, 1.3)
        if len(Z) > 1:
            Z = np.array(Z) @ R
            for i in range(0, len(Z) - 1, 14): s.line(Z[i:i + 15], col, w, press * s.r.uniform(.85, 1.12), 1.5, felt)
    def ring(s, c, r, n=60, amp=.05, start=None, squash=1., extra=.06):
        a0 = s.r.uniform(0, TAU) if start is None else start; t = np.linspace(a0, a0 + TAU * (1 + extra), n); k = s.r.normal(0, amp, 4); rr = r * (1 + k[0] * np.cos(t) + k[1] * np.sin(2 * t) + k[2] * np.cos(3 * t) * .6 + .02 * (t - a0) / TAU); return np.stack([c[0] + rr * np.cos(t), c[1] + rr * np.sin(t) * squash], 1)
    def star(s, c, r, col, w=9):
        a = s.r.uniform(0, 1)
        for i in range(3): d = np.array([math.cos(a + i * math.pi / 3), math.sin(a + i * math.pi / 3)]) * r; s.line([c - d, c + d], col, w, .8, 1.5)
    def sun(s, c, r, col=ORANGE):
        s.fill(s.ring(c, r), col, 18, 20, .75); s.line(s.ring(c, r), col, 14, .9)
        for i in range(13): a = TAU * i / 13 + s.r.normal(0, .06); d = np.array([math.cos(a), math.sin(a)]); s.line([np.array(c) + d * r * 1.22, np.array(c) + d * r * s.r.uniform(1.6, 2.0)], col, 12, .8, 2)
    def child(s, x, y, H, shirt, legs, hair, skirt=False, free=True, up=(0, 0)):
        """a person as a nine-year-old draws one: big round head, everything floats a little. (x, y) = middle of the head, H = height. Returns the hands"""
        r = H * .17; b = H * .30; s.fill(s.ring((x, y), r * .92), SKIN, 13, 60, .5); s.line(s.ring((x, y), r), BROWN, 9, .8)
        for i in range(15 if free else 9): a = -math.pi / 2 + (s.r.uniform(-2.0, 2.0) if free else s.r.uniform(-1.2, 1.2)); d = np.array([math.cos(a), math.sin(a)]); q = np.array([x, y]) + d * r * .85; t = np.array([-d[1], d[0]]) * s.r.normal(0, r * .5); s.line([q, q + d * r * .55 + t * .4, q + d * r * s.r.uniform(.9, 1.3) + t], hair, 9, .85, 2)
        for k in (-1, 1): cv2.circle(s.I, (int(x + k * r * .36), int(y - r * .08)), max(3, int(r * .09)), (.09, .08, .08), -1, cv2.LINE_AA)
        a = np.linspace(.25, math.pi - .25, 12); s.line(np.stack([x + r * .48 * np.cos(a), y + r * .12 + r * .42 * np.sin(a)], 1), RED, 7, .9, 1); s.line([(x, y - r * .02), (x + r * .07, y + r * .14)], BROWN, 5, .7, .5); t, u = y + r * 1.05, y + r * 1.05 + b; wd = H * .12
        body = [(x - wd * .7, t), (x + wd * .7, t), (x + wd * (1.5 if skirt else .85), u), (x - wd * (1.5 if skirt else .85), u)]; s.fill(body, shirt, 14, 80, .78); s.line(body + body[:1], shirt, 10, .95); hands = []
        for k, dy in zip((-1, 1), up): h = np.array([x + k * H * .30, t + b * .42 + dy]); s.line([(x + k * wd * .7, t + b * .14), h], shirt, 13, .85, 2); s.line(s.ring(h, r * .20), SKIN, 10, .9, 1); hands.append(h)
        for k in (-1, 1): f = np.array([x + k * wd * (.9 if free else .55), u + H * .27]); s.line([(x + k * wd * .42, u), f], legs, 14, .85, 2); s.line([f, f + (k * H * .06, H * .01)], BROWN, 13, .9, 1)
        return hands
    def planet(s, c, r, tilt=-14, bands=((.0, OCHRE), (.22, BROWN), (.36, ORANGE), (.52, OCHRE), (.70, BROWN), (.84, GREY)), ringcol=GREY):
        for i, (b, col) in enumerate(bands):
            b1 = bands[i + 1][0] if i + 1 < len(bands) else 1.; y0, y1 = (2 * b - 1) * .96, (2 * b1 - 1) * .96; k = np.linspace(y0, y1, 7); w = np.sqrt(np.maximum(0, 1 - k * k)); p = np.concatenate([np.stack([-w, k], 1), np.stack([w, k], 1)[::-1]]) * r; t = math.radians(tilt); s.fill(p @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]) + c, col, 16, tilt, .7, over=5)
        s.line(s.ring(c, r, amp=.02), BROWN, 11, .9)
        for q, w in ((1.75, 13), (1.95, 12), (2.12, 10)): a = np.linspace(math.radians(-148), math.radians(148) + .3, 70) + math.pi / 2; p = np.stack([np.cos(a), np.sin(a) * .20], 1) * r * q; t = math.radians(tilt); s.line(p @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]) + c, ringcol, w, .9, 2)
    def save(s, name):
        r = s.r; h, w = s.h, s.w
        for _ in range(2): p, q = r.uniform(0, 1, 2) * (w, h), r.uniform(0, 1, 2) * (w, h); m = np.zeros((h, w), np.float32); cv2.line(m, tuple(int(v) for v in p + (p - q) * 3), tuple(int(v) for v in q + (q - p) * 3), 1., 2, cv2.LINE_AA); s.I *= 1 - .10 * cv2.GaussianBlur(m, (0, 0), 1.6)[..., None] / .6          # old folds
        for _ in range(7): c = r.uniform(0, 1, 2) * (w, h); m = np.zeros((h, w), np.float32); cv2.ellipse(m, tuple(int(v) for v in c), (int(r.uniform(20, 60)), int(r.uniform(14, 40))), r.uniform(0, 180), 0, 360, 1., -1, cv2.LINE_AA); s.I *= 1 - r.uniform(.02, .07) * cv2.GaussianBlur(m, (0, 0), 9)[..., None]     # touched by hands
        srgb = np.where(s.I <= .0031308, s.I * 12.92, 1.055 * np.maximum(s.I, 1e-6) ** (1 / 2.4) - .055); cv2.imwrite(f"{OUT}/{name}.png", (np.clip(srgb, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8)); return name


def ship():
    p = Page(1400, 990, 1); y = 560; hull = [(230, y - 90), (950, y - 130), (1130, y - 40), (1170, y + 30), (1120, y + 100), (930, y + 150), (240, y + 120), (180, y + 20)]; p.fill(hull, GREY, 18, 8, .55); p.line(hull + hull[:1], NAVY, 14, .95)
    for i in range(5): c = (360 + i * 145, y + 5 + p.r.normal(0, 8)); p.fill(p.ring(c, 40), (OCHRE if i == 2 else SKY), 13, 40, .7); p.line(p.ring(c, 44), NAVY, 11, .95)
    p.line(p.ring((650, y + 10), 15), BROWN, 7, .9, 1); [p.line([(650 + 14 * math.cos(a), y - 2 - 6 * abs(math.sin(a))), (650 + 34 * math.cos(a), y - 26 - 10 * abs(math.sin(a)))], BROWN, 6, .9, 1) for a in (-.3, .8, 1.6, 2.3, 3.4)]
    for i, c in enumerate((RED, ORANGE, RED, ORANGE, OCHRE)): p.line([(190, y - 60 + i * 32), (90 - p.r.uniform(0, 50), y - 80 + i * 42), (180, y - 40 + i * 32)], c, 16, .9)
    p.line([(620, y - 118), (640, y - 230), (740, y - 235), (770, y - 122)], NAVY, 13, .9); p.line([(700, y - 235), (705, y - 320)], NAVY, 9, .9); p.line(p.ring((705, y - 335), 16), RED, 10, .9, 1); p.planet((1130, 190), 88); [p.star(np.array(c, float), 24, c2) for c, c2 in (((130, 150), BLUE), ((390, 230), OCHRE), ((640, 90), BLUE), ((880, 240), ORANGE), ((330, 860), BLUE), ((760, 870), OCHRE), ((1230, 840), BLUE), ((1290, 480), ORANGE), ((60, 800), OCHRE))]; return p.save("draw_1")
def giant():
    p = Page(990, 1400, 2); p.fill([(10, 20), (980, 10), (985, 1385), (5, 1390)], NAVY, 30, 62, .74, .74, 6); p.ink((np.hypot(*(np.mgrid[0:1400, 0:990][::-1] - np.array([500, 660])[:, None, None])) < 262).astype(np.float32), (.82, .77, .67), .95); p.planet((500, 660), 262, -17); [p.star(p.r.uniform(.06, .94, 2) * (990, 1400), 20, (.78, .74, .64), 8) for _ in range(12)]; return p.save("draw_2")
def family():
    p = Page(1400, 990, 3); p.sun((1255, 135), 74); a = p.child(300, 330, 560, BLUE, NAVY, BLACK, free=False, up=(0, 20)); b = p.child(655, 300, 590, RED, BROWN, BROWN, True, up=(30, 40)); c = p.child(1000, 500, 400, OCHRE, BLUE, BROWN, free=True, up=(-10, -60)); p.line([a[1], b[0]], SKIN, 11, .9, 2); p.line([b[1], c[0]], SKIN, 11, .9, 2); h = [(1190, 420), (1160, 385), (1128, 408), (1150, 455), (1190, 495), (1232, 455), (1250, 408), (1220, 385), (1190, 420)]; p.fill(h, RED, 12, 45, .8, over=3); p.line(h, RED, 10, .95); return p.save("draw_3")
def house():
    p = Page(1400, 990, 4); p.fill([(5, 5), (1395, 5), (1395, 120), (5, 135)], SKY, 26, 3, .6); p.fill([(5, 860), (1395, 850), (1395, 985), (5, 985)], GREEN, 26, 4, .7); w = [(330, 480), (820, 470), (830, 860), (325, 865)]; p.fill(w, OCHRE, 18, 85, .5); p.line(w + w[:1], BROWN, 14, .95); t = [(270, 490), (570, 245), (885, 480)]; p.fill(t, RED, 18, 25, .75); p.line(t + t[:1], RED, 14, .95); d = [(520, 640), (640, 640), (640, 860), (520, 860)]; p.fill(d, BROWN, 15, 88, .8); p.line(d + d[:1], BROWN, 11, .95)
    for x in (370, 700): q = [(x, 540), (x + 92, 540), (x + 92, 620), (x, 620)]; p.fill(q, SKY, 13, 30, .6); p.line(q + q[:1], BROWN, 10, .95); p.line([(x + 46, 540), (x + 46, 620)], BROWN, 8, .9); p.line([(x, 580), (x + 92, 580)], BROWN, 8, .9)
    tr = [(1040, 870), (1055, 610), (1110, 610), (1130, 868)]; p.fill(tr, BROWN, 15, 88, .8); [p.fill(p.ring(c, r), GREEN if i % 2 else MOSS, 20, 30 * i, .7) for i, (c, r) in enumerate((((1080, 480), 130), ((985, 540), 95), ((1180, 540), 100), ((1080, 390), 90)))]; [p.line(p.ring(c, 15), RED, 14, .9, 1) for c in ((1020, 470), (1110, 420), (1160, 540), (1060, 545), (960, 560))]; p.sun((160, 270), 66); return p.save("draw_4")
def flower():
    p = Page(990, 1400, 5); q = [(350, 1080), (640, 1075), (600, 1330), (395, 1335)]; p.fill(q, RED, 18, 15, .7); p.line(q + q[:1], BROWN, 14, .95); p.line([(500, 1080), (470, 850), (520, 640), (490, 470)], GREEN, 20, .95)
    for x, y, k in ((478, 900, -1), (505, 780, 1), (515, 660, -1), (490, 990, 1)): l = [(x, y), (x + k * 90, y - 90), (x + k * 210, y - 95), (x + k * 130, y - 15), (x, y)]; p.fill(l, MOSS, 15, 30 * k, .75, over=4); p.line(l, GREEN, 11, .95)
    for i in range(8): a = TAU * i / 8 + .2; c = (490 + 118 * math.cos(a), 400 + 118 * math.sin(a)); p.fill(p.ring(c, 62), PINK if i % 2 else VIOLET, 15, 40 * i, .7); p.line(p.ring(c, 64), VIOLET, 9, .9)
    p.fill(p.ring((490, 400), 66), ORANGE, 14, 20, .85); p.line(p.ring((490, 400), 66), BROWN, 10, .9); p.planet((820, 150), 60); return p.save("draw_5")
def cat():
    p = Page(1000, 830, 6, (.70, .66, .57)); c = (500, 430); p.fill(p.ring(c, 230, squash=.88), BROWN, 17, 50, .6); p.line(p.ring(c, 236, squash=.88), BLACK, 13, .95)
    for k in (-1, 1): e = [(500 + k * 210, 330), (500 + k * 225, 120), (500 + k * 80, 235)]; p.fill(e, BROWN, 15, 60, .65); p.line(e, BLACK, 13, .95); p.fill(p.ring((500 + k * 92, 390), 34), GREEN, 11, 30, .8, over=2); cv2.ellipse(p.I, (500 + k * 92, 390), (9, 27), 0, 0, 360, (.06, .06, .06), -1, cv2.LINE_AA); [p.line([(500 + k * 120, 505 + 24 * j), (500 + k * 340, 470 + 45 * j)], BLACK, 7, .85, 2) for j in range(3)]
    p.fill([(470, 472), (532, 470), (500, 505)], PINK, 9, 10, .9, over=2); a = np.linspace(0, math.pi, 12); [p.line(np.stack([500 + k * 45 + 45 * np.cos(a), 510 + 40 * np.sin(a)], 1), BLACK, 9, .9, 1) for k in (-1, 1)]; return p.save("draw_6")
def whale():
    """a whale among stars, in pencil and blue wash: she has never seen a sea"""
    p = Page(1400, 990, 7, (.78, .75, .69)); t = np.linspace(0, TAU, 50); b = np.stack([650 + 430 * np.cos(t), 520 + 210 * np.sin(t) * (1 + .15 * np.cos(t))], 1); p.fill(b, BLUE, 20, 12, .62); p.line(p.wob(b, 5), NAVY, 14, .95); f = [(1050, 480), (1230, 330), (1330, 350), (1240, 450), (1330, 590), (1210, 580), (1050, 560)]; p.fill(f, BLUE, 17, 40, .7); p.line(f, NAVY, 13, .95); p.line(p.ring((400, 450), 20), BLACK, 11, .95, 1); a = np.linspace(.15, 1.7, 12); p.line(np.stack([420 + 210 * np.cos(a + 1.2), 490 + 120 * np.sin(a + .3)], 1), NAVY, 10, .9)
    for k in (-1, 0, 1): a = np.linspace(0, 2.2, 12); p.line(np.stack([560 + k * 65 * a ** .9, 310 - 130 * np.sin(a)], 1), SKY, 11, .85)
    [p.star(np.array(c, float), 22, c2) for c, c2 in (((150, 160), OCHRE), ((330, 860), ORANGE), ((980, 170), OCHRE), ((1200, 850), OCHRE), ((130, 700), ORANGE), ((760, 890), OCHRE))]; return p.save("draw_7")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); J = [ship, giant, family, house, flower, cat, whale]
    with Pool(7) as q:
        for n in [q.apply_async(j) for j in J]: print(n.get(), flush=True)
    if len(sys.argv) > 1: T = [cv2.resize(i, (int(i.shape[1] * 500 / i.shape[0]), 500), interpolation=cv2.INTER_AREA) for i in (cv2.imread(f"{OUT}/draw_{k}.png") for k in range(1, 8))]; a, b = np.concatenate(T[:4], 1), np.concatenate(T[4:], 1); b = np.pad(b, ((0, 0), (0, max(0, a.shape[1] - b.shape[1])), (0, 0))); os.makedirs(f"{ROOT}/look/cabin", exist_ok=True); cv2.imwrite(f"{ROOT}/look/cabin/drawings.jpg", np.concatenate([a, b[:, :a.shape[1]]]))
