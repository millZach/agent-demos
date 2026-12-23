"""The skeleton of a hand and arm, numpy only (used by the sculptor, the grip solver and Blender alike).

Everything is worked out for a RIGHT hand; a left hand is the mirror image (M = diag(-1, 1, 1)).
Hand frame: origin in the middle of the wrist, +y to the fingertips, +z out of the back of the hand, so the thumb is on the -x side.
Every bone frame: y along the bone, z out of its back (nail side), x across. Bending a joint by +a degrees turns y towards -z (towards the palm).
Lengths in metres. A pose is a dict: joint name -> (flex, spread, twist) in degrees."""
import math
import numpy as np

BONES = ["upper", "fore", "fore2", "hand",
         "mc1", "pp1", "dp1",
         "mc2", "pp2", "mp2", "dp2", "mc3", "pp3", "mp3", "dp3", "mc4", "pp4", "mp4", "dp4", "mc5", "pp5", "mp5", "dp5"]
PARENT = {"upper": None, "fore": "upper", "fore2": "fore", "hand": "fore2", "mc1": "hand", "pp1": "mc1", "dp1": "pp1"}
for _k in "2345":
    PARENT.update({f"mc{_k}": "hand", f"pp{_k}": f"mc{_k}", f"mp{_k}": f"pp{_k}", f"dp{_k}": f"mp{_k}"})
UPPER, FORE = .290, .250
MIR = np.diag([-1.0, 1.0, 1.0, 1.0])

# wrist-frame places in mm: root of the metacarpal, knuckle, roll of its back towards +x, phalanx lengths (last one to the skin of the tip)
RAYS = {
    2: dict(base=(-16, 26, 2.5), head=(-26.5, 90, 2.5), roll=-7, l=(40.5, 23.5, 21.0), w=.965),
    3: dict(base=(-4, 28, 4.5), head=(-6, 93, 4.5), roll=0, l=(44.5, 28.0, 22.0), w=.98),
    4: dict(base=(7, 26, 3.5), head=(13.5, 88, 2.5), roll=8, l=(41.0, 26.3, 21.5), w=.925),
    5: dict(base=(17, 23, 1), head=(30.5, 79, -2.5), roll=19, l=(32.5, 19.0, 19.5), w=.82),
}
THUMB = dict(base=(-19, 17, -8), dir=(-.60, .72, -.33), back=(-.74, -.28, .62), l=(45.0, 32.0, 27.0), w=1.0)

# the pose it is sculpted in: half curled, so that no joint ever has to bend far from its sculpted shape
REST = {"mc1": (0, 0, 0), "pp1": (12, 0, 0), "dp1": (14, 0, 0),
        "mc2": (0, 0, 0), "pp2": (18, 7, 0), "mp2": (32, 0, 0), "dp2": (16, 0, 0),
        "mc3": (0, 0, 0), "pp3": (20, 0, 0), "mp3": (34, 0, 0), "dp3": (17, 0, 0),
        "mc4": (0, 0, 0), "pp4": (21, -5, 0), "mp4": (35, 0, 0), "dp4": (17, 0, 0),
        "mc5": (0, 0, 0), "pp5": (20, -12, 0), "mp5": (33, 0, 0), "dp5": (16, 0, 0)}


def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); x, y, z = unit(axis)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def frame(y, z):
    """3x3 with columns x, y, z: y kept, z as near as possible."""
    y = unit(y); z = np.asarray(z, float); z = unit(z - y * np.dot(y, z)); return np.stack([np.cross(y, z), y, z], 1)


def joint(flex=0, spread=0, twist=0):
    """spread + = towards the thumb side."""
    return rot((0, 0, 1), spread) @ rot((1, 0, 0), -flex) @ rot((0, 1, 0), twist)


def mat(r, p):
    m = np.eye(4); m[:3, :3] = r; m[:3, 3] = p; return m


