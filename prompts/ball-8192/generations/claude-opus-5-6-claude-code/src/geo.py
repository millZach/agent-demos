"""Ball 8,192: the one place for sizes, positions, colours and names. Units: metres, radians unless a name says _DEG.
Drum-local frame: origin = centre of the drum on the TOP face of the glass floor (the balls roll at local z = 0). World = local + (0, 0, Z0).
World: concrete floor z = 0, +Z up. Front of the machine = -Y. Seen from above the arm turns CLOCKWISE.
phi = clockwise angle from the gate. theta = normal counter-clockwise angle from +X. theta = THETA_GATE - phi."""
import math
Z0 = 0.95                       # height of the ball floor above the concrete
BALL_R = 0.006
R_IN, DEPTH = 0.190, 0.063      # inside radius and clear height (floor to underside of the lid)
THETA_GATE = math.radians(-78)  # gate stands front, a little to the right

# --- drum wall (one brass piece, this is what tears open): closed cross-section (r, z), swept around the axis
WALL_PROFILE = [(.190, 0), (.212, 0), (.212, .006), (.196, .0075), (.196, .0535), (.212, .055), (.212, .063), (.190, .063)]
# --- base ring (stays standing on the legs): holds the glass floor in a recess
BASE_PROFILE = [(.184, -.024), (.216, -.024), (.216, 0), (.2065, 0), (.2065, -.012), (.184, -.012)]
FLOOR_R, FLOOR_T = 0.206, 0.012   # glass disc, z -FLOOR_T .. 0
LID_R, LID_T = 0.212, 0.012       # glass disc, z DEPTH .. DEPTH+LID_T
N_BOLTS, BOLT_CIRCLE = 12, 0.2045  # bolt k at theta = THETA_GATE + (k + .5) * 30 deg; M7, hex heads with washers on top of the lid, nuts under the top flange
BOLT_R = 0.0035
N_LEGS = 3                        # legs at theta = 90, 210, 330 deg, slim steel, from the base ring to the concrete, foot radius about 0.27

# --- inner rail: standing brass strip, leaves the 14 mm channel (r .176 .. .190)
RAIL_R0, RAIL_R1, RAIL_H = 0.174, 0.176, 0.054
PHI_ROOT = math.radians(87)       # the rail runs clockwise from here to the gate at phi = 360 deg
# --- lip: N_SLATS separate brass slats on an arc that curls inward from the rail's start. Each slides down through a slot in the glass floor
LIP_C_R, LIP_R = 0.092, 0.083     # centre of the lip arc at (LIP_C_R, PHI_ROOT), radius LIP_R, touches the rail line r = .175
N_SLATS, LIP_BETA = 26, math.radians(110)
SLAT_W, SLAT_T, SLAT_H = 0.0058, 0.002, 0.054   # along the arc, across it, height above the floor when up
# --- gate: steel plate across the channel, drops through a slot in the floor
GATE_T = 0.005                    # along the travel direction: from phi = 0 forward (downstream)
GATE_R0, GATE_R1, GATE_H = 0.1765, 0.1895, 0.054
SPIKE_L, SPIKE_Z, SPIKE_BASE_R, SPIKE_TIP_R = 0.006, 0.006, 0.004, 0.0012   # points upstream (towards the coming balls), short and blunt
DROP = 0.0550                     # slats and gate move down by this much; "height" h = 1 is up, h = 0 is down
# --- arm: 1 turning body. Bar just under the lid, passes over rail, lip and gate
HUB_R = 0.016
BAR_Z0, BAR_Z1, BAR_W, BAR_R1 = 0.0555, 0.0615, 0.014, 0.187
PADDLE_R0, PADDLE_R1, PADDLE_T, PADDLE_Z0 = 0.016, 0.1725, 0.004, 0.0008    # hangs from the bar, its middle plane contains the axis
FINGER_R0, FINGER_R1, FINGER_T = 0.1805, 0.1855, 0.004                      # slim blade in the channel, same z range as the paddle
# the finger is an upside-down U, so that the camera behind it sees the ball through it: two prongs, inner faces 3.9 mm and outer faces 5.9 mm from r = .183, joined above z = .030.
# along the travel direction the prongs reach from -.002 to +.0034 (the ball lies between them like in a cradle), the bridge above from -.002 to +.002
FORK_IN, FORK_OUT, FORK_Z, FORK_FRONT = 0.0039, 0.0059, 0.030, 0.0034
# --- loading port in the lid: the camera leaves the drum through it, then its cover swings shut
PORT_PHI, PORT_RC, PORT_R = math.radians(15), 0.125, 0.022
PORT_COVER_R = 0.027              # glass disc in a brass ring, lies on top of the lid, swings sideways on a pivot screw
# --- counter: four engraved brass number wheels on one axle, on the outside of the drum wall at the front
COUNTER_THETA = math.radians(-90)
WHEEL_R, WHEEL_W, WHEEL_AXIS_R, WHEEL_AXIS_Z = 0.0165, 0.0125, 0.2125, 0.0300   # axle is tangential (along X); digits face outward (-Y), read left to right
# wheel angle a (radians): digit d faces out when a = d * 2*pi/10. The number rolls upward as a grows.

