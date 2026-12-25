"""distance between the six on their way in and out (middle of the body), plain python: folk_c21path.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, math, re, film, folk_c21 as F
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "folk.py"), encoding="utf8").read(); CREW = eval(re.search(r"^CREW = (.*)$", src, re.M).group(1))
pol = lambda a, d: np.array([math.sin(math.radians(a)), math.cos(math.radians(a))]) * d; P, yaw, *_ = film.camera(37.9); at = {k: np.array(P[:2]) + pol(yaw + q["b"], q["d"]) for k, q in F.R.items()}
def pos(k, s): a, b, c, e, az = CREW[k]; u = (s - a) / (b - a) if s < 37.8 else (e - s) / (e - c); return at[k] + pol(az, 1.) * 6.5 * (1 - float(np.clip(u, 0, 1))) ** 1.6
for i in at:
    for j in at:
        if i < j:
            d = [(np.linalg.norm(pos(i, t) - pos(j, t)), t) for t in np.r_[np.arange(36.9, 37.3, .01), 37.9, np.arange(38.42, 38.8, .01)] if CREW[i][0] < t < CREW[i][3] and CREW[j][0] < t < CREW[j][3]]
            m = min(d); print(i, j, "stand %.2f" % np.linalg.norm(at[i] - at[j]), "nearest %.2f at %.2f" % m) if m[0] < 1. else None
print("nearest to the lens", min((np.linalg.norm(pos(k, t) - film.camera(t)[0][:2]), k, t) for k in at for t in np.r_[np.arange(36.9, 37.3, .02), np.arange(38.42, 38.8, .02)]))
