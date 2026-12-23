"""St. Pelagia's, the Blender cut: the single source of truth for time, joins, layout, who stands and
walks where, the camera and the events.

Pure Python (no bpy), so the animatic, the final build and the sound mix can all import it.

The story: the drawing pedals; the tab shuts and it falls, turns real and crashes; two orderlies wheel the
bicycle off and march it in; down the corridor; one camera move round the patients in the day room; into
the rocker's pupil and out of a bound pelican's eye; ours is brought in and strapped beside it; the prompt
is typed over the two of them and the door slams; another drawn pelican falls toward the island; a
lightning flash whites out and the last frame runs on into the first.

World: metres, Z up. The corridor runs +Y from the front door (y = 0). Ground floor is z = 0.
Heading: degrees anticlockwise from +X. Time: seconds of film.

For builders:
    SCALE, BIRD       how much bigger than the pelican model each bird, and the bicycle, stands
    segment_of(t)     which camera and set is up: 'A' outside..day room, 'B' the cell, 'C' the sky with the
                      second fall, 'D' the sunny page again (the loop)
    walker(name, t)   where a walking bird is: x, y, ground z, heading, steps taken
    feet(name, t)     both feet in world space; a planted foot never moves
    fall(t), pair(t), transform_amount(t)   the drawing's fall and its turning real
    fall2(t), drawing_time(t)               the second falling card; the drawing's own clock where shown
    bike(t), bike_roll(t)                   the bicycle once it is real
    gate_swing(t), front_swing(t), cell_door_swing(t, segment), SLOT
    camera(t, segment), whiteout(t)
Walkers: 'ours' (our pelican), 'orderly_a' (its left), 'orderly_b' (its right), and from the eye match on
'inmate', which is our pelican again as it is brought into the cell and strapped ('ours' walks the same
way then). Each name's route changes over at T['eye_match'], while the cell door is shut.
"""
import math
from bisect import bisect_right

EDIT_FPS = 24       # Reference only for cues locked to the existing soundtrack and edit.
FPS = 60
OUTPUT = (2560, 1440)
DURATION = 60.0
FRAMES = int(round(DURATION * FPS))
PROMPT = 'Generate an SVG of a pelican riding a bicycle.'
# The film opens on the finished drawing (svg/final/pelican.svg) already moving. SVG_T0 is the drawing's
# own clock at film time 0: from 4 s on it is complete, pedalling at full speed, in a 3 s loop.
SVG_T0 = 4.0
SVG_LOOP = 3.0
# How much bigger than the pelican model each walker stands (assets/motion.BIRD and ORDERLY). The stride
# and eye heights are cut for these; the rider and its bicycle take BIRD too once they are real.
BIRD = 1.2
SCALE = dict(ours=BIRD, inmate=BIRD, orderly_a=1.34, orderly_b=1.27)

# (id, name, start, end)
SCENES = (
    ('s1', 'RENDERED', 0.0, 2.0),
    ('s2', 'THE FALL', 2.0, 6.0),
    ('s3', 'INTAKE', 6.0, 12.6),
    ('s4', 'THE CORRIDOR', 12.6, 22.1),
    ('s5', 'THE DAY ROOM', 22.1, 37.2),
    ('s6', 'ONE EYE', 37.2, 41.8),
    ('s7', 'ADMITTED', 41.8, 55.1),
    ('s8', 'NOW ADMITTING', 55.1, 60.0),
)

# How each part hands over to the next. `start`..`end` is the window the hand-over occupies.
JOINS = (
    dict(id='j1', start=2.0, end=3.2, kind='fall', name='bright world to night',
         note='the tab shuts and the world goes with it; it drops and we fall with it',
         how='The tab closes into its X and takes the cartoon world with it, uncovering the storm already '
             'behind it. The face turns to fear and the pelican and bicycle drop into cloud.'),
    dict(id='j2', start=2.9, end=4.5, kind='flash', name='flat to real',
         note='lightning: the drawing turns into a real pelican on a real bicycle, mid-air',
         how='The camera comes round square to the drive side and holds the whole of the pair while a front '
             'of light crosses it, head first. Then it tumbles and we ride down to the crash at the gate.'),
    dict(id='j3', start=11.4, end=13.8, kind='walk', name='courtyard to indoors',
         note='one walk: we follow the three of them through the front door',
         how='The orderlies march it up from the gate; the camera follows through the front door without '
             'breaking stride.'),
    dict(id='j4', start=20.4, end=23.4, kind='turn', name='corridor to day room',
         note='same walk, turning right through the day room doorway; the camera goes on alone',
         how='The walk bends right through the double-width doorway. The three stop just inside and the '
             'camera glides on into the room, round one patient after another without a cut.'),
    dict(id='j5', start=37.4, end=41.8, kind='match', name='one eye to another',
         note="into the rocker's pupil, out of a bound pelican's, in the padded cell",
         how='The rocker stops rocking and turns one eye to us. The camera goes into the pupil; an 8-frame '
             'dissolve lands on another eye, same size and place, and pulling back we find a pelican '
             'already strapped in a padded cell, a second stool beside it.'),
    dict(id='j6', start=51.0, end=55.1, kind='slam', name='prompt, send, door',
         note='the same prompt typed over the two of them; send; the door slams',
         how='The orderlies leave, the prompt box types over the two bound birds, and as send is pressed '
             'the door is slammed on them.'),
    dict(id='j7', start=54.9, end=55.6, kind='cut', name='back to the sky',
         note='hard cut on the slam: the storm over the island, and another one falling',
         how='Another drawn pelican on its bicycle is falling toward the island; the title comes up over it.'),
    dict(id='j8', start=59.2, end=60.0, kind='flash', name='whiteout into the loop',
         note='lightning whites out; the white clears on the sunny drawing that opened the film',
         how='At the height of the flash the picture is cut to the opening page, its pedalling clock set so '
             'that the last frame runs on into the first.'),
)

NEVER = 999.0
# Named instants. Everything timed hangs off these.
T = dict(
    cursor_start=0.8, tab_close=2.0, fear_full=2.45, page_gone=2.5, fall_start=2.4, cloud=2.8,
    lightning_1=3.2, transform=3.2, transform_end=4.1, crash=5.2, lightning_2=6.1,
    front_door_open=2.9, front_door_open_end=3.5, orderlies_out=3.4, gate_open=4.1, gate_open_end=4.9,
    haul=6.3, bike_take=6.6, haul_end=7.1, walk=7.3, bike_drop=10.2, inside=12.6,
    card_1=14.2, card_2=16.3, card_3=18.4, daydoor=20.4, arrive=22.8,
    # the day room: when the camera settles on each patient
    spoons=23.2, spoon_slip=24.3, arguer=26.9, argue_flap=27.6, pedaller=30.7, counter=33.7, rocker=36.4,
    rock_stop=37.2, eye_push=37.4, eye_match=39.6,
    # the cell
    door_open=41.8, door_open_end=42.5, notice=43.2, at_cell=46.1, jacket=46.3, jacket_end=48.2,
    bill_strap=48.3, bill_strap_end=49.1, depart=49.2, typing_start=50.6, typing_end=53.9,
    prompt_send=54.25, slam=54.65,
    # the sky again
    fall_2=55.1, title=55.5, lightning_3=59.0, white=59.45, loop=59.5,
    # Events of the old story that assets/ and film/ may still look up: parked past the end so they never
    # fire. Delete once nothing reads them.
    leave=39.6, look=NEVER, recoil=NEVER, stand=NEVER, eye_slot=NEVER,
)
DISSOLVE = (T['eye_match'] - 4 / EDIT_FPS, T['eye_match'] + 4 / EDIT_FPS)
# (event, metres): the lens shakes when something hits
JOLTS = (('crash', 0.09), ('slam', 0.012))


