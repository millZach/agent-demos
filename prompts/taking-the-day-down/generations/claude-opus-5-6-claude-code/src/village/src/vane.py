"""How the weathercock turns, and where its tail is. One function of film time for the cloth, the preview, the picture and later the sound.
Degrees by the compass (0 north, clockwise), counted on without jumps. The silk catches the tail on its far right side (east) and drags it round by the north to where the still has it: half a turn.
When the hem slips off, the last tug throws the bird right round once, it swings on, back, and comes to rest."""
import numpy as np
VANE = dict(z=36.1, look=119.8, tail=(-1.62, 1.55))          # as in village.py, which needs the card's library and cannot be read inside Blender
from layout import DATA

CATCH, SLIP = 14.42, 15.72          # film seconds
HELD = VANE['look'] + 180. - 360.          # direction of the tail while it is held, as in the still (-60.2)
FROM = 118.          # where the tail points before
_T = {}


def table():
    """Worked out once: a pendulum with friction, moved by the pull of the hem while it is held."""
    if 't' in _T: return _T
    d = 1 / 1200.; t = np.arange(12.5, 19.5, d); a = np.zeros(len(t)); th, w = FROM, 0.
    for k, q in enumerate(t):
        if q < CATCH: rub = np.clip((q - 13.75) / .3, 0, 1); f = -60. * (th - FROM) - 5. * w + rub * 420. * (np.sin(2 * np.pi * 3.1 * q) + .7 * np.sin(2 * np.pi * 5.3 * q + 1.))          # the silk rubs over it: it trembles
        elif q < SLIP: s = min(1., (q - CATCH) / .12); goal = HELD + 5. * np.sin(2 * np.pi * 1.3 * (q - CATCH) + .4) * min(1., (q - CATCH) / .5) + 1.6 * np.sin(2 * np.pi * 6.1 * q); f = s * (-150. * (th - goal)) - 15. * w; f = max(f, -9000.)
        elif q < SLIP + .10: f = 11500.          # the last tug, towards where the silk is going (north): on by the north, the east, the south and the west
        else: rest = HELD + 374.; f = -34. * (180 / np.pi) * np.sin(np.radians(np.clip(th - rest, -90, 90))) * np.clip((q - SLIP - .10) / .25, 0, 1) - 3.0 * w
        w += f * d; th += w * d; a[k] = th
    _T.update(t=t, a=a); return _T


def tail(t): q = table(); return float(np.interp(t, q['t'], q['a']))


def turned(t):
    """Degrees by the compass that the bird has turned from the way it was built (the still)."""
    return tail(t) - HELD


def hook(t):
    """The point of the tail the hem hangs on."""
    v = np.load(f'{DATA}/village_lights.npz')['vane'] if 'vane' not in _T else _T['vane']; _T['vane'] = v; a = np.radians(tail(t)); r = -VANE['tail'][0]; return v + np.array([np.sin(a) * r, np.cos(a) * r, VANE['tail'][1]])


if __name__ == '__main__':
    for t in np.arange(14.2, 17.4, .1): print(f'{t:.1f} s: tail {tail(t):7.1f}, turned {turned(t):7.1f}, hook {np.round(hook(t), 2)}')
