"""What the film needs and shots.py does not say. Pure Python (no bpy): build.py, post.py and run.py read it.

Staging is shots.py's: event times (T), segments, camera and lens, who walks where, what the eye is on (SUBJECTS).
The two rides are ride.py's and the camera for them ridecam.py's. Light, aperture and which parts of the world are
in a frame follow from the events, the segment and where the camera is.

Two sets share the first seconds and the last: 'day' is the sunny cartoon world on the page, everything else is the
night. From the click until the page has gone both are rendered, from one camera, and post.py lays one over the other.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import ride  # noqa: E402
import shots  # noqa: E402
try:
    import ridecam  # noqa: E402
except ImportError:
    ridecam = None

T = shots.T
FPS = shots.FPS
FRAMES = shots.FRAMES

PAGE_GONE = int(math.ceil(T['page_gone'] * FPS - 1e-6))      # first frame with nothing left of the page
TAB = int(math.ceil(T['tab_close'] * FPS - 1e-6))            # first frame with the night behind it
LOOP = int(math.ceil(T['loop'] * FPS - 1e-6))                # the page again

DISSOLVE = getattr(shots, 'DISSOLVE', None)                 # two cameras rendered and mixed, or None

segment = shots.segment_of                                  # 'A' to the day room, 'B' cell, 'C' the last ride, 'D' the page again


def dissolving(t):
    return bool(DISSOLVE) and DISSOLVE[0] <= t + 1e-9 < DISSOLVE[1]


# From the cell to the last ride without a jump. The door slams, the lamp dies, the lens drifts toward the barred
# window, and the storm opens out of it: the cell's pictures go on past the cut, under the ride's.
LEAVE = (T['slam'], T['fall_2'] + 0.42)


def leaving(t):
    """The ride is coming up through the dark cell: both are rendered."""
    return T['fall_2'] - 1e-9 <= t < LEAVE[1] - 1e-9


def cell_time(t):
    """The cell's own clock: it runs down as the light goes, and stops just short of the cut, where the ride's begins."""
    start = 2 * T['fall_2'] - LEAVE[1]
    if t <= start:
        return t
    s, whole = min(t, LEAVE[1]) - start, LEAVE[1] - start
    return min(start + s - s * s / (2 * whole), T['fall_2'] - 1e-4)


def leave(t):
    """(how much of the cell lamp is left, how far the lens has gone toward the window 0..1, focus on the window 0..1)"""
    k = max(0.0, (t - LEAVE[0]) / (LEAVE[1] - LEAVE[0]))
    return 1 - smooth(LEAVE[0] + 0.04, T['fall_2'] + 0.24, t), min(1.0, k) ** 2, smooth(LEAVE[0], T['fall_2'] + 0.05, t)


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


# ---------------------------------------------------------------- camera and light

# (event, metres): the lens shakes when something hits
JOLTS = getattr(shots, 'JOLTS', (('crash', 0.09), ('slam', 0.012)))


def _stand_in(t):
    """Until ridecam.py is there: beside the pair, then down behind it."""
    p = ride.pair2(t)['pos'] if t >= ride.FALL_2 else ride.centre(t)
    k = smooth(3.6, 5.2, t) if t < ride.FALL_2 else 0.0
    side = (p[0] + 7.0, p[1] + 0.4, p[2] + 0.5)
    return (lerp(side, (-1.34, -16.39, 1.52), k), lerp(tuple(p), (0.0, -8.5, 1.93), k), lerp(38.0, 26.4, k))


def _ride_camera(t):
    return ridecam.camera(t) if ridecam else _stand_in(t)


def on_the_ride(t):
    return t < T['crash'] or t >= T['fall_2']


def camera(t, seg):
    """(position, target, lens). The rides have their own camera; shots.py's takes over at the crash, and is led in
    from wherever the other one arrived."""
    if on_the_ride(t):
        pos, target, lens = _ride_camera(t)
    else:
        pos, target, lens = shots.camera(t, seg)
        k = 1 - smooth(T['crash'], T['crash'] + 0.8, t)
        if seg == 'A' and k > 0:
            for_ride, for_shots = _ride_camera(T['crash'] - 1e-4), shots.camera(T['crash'], 'A')
            pos, target = (tuple(v + (x - y) * k for v, x, y in zip(now, there, here))
                           for now, there, here in zip((pos, target), for_ride, for_shots))
            lens += (for_ride[2] - for_shots[2]) * k
    for name, size in JOLTS:
        at = T.get(name)
        if at is not None and at <= t < at + 0.5:
            pos = (pos[0], pos[1], pos[2] + size * math.exp(-(t - at) * 11) * math.sin((t - at) * 70))
    return tuple(pos), tuple(target), lens


# Rim, sky fill and reflected lantern light on the falling pair, adapted from the original bicycle still. Offsets
# are world metres from its middle, for a camera on its +x side.
FALL_LIGHTS = (
    ('high_cloud_edge', (-1.52, -1.80, 1.86), (0.84, 1.44), 67., (0.54, 0.73, 1.0)),
    ('open_sky', (2.60, -0.92, 1.04), (1.92, 1.28), 20., (0.88, 0.93, 1.0)),
    ('lamp_return', (1.31, 1.94, -0.26), (0.62, 1.15), 22., (1.0, 0.63, 0.32)),
)


def fall_light_level(t):
    """A break in the cloud that travels with the pair, so that it stays readable against the night: on as the page
    goes, full as it turns real, gone before it lands."""
    if t >= T['fall_2']:
        return 0.42 * (1 - smooth(58.0, 58.8, t))
    if t < T['tab_close']:
        return 0.0
    up = 0.42 * smooth(T['tab_close'], T['page_gone'], t) + 0.58 * smooth(T['transform'] + 0.03, T['transform'] + 0.44, t)
    return up * (1 - smooth(T['transform_end'] + 0.24, T['crash'] - 0.02, t))


def camera_velocity(t, seg='A'):
    # Use the dolly motion alone. The separate impact jolt is too short for a
    # stable shutter estimate, and must not turn the rain upside down on contact.
    dt = 0.5 / FPS
    a, b = ((_ride_camera(u) if on_the_ride(u) else shots.camera(u, seg))[0] for u in (t - dt, t + dt))
    return tuple((v - u) / (2 * dt) for u, v in zip(a, b)) if on_the_ride(t - dt) == on_the_ride(t + dt) else (0., 0., 0.)


MACRO_EXPOSURE = 0.2                                        # what the bird owner's eye stills are developed at


def macro(pos, seg):
    """(eye, strength) for the two macro eyes of the match: 1 with the camera right up to the eye, 0 at arm's
    length. Both sides of the dissolve are lit and exposed alike."""
    eye = shots.EYE_R if seg == 'A' else shots.EYE_B if seg == 'B' else None
    if eye is None:
        return None, 0.0
    return eye, 1 - smooth(0.2, 0.7, math.dist(pos, eye))


def exposure(t, pos, seg=None):
    """On the road and in the air by the storm's events; once it has landed, by where the camera is."""
    if t >= T['fall_2']:                                         # opened up over the dark roofs, back for the bolt
        return track(((T['fall_2'], 0.80), (55.9, 0.85), (56.6, 1.05), (57.9, 1.10), (58.5, 1.50),
                      (T['lightning_3'] - 0.10, 1.50), (T['lightning_3'], 1.00)), t)
    air = track(((0.0, 0.40), (T['transform'] - 0.5, 0.40), (T['transform'], 0.20), (T['transform_end'], 0.35),
                 (T['crash'] - 0.6, 0.45), (T['crash'] + 0.4, 0.95)), t)
    if t < T['crash'] + 0.4:
        return air
    y = pos[1]
    cell = shots.CELL['y0']
    v = lerp(0.95, 0.90, smooth(T['crash'] + 0.4, T['crash'] + 3.4, t))
    v = lerp(v, 0.65, smooth(-6.0, -1.5, y))                    # coming up to the lit door
    v = lerp(v, 0.58, smooth(-0.5, 2.0, y))                     # indoors
    v = lerp(v, 0.40, smooth(cell - 1.5, cell + 0.5, y))        # the padded cell
    return lerp(v, MACRO_EXPOSURE, macro(pos, seg)[1])


