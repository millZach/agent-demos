"""CHANGED BY `city` (12-29, first hour). What is different from the lead's first version, and why:
  * Behind y = -3 the two avenues no longer run parallel to the camera. They part like a real "bow tie" square: the right one leans 14 degrees
    to the right, the left one 15 degrees to the left. With parallel avenues the tower hid their far ends; now one sees 500 m into each of them.
    In front of y = -3 NOTHING moved: lanes, plaza, crossings and marks are where they were.
  * Everything that stands or drives behind y = -3 beside the tower has to be bent with it: use bend(side, x, y) -> (x, y, turn) for points
    given in the old straight coordinates, or lane(name, s). WALK_BENT lists the pavements for which that is needed.
  * Street A has no opening on the right: its cars turn into it out of avenue R or L (x from -60 to 22). On the left it goes on to x = -60.
  * Keep x -22 to 22, heights over 3 m free of things that could cover the sign (as before).
"""
"""Ground plan of the square, shared by city, people and signs. Metres. Pure numbers, no bpy.

The big sign hangs in the plane y = 0 and looks along -Y. The camera moves backwards along x = 0 (film.cam("city", t)):
    37.5 s y -16.5 z 14.0 | 38.5 s y -29.7 z 8.0 | 39.5 s y -38.0 z 4.9 | 0 s y -42.8 z 4.1 | 1.5 s y -48.7 z 3.9 | 3.75 s y -59.9 z 4.1 | 5 s y -64.2 z 4.25
It is one take from 37.5 s over the seam to 8.25 s. take(t) gives the seconds inside it: 37.5 -> 0, 40.5 = 0 -> 3, 8.25 -> 11.25.
In the first frame (t = 0) the ground is seen from 17 m in front of the camera (y -25.8) on, heads from about 10 m on (y -33), umbrellas from 8.5 m on.
Left in the picture = -X, right = +X.

  y > 0     the tower (x -9.5 to 9.5), left of it an avenue coming towards us, right of it an avenue going away, open sky above both
  street A  y -13 to -3, right in front of the tower
  far block y -24 to -13, open plaza left, avenue right
  street B  y -33 to -24, the crossing
  near block y -95 to -33, plaza: the camera flies over it
"""
import math

END = 40.5
BEND_Y = -3.0                                      # from here on the avenues part
ANG_R, ANG_L = 14.0, 15.0                          # degrees away from +Y


def bend(side, x, y):
    """point given in straight coordinates -> where it really is, and by how much things standing there are turned (radians, about +Z)"""
    if y <= BEND_Y:
        return x, y, 0.0
    a = math.radians(ANG_R if side == "R" else -ANG_L)
    s = y - BEND_Y
    return x + math.sin(a) * s, BEND_Y + math.cos(a) * s, -a


def lane(name, s):
    """place and heading (radians, 0 = +X, counter-clockwise) on a lane, s metres along its straight coordinate (y for R and L, x for A and B)"""
    l = LANES[name]
    h = math.atan2(l["dir"][1], l["dir"][0])
    if "y" in l:
        return s, l["y"], h
    x, y, r = bend(name[0], l["x"], s)
    return x, y, h + r



def take(t):
    """seconds since the take began (0 to 11.25)"""
    return t - 37.5 if t > 20 else t + 3.0


TOWER = dict(x=(-9.5, 9.5), y=(.6, 34.0), top=62.0)
LINE_L, LINE_R = -26.0, 26.0                       # building lines left and right of the square
STREET_A, STREET_B = (-13.0, -3.0), (-33.0, -24.0)  # y ranges between the kerbs
AVENUE_R = (12.0, 22.0)                            # x range between the kerbs, runs along the whole plan
AVENUE_L = (-22.0, -12.0)                          # only for y > -3, joins street A
KERB = .15                                         # height of the pavement over the street

# lanes: name, fixed coordinate, direction of travel
LANES = {
    "R1": dict(x=13.8, dir=(0, 1)), "R2": dict(x=17.0, dir=(0, 1)), "R3": dict(x=20.2, dir=(0, 1)),
    "L1": dict(x=-14.0, dir=(0, -1)), "L2": dict(x=-17.2, dir=(0, -1)), "L3": dict(x=-20.2, dir=(0, -1)),
    "A1": dict(y=-10.6, dir=(-1, 0)), "A2": dict(y=-6.6, dir=(-1, 0)),
    "B1": dict(y=-26.6, dir=(1, 0)), "B2": dict(y=-30.4, dir=(1, 0)),
}

# places to walk: rectangles (x0, x1, y0, y1)
WALK = {
    "plaza_near": (-22, 11.5, -95, -33.4), "plaza_far": (-22, 11.5, -23.6, -13.4),
    "side_left": (-26, -22, -95, -13.4), "side_right": (22.4, 26, -95, -3),
    "tower_left": (-11.6, -9.6, -2.6, 34), "tower_right": (9.6, 11.6, -2.6, 34), "tower_front": (-9.5, 9.5, -2.6, .4),
}
WALK_BENT = {                                      # pavements behind y = -3: use bend(side, x, y) for every point
    "side_right_back": ("R", 22.4, 26, -3, 200), "side_left_back": ("L", -26, -22.4, -2.6, 200),
}
CROSSINGS = {                                      # zebra stripes
    "B": (-9, 9, -33, -24), "A": (-7, 7, -13, -3), "R_far": (12, 22, -22.5, -18.5), "R_near": (12, 22, -38.5, -34.5), "L": (-22, -12, -1.5, 2.0),
}

# what happens when (seconds of the film; the take starts at 37.5)
#   37.5 to 0.7  street B has green for cars: cabs cross from left to right. People wait at both kerbs of crossing B.
#   0.9          the light changes, both crowds step on the crossing and walk through each other until about 7 s
MARKS = {
    "cab_hero": dict(lane="B1", x_at_0=.8, speed=8.5),   # cuts across close to the camera, middle of the first frame
    "pigeons": dict(at=(-2.0, -31.5), t=(39.9, 1.0)),    # go up in front of the camera because of the cab, some are in the air in the first frame, 8 to 14 m away
    "rider": dict(lane="B2", x_at_0=-13.0, speed=6.5),   # delivery rider, the last one over the crossing
    "pretzel": (7.6, -20.8),                             # cart with its own steam
    "souvenirs": (-8.4, -20.4),                          # cart full of nesting dolls
    "child": (-3.4, -39.2),                              # on somebody's shoulders, seen from behind; from 1.6 s on it points up to the arrow in the sky on the right of the tower
    "photo": [(-6.5, -36.2), (4.8, -37.5), (1.6, -22.4)],  # tourists with phones in the air
}
CAMERA_LANE = (-1.2, 1.2)                          # nobody taller than 3 m (umbrella, balloon, child on shoulders) under the path of the camera
