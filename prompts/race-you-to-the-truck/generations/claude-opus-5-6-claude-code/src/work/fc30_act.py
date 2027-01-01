"""fc30_act.py: the acting: weights of the measured face shapes (ARKit names, _L = the person's left) at step k of the film's clock (120 a second).
weights(who, k) -> dict;  strap(who, k) -> {"jawOpen": x} for hd30.Head.pose(..., w=), so that the chin strap follows this jaw.
Speech and laughter times read off cache/mix6.wav (same as hd30_act.py)."""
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
def both(W, n, v, a=0.):
    """a > 0: stronger on the person's left"""
    W[n + "_L"] = W.get(n + "_L", 0) + float(v) * (1 + a); W[n + "_R"] = W.get(n + "_R", 0) + float(v) * (1 - a)
def one(W, n, v): W[n] = W.get(n, 0) + float(v)
def laugh(sm, jaw, a=.08, W=None, lips=1., flat=.12, up=.86):
    """sm: strength of the smile (1 = full laugh), jaw: opening (1 = 33 mm).  The whole face takes part: cheeks, lids, nose, upper lip, corners back, chin"""
    W = {} if W is None else W; o = min(jaw / .3, 1.3); both(W, "mouthSmile", up * sm, a); both(W, "cheekSquint", 1.0 * sm, a); both(W, "cheekRaiser", .70 * sm, a); both(W, "eyeSquint", .80 * sm); both(W, "eyeBlink", .20 * sm); both(W, "noseSneer", .17 * sm, -a); both(W, "mouthUpperUp", lips * (.42 + .16 * o) * sm, a * .8); both(W, "mouthLowerDown", lips * (.10 + .12 * o) * sm, -a); both(W, "mouthStretch", .52 * sm, a * .7); both(W, "mouthDimple", .30 * sm, -a); both(W, "browDown", .10 * sm); both(W, "mouthFrown", flat * sm); one(W, "mouthRollUpper", .16 * sm); one(W, "mouthShrugUpper", .10 * sm); one(W, "jawOpen", jaw); one(W, "x_flare", .75 * sm + .35 * o * sm); one(W, "x_apple", 1.0 * sm); return W
# puffs of laughter (start, strength), read off the loudness of the recording
PUFF = {"woman": [(41.18, .4), (41.53, 1.), (41.68, .8), (41.84, .6), (42.02, .4), (42.60, .25), (43.04, .3), (44.42, .7), (44.58, .7), (44.70, .8), (44.84, .7)], "man": [(41.30, .3), (41.75, .3), (42.15, .3), (42.52, .7), (42.70, 1.), (42.86, .6), (43.06, .9), (43.28, .5), (43.95, .25), (44.44, .4), (44.66, .6), (44.88, .8)]}
def puff(who, t): return sum(a * bell(t, c - .05, c + .03, c + .06, c + .20) for c, a in PUFF[who])
def strap(who, k): return {"jawOpen": max(0., weights(who, k).get("jawOpen", 0.) * 1.15)}
def weights(who, k):
    """soft mean over +-3 steps, so that no muscle snaps"""
    out = {}
    for d, g in ((-3, .06), (-2, .12), (-1, .19), (0, .26), (1, .19), (2, .12), (3, .06)):
        for n, v in _raw(who, k + d).items(): out[n] = out.get(n, 0) + g * v
    return out
