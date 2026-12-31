"""The cloth that is drawn over the village: the big net, refined and lifted clear (packed.py), and after it the points of the fine piece. One list of points, always in the same order."""
import os
import numpy as np
import packed


def load(path):
    path = str(path); a = packed.load(path).reshape(-1, 3); f = os.path.join(os.path.dirname(path), 'f' + os.path.basename(path)[1:]); return np.concatenate([a, np.load(f).reshape(-1, 3)]) if os.path.exists(f) else a
