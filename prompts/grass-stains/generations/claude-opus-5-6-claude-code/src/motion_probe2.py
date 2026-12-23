"""Reads the PUBLISHED files back and prints where things are."""
import numpy as np, json, hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton as S, terrain as TR
from motion_lib import phone_path, SUB
c = "/work/grass/cache/"; z = np.load(c + "motion.npz"); M = z["M"]; h = lambda f: hashlib.sha1(open(f, "rb").read()).hexdigest()[:10]
print({k: (z[k].shape, str(z[k].dtype), bool(np.isfinite(z[k]).all())) for k in ("M", "ear", "iris", "gaze")}, "same as v3:", h(c + "motion.npz") == h(c + "motion_v3.npz") == h("motion_new.npz"), "v1/v2 kept:", [os.path.exists(c + f"motion_v{i}.npz") for i in (1, 2)])
st = np.load(c + "stamps_robot.npy"); ev = json.load(open(c + "events.json")); ct = np.load(c + "contacts.npz"); print("stamps", st.shape, bool(np.isfinite(st).all()), "events", len(ev), "contacts", {k: ct[k].shape for k in ct.files}, "smear", ct["smear"] if "smear" in ct.files else None)
for f, p in ((720, "pelvis"), (720, "head"), (840, "head"), (960, "pelvis"), (960, "head"), (1150, "pelvis"), (1150, "head"), (1290, "pelvis"), (1439, "pelvis")):
    q = M[f, S.INDEX[p], :, 3]; print(f, round(f / 30, 2), p, np.round(q, 2), "over soil", round(float(q[2] - TR.height(q[0], q[1])), 3))
E = np.linalg.norm(M[1:, S.INDEX["pelvis"], :, 3] - M[:-1, S.INDEX["pelvis"], :, 3], axis=1) * 30; print("pelvis below 0.1 m/s from", round((np.where(E[600:700] > .1)[0].max() + 601) / 30, 2))
F = np.linalg.norm(M[1:, S.INDEX["foot_L"], :, 3] - M[:-1, S.INDEX["foot_L"], :, 3], axis=1) * 30; k = np.where(F[640:780] > .05)[0] + 640; print("left foot moves at", np.round(k[[0, -1]] / 30, 2), "still gaps", np.round(k[1:][np.diff(k) > 3] / 30, 2))
