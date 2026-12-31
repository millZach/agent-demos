"""Who drives where, on top of the list in people/cars.py (FLEET), so that nobody drives into anybody. drive.install() calls change(); no bpy in here, src/city/roadcheck.py uses it alone.
A car may have a 7th entry (ta, tb, v2): from second ta to tb its speed goes softly from v to v2. Places at 0 s of all cars that stay are the old ones."""
import math

OUT = -400.0                                                             # a car that is left out waits far behind the camera, so that all others keep their number (colour, plate, driver)
AXLE = dict(van=1.83, bus=3.15)                                          # half the distance between the axles, all others 1.42
NEW = {
    # near crossing: 6K37 and the black car behind it have the way free; the others wait behind the stop line (y = -40.4)
    33: dict(s=-43.7, v=0.0, brake=1), 35: dict(s=-50.6, v=0.0, brake=1),            # R1
    34: dict(s=-43.4, v=0.0, brake=1), 37: dict(s=-50.2, v=0.0, brake=1),            # R2
    36: dict(s=-43.5, v=0.0, brake=1),                                               # R3
    32: dict(s=OUT, lane="R1", v=0.0),                                               # stood across the lanes, inside three others
    4: dict(ease=(1.5, 6.0, 0.0)), 5: dict(s=-3.0),                                  # R2: one comes to rest before the steam pipe, the other is past it
    # left avenue: the first three stop before the zebra (people walk there), whoever comes behind brakes softly
    19: dict(ease=(0.0, 2.1, 0.0)), 23: dict(ease=(4.0, 8.3, 0.0)), 25: dict(ease=(2.5, 8.4, 0.0)),          # L1
    20: dict(ease=(1.0, 4.6, 0.0)), 22: dict(ease=(1.5, 5.7, 0.0)), 26: dict(ease=(5.0, 9.0, 1.0)),          # L2
    21: dict(ease=(3.0, 6.8, 0.0)), 24: dict(ease=(4.0, 8.4, 0.5)),                                          # L3
    31: dict(ease=(4.0, 7.0, 0.8)),                                                                          # A1: rolls on before somebody walks up to it from behind
}


def change(cars):
    """cars: names of people/cars.py (its globals) or anything with FLEET, where, plan"""
    F, plan = cars["FLEET"], cars["plan"]
    for i, n in NEW.items():
        c = list(F[i][:6])
        c[1], c[2], c[3], c[5] = n.get("lane", c[1]), n.get("s", c[2]), n.get("v", c[3]), n.get("brake", c[5])
        F[i] = tuple(c) + ((n["ease"],) if "ease" in n else ())

    def where(c, t):
        d = plan.LANES[c[1]]["dir"]
        s = c[2] + (d[0] + d[1]) * went(c, t)
        a = AXLE.get(c[0], 1.42)
        if "x" in plan.LANES[c[1]] and abs(s - plan.BEND_Y) < a:             # on the bend of the avenue: front and rear axle each stand on the lane, the car turns bit by bit (it jumped by 14 degrees in one picture)
            (x0, y0, _), (x1, y1, _) = plan.lane(c[1], s - d[1] * a), plan.lane(c[1], s + d[1] * a)
            return (x0 + x1) / 2, (y0 + y1) / 2, math.atan2(y1 - y0, x1 - x0), s
        return (*plan.lane(c[1], s), s)
    cars["where"], cars["went"] = where, went


def went(c, t):
    """metres driven since 0 s (before it: below zero)"""
    v = c[3]
    if len(c) < 7 or t <= c[6][0]:
        return v * t
    a, b, v2 = c[6]
    u = min((t - a) / (b - a), 1.0)
    return v * t + (v2 - v) * ((b - a) * (u ** 3 - u ** 4 / 2) + max(t - b, 0.0))          # speed: v + (v2 - v) * (3uu - 2uuu)
