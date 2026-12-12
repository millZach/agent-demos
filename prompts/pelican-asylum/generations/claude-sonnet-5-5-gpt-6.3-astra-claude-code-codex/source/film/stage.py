"""What the film needs and shots.py does not say. Pure Python (no bpy): build.py, post.py, stills/film.py and
capture.mjs all read it.

All staging is shots.py's: event times (T), segments, camera and lens, who walks where, what the eye is on
(SUBJECTS). Nothing here names a time or places a camera. Light, aperture and which parts of the world are in
a frame follow from the events, the segment and where the camera is.

The opening: until the click the film is the drawing itself (2D, from capture.mjs). From the click the storm
behind it is rendered, and post.py lays the shrinking tab and then the drawing's rider over it. From the
start of the fall the rider is the 3D card of assets/transform.py, cross-faded from the 2D one. The loop at
the end (segment 'D') is the drawing again, 2D only.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import shots  # noqa: E402

T = shots.T
FPS = shots.FPS
FRAMES = shots.FRAMES

FIRST_3D = int(math.ceil(T['tab_close'] * FPS - 1e-6))
PAGE_GONE = int(math.ceil(T['page_gone'] * FPS - 1e-6))
CARD_FROM = int(math.ceil(T['fall_start'] * FPS - 1e-6))
END_3D = int(math.ceil(T['loop'] * FPS - 1e-6))             # from here the page again: nothing to render
FADE = 3                                                    # frames on which 2D and 3D rider are mixed
LOOP = 72                                                   # frames in the drawing's 3 s pedalling loop
HOLD = 24                                                   # the loop frame whose cranks the 3D bicycle starts from

DISSOLVE = getattr(shots, 'DISSOLVE', None)                 # two cameras rendered and mixed, or None

segment = shots.segment_of                                  # 'A' to the day room, 'B' cell, 'C' sky, 'D' page


def dissolving(t):
    return bool(DISSOLVE) and DISSOLVE[0] <= t < DISSOLVE[1]


def smooth(a, b, x):
    k = min(1.0, max(0.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


def window(t, a, b, ease=0.35):
    return smooth(a, a + ease, t) * (1 - smooth(b - ease, b, t))


def track(keys, t):
    """Smooth steps between (time, value) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t < b:
            return va + (vb - va) * smooth(a, b, t)
    return keys[-1][1]


# ---------------------------------------------------------------- the drawing

def card_phase(t):
    """The drawing's own clock, in film frames. It runs with the film until the fall, then faster (about
    twice) so that it comes round to the held frame exactly as the lightning strikes."""
    first = T['fall_start'] * FPS
    if t <= T['fall_start']:
        return t * FPS
    span = T['transform'] * FPS - first
    land = HOLD + LOOP * round((first + 2 * span - HOLD) / LOOP)
    while land <= first:
        land += LOOP
    return first + (land - first) * (t * FPS - first) / span


def card_frame(t):
    return int(round(card_phase(t))) % LOOP


def second_frame(t):
    """Which still of the loop the second falling card shows: pedalling twice as fast as the drawing did."""
    return int(round((t - T['fall_2']) * FPS * 2)) % LOOP


def fear(t):
    return smooth(T['tab_close'], T['fear_full'], t)


# Where the rider is drawn, in the world: the page hangs PAGE_CAMERA_BACK in front of a 45 mm lens, and
# assets/transform.py maps drawing pixel (sx, sy) to bike space as px(1008 + (sx - 970) / 0.9, ...).
_PIXEL = shots.PAGE_CAMERA_BACK * 36 / 45 / 1920             # metres per drawing pixel on the page
_BIKE = 0.270 / 222.0                                        # bike.S, metres per bike drawing pixel
DRAWN_SCALE = _PIXEL * 0.9 / _BIKE
_ORIGIN = (970 + (974 - 1008) * 0.9, 956)                    # the drawing pixel that is bike space (0, 0)
DRAWN_CENTRE = (shots.PAGE_CENTRE[0] + (_ORIGIN[0] - 960) * _PIXEL + shots.RIDER_CENTRE[0] * DRAWN_SCALE,
                shots.PAGE_CENTRE[1],
                shots.PAGE_CENTRE[2] + (540 - _ORIGIN[1]) * _PIXEL + shots.RIDER_CENTRE[2] * DRAWN_SCALE)


def _held(t):
    """(centre, scale) that keeps the card on the pixels the bird was drawn on, as the camera starts to
    move: the same place in front of the lens as at the first frame."""
    pos, target, lens = shots.camera(t, 'A')
    first, _, lens0 = shots.camera(0.0, 'A')
    dx, dy, dz = (DRAWN_CENTRE[i] - first[i] for i in range(3))     # right, ahead, up of that first camera
    f = [target[i] - pos[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in f))
    f = [v / n for v in f]
    n = math.hypot(f[0], f[1])
    right = (f[1] / n, -f[0] / n, 0.0)
    up = (right[1] * f[2] - right[2] * f[1], right[2] * f[0] - right[0] * f[2], right[0] * f[1] - right[1] * f[0])
    centre = tuple(pos[i] + right[i] * dx + f[i] * dy + up[i] * dz for i in range(3))
    return centre, DRAWN_SCALE * lens0 / lens


