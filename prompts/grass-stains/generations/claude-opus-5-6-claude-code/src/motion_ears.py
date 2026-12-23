"""Grass Stains: ears, aperture and eye direction for the whole film, from the finished body movement (120 Hz)."""
import numpy as np
from motion_lib import *
import wind as W
def build(M, inf):
    t = TT; n = len(t); H = M[:, S.INDEX["head"]]; R = H[:, :, :3]; top = H[:, :, 3] + ap(R, np.broadcast_to([0, 0, .15], (n, 3))); v = np.gradient(smooth(top, .012), axis=0) * HZ; a = np.gradient(smooth(v, .012), axis=0) * HZ
    k = np.clip((top[:, 2] - TR.height(top[:, 0], top[:, 1])) / 1.3, .12, 1.1) ** .35; w2 = np.stack([W.wind(top[i::40, 0], top[i::40, 1], t[i::40]) for i in (0,)][0:1]); w2 = np.stack([np.interp(t, t[::40], w2[0][:, c]) for c in range(2)], -1) * k[:, None]
    air = np.concatenate([w2, np.zeros((n, 1))], 1) - v; loc = ap(tr(R), air); al = np.clip(ap(tr(R), a + np.array([0, 0, 0.])), -60, 60)
    K = lambda ks, m="m": keys(t, ks, m); D = np.radians; ear = np.zeros((n, 2, 3))
    # wished pose (attention): swivel, lift, curl
    sR = K([(0, .25), (.95, .3), (1.22, 2.35), (1.95, 2.35), (2.25, .0), (3.3, -.1), (4, .15), (8.2, .2), (8.5, 0), (9.2, 0), (22.6, .4), (26.1, .4), (26.45, .1), (27.0, .9), (27.5, .1), (28.2, .1), (29.6, -.1), (30.6, .1), (31.5, -.45), (34.9, -.45), (35.4, -.3), (36.5, .1), (37.4, .05), (38.7, .3), (39.0, .0), (39.45, 0), (39.62, .22), (39.9, 0), (48, .1)])
    sL = K([(0, -.2), (1.5, -.2), (1.75, -.5), (2.2, 0), (3.3, .2), (4, -.15), (8.2, -.2), (8.6, 0), (9.2, 0), (22.6, -.4), (27.1, -.4), (27.5, -.1), (28.2, 0), (29.6, 0), (30.7, -.9), (31.3, -.2), (31.7, .45), (34.9, .45), (35.4, .3), (36.4, -.15), (37.4, -.05), (38.9, -.3), (39.25, 0), (39.5, 0), (39.68, -.35), (39.95, 0), (41.3, 0), (41.65, -1.1), (42.25, -.1), (48, -.1)])
    lR = K([(0, .10), (2.1, .06), (3, .1), (4, .12), (8.2, .1), (8.5, 0), (9.2, .15), (19, .3), (19.4, .9), (22.6, 1.35), (26.18, 1.35), (26.66, -1.0), (27.3, -.90), (28.2, -.95), (28.9, -.1), (29.5, .30), (30.6, .15), (31.6, .30), (32.6, .42), (34, .38), (35.4, .10), (36.6, .12), (37.35, -.06), (37.9, .0), (38.35, .60), (38.76, .66), (38.98, -.26), (39.35, -.14), (39.62, -.05), (39.9, .05), (40.6, .5), (42, .35), (48, .30)])
    lL = K([(0, .16), (2.1, .06), (3, .1), (4, .14), (8.2, .1), (8.55, 0), (9.2, .15), (19, .3), (19.4, .9), (22.6, 1.3), (27.18, 1.3), (27.68, -1.05), (28.2, -.95), (28.9, -.05), (29.5, .35), (30.7, .2), (31.7, .42), (32.7, .30), (34, .45), (35.5, .06), (36.7, .22), (37.4, -.04), (37.9, .04), (38.4, .66), (39.0, .70), (39.23, -.28), (39.5, -.14), (39.9, .05), (40.6, .5), (42, .35), (48, .30)])
    cR = K([(0, .10), (22.6, .3), (26.2, .7), (26.7, -.15), (28.2, -.1), (29.2, .1), (31, .1), (37.4, 0), (48, .1)]); cL = K([(0, .12), (22.6, .3), (27.2, .7), (27.7, -.15), (28.2, -.1), (29.2, .1), (31, .1), (37.4, 0), (48, .1)])
    for i, (s, sw, li, cu) in enumerate((("R", sR, lR, cR), ("L", sL, lL, cL))):
        k_ = KS[s]; fl = .5 + .5 * np.tanh((np.linalg.norm(loc, axis=1) - 3) / 2.5); back = -loc[:, 1]; q = np.clip(back, -9, 12); push = 1.35 * (1 - np.exp(-(np.clip(q, 0, None) / 5.2) ** 2)) - .5 * (1 - np.exp(-(np.clip(-q, 0, None) / 5) ** 2))
        lying = np.clip(1 - (top[:, 2] - TR.height(top[:, 0], top[:, 1])) / .30, 0, 1); flut = fl * (.10 * noise(t, 400 + i, 5.5) + .05 * noise(t, 410 + i, 9))
        aim = li + (1.42 - li) * np.clip(push, -.35, 1) * np.where(li < 1.4, 1, 0) + flut - .010 * al[:, 1] + .004 * al[:, 2]; lift = spring(aim, 3.4 + .25 * i, .30); lift = np.where(lift > 1.62, 1.62 + .25 * np.tanh((lift - 1.62) / .25), lift); lift = np.maximum(lift, -.45 - .9 * ramp(t, 26, 26.3) * (1 - ramp(t, 28.4, 29.2)))
        tw = .03 * noise(t, 420 + i, .7) + .25 * bump(t, 5.2 + i * .9, 5.3 + i * .9, 5.6 + i * .9) * -k_ + .3 * bump(t, 33.4 - i * .3, 33.5 - i * .3, 33.8 - i * .3) * k_
        ear[:, i, 0] = spring(sw + tw + k_ * .15 * push + .06 * fl * noise(t, 430 + i, 3), 4.2, .55); ear[:, i, 1] = lift; ear[:, i, 2] = np.clip(cu + spring(aim - lift, 5, .3) * .9 + .35 * np.clip(push, -.3, 1) + .12 * fl * noise(t, 440 + i, 6), -.5, 1.4)
    ir = K([(0, .20), (2.6, .20), (2.95, .42), (3.4, .42), (3.8, .22), (8.2, .2), (8.5, .42), (9.3, .3), (12.3, .3), (12.6, .6), (13.6, .33), (16.2, .33), (16.6, .62), (17.6, .35), (18.95, .4), (19.15, .85), (21, .5), (22.6, .35), (26, .35), (28.3, .4), (30.5, .40), (31.4, .34), (32.6, .30), (33.6, .42), (35.0, .42), (35.4, .26), (36.6, .34), (37.38, .34), (37.95, .97), (38.3, .92), (38.75, .55), (38.95, .55), (39.28, 1.0), (39.9, .9), (40.4, .55), (48, .42)])
    iris = np.stack([np.clip(spring(ir + .012 * noise(t, 450 + i, 1.1), 5.5, .55), .05, 1) for i in range(2)], -1)
    # small quick eye moves, held between
    r = np.random.default_rng(31); gz = np.zeros((n, 2)); T_, V_ = [0.], [np.zeros(2)]
    while T_[-1] < 48: T_.append(T_[-1] + r.uniform(.35, 1.5)); V_.append(r.normal(0, [.09, .05]))
    j = np.searchsorted(T_, t, "right") - 1; tv = np.array(T_)[j]; u = mj((t - tv) / .06)[:, None]; V_ = np.array(V_); gz = V_[np.maximum(j - 1, 0)] * (1 - u) + V_[j] * u
    calm = 1 - .80 * ((t > 36.5) & (t < 40.0)) ; gz = gz * smooth(calm.astype(float), .05)[:, None]
    lead = rotvec(tr(R) @ R[np.minimum(np.arange(n) + 14, n - 1)]); gz[:, 0] += np.clip(lead[:, 2], -.3, .3) * .8; gz[:, 1] += np.clip(lead[:, 0], -.25, .25) * .8        # eyes arrive before the head
    pp = phone_path(.05)
    if pp is not None:                                                               # while it looks at the friend the eyes rest exactly on the phone, with only tiny shifts
        c = H[:, :, 3] + ap(R, np.broadcast_to([0, .05, .09], (n, 3))); v_ = ap(tr(R), nrm(pp - c)); aim_ = np.stack([np.arctan2(-v_[:, 0], v_[:, 1]), np.arcsin(np.clip(v_[:, 2], -1, 1))], -1)
        w = (ramp(t, 30.7, 30.8) * (1 - ramp(t, 31.05, 31.13)) + ramp(t, 36.44, 36.54) * (1 - ramp(t, 38.60, 38.68)) + ramp(t, 39.42, 39.50) * (1 - ramp(t, 39.78, 39.86)))[:, None]; gz = gz * (1 - w) + (aim_ + .16 * V_[np.maximum(j - 1, 0)] * (1 - u) + .16 * V_[j] * u) * w; k_ = (t > 36.6) & (t < 38.55); print("eyes on the phone 36.6 to 38.55 s: head is off by at most (deg)", np.round(np.degrees(np.abs(aim_[k_]).max(0)), 1), "eye rotation max", np.round(np.degrees(np.abs(gz[k_]).max(0)), 1), "head turn speed max (deg/s)", round(float(np.degrees(np.linalg.norm(rotvec(tr(R[:-1]) @ R[1:]), axis=1)[k_[1:]].max() * HZ)), 1))
    return ear, iris, np.clip(gz, -.42, .42) * [1, -1]                               # robot.py turns the eye DOWN for a positive second number
