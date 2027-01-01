"""acting: weights of the face shapes at step k (120 a second). Speech times measured on sound/line_cheater_3.wav where cache/mix6.wav plays it; laughter from laugh_both.wav."""
import numpy as np
ss = lambda x: float(np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)))
def kf(t, *p):
    """eased track: (time, value) pairs"""
    if t <= p[0][0]: return p[0][1]
    for (a, x), (b, y) in zip(p, p[1:]):
        if t <= b: return x + (y - x) * ss((t - a) / (b - a))
    return p[-1][1]
def bell(t, a, b, c, d): return ss((t - a) / (b - a)) * (1 - ss((t - c) / (d - c)))
def slow(t, f, s): return .5 * np.sin(6.283 * f * t + s) + .3 * np.sin(6.283 * f * 2.3 * t + 1.7 * s) + .2 * np.sin(6.283 * f * 4.1 * t + 2.9 * s)
def blinks(t, s):
    v = 0.
    for i in range(int(t / 2.9) - 1, int(t / 2.9) + 2):
        r = np.sin(i * 91.7 + s * 37.1) * 43758.5453; r -= np.floor(r); c = 2.9 * i + 2.2 * r; v = max(v, bell(t, c - .065, c - .01, c + .02, c + .15))
    return v
# puffs of laughter (start, strength), read off the loudness of the recording
PUFF = {"woman": [(41.18, .4), (41.53, 1.), (41.68, .8), (41.84, .6), (42.02, .4), (42.60, .25), (43.04, .3), (44.42, .7), (44.58, .7), (44.70, .8), (44.84, .7)], "man": [(41.30, .3), (41.75, .3), (42.15, .3), (42.52, .7), (42.70, 1.), (42.86, .6), (43.06, .9), (43.28, .5), (43.95, .25), (44.44, .4), (44.66, .6), (44.88, .8)]}
def puff(who, t): return sum(a * bell(t, c - .05, c + .03, c + .06, c + .20) for c, a in PUFF[who])
def weights(who, k):
    """soft mean over +-3 steps, so that no muscle snaps"""
    out = {}
    for d, g in ((-3, .06), (-2, .12), (-1, .19), (0, .26), (1, .19), (2, .12), (3, .06)):
        for n, v in _raw(who, k + d).items(): out[n] = out.get(n, 0) + g * v
    return out
