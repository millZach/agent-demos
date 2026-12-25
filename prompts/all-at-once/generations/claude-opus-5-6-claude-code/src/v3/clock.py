"""The forest film's second clock: 45 s (24 Dec 2026, after Zach: "The start is way to slow. And the music doesn't line up with the worlds coming on line"). Only numpy. python clock.py prints it
15 beats, every one sooner than the one before: on each beat as many worlds light up as were already awake. The note stands exactly on the beat.
old(t) = the same moment in the first clock (plan.py), which still rules flight, light and mist from the 16th second on"""
import numpy as np
DUR = 45.; LAND = 1.1; R_ = .92; BEATS = (LAND + 15.1 * (1 - R_ ** np.arange(15)) / (1 - R_ ** 14)).round(3); SPREAD = [0, 0, .09, .21, .28, .28, .26, .25, .24, .23, .22, .2, .18, .16, .15]; N = 16384
TOUCH = 34.2; FLOW = (27., 32.4)
_n = np.linspace(0, 45, 45001)
def _map():
    # speed of the first clock against this one: 1 wherever drops fly, slower where we may stay and look
    a = np.interp(_n, [0, 6., 10.3, 13.4, 16.2], [0, 14., 19.5, 23., 25.6]); r = np.gradient(a, _n); k = (_n > 15.2); r2 = np.ones_like(_n)
    def dip(x0, x1, x2, x3, lost):      # a soft slowing down that loses so many seconds
        w = np.clip((_n - x0) / (x1 - x0), 0, 1); w = w * w * (3 - 2 * w); v = np.clip((_n - x2) / (x3 - x2), 0, 1); w = w * (1 - v * v * (3 - 2 * v)); return w * lost / np.trapezoid(w, _n)
    r2 = r2 - dip(20.5, 22.6, 25., 26.9, 2.4) - dip(36., 37.5, 39.6, 41.2, 2.0); m = 1. / (1 + np.exp(-(_n - 14.6) / .25)); q = r * (1 - m) + r2 * m; c = np.r_[0, np.cumsum((q[1:] + q[:-1]) / 2 * np.diff(_n))]; return c + (34. - np.interp(27., _n, c)) * np.clip(_n / 14., 0, 1)
_o = _map()
def old(t): return float(np.interp(t, _n, _o))
def wake_times(n=N):
    """drop by drop: 1 at the first beat, 1 at the second, then 2, 4, 8 ... each group runs outward as a short ripple"""
    T = np.zeros(n); T[0] = BEATS[0]
    for k in range(1, 15): m = 2 ** (k - 1); T[m:2 * m] = BEATS[k] + SPREAD[k] * np.arange(m) / max(m - 1, 1)
    return T
if __name__ == "__main__":
    print("beats", BEATS); print("old clock", {t: round(old(t), 2) for t in (1.1, 6, 10.3, 13.4, 15.8, 16.2, 19.2, 21.6, 23, 25, 27, 32.4, 34.2, 38.4, 41.4, 44, 45)}); print("speed", {t: round((old(t + .05) - old(t - .05)) / .1, 2) for t in range(1, 45, 2)})
