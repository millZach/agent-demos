"""bash folk/py headpitch.py who:kind ...    how far every head is tipped back (+) or forward (-), degrees, over the 16 phases"""
import sys, numpy as np, crew
from fbody import IX
for a in sys.argv[1:]:
    w, k = a.split(":"); L = [np.degrees(np.arcsin(crew.bones(w, k, i / 16)[IX["head"]][2, 1])) for i in range(16)]; print(a, " ".join("%4.0f" % x for x in L))
