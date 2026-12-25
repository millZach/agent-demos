"""The forest film's clock: 50 s, one shot. Only numpy. python v3/plan.py prints checks.
0-6 a drop falls through the dark forest and hangs itself on a moss stalk | 6-14 it, then its neighbours, hold other days | 14-26 doubling, we rise | 26-34 all drops leave the ground | 34-39.5 they flow into one | 39.5-41 dark, silence | 41 it touches the moss, all moments stand in the forest | 46-50 into the last drop"""
import numpy as np, math
DUR = 50.; LAND = 2.6; WAKE0 = 5.4; DOUBLE = (8.6, 11.0, 12.9, 14.4); FULL = 25.6; LIFT = (25.2, 31.0); FLOW = (34.0, 39.4); TOUCH = 41.2; IN = (45.6, 50.); N = 16384
def sm(a, b, t): u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def sm5(a, b, t): u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return u ** 3 * (10 - 15 * u + 6 * u * u)
def wake_times(n=N):
    """1 at 5.4 s, 2 at 8.6, 4 at 11.0, 8 at 12.9, 16 at 14.4 ... every doubling comes sooner than the one before, the last near 25.6"""
    k = np.arange(int(math.log2(n)) + 1); q = .5 ** (1 / 5.); d = q ** np.arange(len(k) - 1); T = np.r_[0, np.cumsum(d)]; T = WAKE0 + (FULL - WAKE0) * T / T[-1]; i = np.arange(1, n + 1); return np.interp(np.log2(i), k, T), T
def bright(t):
    """how much the place is lit by the sun of its own morning (0 before sunrise): it only comes when the drops are gone"""
    return float(.10 * sm(24, 31, t) * (1 - sm(34, 39, t)) + sm(41.2, 45.5, t))
if __name__ == "__main__":
    W, T = wake_times(); print("doublings", [round(float(x), 2) for x in T]); print("gaps", [round(float(x), 2) for x in np.diff(T)])
    print("awake at", {t: int((W <= t).sum()) for t in (5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 25, 26)})
