"""The take as numbers. Plain numpy. TAKE.md tells the same story in words. Kept by the take builder (take/).
Everyone may read:  eye(t) -> place, yaw (right is +), tilt (down is +);  runner_images(t, eye);  RUNNER, GAP, STAND, POOL_EDGE ...
The finished movement (head bob, glances, breathing) is made from these numbers by take/path.py, and eye(t) gives that when it is there."""
import math, os, pathlib, sys
import numpy as np
FPS = int(os.environ.get("SL_FPS", 30)); FRAMES = 25 * FPS          # pictures a second: 30, or 60 with --fps 60, see take/sections.py
EYE_UP = 2.8                                      # eye above the ground we stand on, at rest
# ------------------------------------------------------------ where we go (x, y): ledge, down the gap, between the giants, stand, over the torn clay, pool rim
GAP = [(0.6, 6.6, 0.0), (.9, 8.0, -2.2), (1.1, 9.4, -4.6), (1.2, 10.5, -6.0)]
TREADS = [(.80, 7.10, -.99), (.78, 7.74, -1.47), (1.06, 8.33, -2.64), (.98, 8.98, -4.00), (1.23, 9.60, -5.19), (1.12, 10.49, -5.71), (3.340, 29.474, -6.460), (3.040, 29.430, -6.460)]      # where the feet come down in the real gap (walk/, 22 December, 15:13)
STAND = (.3, 18.25)
WAY = [(0, 0), (.10, 2.2), (.38, 4.6), (.62, 6.6), (.92, 8.0), (1.12, 9.4), (1.20, 10.5), (.92, 12.8), (.48, 15.8), STAND, (.55, 20.6), (1.45, 24.2), (2.50, 27.1), (3.04, 28.7), (3.10, 29.45)]
# ------------------------------------------------------------ when (seconds of film)
BEATS = dict(go=5.8, edge=8.35, foot=10.4, stop=13.3, go2=16.1, rim=20.6, lean=21.7, touch=24.25)
PACE_A = [(-12, 0), (5.45, 0, 0), (7.15, 3.35, 0), (7.55, 3.35, 0), (8.75, 3.071, 0), (9.75, 3.071, 0), (10.95, 3.35, 0), (12.0, 3.35, 0), (13.6, 0, 0), (26, 0)]      # speed of the head along its way, downhill too, metres a second: never as fast as light. Every change is spread evenly to both sides of the old one, so after it we stand where we always stood
PACE_B = [(-12, 0), (15.85, 0, 0), (17.35, 3.45, 0), (19.05, 3.45, 0), (20.85, 0, 0), (26, 0)]
# where the feet come down: (metres along the way, x, y), right foot first. The gap, the plants and the prints were made for these places, so they are written down and do not move when a time changes
FEET = [(1.213, .173, 2.066), (2.739, .170, 3.599), (4.266, .520, 5.093), (5.781, .510, 6.430), (6.797, .800, 7.100), (7.409, .780, 7.740), (8.042, 1.060, 8.330), (8.679, .980, 8.980), (9.299, 1.230, 9.600), (9.993, 1.120, 10.490), (11.148, 1.126, 11.915), (12.659, .749, 13.396), (14.177, .683, 14.915), (15.688, .329, 16.395), (17.199, .381, 18.166), (18.394, .174, 18.117),
        (19.615, .582, 20.316), (21.165, .743, 21.869), (22.714, 1.287, 23.328), (24.261, 1.571, 24.850), (25.801, 2.267, 26.249), (27.348, 2.644, 27.756), (28.879, 3.340, 29.474), (30.003, 3.040, 29.430)]