def _smooth(a, b, x):
    k = min(1.0, max(0.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


def segment_of(t):
    """'A' from the page to the day room, 'B' the cell, 'C' the second fall, 'D' the page again."""
    return 'A' if t < T['eye_match'] else 'B' if t < T['fall_2'] else 'C' if t < T['loop'] else 'D'


# ---------------------------------------------------------------------------- layout
CORRIDOR = dict(half_width=1.6, height=3.2, y0=0.0, y1=20.0)
GATE_Y = -7.0
CARDS = (  # (id, side -1 left / +1 right, y, lines)
    ('card1', -1, 4.0, ('PATIENT 0412', 'Left foot never', 'reached the pedal')),
    ('card2', +1, 6.8, ('PATIENT 1358', 'Born without', 'a down tube')),
    ('card3', -1, 9.6, ('PATIENT 2439', 'Beak drawn as a', 'separate shape')),
)
CARD_X, CARD_Z = 1.24, 1.55
DAYDOOR = (11.3, 13.5)  # y of the doorway in the corridor's right wall
DAYROOM = dict(x0=1.9, x1=9.8, y0=7.8, y1=17.0, height=3.4)
CELL = dict(x0=-1.7, x1=1.7, y0=20.3, y1=23.8, height=2.8, door_half=0.6, door_height=2.2)
# The barred window in the cell door (plane y = CELL.y0 - 0.3).
SLOT = dict(x0=-0.19, x1=0.19, z0=1.32, z1=1.62, bars=(-0.095, 0.0, 0.095), bar_radius=0.012)

# Patients who stay put. `heading` is the way the body faces. 'strapped' is the one already bound: it faces
# the back of the cell, where the camera is, with the door behind it.
ACTORS = dict(
    arguer=dict(x=4.5, y=14.5, heading=114.0),
    spoonist=dict(x=6.65, y=13.75, heading=-97.0),
    pedaller=dict(x=6.0, y=10.2, heading=38.0),
    counter=dict(x=8.75, y=11.2, heading=-8.0),
    rocker=dict(x=8.7, y=15.7, heading=-140.0),
    strapped=dict(x=-0.55, y=21.85, heading=90.0),
)
# Our pelican's stool, beside it. Not in ACTORS: nobody is built there until it walks in.
CELL_SEAT = dict(x=0.55, y=21.85, heading=90.0)
SEATS = dict(pedaller=0.55, strapped=0.62, ours=0.62)  # stool heights


def ground(x, y):
    """Height a foot rests at: wet path outside, floor inside, padding in a cell."""
    if y < -0.3:
        return -0.025
    if y > CELL['y0'] - 0.05 and CELL['x0'] < x < CELL['x1']:
        return 0.05
    return 0.0


EYE_FWD, EYE_OUT, EYE_UP = 0.03 * BIRD, 0.078 * BIRD, 0.022 * BIRD


def _eye(head, heading):
    """World position of the left eye and the way it looks, for a head at `head` facing `heading`."""
    h = math.radians(heading)
    f, left = (math.cos(h), math.sin(h)), (-math.sin(h), math.cos(h))
    pos = (head[0] + f[0] * EYE_FWD + left[0] * EYE_OUT,
           head[1] + f[1] * EYE_FWD + left[1] * EYE_OUT,
           head[2] + EYE_UP)
    return pos, (left[0], left[1], 0.0)


# The two eyes of the match. Each head is pinned side-on, left eye to the camera. *_FACING is the world
# direction (degrees) that eye looks: the value to hand assets/motion.eye_pin as `facing`.
HEAD_R, HEAD_R_HEADING = (8.47, 15.5, 1.02), 147.0  # the rocker, from rock_stop
EYE_R, NORMAL_R = _eye(HEAD_R, HEAD_R_HEADING)
EYE_R_FACING = HEAD_R_HEADING + 90.0
HEAD_B, HEAD_B_HEADING = (-0.55, 22.10, 1.45), 0.0  # the bound one, at the match
EYE_B, NORMAL_B = _eye(HEAD_B, HEAD_B_HEADING)
EYE_B_FACING = HEAD_B_HEADING + 90.0
MATCH_DIST, MATCH_LENS = 0.13, 115.0  # the pupil is about 70% of the frame height
HEAD_SLOT, HEAD_SLOT_HEADING = (0.08, 20.17, 1.45), 180.0  # old ending; read by assets/ until rewritten
EYE_SLOT = _eye(HEAD_SLOT, HEAD_SLOT_HEADING)[0]


# ---------------------------------------------------------------------------- doors
def gate_swing(t):
    """Degrees the gate leaves have swung in (towards +y)."""
    return 87.0 * _smooth(T['gate_open'], T['gate_open_end'], t)


def front_swing(t):
    return 91.0 * _smooth(T['front_door_open'], T['front_door_open_end'], t)


def cell_door_swing(t, segment=None):
    """Degrees the cell door stands open into the corridor, hinged on its left (x = -0.6). Shut until it is
    opened to bring ours in; slammed once the prompt is sent."""
    if segment is None:
        segment = 'A' if t < T['eye_match'] else 'B'
    if segment == 'A':
        return 0.0
    opened = _smooth(T['door_open'], T['door_open_end'], t)
    shut = min(1.0, max(0.0, (t - (T['slam'] - 0.42)) / 0.42)) ** 2
    bounce = 0.0
    if t > T['slam']:
        bounce = 3.5 * math.exp(-(t - T['slam']) * 9) * abs(math.sin((t - T['slam']) * 24))
    return 90.0 * opened * (1 - shut) + bounce


# ---------------------------------------------------------------------------- curves
def _curve(keys, t, angles=()):
    """Cubic through (time, v1, v2, ...) keys. A value that is equal on both keys of a span holds still
    exactly; `angles` are the value columns that wrap at 360."""
    times = [k[0] for k in keys]
    i = min(max(bisect_right(times, t) - 1, 0), len(keys) - 2)
    t0, t1 = times[i], times[i + 1]
    h = t1 - t0
    s = min(1.0, max(0.0, (t - t0) / h))
    s2, s3 = s * s, s * s * s
    out = []
    for c in range(1, len(keys[0])):
        def value(j, ref):
            v = keys[j][c]
            if c - 1 in angles:
                v = ref + (v - ref + 180) % 360 - 180
            return v

        p0 = keys[i][c]
        p1 = value(i + 1, p0)

        def slope(j, here):
            if j <= 0 or j >= len(keys) - 1:
                return 0.0
            a, b = value(j - 1, here), value(j + 1, here)
            if abs(a - here) < 1e-6 or abs(b - here) < 1e-6:
                return 0.0
            return (b - a) / (times[j + 1] - times[j - 1])

        m0, m1 = slope(i, p0), slope(i + 1, p1)
        out.append((2 * s3 - 3 * s2 + 1) * p0 + (s3 - 2 * s2 + s) * h * m0
                   + (-2 * s3 + 3 * s2) * p1 + (s3 - s2) * h * m1)
    return out


# monotone cubic helpers, for the pace of the walk, the falls and the camera
def _slopes(ts, vs):
    n = len(ts)
    d = [(vs[i + 1] - vs[i]) / (ts[i + 1] - ts[i]) for i in range(n - 1)]
    m = [0.0] * n  # rest at both ends of a segment
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            h0, h1 = ts[i] - ts[i - 1], ts[i + 1] - ts[i]
            w1, w2 = 2 * h1 + h0, h1 + 2 * h0
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    return m


def _raw(track, t):
    ts, channels, slopes = track
    i = 0
    while i < len(ts) - 2 and t >= ts[i + 1]:
        i += 1
    h = ts[i + 1] - ts[i]
    s = min(1.0, max(0.0, (t - ts[i]) / h))
    s2, s3 = s * s, s * s * s
    h00, h10, h01, h11 = 2 * s3 - 3 * s2 + 1, s3 - 2 * s2 + s, -2 * s3 + 3 * s2, s3 - s2
    return [h00 * c[i] + h10 * h * m[i] + h01 * c[i + 1] + h11 * h * m[i + 1]
            for c, m in zip(channels, slopes)]


def _table(keys):
    """A _raw track of (time, v1, v2, ...) keys."""
    ts = [k[0] for k in keys]
    chans = [[k[i] for k in keys] for i in range(1, len(keys[0]))]
    return ts, chans, [_slopes(ts, c) for c in chans]


# ---------------------------------------------------------------------------- who walks where
def _path(points):
    """A smooth path through (x, y, heading) points, tabulated as (metres walked, x, y, heading), so that a
    metre is a metre whatever the spacing of the points."""
    keys, s = [], 0.0
    for i, p in enumerate(points):
        s += math.dist(p[:2], points[i - 1][:2]) if i else 0.0
        keys.append((s, *p))
    n = int(s / 0.02) + 1
    dense = [_curve(keys, s * i / n, (2,)) for i in range(n + 1)]
    metres = [0.0]
    for a, b in zip(dense, dense[1:]):
        metres.append(metres[-1] + math.dist(a[:2], b[:2]))
    return (metres, *map(list, zip(*dense)))


def _along(path, metres):
    """(x, y, heading) that far along a path."""
    m, xs, ys, hs = path
    i = min(max(bisect_right(m, metres) - 1, 0), len(m) - 2)
    k = min(1.0, max(0.0, (metres - m[i]) / (m[i + 1] - m[i])))
    return (xs[i] + (xs[i + 1] - xs[i]) * k, ys[i] + (ys[i + 1] - ys[i]) * k,
            hs[i] + ((hs[i + 1] - hs[i] + 180) % 360 - 180) * k)


# The walk of the three together (our pelican's spot): in from the gate to just inside the day room. A path,
# and a pace of (time, metres along) keys, so the speed is set in one place and never surges.
_IN = _path(((0.2, -8.7, 90), (0.2, -8.6, 90), (0.2, -5.6, 90), (0.0, -3.0, 90), (0.0, 3.0, 90), (0.0, 7.0, 90),
             (0.0, 10.45, 90), (0.2, 11.55, 63), (0.9, 12.13, 22), (1.8, 12.2, -3), (2.4, 11.95, -35),
             (2.75, 11.55, -55)))
S_IN = _IN[0][-1]
_PACE_IN = ((T['walk'], 0.0), (T['walk'] + 0.9, 1.0), (T['inside'], 8.7), (T['arrive'] - 0.9, S_IN - 1.1),
            (T['arrive'], S_IN))
# stopped just inside, they turn to face into the room
_TURNS = ((T['arrive'], -55), (T['arrive'] + 1.4, 35), (T['eye_match'], 35))
_ANGLE = (2,)  # heading is the third value column


def _metres(pace, t):
    ts, vs = [k[0] for k in pace], [k[1] for k in pace]
    return _raw((ts, [vs], [_slopes(ts, vs)]), t)[0]


def _time_at(pace, metres):
    lo, hi = pace[0][0], pace[-1][0]
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _metres(pace, mid) < metres else (lo, mid)
    return lo


def group(t):
    """(x, y, heading) of the walking party, up to the eye match."""
    if t < T['arrive']:
        return _along(_IN, _metres(_PACE_IN, max(t, T['walk'])))
    end = _along(_IN, S_IN)
    return (end[0], end[1], _curve(_TURNS, t, (0,))[0])


# Where the orderlies hold themselves around it: (metres along, a_left, a_ahead, b_right, b_ahead). Wide
# where there is room, so our pelican is seen whole between two coats; filed ahead of it through doorways.
_WIDE, _DOOR = (0.74, 0.45, 0.73, 0.45), (0.47, 0.70, 0.47, 0.70)
_TURN, _STAND = (0.53, 0.70, 0.60, 0.55), (0.70, 0.40, 0.74, 0.30)
_FORM_IN = ((0.0, 0.62, 0.3, 0.76, 0.3), (2.5, 0.6, 0.4, 0.66, 0.3), (4.6, 0.7, 0.5, 0.7, 0.5),
            (7.3, *_DOOR), (9.0, *_DOOR), (11.4, *_WIDE), (17.4, *_WIDE), (19.1, 0.50, 0.74, 0.55, 0.70),
            (20.5, 0.42, 0.78, 0.47, 0.80), (22.2, 0.42, 0.78, 0.47, 0.80), (S_IN, *_STAND))
_FORM = tuple((_time_at(_PACE_IN, s), *v) for s, *v in _FORM_IN)


def _wheeling(t):
    """The party's heading as the orderlies wheel round it: averaged over two seconds, so the one
    on the outside of a turn is not flung round."""
    here = group(t)[2]
    return here + sum((group(t + k * 0.16)[2] - here + 180) % 360 - 180 for k in range(-6, 7)) / 13


def _in_formation(side, t):
    gx, gy, gh = group(t)
    al, aa, bl, ba = _curve(_FORM, t)
    left, ahead = (al, aa) if side == 'a' else (-bl, ba) if side == 'b' else (0.0, 0.0)
    h = math.radians(_wheeling(t) if side != 'o' else gh)
    return (gx + math.cos(h) * ahead - math.sin(h) * left,
            gy + math.sin(h) * ahead + math.cos(h) * left, gh)


def _march(side):
    """The shared walk as keys, five a second."""
    n = int(round((T['eye_match'] - T['walk']) * 5))
    out = []
    for i in range(n + 1):
        t = T['walk'] + (T['eye_match'] - T['walk']) * i / n
        out.append((round(t, 4),) + tuple(round(v, 4) for v in _in_formation(side, t)))
    return out


ROUTES = dict(  # (t, x, y, heading), up to the eye match
    ours=[
        (T['crash'], 0.15, -8.75, -60), (T['haul'] + 0.4, 0.15, -8.75, -60),  # lies where it fell, is hauled up
        *_march('o'),
    ],
    orderly_a=[  # out of the front door, down through the opening gate
        (3.4, -0.45, -3.6, -90), (4.3, -0.52, -4.8, -90), (5.1, -0.60, -6.1, -90), (5.7, -0.68, -7.2, -92),
        (6.2, -0.76, -8.2, -75), (6.6, -0.80, -8.5, -60),
        *_march('a'),
    ],
    orderly_b=[
        (3.5, 0.45, -3.5, -90), (4.4, 0.52, -4.8, -90), (5.2, 0.60, -6.2, -90), (5.8, 0.57, -7.3, -90),
        (6.4, 0.80, -8.12, -108), (6.9, 1.07, -8.53, -125),
        *_march('b'),
    ],
)
_E = T['eye_match']
_BROUGHT = [  # ours: through the door, round to its stool, turns to face the room and backs onto it
    (_E, 0.15, 18.15, 90), (42.5, 0.15, 18.15, 90), (43.65, 0.1, 19.55, 90), (44.2, 0.14, 20.55, 82),
    (44.7, 0.88, 21.25, 62), (45.05, 0.98, 21.95, 105), (45.4, 0.6, 22.24, 90), (45.6, 0.58, 22.23, 90),
    (T['at_cell'], CELL_SEAT['x'], CELL_SEAT['y'], 90), (60.0, CELL_SEAT['x'], CELL_SEAT['y'], 90),
]
ROUTES_B = dict(  # from the eye match: outside the cell door, which is shut until door_open
    inmate=_BROUGHT,
    ours=_BROUGHT,
    orderly_a=[  # goes in first and straps from behind; leaves last and slams the door
        (_E, 0.8, 18.5, 105), (42.15, 0.8, 18.5, 105), (42.7, 0.4, 19.45, 105), (43.1, -0.05, 20.2, 95),
        (43.5, -0.35, 20.86, 120), (43.95, -0.75, 20.86, 8), (44.8, -0.75, 20.86, 10),   # lets ours by
        (45.7, 0.0, 21.18, 50),
        (50.5, 0.0, 21.18, 50), (50.95, -0.05, 20.75, -80), (51.3, 0.02, 20.1, -90), (51.8, -0.05, 18.95, -105),
        (52.2, -0.32, 18.3, 180), (52.9, -1.1, 18.6, 95), (T['slam'] - 0.55, -1.1, 18.65, 90),
        (T['slam'], -0.6, 18.65, 82), (60.0, -0.6, 18.65, 82),
    ],
    orderly_b=[
        (_E, 0.55, 17.0, 90), (42.5, 0.55, 17.0, 90), (44.2, 0.14, 19.45, 90), (44.95, 0.14, 20.4, 80),
        (45.45, 0.7, 21.1, 45), (46.0, 0.92, 21.05, 138), (T['depart'], 0.92, 21.05, 138),
        (49.8, 0.62, 20.7, -150), (50.3, 0.12, 20.28, -100), (50.85, 0.22, 19.0, -80), (51.6, 0.75, 17.9, -75),
        (60.0, 0.75, 17.9, -75),
    ],
)
STEP = 0.50          # metres of travel per footfall
FOOT_APART = 0.10    # each foot's distance from the centre line
_HZ = 48


def _sample(keys):
    """(times, x, y, heading, distance walked) at _HZ. Turning on the spot counts as walking."""
    t0, t1 = keys[0][0], keys[-1][0]
    n = int(math.ceil((t1 - t0) * _HZ))
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    vals = [_curve(keys, t, _ANGLE) for t in ts]
    s = [0.0]
    for a, b in zip(vals, vals[1:]):
        turn = abs((b[2] - a[2] + 180) % 360 - 180)
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]) + 0.17 * math.radians(turn))
    return ts, [v[0] for v in vals], [v[1] for v in vals], [v[2] for v in vals], s


