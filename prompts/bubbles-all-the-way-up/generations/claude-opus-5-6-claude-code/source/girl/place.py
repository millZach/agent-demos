"""Where the head stands in the cabin. numpy only, so that hair, cloth and Blender all use the same place.
Head space: x = her right, y = where she looks, z = up, units of shape.SCALE mm, origin between the eyes. World: metres, she looks towards -y, her right is -x."""
import math
import numpy as np
import dims as shape

TILT, NOD, TURN = 8.0, 7.0, 8.5               # degrees: crown towards +x, face down, face towards +x (the camera)
LIPS = np.array([0, .082, 0])


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def matrix():
    """4x4: head space (units) -> world (m)"""
    B = np.diag([-1., -1., 1.])                                   # her right is -x, forward is -y
    R = rot("y", TILT) @ rot("z", TURN) @ rot("x", NOD) @ B            # nod: rotation about +x brings -y (the face) down
    S = shape.SCALE * 1e-3; m = np.eye(4); m[:3, :3] = R * S; lips = np.array([0, shape.LY, shape.LZ]); m[:3, 3] = LIPS - m[:3, :3] @ lips; return m


def world(P):
    m = matrix(); return np.asarray(P, float) @ m[:3, :3].T + m[:3, 3]


def back(P):
    m = np.linalg.inv(matrix()); return np.asarray(P, float) @ m[:3, :3].T + m[:3, 3]


if __name__ == "__main__":
    print("right eye", world([shape.EX, 0, 0]), "left eye", world([-shape.EX, 0, 0]), "crown", world([0, -70, 114]), "chin", world([0, 5, -91]), "neck", world([0, -80, -150]))