HAND = dict(start=.55, up=2.0, down=5.45, gone=6.35); GIANT_LIFT = (-.5, 3.3)            # as seen by us: already moving in the first frame
RUNNER = dict(y=24.0, v=12.0, passes=14.0, x=.3, first_seen=15.42); SCAR_WIDE = 2.2
WATER = -6.5; TOUCH = BEATS["touch"]
RIM_HANDS = dict(R=(3.625, 30.37, -6.385), L=(2.755, 30.37, -6.385))                   # where the hands rest at the pool: on the two slabs of the released rim (22 Dec, 14:46); hand/arms.py puts them there
# ------------------------------------------------------------ curves: (time, value) or (time, value, speed), smooth in between
HEIGHT = [(-12, 2.8), (5.9, 2.8), (6.9, 2.75), (8.0, 2.66), (8.7, 2.48), (10.0, 2.46), (10.9, 2.70), (13.0, 2.76), (16.4, 2.79), (17.4, 2.75), (19.5, 2.70), (20.9, 2.02), (21.7, 1.86, -.30), (22.6, .72, -1.05), (23.2, .20, -.62), (23.75, -.04, -.42), (24.25, -.365, 0), (24.62, -.33, 0), (25.05, -.345, 0), (26, -.34)]
LAST_LEAN = [(21.3, 1.9421, -.12), (21.6143, 1.834), (21.9287, 1.5931), (22.243, 1.2589), (22.5573, .8794), (22.8717, .5022), (23.186, .1709), (23.371, .0139), (23.557, -.1094), (23.743, -.2077), (23.929, -.2839), (24.114, -.3382), (24.30, -.365), (24.62, -.352), (25.2, -.354, 0)]      # (time, height), from 21.3 on instead of HEIGHT: one single even movement down on the knees and to the water, like letting oneself sink with held breath. The face in the water comes nearer evenly and comes to rest softly. Before, we dropped on the knees at 1.8 m/s, hung at half a metre and then fell to the water in a quarter of a second, the hardest jolt of the whole film (found with take/kneel_fit.py and take/plunge_fit.py)
LEAN = [(-12, 0), (19.7, 0), (20.9, .42), (21.7, .66), (22.8, 1.06), (23.6, 1.17), (24.25, 1.22), (26, 1.22)]
ROLL = [(-12, 0), (.8, 0), (2.4, .8), (4.4, .8), (6.0, 0), (12.7, 0), (14.0, 1.2), (15.2, .6), (16.6, 0), (20.6, 0), (21.85, 0), (22.75, -8.5), (22.95, -8.5), (23.95, 0), (26, 0)]
DODGE = (8.10, 9.20, 9.48, 10.80, -.27, -.13, -2.0)      # the corner of the slab in the gap: our head leans away from it, so slowly that nobody notices, and comes back. (starts, is there, starts back, upright again; metres to the right, metres ahead, degrees of roll)
FOCUS = [(-12, 19.0), (1.95, 19.0), (2.75, 1.05), (3.20, 1.05), (4.05, 5.6), (5.10, 5.6), (6.40, 14.0), (7.9, 9.0), (9.6, 9.0), (11.6, 12.0), (12.8, 10.0), (14.0, 6.0), (16.2, 6.5), (17.6, 12.0), (19.0, 7.0), (20.3, 4.0)]      # metres the eye is focused at; from 20.3 to 21.4 it goes over to the image in the water
DARK = (20.6, 24.1)                                                                    # the eye gets used to the dark water: exposure rises once, between these times. At 22.35 half of it is done: a dark figure with glowing ears, then the face comes up out of the dark while we lean in
HAND_AT = (.76, .72, 2.46)                                                             # the raised wrist in the body's own space, metres
HAND_UP = [(-12, 0), (HAND["start"], 0), (HAND["up"], 1.0), (HAND["down"], 1.0), (HAND["gone"], 0), (26, 0)]
HAND_TURN = [(-12, 0), (2.35, 0), (2.95, .42), (3.55, 0), (26, 0)]
HAND_CURL = [(-12, .45), (1.3, .45), (2.2, .04), (4.15, .04), (4.50, .95), (5.10, .95), (5.45, .30), (26, .30)]      # shuts to a fist while the shadow still shows an open hand
HALO = [(-12, .92), (.4, .92), (1.0, 1.0), (5.9, 1.0), (7.9, .25), (10.6, .20), (13.0, .35), (13.35, 1.05), (16.6, 1.0), (17.6, .55), (19.8, .45), (21.0, .6), (21.7, 1.05), (26, 1.0)]
HALO_R = [(-12, 0), (1.2, 0), (2.0, -.72), (5.6, -.72), (6.4, 0), (26, 0)]      # the ear beside the raised hand folds back, so that its shadow leaves the shadow of the hand alone
# ------------------------------------------------------------ where the eyes look: start, seconds the turn takes, then ("a", yaw, tilt), ("p", x, y, z), ("r", degrees the runner stands right of the middle, tilt) or ("w",) the place that wanders ahead of us.
# the director, 22 December: fluid and smooth, never knee-jerk. So few turns, each with a reason, each slow in and slow out alike, none too far and back; the next may begin while the last one runs out.
GAZE = [(-12, 1, "a", -1.5, 10.2),            # the hero lifts its head
        (.75, 1.70, "a", 14.5, 15.0),         # our own hand comes up on the right: we turn to it
        (2.35, 1.90, "a", 16.8, 19.8),        # and slowly down to its shadow, which lifts its arm only now
        (4.90, 1.65, "w"),                    # we set off and look where we go; from here the gaze wanders ahead of us, down into the gap, up again under the giants
        (12.45, 1.55, "p", -.5, 23.1, -6.0),  # the ground trembles and the plants snap shut: we stop and look down
        (13.45, 2.20, "a", 42.0, 13.5),       # the director, 23 December: no animal that tears in two. Something gallops past in front of us, unseen: the ears have it first, the eyes follow its sound to the right and wait there. Its light comes 1.4 s late, out of the point 19.5 degrees left of straight ahead (asin(4 / 12)), and splits there, by the rule: that point and the image that runs backwards lie outside the picture now. What we see is the one that runs on: it comes in from the left, whole
        (16.45, 1.80, "w"),                   # it outruns them, and they come back to the way, to the pool
        (18.80, 3.80, "a", 2.0, 85.5)]        # one long look down into the water, until our own face is under us
