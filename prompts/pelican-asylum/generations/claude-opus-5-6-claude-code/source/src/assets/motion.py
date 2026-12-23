"""Where a bird is and how it holds itself at film time t, for any t on its own.

shots.py says who walks where and where each foot comes down (shots.walker, shots.feet); this turns
that into pelican poses, so a planted foot never moves and the footstep sounds land on it.

    states = motion.party(t)                 # {'ours': .., 'orderly_a': .., 'orderly_b': ..}
    motion.apply(hero, states['ours'])
    orderly_a.apply(states['orderly_a'])     # also reaches for the wing it is holding

A state is dict(x, y, z, heading (degrees), scale, pose). Poses are in bird space: divide world metres
by the scale. `inmate`, `strapped`, the day-room performances and `rider` are further down.
"""

import math
from functools import lru_cache

import numpy as np

from .pelican import EYE_L, STAND, V, body_matrix, head_matrix, rot_y, rot_z
from .poses import LOITER, RESTRAINED

TAU = math.tau
# shots.py's layout (stride, eye heights, the door slot) is cut for a bird this much bigger than the model
BIRD = 1.2
ORDERLY = dict(orderly_a=1.34, orderly_b=1.27)
SEAT_REF = 0.335            # stool top, in bird units, that RESTRAINED sits on (shots.SEATS / BIRD in the film)


def _shots():
    import shots
    return shots


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, x):
    u = clamp((x - a) / (b - a)) if b != a else float(x >= a)
    return u * u * (3 - 2 * u)


def bump(t, centre, half):
    """1 at `centre`, 0 beyond `half` either side."""
    return smooth(centre - half, centre, t) * (1 - smooth(centre, centre + half, t))


def during(t, a, b, ease=0.45):
    return smooth(a, a + ease, t) * (1 - smooth(b - ease, b, t))


