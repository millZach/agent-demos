"""Measured glide frame by frame (the lead's own measure, lead/motion.py). On the farm:  py/bin/python space/glides.py DIR FROM TO [step]"""
import sys, os
a = sys.argv; sys.path.insert(0, "lead"); import motion as m, numpy as np
from multiprocessing import Pool
if __name__ == "__main__":
    with Pool(4) as p: r = p.map(m.one, range(len(m.fr)))
    print(" ".join(f"{int(q[0])}:{q[1]:.2f}/{q[2]:.2f}" for q in r if q[1] == q[1]))