AHEAD = [(4.0, 1.6, 27.0, -5.0), (6.6, 1.5, 26.0, -5.0), (8.4, 1.0, 19.6, -5.6), (9.6, .5, 22.0, -5.0), (10.8, -.4, 28.0, -4.6), (12.4, -1.2, 32.0, -4.9), (16.0, 2.4, 34.0, -6.2), (17.6, 2.6, 34.0, -6.2), (19.2, 3.3, 34.0, -6.5), (22.0, 3.2, 33.0, -6.5)]      # (time, place): what we walk towards and look at
def runner_images(t, eye_pos, z=-5.0):
    """The two moments (its own time) at which the runner's light reaches the eye now. Empty before it can be seen."""
    y, v, tp, x0 = RUNNER["y"], RUNNER["v"], RUNNER["passes"], RUNNER["x"]; ex, ey, ez = eye_pos; c = 4.0; b = (y - ey) ** 2 + (z - ez) ** 2; A = v * v - c * c; X = x0 - ex - v * tp; B = 2 * (v * X + c * c * t); C = X * X + b - c * c * t * t; D = B * B - 4 * A * C
    if D < 0: return []
    r = [(-B - math.sqrt(D)) / (2 * A), (-B + math.sqrt(D)) / (2 * A)]; return [q for q in r if q <= t]
def _rough(t):
    k = lambda K: float(np.interp(t, [q[0] for q in K], [q[1] for q in K])); B = BEATS; s = np.interp(t, [B["go"], B["edge"], B["foot"], B["stop"], B["go2"], B["rim"]], [0, 6.65, 10.6, 18.75, 18.75, 29.9]); P = np.array(WAY, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; x, y = np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1]); g = np.interp(y, [q[1] for q in GAP], [q[2] for q in GAP]); return np.array([x, y + k(LEAN), g + k(HEIGHT)]), 0.0, float(np.interp(t, [0, 6, 8.2, 9.8, 13, 19, 21, 25], [10.5, 12, 24, 14, 9, 14, 84, 86]))
_path = None
def eye(t):
    """Where the eyes are, how far they look to the right and down, at film time t."""
    global _path
    if _path is None:
        f = pathlib.Path(__file__).resolve().parent.parent / "take"
        try: sys.path.append(str(f)); import path as _path
        except ImportError: _path = False
    if not _path or not hasattr(_path, "eye"): return _rough(t)
    p, y, a, _ = _path.eye(t); return p, y, a
if __name__ == "__main__":
    for t in (14.5, 15.0, 15.3, 15.35, 15.4, 15.6, 16.0, 16.5): p, _, _ = eye(t); print(t, [round(RUNNER["x"] + 12 * (q - RUNNER["passes"]), 2) for q in runner_images(t, p)])
