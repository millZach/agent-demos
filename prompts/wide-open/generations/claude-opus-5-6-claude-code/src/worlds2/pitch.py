"""How the camera nods on my four ways (numbers only, runs on the laptop in a second): pitch and its change per frame around each gate."""
import math, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/worlds", H + "/src"]
import numpy as np, flight, way
NOW = {4: [(0, 0, 0), (0, 6, 0), (0, 12.2, 0)], 5: [(0, 0, 0), (0, 4.5, -.42), (0, 9, -1.15), (0, 13.3, -1.6)], 7: [(0, 0, 0), (0, 8, .1), (0, 16.8, .5)]}
sys.path.insert(0, H + "/worlds2")
from glide import glide
OLD, NOW = NOW, {4: NOW[4], 5: glide(13.3, 0, -1.6), 6: glide(15.2, 0, .2), 7: glide(16.8, 0, .5)}


def show(n, p):
    a, b = way.ENTER[n], way.ENTER[n + 1]; f = np.arange(math.ceil(a), math.ceil(b)); q = np.array([math.degrees(math.asin(flight.along(p, (0, 0, 0), way.gone(n, x) / way.length(n))[2, 1])) for x in f]); d = np.diff(q, prepend=0, append=0)
    print(f"world {n} way {flight.line(p, (0, 0, 0))[3]:.2f} m (wanted {way.length(n):.2f}); pitch every 3rd frame", np.round(q[::3], 1), " last 5", np.round(q[-5:], 2), f" fastest nod {np.abs(d).max():.2f} deg/frame, step at the gate {q[-1]:.2f}")


if __name__ == "__main__":
    for n in NOW:
        show(n, NOW[n])
