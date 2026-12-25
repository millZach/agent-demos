"""What this scene sets differently from path.py, used by the scene and by all its preparing scripts: the camera from 21.25 s on (camera.json) and the slice, which starts right in front of the mitochondrion."""
import os, json, numpy as np, path
_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'camera.json'); C = json.load(open(_f)); path.KEYS[:] = [k for k in path.KEYS if k[0] < C[0][0] - 1e-6] + [(k[0], np.array(k[1], float), *k[2:]) for k in C]; path._k = None
def slice_(t): """plane y = value; touches the near flank at 18.43 s (0.3 s earlier than in the preview: there little moved)"""; return -2.60 + 2.60 * path.ease(t, 18.25, 19.75)
path.slice_ = slice_
