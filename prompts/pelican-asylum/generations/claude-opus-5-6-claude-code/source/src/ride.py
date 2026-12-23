"""The two rides off the end of the road: the one that opens the film and the one that closes it.

Pure Python, no bpy. shots.py, the sets, the birds and the finish all take the ride from here, so nobody
re-types a number. World metres, Z up; the road runs along +Y, ends in mid-air at ROAD_END and the asylum's
gate is under it. Heading: degrees anticlockwise from +X, so riding along the road is heading 90.

Bike space (assets/bike.py): origin on the ground midway between the axles, +X forward, -Y its right, which is
the drive side. The cartoon pair and the real pair both stand in it, at scale BIRD, and share one root.

    pair(t)        where the first pair's root is, and how it is turned, 0 .. crash
    pair2(t)       the same for the second pair, fall_2 .. the loop (and the sunny road again after it)
    wheel(t), crank(t), wheel2(t), crank2(t)      radians turned
    mood(t)        0 merry .. 1 terrified
    real(t)        0 cartoon .. 1 real pelican, the sweep of the transformation
    day(t)         1 while the sunny cartoon world is what the page shows
    tab(t)         1 the page fills the screen .. 0 gone into its X
"""
import math

ROAD_Z, ROAD_END = 31.0, -58.0
ROAD_START = -190.0                      # it must run at least this far back, by day and by night
ROAD_HALF = 2.6                          # half the carriageway, kerb to centre line
LANE = 0.0                               # the pair rides this x
BIRD = 1.2                               # the scale both pairs stand at
CRASH_Y = -9.4                           # shots.WRECK
WHEEL_R = 0.270 * BIRD                   # bike.R at scale

TAB, GONE, EDGE, CRASH = 2.0, 2.5, 2.6, 5.2
TURN0, TURN1 = 3.2, 4.1                  # turning real
FALL_T = CRASH - EDGE
CRUISE, LAUNCH = 10.0, (CRASH_Y - ROAD_END) / FALL_T       # metres a second: merry, and off the edge (18.7)
G = 2 * ROAD_Z / FALL_T ** 2             # what it takes to land on the forecourt at CRASH (9.17)

LOOP, DURATION = 59.5, 60.0
FALL_2, EDGE_2 = 55.1, 56.0
LAND_2 = EDGE_2 + FALL_T                 # the second one lands at 58.6, a speck by the gate