def bloom(t, day=False):
    if day:
        return 0.30
    return 0.5 + 0.135 * window(t, T['transform'] - 0.12, T['inside'], ease=0.35)


STRIKES = sorted({v for k, v in T.items() if k.startswith('lightning')}) or [T['transform']]


def flash(t):
    """(strike time, strength) for sky.set_flash."""
    at = max([s for s in STRIKES if s <= t], default=STRIKES[0])
    return at, 0.5 if at == STRIKES[0] else 1.0 if at == T['lightning_3'] else 0.65     # the last one lights the whole island


def fstop(t, distance, pos):
    """Deeper focus for anything very close to the lens."""
    if on_the_ride(t):
        if ridecam and hasattr(ridecam, 'fstop'):
            return ridecam.fstop(t)
        return 2.8 if t < T['fall_2'] else 5.6
    cell = shots.CELL['y0']
    base = lerp(2.8, 2.5, smooth(-2.0, 2.0, pos[1]))
    base = lerp(base, 2.0, window(t, T['daydoor'], T['eye_push'], 1.0))
    base = lerp(base, 2.6, smooth(cell - 1.5, cell + 0.5, pos[1]))
    normal = lerp(4.5, base, smooth(0.6, 2.0, distance))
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


def passes(f):
    """The pictures frame f is made of: ((what, file ending), ...). what is 'day' or a segment."""
    t = f / FPS
    if f < TAB or f >= LOOP:
        return (('day', ''),)
    if f < PAGE_GONE:
        return (('A', ''), ('day', '.d'))
    if dissolving(t):
        return (('A', ''), ('B', '.b'))
    if leaving(t):
        return (('C', ''), ('B', '.b'))
    return ((segment(t), ''),)


