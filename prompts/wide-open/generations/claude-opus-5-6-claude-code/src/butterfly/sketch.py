"""The movement as plain wing outlines in our eyes' picture, no Blender: python butterfly/sketch.py <out.jpg> <from s> <to s> <frames apart> [columns]. Blue = we see the upper side, brown = the under side, ring = the cup's rim, yellow lines = widescreen crop"""
import math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), "src")]
import numpy as np, perform, eyes, wing
from PIL import Image, ImageDraw
W = {k: wing.Wing(k + "R") for k in "FH"}; g = np.linspace(0, 1, 40); P = {k: np.vstack([W[k].place(np.zeros(40), g), W[k].place(g, np.ones(40)), W[k].place(np.ones(40), g[::-1])]) * .001 for k in "FH"}; w, h = 480, 270


def picture(t):
    im = Image.new("RGB", (w, h), (214, 200, 176)); d = ImageDraw.Draw(im); e = eyes.eye(t); inv = np.linalg.inv(e["m"]); f = w / 2 / math.tan(math.radians(e["hfov"] / 2)); q = perform.pose(t)
    def px(p):
        c = (inv @ np.c_[p, np.ones(len(p))].T)[:3]; return [(w / 2 + f * x / max(-z, .02), h / 2 - f * y / max(-z, .02)) for x, y, z in c.T] if (c[2] < -.02).all() else None
    a = np.linspace(0, 2 * math.pi, 60); c = eyes.cup(t)["pos"]; r = px(c + np.c_[np.cos(a) * .0553, np.sin(a) * .0553, np.full(60, .012)])
    if r: d.line(r, (120, 70, 30), 2)
    if q:
        L = []
        for n, M in q["parts"].items():
            if n[:2] in ("F_", "H_"):
                m = q["root"] @ M; p = (m @ np.c_[P[n[0]] * ([1, 1, 1] if n[2] == "R" else [-1, 1, 1]), np.ones(120)].T)[:3].T; L.append((np.linalg.norm(p.mean(0) - e["pos"]), p, m[:3, 2] @ (e["pos"] - p.mean(0)) > 0))
        for _, p, up in sorted(L, key=lambda x: -x[0]):
            s = px(p)
            if s: d.polygon(s, (40, 120, 235) if up else (120, 78, 40), (15, 15, 20))
        s = px((q["root"] @ np.array([[0, .009, 0, 1], [0, -.016, 0, 1]]).T)[:3].T)
        if s: d.line(s, (0, 0, 0), 3); d.ellipse([s[0][0] - 3, s[0][1] - 3, s[0][0] + 3, s[0][1] + 3], (200, 30, 30))
    if t < 24.8:
        for y in (h / 2 - .418 * w / 2, h / 2 + .418 * w / 2): d.line([(0, y), (w, y)], (200, 180, 0))
    d.text((4, 3), f"{t:.2f}", (0, 0, 0)); return im


if __name__ == "__main__":
    a, b, step = [float(x) for x in sys.argv[2:5]]; T = np.arange(round(a * 60), round(b * 60) + 1, step) / 60; n = int(sys.argv[5]) if len(sys.argv) > 5 else 6; S = Image.new("RGB", (n * w, -(-len(T) // n) * h))
    for i, t in enumerate(T): S.paste(picture(t), (i % n * w, i // n * h))
    S.save(sys.argv[1], quality=88)