def smooth(a, b, x):
    k = min(1.0, max(0.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


def _road(t):
    """(metres along the road, speed) of the first ride up to the edge. Merry until the tab closes, then the
    storm is at its back and the road falls away under it."""
    ramp = EDGE - TAB
    a = (LAUNCH - CRUISE) / ramp
    u = max(0.0, min(t, EDGE) - TAB)
    y_tab = ROAD_END - (CRUISE * ramp + 0.5 * a * ramp * ramp)
    return y_tab + CRUISE * (min(t, TAB) - TAB) + CRUISE * u + 0.5 * a * u * u, CRUISE + a * u


START_Y = _road(0.0)[0]                  # -86.6


def _fallen(u):
    return ROAD_Z - 0.5 * G * u * u


def pair(t):
    """dict(pos, heading, pitch, roll, scale). Turn it: roll about its own +X, then pitch about its own +Y (positive
    tips the front wheel DOWN), then heading about world Z. Matrix = Rz(heading) @ Ry(pitch) @ Rx(roll)."""
    if t < EDGE:
        y, _ = _road(t)
        scare = smooth(TAB + 0.1, TAB + 0.35, t)
        wobble = math.sin(t * 23.0) * 3.0 * scare
        return dict(pos=(LANE, y, ROAD_Z), heading=90.0 + wobble, pitch=0.0, roll=1.6 * math.sin(t * math.tau / 1.5),
                    scale=BIRD)
    u = min(t, CRASH) - EDGE
    y, z = ROAD_END + LAUNCH * u, _fallen(u)
    # over the edge it dips, hangs all but level while it turns real, then goes over forwards and slews round so
    # that it comes down as shots.py has the wreck: heading 0, square on its wheels, once round
    dip = 17.0 * smooth(EDGE, EDGE + 0.45, t) - 9.0 * smooth(TURN0, TURN0 + 0.5, t)
    over = 352.0 * smooth(TURN1 + 0.05, CRASH, t) ** 1.15
    pitch = dip + over
    lift = 0.6 * BIRD                    # it turns about the middle of the pair, not about its tyres
    heading = 90.0 * (1 - smooth(4.35, CRASH, t))
    roll = 9.0 * math.sin((t - EDGE) * 3.1) * (1 - smooth(TURN1, CRASH, t)) + 26.0 * math.sin(
        math.pi * smooth(TURN1, CRASH, t))
    h, p, r = (math.radians(v) for v in (heading, pitch, roll))
    # the middle of the pair (0, 0, lift) under Rz Ry Rx, taken off the ballistic point
    mx, my, mz = 0.0, -math.sin(r) * lift, math.cos(r) * lift
    mx, mz = mx * math.cos(p) + mz * math.sin(p), -mx * math.sin(p) + mz * math.cos(p)
    mx, my = mx * math.cos(h) - my * math.sin(h), mx * math.sin(h) + my * math.cos(h)
    return dict(pos=(LANE - mx, y - my, z + lift - mz), heading=heading, pitch=pitch % 360.0, roll=roll, scale=BIRD)


def centre(t):
    """The middle of the first pair: what a camera follows."""
    if t < EDGE:
        return (LANE, _road(t)[0], ROAD_Z + 0.6 * BIRD)
    u = min(t, CRASH) - EDGE
    return (LANE, ROAD_END + LAUNCH * u, _fallen(u) + 0.6 * BIRD)


def speed(t):
    return _road(t)[1] if t < EDGE else LAUNCH


def wheel(t):
    """Radians each wheel has turned: rolling on the road, running free in the air."""
    return (_road(min(t, EDGE))[0] - START_Y + LAUNCH * 0.8 * max(0.0, min(t, CRASH) - EDGE)) / WHEEL_R


def crank(t):
    """Radians the cranks have turned, forwards. An easy cadence, frantic from the moment the light goes."""
    merry, mad = 2.0 * math.tau / 1.5, 5.2 * math.tau / 1.5     # a turn in 0.75 s, then in 0.29 s
    u = max(0.0, min(t, CRASH) - TAB - 0.15)
    v = min(u, 0.4)
    return merry * min(t, CRASH) + (mad - merry) * (0.5 * v * v / 0.4 + max(0.0, u - 0.4))


def mood(t):
    return smooth(TAB + 0.10, TAB + 0.40, t)


def real(t):
    return min(1.0, max(0.0, (t - TURN0) / (TURN1 - TURN0)))


def tab(t):
    if t >= LOOP:
        return 1.0
    return 1.0 - smooth(TAB + 0.05, GONE, t)


def day(t):
    return 1.0 if t < TAB or t >= LOOP else 0.0


# ---------------------------------------------------------------- the last one, and round to the first frame

def pair2(t):
    """The second pelican, still a cartoon from first to last: off the end of the road at EDGE_2, down to the gate.
    From LOOP the page is back and this IS the first ride, half a second before the film starts."""
    if t >= LOOP:
        return pair(t - DURATION)
    if t < EDGE_2:
        y = ROAD_END - LAUNCH * (EDGE_2 - t)
        return dict(pos=(LANE, y, ROAD_Z), heading=90.0 + 3.0 * math.sin(t * 23.0), pitch=0.0,
                    roll=2.5 * math.sin(t * 9.0), scale=BIRD)
    u = min(t, LAND_2) - EDGE_2
    k = smooth(EDGE_2, LAND_2, t)
    return dict(pos=(LANE + 0.8 * u, ROAD_END + LAUNCH * u, _fallen(u)), heading=90.0 + 200.0 * k * k,
                pitch=(20.0 * smooth(EDGE_2, EDGE_2 + 0.4, t) + 640.0 * k * k) % 360.0, roll=70.0 * k * k, scale=BIRD)


def wheel2(t):
    return wheel(t - DURATION) if t >= LOOP else LAUNCH * (t - FALL_2) / WHEEL_R


def crank2(t):
    return crank(t - DURATION) if t >= LOOP else 5.2 * math.tau / 1.5 * (t - FALL_2)


def mood2(t):
    return 0.0 if t >= LOOP else 1.0


if __name__ == '__main__':
    print('starts at y %.1f, launches at %.1f m/s, g %.2f' % (START_Y, LAUNCH, G))
    for t in (0, 1, 2, 2.3, 2.6, 3.2, 3.65, 4.1, 4.4, 4.8, 5.0, 5.2):
        p = pair(t)
        print('%.2f  pos %6.2f %7.2f %6.2f  heading %6.1f pitch %6.1f roll %5.1f  crank %.1f turns'
              % (t, *p['pos'], p['heading'], p['pitch'], p['roll'], crank(t) / math.tau))