def _interp(xs, ys, x):
    i = min(max(bisect_right(xs, x) - 1, 0), len(xs) - 2)
    k = (x - xs[i]) / (xs[i + 1] - xs[i]) if xs[i + 1] > xs[i] else 0.0
    return ys[i] + (ys[i + 1] - ys[i]) * min(1.0, max(0.0, k))


def _gait(track, step=STEP):
    """Footfalls: [(lift, land, foot 0 left / 1 right, (x, y, heading) it comes down on)]."""
    ts, xs, ys, hs, s = track
    moving = [(s[i + 1] - s[i]) / (ts[i + 1] - ts[i]) > 0.07 for i in range(len(ts) - 1)]
    spans = []
    for i, m in enumerate(moving):
        if m and spans and ts[i] - ts[spans[-1][1]] < 0.2:
            spans[-1][1] = i + 1
        elif m:
            spans.append([i, i + 1])

    def when(dist):
        i = min(max(bisect_right(s, dist) - 1, 0), len(s) - 2)
        k = (dist - s[i]) / (s[i + 1] - s[i]) if s[i + 1] > s[i] else 0.0
        return ts[i] + (ts[i + 1] - ts[i]) * min(1.0, max(0.0, k))

    def under(t, foot):
        x, y, h = _interp(ts, xs, t), _interp(ts, ys, t), _interp(ts, hs, t)
        side = FOOT_APART if foot == 0 else -FOOT_APART
        return (x - math.sin(math.radians(h)) * side, y + math.cos(math.radians(h)) * side, h)

    steps, count = [], 0
    for i0, i1 in spans:
        total = s[i1] - s[i0]
        if total < 0.06:
            continue
        n = max(2, int(round(total / step)))
        for k in range(n):
            foot = count % 2
            count += 1
            lift, land = when(s[i0] + (k + 0.08) * total / n), when(s[i0] + (k + 0.92) * total / n)
            steps.append((lift, land, foot, under(when(s[i0] + min(n, k + 1.45) * total / n), foot)))
        # bring the other foot up square once it has stopped
        foot = count % 2
        last = under(ts[i1], foot)
        steps.append((ts[i1], min(ts[-1], ts[i1] + 0.2), foot, last))
        count += 1
    return steps, (under(ts[0], 0), under(ts[0], 1))


