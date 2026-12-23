"""Grass Stains: the robot's skeleton. The robot is MODELLED in the rest pose below: standing upright at the origin on z = 0, facing +Y, arms hanging.
Right side is +X and left is -X. Metres.
A part's local frame in the rest pose has world axes and its origin at PIVOT[part]. A pose is one world matrix (3x4) per part that takes part-local points to the world.
Pose file (npz), F = 1440:
  M      float32 (F, P, 3, 4)   world matrices in the order of PARTS
  ear    float32 (F, 2, 3)      [right, left] x [swivel, lift, curl] radians. swivel 0 = opening faces +Y of the head, + = turned towards +X. lift 0 = straight up, + = laid back. curl = extra bend of the tip backwards
  iris   float32 (F, 2)         [right, left] aperture opening 0 (pinhole) .. 1 (wide open)
  gaze   float32 (F, 2)         small eye rotation inside the head, yaw then pitch, radians
"""
import numpy as np
SIDES = (("R", 1.0), ("L", -1.0))
P = {}
P["pelvis"] = (0, 0, 0.845)
P["chest"] = (0, 0, 0.975)
P["neck"] = (0, -0.012, 1.215)
P["head"] = (0, 0.0, 1.290)
PARENT = dict(pelvis=None, chest="pelvis", neck="chest", head="neck")
FINGERS = ("thumb", "index", "middle", "ring", "little")
_FX = dict(index=0.028, middle=0.010, ring=-0.009, little=-0.027)      # across the palm, + = towards the front (+Y) when the arm hangs
_FL = dict(index=(0.036, 0.024, 0.019), middle=(0.040, 0.026, 0.020), ring=(0.037, 0.024, 0.019), little=(0.029, 0.018, 0.017))
for s, k in SIDES:
    P["thigh_" + s] = (k * 0.085, 0, 0.815); PARENT["thigh_" + s] = "pelvis"
    P["shin_" + s] = (k * 0.085, 0.004, 0.475); PARENT["shin_" + s] = "thigh_" + s
    P["foot_" + s] = (k * 0.085, -0.010, 0.075); PARENT["foot_" + s] = "shin_" + s
    P["toes_" + s] = (k * 0.088, 0.105, 0.020); PARENT["toes_" + s] = "foot_" + s
    P["upperarm_" + s] = (k * 0.158, 0, 1.172); PARENT["upperarm_" + s] = "chest"
    P["forearm_" + s] = (k * 0.178, -0.004, 0.922); PARENT["forearm_" + s] = "upperarm_" + s
    P["hand_" + s] = (k * 0.192, 0.006, 0.690); PARENT["hand_" + s] = "forearm_" + s     # palm faces the thigh (towards the body), thumb side is +Y
    par = "hand_" + s
    x0, y0, z0 = P["hand_" + s]
    for i, (dz, dy, dx) in enumerate(((-0.018, 0.026, -0.006), (-0.044, 0.046, -0.010), (-0.068, 0.056, -0.012))):
        n = f"thumb{i+1}_{s}"; P[n] = (x0 + k * dx, y0 + dy, z0 + dz); PARENT[n] = par; par = n
    for fn in FINGERS[1:]:
        par = "hand_" + s; z = z0 - 0.082 + (0.006 if fn in ("ring",) else 0.012 if fn == "little" else 0.0)
        for i, L in enumerate(_FL[fn]):
            n = f"{fn}{i+1}_{s}"; P[n] = (x0, y0 + _FX[fn], z); PARENT[n] = par; par = n; z -= L
PIVOT = {k: np.array(v, float) for k, v in P.items()}
PARTS = list(PIVOT)
INDEX = {k: i for i, k in enumerate(PARTS)}
FINGER_LENGTH = _FL
SOLE = dict(heel_y=-0.060, ball_y=0.105, toe_y=0.185, half_width=0.042, thickness=0.018)   # sole touches z = 0 in the rest pose
MASS = dict(pelvis=6.0, chest=9.5, neck=0.6, head=2.6, thigh=3.6, shin=1.9, foot=0.85, toes=0.25, upperarm=1.5, forearm=1.0, hand=0.55)   # kg, one side; 38 kg in all with the fingers inside "hand"

def rest():
    M = np.zeros((len(PARTS), 3, 4)); M[:, :, :3] = np.eye(3)
    for i, p in enumerate(PARTS): M[i, :, 3] = PIVOT[p]
    return M

def fk(root_pos, R_local):
    """root_pos (3,) of the pelvis pivot; R_local {part: 3x3} rotation relative to the parent (missing = identity). Returns (P, 3, 4)."""
    M = np.zeros((len(PARTS), 3, 4))
    for i, p in enumerate(PARTS):
        R = R_local.get(p, np.eye(3)); q = PARENT[p]
        if q is None: M[i, :, :3] = R; M[i, :, 3] = root_pos
        else:
            j = INDEX[q]; M[i, :, :3] = M[j, :, :3] @ R
            M[i, :, 3] = M[j, :, :3] @ (PIVOT[p] - PIVOT[q]) + M[j, :, 3]
    return M

if __name__ == "__main__":
    print(len(PARTS), "parts"); print(PARTS)
    m = sum(v * (1 if k in ("pelvis", "chest", "neck", "head") else 2) for k, v in MASS.items()); print("mass", m)