def mix(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(mix(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


def blend(a, b, k):
    """Two poses; k = 0 gives a, 1 gives b. Missing keys come from STAND."""
    a, b = dict(STAND, **a), dict(STAND, **b)
    return {key: mix(a[key], b[key], k) for key in STAND}


def wobble(t, seed, rate=1.0):
    """Smooth deterministic noise in about -1..1."""
    return (math.sin(TAU * rate * 0.37 * t + seed * 1.7) + 0.6 * math.sin(TAU * rate * 0.83 * t + seed * 4.1)
            + 0.35 * math.sin(TAU * rate * 1.61 * t + seed * 2.9)) / 1.95


# ---------------------------------------------------------------- places

def apply(bird, state):
    """Put a bird where `state` says and in that pose."""
    bird.root.scale = (state.get('scale', BIRD),) * 3
    bird.place(state['x'], state['y'], state['heading'], state.get('z', 0.0))
    bird.pose(**state['pose'])


def to_world(state, p):
    """A bird-space point of a bird standing as `state` says."""
    h, k = math.radians(state['heading']), state.get('scale', BIRD)
    return V(state['x'] + k * (math.cos(h) * p[0] - math.sin(h) * p[1]),
             state['y'] + k * (math.sin(h) * p[0] + math.cos(h) * p[1]), state.get('z', 0.0) + k * p[2])


def to_local(state, p):
    h, k = math.radians(state['heading']), state.get('scale', BIRD)
    dx, dy = p[0] - state['x'], p[1] - state['y']
    return V(math.cos(h) * dx + math.sin(h) * dy, -math.sin(h) * dx + math.cos(h) * dy,
             p[2] - state.get('z', 0.0)) / k


def flank_point(pose, side, x=0.02, out=0.238, up=0.012):
    """A point on a bird's wing near the shoulder (side 1 = left), in bird space."""
    p = dict(STAND, **pose)
    return V(*p['body']) + rot_y(-p['pitch']) @ V(x, out * side, up)


def eye_position(pose, side=1):
    """(centre, outward axis) of an eye in bird space for a pose, for framing a camera on it."""
    p = dict(STAND, **pose)
    h = head_matrix(p)
    axis = h @ V(0.34, 1.0 * side, 0.07)
    return V(*p['head']) + h @ (EYE_L * V(1, side, 1)), axis / np.linalg.norm(axis)


# ---------------------------------------------------------------- aiming the head

def look(pose, state, target, weight=1.0, eye=0):
    """Turn the head toward a world point. eye = 1 or -1 presents that eye (a bird looks side-on);
    0 points the bill at it."""
    p = dict(STAND, **pose)
    if weight <= 0:
        return p
    head = V(*p['head'])
    d = to_local(state, target) - head
    yaw = math.atan2(d[1], d[0]) - (math.atan2(eye, 0.34) if eye else 0.0)
    yaw = (yaw + math.pi) % TAU - math.pi
    if abs(yaw) > 1.9:                      # further round than a neck goes: it gives up, by way of straight ahead when
        yaw = math.copysign(1.9 * (math.pi - abs(yaw)) / (math.pi - 1.9), yaw)      # the thing is right behind it
    pitch = clamp(math.atan2(-d[2], max(math.hypot(d[0], d[1]), 0.1)) + 0.28, -0.20, 1.05)
    out = dict(p)
    out['head_yaw'] = mix(p['head_yaw'], yaw, weight)
    out['head_pitch'] = mix(p['head_pitch'], pitch, weight)
    out['head'] = (head[0] - 0.025 * (1 - math.cos(yaw)) * weight, head[1] + 0.065 * math.sin(yaw) * weight,
                   head[2])
    return out


def look_about(pose, t, seed=0, amount=1.0):
    """Wary glances: quick turns with holds between, eyes ahead of the head."""
    p = dict(STAND, **pose)

    def held(u):
        k = math.floor(u)
        a, b = (math.sin(i * 12.9898 + seed * 7.233) * 43758.5453 for i in (k, k + 1))
        a, b = (a - math.floor(a)) * 2 - 1, (b - math.floor(b)) * 2 - 1
        return mix(a, b, smooth(0.68, 1.0, u - k)), (b - a) * bump(u - k, 0.70, 0.16)

    yaw, dart = held(t / 1.15 + seed * 0.31)
    nod, _ = held(t / 1.7 + seed * 0.77 + 9)
    out = dict(p)
    out['head_yaw'] = p['head_yaw'] + 0.95 * yaw * amount
    out['head_pitch'] = p['head_pitch'] - 0.24 * nod * amount
    h = p['head']
    out['head'] = (h[0] - 0.012 * abs(yaw) * amount, h[1] + 0.055 * yaw * amount, h[2] + 0.018 * nod * amount)
    out['gaze'] = (clamp(dart * 0.35, -0.3, 0.3) * amount, 0.0)
    out['blink'] = bump((t + seed * 1.9) % 3.7, 0.2, 0.11)
    return out


def eye_pin(pose, state, eye_world, facing, side=1, tiptoe=True):
    """Pose with the head side-on so that eye `side` sits exactly at `eye_world`, looking along `facing`
    (degrees). The neck takes up the difference."""
    p = dict(STAND, **pose)
    yaw = math.radians(facing - state['heading']) - math.atan2(side, 0.34)
    p['head_yaw'] = (yaw + math.pi) % TAU - math.pi
    p['head_pitch'], p['head_roll'] = 0.08, 0.0
    head = to_local(state, eye_world) - head_matrix(p) @ (EYE_L * V(1, side, 1))
    d = head - V(*p['head'])
    p['head'] = tuple(head)
    p['neck1'] = tuple(V(*p['neck1']) + d * V(0.25, 0.25, 0.45))
    p['neck2'] = tuple(V(*p['neck2']) + d * V(0.55, 0.55, 0.80))
    rise = clamp(head[2] - 1.04, 0.0, 0.08) if tiptoe else 0.0          # up on its toes for a high slot
    p['body'] = (p['body'][0], p['body'][1], p['body'][2] + rise * 0.8)
    p['pitch'] = p['pitch'] + rise * 2.5
    return p


def head_for_tip(tip, yaw=0.0, pitch=0.5):
    """Head position (bird space) that puts the closed bill's tip at `tip`."""
    h = head_matrix(dict(head_yaw=yaw, head_pitch=pitch, head_roll=0.0))
    return tuple(V(*tip) - h @ V(0.474, 0.0, -0.036))


# ---------------------------------------------------------------- walking

@lru_cache(None)
def _headings(name, cell):
    """The way a walker faces, 60 to the second, with the corners its route turns on the spot taken in a third of a second
    or so. The cell is another place and starts afresh."""
    S = _shots()
    a, b = (S.T['eye_match'], S.T['slam'] + 1.0) if cell else (2.5, S.T['eye_match'])
    h = np.unwrap([math.radians(S.walker(name, float(t))['heading']) for t in np.arange(a, b, 1 / 60)])
    k = np.exp(-0.5 * (np.arange(-45, 46) / 60 / 0.20) ** 2)
    return a, np.convolve(np.pad(h, 45, mode='edge'), k / k.sum(), 'valid')


def heading(name, t):
    a, h = _headings(name, t >= _shots().T['eye_match'])
    u = clamp((t - a) * 60, 0.0, len(h) - 1.0)
    i = min(int(u), len(h) - 2)
    return math.degrees(h[i] + (h[i + 1] - h[i]) * (u - i))


def walk(name, t, carriage=None, scale=None):
    """A walker of shots.ROUTES: its feet exactly where shots.feet puts them."""
    S = _shots()
    scale = scale or ORDERLY.get(name, BIRD)
    base = dict(STAND, **(carriage or LOITER))
    w, now, soon = dict(S.walker(name, t), heading=heading(name, t)), S.feet(name, t), S.feet(name, t + 0.03)
    h = math.radians(w['heading'])
    c, s = math.cos(h), math.sin(h)
    feet, pitch, yaw, tarsus, up = [], [], [], [], []
    for i, ((x, y, z, fh, lift), after) in enumerate(zip(now, soon)):
        dx, dy = x - w['x'], y - w['y']
        lx = (c * dx + s * dy) / scale
        feet.append((lx, (-s * dx + c * dy) / scale, (z - w['z']) / scale + 0.022))
        turn = math.radians((fh - w['heading'] + 180) % 360 - 180)
        yaw.append(clamp(turn, -0.9, 0.9) + (-0.15 if i == 0 else 0.15))
        # the long foot bone swings: heel up behind to push off, laid back to reach ahead
        a = clamp(0.38 + 3.4 * (lx + 0.03), -0.80, 0.85)
        tarsus.append((-0.122 * math.sin(a), 0.0, 0.122 * math.cos(a)))
        pitch.append(0.75 * lift if after[4] > lift else 0.12 * lift)
        up.append(lift)
    side, arc = up[0] - up[1], max(up)
    run = clamp((w['pace'] - 0.5) / 1.4)
    dz = 0.014 * arc - 0.022 * run
    nod = 0.022 * math.sin(TAU * (w['steps'] % 1.0) - 1.2) * clamp(w['pace'] / 0.4)
    p = dict(base)
    bx, by, bz = base['body']
    p['body'] = (bx, by - 0.022 * side, bz + dz)
    p['body_roll'] = base['body_roll'] + 0.095 * side
    p['pitch'] = base['pitch'] - 0.09 * run
    for key, k in (('head', 1.0), ('neck1', 0.6), ('neck2', 0.8)):
        x, y, z = base[key]
        p[key] = (x + nod * k + 0.035 * run * k, y - 0.012 * side * k, z + dz * 0.6 - 0.03 * run * k)
    p.update(feet=tuple(feet), foot_pitch=tuple(pitch), foot_yaw=tuple(yaw), tarsus=tuple(tarsus))
    return dict(t=t, x=w['x'], y=w['y'], z=w['z'], heading=w['heading'], scale=scale, pose=p, pace=w['pace'], steps=w['steps'])


def _tour(t, state):
    """Our pelican on the way in: worn out, head down, never still. It cannot keep from looking: at the cards, at the lit
    slots in the cell doors, back over its shoulder; and it shies from every one."""
    S = _shots()
    T = S.T
    tired = during(t, T['haul_end'] - 0.3, T['eye_match'], 0.8)
    p = dict(state['pose'])
    # the head hangs forward and low, and comes up when something frightens it
    for key, dx, dz in (('head', 0.055, -0.120), ('neck1', 0.014, -0.034), ('neck2', 0.050, -0.080)):
        x, y, z = p[key]
        p[key] = (x + dx * tired, y, z + dz * tired)
    p['pitch'] -= 0.06 * tired
    limp = math.sin(math.pi * state.get('steps', 0.0))          # it favours its left leg
    p['body_roll'] += 0.035 * limp * tired
    p = look_about(p, t, seed=2, amount=0.60 * during(t, T['walk'] - 0.3, T['eye_match'], 1.0))
    marks = []                                                  # (from, to, what, which eye it turns to it, how far)
    for cid, side, y, _ in S.CARDS:
        at = T['card_%s' % cid[-1]]
        marks.append((at - 0.8, at + 0.5, (side * S.CARD_X, y, S.CARD_Z), 0, 0.55))
    # as its head comes level with a cell door whose slot has eyes in it (door.ALWAYS; -1 is its left)
    slots = ((13.35, -1, 2.1), (15.50, 1, 5.3), (17.40, -1, 8.1))
    for at, side, y in slots:
        marks.append((at - 0.25, at + 0.80, (side * S.CORRIDOR['half_width'], y, 1.55), 0, 0.80))
    marks.append((18.95, 19.95, (-S.CORRIDOR['half_width'], 14.4, 1.55), 0, 0.7))               # one more, further along
    # from inside the day-room door, whoever the camera is with
    marks += [(T['spoons'] - 0.6, T['arguer'] - 0.7, (6.6, 12.95, 0.80), 0, 0.9),
              (T['arguer'] - 0.9, T['pedaller'] - 1.4, (4.5, 14.5, 1.05), 0, 0.9),
              (T['pedaller'] - 1.6, T['counter'] - 1.2, (6.0, 10.2, 1.25), 0, 0.9),
              (T['counter'] - 1.4, T['rocker'] - 1.2, (8.75, 11.2, 1.10), 0, 0.9),
              (T['rocker'] - 1.4, T['eye_match'] + 1.0, (8.7, 15.7, 0.80), 0, 0.9)]
    for a, b, target, eye, much in marks:
        k = during(t, a, b, 0.30) * much
        if k:
            p = look(p, state, target, k, eye)
    fright = max([bump(t, T['spoon_slip'] + 0.25, 0.5), bump(t, T['argue_flap'] + 0.1, 0.5), 0.9 * bump(t, T['inside'] + 0.1, 0.6)]
                 + [smooth(at, at + 0.10, t) * (1 - smooth(at + 0.25, at + 1.0, t)) for at, _, _ in slots])
    away = sum(side * smooth(at, at + 0.10, t) * (1 - smooth(at + 0.25, at + 1.0, t)) for at, side, _ in slots)
    p['fear'] = max(0.45 * during(t, T['walk'], T['eye_match'], 1.0), 0.95 * fright)
    if fright:                                                  # the head snatched back and up, the body shying off
        x, y, z = p['head']
        p['head'] = (x - 0.085 * fright, y + 0.030 * away, z + 0.050 * fright)
        x, y, z = p['neck2']
        p['neck2'] = (x - 0.045 * fright, y + 0.015 * away, z + 0.025 * fright)
        p['body_roll'] += 0.07 * away
        p['beak_open'] = 0.10 * fright
    # panting: the bill a little open, the pouch working
    pant = math.sin(TAU * 1.35 * t)
    p['beak_open'] = max(p['beak_open'], tired * (0.035 + 0.022 * pant))
    p['pouch'] = 1.0 + 0.10 * pant * tired
    # shivering, in fits
    q = tired * (0.35 + 0.65 * max(0.0, wobble(t, 77, 0.5)))
    x, y, z = p['head']
    p['head'] = (x, y + 0.0022 * q * math.sin(TAU * 9.3 * t), z + 0.0014 * q * math.sin(TAU * 11.1 * t + 1.0))
    p['body_roll'] += 0.006 * q * math.sin(TAU * 9.3 * t + 0.6)
    return p


def ours(t):
    """Our pelican: lying where it fell, hauled up, marched round and stood inside the day-room door. From
    the eye match on it is inmate(t)."""
    T = _shots().T
    if t >= T['eye_match']:
        return inmate(t)
    st = walk('ours', t)
    p = st['pose']
    if t < T['haul_end']:
        p = blend(crash(t, T['crash']), p, smooth(T['haul'], T['haul_end'], t))
    else:
        p = _tour(t, st)
    # it never dries: soaked on the road, still dripping when they sit it down
    p['wet'] = 0.85 * smooth(T['crash'], T['crash'] + 0.3, t)
    st['pose'] = p
    if t < T['crash'] + 0.45:                           # flung from the wreck to where it lies
        S = _shots()
        k = smooth(T['crash'], T['crash'] + 0.45, t)
        st['x'], st['y'] = mix(S.WRECK[0], st['x'], k), mix(S.WRECK[1], st['y'], k)
        st['z'] += 0.4 * math.sin(math.pi * k)
        st['heading'] = 0.0 + ((st['heading'] + 180.0) % 360.0 - 180.0) * k
    return st


def _outdoors(st, t, pat, first):
    """What an orderly does besides walking, up to the cell: stoops to haul ours up, then watches it once stopped."""
    T = _shots().T
    p = dict(STAND, **st['pose'])
    k = during(t, T['haul'] - 0.5, T['haul_end'] + 0.3, 0.5)
    if k:
        p['pitch'] += 0.28 * k
        p['head_pitch'] += 0.25 * k
        for key, dx, dz in (('head', 0.08, -0.16), ('neck1', 0.03, -0.07), ('neck2', 0.06, -0.12)):
            x, y, z = p[key]
            p[key] = (x + dx * k, y, z + dz * k)
    k = smooth(T['arrive'] + 0.4, T['arrive'] + 1.6, t)
    if k:
        p = look(p, st, to_world(pat, pat['pose']['head']), k)
    st['pose'] = p


SHOULDER = (0.105, 0.150, 0.500)            # of an orderly, bird space, left side
HOLDS = (('orderly_a', 1), ('orderly_b', -1))       # who has ours by which wing (1 = ours' left)


def hold_point(pat, side):
    """On top of ours' wing near the shoulder, where an orderly has it."""
    return to_world(pat, flank_point(pat['pose'], side, x=0.03, out=0.14, up=0.130))


@lru_cache(None)
def _hold_spans():
    """When each orderly has hold of ours on the way in: from the haul until it steps ahead through a doorway, and again
    on the far side of it. ((from, to), ...) by name, found once from the distances."""
    T = _shots().T
    out = {}
    for name, side in HOLDS:
        spans, t = [], T['haul'] - 0.1
        while t < T['arrive'] + 0.9:
            near = np.linalg.norm(hold_point(ours(t), side) - to_world(walk(name, t), V(*SHOULDER) * V(1, -side, 1)))
            if near < (1.05 if t < T['walk'] else 0.80):
                if spans and t - spans[-1][1] < 0.30:
                    spans[-1][1] = t
                else:
                    spans.append([t, t])
            t += 0.05
        out[name] = tuple((a, b) for a, b in spans if b - a > 0.8)
    return out


def hold(name, t):
    """0..1: how far this orderly's wing is out and on ours. It takes hold in a third of a second and lets go in one."""
    return max([smooth(a - 0.10, a + 0.28, t) * (1 - smooth(b - 0.30, b + 0.08, t)) for a, b in _hold_spans()[name]], default=0.0)


def saddle_point(t):
    """The bicycle's saddle in the world, bent as it is after the crash (shots.bike)."""
    from .bike import _about, px
    from .pelican import rot_x, rot_z
    b = _shots().bike(t)
    m = np.array(_about(px(797, 445), px(788, 416) - px(805, 472), 0.30 * b['bent']))
    p = (m @ np.append(px(780, 396), 1.0))[:3]
    r = rot_z(math.radians(b['heading'])) @ rot_y(math.radians(b['spin'])) @ rot_x(math.radians(b['roll']))
    return np.array(b['pos']) + b['scale'] * (r @ p)


def party(t):
    """Our pelican and its two orderlies, with the holds and the buckling worked out. In the cell (from the
    eye match) it also has 'inmate' (the same as 'ours') and 'strapped', and the orderlies' states carry
    their own looks, stoop, reaches and the door. An orderly's state has 'grips': [(side, bird-space point,
    'hold' or 'work', how far out 0..1), ...]."""
    from .orderly import SPECS

    T = _shots().T
    cell = t >= T['eye_match']
    pat = ours(t)
    out = dict(ours=pat)
    if cell:
        out['inmate'] = dict(pat, pose=dict(pat['pose']))
        out['strapped'] = strapped(t)
    held = {1: 0.0, -1: 0.0}
    for name, side in HOLDS:
        kind = name[-1]
        st = walk(name, t, carriage=dict(STAND, **SPECS[kind]['carriage']))
        st['pose'] = _guard(st['pose'], t, 5 + side)
        st['grips'] = []
        if cell:
            _cell_work(st, t, pat, name == 'orderly_a')
        else:
            _outdoors(st, t, pat, name == 'orderly_a')
            k = hold(name, t)
            if k > 0:
                held[side] = k
                st['grips'].append((-side, tuple(to_local(st, hold_point(pat, side))), 'hold', k))
            if name == 'orderly_a':                         # the other wing wheels the bicycle off
                k = smooth(T['bike_take'] - 0.25, T['bike_take'] + 0.35, t) * (1 - smooth(T['bike_drop'] - 0.05, T['bike_drop'] + 0.35, t))
                if k > 0:
                    st['grips'].append((1, tuple(to_local(st, saddle_point(min(t, T['bike_drop'])))), 'hold', k))
        out[name] = st
    if not cell:
        pat['pose']['wing_lift'] = tuple(max(pat['pose']['wing_lift'][i], 0.62 * held[s]) for i, s in enumerate((1, -1)))
    return out


def _guard(pose, t, seed):
    """How an orderly carries its head: heavy and still, swinging round slowly now and then, never a bird's quick glance."""
    p = dict(STAND, **pose)
    yaw = 0.16 * wobble(t, seed, 0.30)
    p['head_yaw'] += yaw
    p['head_pitch'] += 0.045 * wobble(t, seed + 3, 0.42)
    x, y, z = p['head']
    p['head'] = (x, y + 0.055 * yaw, z)
    p['blink'] = bump((t + 1.3 * seed) % 5.9, 0.25, 0.15)
    return p


# ---------------------------------------------------------------- what the orderlies do in the cell

def _reach(st, point, length, k, side=0):
    """Send the nearer wing (or the one on `side`) of an orderly's state toward a world point, bent and working (not holding). A
    wing is never longer than `length` from the shoulder: a longer one reads as a spear across the frame, and
    what it would have to cross is behind the patient anyway."""
    if k <= 0:
        return
    side = side or (1 if to_local(st, point)[1] > 0 else -1)
    shoulder = to_world(st, V(*SHOULDER) * V(1, side, 1))
    d = np.asarray(point) - shoulder
    point = shoulder + d * min(1.0, length / max(np.linalg.norm(d), 1e-6))
    st['grips'].append((side, tuple(to_local(st, point)), 'work', k))


def door_point(t, u, z=1.05):
    """A point on the corridor face of the cell door, u metres from its hinge, as it stands at t (the hinge
    of assets/door.build_cell_door)."""
    S = _shots()
    half, a, v = S.CELL['door_half'], math.radians(-S.cell_door_swing(t, 'B')), -0.06
    return np.array((-half + u * math.cos(a) - v * math.sin(a),
                     S.CELL['y0'] - 0.28 + u * math.sin(a) + v * math.cos(a), z))


def _cell_work(st, t, pat, first):
    """One orderly in the cell: watches ours, stoops to it and buckles, and the first one works the door."""
    S = _shots()
    T = S.T
    p = st['pose']
    watch = during(t, T['door_open'], T['depart'] + 0.4, 0.5)
    if watch:
        p = look(p, st, to_world(pat, pat['pose']['head']), watch)
    busy = during(t, T['jacket'] - 0.4, T['bill_strap_end'] + 0.3, 0.45)
    if busy:
        tug = busy * max(0.0, math.sin(TAU * 0.85 * t + (0.0 if first else 2.0))) ** 2      # leans back on a strap
        p['pitch'] += 0.16 * busy - 0.06 * tug
        p['head_pitch'] += 0.12 * busy
        for key, k in (('head', 1.0), ('neck1', 0.4), ('neck2', 0.75)):
            x, y, z = p[key]
            p[key] = (x + (0.05 * busy - 0.03 * tug) * k, y, z - 0.07 * k * busy + 0.012 * k * tug)
    st['pose'] = p
    k = smooth(0.25, 0.95, busy)
    if k:
        work = math.sin(TAU * 1.7 * t + (0.0 if first else 2.0))
        flank = 1 if to_local(pat, (st['x'], st['y'], 0.0))[1] > 0 else -1
        # the straps round its body, then up at the back of its neck, each from its own side
        up = 0.06 + 0.16 * smooth(T['bill_strap'] - 0.2, T['bill_strap'] + 0.2, t)
        point = to_world(pat, flank_point(pat['pose'], flank, x=0.03 * work, out=0.16, up=up + 0.03 * work))
        _reach(st, point, 0.72, k)
    if not first:
        return
    k = smooth(T['door_open'] - 0.35, T['door_open'], t) * (1 - smooth(T['door_open_end'] - 0.15, T['door_open_end'] + 0.25, t))
    _reach(st, door_point(t, 1.16), 0.80, k, 1)
    # a shove: the wing meets the leaf, then follows it as it flies
    k = smooth(T['slam'] - 1.0, T['slam'] - 0.55, t) * (1 - smooth(T['slam'] + 0.25, T['slam'] + 0.6, t))
    _reach(st, door_point(min(t, T['slam'] - 0.16), 0.92), 0.85, k)


# ---------------------------------------------------------------- the cells

def _ramp(a, b, t):
    return clamp((t - a) / (b - a))


def _turn_head(p, yaw, weight):
    """Head turned to `yaw` (radians from straight ahead), as look() carries it there."""
    out = dict(p)
    out['head_yaw'] = mix(p['head_yaw'], yaw, weight)
    x, y, z = p['head']
    out['head'] = (x - 0.025 * (1 - math.cos(yaw)) * weight, y + 0.065 * math.sin(yaw) * weight, z)
    return out


def _flinch(p, k):
    """At the slam: head snatched back and down, crest up."""
    x, y, z = p['head']
    p['head'] = (x - 0.075 * k, y, z - 0.050 * k)
    p['head_pitch'] += 0.28 * k
    p['body'] = (p['body'][0] - 0.012 * k, p['body'][1], p['body'][2] - 0.010 * k)
    p['fear'] = mix(p['fear'], 1.0, k)
    p['crest'] = k


def _sit(t, seat_world, seed, notice=0.0, scale=BIRD):
    """Sat on a restraint stool: breathing, legs still working at nothing until it notices."""
    breath = math.sin(TAU * 0.31 * t)
    go = 1 - notice
    dz = seat_world / scale - SEAT_REF
    a = -TAU * 0.42 * t
    p = dict(RESTRAINED)
    p['feet'] = tuple((x + 0.030 * math.cos(a + k) * go, y, z + dz * 0.75 + 0.028 * math.sin(a + k) * go)
                      for (x, y, z), k in zip(RESTRAINED['feet'], (0.0, math.pi)))
    p['body'] = (-0.02, 0.0, 0.545 + dz + 0.004 * breath)
    for key in ('head', 'neck1', 'neck2'):
        x, y, z = RESTRAINED[key]
        p[key] = (x, y, z + dz + 0.005 * breath)
    p['head_yaw'] = RESTRAINED['head_yaw'] + 0.22 * wobble(t, seed + 1, 0.22) * go
    p['head_roll'] = RESTRAINED['head_roll'] * go
    p['blink'] = bump((t + 1.3) % 4.7, 0.25, 0.16) * go
    return p


def strapped(t):
    """The one already strapped (cell only). Side-on and dead still for the eye match, its pupil wide; as
    the camera draws back it comes alive, watches ours brought in over its shoulder, and by T['jacket'] + 1.2
    sits half turned toward ours, facing us."""
    S = _shots()
    T = S.T
    a = S.ACTORS['strapped']
    st = dict(x=a['x'], y=a['y'], z=0.0, heading=a['heading'], scale=BIRD)      # stools stand from z = 0
    sat = _sit(t, S.SEATS['strapped'], 41, 1.0)
    still = dict(eye_pin(sat, st, S.EYE_B, S.EYE_B_FACING, tiptoe=False), gaze=(0.0, 0.0), blink=0.0, fear=0.0)
    p = blend(still, sat, smooth(T['eye_match'] + 1.7, T['eye_match'] + 2.7, t))
    p['dilate'] = 1.0 - smooth(T['eye_match'] + 0.35, T['eye_match'] + 1.8, t)
    p['blink'] = max(bump(t, T['eye_match'] + 1.45, 0.17), bump((t + 0.6) % 3.9, 0.2, 0.12)
                     * smooth(T['eye_match'] + 2.7, T['eye_match'] + 3.0, t))
    watch = smooth(T['notice'] - 0.1, T['notice'] + 0.6, t)
    if watch:
        other = inmate(t)
        p = look(p, st, to_world(other, other['pose']['head']), watch)
        p['fear'] = 0.55 * watch
        p['gaze'] = (0.10 * wobble(t, 43, 1.1) * watch, 0.0)
    settle = smooth(T['jacket'] - 0.5, T['jacket'] + 1.2, t)
    if settle:
        p = _turn_head(p, -0.70, settle)
        p['head_pitch'] = mix(p['head_pitch'], 0.52, settle)
        p['head_roll'] = 0.05 * wobble(t, 44, 0.35) * settle
    k = during(t, T['slam'] - 0.04, T['slam'] + 0.75, 0.1)
    if k:
        _flinch(p, k)
    st['pose'] = p
    return st


def inmate(t):
    """Our pelican after the eye match: walks in, hops back up onto the stool beside the other one, is put
    into the jacket and has its bill strapped, fighting it, and flinches when the door slams. The state also
    carries 'jacket' and 'bill_strap', 0..1 (they are the pose's 'dress' and 'muzzle')."""
    S = _shots()
    T = S.T
    jacket = _ramp(T['jacket'], T['jacket_end'], t)
    straps = _ramp(T['bill_strap'], T['bill_strap_end'], t)
    hop = T['at_cell'] - 0.55           # it stops short of the stool and hops back up onto it
    st = walk('inmate', min(t, hop), carriage=LOITER)
    p = look_about(st['pose'], t, seed=2, amount=0.35 * (1 - smooth(hop, T['at_cell'], t)))
    k = during(t, T['door_open_end'] - 0.2, hop + 0.2)  # coming in it cannot stop looking at the other one
    if k:
        p = look(p, st, S.HEAD_B, 0.8 * k)
    p['fear'] = 0.6

    up = smooth(hop, T['at_cell'], t)
    if up:
        seat = S.CELL_SEAT
        arc = math.sin(math.pi * _ramp(hop, T['at_cell'], t))
        turn = (seat['heading'] - st['heading'] + 180.0) % 360.0 - 180.0
        st = dict(st, x=mix(st['x'], seat['x'], up), y=mix(st['y'], seat['y'], up), z=st['z'] * (1 - up),
                  heading=st['heading'] + turn * up)
        sat = _sit(t, S.SEATS['ours'], 7, 1.0)
        sat['fear'] = 0.6
        p = blend(p, sat, up)
        for key, lift in (('body', 0.085), ('head', 0.06), ('neck1', 0.07), ('neck2', 0.065)):
            x, y, z = p[key]
            p[key] = (x, y, z + lift * arc)
        p['feet'] = tuple((x, y, z + 0.060 * arc) for x, y, z in p['feet'])
        p['wing_lift'] = (0.55 * arc, 0.55 * arc)

    k = during(t, T['at_cell'] - 0.15, T['jacket'] + 0.1, 0.3)         # a look at its neighbour
    if k:
        p = look(p, st, S.HEAD_B, 0.9 * k)

    # fighting it: the head thrashes, the body twists, the feet kick, the bill gapes until it is strapped
    fight = during(t, T['jacket'] - 0.15, T['bill_strap_end'] + 0.55, 0.3)
    if fight:
        w = TAU * t
        held = 1 - 0.6 * smooth(T['bill_strap'] - 0.1, T['bill_strap'] + 0.25, t)     # the head is taken
        yaw = math.sin(w * 1.45) + 0.5 * math.sin(w * 2.6 + 1.3)
        p['head_yaw'] += 0.36 * fight * held * yaw
        p['head_pitch'] += fight * held * (0.12 * math.sin(w * 2.1) - 0.22 * max(0.0, math.sin(w * 0.9 + 0.7)))
        p['head_roll'] += 0.20 * fight * held * math.sin(w * 1.9 + 2.0)
        x, y, z = p['head']
        p['head'] = (x - 0.030 * fight + 0.018 * math.sin(w * 1.9) * fight * held,
                     y + 0.040 * yaw * fight * held, z + 0.028 * math.sin(w * 2.3) * fight * held)
        p['body_roll'] += 0.065 * fight * math.sin(w * 1.2 + 0.4)
        p['feet'] = tuple((x + 0.035 * fight * math.sin(w * 1.7 + a), y,
                           z + 0.022 * fight * math.sin(w * 1.7 + a + 1.5))
                          for (x, y, z), a in zip(p['feet'], (0.0, math.pi)))
        loose = fight * (1 - smooth(0.10, 0.25, jacket))        # wings free until the cloth is round them
        if loose:
            p['wing_lift'] = (0.55 * loose * abs(math.sin(w * 1.6)), 0.55 * loose * abs(math.sin(w * 1.6 + 1.1)))
        gape = fight * (1 - smooth(T['bill_strap'] - 0.25, T['bill_strap'] - 0.02, t))
        p['beak_open'] = 0.30 * gape * max(0.0, math.sin(w * 1.15 + 0.5))
        p['fear'] = max(p['fear'], 0.6 + 0.35 * fight)

    # strapped: it looks after them as they go, then at us while the prompt is typed
    k = during(t, T['depart'] + 0.15, T['typing_start'] + 0.35, 0.35)
    if k:
        p = look(p, st, (-0.1, 19.9, 1.2), k)
    face = smooth(T['typing_start'] - 0.15, T['typing_start'] + 0.7, t)
    if face:
        to_us = to_local(st, (0.0, 23.58, 1.5))
        p = _turn_head(p, math.atan2(to_us[1], to_us[0]) + 0.75, face)
        p['head_pitch'] = mix(p['head_pitch'], 0.50, face)
        p['head_roll'] = mix(p['head_roll'], -0.08 + 0.03 * wobble(t, 46, 0.4), face)
        p['fear'] = 0.45 + 0.40 * smooth(T['typing_start'], T['typing_end'], t)
        p['gaze'] = (0.09 * wobble(t, 47, 1.3), 0.04 * wobble(t, 48, 1.0))
        p['blink'] = bump(t, T['typing_start'] + 1.9, 0.14)
    k = during(t, T['slam'] - 0.04, T['slam'] + 0.75, 0.1)
    if k:
        _flinch(p, k)
        p['blink'] = max(p['blink'], bump(t, T['slam'] + 0.07, 0.11))
    p['dress'], p['muzzle'], p['wet'] = jacket, straps, 0.6
    st.update(pose=p, jacket=jacket, bill_strap=straps)
    return st


# ---------------------------------------------------------------- the day room

def _actor(name, pose):
    a = _shots().ACTORS[name]
    return dict(x=a['x'], y=a['y'], z=0.0, heading=a['heading'], scale=BIRD, pose=pose)


def twitch(t, seed, every=1.6, hold=0.10):
    """A tic: out of nothing, a jerk that is over in a third of a second, at uneven intervals. -1..1."""
    out = 0.0
    for i in range(int(t / every) - 1, int(t / every) + 2):
        a, b = (math.sin(i * 12.9898 + seed * q) * 43758.5453 % 1.0 for q in (7.233, 3.117))
        u = t - (i + 0.15 + 0.7 * a) * every
        if 0 < u < 1.0:
            out += (1 if b > 0.5 else -1) * (0.55 + 0.45 * b) * smooth(0.0, 0.045, u) * math.exp(-max(u - hold, 0.0) * 13.0)
    return clamp(out, -1.0, 1.0)


def palsy(p, t, seed, shake=0.0030, jerk=0.10, every=1.6, rate=5.3):
    """The shaking that never stops, and the tics on top of it, over any pose."""
    j, h = twitch(t, seed, every), twitch(t, seed + 5.0, every * 1.7)
    swell = 0.65 + 0.35 * wobble(t, seed + 2, 0.4)
    a, b = math.sin(TAU * rate * t + seed), math.sin(TAU * rate * 1.13 * t + 2.0 * seed)
    x, y, z = p['head']
    p['head'] = (x - 0.10 * jerk * abs(j), y + shake * swell * a + 0.16 * jerk * j, z + 0.6 * shake * swell * b + 0.10 * jerk * abs(h))
    x, y, z = p['neck2']
    p['neck2'] = (x, y + 0.5 * shake * swell * a + 0.07 * jerk * j, z)
    p['head_yaw'] += jerk * 1.7 * j + 2.0 * shake * swell * a
    p['head_roll'] += jerk * 1.3 * h + 2.5 * shake * swell * b
    p['body_roll'] += 0.10 * jerk * j + 0.6 * shake * swell * a
    p['blink'] = max(p['blink'], 0.9 * smooth(0.15, 0.5, abs(h)))
    return p


def arguer(t):
    """Squaring up to its reflection, which stands 0.85 m in front."""
    beat = _shots().T['argue_flap']
    beats = (beat - 0.5, beat, beat + 0.5, beat + 1.05)        # the claps of shots.EVENTS
    breath = wobble(t, 11, 0.5)
    thrust = max(0.0, math.sin(TAU * 0.62 * t + 1.0)) ** 3
    gape = max([bump(t, c - 0.16, 0.14) for c in beats] + [0.55 * bump((t + 0.4) % 2.3, 0.3, 0.16)])
    snap = max(bump(t, c, 0.09) for c in beats)
    flare = max([bump(t, c, 0.55) for c in beats] + [0.35 * bump((t + 1.1) % 3.4, 0.5, 0.45)])
    p = dict(STAND, pitch=0.32 - 0.10 * thrust)
    p['head'] = (0.20 + 0.03 * thrust, 0.012 * breath, 0.97 - 0.07 * thrust)
    p['neck1'] = (0.29 + 0.02 * thrust, 0.0, 0.66)
    p['neck2'] = (0.10 + 0.02 * thrust, 0.0, 0.83 - 0.03 * thrust)
    p['head_pitch'] = 0.70 + 0.16 * thrust - 0.25 * snap
    p['head_yaw'] = 0.14 * wobble(t, 13, 0.8)
    p['head_roll'] = 0.10 * wobble(t, 15, 0.6)
    p['beak_open'] = 0.34 * gape * (1 - snap)
    p['wing_lift'] = (0.75 * flare + 0.04 * breath, 0.75 * flare - 0.04 * breath)
    p['crest'] = clamp(flare * 1.4)
    p['fear'] = 0.25 * flare
    p['foot_yaw'] = (0.34, -0.20)
    p = palsy(p, t, 3.0, 0.0022, 0.13, 1.3, 7.1)
    p['wing_lift'] = tuple(w + 0.10 * abs(twitch(t, k, 1.1)) for w, k in zip(p['wing_lift'], (8.0, 9.0)))
    return _actor('arguer', p)


def spoonist(t):
    """Offering the next spoon to the frame; at shots.T['spoon_slip'] it all goes wrong."""
    slip = _shots().T['spoon_slip']
    cycle = (t / 2.6 + 0.15) % 1.0
    reach = smooth(0.1, 0.45, cycle) * (1 - smooth(0.72, 0.95, cycle))
    reach = mix(reach, 1.0, smooth(slip - 1.6, slip - 0.8, t) * (1 - smooth(slip + 0.1, slip + 0.5, t)))
    recoil = smooth(slip + 0.12, slip + 0.45, t) * (1 - smooth(slip + 1.2, slip + 2.0, t))
    reach *= 1 - recoil
    st = _actor('spoonist', None)
    # the loose spoon's handle on the frame (dayroom.TABLE_X/Y), a little short so nothing collides
    head = head_for_tip(to_local(st, (6.58, 13.07, 0.93)), 0.0, 0.45)
    p = dict(STAND)
    up = dict(head=(0.23, 0.02, 0.90), head_pitch=0.72, neck1=(0.31, 0.0, 0.62), neck2=(0.15, 0.0, 0.78),
              body=(0.0, 0.0, 0.43), pitch=0.26)
    down = dict(head=head, head_pitch=0.45, neck1=(0.34, 0.0, 0.58), neck2=(0.20, 0.0, head[2] + 0.02),
                body=(0.0, 0.0, 0.43), pitch=0.12)
    for key in up:
        p[key] = mix(up[key], down[key], reach)
    p['head_yaw'] = 0.10 * wobble(t, 23, 0.9) * (1 - reach) + 0.28 * recoil * math.sin(TAU * 2.1 * t)
    p['head_roll'] = 0.16 * wobble(t, 24, 0.7) * (1 - recoil)
    if recoil:
        p['head'] = mix(p['head'], (0.13, 0.0, 1.02), recoil)
        p['neck1'] = mix(p['neck1'], (0.25, 0.0, 0.70), recoil)
        p['head_pitch'] = mix(p['head_pitch'], 0.30, recoil)
        p['fear'], p['crest'] = recoil, recoil
        p['wing_lift'] = (0.5 * recoil, 0.5 * recoil)
    p['beak_open'] = 0.10 * reach * max(0.0, math.sin(TAU * 1.6 * t)) + 0.28 * recoil
    p['blink'] = bump((t + 0.9) % 4.1, 0.2, 0.11) * (1 - recoil)
    # it is always chewing something that is not there; the shaking spreads to the spoon
    p['beak_open'] += 0.030 * (1 - reach) * (1 - recoil) * (0.5 + 0.5 * math.sin(TAU * 1.9 * t + 0.6 * math.sin(TAU * 0.4 * t)))
    p = palsy(p, t, 6.0, 0.0046 * (1 - 0.55 * reach), 0.05 * (1 - reach), 2.3, 4.6)
    st['pose'] = p
    return st


def pedaller(t, rate=0.8):
    """Sat on its stool, pedalling a bicycle that is not there, watching the road."""
    a = -TAU * rate * t
    dz = _shots().SEATS['pedaller'] / BIRD - SEAT_REF
    p = dict(RESTRAINED)
    p['body'] = (-0.02, 0.0, 0.545 + dz + 0.006 * math.sin(2 * a))
    p['feet'] = tuple((0.075 + 0.085 * math.cos(a + k), 0.112 * side, 0.160 + dz * 0.8 + 0.070 * math.sin(a + k))
                      for k, side in ((0.0, 1), (math.pi, -1)))
    p['foot_pitch'] = tuple(0.30 + 0.32 * math.sin(a + k + 1.2) for k in (0.0, math.pi))
    p['foot_yaw'] = (0.18, -0.18)
    p['tarsus'] = ((-0.050, 0.0, 0.108), (-0.050, 0.0, 0.108))
    bob = math.sin(2 * a)
    p['head'] = (0.21 + 0.006 * bob, 0.012, 1.03 + dz + 0.012 * bob)
    p['neck1'] = (0.26, 0.0, 0.79 + dz)
    p['neck2'] = (0.09, 0.0, 0.91 + dz + 0.006 * bob)
    p['head_yaw'] = 0.08 * wobble(t, 31, 0.4)
    p['head_pitch'] = 0.50
    p['head_roll'] = -0.05
    p['body_roll'] = 0.05 * math.sin(a)
    # wings held out toward handlebars that are not there either
    p['wing_lift'] = (0.42 + 0.03 * bob, 0.42 - 0.03 * bob)
    p['blink'] = bump((t + 2.2) % 5.3, 0.2, 0.12)
    # what is left of the wings beats when it remembers
    beat = [max(0.0, twitch(t, k, 0.9)) for k in (12.0, 13.0)]
    p['wing_lift'] = tuple(w + 0.40 * b for w, b in zip(p['wing_lift'], beat))
    p['fear'] = 0.30
    return _actor('pedaller', palsy(p, t, 11.0, 0.0018, 0.07, 1.9, 8.3))


def counter(t):
    """Facing the wheel on the wall, ticking off its spokes with a nod and a mouthed number, in time with
    shots.EVENTS' spoke ticks (0.6 s apart from T['counter'] - 0.2)."""
    k = ((t - _shots().T['counter'] + 0.2) / 0.6 + 0.5) % 1.0 - 0.5
    tick = bump(k, 0.0, 0.30)
    p = dict(STAND, pitch=0.30)
    p['head'] = (0.25 + 0.012 * tick, 0.0, 0.99 - 0.045 * tick)
    p['neck1'] = (0.30, 0.0, 0.67)
    p['neck2'] = (0.12, 0.0, 0.84)
    p['head_pitch'] = 0.44 + 0.17 * tick
    p['head_yaw'] = -0.62 + 0.22 * math.sin(TAU * t / 5.3)  # round the rim and round again, with the one eye that sees (its left)
    p['head_roll'] = 0.10 + 0.07 * wobble(t, 61, 0.5)
    p['beak_open'] = 0.07 * tick
    p['blink'] = bump((t + 0.4) % 6.1, 0.2, 0.11)
    x, y, z = p['head']
    p['head'] = (x, y - 0.035, z)
    p['body_roll'] = 0.05 * wobble(t, 63, 0.35)
    return _actor('counter', palsy(p, t, 15.0, 0.0030, 0.06, 2.1, 6.0))


def rocker(t):
    """Folded down on its floor pad, rocking, until T['rock_stop']; then dead still, side-on, its left eye at
    shots.EYE_R, the pupil opening as the camera goes into it."""
    S = _shots()
    T = S.T
    stop = T['rock_stop']
    going = 1 - smooth(stop - 0.45, stop + 0.05, t)
    r = math.sin(TAU * 0.55 * t) * going
    p = dict(STAND, body=(0.025 * r, 0.0, 0.17), pitch=0.20 + 0.13 * r)
    p['feet'] = ((0.085, 0.105, 0.022), (0.075, -0.105, 0.022))
    p['tarsus'] = ((-0.115, 0.0, 0.034), (-0.115, 0.0, 0.034))
    p['head'] = (0.22 + 0.10 * r, 0.015 * wobble(t, 65, 0.3) * going, 0.70 - 0.050 * r)
    p['neck1'] = (0.27 + 0.05 * r, 0.0, 0.40)
    p['neck2'] = (0.11 + 0.07 * r, 0.0, 0.55 - 0.02 * r)
    p['head_pitch'] = 0.70 + 0.12 * r
    p['blink'] = max(0.45, bump((t + 1.1) % 3.9, 0.3, 0.16) * going)     # heavy-lidded
    lid = p['blink']
    p = palsy(p, t, 21.0, 0.0034 * going, 0.05 * going, 1.7, 7.7)
    p['blink'] = max(lid, p['blink'] * going)
    st = _actor('rocker', p)
    st['z'] = 0.095                                             # the pad's top (dayroom._rocker_pad)
    k = smooth(stop, stop + 0.7, t)                             # it stops, and looks
    if k:
        there = dict(eye_pin(p, st, S.EYE_R, S.EYE_R_FACING, tiptoe=False), gaze=(0.0, 0.0), blink=0.0, fear=0.0)
        p = blend(p, there, k)
        p['dilate'] = smooth(T['eye_push'] + 0.5, T['eye_match'] - 0.15, t)
        st['pose'] = p
    return st

# ---------------------------------------------------------------- falling and fallen

def fall(t, fear=1.0, seed=51):
    """Thrown through the air: wings thrashing, legs paddling, bill hanging open."""
    flap = math.sin(TAU * 2.1 * t)
    p = dict(STAND, wing=1.0)
    p['body'] = (0.0, 0.0, 0.50)
    p['pitch'] = 0.46 + 0.10 * wobble(t, seed, 0.9)
    p['body_roll'] = 0.14 * wobble(t, seed + 1, 1.3)
    p['head'] = (0.20 + 0.02 * wobble(t, seed + 2, 1.6), 0.03 * wobble(t, seed + 3, 1.2), 1.02)
    p['neck1'] = (0.30, 0.0, 0.76)
    p['neck2'] = (0.07, 0.0, 0.87)
    p['head_pitch'] = 0.20 + 0.10 * wobble(t, seed + 4, 1.4)
    p['head_yaw'] = 0.30 * wobble(t, seed + 5, 0.8)
    p['beak_open'] = fear * (0.50 + 0.06 * math.sin(TAU * 3.3 * t))
    p['pouch'] = 1.0 + 0.30 * math.sin(TAU * 2.1 * t - 1.0)
    p['fear'] = fear
    p['wing_lift'] = (0.55 * flap + 0.10, 0.55 * math.sin(TAU * 2.1 * t + 0.5) + 0.10)
    feet = []
    for k, side in ((0.0, 1), (2.4, -1)):
        a = TAU * 1.7 * t + k
        feet.append((0.04 + 0.09 * math.cos(a), 0.135 * side, 0.15 + 0.06 * math.sin(a)))
    p['feet'] = tuple(feet)
    p['foot_pitch'] = (-0.35, -0.10)
    p['foot_yaw'] = (0.45, -0.45)
    p['tarsus'] = ((-0.070, 0.0, 0.095), (-0.070, 0.0, 0.095))
    return p


def _soft_most(a, b, w):
    """The larger of two numbers with the corner rounded off over about w."""
    return 0.5 * (a + b + math.sqrt((a - b) ** 2 + w * w))


@lru_cache(maxsize=None)
def _long_shin():
    from .bike import _shin
    return _shin()


def pedal_leg(theta, side):
    """bike.rider_pose's leg without its two corners (the cartoon's own fix, toon_bird.pedal_leg): there the leg goes dead
    straight at the far side of the stroke, which throws the hock 25 mm in one frame. Here the foot rises on its toes a
    little sooner and the knee never locks. Gives foot, foot pitch, shin."""
    from .bike import LEG_FOLDED, LEG_OUT, _hip, _on_pedal
    give = 0.018
    a = theta + (math.pi if side > 0 else 0.0)
    hip, (foot, tilt), long = _hip(side), _on_pedal(a, side), _long_shin()
    away = float(np.linalg.norm(hip - foot))
    straight = (hip - foot) / away
    near = -_soft_most(-away, -(long + LEG_OUT - give), 0.022)
    foot, tilt = foot + straight * (away - near), tilt + 7.0 * (away - near)
    back = V(-1, 0, 0) + straight * straight[0]
    back = back / np.linalg.norm(back)
    span = min(_soft_most(near - long + give, LEG_FOLDED, 0.022), LEG_OUT + 0.004)
    c = max(-1.0, min(1.0, (near * near + long * long - span * span) / (2 * near * long)))
    return foot, tilt, rot_z(-0.20 * side) @ ((straight * c + back * math.sqrt(1 - c * c)) * long)


def rider(t, theta=None, fear=1.0, reach=True, panic=0.0, loose=0.0):
    """On the real bicycle, in bike space at scale 1 (give bird and bicycle the same root transform).
    panic 0 is the drawing's own pose, for the flash; raise it to 1 afterwards and the head casts about,
    the bill works and the wings flap while the tips hold on. reach: True keeps both feet on the pedals
    (shins just long enough); False keeps the standing bird's short legs, kicking free. loose 0..1 throws the feet off
    the pedals, first the right one and then the left, and lifts the bird off the saddle."""
    from .bike import THETA0, rider_pose

    theta = THETA0 if theta is None else theta
    legs = rider_pose(theta, reach=reach)
    # the seat and the legs on the pedals are the bicycle's business (bike.rider_pose); the rest is ours
    p = dict(STAND, body=legs['body'], pitch=legs['pitch'], head=(0.185, 0.0, 1.042), head_pitch=0.27,
             neck1=(0.125, 0.0, 0.885), neck2=(0.095, 0.0, 0.975), beak_open=0.24, pouch=1.0,
             fear=fear, crest=1.0, foot_yaw=legs['foot_yaw'])
    if reach:
        two = [pedal_leg(theta, side) for side in (1, -1)]
        p.update(feet=tuple(tuple(q[0]) for q in two), foot_pitch=tuple(float(q[1]) for q in two), tarsus=tuple(tuple(q[2]) for q in two))
    else:
        c, rb = V(*p['body']), body_matrix(p)
        feet = []
        for side, k in ((1, 0.0), (-1, 2.5)):
            a = TAU * 1.7 * t + k
            hip = c + rb @ V(-0.095, 0.080 * side, -0.070)
            feet.append(tuple(hip + V(0.07 + 0.07 * math.cos(a), 0.050 * side, -0.27 + 0.045 * math.sin(a))))
        p.update(feet=tuple(feet), foot_pitch=(0.55, 0.30), tarsus=legs['tarsus'])
    if loose and reach:
        c, rb = V(*p['body']), body_matrix(p)
        feet, tilts, shins = [], [], []
        for i, (side, k, late) in enumerate(((1, 0.6, 0.25), (-1, 3.4, 0.0))):
            off = smooth(late, late + 0.65, loose)
            a = TAU * 2.3 * t + k
            hip = c + rb @ V(-0.095, 0.080 * side, -0.070)
            long = float(np.linalg.norm(p['tarsus'][i]))
            shin = V(-0.62 + 0.30 * math.sin(a), 0.10 * side, 0.74)
            shin = mix(p['tarsus'][i], tuple(shin / np.linalg.norm(shin) * long), off)
            shin = V(*shin) * long / np.linalg.norm(shin)
            hock = hip + V(0.085 + 0.080 * math.cos(a), 0.045 * side, -0.195 - 0.030 * math.sin(a))
            feet.append(mix(p['feet'][i], tuple(hock - shin), off))
            # the hock must stay within reach of the hip
            d = V(*feet[i]) + shin - hip
            r = float(np.linalg.norm(d))
            feet[i] = tuple(hip + d / r * min(max(r, 0.205), 0.264) - shin)
            tilts.append(mix(p['foot_pitch'][i], 0.95 + 0.55 * math.sin(a + 0.9), off))
            shins.append(tuple(shin))
        p.update(feet=tuple(feet), foot_pitch=tuple(tilts), tarsus=tuple(shins))
    if panic:
        p['beak_open'] += 0.14 * panic + 0.05 * panic * math.sin(TAU * 3.1 * t)
        p['wing_lift'] = tuple(panic * (0.35 + 0.30 * math.sin(TAU * 2.3 * t + k)) for k in (0.0, 0.7))
        p['head_yaw'] = 0.28 * panic * wobble(t, 55, 0.8)
        p['head_roll'] = 0.10 * panic * wobble(t, 56, 1.2)
    return p


def riding(t):
    """The rider's whole pose at film time t, 3.2 .. the crash (ride.pair gives the root)."""
    import ride
    from .bike import THETA0
    return rider(t, THETA0 + ride.crank(t), reach=True, panic=smooth(ride.TURN0 + 0.2, ride.TURN1, t),
                 loose=smooth(ride.TURN1 - 0.05, ride.TURN1 + 0.50, t))


def bar_grips():
    """The two handlebar grips (left, right) of the straight bicycle, in bike space."""
    from .bike import px
    return tuple(tuple(px(1152, 408, 0.208 * s)) for s in (1, -1))


def hold_bars(bird, bike_root):
    """Move a rider's wing tips onto the grips as the bicycle has them now (they steer and buckle with
    set_bike's bend). Call after set_bike and after placing or posing the bird."""
    from mathutils import Vector

    from .bike import anchor
    points = [Vector(tuple(anchor(bike_root, n))) for n in ('grip_L', 'grip_R')]
    inverse = bird.root.matrix_world.inverted()                 # anchor() has updated the view layer
    bird.hold([tuple(inverse @ p) for p in points])


def rider_bird(t=0.0, reach=True, name='rider', parent=None, seed=3, pose=None):
    """The bird for the drawing-turns-real join and the ride down: the drawing's own proportions, wing
    tips round the grips wherever its body is. pose: to sit it somewhere else than rider() does.
    Pose it later with bird.pose(**rider(t, theta, reach=reach, panic=k))."""
    from .pelican import DRAWN, Pelican

    return Pelican(name, pose=pose or rider(t, reach=reach), seed=seed, parent=parent, shape=DRAWN,
                   grips=bar_grips(), tip_drip=False, scruff=1.7)            # it has had the storm in its feathers


def crash(t, hit):
    """On the cobbles. It lands at film time `hit`, flattens, lies there, then lifts its head."""
    u = t - hit
    flat = smooth(0.0, 0.16, u)
    bounce = math.exp(-max(u, 0.0) * 5.0) * math.sin(u * 22.0) if u > 0 else 0.0
    up = smooth(1.7, 3.0, u)
    down = dict(body=(-0.02, 0.0, 0.185), pitch=0.03, body_roll=0.42,
                head=(0.57, 0.10, 0.085), neck1=(0.33, 0.04, 0.17), neck2=(0.43, 0.08, 0.095),
                head_pitch=0.10, head_roll=0.55, head_yaw=0.20,
                feet=((-0.16, 0.22, 0.025), (0.11, -0.17, 0.030)), foot_yaw=(1.25, -0.5),
                foot_pitch=(0.5, -0.1), tarsus=((0.07, -0.02, 0.07), (-0.10, 0.0, 0.07)),
                beak_open=0.16, pouch=0.45, wing=0.72, wing_lift=(-0.30, 0.22), blink=0.85,
                splay=1.0)               # wings flung out on the stones, soaked (Pelican sprawl)
    p = blend(fall(t), down, flat)
    p['body'] = (p['body'][0], p['body'][1], p['body'][2] + 0.035 * max(bounce, 0.0) * flat)
    if up:
        raised = dict(head=(0.34, 0.06, 0.55), neck1=(0.34, 0.02, 0.38), neck2=(0.17, 0.04, 0.47),
                      head_pitch=0.55, head_roll=0.18 * math.sin(u * 9.0) * (1 - smooth(2.6, 3.4, u)),
                      beak_open=0.05, blink=0.0, fear=0.5, body_roll=0.30)
        for key, val in raised.items():
            p[key] = mix(p[key], val, up)
    return p
