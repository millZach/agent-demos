"""The light of the whole film as numbers. No Blender in here.  state(t) -> dict of floats and (r, g, b), scene-linear, t = film seconds.
Evening runs to 28.5 s (and holds), morning from 56 s (and holds before). Change the film's light by changing the tables."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from eyes import _pchip

EVENING_AZ, MORNING_AZ = -14.0, 55.0      # degrees from straight ahead, plus = right

# sun: height in degrees, power on a surface facing it (W/m2), its colour
SUN_A = [(0, 7.0, 5.6, (1, .66, .33)), (4, 6.5, 5.5, (1, .64, .31)), (8, 5.5, 5.1, (1, .60, .27)), (11, 4.4, 4.2, (1, .53, .21)), (13, 3.5, 3.0, (1, .46, .16)),
         (15, 2.3, 1.5, (1, .38, .12)), (17, .9, .38, (1, .32, .10)), (19, -.9, .05, (1, .28, .10)), (20.5, -2.4, 0, (1, .28, .10)), (24, -6, 0, (1, .28, .1)), (28.5, -10, 0, (1, .28, .1))]
SUN_B = [(56, -4.4, 0, (1, .45, .26)), (59, -1.9, 0, (1, .45, .26)), (61, -.2, .06, (1, .48, .27)), (62, .7, .30, (1, .51, .29)), (63, 1.75, 2.9, (1, .52, .25)), (64.5, 2.95, 7.4, (1, .58, .30)),
         (66, 3.9, 9.4, (1, .64, .36)), (68, 5.0, 10.2, (1, .69, .42)), (70, 6.0, 10.4, (1, .73, .47)), (71, 6.4, 10.4, (1, .74, .48))]
# sky: straight up, half way, horizon on the sun's side, horizon away from the sun, glow round the sun, clouds lit
SKY_A = [
    (0,    (.082, .215, .510), (.195, .430, .620), (.98, .47, .115), (.350, .470, .520), (2.2, .98, .20), (1.50, .72, .48)),
    (6,    (.080, .205, .500), (.200, .410, .610), (1.0, .44, .100), (.350, .450, .520), (2.2, .90, .17), (1.55, .68, .47)),
    (11,   (.074, .200, .475), (.235, .385, .600), (1.10, .390, .085), (.370, .400, .525), (2.1, .76, .140), (1.72, .60, .46)),
    (14,   (.052, .255, .455), (.320, .345, .575), (1.22, .42, .100), (.440, .350, .500), (2.1, .74, .16), (1.85, .58, .46)),
    (17,   (.040, .280, .450), (.350, .295, .600), (1.36, .40, .125), (.460, .280, .520), (1.9, .55, .15), (1.90, .50, .48)),
    (19.5, (.036, .225, .420), (.310, .250, .600), (1.22, .33, .140), (.380, .235, .520), (1.3, .36, .13), (1.55, .40, .48)),
    (21.5, (.042, .100, .285), (.240, .185, .490), (.90, .25, .17), (.260, .185, .450), (.70, .20, .11), (.95, .28, .42)),
    (24,   (.028, .036, .160), (.085, .078, .210), (.29, .140, .185), (.078, .085, .195), (.12, .06, .06), (.13, .09, .17)),
    (26.5, (.0190, .0165, .0950), (.052, .050, .150), (.17, .100, .150), (.050, .060, .145), (.05, .03, .03), (.06, .06, .12)),
    (28.5, (.0105, .0098, .0540), (.036, .038, .112), (.125, .082, .130), (.038, .046, .112), (.03, .02, .02), (.04, .04, .08))]
SKY_B = [
    (56,   (.062, .115, .330), (.190, .205, .430), (.84, .27, .31), (.215, .205, .420), (.46, .16, .11), (.90, .32, .40)),
    (59,   (.070, .175, .420), (.240, .270, .530), (1.02, .32, .32), (.480, .265, .480), (.90, .31, .16), (1.35, .46, .48)),
    (61.5, (.070, .265, .520), (.270, .370, .640), (1.10, .36, .25), (.720, .370, .540), (1.25, .42, .15), (1.45, .52, .46)),
    (64,   (.064, .345, .620), (.270, .455, .720), (1.10, .41, .17), (.800, .455, .580), (1.45, .52, .12), (1.30, .50, .34)),
    (67,   (.074, .370, .690), (.260, .520, .790), (1.10, .49, .18), (.680, .540, .670), (1.65, .68, .16), (1.36, .62, .43)),
    (70,   (.090, .380, .740), (.250, .570, .840), (1.06, .58, .25), (.520, .610, .750), (1.85, .92, .26), (1.40, .82, .62))]
# amounts: clouds seen, stars out (0 none, 1 all), mist brightness against the sky, light from the water thrown up under the roof, glow under the roof, soft light down on people
LAMP_A = [(0, 1, 0, 1, 1.00, 1.00, 1.00), (8, 1, 0, 1, 1.00, 1.00, 1.00), (12, 1, 0, 1, .90, 1.02, 1.06), (14.5, .85, 0, .75, .90, 1.15, 1.35), (17, .66, 0, .60, .80, 1.20, 1.50), (19, .58, 0, .60, .60, 1.20, 1.50), (21.5, .45, 0, .70, .40, 1.15, 1.25),
          (24, .2, .05, 1, .16, 1.35, .90), (26, .06, .30, 1, .12, 1.80, .78), (27, .03, .62, 1, .11, 2.10, .76), (28.0, .01, 1.12, 1, .10, 2.45, .76), (28.5, .01, 1.15, 1, .10, 2.60, .78)]
LAMP_B = [(56, .8, .06, .90, .24, .70, .76), (58, .85, 0, .92, .34, .90, .92), (61, .85, 0, .95, .60, 1.40, 1.30), (63.5, .80, 0, .90, 2.10, 2.00, 1.50), (66, .80, 0, .76, 3.00, 2.30, 1.65), (70, .85, 0, .62, 3.20, 2.35, 1.70)]
WARM_A = [(0, (1, .70, .42), (.70, .85, 1)), (9, (1, .66, .37), (.70, .83, 1)), (14, (1, .56, .32), (.72, .77, 1)), (18, (1, .50, .42), (.72, .70, 1)), (21.5, (.92, .54, .50), (.70, .66, 1)), (24, (1, .62, .42), (.68, .65, 1)), (28.5, (1, .66, .37), (.66, .66, 1))]
WARM_B = [(56, (.90, .56, .60), (.74, .70, 1)), (60, (1, .60, .52), (.76, .76, 1)), (64, (1, .66, .42), (.76, .85, 1)), (70, (1, .76, .52), (.80, .91, 1))]
# the open sky behind us: how strong, its colour
BACK_A = [(0, 1.0, (.42, .70, 1)), (8, 1.0, (.42, .69, 1)), (13, 1.05, (.46, .65, 1)), (17, 1.10, (.54, .60, 1)), (21, .85, (.50, .55, 1)), (24, .45, (.42, .49, 1)), (28.5, .22, (.38, .46, 1))]
BACK_B = [(56, .60, (.46, .54, 1)), (59, .95, (.48, .60, 1)), (62, 1.55, (.47, .66, 1)), (65, 2.05, (.46, .72, 1)), (70, 2.25, (.48, .78, 1))]

# how thick the air is, and how quickly the horizon colour gives way to the sky above it
AIR_A = [(0, 1.0, 9.0), (11, 1.0, 9.0), (15, 1.0, 16.0), (17, .95, 20.0), (20.5, .9, 20.0), (24, .85, 9.0), (28.5, .8, 5.0)]
AIR_B = [(56, .85, 9.0), (61, .80, 14.0), (64, .72, 21.0), (70, .62, 21.0)]

# the river of stars overhead, and the light that falls in through the smoke hole
NIGHT_A = [(0, 0, 0), (22, 0, 0), (24.5, .03, .22), (26, .22, .55), (27.2, .68, .90), (27.9, 1.0, 1.10), (28.5, 1.05, 1.20)]
NIGHT_B = [(56, 0, .10), (60, 0, .0), (70, 0, 0)]

# the evening's bands of colour: how quickly the middle sky gives way to the blue above it, how narrow the sun's side is. And the glow of flowers and hearts on the faces round the circle
BAND_A = [(0, 2.6, 7.0, .08), (4.4, 2.6, 7.0, .08), (5.4, 2.6, 7.0, .42), (8, 2.7, 6.8, .46), (11, 3.0, 6.2, .50), (13, 3.8, 5.2, .58), (15, 8.5, 4.4, .80), (17, 12.0, 4.0, 1.12), (20.5, 11.5, 3.6, 1.20), (24, 3.4, 4.0, .85), (28.5, 2.4, 5.0, .55)]
BAND_B = [(56, 5.0, 3.8, .85), (60, 6.5, 5.4, .85), (63.5, 13.0, 7.0, 1.30), (66.5, 14.0, 7.5, 1.45), (70, 11.0, 8.0, 1.40)]

# how far the gold and coral of the low sun climb into the sky above it
TINT_A = [(0, .22), (28.5, .22)]
TINT_B = [(56, .30), (61, .40), (63.5, .50), (66, .45), (70, .35)]


def _curves(rows, log=False):
    t = [r[0] for r in rows]; cols = []
    for j in range(1, len(rows[0])):
        v = [r[j] if isinstance(r[j], tuple) else (r[j],) for r in rows]; cols.append([_pchip(t, [q[k] for q in v]) for k in range(len(v[0]))])
    return cols


_C = {k: _curves(v) for k, v in dict(SA=SUN_A, SB=SUN_B, KA=SKY_A, KB=SKY_B, LA=LAMP_A, LB=LAMP_B, WA=WARM_A, WB=WARM_B, AA=AIR_A, AB=AIR_B, NA=NIGHT_A, NB=NIGHT_B, BA=BACK_A, BB=BACK_B, HA=BAND_A, HB=BAND_B, TA=TINT_A, TB=TINT_B).items()}


def state(t):
    e = "A" if t < 45 else "B"; f = lambda k: [tuple(float(c(t)) for c in col) for col in _C[k + e]]
    (el,), (power,), scol = f("S"); zen, mid, hsun, hanti, glow, cloud = f("K"); (clouds,), (stars,), (mist,), (water,), (up,), (down,) = f("L"); wup, wdown = f("W"); (haze,), (band,) = f("A"); (milk,), (top,) = f("N"); (back,), wback = f("B"); (high,), (narrow,), (heart,) = f("H"); (warm,), = f("T")
    az = EVENING_AZ if e == "A" else MORNING_AZ; a, h = math.radians(az), math.radians(el)
    return dict(t=t, sun=(math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)), el=el, az=az, power=power, scol=scol, zen=zen, mid=mid, hsun=hsun, hanti=hanti, glow=glow, cloud=cloud,
                clouds=clouds, stars=stars, mist=mist, water=water, up=up, down=down, wup=wup, wdown=wdown, haze=haze, band=band, milk=milk, top=top, wtop=(.70, .78, 1.0), back=back, wback=wback, high=high, narrow=narrow, warm=warm, heart=heart, wheart=(1, .60, .34), wfar=tuple(.45 * c + .55 * w for c, w in zip(wback, (.95, 1.0, .80))))


if __name__ == "__main__":
    for t in list(range(0, 30, 2)) + list(range(56, 72, 2)):
        s = state(t); print(t, f"sun {s['el']:.1f} deg {s['power']:.2f}  up {s['up']:.2f}  stars {s['stars']:.2f}  zenith", [round(c, 3) for c in s["zen"]])