_TRACK = {name: _sample(keys) for name, keys in ROUTES.items()}
_TRACK_B = {name: _sample(keys) for name, keys in ROUTES_B.items()}
STEPS = {name: _gait(track) for name, track in _TRACK.items()}
# those two hurry through the cell door: shorter steps, so the trailing leg is not drawn out
_SHORT = dict(inmate=0.42, ours=0.42, orderly_b=0.42)
STEPS_B = {name: _gait(track, _SHORT.get(name, STEP)) for name, track in _TRACK_B.items()}


def _leg(name, t):
    """The route a walker is on at t: (track, steps)."""
    if name not in _TRACK or t >= T['eye_match']:
        return _TRACK_B[name], STEPS_B[name]
    return _TRACK[name], STEPS[name]


def walker(name, t):
    """dict(x, y, z, heading, steps, pace): `steps` counts footfalls (its fraction is the swing), `pace`
    is metres per second."""
    (ts, xs, ys, hs, s), (steps, _) = _leg(name, t)
    x, y = _interp(ts, xs, t), _interp(ts, ys, t)
    done = 0.0
    for lift, land, _, _ in steps:
        if t >= land:
            done += 1
        elif t > lift:
            done += (t - lift) / (land - lift)
    pace = (_interp(ts, s, t + 0.1) - _interp(ts, s, t - 0.1)) / 0.2
    return dict(x=x, y=y, z=ground(x, y), heading=_interp(ts, hs, t), steps=done, pace=pace)


