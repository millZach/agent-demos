"""Looks for jumps and for hands running into each other, without rendering. python hands/check.py"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np
import moves, skel, eyes

H = {"R": skel.Hand(), "L": skel.Hand(1, .985), "S": skel.Hand(1.065, 1.12)}


def tips(w, t):
    d = {"R": moves.right, "L": moves.left, "S": moves.stranger}[w](t); m = d["hand"] if w == "R" else skel.mirror(d["hand"]); sh = d["shoulder"] * (1 if w == "R" else np.array([-1, 1, 1])); po = d["pole"] * (1 if w == "R" else np.array([-1, 1, 1])); a = H[w].all(m, d["pose"], sh, po)
    p = [(a[f"dp{i}"] @ np.array([0, H[w].length[f"dp{i}"], 0, 1]))[:3] for i in range(1, 6)] + [a["hand"][:3, 3], a["fore"][:3, 3], a["upper"][:3, 3]]; bend = np.degrees(np.arccos(np.clip(a["hand"][:3, 1] @ a["fore2"][:3, 1], -1, 1))); _, turn = H[w].arm(m, sh, po); return np.array(p) * (1 if w == "R" else [-1, 1, 1]), bend, turn


for w, spans in (("R", ((0, 21.5), (58, 72.3))), ("L", ((0, 21.5), (58, 72.3))), ("S", ((64.5, 69.8),))):
    for a, b in spans:
        T = np.arange(a, b, 1 / 60); X = [tips(w, t) for t in T]; P = np.array([x[0] for x in X]); v = np.linalg.norm(np.diff(P, axis=0), axis=2) * 60; acc = np.linalg.norm(np.diff(P, 2, axis=0), axis=2) * 3600; bend, turn = np.array([x[1] for x in X]), np.array([x[2] for x in X]); i = np.unravel_index(acc.argmax(), acc.shape)
        print(f"{w} {a}-{b} s: fastest {v.max():.2f} m/s at {T[v.max(1).argmax()]:.2f}; hardest push {acc.max():.0f} m/s2 at {T[i[0]]:.2f} (part {i[1]}); wrist bend up to {bend.max():.0f} at {T[bend.argmax()]:.2f}; turn {turn.min():.0f} at {T[turn.argmin()]:.2f} to {turn.max():.0f} at {T[turn.argmax()]:.2f}, biggest step {np.abs(np.diff(turn)).max():.1f}")
r = [np.linalg.norm(tips("R", t)[0][:6, None] - tips("L", t)[0][None, :6], axis=2).min() for t in np.arange(17.6, 21, .05)]; print("nearest R to L while raised: %.0f mm at %.2f" % (min(r) * 1e3, 17.6 + .05 * int(np.argmin(r))))
for t in (18.2, 18.5, 19.0, 19.5):                                          # where the raised hands stand in the picture: middle 74 % of the height is seen
    e = eyes.eye(t); m = np.linalg.inv(e["m"]); k = np.tan(np.radians(e["hfov"] / 2)); q = [m @ np.append(p, 1) for p in tips("R", t)[0][:6]]; print(t, "R tips and wrist, across (-1 to 1) and up (-.42 to .42 is seen):", [(round(float(a[0] / -a[2] / k), 2), round(float(a[1] / -a[2] / k), 2)) for a in q])
a, b = [np.array(tips(w, 0.0)[0][:5]) * 1e3 for w in "RL"]; print("fingertips behind the cup, x of right and left (mm):", a[1:, 0].round(), b[1:, 0].round())
