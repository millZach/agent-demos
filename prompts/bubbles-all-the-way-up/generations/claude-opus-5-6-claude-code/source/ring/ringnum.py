"""Numbers of the place "ring" that pictures, blocks and shaders share. Pure numpy. Unit = radius of the giant; origin = the ship. In the ring's plane: x = outwards from the planet, y = along the orbit, z = the planet's pole."""
import os, sys; import numpy as np
ROOT = os.environ.get("PLANCK", "."); sys.path[:0] = [f"{ROOT}/src"]
import path
M = 1 / 121e3                                                  # one metre of the ship, in our units (path.width room / ring): the ship is .0083 long
G_, S_, N_ = (np.array(v, float) for v in (path.GIANT, path.SUN, path.POLE)); S_ /= np.linalg.norm(S_); N_ /= np.linalg.norm(N_)
_e = -(G_ - G_.dot(N_) * N_); R0 = float(np.linalg.norm(_e)); ER = _e / R0; ET = np.cross(N_, ER); FRAME = np.stack([ER, ET, N_], 1)          # columns: local axes in the film's axes
SUN_L = FRAME.T @ S_; MU0 = float(SUN_L[2])                    # the sun in local axes; sine of its height above the ring
RIN, ROUT = 1.22, 2.34                                         # what the picture of the profile covers
LANE = (2.036, 2.062, .15)                                     # the thin lane in which the ship flies: from, to, optical depth
GAP = (2.105, .0075)                                           # the gap of the small moon: radius, half width
MOON = (GAP[0], .052, .0016)                                   # the small moon: radius of its orbit, how far along it from the ship, its own radius
TILE, WAVES = 4096, 256                                        # the picture of noise: pixels, waves across
#          wave across the grooves, how many times longer along them, strength
OCT = [(2.3e-4, 1.4, .55), (5.2e-4, 2.2, .55), (1.15e-3, 5., .50), (2.6e-3, 14., .42), (5.8e-3, 45., .32), (1.3e-2, 140., .22)]
SHIFT = [(.13, .71), (.57, .29), (.31, .43), (.83, .11), (.07, .91), (.47, .63)]
DMIN, DMAX = 8 * M, 40 * M                                      # diameters of the blocks: every size covers the same area
FINE = .22                                                     # share of the ring that is dust and gravel, never seen as single blocks
RHO = (.075, .135)                                             # out to here the blocks are really there; they thin out between the two
FLAT, STIRRED = 13 * M, 62 * M                                  # how far they stray from the plane: everywhere, and those that come from behind past the lens
HOLE = (450 * M, 2400 * M, 5.)                                 # the ship has swept its lane empty: hardly a block nearer than, as many as elsewhere from, how many times longer along the orbit
def swept(dr, s): return .03 + .97 * _s(np.log10(np.maximum(np.hypot(dr, s / HOLE[2]), 1e-9)), np.log10(HOLE[0]), np.log10(HOLE[1]))
def _s(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def to_local(P): return np.asarray(P) @ FRAME                      # film axes -> local
def to_film(P): return np.asarray(P) @ FRAME.T
def polar(x, y):
    """distance from the ship's orbit, way along the orbit"""
    r = np.sqrt((R0 + x) ** 2 + y ** 2); return (2 * R0 * x + x * x + y * y) / (r + R0), R0 * np.arcsin(np.clip(y / r, -1, 1))
def wave(dr, s):
    """the small moon drags waves along both edges of its gap: ahead of it on the inner edge, behind it on the outer one"""
    a, b = dr - (GAP[0] - R0), s - MOON[1]; inn = a < 0; k = np.where(inn, b, -b); on = _s(k, .000, .006) * np.exp(-np.clip(k, 0, None) / .11); return .0026 * on * np.sin(k * 2 * np.pi / .021) * np.exp(-np.abs(np.abs(a) - GAP[1]) / .006)
def cam_at(t):
    y, p = np.radians(path.drift(t)); D = path.distance("ring", t); return np.array([D * np.cos(p) * np.sin(y), -D * np.cos(p) * np.cos(y), D * np.sin(p)])
