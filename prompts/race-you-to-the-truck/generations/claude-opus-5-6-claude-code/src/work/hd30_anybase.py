"""the head that glasses, straps and hair are built on: my old one, or with FC=1 in the environment the face of fc30 (lib/fc30_<who>.npz)"""
import os, numpy as np
L = "/root/collie/lib/"; FC = bool(os.environ.get("FC")); SUF = "f" if FC else ""
def load(who):
    if not FC: return np.load(L + "hd30_%s_base.npz" % who)
    D = np.load(L + "fc30_%s.npz" % who); F = np.load(L + "hd30_fit.npz"); ix = D["skin_ix"]; o = np.concatenate([np.eye(3), -np.eye(3)]) * .0125
    import cv2; v = D["v"][ix].astype(float); m = D["lm"][48:60]; poly = (m[:, [0, 2]] * 1000).astype(np.float32); lip = np.zeros(len(v)); fr = np.flatnonzero((np.abs(v[:, 0]) < .045) & (np.abs(v[:, 2] - m[:, 2].mean()) < .03) & (v[:, 1] > m[:, 1].min() - .012))
    for i in fr: lip[i] = np.clip(.5 + cv2.pointPolygonTest(poly, (float(v[i, 0] * 1000), float(v[i, 2] * 1000)), True) / 1.5, 0, 1)
    return dict(skin_v=D["v"][ix], skin_lt=D["skin_lt"], skin_lv=D["skin_q"], skin_ears=np.clip((D["a_ear"][ix] - .55) / .5, 0, 1), skin_lips=lip, skin_t=D["t"][ix], skin_d=D["e"][:, ix], names=D["en"], eyes_v=np.concatenate([F[who + "_eye_r"] + o, F[who + "_eye_l"] + o]).astype(np.float32))
