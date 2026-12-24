"""The plan of the giant planet: belts, jets, the great storm with its clear blue eye, ovals, blue slits, whirls at the poles. Pure numpy. Degrees; longitude to the right in the map, 0 = the meridian still 2 shows."""
import os, numpy as np
ROOT = os.environ.get("PLANCK", ".")
LC, BC = 32.075, 5.263                                          # the point the camera backs away from (giant/FROM_SKIN.md) = middle of the great storm
STORM = (.136, .082)                                            # its half width and height with the cloud arms, radians; outside of it a cream collar
CAP = 1.30                                                      # the two poles are a plane of their own: two squares of this width (radians) side by side, south and north
_s = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
# jets: latitude, speed (to the right +), half width in degrees. Those to the right are sharp, those to the left broad
JETS = [(-68.5, .22, 2.0), (-62, .26, 1.6), (-50, .32, 1.6), (-38.5, .42, 1.5), (-28.8, .56, 1.3), (-17.6, .12, 1.3), (-12.6, .74, 1.9), (-1.2, .86, 2.3), (19.8, .80, 1.9), (32.4, .60, 1.4), (45.5, .40, 1.6), (56.5, .32, 1.6), (65., .26, 1.8),
        (-65.5, -.14, 2.0), (-55.5, -.18, 2.8), (-43, -.24, 2.6), (-32, -.32, 2.2), (-22.8, -.38, 3.2), (-7.4, -.26, 2.6), (11.4, -.46, 3.0), (27.2, -.34, 2.8), (38.4, -.28, 2.8), (50.2, -.22, 2.4), (61., -.16, 2.4)]
def _w(d): return sum(u * np.exp(-((d - a) / w) ** 2) for a, u, w in JETS)
def wind(d): return _w(d) - _w(BC) * np.exp(-((d - BC) / 5.) ** 2)          # no wind at the middle of the great storm: it stays where it is
# belts and zones from the south: lower edge, dark stuff (0 white, 1 rust), how wild, how much fresh white, hue (-1 blue-grey, 0 grey-tan, 1 rust)
BANDS = [(-90, .58, 1.3, .3, -.75), (-66, .62, 1.4, .4, -.50), (-62, .46, 1.1, .5, -.40), (-55, .60, 1.3, .6, -.20), (-50, .36, .8, .5, -.20), (-42.5, .60, 1.2, .7, .05), (-38.5, .43, .7, .3, .05), (-31.4, .72, 1.3, .8, .45), (-28.9, .20, .5, .3, .15), (-24.4, .60, 1.5, 1., .40), (-18.3, .20, .7, .4, .10), (-16.9, .72, 1.3, .9, .70), (-12.7, .12, .5, .2, .10),
         (-7.8, .46, .8, .5, .25), (-1.4, .20, .45, .15, .25), (11.2, .62, 1.6, 1.2, .60), (19.8, .11, .55, .3, -.05), (28.0, .76, .9, .5, .95), (30.6, .46, .6, .3, .20), (33.4, .18, .4, .2, .05), (38.2, .57, 1.0, .6, .30), (45.4, .33, .8, .4, -.10), (49.8, .55, 1.2, .5, -.15), (56.5, .42, 1.1, .5, -.35), (60.5, .57, 1.3, .4, -.50), (66.5, .57, 1.3, .3, -.80)]
def band(d, k, soft=.45):
    d = np.asarray(d, float); r = np.full(d.shape, float(BANDS[0][k])); e = [b[0] for b in BANDS] + [90]
    for i, (a, b) in enumerate(zip(BANDS[:-1], BANDS[1:]), 1): w = min(soft, .38 * (e[i] - e[i - 1]), .38 * (e[i + 1] - e[i])); r = r + (b[k] - a[k]) * _s(d, b[0] - w, b[0] + w)
    return r
def stiff(d): w = band(d, 2, 1.2); return 230 - 90 * np.clip(w, 0, 1.5) / 1.5, .7 + .55 * np.clip(w, 0, 1.5) / 1.5          # how firmly the belts hold the wind in line, how much the jets shake
def wildness(d): return band(d, 2, 1.) * (np.abs(d) < 73)
def white(d): return band(d, 3, 1.)
def aside(lon, d):
    """the belts give way to the great storm: which latitude the air that is now here came from (as water flows round a stone)"""
    x = (lon - np.radians(LC) + np.pi) % (2 * np.pi) - np.pi; y = np.radians(d - BC); a, b = STORM[0] * 1.12, STORM[1] * 1.22; r2 = np.maximum((x / a) ** 2 + (y / b) ** 2, 1.); return BC + np.degrees(y) * (1 - _s(np.sqrt(r2), 3.4, 1.) / r2)