# when the doorway back to the corridor, and the three who stand in it, can be in the picture from the day room
SHARDS_GONE = ride.TURN1 + 0.75                            # transform.GONE
DOORWAY = ((0.0, 24.2), (29.466, 32.666))                     # 1768-1959: before and after, its light reaches nothing in the picture


def visible(t, what, pos):
    """The parts of the world that are in play, for a camera at `pos`. Nothing the lens cannot see is carried along:
    every part costs memory and time."""
    if what == 'day':
        return {'world', 'toon'}
    if what == 'C':
        return {'outside', 'road', 'toon2'}
    if what == 'B':                                         # the cell, its door, and the corridor through it
        return {'cell', 'corridor', 'door', 'orderlies', 'jacket', 'inmate'} | ({'macro'} if macro(pos, what)[1] else set())
    x, y, z = pos
    indoors = t > 10 and y >= 0.8
    v = set()
    if not indoors:
        v.add('outside')
        if t < T['walk']:
            v.add('road')
        if t < SHARDS_GONE:                                 # the pieces are cut from it and fly on after the turn
            v.add('toon')
        if T['transform'] <= t < T['crash']:
            v.add('rider')
        if t >= T['transform']:
            v.add('bike')
        if T['transform'] <= t < SHARDS_GONE:
            v.add('xf')
        if t >= T['front_door_open']:
            v |= {'corridor', 'door', 'orderlies'}
        if t >= T['crash']:
            v.add('ours')
        return v
    v.add('dayroom')                                        # its light falls across the corridor
    if any(a <= t < b for a, b in DOORWAY):
        v |= {'corridor', 'door', 'orderlies', 'ours'}
    if t >= 17.9:                                           # the first of them can be seen through the bars from 18.0
        v.add('patients')
    if macro(pos, what)[1]:
        v.add('macro')
    return v


def needs(t, what):
    return visible(t, what, camera(t, what)[0])


def pictures(first=0, to=FRAMES, step=1):
    """Every picture of those frames: (frame, what, file name without its ending)."""
    return [(f, what, '%05d%s' % (f, end)) for f in range(first, to, step) for what, end in passes(f)]
