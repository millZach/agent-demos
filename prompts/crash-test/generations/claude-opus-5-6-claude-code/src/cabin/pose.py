"""Where things are: shared by dummy.py and cabin.py"""
from shapes import *
Y0 = -.38
WC = V3(2.18, Y0, .86); WR = .215; RIM = .0115; ALF = math.radians(28)                       # steering wheel: centre, radius, half thickness, column angle
WN = V3(math.cos(ALF), 0, math.sin(ALF)); WE1 = V3(0, 1, 0); WE2 = V3(-math.sin(ALF), 0, math.cos(ALF))   # wheel normal (to the driver), right, up
def rim(th, r=WR, n=0.0): return WC + r * (math.cos(th) * WE1 + math.sin(th) * WE2) + n * WN
PIV = V3(2.615, Y0, 1.10)                                                                     # the head turns about the vertical axis through this point
HC = V3(2.590, Y0, 1.170)                                                                     # head centre
HIP = V3(2.60, Y0, .615); LEAN = math.radians(10); TU = V3(math.sin(LEAN), 0, math.cos(LEAN)); TA = V3(-math.cos(LEAN), 0, math.sin(LEAN)); TS = V3(0, -1, 0)   # torso axes: up, forward, the dummy's left
def tw(a, s, u): return HIP + (a * TA + s * TS + u * TU) / 100                                # torso cm -> car
def tl(P): Q = (P - HIP) * 100; return np.stack([Q @ TA, Q @ TS, Q @ TU], 1)
def hipj(s): return tw(0, 10.2 * s, 0)
KNEE = {1: V3(2.195, Y0 - .165, .607), -1: V3(2.195, Y0 + .112, .607)}
def thighf(s): H, K = hipj(s), KNEE[s]; u = unit(K - H); return lambda P: smin(smin(sph(P, H, .080), cap(P, H + u * .03, H + u * .2, .078, .070), .03), cap(P, H + u * .2, K, .070, .0575), .04)
def abdo(P): return ell(tl(P), (.4, 0, 11.6), (9.0, 12.6, 9.0)) / 100
def chest_raw(P):
    q = tl(P); m = np.stack([q[:, 0], np.abs(q[:, 1]), q[:, 2]], 1); u = q[:, 2]
    d = ell(m, (.2, 0, 24.5), (10.0, 15.3, 13.0)); d = smin(d, box(m, (-.5, 0, 26.5), (8.6, 14.6, 7.5), 6.5), 4); d = smin(d, chain(m, [(-1.0, 0, 35.0), (-.8, 7, 33.8), (-.5, 14.5, 31.6)], [4.6, 4.2, 4.8]), 4); d = smin(d, ell(m, (5.6, 6.3, 27.0), (4.6, 6.8, 5.6)), 3)
    d = smax(d, 13.6 - u, 1.2); return d / 100
def pel_raw(P):
    q = tl(P); m = np.stack([q[:, 0], np.abs(q[:, 1]), q[:, 2]], 1); d = box(m, (-1.0, 0, .8), (9.6, 15.8, 8.0), 6.8); d = smin(d, ell(m, (-4, 7.5, -2.5), (7.2, 8.0, 5.8)), 3); return smax(d, q[:, 2] - 8.8, 1.2) / 100