class Hand:
    """size: scale of all lengths, girth: scale of thickness on top (only the sculptor needs it)."""

    def __init__(s, size=1.0, girth=1.0):
        s.size, s.girth = size, girth; k = size * 1e-3; s.mount = {}; s.length = {"upper": UPPER, "fore": FORE * .5, "fore2": FORE * .5, "hand": .028 * size}
        t = THUMB; s.mount["mc1"] = mat(frame(t["dir"], t["back"]), np.array(t["base"]) * k); s.length.update(mc1=t["l"][0] * k, pp1=t["l"][1] * k, dp1=t["l"][2] * k)
        s.mount["pp1"] = mat(np.eye(3), (0, s.length["mc1"], 0)); s.mount["dp1"] = mat(np.eye(3), (0, s.length["pp1"], 0))
        for i, r in RAYS.items():
            a, b = np.array(r["base"], float), np.array(r["head"], float); q = math.radians(r["roll"])
            s.mount[f"mc{i}"] = mat(frame(b - a, (math.sin(q), 0, math.cos(q))), a * k); s.length[f"mc{i}"] = np.linalg.norm(b - a) * k
            # fingers point along the hand, not along their own slightly fanned metacarpal
            m = s.mount[f"mc{i}"][:3, :3]; fan = math.degrees(math.atan2((b - a)[0], (b - a)[1]))
            s.mount[f"pp{i}"] = mat(rot((0, 0, 1), fan * .75), (0, s.length[f"mc{i}"], 0))
            for j, n in enumerate(("pp", "mp", "dp")):
                s.length[f"{n}{i}"] = r["l"][j] * k
            s.mount[f"mp{i}"] = mat(np.eye(3), (0, s.length[f"pp{i}"], 0)); s.mount[f"dp{i}"] = mat(np.eye(3), (0, s.length[f"mp{i}"], 0))

    def fingers(s, pose, hand=np.eye(4)):
        """World frame of the hand and all finger bones (right hand)."""
        out = {"hand": hand}
        for b in BONES[4:]:
            out[b] = out[PARENT[b]] @ s.mount[b] @ mat(joint(*pose.get(b, REST[b])), (0, 0, 0))
        return out

    def rest(s):
        """Rest frame of every bone in the hand frame, arm straight behind the hand."""
        out = s.fingers(REST); out["fore2"] = mat(np.eye(3), (0, -FORE * .5, 0)); out["fore"] = mat(np.eye(3), (0, -FORE, 0)); out["upper"] = mat(np.eye(3), (0, -FORE - UPPER, 0))
        return out

    def arm(s, hand, shoulder, pole=(.55, -.35, -.75), slack=.985):
        """Two-bone arm from the shoulder to the wrist of `hand` (right side). If the hand is too far, the shoulder comes along.
        The turn of the hand about the forearm is spread along the forearm, as the radius does."""
        w = hand[:3, 3]; sh = np.asarray(shoulder, float); d = w - sh; n = np.linalg.norm(d); reach = (UPPER + FORE) * slack
        if n > reach:
            sh = w - d / n * reach; d = w - sh; n = reach
        n = max(n, .12); e = d / n; a = (UPPER ** 2 - FORE ** 2 + n * n) / (2 * n); h = math.sqrt(max(UPPER ** 2 - a * a, 1e-6))
        p = np.asarray(pole, float); p = unit(p - e * np.dot(p, e)); el = sh + e * a + p * h
        fy = unit(w - el); uy = unit(el - sh); side = unit(np.cross(uy, fy)) if np.linalg.norm(np.cross(uy, fy)) > 1e-3 else hand[:3, 0]
        up = mat(frame(uy, np.cross(side, uy)), sh); r0 = frame(fy, np.cross(side, fy))
        # turn of the hand's back about the forearm, measured from r0
        z = hand[:3, 2] - fy * np.dot(hand[:3, 2], fy); x = hand[:3, 0] - fy * np.dot(hand[:3, 0], fy)
        z = unit(z + np.cross(x, fy) * 1.0)
        turn = math.degrees(math.atan2(np.dot(z, r0[:, 0]), np.dot(z, r0[:, 2])))
        turn = turn + 360 if turn < -90 else turn                       # 0 palm down, 90 thumb up (no twist in the skin), 170 palm up
        f1 = mat(r0 @ rot((0, 1, 0), 85 + (turn - 85) * .30), el); f2 = mat(r0 @ rot((0, 1, 0), 85 + (turn - 85) * .82), el + fy * FORE * .5)
        return {"upper": up, "fore": f1, "fore2": f2}, turn

    def all(s, hand, pose, shoulder, pole=(.55, -.35, -.75)):
        a, _ = s.arm(hand, shoulder, pole); a.update(s.fingers(pose, hand)); return a


def mirror(m):
    return MIR @ m @ MIR


def quat(r):
    """w, x, y, z of a rotation matrix."""
    t = np.trace(r[:3, :3]); m = r
    if t > 0:
        q = math.sqrt(t + 1) * 2; v = (.25 * q, (m[2, 1] - m[1, 2]) / q, (m[0, 2] - m[2, 0]) / q, (m[1, 0] - m[0, 1]) / q)
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        q = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; v = ((m[2, 1] - m[1, 2]) / q, .25 * q, (m[0, 1] + m[1, 0]) / q, (m[0, 2] + m[2, 0]) / q)
    elif m[1, 1] > m[2, 2]:
        q = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; v = ((m[0, 2] - m[2, 0]) / q, (m[0, 1] + m[1, 0]) / q, .25 * q, (m[1, 2] + m[2, 1]) / q)
    else:
        q = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; v = ((m[1, 0] - m[0, 1]) / q, (m[0, 2] + m[2, 0]) / q, (m[1, 2] + m[2, 1]) / q, .25 * q)
    v = np.array(v); return v / np.linalg.norm(v)


def unquat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, k):
    d = np.dot(a, b)
    if d < 0:
        b, d = -b, -d
    if d > .9995:
        q = a + (b - a) * k; return q / np.linalg.norm(q)
    w = math.acos(d); return (math.sin((1 - k) * w) * a + math.sin(k * w) * b) / math.sin(w)


def blend(a, b, k):
    """Between two 4x4 frames."""
    return mat(unquat(slerp(quat(a), quat(b), k)), a[:3, 3] * (1 - k) + b[:3, 3] * k)


def mix(a, b, k):
    """Between two poses."""
    return {j: tuple(np.array(a.get(j, REST[j]), float) * (1 - k) + np.array(b.get(j, REST[j]), float) * k) for j in REST}