def feet(name, t):
    """((x, y, z, heading, lift 0..1), ...) for the left and right feet."""
    steps, start = _leg(name, t)[1]
    state = [(start[0], 0.0, ground(start[0][0], start[0][1])), (start[1], 0.0, ground(start[1][0], start[1][1]))]
    for lift, land, foot, to in steps:
        if t <= lift:
            continue
        here, _, z = state[foot]
        z1 = ground(to[0], to[1])
        if t >= land:
            state[foot] = (to, 0.0, z1)
            continue
        k = (t - lift) / (land - lift)
        e = k * k * (3 - 2 * k)
        turn = (to[2] - here[2] + 180) % 360 - 180
        state[foot] = ((here[0] + (to[0] - here[0]) * e, here[1] + (to[1] - here[1]) * e, here[2] + turn * e),
                       math.sin(math.pi * k), z + (z1 - z) * e)
    return tuple((p[0], p[1], z + 0.085 * up, p[2], up) for p, up, z in state)


# ---------------------------------------------------------------------------- the falls and the bicycle
PAGE_CENTRE = (0.0, -37.0, 28.0)  # where the drawing hangs in the sky before the tab closes
PAGE_CAMERA_BACK = 7.0
# Bike space (assets/bike.py): origin on the ground midway between the axles, +X forward, viewer on -Y.
# Once real, bicycle and rider are drawn in it and then scaled by BIRD.
RIDER_CENTRE = (0.0, 0.0, 0.6)  # centre of the bicycle-and-rider picture in bike space
PAIR_SIZE = 0.417 * BIRD  # the flat card's scale at which its wheels are the real wheels
PAIR_WIDE = 1.37 * BIRD  # metres from tail to bill tip at that scale
_FALL = _table((  # (t, x, y, z of the picture's centre, spin about the view axis in degrees, card scale)
    (0.0, *PAGE_CENTRE, 0, 1.0), (T['fall_start'], *PAGE_CENTRE, 0, 1.0), (2.65, 0.02, -36.3, 26.8, 18, 0.93),
    (2.9, 0.05, -33.2, 23.2, -24, 0.74),
    # turning real: all but level, so it can be read
    (T['transform'], 0.0, -29.0, 18.5, -2, PAIR_SIZE), (3.65, 0.0, -25.5, 15.0, 3, PAIR_SIZE),
    (T['transform_end'], 0.0, -22.0, 11.8, -2, PAIR_SIZE),
    (4.4, 0.05, -19.0, 9.0, 30, PAIR_SIZE), (4.8, 0.03, -14.3, 4.8, 190, PAIR_SIZE),
    (T['crash'], 0.0, -9.4, RIDER_CENTRE[2] * BIRD, 360, PAIR_SIZE),
))
WRECK = (0.0, -9.4, 0.0)  # bike space origin where the bicycle hits


def fall(t):
    """((x, y, z), spin, card scale) of the picture's centre until the crash."""
    v = _raw(_FALL, min(t, T['crash']))
    return (v[0], v[1], v[2]), v[3], v[4]


def transform_amount(t):
    """0 the flat drawing .. 1 real: the x of assets/transform.set_transform."""
    return min(1.0, max(0.0, (t - T['transform']) / (T['transform_end'] - T['transform'])))


def pair(t):
    """The bike-space root of pelican-and-bicycle on the way down: pos, spin (degrees about +Y) and
    scale, which is BIRD from the moment it turns real. Until the fall starts the film holds it to the
    camera, exactly where it was drawn."""
    centre, spin, size = fall(t)
    k = BIRD * size / PAIR_SIZE
    a = math.radians(spin)
    cx, cz = RIDER_CENTRE[0] * k, RIDER_CENTRE[2] * k
    pos = (centre[0] - (cx * math.cos(a) + cz * math.sin(a)), centre[1],
           centre[2] - (-cx * math.sin(a) + cz * math.cos(a)))
    return dict(pos=pos, spin=spin, scale=k, heading=0.0)


_FALL_2 = _table((  # the second one, still only a drawing: (t, x, y, z of its centre, spin, card scale)
    (T['fall_2'], 0.4, -37.4, 28.6, 8, 1.0), (56.4, -0.35, -34.0, 24.6, -16, 1.0),
    (57.8, 0.3, -29.4, 19.6, 22, 1.0), (T['lightning_3'], 0.0, -25.6, 15.4, -10, 1.0),
    (T['loop'], 0.0, -24.4, 14.0, 6, 1.0),
))


def fall2(t):
    """((x, y, z), spin, card scale) of the second falling drawing, T['fall_2'] to T['loop']. It is the
    flat card throughout: frightened, pedalling for all it is worth."""
    v = _raw(_FALL_2, min(max(t, T['fall_2']), T['loop']))
    return (v[0], v[1], v[2]), v[3], v[4]


def drawing_time(t):
    """The drawing's own clock where the page is on screen: from SVG_T0 at film time 0, and in the loop at
    the end such that the last frame leads into the first (the 3 s pedal loop)."""
    return SVG_T0 + (t if t < T['loop'] else (t - DURATION) % SVG_LOOP)


def whiteout(t):
    """0..1 of white over the picture: the last flash, under which the picture cuts to the page."""
    return _smooth(T['white'] - 0.25, T['white'], t) * (1 - _smooth(T['loop'] + 0.04, T['loop'] + 0.4, t))


def _beside(t):
    """Where the bicycle is while orderly_a wheels it, on its far side."""
    w = walker('orderly_a', t)
    h = math.radians(w['heading'])
    return (w['x'] - math.sin(h) * 0.52, w['y'] + math.cos(h) * 0.52, w['z'], w['heading'])


def bike_roll(t):
    """Metres the real bicycle has been wheeled."""
    return max(0.0, group(min(max(t, T['walk']), T['bike_drop']))[1] - group(T['walk'])[1])


def bike(t):
    """The real bicycle: None before the flash, else dict(pos=bike space origin, heading, roll, spin,
    scale, bent). `spin` is the tumble about world +Y while it falls; roll < 0 leans it to its left."""
    if t < T['transform']:
        return None
    if t < T['crash']:
        p = pair(t)
        return dict(pos=p['pos'], heading=0.0, roll=0.0, spin=p['spin'], scale=p['scale'], bent=0.0)
    down = 80.0 * _smooth(T['crash'] + 0.05, T['crash'] + 0.45, t)
    if t > T['crash'] + 0.45:
        down -= 9.0 * math.exp(-(t - T['crash'] - 0.45) * 7) * abs(math.sin((t - T['crash'] - 0.45) * 16))
    lying = dict(pos=WRECK, heading=0.0, roll=down, spin=0.0, scale=BIRD,
                 bent=_smooth(T['crash'], T['crash'] + 0.1, t))
    up = _smooth(T['bike_take'], T['walk'] - 0.05, t)
    if up <= 0:
        return lying
    x, y, z, h = _beside(min(max(t, T['walk']), T['bike_drop']))
    lean = -17.0 * _smooth(T['bike_drop'], T['bike_drop'] + 0.55, t)
    return dict(pos=tuple(a + (b - a) * up for a, b in zip(WRECK, (x, y, z))), heading=h * up,
                roll=down * (1 - up) + lean, spin=0.0, scale=BIRD, bent=1.0)


# ---------------------------------------------------------------------------- events
def _typing_times():
    """When each character of the finale prompt appears: uneven, like a person."""
    weights = []
    for i, ch in enumerate(PROMPT):
        w = 1.0 + 0.55 * math.sin(i * 12.9898) ** 2
        if i and PROMPT[i - 1] == ' ':
            w += 0.9
        weights.append(w)
    total = sum(weights)
    t, out = T['typing_start'] + 0.25, []
    span = T['typing_end'] - t
    for w in weights:
        t += w / total * span
        out.append(round(t, 3))
    return tuple(out)


