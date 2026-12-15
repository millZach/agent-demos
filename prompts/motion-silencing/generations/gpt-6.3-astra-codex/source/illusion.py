"""Geometry and color clock for the motion-silencing demonstration."""
import math
import random

import numpy as np

DOTS = 100
FPS = 60
SECONDS = 20
RADIUS = 0.424
DEGREES_PER_SECOND = 360 * 4 / SECONDS


def constellation():
    """Distribute the dots in an annulus. Give the outlined target a little space."""
    rng = random.Random(832)
    points = [(0.0, -6.36)]
    # Sample the area uniformly, keeping the least crowded candidate per round.
    while len(points) < DOTS:
        best = -1
        for _ in range(360):
            radius = math.sqrt(25 + 39 * rng.random())
            theta = math.tau * rng.random()
            x, y = radius * math.cos(theta), radius * math.sin(theta)
            clearance = min(((x-u)**2 + (y-v)**2) / (1 if j else 2.4)
                            for j, (u,v) in enumerate(points))
            if clearance > best:
                best, candidate = clearance, (x,y)
        points.append(candidate)
    hue = np.arange(DOTS) * (360.0 / DOTS)
    rng.shuffle(hue)
    # Keep the global color distribution uniform even as every hue changes.
    return np.array(points), (hue - hue[0] + 206) % 360


POINTS, INITIAL_HUES = constellation()


def hues(t):
    # Deliberately independent of angular position, motion and the gaze cues.
    return (INITIAL_HUES + DEGREES_PER_SECOND * t) % 360


def positions(angle, scale, center):
    co, si = math.cos(angle), math.sin(angle)
    return (POINTS @ np.array([[co, si], [-si, co]])) * scale + center


def fade(t, start, end):
    u = max(0.0, min(1.0, (t-start)/(end-start)))
    return u*u*(3-2*u)


def turns(t, start, count):
    """One turn per three seconds with a brief acceleration at each end."""
    ease = .10
    duration = count*3 + ease
    x = max(0.0, min(duration, t-start))
    if x < ease:
        return x*x / (6*ease)
    if x > duration-ease:
        return count - (duration-x)**2 / (6*ease)
    return (x - ease*.5)/3


def motion(t):
    spin = turns(t, 4.4, 1) + turns(t, 8.9, 3)
    outline = fade(t,7.53,7.76) * (1-fade(t,12.84,13.14))
    return math.tau*spin, outline
