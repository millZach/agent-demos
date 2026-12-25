"""Hold Still: sun, sky, snow and air at every second of the film. One long day: dawn in the east at 3.5 s, noon in the south at 13 s, late light in the west at 31 s, night at 35.5 s, dawn again at 38.7 s. The sun never jumps back. Changed only by the lead."""
import numpy as np, math
import film
P = "_puresky"
# second, sky picture, sun compass, sun height, sun strength, sky strength, colour of the sky light
KEY = [
    (0.0, "qwantani_night", 94, -14, 0., .035, (1.7, .85, .45)), (1.75, "qwantani_night", 94, -14, 0., .035, (1.7, .85, .45)), (2.55, "syferfontein_0d_clear", 94, -8, 0., .22, (1.34, 1.0, .58)),
    (3.40, "syferfontein_0d_clear", 94, -4, 0., .45, (1.30, 1., .62)), (4.05, "syferfontein_0d_clear", 98, 3, .5, .7, (1.2, 1, .75)), (5.0, "syferfontein_6d_clear", 106, 12, 1., .9, (1.07, 1, .92)), (6.5, "autumn_field", 120, 27, 1., 1., (1, 1, 1)), (8.4, "kloofendal_43d_clear", 137, 41, 1., 1., (.97, 1.02, .99)),
    (9.6, "kloofendal_48d_partly_cloudy", 149, 47, 1., 1., (.95, 1.02, .98)), (10.55, "kloofendal_48d_partly_cloudy", 156, 49, 1., 1., (.95, 1.02, .98)), (11.25, "mud_road", 163, 51, .04, .42, (.86, .97, 1.1)), (13.2, "mud_road", 181, 52, .03, .32, (.95, .97, 1.0)), (15.1, "mud_road", 200, 51, .04, .34, (1.05, .98, .9)), (16.1, "mud_road", 208, 50, .16, .60, (1.03, .99, .94)),
    (17.7, "kloofendal_43d_clear", 219, 48, .9, 1., (1, 1, .97)), (18.4, "kloofendal_43d_clear", 226, 46, 1., 1., (1, 1, .97)), (19.7, "kloofendal_43d_clear", 233, 45, 1., 1., (1, 1, .97)), (20.05, "kloofendal_misty_morning", 235, 45, .06, .9, (.95, 1, 1.06)), (20.38, "kloofendal_misty_morning", 237, 44, .06, .9, (.95, 1, 1.06)), (20.7, "kloofendal_43d_clear", 239, 44, 1., 1., (1, 1, .97)),
    (22.3, "kloofendal_43d_clear", 246, 42, 1., 1., (1, 1, .97)), (22.6, "kloofendal_misty_morning", 247, 42, .05, .8, (.95, 1, 1.06)), (23.0, "mud_road", 248, 42, .03, .8, (.95, 1, 1.03)), (24.0, "mud_road", 250, 41, .08, .85, (.97, 1, 1.01)), (24.55, "kloofendal_43d_clear", 252, 41, 1., 1., (1.02, 1, .95)), (27.9, "kloofendal_43d_clear", 260, 37, 1., 1., (1, 1, .97)),
    (31.35, "kloofendal_43d_clear", 262, 36, 1., 1., (1, 1, .97)), (32.3, "syferfontein_6d_clear", 273, 17, 1., .85, (1, 1, 1)), (33.3, "syferfontein_6d_clear", 278, 12, 1., .8, (1, 1, 1)), (34.3, "syferfontein_6d_clear", 281, 8, 1., .74, (1, .99, .99)), (34.9, "syferfontein_0d_clear", 285, 4, .8, .6, (1.12, 1.01, .86)), (35.25, "syferfontein_0d_clear", 288, 0, .25, .42, (1.14, 1.01, .84)), (35.6, "qwantani_dusk_2", 291, -5, 0., .24, (1.1, 1., .85)),
    (36.05, "qwantani_night", 294, -8, 0., .05, (.7, .9, 1.3)), (36.3, "qwantani_night", 294, -8, 0., .05, (.8, .9, 1.1)), (37.2, "kloofendal_misty_morning", 205, 38, .03, .75, (1.12, .96, .78)), (37.6, "kloofendal_misty_morning", 205, 38, .035, 1., (1.02, .97, .90)), (38.18, "kloofendal_misty_morning", 205, 38, .035, .95, (1., .97, .92)),
    (39.15, "syferfontein_0d_clear", 96, 0, .1, .62, (1.08, 1, .88)), (39.7, "syferfontein_0d_clear", 99, 5, .6, .75, (1.05, 1, .94)), (40.7, "syferfontein_6d_clear", 107, 13, 1., .95, (1, 1, 1)), (42.1, "autumn_field", 132, 29, 1., 1., (1, 1, 1)), (43.2, "kloofendal_43d_clear", 167, 47, 1., 1., (.97, 1.01, .99)), (45.1, "kloofendal_43d_clear", 170, 48, 1., 1., (.97, 1.01, .99))]