# The master Foley was printed at the first visible frame of each old character.
# Place each new glyph on the closest 60 Hz sample (at most 1/120 second away).
KEY_CLICKS = tuple(math.ceil(t * EDIT_FPS) / EDIT_FPS for t in _typing_times())
TYPING = tuple(math.floor(t * FPS + 0.5) / FPS for t in KEY_CLICKS)


def _ev(name, t, kind, dur=0.0, gain=1.0, pan=0.0):
    return dict(name=name, t=round(t, 3), type=kind, dur=round(dur, 3), gain=gain, pan=pan)


def _events():
    flap, slip = T['argue_flap'], T['spoon_slip']
    e = [
        _ev('musicbox_in', 0.0, 'musicBox', T['tab_close'], 0.6),
        _ev('wheel_squeak_1', 0.45, 'squeak', pan=-0.1),
        _ev('wheel_squeak_2', 1.35, 'squeak', pan=0.1),
        _ev('tab_close', T['tab_close'], 'click', pan=-0.4),
        _ev('frightened', T['fear_full'] - 0.15, 'croak', 0.6, 0.8),
        _ev('fall_whistle', T['fall_start'], 'fallWhistle', T['crash'] - T['fall_start']),
        _ev('storm_bed', T['tab_close'], 'rain', T['inside'] - T['tab_close']),
        _ev('surf_bed', T['crash'] - 0.6, 'surf', T['inside'] - T['crash'], 0.7),
        _ev('cloud_pass', T['cloud'], 'wind', 0.9),
        _ev('flash_thunder', T['transform'], 'thunder', 2.0),
        _ev('turns_real', T['transform'] + 0.05, 'sting', T['transform_end'] - T['transform'], 0.8),
        _ev('front_door', T['front_door_open'], 'creak', 1.0, 0.5),
        _ev('gate_creak', T['gate_open'], 'gateCreak', 1.0),
        _ev('crash', T['crash'], 'crash', 1.2),
        _ev('lighthouse_hum', T['crash'] + 0.2, 'drone', 5.0, 0.4, -0.5),
        _ev('thunder_2', T['lightning_2'], 'thunder', 2.0, 0.6, 0.4),
        _ev('hauled_up', T['haul'] + 0.1, 'croak', 0.5, 0.7),
        _ev('bike_taken', T['bike_take'], 'chain', 0.7, 0.7, -0.3),
        _ev('bike_dumped', T['bike_drop'] + 0.45, 'crash', 0.6, 0.45, -0.5),
        _ev('lamp_buzz_corridor', T['inside'], 'lampBuzz', T['eye_match'] - T['inside'], 0.6),
        _ev('rain_muffled', T['inside'], 'rainIndoor', T['fall_2'] - T['inside'], 0.35),
        _ev('drip_1', 15.2, 'drip', pan=0.4),
        _ev('chain_behind_door', 16.9, 'chain', 0.6, 0.5, -0.5),
        _ev('croak_behind_door', 19.0, 'croak', 0.5, 0.6, 0.5),
        _ev('drip_2', 20.6, 'drip', pan=-0.3),
        _ev('muttering_bed', T['daydoor'] + 0.4, 'mutter', T['eye_match'] - T['daydoor'] - 0.4, 0.45),
        _ev('spoon_clink_1', slip - 0.9, 'spoonClink'),
        _ev('spoon_clink_2', slip, 'spoonClink', gain=1.0),
        _ev('bill_clap_1', flap - 0.5, 'billClap', pan=-0.2),
        _ev('bill_clap_2', flap, 'billClap', pan=-0.2),
        _ev('bill_clap_3', flap + 0.5, 'billClap', gain=0.7, pan=-0.2),
        _ev('pedal_squeak_1', T['pedaller'] - 0.5, 'squeak'),
        _ev('pedal_squeak_2', T['pedaller'] + 0.35, 'squeak'),
        _ev('pedal_squeak_3', T['pedaller'] + 1.2, 'squeak'),
        _ev('spoke_tick_1', T['counter'] - 0.2, 'drip', gain=0.7, pan=0.2),
        _ev('spoke_tick_2', T['counter'] + 0.4, 'drip', gain=0.7, pan=0.2),
        _ev('spoke_tick_3', T['counter'] + 1.0, 'drip', gain=0.7, pan=0.2),
        _ev('rocker_creak_1', T['rocker'] - 0.45, 'creak', 0.4, 0.4),
        _ev('rocker_creak_2', T['rocker'] + 0.45, 'creak', 0.4, 0.4),
        _ev('rocking_stops', T['rock_stop'], 'sting', 1.0, 0.7),
        _ev('eye_swell', T['eye_push'], 'riser', T['eye_match'] - T['eye_push']),
        _ev('eye_match_hit', T['eye_match'], 'heartbeat', 1.4),
        _ev('lamp_buzz_cell', T['eye_match'], 'lampBuzz', T['fall_2'] - T['eye_match'], 0.5),
        _ev('breath_cell', T['eye_match'] + 1.0, 'breath', 1.2),
        _ev('cell_door_opens', T['door_open'], 'gateCreak', 0.8, 0.8),
        _ev('brought_in', T['notice'], 'croak', 0.4, 0.7),
        _ev('jacket_buckle_1', T['jacket'] + 0.5, 'chain', 0.35, 0.8, 0.2),
        _ev('jacket_buckle_2', T['jacket'] + 1.1, 'chain', 0.35, 0.8, 0.2),
        _ev('jacket_buckle_3', T['jacket_end'] - 0.15, 'chain', 0.35, 0.9, 0.2),
        _ev('bill_strap', T['bill_strap'] + 0.25, 'creak', 0.5, 0.9),
        _ev('prompt_send', T['prompt_send'], 'click', gain=1.0),
        _ev('door_slam', T['slam'], 'doorSlam'),
        _ev('storm_again', T['fall_2'], 'rain', T['loop'] - T['fall_2']),
        _ev('fall_whistle_2', T['fall_2'], 'fallWhistle', T['lightning_3'] - T['fall_2'], 0.8),
        _ev('title_sting', T['title'], 'sting', 1.5, 0.8),
        _ev('thunder_3', T['lightning_3'], 'thunder', 1.0),
        _ev('musicbox_back', T['loop'], 'musicBox', DURATION - T['loop'], 0.6),
    ]
    e += [_ev('key_%02d' % i, t, 'key', gain=0.7) for i, t in enumerate(TYPING)]
    # the bent wheel squeaks as its flat spot passes under: at 0.21 m rolled, then once a turn
    mark, n = 0.21, 1
    # The wheel recordings already exist in the locked soundtrack.
    for f in range(int(T['walk'] * EDIT_FPS), int(T['bike_drop'] * EDIT_FPS) + 1):
        if bike_roll(f / EDIT_FPS) >= mark:
            e.append(_ev('bike_squeak_%d' % n, f / EDIT_FPS, 'squeak', gain=0.6, pan=-0.3))
            mark, n = mark + 1.70 * BIRD, n + 1
    # every footfall that is seen or heard
    for tag, tracks, lo, hi in (('', STEPS, 0.0, T['eye_match']), ('cell_', STEPS_B, T['eye_match'], T['fall_2'])):
        for name, (steps, _) in tracks.items():
            if tag and name == 'ours':  # the same walk as 'inmate'
                continue
            e += [_ev('step_%s%s_%03d' % (tag, name, i), land, 'footstep',
                      gain=0.45 if name.startswith('orderly') else 0.3)
                  for i, (_, land, _, _) in enumerate(steps) if lo <= land < hi]
    return tuple(sorted(e, key=lambda d: d['t']))


