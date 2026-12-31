"""What moves on the signs: name -> function(s) with s = seconds since the take began (0 = 37.5 s of the film, 3 = first frame, 11.25 = lid).
Layers from back to front, see lib.L. If one picture is missing, lib shows the flat picture <name>.png instead."""
import math

from signs.lib import L, smooth, wob

LAYERS = {}


def sign(f):
    LAYERS[f.__name__] = f
    return f


def push(s, k):
    """slow push in, the same speed all the time"""
    return 1.0 + k * s / 11.25


@sign
def coat(s):
    return [L("coat_photo", x=.5 - .010 * s / 11.25, w=push(s, .045)), L("coat_words")]


@sign
def flame(s):
    a = .5 + .42 * wob(s, 3, .55) + .10 * wob(s, 8, 1.9)
    z = push(s, .03)
    return [L("flame_photo", w=z), L("flame_high", w=z, a=min(1, max(0, a))), L("flame_words")]


@sign
def chips(s):
    return [L("chips_back"), L("chips_chip", x=.5, y=.5 + .010 * math.sin(s * 1.15), rot=2.2 * math.sin(s * .8 - 2.4), w=1.0 + .012 * math.sin(s * .63)), L("chips_words")]


@sign
def top(s):
    return [L("top_photo", x=.5 + .004 * s / 11.25, w=push(s, .06), y=.5 + .010 * s / 11.25), L("top_words")]


@sign
def soda(s):
    return [L("soda_back"), L("soda_bubbles", y=.5 + .045 * s, add=True, wrap=True), L("soda_words")]


@sign
def sneakers(s):
    """changes from the red pair to the blue one between 1.2 and 2.0 s of the film, back again at 6.4 s"""
    a = smooth((s - 4.2) / .8) * (1 - smooth((s - 9.4) / .8))
    return [L("sneakers"), L("sneakers_b", a=a)]


@sign
def travel(s):
    return [L("travel_photo", w=push(s, .05), y=.5 + .008 * s / 11.25), L("travel_words")]


@sign
def airline(s):
    return [L("airline_sky", x=.5 - .010 + .0022 * s, w=1.06), L("airline_front", y=.5 + .0022 * wob(s, 5, .28), rot=.10 * wob(s, 6, .23), w=1.004)]


@sign
def watch(s):
    return [L("watch_photo", w=push(s, .035)), L("watch_words")]


# ---------------------------------------------------------------- second round
@sign
def loop(s):
    a = .5 + .5 * math.sin(s * .62)
    return [L("loop_photo"), L("loop_steam", a=1.0 - .55 * a), L("loop_steam2", a=.15 + .60 * a), L("loop_words")]


def still(name, k=.035):
    LAYERS[name] = lambda s: [L(name + "_photo", w=push(s, k)), L(name + "_words")]


still("smallworld", .05)
still("goldfish", .03)
still("snail", .015)
still("unravel", .02)
still("dusk", .03)
still("odd", .025)
still("sequel", .07)