# --- colours: sRGB hex of the enamel. Ball ids: 0 is the first ball. A split of ball i in a round that starts with n balls makes ball i + n.
# generation of a ball = number of binary digits of its id (id 0 -> 0, 1 -> 1, 2..3 -> 2, ... 4096..8191 -> 13)
# THE ONLY RED BALL IN THE FILM IS BALL 0. Nothing else in the picture may be a similar red.
PALETTE = ['B5121B', 'EFE4CC', '1B49A6', 'E9AE12', '0F6B42', 'EC8A1E', '7DB9D6', '5E2A66', '58B592', 'E3A5B0', '0E7C8A', 'F1E7A0', '16329B', 'F0A21A']
def generation(i): return int(i).bit_length()

def theta(phi): return THETA_GATE - phi
def pol(r, phi): t = theta(phi); return (r * math.cos(t), r * math.sin(t))
def e_dir(phi): t = theta(phi); return (math.cos(t), math.sin(t))            # outward
def f_dir(phi): t = theta(phi); return (math.sin(t), -math.cos(t))           # clockwise = direction of travel
def slat(i):
    """centre (x, y) and direction along the arc (dx, dy) of slat i; i = 0 is next to the rail, i = N_SLATS-1 is the tip"""
    b = LIP_BETA * (i + .5) / N_SLATS; c = pol(LIP_C_R, PHI_ROOT); d = e_dir(PHI_ROOT - b); t = f_dir(PHI_ROOT - b)
    return (c[0] + LIP_R * d[0], c[1] + LIP_R * d[1]), t

# --- how slats and gate move. arm = arm angle phi (grows with time, not wrapped)
SLAT_CLEAR, SLAT_AHEAD, SLAT_BEHIND = 0.007, 0.030, 0.026
def _smooth(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def slat_height(i, arm, ahead=SLAT_AHEAD):
    (x, y), _ = slat(i); e, f = e_dir(arm), f_dir(arm); s = x * f[0] + y * f[1]
    if x * e[0] + y * e[1] < 0: return 1.
    if s > 0: return _smooth((s - SLAT_CLEAR) / (ahead - SLAT_CLEAR))
    return _smooth((-s - SLAT_CLEAR) / (SLAT_BEHIND - SLAT_CLEAR))
# the gate falls right after the crack and springs up again when the finger is GATE_UP_AFTER past it (the real times come from the simulation)
GATE_UP_AFTER = 0.100

# --- room (world frame). Tall windows in the wall x = ROOM_X0, sun from back left
ROOM_X0, ROOM_X1, ROOM_Y0, ROOM_Y1, ROOM_H = -4.2, 5.0, -4.6, 4.2, 5.2
SUN_AZ, SUN_EL = math.radians(152), math.radians(27)     # direction TO the sun
WINDOWS = [(-1.9, 1.55), (0.2, 1.55), (2.3, 1.55)]       # (centre y, width); sill z .95, top z 4.5
WINDOW_Z0, WINDOW_Z1, WALL_DEPTH = 0.95, 4.5, 0.35
FPS, N_FRAMES = 60, 3720

# film clock: how fast the world runs at film time t (1 = real speed) and the real seconds passed since film time 0
SLOW, RAMP_IN, RAMP_IN_S, RAMP_OUT, RAMP_OUT_S = .01, 39.42, .5, 52.6, 1.0
def film_speed(t):
    if t < RAMP_IN: return 1.
    if t < RAMP_IN + RAMP_IN_S: return math.exp(math.log(SLOW) * _smooth((t - RAMP_IN) / RAMP_IN_S))
    if t < RAMP_OUT: return SLOW
    if t < RAMP_OUT + RAMP_OUT_S: return math.exp(math.log(SLOW) * (1 - _smooth((t - RAMP_OUT) / RAMP_OUT_S)))
    return 1.
_REAL = []
def real_time(t):
    if not _REAL:
        a = 0.; _REAL.append(0.)
        for k in range(64 * 960): a += film_speed((k + .5) / 960) / 960; _REAL.append(a)
    x = min(max(t, 0.) * 960, 64 * 960 - 1); k = int(x); return _REAL[k] + (_REAL[k + 1] - _REAL[k]) * (x - k)

# upright slots through the rail and the slats, so that the balls in the channel can be seen and light falls in. Narrower than a ball: the simulation keeps its smooth walls
SLOT_W, SLOT_Z0, SLOT_Z1 = .0068, .0045, .0495      # width, lower and upper end (height above the ball floor when the slat is up), ends fully round
SLAT_SLOT_W = .0032                                                            # every slat (5.8 mm wide) has one narrower slot in its middle, same heights
def rail_slots(): return [math.radians(89.3 + k * 3.305) for k in range(82)]       # centre angles phi, 10.1 mm apart