def _raw(who, k):
    t = k / 120.; W = {}; s = 1.3 if who == "woman" else 4.1
    def add(n, v, lr=None):
        if lr is None: W[n] = W.get(n, 0) + float(v)
        else: W[n + "Left"] = W.get(n + "Left", 0) + float(v) * (1 + lr); W[n + "Right"] = W.get(n + "Right", 0) + float(v) * (1 - lr)
    asy = (.07 if who == "woman" else -.055) + .04 * slow(t, .31, s)
    # breathing: calm effort during the ride, hard panting when they stop
    hard = ss((t - 39.6) / .7); per = 1.55 - .75 * hard; ph = 6.283 * (min(t, 39.6) / 1.55 + max(t - 39.6, 0) / per) + s * 2; br = .5 + .5 * np.sin(ph); laugh = kf(t, (40.95, 0), (41.30, 1)); talk = bell(t, 43.28, 43.36, 44.32, 44.42) if who == "woman" else 0.
    pant = (1 - laugh) * (1 - talk); add("jawOpen", pant * (.10 + .05 * br + .03 * slow(t, .2, s) + hard * (.17 + .13 * br))); add("mouthLowerDown", pant * .04, .05); add("mouthUpperUp", pant * (.08 + .10 * hard), .1); add("mouthSmile", pant * .22 * hard, .1); add("x_smile", pant * .22 * hard, .1); add("mouthFunnel", pant * .10 * hard * br); add("mouthStretch", pant * .12 * hard, .1); add("eyeSquint", .14 * (1 - laugh), .05); add("x_breath", (.3 + .7 * hard) * br * (1 - talk)); add("browDown", .10 * (1 - laugh), 0)
    P = puff(who, t); b = blinks(t, s); 
    if who == "woman":
        # a gasp first, then the open laugh, then a smile that cannot believe it
        wow = bell(t, 40.72, 40.98, 41.30, 41.62); lg = laugh * (1 - .55 * talk); sm = laugh * kf(t, (41.0, .15), (41.32, .35), (41.62, 1.08), (42.1, 1.0), (42.5, .74), (42.95, .84), (43.3, .62), (43.5, .50), (44.3, .60), (44.55, 1.10), (45, 1.05)) + .05 * slow(t, .7, s) * laugh
        add("jawOpen", wow * .34 + lg * (1 - talk) * (kf(t, (41.1, .10), (41.45, .24), (41.65, .34), (42.05, .24), (42.45, .12), (43.0, .15), (43.25, .10), (44.4, .16), (44.62, .38), (45, .30)) + .15 * P)); add("browInnerUp", wow * .95 + laugh * kf(t, (41.6, .30), (42.3, .55), (43.2, .45), (44.4, .30)) + .15 * talk); add("browOuterUp", wow * .85 + laugh * kf(t, (41.6, .15), (42.3, .42), (43.2, .35), (44.4, .15)) + .15 * talk, .12); add("eyeWide", wow * .8 + .2 * bell(t, 42.2, 42.5, 43.2, 43.4), 0); add("mouthFunnel", wow * .18); lip = 1.22 - .97 * talk
        # You little cheater!
        A = bell(t, 43.31, 43.37, 43.40, 43.47); you = bell(t, 43.48, 43.60, 43.66, 43.77); li = bell(t, 43.73, 43.80, 43.84, 43.89); d1 = bell(t, 43.84, 43.865, 43.875, 43.90); tl = bell(t, 43.87, 43.905, 43.945, 43.99); ch = bell(t, 43.95, 44.00, 44.05, 44.11); ea = bell(t, 44.05, 44.12, 44.20, 44.25); te = bell(t, 44.22, 44.248, 44.258, 44.28); er = bell(t, 44.255, 44.285, 44.32, 44.42)
        add("aa_ah_ax_01", A * .9); add("jawOpen", A * .14 + you * .05 + li * .13 + tl * .07 + ch * .04 + ea * .12 + er * .17); add("w_uw_07", you * .95); add("mouthPucker", you * .35); add("mouthFunnel", you * .20 + ch * .55 + er * .15); add("l_14", li * .7 + tl * .8); add("y_iy_ih_ix_06", li * .5 + ea * .95); add("d_t_n_19", d1 * .8 + te * .8); add("sh_ch_jh_zh_16", ch * .9); add("er_05", er * .55); add("mouthLowerDown", (li + ea) * .25, .08); add("mouthUpperUp", (li + ea + er) * .28, .12); sm *= 1 - .75 * you - .35 * ch
    else:
        # a wide grin, teeth together; the real laugh comes when he points (42.5)
        lg = laugh; lip = 1.30; sm = laugh * (kf(t, (41.0, .35), (41.5, .92), (42.3, .98), (42.7, 1.12), (43.35, .92), (44.2, .84), (44.6, 1.04), (45, 1.0)) + .05 * slow(t, .6, s)); add("jawOpen", laugh * (kf(t, (41.1, .10), (41.6, .095), (42.35, .10), (42.68, .32), (43.1, .26), (43.45, .11), (44.3, .09), (44.62, .20), (45, .22)) + .13 * P)); add("browOuterUp", .30 * laugh * (.5 + .5 * slow(t, .4, s)), -.4); add("browInnerUp", .12 * laugh)
    add("mouthSmile", .62 * sm, asy); add("x_smile", .95 * sm, asy); add("cheekSquint", .70 * sm + .12 * P * lg, asy); add("mouthUpperUp", lg * lip * (.46 * sm + .10 * P), .10); add("mouthLowerDown", lg * (.24 * lip + .12 * P), .04); add("mouthDimple", .15 * sm, -asy); add("noseSneer", .12 * sm, asy); add("eyeSquint", (.40 if who == "woman" else .58) * sm + .15 * P * lg, .04); add("x_eyes", (.75 if who == "woman" else .95) * sm + .2 * P * lg); add("mouthStretch", .10 * sm, asy)
    add("eyeBlink", max(b * (1 - .35 * sm), .05), 0)
    if who == "woman": add("eyeLookDown", .12 * ss((t - 40.4) / .5), 0)
    else: add("eyeLookDown", .35 * ss((t - 40.4) / .5), 0)
    out = {}
    for n, v in W.items():
        if n in ("x_smile", "x_eyes", "x_breath") or abs(v) > 1e-4: out[n] = v
    return out