def card_place(t):
    """(root position, spin in degrees about +Y, scale, picture centre) of the transform root until the
    crash. It starts exactly where the bird was drawn and becomes shots.pair(t) as it falls."""
    centre, spin, _ = shots.fall(t)
    loose = smooth(T['fall_start'], T['fall_start'] + min(0.8, 0.5 * (T['transform'] - T['fall_start'])), t)
    k = shots.pair(t)['scale']
    if loose < 1:
        held, size = _held(t)
        centre, spin, k = lerp(held, centre, loose), spin * loose, lerp(size, k, loose)
    a = math.radians(spin)
    cx, cz = shots.RIDER_CENTRE[0] * k, shots.RIDER_CENTRE[2] * k
    pos = (centre[0] - (cx * math.cos(a) + cz * math.sin(a)), centre[1],
           centre[2] - (-cx * math.sin(a) + cz * math.cos(a)))
    return pos, spin, k, centre


def pedal(t):
    """Crank angle turned since the held frame: still while it turns real, then pedalling to the crash."""
    u = max(0.0, min(t, T['crash']) - T['transform_end'])
    return 6.0 * (u - 0.25 * (1 - math.exp(-u / 0.25)))


# ---------------------------------------------------------------- camera and light

# (event, metres): the lens shakes when something hits
JOLTS = getattr(shots, 'JOLTS', (('crash', 0.09), ('slam', 0.012)))


def camera(t, seg):
    pos, target, lens = shots.camera(t, seg)
    for name, size in JOLTS:
        at = T.get(name)
        if at is not None and at <= t < at + 0.5:
            pos = (pos[0], pos[1], pos[2] + size * math.exp(-(t - at) * 11) * math.sin((t - at) * 70))
    return pos, target, lens


# Rim, sky fill and reflected lantern light, adapted from the original bicycle still.
# Offsets are in world metres relative to the falling pair's centre.
FALL_LIGHTS = (
    ('high_cloud_edge', (-1.80, 1.52, 1.86), (0.84, 1.44), 67., (0.54, 0.73, 1.0)),
    ('open_sky', (-0.92, -2.60, 1.04), (1.92, 1.28), 20., (0.88, 0.93, 1.0)),
    ('lamp_return', (1.94, -1.31, -0.26), (0.62, 1.15), 22., (1.0, 0.63, 0.32)),
)


def fall_light_level(t):
    return smooth(T['transform'] + 0.03, T['transform'] + 0.44, t) * (1 - smooth(
        T['transform_end'] + 0.24, T['crash'] - 0.02, t))


def camera_velocity(t):
    # Use the dolly motion alone. The separate impact jolt is too short for a
    # stable shutter estimate, and must not turn the rain upside down on contact.
    dt = 0.5 / FPS
    a, b = (shots.camera(t + d, 'A')[0] for d in (-dt, dt))
    return tuple((v - u) / (2 * dt) for u, v in zip(a, b))


MACRO_EXPOSURE = 0.2                                        # what the bird owner's eye stills are developed at


def macro(pos, seg):
    """(eye, strength) for the two macro eyes of the match: 1 with the camera right up to the eye, 0 at arm's
    length. Both sides of the dissolve are lit and exposed alike."""
    eye = shots.EYE_R if seg == 'A' else shots.EYE_B if seg == 'B' else None
    if eye is None:
        return None, 0.0
    return eye, 1 - smooth(0.2, 0.7, math.dist(pos, eye))


def exposure(t, pos, seg=None):
    """In the air by the storm's events; once it has landed, by where the camera is."""
    air = track(((0.0, 0.30), (T['transform'] - 0.5, 0.30), (T['transform'], 0.20), (T['transform_end'], 0.35),
                 (T['crash'] - 0.6, 0.35), (T['crash'] + 0.4, 0.55)), t)
    if t < T['crash'] + 0.4:
        return air
    _, y, z = pos
    cell = shots.CELL['y0']
    v = lerp(0.55, 0.50, smooth(T['crash'] + 0.4, T['crash'] + 3.4, t))
    v = lerp(v, 0.38, smooth(-6.0, -1.5, y))                    # coming up to the lit door
    v = lerp(v, 0.45, smooth(-0.5, 2.0, y))                     # indoors
    v = lerp(v, 0.40, smooth(cell - 1.5, cell + 0.5, y))        # the padded cell
    v = lerp(v, MACRO_EXPOSURE, macro(pos, seg)[1])
    return lerp(v, 0.30, smooth(7.0, 12.0, z))                  # back up in the sky