def _raw(who, k):
    t = k / 120.; W = {}; w = who == "woman"; s = 1.3 if w else 4.1; asy = (.19 if w else -.17) + .05 * slow(t, .31, s)
    # calm effort during the ride, hard panting when they stop
    hard = ss((t - 39.6) / .7); per = 1.55 - .75 * hard; ph = 6.283 * (min(t, 39.6) / 1.55 + max(t - 39.6, 0) / per) + s * 2; br = .5 + .5 * np.sin(ph); on = kf(t, (40.95, 0), (41.35, 1)); talk = bell(t, 43.28, 43.36, 44.32, 44.42) if w else 0.
    pant = (1 - on) * (1 - talk); one(W, "jawOpen", pant * (.085 + .045 * br + .025 * slow(t, .2, s) + hard * (.13 + .11 * br))); both(W, "mouthUpperUp", pant * (.10 + .14 * hard), .1); both(W, "mouthLowerDown", pant * (.06 + .10 * hard), -.1); both(W, "mouthSmile", pant * (.03 + .24 * hard), asy); both(W, "mouthStretch", pant * .16 * hard, .1); both(W, "cheekSquint", pant * (.10 + .20 * hard), .1); both(W, "eyeSquint", .18 * (1 - on)); both(W, "noseSneer", pant * (.03 + .08 * hard * br)); one(W, "mouthFunnel", pant * .08 * hard * br); both(W, "browDown", .10 * (1 - on))
    P = puff(who, t); b = blinks(t, s)
    if w:
        # a gasp first, then the open laugh of disbelief, then the call with the smile still in it, then the laugh with the head back
        wow = bell(t, 40.72, 40.98, 41.28, 41.60); sm = on * (kf(t, (41.0, .10), (41.32, .35), (41.62, 1.02), (42.1, .98), (42.5, .74), (42.95, .86), (43.3, .66), (43.5, .52), (44.3, .62), (44.55, 1.05), (45, 1.02)) + .05 * slow(t, .7, s)); jaw = on * (1 - talk) * (kf(t, (41.1, .12), (41.45, .16), (41.575, .34), (41.65, .22), (41.725, .33), (41.805, .20), (41.885, .28), (41.975, .17), (42.065, .23), (42.25, .13), (42.5, .11), (42.645, .17), (42.85, .11), (43.085, .17), (43.25, .10), (44.38, .14), (44.465, .33), (44.545, .21), (44.625, .37), (44.69, .25), (44.745, .37), (44.82, .25), (44.885, .36), (44.98, .22), (45.08, .28)) + .05 * P) + wow * .30
        both(W, "browInnerUp", wow * .80 + on * kf(t, (41.6, .25), (42.3, .45), (43.2, .38), (44.4, .22)) + .12 * talk); both(W, "browOuterUp", wow * .70 + on * kf(t, (41.6, .10), (42.3, .34), (43.2, .30), (44.4, .10)) + .12 * talk, .15); both(W, "eyeWide", wow * .7); one(W, "mouthFunnel", wow * .15)
        # You little cheater!
        you = bell(t, 43.40, 43.53, 43.62, 43.75); y0 = bell(t, 43.31, 43.38, 43.41, 43.50); li = bell(t, 43.73, 43.80, 43.84, 43.89); d1 = bell(t, 43.83, 43.865, 43.878, 43.915); tl = bell(t, 43.87, 43.905, 43.945, 43.99); ch = bell(t, 43.95, 44.00, 44.05, 44.11); ea = bell(t, 44.05, 44.12, 44.20, 44.25); te = bell(t, 44.195, 44.243, 44.262, 44.31); er = bell(t, 44.255, 44.285, 44.32, 44.42)
        jaw += talk * .035 + y0 * .06 + you * .045 + li * .18 + tl * .08 + ch * .03 + ea * .19 + er * .17 - .02 * (d1 + te); one(W, "mouthPucker", .46 * you + .14 * ch + .10 * er); one(W, "mouthFunnel", .26 * you + .40 * ch + .24 * er); both(W, "mouthStretch", .28 * y0 + .30 * li + .42 * ea, asy); both(W, "mouthLowerDown", .22 * (li + ea) + .14 * tl); both(W, "mouthUpperUp", .20 * (li + ea) + .14 * er); sm *= 1 - .48 * you - .34 * ch - .15 * er; laugh(sm, jaw, asy, W, 1 - .55 * talk); both(W, "cheekSquint", .10 * P * on, asy); both(W, "mouthUpperUp", .08 * P * on)
        both(W, "eyeLookDown", .25 * ss((t - 40.4) / .5))
    else:
        # a wide grin at once; the real laugh comes when he points (42.5), then it comes back in waves
        sm = on * (kf(t, (41.0, .30), (41.5, .86), (42.3, .92), (42.7, 1.08), (43.35, .88), (43.7, .66), (43.97, .80), (44.2, .58), (44.6, .98), (45, .94)) + .06 * slow(t, .6, s)); lips = .86; jaw = on * (kf(t, (41.1, .08), (41.345, .19), (41.57, .08), (41.795, .20), (42.0, .07), (42.18, .15), (42.38, .06), (42.60, .33), (42.72, .34), (42.80, .19), (42.90, .29), (42.99, .15), (43.10, .25), (43.20, .11), (43.30, .15), (43.42, .07), (43.75, .05), (43.99, .13), (44.14, .035), (44.36, .05), (44.485, .18), (44.585, .08), (44.70, .31), (44.80, .22), (44.92, .33), (45.02, .16)) + .05 * P); both(W, "browOuterUp", .28 * on * (.5 + .5 * slow(t, .4, s)), -.4); both(W, "browInnerUp", .10 * on); laugh(sm, jaw, asy, W, lips, .16, .74); both(W, "cheekSquint", .10 * P * on, asy); both(W, "mouthUpperUp", .06 * P * on); both(W, "eyeLookDown", .35 * ss((t - 40.4) / .5))
    both(W, "eyeBlink", max(b * (1 - .35 * on), .04)); one(W, "x_tongue", min(1., W.get("jawOpen", 0) * 3.6) * (1.15 + .25 * slow(t, 1.1, s))); return {n: v for n, v in W.items() if abs(v) > 1e-4}