EVENTS = _events()


# ---------------------------------------------------------------------------- camera
def _off(p, n, d):
    return (p[0] + n[0] * d, p[1] + n[1] * d, p[2] + n[2] * d)


def _trail(t, back, side, height, ahead, look_z, lens, look_side=0.0):
    """A camera key behind the walking party: `side` and `look_side` are metres to its right."""
    gx, gy, gh = group(t)
    f = (math.cos(math.radians(gh)), math.sin(math.radians(gh)))
    r = (f[1], -f[0])
    return (t, (gx - f[0] * back + r[0] * side, gy - f[1] * back + r[1] * side, height),
            (gx + f[0] * ahead + r[0] * look_side, gy + f[1] * ahead + r[1] * look_side, look_z), lens)


def _when(y):
    """When the party, on its way in, reaches corridor y."""
    return _time_at(_PACE_IN, y - _IN[2][0])


# Keys are (time, position, look-at target, lens mm on a 36 mm sensor). The path between keys is a
# monotone cubic (no overshoot, eased at every hold) lightly smoothed, so nothing starts or stops dead.
_P = PAGE_CENTRE
# square to the drive side while it turns real, far enough off to hold all of it with room above its head
FOLLOW_OFF, FOLLOW_AIM, FOLLOW_LENS = (0.06, -4.8, 0.115), (0.0, 0.0, 0.095), 52.0


def _beside_pair(t):
    c = fall(t)[0]
    # Once the face is real, arc around the rear wheel to throw the clock tower
    # off the bird's silhouette. Keep a fixed distance to the pair through the turn.
    k = _smooth(T['transform'] + 0.39, T['transform_end'] + 0.16, t)
    yaw = -0.315 * k
    x, y, z = FOLLOW_OFF
    off = (x * math.cos(yaw) - y * math.sin(yaw),
           x * math.sin(yaw) + y * math.cos(yaw), z - 0.34 * k)
    return (tuple(a + b for a, b in zip(c, off)), tuple(a + b for a, b in zip(c, FOLLOW_AIM)))


# The drop: the camera goes down with the card from the click, so all of the bird, face and crest, is in the
# picture while it turns to fear. It starts as the opening camera, tips to look down past the card, and is
# square to it again, as _beside_pair, when it turns real. Checked on every frame against the card's outline.
_DROP = _table((  # (t, metres off, lens, degrees tipped, metres aimed above the card's centre, metres aside)
    (T['fall_start'], PAGE_CAMERA_BACK, 45.0, 0.0, 0.0, 0.0),
    (2.55, 7.55, 44.0, -7.0, 0.30, 0.015),
    (2.7, 7.45, 44.0, -13.0, -0.04, 0.03),
    (2.95, 6.7, 44.2, -10.0, -0.12, 0.045),
    (T['transform'], math.hypot(FOLLOW_OFF[1], FOLLOW_OFF[2] - FOLLOW_AIM[2]), FOLLOW_LENS,
     -math.degrees(math.atan2(FOLLOW_OFF[2] - FOLLOW_AIM[2], -FOLLOW_OFF[1])), FOLLOW_AIM[2], FOLLOW_OFF[0]),
))


def _drop(t):
    """(position, target, lens) with the pair, from the opening until the camera lets it go."""
    if t >= T['transform']:
        return (*_beside_pair(t), FOLLOW_LENS)
    far, lens, tip, above, aside = _raw(_DROP, max(t, T['fall_start']))
    c = fall(t)[0]
    tip = math.radians(tip)
    target = (c[0], c[1], c[2] + above)
    return (c[0] + aside, target[1] - far * math.cos(tip), target[2] - far * math.sin(tip)), target, lens


_CAM_A = (
    (0.0, (0.0, -44.0, 28.0), _P, 45),
    (2.4, (0.0, -44.0, 28.0), _P, 45),  # dead still while the drawing plays and the tab shuts
    (T['transform'], *_beside_pair(T['transform']), FOLLOW_LENS),
    (3.65, *_beside_pair(3.65), FOLLOW_LENS),
    (T['transform_end'], *_beside_pair(T['transform_end']), FOLLOW_LENS),
    # Descend ahead of the bird. Frame the asylum's name at impact and the two
    # lanterns at the flash, then close on the bird as it lifts its head.
    (4.39, (-1.78, -24.15, 8.90), (0.02, -19.1, 9.20), 41),
    (4.72, (-1.98, -20.25, 5.76), (0.1, -15.3, 5.55), 31),
    (4.98, (-1.68, -17.67, 2.59), (0.0, -11.4, 2.69), 26.5),
    (T['crash'], (-1.34, -16.39, 1.52), (0.0, -8.5, 1.93), 26.4),
    (5.62, (-0.66, -14.97, 1.29), (0.10, -8.65, 1.81), 24.65),
    (5.84, (-0.34, -14.40, 1.23), (0.14, -8.85, 1.69), 22.85),
    (6.24, (0.31, -13.30, 1.21), (0.17, -9.1, 0.82), 25.1),
    (6.68, (0.72, -12.83, 1.22), (0.11, -8.97, 0.56), 29.2),
    (7.38, (0.41, -12.55, 1.27), (0.0, -8.34, 0.90), 30.0),
    (7.95, (0.05, -11.85, 1.36), (0.0, -8.0, 0.91), 31.0),
    _trail(_when(-7.4), 3.59, 0.12, 1.34, 0.88, 0.89, 29),
    _trail(_when(-5.6), 3.64, 0.25, 1.33, 1.0, 0.98, 28),
    _trail(_when(-3.4), 3.65, 0.26, 1.21, 1.1, 1.08, 26.5),
    _trail(_when(-0.8), 3.55, 0.21, 1.28, 1.2, 0.98, 26.5),
    _trail(_when(0.95), 3.39, 0.15, 1.42, 1.6, 0.84, 27),
    _trail(_when(2.4), 3.34, 0.35, 1.53, 2.0, 0.82, 27, -0.5),  # card 1, left
    _trail(_when(3.8), 3.34, 0.35, 1.53, 2.0, 0.82, 27, -0.45),
    _trail(_when(5.4), 3.34, -0.35, 1.53, 2.0, 0.82, 27, 0.5),  # card 2, right
    _trail(_when(6.7), 3.34, -0.3, 1.53, 2.0, 0.82, 27, 0.45),
    _trail(_when(8.3), 3.34, 0.3, 1.53, 1.9, 0.82, 27, -0.45),  # card 3, left
    (19.6, (0.1, 7.16, 1.56), (0.7, 11.8, 0.76), 27),
    (20.6, (0.08, 9.1, 1.97), (2.0, 12.3, 0.72), 28),
    (21.5, (0.15, 10.9, 1.99), (3.9, 12.6, 0.7), 28),
    (22.3, (0.95, 12.5, 2.0), (5.4, 12.9, 0.7), 28),  # in through the doorway, over their heads
    (T['spoons'], (4.2, 12.55, 1.78), (6.6, 13.2, 0.82), 31),      # the spoon sorter
    (24.7, (4.45, 12.55, 1.74), (6.62, 13.2, 0.82), 33),
    (T['arguer'], (3.95, 11.95, 1.76), (4.35, 14.6, 0.95), 30),    # arguing with the mirror
    (28.4, (3.95, 12.15, 1.73), (4.3, 14.7, 0.95), 31),
    (29.6, (5.0, 9.7, 1.8), (5.45, 11.9, 0.95), 30),
    (T['pedaller'], (6.65, 8.2, 1.66), (6.0, 10.3, 0.95), 32),     # the invisible bicycle
    (31.9, (6.8, 8.25, 1.63), (6.05, 10.35, 0.95), 33),
    (T['counter'], (7.3, 8.9, 1.62), (8.9, 11.4, 0.9), 35),        # counting spokes
    (34.9, (7.4, 9.3, 1.6), (8.95, 11.5, 0.9), 35),
    (35.7, (7.32, 11.7, 1.64), (8.75, 14.2, 0.9), 33),   # past the wheelchair
    (T['rocker'], (7.42, 13.5, 1.52), (8.65, 15.6, 0.88), 34),      # rocking
    (T['eye_push'], (7.5, 13.75, 1.46), (8.62, 15.58, 0.92), 35),  # it stops, and looks
    (38.4, _off(EYE_R, NORMAL_R, 0.9), EYE_R, 46),
    (39.05, _off(EYE_R, NORMAL_R, 0.36), EYE_R, 72),
    (T['eye_match'], _off(EYE_R, NORMAL_R, MATCH_DIST), EYE_R, MATCH_LENS),
)
_CAM_B = (
    (T['eye_match'], _off(EYE_B, NORMAL_B, MATCH_DIST), EYE_B, MATCH_LENS),
    (40.35, _off(EYE_B, NORMAL_B, 0.5), EYE_B, 55),
    (41.2, (-0.3, 23.25, 1.5), (-0.42, 22.0, 1.2), 30),
    (42.2, (0.0, 23.58, 1.52), (0.0, 21.4, 0.95), 23),   # the whole cell: the bound one, the door behind
    (45.4, (0.0, 23.58, 1.52), (0.02, 21.4, 0.95), 23),
    (47.0, (0.12, 23.55, 1.43), (0.16, 21.85, 0.94), 25),  # a lean in on ours as it is strapped
    (49.0, (0.13, 23.54, 1.42), (0.17, 21.85, 0.94), 25.5),
    (50.8, (0.0, 23.58, 1.5), (0.0, 21.5, 0.87), 23),    # the two of them, and the door
    (T['fall_2'], (0.0, 23.56, 1.5), (0.0, 21.5, 0.87), 23.5),
)
_CAM_C = (  # above and behind the falling card, the island beneath it
    (T['fall_2'], (0.0, -52.0, 36.0), (0.1, -37.2, 28.0), 34),
    (56.4, (0.0, -51.2, 35.0), (0.0, -33.8, 24.0), 34),
    (57.8, (0.0, -50.2, 33.8), (0.0, -29.0, 19.0), 34),
    (T['lightning_3'], (0.0, -49.4, 33.0), (0.0, -25.4, 15.0), 34),
    (T['loop'], (0.0, -49.2, 32.8), (0.0, -24.4, 14.0), 34),
)
CAMERA_KEYS = dict(A=_CAM_A, B=_CAM_B, C=_CAM_C)
SMOOTH_SIGMA = 0.2