def bloom(t):
    """Little on the flat drawing, so its white does not glow where the 2D one did not."""
    if segment(t) == 'C':
        return 0.12
    normal = lerp(0.12, 0.5, smooth(T['transform'], T['transform_end'], t))
    return normal + 0.135 * window(t, T['transform'] - 0.12, T['inside'], ease=0.35)


STRIKES = sorted({v for k, v in T.items() if k.startswith('lightning')}) or [T['transform']]


def flash(t):
    """(strike time, strength) for sky.set_flash."""
    at = max([s for s in STRIKES if s <= t], default=STRIKES[0])
    return at, 0.5 if at == STRIKES[0] else 0.65


def fstop(t, distance, pos):
    """None while the card is flat. Deeper focus for anything very close to the lens."""
    if t < T['transform']:
        return None
    cell = shots.CELL['y0']
    base = lerp(2.8, 2.5, smooth(-2.0, 2.0, pos[1]))
    base = lerp(base, 2.0, window(t, T['daydoor'], T['eye_push'], 1.0))
    base = lerp(base, 2.6, smooth(cell - 1.5, cell + 0.5, pos[1]))
    base = lerp(base, 4.0, smooth(7.0, 12.0, pos[2]))
    normal = lerp(4.5, base, smooth(0.6, 2.0, distance))
    # Hold the bicycle and bill together but soften the roof behind them. Recover
    # depth for the gate lettering, then let the foreground iron drift out of focus.
    normal = lerp(normal, 1.85, window(t, T['transform'], T['crash'] - 0.26, 0.40))
    normal = lerp(normal, 2.25, window(t, T['walk'], T['inside'] + 0.8, 0.85))
    portrait = window(t, T['eye_match'] + 0.57, T['door_open_end'] + 0.12, 0.58)
    return lerp(normal, 1.9, portrait * smooth(0.48, 0.82, distance))


def _subject(t):
    """The narrowest entry of shots.SUBJECTS that covers t."""
    here = [(b - a, a, name) for a, b, name in shots.SUBJECTS if a <= t < b]
    return min(here)[2] if here else None


def focus(t, steps=7):
    """((subject, weight), ...): a rack of 0.6 s between the subjects of shots.SUBJECTS. None is the point
    the camera is aimed at."""
    share = {}
    for k in range(-steps, steps + 1):
        name = _subject(min(max(t + k * 0.3 / steps, 0.0), (FRAMES - 1) / FPS))
        share[name] = share.get(name, 0) + 1
    return tuple((name, n / (2 * steps + 1)) for name, n in share.items())


def visible(t, seg, pos):
    """The parts of the world that are in play, for a camera at `pos`."""
    if seg == 'C':                                          # the sky again: the island from outside, one card
        return {'island', 'sky', 'xf'}
    if seg == 'D':
        return set()
    x, y, z = pos
    low = abs(x) < 12.3 and y < 26.3 and z < 7.0            # level with the building and no further than it
    indoors = low and y >= 0.8
    door_open = t >= T.get('front_door_open', 0.0)
    near = low and y >= -6.0 and door_open
    cell = shots.CELL['y0']
    v = set()
    if not indoors:
        v |= {'island', 'sky'}
    if indoors or door_open:
        v |= {'corridor', 'door'}
    if near and y < cell - 0.2:
        v |= {'dayroom', 'patients'}
    if near and y > 12.0 and abs(x) <= shots.CELL['x1']:    # not from the day room, behind its wall
        v.add('cell')
    if door_open:
        v.add('orderlies')
    if macro(pos, seg)[1]:
        v.add('macro')
    if seg == 'B':                                          # the one already bound, and ours
        v |= {'jacket', 'inmate'}
    if seg == 'A':
        if t >= T['crash']:
            v.add('ours')
        if T['transform'] <= t < T['crash']:
            v.add('rider')
        if t >= T['transform'] and not indoors:
            v.add('bike')
        if T['fall_start'] <= t < T['transform_end']:
            v.add('xf')
    return v


# ---------------------------------------------------------------- the 2D captures

def captures_of(f):
    """The files of capture.mjs that post.py needs to compose frame f."""
    kinds = ['world'] * (f < FIRST_3D or f >= END_3D)
    kinds += ['bare'] * (FIRST_3D <= f < PAGE_GONE) + ['rider'] * (FIRST_3D <= f < CARD_FROM + FADE)
    return ['%s_%04d.png' % (kind, f) for kind in kinds]


def capture_plan():
    """What capture.mjs takes from svg/final/pelican.svg. Times are the drawing's own."""
    world = [(f, shots.drawing_time(f / FPS)) for f in (*range(0, FIRST_3D), *range(END_3D, FRAMES))]
    bare = [(f, shots.SVG_T0 + f / FPS) for f in range(FIRST_3D, PAGE_GONE)]
    rider = [(f, shots.SVG_T0 + card_frame(f / FPS) / FPS, fear(f / FPS))
             for f in range(FIRST_3D, CARD_FROM + FADE)]
    return dict(world=world, bare=bare, rider=rider)