# ---------------------------------------------------------------- the same rhythm for the body
_J = {}
def _jaw(who, k):
    """opening of the jaw at whole steps, kept in memory"""
    q = (who, int(k))
    if q not in _J: _J[q] = _raw(who, q[1]).get("jawOpen", 0.)
    return _J[q]
def breath(who, k):
    """-> (mouth, push).  mouth: how far the mouth is open, 0 closed .. 1 widest of the film.  push: -1 air is drawn in .. 0 .. +1 air is thrown out (a "ha", a stressed syllable).
    Read off this very jaw, so shoulders and chest shake in time with the face.  No Blender needed, k may lie between steps"""
    if k != int(k): a, b = breath(who, np.floor(k)), breath(who, np.floor(k) + 1); f = k - np.floor(k); return tuple(float(x + (y - x) * f) for x, y in zip(a, b))
    k = int(k); t = k / 120.; g = ((-3, .06), (-2, .12), (-1, .19), (0, .26), (1, .19), (2, .12), (3, .06)); j = sum(w * _jaw(who, k + d) for d, w in g); far = sum(_jaw(who, k + d) for d in range(-24, 25, 4)) / 13.; laugh_ = ss((t - 40.95) / .4)
    # the chest is slower than the jaw: softened over a twentieth of a second.  Before the laugh plain breathing, calm on the ride, hard after the stop; the mouth opens while air comes in
    soft = sum((1 + np.cos(np.pi * d / 9)) * _jaw(who, k + d) for d in range(-8, 9, 2)) / sum(1 + np.cos(np.pi * d / 9) for d in range(-8, 9, 2)); hard = ss((t - 39.6) / .7); per = 1.55 - .75 * hard; ph = 6.283 * (min(t, 39.6) / 1.55 + max(t - 39.6, 0) / per) + (1.3 if who == "woman" else 4.1) * 2
    push = laugh_ * np.tanh((soft - far) / .055) - (1 - laugh_) * np.sin(ph) * (.30 + .45 * hard); return float(np.clip(j / .38, 0, 1)), float(np.clip(push, -1, 1))
