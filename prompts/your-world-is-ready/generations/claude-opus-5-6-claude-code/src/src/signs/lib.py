"""What is on the signs of the square. Used by src/city/hang.py:

    from signs import lib
    lib.LIST[name]            dict(w, h in metres, kind, mean = linear RGB, moves)
    lib.material(name, t)     material for a flat quad with UV 0 to 1, showing the sign at second t of the film

The pictures lie in cache/signs (made by all.sh). A name whose picture is missing shows the stand-in of the city.
Pictures are sRGB, white = 1; the last number in spec.S says how bright white is (linear light).
Every sign is a pile of layers (LAYERS): picture, place, size, turn, opacity as functions of the second inside the take (0 to 11.25).
Names after "=" in the environment word SIGNS_FLAT=1 switch the LED structure off (for sheets of the bare artwork).
"""
import json
import math
import os

from signs.spec import CACHE, S

STAND = "/root/worlds/cache/city/stand_%s.png"


def take(t):
    """seconds since the take began (37.5 -> 0, 40.5 = 0 -> 3, 8.25 -> 11.25)"""
    return t - 37.5 if t > 20 else t + 3.0


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def wob(s, seed, f=1.0):
    """soft irregular number between about -1 and 1, the same every time"""
    a = 0.0
    for k, (q, w) in enumerate(((1.0, .5), (2.17, .28), (4.9, .22))):
        a += w * math.sin(s * f * q * 2 * math.pi + seed * 1.7 * (k + 1) + k * k)
    return a


# ---------------------------------------------------------------- what moves: name -> function(seconds in the take) -> layers from back to front
def L(img, x=.5, y=.5, w=1.0, rot=0.0, a=1.0, gain=1.0, add=False, wrap=False):
    """img: picture in cache/signs without .png. x y: middle in parts of the sign (y from below). w: width in parts of the sign's width. rot: degrees.
    a: opacity. add: light on top instead of cover. wrap: the picture repeats."""
    return dict(img=img, x=x, y=y, w=w, rot=rot, a=a, gain=gain, add=add, wrap=wrap)


LAYERS = {}
try:
    from signs.moves import LAYERS                                            # noqa: F811  (its own file, so that a mistake there does not hurt)
except ImportError:
    pass


# ---------------------------------------------------------------- ribbons: pitch of the lamps in metres, speed in metres a second, where the strip stands at t = 0 of the film
RIBBON = {
    "news": dict(pitch=.0625, speed=2.6, at0=0.0), "news2": dict(pitch=.050, speed=1.7, at0=0.0), "news3": dict(pitch=.050, speed=1.9, at0=0.0),
    "ticker": dict(pitch=.0625, speed=2.2, at0=0.0), "loans": dict(pitch=.050, speed=0.0, at0=0.0),
}
try:
    _r = json.load(open(CACHE + "/ribbons.json"))
    for _n, _v in _r.items():
        RIBBON[_n].update(_v)
except (OSError, ValueError):
    pass
PITCH = dict(earth=.010, coat=.010, chips=.012, travel=.012, top=.016, flame=.010, soda=.016, phone=.008, watch=.010, airline=.016, sneakers=.012,
             loop=.010, smallworld=.016, goldfish=.016, snail=.012, unravel=.010, dusk=.010, odd=.012, sequel=.010,
             longstory=.010, maststay=.012, goingout=.012, umbrellas=.012, naps=.012, lamps=.016, quiet=.012, halffull=.012, open=.014)

try:
    _means = json.load(open(CACHE + "/means.json"))
except (OSError, ValueError):
    _means = {}
_GUESS = dict(earth=(.03, .05, .09), news=(.35, .16, .02), news2=(.2, .2, .2), news3=(.35, .16, .02), ticker=(.35, .16, .02), loans=(.35, .18, .05))
LIST = {n: dict(w=w, h=h, kind=k, mean=tuple(_means.get(n, _GUESS.get(n, (.4, .4, .4)))), moves=n in LAYERS or k == "ribbon" or n == "earth")
        for n, (w, h, k, W, gain) in S.items()}


def path(img):
    p = f"{CACHE}/{img}.png"
    return p if os.path.exists(p) else None


# ---------------------------------------------------------------- materials (Blender only from here on)
def material(name, t):
    from signs import surface
    return surface.make(name, t)