def _build_track(keys):
    ts = [k[0] for k in keys]
    channels = [[k[1][a] for k in keys] for a in range(3)]
    channels += [[k[2][a] for k in keys] for a in range(3)]
    channels.append([float(k[3]) for k in keys])
    return ts, channels, [_slopes(ts, c) for c in channels]


_TRACKS = {name: _build_track(keys) for name, keys in CAMERA_KEYS.items()}


def _smoothed(track, t):
    t0, t1 = track[0][0], track[0][-1]
    t = min(t1, max(t0, t))
    total, acc = 0.0, [0.0] * 7
    first, last = _raw(track, t0), _raw(track, t1)
    steps = 12
    for k in range(-steps, steps + 1):
        offset = k / steps * 2.5 * SMOOTH_SIGMA
        w = math.exp(-0.5 * (offset / SMOOTH_SIGMA) ** 2)
        u = t + offset
        # odd reflection past the ends keeps the end frames exact (the eye match depends on it)
        if u < t0:
            v = [2 * a - b for a, b in zip(first, _raw(track, 2 * t0 - u))]
        elif u > t1:
            v = [2 * a - b for a, b in zip(last, _raw(track, 2 * t1 - u))]
        else:
            v = _raw(track, u)
        total += w
        acc = [a + w * b for a, b in zip(acc, v)]
    return [a / total for a in acc]


def camera(t, segment=None):
    """(position, target, lens) at film time t. `segment` forces one (the eye dissolve renders A and B)."""
    if segment is None:
        segment = segment_of(t)
    if segment == 'D':  # the page again, from where the film began
        return _CAM_A[0][1], _CAM_A[0][2], float(_CAM_A[0][3])
    v = _smoothed(_TRACKS[segment], t)
    if segment == 'A':  # with the pair from the opening until it has turned real, then let go
        k = 1 - _smooth(T['transform_end'] - 0.10, T['transform_end'] + 0.38, t)
        if k > 0:
            pos, tgt, lens = _drop(t)
            v = [a + (b - a) * k for a, b in zip(v, (*pos, *tgt, lens))]
    return (v[0], v[1], v[2]), (v[3], v[4], v[5]), v[6]


# What the eye should be on, for focus and the framing check: (start, end, subject). 'bound' is the two
# strapped pelicans together; 'fall2' the second card; 'eyeR'/'eyeB' the two eyes of the match.
SUBJECTS = (
    (0.0, T['transform'], 'flat'), (T['transform'], T['crash'] + 0.4, 'rider'),
    (T['crash'] + 0.4, T['haul'] + 0.2, 'ours'), (T['haul'] + 0.2, T['daydoor'], 'party'),
    (T['card_1'], T['card_1'] + 1.3, 'card1'), (T['card_2'] - 0.2, T['card_2'] + 1.2, 'card2'),
    (T['card_3'] - 0.2, T['card_3'] + 0.9, 'card3'),
    (T['spoons'], T['spoons'] + 1.5, 'spoons'), (T['arguer'], T['arguer'] + 1.5, 'arguer'),
    (T['pedaller'], T['pedaller'] + 1.3, 'pedaller'), (T['counter'], T['counter'] + 1.2, 'counter'),
    (T['rocker'], T['rock_stop'], 'rocker'), (T['rock_stop'] + 0.9, T['eye_match'], 'eyeR'),
    (T['eye_match'], T['eye_match'] + 1.2, 'eyeB'), (T['eye_match'] + 2.4, T['door_open'], 'strapped'),
    (T['door_open_end'] + 1.2, T['at_cell'], 'inmate'), (T['at_cell'], T['fall_2'], 'bound'),
    (T['fall_2'], T['loop'], 'fall2'),
)


def scene_at(t):
    for i, (sid, name, a, b) in enumerate(SCENES):
        if a <= t < b:
            return i + 1, name
    return len(SCENES), SCENES[-1][1]


def join_at(t):
    """The hand-over under way at t (the later one where two overlap)."""
    for i in range(len(JOINS) - 1, -1, -1):
        if JOINS[i]['start'] <= t < JOINS[i]['end']:
            return i + 1, JOINS[i]
    return None
