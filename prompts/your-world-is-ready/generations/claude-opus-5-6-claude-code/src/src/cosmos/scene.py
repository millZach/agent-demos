"""cosmos: until 32.1 s between the galaxies (`wafer`), then the crystal that holds them (`block`)."""
import math
import os
import sys

from common import move

SPLIT = 32.1
HERE = [None]                                                            # the place that was built last


def CAMERA(t):
    """for the blur run.py asks for the second before and after too. Right at SPLIT that must stay the camera of the place that is built: the other one counts in other units"""
    if HERE[0] and abs(t - SPLIT) < .06:
        return HERE[0]
    return "wafer" if t < SPLIT else "block"


def shutter(sc):
    """how the shutter opens and closes, chosen by the word blur= of run.py. .5 (or anything else): at once, a streak is cut off at both ends.
    .7: softly over the first and last .3 of its time. 1: a bell. In all three it is more than half open for .5 of a picture's time, so the middle of a streak keeps its length"""
    blur = next((float(w[5:]) for w in sys.argv if w.startswith("blur=")), .5)
    ease = lambda x: x * x * (3 - 2 * x)
    shape = {.7: lambda x: ease(min(1, min(x, 1 - x) / .3)), 1.0: lambda x: math.sin(math.pi * x) ** 2}.get(blur)
    m = sc.render.motion_blur_shutter_curve
    P, W = m.curves[0].points, [(x / 20, shape(x / 20)) for x in range(21)] if shape else [(0, 1), (1, 1)]
    while len(P) > len(W):
        P.remove(P[1])
    while len(P) < len(W):
        P.new(.5, 1)
    for i, w in enumerate(W):
        P[i].location, P[i].handle_type = w, "VECTOR"
    m.update()
    m.initialize()
    print("SHUTTER", blur, [round(m.evaluate(m.curves[0], v), 2) for v in (0, .1, .15, .2, .25, .3, .5, .7, .85, 1)], flush=True)


def one_place(t):
    """a list of run.py that crosses SPLIT ends here with its word MORE; started again it goes on in the other place. Without this all pictures after SPLIT would be drawn in the first one"""
    if move.FILM[0] and "same" not in sys.argv and HERE[0] != ("wafer" if t < SPLIT else "block"):
        print(f"MORE to draw: the other place begins at {SPLIT} s, start me again", flush=True)
        os._exit(0)


def load(sc, t, q="draft"):
    """each place is built for all its seconds at once. A film that crosses SPLIT is drawn in two runs"""
    if abs(move.NOW[0] - t) > 1e-9:                                          # stills: nobody has set the clock
        move.begin(t)
    HERE[0] = "wafer" if t < SPLIT else "block"
    shutter(sc)
    move.call(one_place)
    if t < SPLIT:
        from cosmos import field
        return field.build(sc, t, q)
    from cosmos import block
    return block.alone(sc, t, q)
