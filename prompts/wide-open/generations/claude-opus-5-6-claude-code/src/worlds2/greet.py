"""How those who greet us behave as we come in. Only numbers, no Blender.
Until about half a second before we enter they are busy with each other across the way; then they turn, look up, bend their knees and leap for joy, and keep looking at us while we fly past.
Everything is a pure function of film time; far away from our flight (in the petals of the flower) they simply dance on."""
import math
import numpy as np
import clock, way

LOOP = 2 * clock.MUSIC                                      # one leap = two beats of the music (1.168 s), as long as one world


def since(n, f):
    """Seconds since we entered world n, at film frames f."""
    return (np.asarray(f, float) - way.ENTER[n]) / 60


def sm(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


def awake(n, f, a=-.50, b=.02):
    """0 = has not seen us yet, 1 = has seen us. (Long before we come it is 1: in the petals they all face us.)"""
    s = since(n, f); return np.where(s < -2.5, 1.0, sm(a, b, s))


def yaw(n, x, y, f, aside=48.0):
    """Turn about the upright axis (radians) of somebody at (x, y) who faces +y at 0: towards our eyes, before that a good way round towards the others across the path."""
    s = since(n, f); go = np.array([way.gone(n, k) for k in np.atleast_1d(f)]); us = np.clip(np.where(s < -2.5, 0.0, go), 0, y - 3.0); a = np.arctan2(x, us - y) % (2 * math.pi); return a - math.copysign(math.radians(aside), x) * (1 - awake(n, f))


def phase(n, f, best, apex=.23, wait=.75, rock=.09):
    """Where in its loop somebody is (0 to 1 = one leap, not wrapped): the top of the leap comes `best` seconds after we enter; before we come they rock in their knees at phase `wait`."""
    s = since(n, f); run = apex + (s - best) / LOOP; low = wait - 1; t0 = best - (apex - low) * LOOP          # when the running loop goes through that crouch by itself: there the two are joined
    hold = low + rock * np.sin(2 * math.pi * (s - t0) / LOOP); k = np.where(s < -2.5, 1.0, sm(t0 - .30, t0 + .22, s)); return hold + (run - hold) * k


def opening(n, f, early=12.0, rest=11.0):
    """0 to 1: how far the gate of world n is open. It starts to stir `early` frames before we enter the world and is wide `rest` frames before we fly through, so that the next world can be seen growing for a full second."""
    a, b = way.ENTER[n], way.ENTER[n + 1]; return np.clip((np.asarray(f, float) - a + early) / (b - rest - a + early), 0, 1)
