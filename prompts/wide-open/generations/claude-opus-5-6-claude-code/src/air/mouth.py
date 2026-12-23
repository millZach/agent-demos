"""Where the healer's lips and eyes are at film time t, asked live from people/cast.py (the same matrices that place the head in people/api.py).
Nothing is baked: a new pose or beat in people/ is followed at the next load. lips(t), eyes(t): metres in the room."""
import numpy as np

SEAT = 5; O = np.array([0, .0692, .0175])                       # O: people/kithead.py, from the kit's millimetres (middle between the eyes) to the head
LIPS, FACE = (0, 29, -71), (0, 16, 10)                          # between the lips; the middle of eyes and brows


def _at(q, t):
    import parts
    c = parts.get("people", "cast"); p = c.person(SEAT); W = c.world(SEAT, t)[c.IX["head"]]; return W[:3, :3] @ ((np.array(q, float) / 1000 + O) * p.hs + p.hc) + W[:3, 3]


def lips(t):
    return _at(LIPS, t)


def eyes(t):
    return _at(FACE, t)
