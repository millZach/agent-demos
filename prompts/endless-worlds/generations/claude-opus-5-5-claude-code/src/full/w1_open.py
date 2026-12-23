"""World 1 helper: the light of the opening frame. Clouds shade the outer and middle turns unevenly and leave the sun on the clock tower,
the river bend that leads to it and some of the near roofs. Painted in the plane of the cloud sheet (x, y in world units, seen from the sun)."""
from w1_geo import *
HALF = 46.0      # the painted part of the sheet reaches this far from its middle
POOLS = [        # middle x, y, half-widths along and across, turn in degrees, how much sun
    (-0.5, 0.95, 1.05, 1.45, 0, 2.4),      # the clock tower alone: what lies behind it seen from the sun is in its own shadow, so this beam lights little else
    (-0.1, 1.1, 3.5, 2.6, 14, 1.08),        # the turns at its foot, and a paler ring round those, so the crown stands against darker ground
    (0.4, 1.2, 5.0, 3.6, 20, .36),
    (16.8, 3.0, 5.2, 1.5, 8, 1.2),         # the river bend and the domed church on its bank
    (22.9, 4.7, 1.5, 1.4, 0, .95),          # the near roofs
    (11.0, -4.3, 3.4, .9, 10, .85),        # the river in the foreground
    (-23.0, 17.0, 5.0, 2.0, 0, .7), (9.0, 11.0, 2.6, 1.5, 30, .6)]     # far towers, far river
def opening(x, y):
    """Share of sunlight that comes through the clouds at frame 0; above 1 where the break in the clouds is brightest."""
    wob = lambda k: 2.4 * (fbm(x * .16, y * .16, k) - .5) + 1.5 * (fbm(x * .55, y * .55, k + 5) - .5); calm = ss(1.2, 6.0, np.hypot(x, y)); wx, wy = x + wob(71) * calm, y + wob(72) * calm; lit = np.zeros_like(x); wisp = .38 * (fbm(x * .75, y * .75, 74) - .5)
    for cx, cy, a, b, t, s in POOLS:
        c, q = math.cos(math.radians(t)), math.sin(math.radians(t)); dx, dy = wx - cx, wy - cy; r = np.hypot((dx * c + dy * q) / a, (dy * c - dx * q) / b); lit = np.maximum(lit, s * ss(1.28, .62, r + wisp * (.25 + .75 * calm)))
    veil = .07 + .37 * ss(.42, .64, fbm(x * .13, y * .18, 73)); return np.maximum(lit, veil * (1 - .55 * ss(13, 6, np.hypot(x, y))))      # darkest just outside the pool
def ss(a, b, x): y = np.clip((x - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
