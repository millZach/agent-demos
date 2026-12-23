import sys, numpy as np, motion_view as V, motion_hand as HA
from motion_lib import *
from motion_run import arm_controls
import motion_mocap as MO
st, k0, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; d = MO.load(st); r = max(d["runs"], key=len); r = r[k0:k0 + 13]; i = np.arange(r[0][0], r[-1][0]); n = len(i)
P = np.tile([3., 30., 0], (n, 1)); P[:, 2] = TR.height(3., 30.) + 1.2; C = dict(pel_p=P, pel_R=d["pelvis"][i], chest_R=d["chest"][i], head_R=d["head"][i]); cp = P + ap(C["pel_R"], np.tile(PV["chest"] - PV["pelvis"], (n, 1)))
for s in "RL":
    w = d["w_" + s][i] + np.array([0, .12, .08]); arm_controls(C, s, cp, C["chest_R"], d["u_" + s][i], w, d["fl_" + s][i]); hip = P + ap(C["pel_R"], np.tile(PV["thigh_" + s] - PV["pelvis"], (n, 1)))
    C["foot_p_" + s] = hip + d["ank_" + s][i] * LEGMAX * .985; C["foot_R_" + s] = rx(d["pit_" + s][i] + .45); C["knee_" + s] = d["knee_" + s][i] * .3 + np.array([0, 1., .2]); C["toe_" + s] = np.zeros(n); C["hand_R_" + s] = rx(np.full(n, .1)); C["grip_" + s] = np.tile(HA.GRIPS["run"], (n, 1))
root, L, _ = solve(C); M = fk(root, L); q = np.linspace(0, n - 1, 33)[:-1].astype(int); V.sheet(M[q], None, range(32), out, "qf", 170, 200, cols=16, scale=.95); 
