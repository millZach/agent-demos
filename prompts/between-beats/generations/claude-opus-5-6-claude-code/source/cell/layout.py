"""Where the mitochondria lie: centre, direction, which of the four shapes. Used by big.py (the sheets go round them) and scene.py"""
import numpy as np
ML = [((98, 4, 114), (-.42, .85, .32), 3), ((-80, 50, 100), (.75, .6, .15), 1), ((-30, -84, 62), (.95, .12, -.12), 3), ((78, 68, 42), (.85, -.45, .1), 2), ((-165, 14, 30), (.2, .95, .1), 2),
      ((-150, 62, 205), (.5, .8, .3), 0), ((165, 112, 150), (.7, -.6, .4), 2), ((-215, -70, 300), (.2, .85, .35), 1), ((172, -40, 285), (-.22, .93, .12), 3), ((236, -170, 330), (.8, .5, -.2), 3), ((70, 205, 262), (.95, -.2, .1), 0), ((-95, 275, 330), (.93, .1, .1), 1),
      ((-262, 150, 300), (.55, .8, -.1), 3), ((-385, 60, 250), (.3, .9, .2), 1), ((-300, 270, 160), (.9, -.35, .2), 3), ((330, 120, 400), (.3, .9, -.2), 3), ((60, -285, 420), (.97, .1, .1), 1), ((380, -60, 180), (.4, .85, .3), 2), ((-330, -230, 330), (.7, .6, .2), 3), ((190, 330, 420), (.9, -.3, .1), 1), ((165, -128, 6), (.6, .6, -.3), 2)]
C = np.array([m[0] for m in ML], float); D = np.array([m[1] for m in ML], float); U = D / np.linalg.norm(D, axis=1)[:, None]; K = np.array([m[2] for m in ML]); HL = np.array([95, 125, 75, 150])[K]; RR = np.array([30, 26, 34, 28])[K]
def dist(x):
    """how far points (n,3) are from the nearest mitochondrion's skin, roughly"""
    out = np.full(len(x), 1e9, np.float32)
    for c, u, h, r in zip(C, U, HL, RR):
        w = x - c; s = np.clip(w @ u, -h + r * .5, h - r * .5); out = np.minimum(out, np.linalg.norm(w - s[:, None] * u, axis=1) - r)
    return out

def skin(q):                                                     # the sac we came in is a bowl: its skin stands at this z
    return 292 + (q[:, 0] ** 2 + q[:, 1] ** 2) / 330
if __name__ == "__main__":
    for i, (c, u, h, r) in enumerate(zip(C, U, HL, RR)):
        q = c + np.linspace(-h, h, 25)[:, None] * u; own = [dict(zip("abc", ())) or (np.linalg.norm(q[:, None] - (C[j] + np.linspace(-HL[j], HL[j], 25)[:, None] * U[j])[None], axis=2).min() - r - RR[j]) for j in range(len(C)) if j != i]
        print(i, c, "to the sac's skin %.0f" % (skin(q) - q[:, 2] - r).min(), "to the nucleus %.0f" % (np.linalg.norm(q - [0, 0, -288], axis=1) - 300 - r).min(), "to the camera's path %.0f" % (np.hypot(q[:, 0], q[:, 1]) - r).min(), "to the next one %.0f" % min(own))
