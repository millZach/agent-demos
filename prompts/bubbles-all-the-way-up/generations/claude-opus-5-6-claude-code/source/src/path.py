"""The film's clock and its one camera move. Pure numpy, no Blender. Everything reads its numbers from here, so a change of pace reaches every place by itself.

    python src/path.py            prints the table        python src/path.py plot   -> look/lead/path.png

Time t is in film seconds, 0 to 57.6, and goes round (57.6 = 0). The foam shot runs across the loop, so it may use t up to 63.
We back away all the time. zoom(t) = how many powers of ten the view has grown since t = 0, as the eye sees it. Real sizes only matter for the counter (size(t)): between two places
where nothing is recognisable the eye cannot check them, so the move never has to rush."""
import numpy as np
T, BPM = 57.6, 100.; BEAT = 60 / BPM

def _curve(knots, period=0., smooth=.30):
    """smooth monotone curve through (t, value). period = how much it grows in one film"""
    k = np.array(knots, float); n = 2; dt = 1 / 120.; g = np.arange(0, T, dt); a = np.concatenate([np.c_[k[:, 0] + i * T, k[:, 1] + i * period] for i in range(-n, n + 1)]); o = np.argsort(a[:, 0]); x, y = a[o].T
    h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); s = d[:-1] * d[1:] > 0; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; m[1:-1][s] = ((w1 + w2)[s] / (w1[s] / d[:-1][s] + w2[s] / d[1:][s]))          # monotone cubic (Fritsch-Carlson)
    i = np.clip(np.searchsorted(x, g, "right") - 1, 0, len(h) - 1); u = (g - x[i]) / h[i]; v = (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * h[i] * m[i] + (-2 * u ** 3 + 3 * u ** 2) * y[i + 1] + (u ** 3 - u ** 2) * h[i] * m[i + 1]
    if smooth:
        q = v - g / T * period; r = np.arange(-int(4 * smooth / dt), int(4 * smooth / dt) + 1); w = np.exp(-.5 * (r * dt / smooth) ** 2); w /= w.sum(); v = np.convolve(np.r_[q[-len(r):], q, q[:len(r)]], w, "same")[len(r):-len(r)] + g / T * period
    gg = np.r_[g, T]; vv = np.r_[v, v[0] + period]
    def f(t):
        t = np.asarray(t, float); c = np.floor(t / T); r = np.interp(t - c * T, gg, vv) + c * period; return float(r) if r.ndim == 0 else r
    return f

# ---------------------------------------------------------------- the move: powers of ten the view has grown
_Z = [(0, 0), (.6, .022), (1.2, .055), (1.9, .75), (2.6, 1.45), (3.1, 1.64), (3.65, 2.25), (4.2, 2.85), (4.8, 3.17), (5.4, 3.45), (6.0, 3.62), (6.6, 3.75), (7.6, 3.93), (8.4, 4.12), (9.0, 4.34), (9.6, 4.85), (10.2, 5.70), (10.8, 6.65), (11.4, 7.45), (12.0, 7.92),
      (12.6, 8.30), (13.2, 8.79), (13.8, 9.33), (14.4, 9.86), (15.0, 10.45), (15.6, 11.12), (16.2, 11.72), (16.8, 12.13), (17.4, 12.38), (18.0, 12.60), (18.6, 12.81), (19.2, 13.04), (20.0, 13.47), (20.8, 13.92), (21.6, 14.33), (22.4, 14.66), (23.2, 14.88), (24.0, 14.99), (24.8, 15.08), (25.6, 15.22), (26.4, 15.50),
      (27.2, 15.92), (28.0, 16.40), (28.8, 16.88), (29.6, 17.40), (30.4, 17.97), (31.2, 18.55), (32.0, 19.27), (32.8, 20.17), (33.6, 20.95), (34.2, 21.33), (34.8, 21.62), (35.4, 22.12), (36.0, 22.80), (36.6, 23.33), (37.2, 23.63), (38.0, 23.95), (38.6, 24.45), (39.2, 25.15), (39.8, 25.78), (40.4, 26.12), (41.2, 26.42),
      (42.0, 26.70), (42.8, 27.15), (43.6, 27.92), (44.4, 28.62), (45.2, 28.98), (46.0, 29.20), (46.8, 29.43), (47.6, 29.79), (48.4, 30.28), (49.2, 30.83), (50.0, 31.38), (50.8, 31.92), (51.6, 32.38), (52.4, 32.67), (53.2, 32.80), (54.0, 32.85), (55.2, 32.89), (56.4, 32.93)]
GROWTH = 32.97; zoom = _curve(_Z, GROWTH)
# ---------------------------------------------------------------- the real width of the view (powers of ten, metres): for the counter only
_E = [(4.8, -15), (6.6, -14.4), (8.4, -14), (9.0, -13.8), (12.0, -9.4), (13.2, -8.5), (14.4, -7.5), (15.6, -6.4), (16.8, -3.3), (19.2, -2.34), (20.4, -1.7), (24.0, -.39), (25.2, -.2), (28.8, 1.5), (31.2, 3.2), (34.2, 8.6), (37.2, 12.7), (41.2, 17.3), (46.0, 21.2), (50.0, 23.5), (52.8, 25.2), (57.55, 26)]
def size(t):
    """power of ten of the view, -35 to 26. Between 0 and 4.8 s we cross the gap nobody knows anything about"""
    t = t % T; x, y = np.array([(0., -35.), (1.2, -34.6)] + _E).T; return float(np.interp(t, x, y))
# ---------------------------------------------------------------- lens, roll, drift, focus, colour
lens = _curve([(0, 92), (2.4, 62), (4.8, 42), (6.6, 35), (15, 35), (30, 35), (44, 35), (47.6, 42), (50, 56), (52.8, 74), (55.2, 86)], 0, .5)                     # millimetres on a 36 mm wide sensor
_rate = _curve([(0, 7.), (15, 7.), (18, 4.2), (20, 2.4), (24, 2.2), (28, 2.6), (30.5, 5.), (33, 7.), (45, 7.2)], 0, .8); _g = np.arange(0, T, .01); _r = np.r_[0, np.cumsum(_rate(_g + .005)) * .01]; _r *= 360 / _r[-1]; _r -= np.interp(23.6, np.r_[_g, T], _r) + 4
def roll(t):
    """degrees the camera has turned about its own axis; exactly one full turn in the film, slowest with the girl, who is upright at 23.6 s"""
    c = np.floor(t / T); return float(np.interp(t - c * T, np.r_[_g, T], _r) + 360 * c)
def _env(t): u = np.clip((np.abs((t % T) - 22.2) - 7.4) / 3.2, 0, 1); return u * u * (3 - 2 * u)            # no drift in the ship's cabin (14.8 to 29.6 s): there the way out is VIEW
def drift(t):
    """(yaw, pitch) in degrees: the camera walks a little round the point it leaves, so that things look round"""
    e = _env(t); b = np.exp(-.5 * (((t % T) - 34.4) / 1.5) ** 2); return float(e * 10 * np.sin(2 * np.pi * t / 19.2 + .6)), float(e * 6 * np.sin(2 * np.pi * t / 28.8 + 2.1) + 14 * b * e)
aperture = _curve([(0, .54), (1.2, .45), (2.4, .12), (3.6, .08), (4.8, .06), (6.6, .05), (9, .045), (11, .03), (12, .035), (13.2, .06), (14.1, .052), (14.62, .0012), (15.6, .0008), (17.2, .0004), (19.4, .0004), (20.2, .03), (20.8, .085), (21.4, .085), (22.2, .047), (22.8, .034), (23.2, .0317), (23.6, .030), (24, .0275), (24.4, .0247), (24.8, .022), (25.2, .0191), (25.6, .0144), (26, .0087), (26.5, .0041), (27, .0019), (28, .0005), (30, .0002), (49, .0002), (51, .01), (52.8, .06), (54, .2), (56, .45)], 0, .2)
# from 14.95 to 19.2 s the lens is closed: the storm in field and the mirrored planet in room must be equally sharp while one goes over into the other
# aperture = width of the lens opening / width of the view. .5 = extreme close-up, .01 = a person at arm's length, 0 = enormous. Blur of a thing at depth z when D is in focus: aperture * |z - D| / z of the picture's width
warm = _curve([(0, 5000), (4.8, 5400), (8.4, 6500), (19.4, 6500), (22.4, 5700), (25, 5700), (27.5, 6500), (50, 6500), (53, 5000)], 0, .4)                        # white balance, kelvin (6500 = none)
tint = _curve([(0, 6), (4.8, 3), (8.4, 10), (19.4, 10), (22.4, 3), (25, 3), (27.5, 10), (50, 10), (53, 5)], 0, .4)                                              # (6500, 10 = none in Blender)
crisp = _curve([(0, 1), (3, 1), (5.4, 0), (50, 0), (53, 1)], 0, .4)                                                                                            # 0 = AgX Medium High Contrast, 1 = AgX High Contrast

# ---------------------------------------------------------------- the places: when they are drawn (with overlap), and how wide the view is in their own units at one moment
#          from, to, (moment, width of the view then), what one unit is
PLACES = {"foam": (48.6, 61.6, (57.6, .0243), "metre, as if it were real soap suds"), "nest": (58.2, 63.8, (60.7, 1.), "the view at 3.1 s"), "core": (3.45, 11.4, (6.6, 4.4), "radius of a proton"), "field": (9.4, 16.8, (12.0, 4.0), "0.1 nanometre"), "room": (15.0, 33.9, (19.2, .0046), "metre"), "sky": (27.0, 43.2, (30.0, 1.), "nothing: the stars are endlessly far away"),
          "ring": (27.6, 37.0, (34.2, 7.0), "radius of the giant planet"), "star": (34.0, 43.0, (37.2, 10.), "a tenth of the view at 37.2 s"), "cloud": (36.6, 47.6, (41.2, 10.), "a tenth of the view at 41.2 s"), "galaxy": (42.0, 51.4, (46.0, 3.0), "radius of our galaxy")}
TURN = {"foam": -208., "nest": -208.}                                         # a place may be turned as a whole about the line of sight (degrees), so that it stands well in the picture. The roll itself goes on without a jump
# ---------------------------------------------------------------- in space (ring, star): the frame of every place, camera on -y, z up, before the roll
SUN = (.8375, -.4725, .2745)                                   # points to the sun: the same light that falls on the ship
GIANT = (-1.39, -1.435, -.452)                                 # middle of the giant planet, seen from the ship, in radii of the planet (place ring)
POLE = (-.172, -.140, .975)                                    # its axis: we look at the sunlit side of the ring, first at 9 degrees, at 34.2 s at 22 degrees. The sun stands 11 degrees above the ring
def lens_of(place, t):
    """the lens of a place. Only the soap film (room, before 19.2 s) differs: a ball mirrors the planet at the same size from every near distance, so if we came closer only the storms would change their size and nobody would
    believe in a planet. There the camera stays 4.5 mm away and really zooms out, and planet and storms shrink together"""
    if place == "room" and t < 21.5: x = np.log(.0046 / width("room", t)); x = np.logaddexp(0, 2.5 * x) / 2.5; m = np.log(30000 / 35.); x = m - np.logaddexp(0, (m - x) * 6) / 6; return lens(t) * float(np.exp(x))      # soft on both ends: no brake can be felt
    return lens(t)
def width(place, t): m, w = PLACES[place][2]; return w * 10 ** (zoom(t) - zoom(m))
def distance(place, t): return lens_of(place, t) / 36 * width(place, t)

if __name__ == "__main__":
    import sys
    t = np.arange(0, T, .6); v = (zoom(t + .05) - zoom(t - .05)) / .1
    print("   t   zoom  speed  size  lens  roll   yaw pitch aperture   K   in view (place: width in its own units)")
    for a, b in zip(t, v): print(f"{a:5.1f} {zoom(a):6.2f} {b:5.2f} {size(a):6.1f} {lens(a):5.0f} {roll(a):6.0f} {drift(a)[0]:5.1f} {drift(a)[1]:5.1f} {aperture(a):7.4f} {warm(a):6.0f}   " + "  ".join(f"{p}: {width(p, c):.3g}" for p, (x, y, *_) in PLACES.items() for c in (a, a + T) if x <= c <= y))
    if "plot" in sys.argv:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        x = np.arange(0, T, .02); f, ax = plt.subplots(3, 1, figsize=(16, 9), sharex=True); ax[0].plot(x, zoom(x)); ax[0].set_ylabel("powers of ten"); ax[1].plot(x, np.gradient(zoom(x), .02)); ax[1].set_ylabel("speed, powers of ten a second"); ax[2].plot(x, [roll(q) for q in x], label="roll"); ax[2].plot(x, [drift(q)[0] * 10 for q in x], label="yaw x10"); ax[2].plot(x, [drift(q)[1] * 10 for q in x], label="pitch x10"); ax[2].legend()
        for a in ax:
            for i, (p, (u, w, *_)) in enumerate(PLACES.items()): a.axvspan(u % T if u < T else 0, min(w, T), alpha=.10, color=f"C{i}")
            for b in (4.8, 8.4, 12, 15.6, 20.4, 25.2, 30, 34.8, 38.4, 43.2, 48, 52.8): a.axvline(b, lw=.5, color="k")
        plt.tight_layout(); plt.savefig("look/lead/path.png", dpi=80)
