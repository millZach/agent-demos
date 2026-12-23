"""Prints where the stranger's eyes are (room metres) from the baked performance of `face`: py/bin/python butterfly/manhead.py"""
import numpy as np
d = np.load("/root/work/wideopen/out/face/man_late.npz"); k = [n for n in d.files if "head" in n.lower()]; T = d["T6"] if "T6" in d.files else None; print(d.files, k)
for t in (58.2, 58.5, 58.8, 59.2, 59.6, 60, 60.5, 61, 62, 63, 63.4, 63.8, 64.2, 64.6):
    i = int(round((t - T[0]) * 60)); print(t, np.round(d["head"][i][:3, 3], 2), "looks", np.round(d["head"][i][:3, 1], 2))
