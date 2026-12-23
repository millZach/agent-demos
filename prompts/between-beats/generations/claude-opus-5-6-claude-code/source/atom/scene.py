"""atom: inside the atom. Frames 1860 to 2230. One field in field.osl, drawn by a pane before the lens (kit.py). From 2130 on it thins to nothing over core."""
import os
import kit
UNIT = 1e-12
HERE = os.path.dirname(os.path.abspath(__file__))


def build(q):
    return kit.stage(f"{HERE}/field.osl")


def animate(S, f0, f1):
    kit.keys(S, f0, f1, UNIT)
