"""The one rule, as numbers. Plain numpy, no Blender. Metres and seconds. x right, y ahead towards the mountains, z up.
We stand on the ledge at the origin, eyes at EYE. The basin floor is about 6 m below."""
import math
import numpy as np
C = 4.0                                   # light, metres per second
DAY = 7200.0                              # one day, seconds
SUN_NOW = 30.0                            # degrees above the horizon, where we stand, at film time 0
SUN_AZ = 25.0                             # the sun stands this many degrees to the left of straight behind us
EYE = np.array([0.0, 0.0, 2.8])
FPS, SECONDS = 30, 25
RATE = 360.0 / DAY                        # degrees the sun moves each second

def sun_travel(theta):
    """Unit vector the sunlight travels along when the sun is theta degrees above the horizon it rose from."""
    a, z = np.radians(np.asarray(theta, float)), math.radians(SUN_AZ)
    return np.stack([math.sin(z) * np.cos(a), math.cos(z) * np.cos(a), -np.sin(a)], -1)

def to_sun(theta=SUN_NOW): return -sun_travel(theta)

def seen_sun(P, t=0.0, eye=EYE):
    """Height of the sun, in degrees, in the light that reaches the eye now from points P (n,3). Below 0 is last night.
    Counts both trips: sunlight crossing the basin to P, then P's light coming back to the eye."""
    P = np.atleast_2d(np.asarray(P, float)); R = P - eye; d = np.linalg.norm(R, axis=1); now = SUN_NOW + RATE * t
    lo, hi = np.zeros(len(P)), 4 * d / C + 1
    for _ in range(42):
        m = (lo + hi) / 2; early = m - (d + (sun_travel(now - m * RATE) * R).sum(1)) / C < 0
        lo, hi = np.where(early, m, lo), np.where(early, hi, m)
    return now - lo * RATE

def seen_delay(P, eye=EYE): return np.linalg.norm(np.atleast_2d(P) - eye, axis=1) / C

def shadow_of(P, ground_z, theta=SUN_NOW):
    """Where P's shadow lands on level ground, and how many seconds the light takes from P down to it."""
    P = np.atleast_2d(np.asarray(P, float)); s = sun_travel(theta); k = (P[:, 2] - ground_z) / -s[2]
    return P + s * k[:, None], k / C

def shadow_lag(P, ground_z, eye=EYE, theta=SUN_NOW):
    """Seconds between seeing P move and seeing its shadow move."""
    G, down = shadow_of(P, ground_z, theta); return down + seen_delay(G, eye) - seen_delay(P, eye)
