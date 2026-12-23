"""Who stands in the row of us. Used by bake_heads.py, bake_people.py, bake_veil.py (processor) and tm_us.py (Blender).
i runs along the row: whole tens of GAP are the ten clear people, everything between them is veil."""
import numpy as np
GAP = 14
AGE = [1.4, 4.2, 9, 15, 25, 33, 45, 60, 75, 88]
KEY = [GAP * k for k in range(len(AGE))]
N = KEY[-1] + 1
NAMES = ["first steps", "running, 4", "jumping, 9", "dancing, 15", "25", "us now", "45", "60", "75", "88, open arms"]


def age(i): return float(np.interp(i, KEY, AGE))


def child(a): return float(np.interp(a, [1.4, 4.2, 9, 15, 19], [1, .74, .42, .13, 0]))
def old(a): return float(np.interp(a, [38, 45, 60, 75, 88], [0, .16, .48, .80, 1]))
