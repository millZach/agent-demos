"""Lines of the pangolin's body, shared by the builder (plain python) and the room (Blender)."""
import numpy as np


def _rot(axis, deg):
    a = np.radians(deg)
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, c + y*y*C, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])


Y = 1.55
# from the brow over the ball of the body into the tail that lies round it on the floor
SPINE = np.array([(-.10, Y - .02, .150), (-.30, Y, .270), (-.58, Y, .300), (-.86, Y, .150), (-1.05, Y, -.14), (-1.08, Y, -.48), (-.95, Y - .02, -.78), (-.66, Y - .16, -.955), (-.28, Y - .32, -1.02), (.12, Y - .36, -1.065), (.46, Y - .22, -1.09)])
SRAD = np.array([.085, .165, .265, .345, .380, .370, .300, .205, .150, .105, .040])
HEAD = np.array([.02, Y - .03, .080])
HR = _rot((0, 0, 1), -8) @ _rot((0, 1, 0), 34)
