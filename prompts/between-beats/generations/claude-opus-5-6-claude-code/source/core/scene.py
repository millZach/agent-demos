"""core: the nucleus, the proton, and what lies beyond. Frames 2130 to 2700. Everything is one field in field.osl, drawn by a pane before the lens (kit.py)."""
import os
import numpy as np
import kit, zoom
UNIT = 1e-15
HERE = os.path.dirname(os.path.abspath(__file__))


def bodies():
    """Twelve soft bodies crowded round C, one of them at the target."""
    c = np.array([.25, -.18, -1.75]); r = np.random.default_rng(12); p = c + r.normal(size=(12, 3)) * 1.2; p[0] = 0
    for k in range(4000):
        d = p[:, None] - p[None]; l = np.linalg.norm(d, axis=2) + np.eye(12) * 9; push = (np.clip(1.42 - l, 0, 1) / l)[..., None] * d; p += .25 * push.sum(1) + .02 * (c - p); p[0] = 0
    return p, c


def consts():
    p, c = bodies(); f = lambda a: ", ".join(f"{x:.4f}" for x in a); r = np.random.default_rng(5)
    return f"#define CX {{{f(p[:, 0])}}}\n#define CY {{{f(p[:, 1])}}}\n#define CZ {{{f(p[:, 2])}}}\n#define CK {{{', '.join(str(i % 2) for i in range(12))}}}\n#define CP {{{f(r.uniform(0, 6.28, 12))}}}\n"


def build(q):
    return kit.stage(f"{HERE}/field.osl", consts())


def animate(S, f0, f1):
    kit.keys(S, f0, f1, UNIT)


def opening(t):
    """Deeper focus in the storm, so that the near ropes keep their form."""
    return zoom.OPEN * (1 - .30 * zoom.smooth(39.4, 40.2, t) * (1 - zoom.smooth(42.0, 43.0, t)))
