"""The cloud: what is drawn when. Our own program draws it (cloud/draw.py, cloud/gas.py), not Blender."""
import numpy as np, path, shapes
PLACE = "cloud"
ss = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(min(max((x - a) / (b - a), 0.), 1.))
_E = np.array([(37.6, -5.2), (38.2, -5.4), (38.8, -6.1), (39.4, -6.8), (39.8, -6.85), (40.2, -6.25), (40.6, -5.5), (41.2, -4.6), (42., -3.7), (42.8, -2.7), (43.6, -2.0), (48, -2.0)])
def EXPOSURE(t): return float(np.mean([np.interp(t + d, *_E.T) for d in np.linspace(-.5, .5, 11)])) + shapes.OPT['EX']
def there(t): return ss(t, 36.6, 38.6)                                                   # the dust slowly comes out of the dark while the sun gets smaller, as if our eyes got used to the night; light and shadow together, so no star behind it goes out at once
def lamps(t):
    """how bright each star's light is: first only the one we leave lights the veils near it, then the towers behind come out of the dark"""
    w = .06 + .94 * ss(t, 38.1, 40.1); arm = shapes.OPT['S6E'] + (1 - shapes.OPT['S6E']) * ss(t, 42.1, 42.8); return [1.] + [w] * 5 + [w * arm, w]          # arm: the galaxy's arm lights the outside only once we are out there; further in it would fall through gaps on the fronts of the dark pillars and wash them out
END = 45.2                                                                              # after that nothing of the cloud is left
FRONT = 38.2                                                                            # before that no dust lies between the lens and the sun (the largest cover is .00001), so the front layer is written empty and not worked out: saves 2 s a picture in the preview and 10 in the final
def glow(t): return 1 - ss(t, 44.3, END)                                                # the glow sinks into the galaxy's own pink patch
def points(t):
    """stars: place, light, brightness, radius of the clear space round them"""
    D = path.distance("cloud", t); P = []
    for i, (p, b, c, l, s, k) in enumerate(shapes.stars()):
        d = np.linalg.norm(np.array(p) - [0, -D, 0]); P.append([*p, *c, k * 90. * (8 / (d + 3)) ** 1.3 * (ss(t, 42.2, 43.0) if i == 0 else 1) * glow(t), b])
    for p, c, k in shapes.SMALL: P.append([*p, *c, k * 90. * (8 / (np.linalg.norm(np.array(p) - [0, -D, 0]) + 3)) ** 1.3 * glow(t), .05])
    return P
def frame(g, t, W, H, spp, layer, fps, blur):
    im = g.draw(t, W, H, spp, layer, fps, blur, points(t), 2 ** -EXPOSURE(t), lamps(t), glow(t), shapes.OPT['SKY'] * 2 ** -EXPOSURE(t)); im[..., :3] *= 2 ** EXPOSURE(t); im *= there(t); return im