def _stripes(g, x, sig):
    p = np.arange(-95, 95, sig / 2); v = g.standard_normal(len(p)); w = np.array([1, 3, 4, 3, 1.]); return np.interp(x, p, np.convolve(v, w / np.sqrt((w ** 2).sum()), "same"))
def home(lon, d, seed):
    """what the brown stuff always comes back to: belts, in them fine stripes, slowly changing along the belt, bent round the great storm. lon in radians, d in degrees, both as pictures"""
    g = np.random.default_rng(seed + 77); D = aside(lon, d); b = band(D, 1, .9); lo = np.degrees(lon)
    b = b + (np.minimum(b, .25) - b) * _s(D, 37., 38.6) * (1 - _s(D, 45., 46.4)) * .88 * _s(lo, 16, 46) * (1 - _s(lo, 160, 180)) + (np.minimum(b, .25) - b) * _s(D, 37., 38.6) * (1 - _s(D, 45., 46.4)) * .88 * (1 - _s(lo, -180, -160))          # one belt has almost faded away along half of the globe
    a = .030 + .13 * b; line = .50 * _stripes(g, D, 3.) + .60 * _stripes(g, D, 1.3) + .60 * _stripes(g, D, .6) + .40 * _stripes(g, D, .3)
    for k, sig, n, p in ((5, 4., 5, .45), (14, 2., 9, .55), (40, 1.1, 14, .55)):
        for m in g.integers(1, k, n): line = line + p * _stripes(g, D, sig) * np.cos(m * lon + g.uniform(0, 6.28)) / np.sqrt(n / 2)
    return np.clip(b + a * line, 0, 1.05)
def hue(lon, d, seed):
    """blue-grey, grey-tan or rust: also in stripes, slowly changing along the belt"""
    D = aside(lon, d); a = home(lon, d, seed + 500) - band(D, 1, .9); return np.clip(band(D, 4, 1.4) + 2.6 * a * (1 - .8 * _s(D, 37, 38.6) * (1 - _s(D, 45, 46.4))), -1, 1)
WAKE = dict(lon=(-55, 25), rate=1150.)                          # the restless water torn off the left side of the great storm: up from its rim, then along the belt above
def wake_lat(lon): return 14.5 - 6.6 * np.exp(-(WAKE["lon"][1] - lon) / 6.5)
OVALS = [(-33, -35.1, .036, .026), (-7, -34.2, .055, .038), (3.2, -35.7, .029, .021), (25.5, -34.5, .046, .032), (31.6, -35.4, .033, .025), (50, -34.8, .039, .028), (76, -34.3, .049, .033)]          # seven, all different; the 4th and 5th are about to become one
def held(mode="globe"):
    """storms that are held where they belong"""
    g = np.random.default_rng(5); r = np.radians
    if mode == "caps":                                           # whirls round the poles, six in the south, eight in the north
        out = []
        for c, n, k in ((.5, 6, -1), (1.5, 8, 1)):
            out.append(dict(kind=4, x=c * CAP + .01, y=.5 * CAP - .008, a=.050, b=.046, q=62. * k, tq=.4, tc=.6))
            for i in range(n): f = 2 * np.pi * (i + g.uniform(-.12, .12)) / n; q = g.uniform(.115, .14) * (1 + .12 * (n - 6)); s = g.uniform(.030, .044); out.append(dict(kind=4, x=c * CAP + q * np.cos(f), y=.5 * CAP + q * np.sin(f), a=s * 1.05, b=s, q=62. * k, tq=.4, tc=.6))
        return dict(poles=out)
    big = [dict(kind=0, lon=r(LC), lat=BC, a=STORM[0], b=STORM[1], q=112., tq=.5, tc=.065)]; oval, hole = [], []
    for i, (lo, la, a, b) in enumerate(OVALS): oval.append(dict(kind=1 + .1 * (i * 3 % 7), lon=r(lo), lat=la, a=a, b=b, q=62., tq=.25, tc=.35, v=float(wind(la))))
    for i in range(11):
        lo = -180 + 360 / 11 * (i + g.uniform(-.3, .3)); k = g.uniform(.55, 1.35); hole.append(dict(kind=2, lon=r(lo), lat=20.6, a=.060 * k, b=.017 * k ** .5, q=0., tq=9., tc=.10, v=.42)); hole.append(dict(kind=3, lon=r(lo + 7.), lat=23.6, a=.075, b=.040, q=30., tq=.4, tc=9., v=.42))
    return dict(big=big, oval=oval, hole=hole)
