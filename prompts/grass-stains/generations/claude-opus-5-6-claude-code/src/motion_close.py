"""Close pictures: python motion_close.py file.npz  -> c_phone.jpg (what the phone sees), c_push.jpg, c_side.jpg, c_hand.jpg"""
import numpy as np, sys, json, os, cv2
import motion_view as V
from motion_lib import *
d = np.load(sys.argv[1]); M = d["M"].astype(float); ear = d["ear"]; I = S.INDEX; pick = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_pick.json"))); ph = pick["phone"]; ph = np.array([ph[0], ph[1], TR.height(ph[0], ph[1]) + ph[2]])
def strip(job):
    out, fr, eye, at, fov, W, H, cols = job; cv2.setNumThreads(1); ims = []
    for f in fr: e, a = eye(f), at(f); ims.append(V.frame(M, ear, f, V.camera(e, a, fov, W, H), f"{f} {f/30:.2f}s", 1.6))
    while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(out, np.vstack([np.hstack(ims[r:r + cols]) for r in range(0, len(ims), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
P = lambda p: (lambda f: M[f, I[p], :, 3]); pel = P("pelvis"); mid = lambda f: (M[f, I["chest"], :, 3] + M[f, I["shin_R"], :, 3]) / 2; hd = lambda f: M[f, I["index3_R"], :, 3]
eyeside = lambda f: M[f, I["head"], :, 3] + np.array([-.42, .02, .06])
pq = phone_path(.02); pq = pq[::SUB] if pq is not None else np.tile(ph, (1440, 1))
J = [("c_eye.jpg", list(range(1080, 1200, 8)), lambda f: pq[f], lambda f: M[f, I["head"], :3, :3] @ np.array([0, .05, .09]) + M[f, I["head"], :, 3], 34, 300, 260, 5), ("c_pass.jpg", range(1212, 1272, 4), lambda f: pq[f], lambda f: M[f, I["chest"], :, 3], 70, 300, 200, 5), ("c_ear.jpg", list(range(780, 860, 8)) + list(range(860, 940, 8)), lambda f: M[f, I["pelvis"], :, 3] + [-.35, -1.5, 1.0], lambda f: M[f, I["head"], :, 3] + [0, 0, .05], 38, 300, 240, 5), ("c_knee.jpg", range(930, 1080, 15), lambda f: ph, mid, 62, 380, 300, 5), ("c_phone.jpg", range(1130, 1230, 5), lambda f: ph, mid, 62, 380, 300, 5), ("c_push.jpg", range(786, 906, 8), lambda f: pel(f) + [2.0, .3, .55], lambda f: pel(f) + [0, 0, .15], 38, 380, 260, 5),
     ("c_hand.jpg", [960, 975, 990, 1005, 1026, 1032, 1038, 1044, 1050, 1056, 1062, 1068, 1074, 1080, 1086, 1092, 1098, 1104, 1120, 1140], lambda f: ph + np.array([.0, .28, .02]), hd, 30, 380, 300, 5), ("c_scr.jpg", range(1194, 1269, 5), lambda f: pel(f) + [2.4, -.3, .5], lambda f: pel(f) + [0, 0, .15], 38, 380, 260, 5),
     ("c_scr2.jpg", range(1194, 1269, 5), lambda f: pel(f) + [-1.6, -2.0, .7], lambda f: pel(f) + [0, 0, .15], 38, 380, 260, 5), ("c_top.jpg", range(690, 870, 12), lambda f: pel(f) + [.5, -1.6, 1.4], pel, 42, 380, 260, 5)]
if __name__ == "__main__":
    ps = []
    for j in J:
        q = os.fork()
        if q == 0: strip(j); os._exit(0)
        ps.append(q)
    for q in ps: os.waitpid(q, 0)