SKIES = sorted({k[1] for k in KEY}); _t = np.array([k[0] for k in KEY]); _e = lambda x: (1 - math.cos(math.pi * min(max(x, 0.), 1.))) / 2


def at(t):
    i = int(np.clip(np.searchsorted(_t, t, "right") - 1, 0, len(KEY) - 2)); a, b = KEY[i], KEY[i + 1]; u = min(max((t - a[0]) / (b[0] - a[0]), 0), 1); w = _e(u); d = ((b[2] - a[2] + 180) % 360) - 180; jump = abs(d) > 60; m = lambda x, y: x + (y - x) * (w if not jump else float(u > .5)); fade = abs(2 * u - 1) if jump else 1.
    return dict(a=a[1], b=b[1], mix=w, aza=(a[2] + (0 if jump else d * u)) % 360, azb=(b[2] if jump else a[2] + d * u) % 360, az=(a[2] + d * (u if not jump else float(u > .5))) % 360, el=a[3] + (b[3] - a[3]) * (u if not jump else float(u > .5)), sun=(a[4] + (b[4] - a[4]) * w) * fade, gain=a[5] + (b[5] - a[5]) * w, tint=tuple(p + (q - p) * w for p, q in zip(a[6], b[6])))


SNOW = [(3.02, 0), (3.95, 1), (4.06, .97), (4.96, 0), (19.62, 0), (20.24, .95), (20.32, 1), (20.38, .97), (21.00, 0), (22.20, 0), (22.78, .95), (22.84, .93), (23.52, 0), (32.12, 0), (32.62, .95), (34.96, 1), (35.68, 0)]
FALL = [(2.98, 0), (3.32, 1), (3.95, 1), (4.15, 0), (19.62, 0), (19.80, 1), (20.28, 1), (20.44, 0), (22.2, 0), (22.34, 1), (22.72, .8), (22.90, 0), (32.05, 0), (32.35, .6), (32.75, .3), (34.9, .3), (35.2, 0)]       # snow in the air
RAIN = [(22.92, 0), (23.06, 1), (23.6, 1), (24.05, 0)]
ASH = [(3.4, 1), (4.6, .85), (5.4, .2), (6.5, 0), (12.4, 0), (13.7, .9), (15.6, .9), (16.8, .6), (17.7, .3), (18.6, 0), (35.8, 0), (36.4, .75), (37.0, .15), (37.4, 0)]
BLACK = [(12.9, 0), (13.9, 1), (16.2, .85), (17.5, .3), (18.4, 0)]                                   # freshly burnt ground after the great fire of 699
WET = [(0, 0), (2.02, 0), (2.86, 1.), (3.1, 1.), (3.4, .6), (5., 0), (20.35, 0), (20.65, .8), (21.2, 0), (22.7, 0), (23.0, 1), (24.1, .8), (24.7, 0)]
PATH = [(18.0, 0), (18.5, .25), (19.7, .3), (21.6, .3), (21.95, .85), (22.4, .8), (24.4, .5), (26., 1), (33., 1), (35., .9), (37., 1), (45, 1)]          # how far the ground is trodden bare
REDSOIL = [(35.4, 0), (36.8, 1), (39.2, 1), (41.6, .12), (45, .12)]                                      # the raked red soil inside today's fence
# air: light lost per 100 m, its colour is taken from the picture's own sky; smoke adds to it
HAZE = [(0, .85), (1.6, .85), (2.3, .0), (3.6, .0), (5, .06), (9, .0), (11.3, .02), (12.8, .06), (14.2, .45), (15.4, .62), (16.4, .36), (17.6, .12), (18.5, .06), (24.3, .06), (24.9, .13), (26.2, .17), (27.4, .07), (31.4, .06), (32.5, .10), (34.0, .12), (35.2, .15), (35.8, .35), (36.7, .5), (37.2, .42), (38.2, .40), (38.9, .16), (40, .06), (42, .03), (44.05, .03), (44.35, 0), (45, 0)]
HAZE0 = [(36.7, 0), (37.25, 14.), (38.35, 14.), (38.8, 0)]                       # the smoke of 2021 hangs behind the tree: metres of clear air in front of the camera
AIR = [(6.0, .0), (8.0, .045), (11, .05), (11.6, .06), (12, 0), (41, 0), (42, .03), (44.05, .03), (44.35, 0), (45, 0)]     # thin mountain air for the far view, per kilometre
STOP = [(0, -1.45), (1.0, -1.35), (1.7, -.45), (2.6, .15), (3.4, .22), (4.4, .32), (5.2, .1), (9, 0), (10, .15), (11.3, -.5), (14.5, -.35), (15.8, -.2), (17, 0), (20.3, 0), (20.85, .45), (21.9, .45), (22.5, .06), (23.1, .12), (24.5, 0), (31.35, 0), (32.5, .05), (34.6, .08), (35.3, .15), (36.0, -.9), (36.25, -.9), (37.25, -.1), (38.3, 0), (39.0, -.4), (40.4, -.1), (43, .25), (45, .25)]      # darker or lighter than the automatic exposure, in stops


