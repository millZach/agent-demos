"""The camera of place "foam" in the foam's own frame (galaxy/draw.py uses this file too: ORIGIN, TO_PLACE, width, aperture) (metres, the frame of still 1), pure numpy: used by the grain drawing and by Blender.
At 57.6 s the picture is still 1. So the foam's frame hangs on the path like this: camera(path, 57.6) = camera of still 1, and the point the film backs away from is the point still 1 is focused on.
  M, D, k = foam_camera(t)      M = 4x4 camera matrix (right, up, back, place), D = distance of the sharp point, k = scale: metres of the film per metre of still 1's foam"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import path
def R(a, x):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); m = np.eye(4)
    if x == "X": m[1:3, 1:3] = (c, -s), (s, c)
    elif x == "Y": m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    else: m[:2, :2] = (c, -s), (s, c)
    return m
def T(v): m = np.eye(4); m[:3, 3] = v; return m
def place_camera(t, place="foam"):
    """the same as stage.camera_matrix"""
    y, p = path.drift(t); return R(path.TURN.get(place, 0.), "Y") @ R(y, "Z") @ R(-p, "X") @ T((0, -path.distance(place, t), 0)) @ R(90, "X") @ R(path.roll(t), "Z")
def track(d):
    """rotation whose -z looks along d, y up (Blender's to_track_quat("-Z", "Y"))"""
    z = -np.asarray(d, float) / np.linalg.norm(d); x = np.cross((0, 0, 1.), z); x /= np.linalg.norm(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, np.cross(z, x), z; return m
# ---------------------------------------------------------------- still 1: views=-5,1.5,62,92,7,1.4,.14,-.05,6
_x, _z, _d, LENS1, F1, _fo, _side, _down, _roll = -5., 1.5, 62., 92., 7., 1.4, .14, -.05, 6.; MM = 1e-3
AT = np.array((_x + _side * _d, -_d, _z + _down * _d)) * MM; _look = np.array((_x, 5., _z)) * MM; STILL = T(AT) @ track(_look - AT) @ R(_roll, "Z"); FOCUS = float((np.array((_x, _fo, _z)) * MM - AT) @ ((_look - AT) / np.linalg.norm(_look - AT)))
T0 = 57.6; SCALE = path.distance("foam", T0) / FOCUS                                             # metres of the path per metre of the foam
S_ = np.diag((SCALE, SCALE, SCALE, 1.)); TO_PLACE = place_camera(T0) @ S_ @ np.linalg.inv(STILL); FROM_PLACE = np.linalg.inv(TO_PLACE); POINT1 = FROM_PLACE[:3, 3]          # POINT1 = the sharp point of still 1
ORIGIN = HOME = np.array((-4.639, .390, .566)) * MM                                               # the point we back away from until 51 s: the corner of the foam nearest to the line of sight (web/nodes.py), the knot of the web that stays in the middle
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "foam"))
from plan import grown                                                                          # how large the whole foam is at t, 1 at 57.6 s (foam/plan.py)
CENTRE = np.linalg.inv(place_camera(T0) @ np.linalg.inv(STILL))[:3, 3]                            # the point the place foam backs away from (the same as in foam/move.py)
BEHIND = 2.7e-3                                                                                  # foam is sharp this far behind that point (foam/place.py)
def pull(t):
    """1 = we back away from the knot, 0 = from the point of the place foam. The change is a slow drift of the camera, done before foam takes over at 54.6 s"""
    u = min(max((t - 51.0) / 3.5, 0.), 1.); return 1 - u * u * u * (u * (6 * u - 15) + 10)
def scale(t):
    """size of the foam in the film against still 1: until 52 s fixed (galaxy counts on it), from 54.6 s on exactly as foam/plan.py lets it grow. A foam that only grows is the same picture as a camera that stands nearer"""
    u = min(max((t - 52.0) / 2.6, 0.), 1.); return SCALE + (grown(t) - SCALE) * u * u * (3 - 2 * u)
def foam_camera(t):
    """-> camera matrix, distance of the sharp point, scale. For a foam that stands still as in still 1"""
    M = FROM_PLACE @ place_camera(t); M[:3, :3] /= np.linalg.norm(M[:3, 0]); k = scale(t); q = pull(t); D = path.distance("foam", t) / k; M[:3, 3] = CENTRE + q * (HOME - CENTRE) + M[:3, 2] * D; return M, D + (1 - q) * BEHIND / k, k
REST, JOIN = 54.0, 54.6
def moment(t):
    """which moment of the moving foam is shown at t. From JOIN on the real one. Before REST it stands (at 54.3): nobody can see its small swelling while the camera flies back and the front passes, and a foam that stands costs nothing to draw. In between it wakes up without a jerk"""
    if t >= JOIN: return float(t)
    u = max(t - REST, 0.) / (JOIN - REST); return JOIN - (JOIN - REST) * (.5 - u * u * u + .5 * u ** 4)
def width(t): return path.width("foam", t) / scale(t)
def aperture(t):
    """the lens of the film, with two changes that are both over before foam takes over at 54.6 s: closed longer (until the skin shines the universe is sharp all the way), then open earlier, to .27, because wet foam seen with a small opening looks hard and dirty (look/web/r2a.jpg), while still 1 is soft in front and behind"""
    s = lambda a, b: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0.), 1.)); a = path.aperture(t); return a * (.06 + .94 * s(51.7, 53.0)) + s(52.5, 53.7) * (1 - s(54.1, 54.6)) * max(.27 - a, 0.)
if __name__ == "__main__":
    np.set_printoptions(precision=4, suppress=True)
    print("scale", SCALE, "focus mm", FOCUS * 1e3, "sharp point of still 1, mm", POINT1 * 1e3); M, D, k = foam_camera(57.6); print("difference to still 1:", np.abs(M - STILL).max(), "width mm", width(57.6) * 1e3, "of", FOCUS * 36 / 92 * 1e3); print("turn between frames of place and foam:\n", TO_PLACE[:3, :3] / SCALE)
