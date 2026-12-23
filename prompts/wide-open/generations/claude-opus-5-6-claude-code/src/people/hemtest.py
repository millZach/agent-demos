"""Is every shirt whole all round? py/bin/python people/hemtest.py -> lowest point per 30 degrees (cm above the ground, rest pose)"""
import numpy as np, wardrobe, core, cast
for k in cast.SEATS:
    for g in wardrobe.cut(k, .0125):
        V, F = g["V"], g["F"]; t = V[:, 2] < 1.15 * cast.person(k).u
        a = np.degrees(np.arctan2(V[:, 0], V[:, 1])) % 360; ok = np.abs(V[:, 0]) < .34; b = core.border(F, len(V)); n = [int(100 * V[ok & (np.abs((a - q + 180) % 360 - 180) < 9), 2].min()) for q in range(0, 360, 30)]; print(k, g["name"], len(V), "edge points", int(b.sum()), n)