LEAF = [(4.4, 0), (5.2, .8), (10.6, .8), (11.4, .2), (15.0, 0), (16.8, 0), (17.6, .8), (31.6, .8), (32.6, .5), (34.5, .45), (35.2, 0), (38.6, 0), (40.4, .5), (42.4, 1), (44.3, 1), (45, .6)]      # sunlit needles turned a little from yellow to green (finish.py)
CONTRAST = [(0, 1.06), (38.9, 1.06), (41.6, 1.27), (45, 1.27)]       # the last look at the tree has the deep shade of the photographs
BARK = [(0, 0), (9, 0), (12, .3), (16.5, .35), (18, .55), (35, .55), (36.4, 0), (38.7, 0), (40.8, .6), (45, .6)]          # sunlit bark from pink to gold as in colour photographs (finish.py); 2021 is matched to its own photograph


def val(curve, t):
    if curve is SNOW and t < 3.95: return float(film.glide([(3.02, 0), (3.95, 1)], np.array(float(np.clip(t, 3.02, 3.95))), .2))          # the first winter: the cover grows evenly for almost a second, no sudden white
    return float(film.ease(curve, np.array(float(np.clip(t, curve[0][0], curve[-1][0])))))


WARM = [(3.4, 0), (15.0, 0), (16.4, .35), (31.35, .4), (34.5, .3), (35.3, .1), (36.8, 0), (40.6, 0), (42.6, .6), (45, .6)]                                                  # takes the blue out of deep shade under a clear sky
GLOWAIR = [(3.4, 1.), (15.0, .8), (16.0, .9), (24.5, 1.), (26.2, 1.1), (35.5, 1.), (36.8, 1.1), (45., 1.)]                                 # brightness of the air against the bright parts of the picture
_HT = [(3.4, (1, 1, 1)), (14.6, (1, 1, 1)), (15.4, (1.06, .98, .88)), (16.6, (1.03, 1., .95)), (24.6, (1.06, 1., .90)), (31.4, (1, 1, 1)), (35.6, (1, 1, 1)), (36.6, (1.25, .88, .58)), (37.3, (1.10, .98, .86)), (38.4, (1.05, .99, .92)), (38.9, (1, 1, 1)), (45.1, (1, 1, 1))]


def haze_tint(t): return tuple(float(np.interp(t, [a for a, b in _HT], [b[i] for a, b in _HT])) for i in range(3))
