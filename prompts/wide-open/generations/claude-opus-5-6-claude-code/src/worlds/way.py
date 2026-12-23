"""When and how fast we fly, 41.5 to 53.7 s of our own clock (frames 2522 to 3222). No Blender in here. New slower timetable since 22 Dec, 17:50."""
import math
# we pass into world n at film frame ENTER[n] (always half way between two frames, so that no picture is taken half in one world and half in the next). ENTER[8] = the gold.
ENTER = {1: 2627.5, 2: 2732.5, 3: 2837.5, 4: 2942.5, 5: 3013.5, 6: 3083.5, 7: 3153.5, 8: 3222.5}
LENGTH = {1: 26.11, 2: 16.68, 3: 19.67, 4: 12.20, 5: 13.44, 6: 15.20, 7: 16.81}       # metres of way in each world, as they are built
FIRST, LAST = 10.0, 15.0                                    # metres a second as we enter world 1 and the gold


def _speeds():
    """The speed at each gate, so that all the lengths fit and speed AND its change run on without a jump through every gate (a cubic spline through the distances)."""
    n = 8; t = [ENTER[i] / 60 for i in range(1, 9)]; y = [0.0]
    for i in range(1, 8):
        y.append(y[-1] + LENGTH[i])
    h = [t[i + 1] - t[i] for i in range(7)]; a, b, c, r = [0.0] * n, [1.0] * n, [0.0] * n, [FIRST] + [0.0] * 6 + [LAST]
    for i in range(1, 7):
        a[i], b[i], c[i] = 1 / h[i - 1], 2 / h[i - 1] + 2 / h[i], 1 / h[i]; r[i] = 3 * ((y[i] - y[i - 1]) / h[i - 1] ** 2 + (y[i + 1] - y[i]) / h[i] ** 2)
    for i in range(1, n):
        k = a[i] / b[i - 1]; b[i] -= k * c[i - 1]; r[i] -= k * r[i - 1]
    m = [0.0] * n; m[-1] = r[-1] / b[-1]
    for i in range(n - 2, -1, -1):
        m[i] = (r[i] - c[i] * m[i + 1]) / b[i]
    return {i + 1: m[i] for i in range(n)}


SPEED = _speeds()                                           # metres a second at each gate


def length(n):
    """How long the way through world n is, in metres."""
    return LENGTH[n]


def gone(n, f):
    """Metres flown in world n at film frame f."""
    T = (ENTER[n + 1] - ENTER[n]) / 60; s = (f - ENTER[n]) / 60; u = s / T
    if u <= 0:
        return SPEED[n] * s
    if u >= 1:
        return LENGTH[n] + SPEED[n + 1] * (s - T)
    return (3 * u * u - 2 * u ** 3) * LENGTH[n] + ((u ** 3 - 2 * u * u + u) * SPEED[n] + (u ** 3 - u * u) * SPEED[n + 1]) * T


if __name__ == "__main__":
    for n in range(1, 9):
        print(n, ENTER[n], f"{ENTER[n] / 60:.2f} s", f"{SPEED[n]:.1f} m/s", f"{length(n):.1f} m" if n < 8 else "")
    v = [(gone(n, f + .5) - gone(n, f - .5)) * 60 for n in range(1, 8) for f in range(math.ceil(ENTER[n]) + 1, int(ENTER[n + 1]))]; print(f"speed {min(v):.1f} to {max(v):.1f} m/s")
