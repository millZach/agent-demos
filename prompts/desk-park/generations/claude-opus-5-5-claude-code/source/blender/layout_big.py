"""The big park as data: a desk, a windowsill 10 cm above it and a side table 7 cm below it, joined by ramps, stairs and gaps.

Pure numbers, no Blender: greybox.py turns it into a height map to tune the riding, and park_build.py builds the real thing from it.
Each piece stands on a surface ("on"), at a place ("at": x, z) and turned "turn" degrees. In its own frame u runs forward and w across:
turn 0: u to +x, w to +z. turn 90: u to -z (away from the player). turn 180: u to -x. turn 270: u to +z.
Profiles are (u, height above its surface). Lengths in metres.
A rail or ledge beside stairs runs along the edges of the steps, about 1 cm above them: check with python tools/railclear.py. posts: how far along a rail they stand (mid step).
"""
import math

# x0, x1, z0, z1, height. The gap between desk and table is 8 cm of nothing.
SURFACES = {
    "table": (1.23, 2.36, -0.84, 0.54, 0.0),
    "desk": (-1.15, 1.15, -0.46, 0.54, 0.07),
    "sill": (-1.15, 1.15, -0.84, -0.46, 0.17),
}
BOX_H = 0.030

PIECES = [
    # --- desk, main lane (z about 0.2), right to left: quarter pipe, funbox with stairs and a handrail beside a bank, pyramid, quarter pipe
    ("quarter", dict(name="quarter_right", on="desk", at=(0.964, 0.15), turn=0, width=0.30)),
    ("quarter", dict(name="quarter_left", on="desk", at=(-0.964, 0.20), turn=180, width=0.42)),
    ("prism", dict(name="fun_table", on="desk", at=(0.44, 0.20), turn=180, width=0.30, profile=[(0, 0), (0.11, BOX_H), (0.42, BOX_H), (0.42, 0)])),
    ("stairs", dict(name="fun_stairs", on="desk", at=(0.02, 0.265), turn=180, width=0.17, steps=4, rise=BOX_H / 4, run=0.022)),
    ("prism", dict(name="fun_bank", on="desk", at=(0.02, 0.115), turn=180, width=0.13, profile=[(0, 0), (0, BOX_H), (0.11, 0)])),
    ("rail", dict(name="fun_handrail", on="desk", a=(0.050, 0.265), b=(-0.112, 0.265), top_a=0.0520, top_b=0.0090, surface="rail_a", posts=(0.014, 0.085, 0.147))),
    ("curb", dict(name="fun_ledge", on="desk", a=(0.29, 0.085), b=(0.08, 0.085), floor=BOX_H, height=0.013)),
    ("slab", dict(name="pyramid", on="desk", at=(-0.50, 0.20), low=(0.15, 0.14), high=(0.035, 0.045), h=0.036)),
    # --- desk, front lane
    ("rail", dict(name="flat_rail", on="desk", a=(0.80, 0.455), b=(0.50, 0.455), top_a=0.013, top_b=0.013, surface="rail_b")),
    ("curb", dict(name="front_curb", on="desk", a=(0.16, 0.455), b=(-0.26, 0.455), floor=0.0, height=0.014)),
    ("prism", dict(name="front_pad", on="desk", at=(-0.48, 0.455), turn=180, width=0.10, profile=[(0, 0), (0, 0.009), (0.26, 0.009), (0.26, 0)])),
    # --- desk, back lane: a closed laptop with a bank up to it, and the kicker over the gap
    ("prism", dict(name="laptop", on="desk", at=(-0.12, -0.175), turn=180, width=0.21, profile=[(0, 0), (0, 0.016), (0.30, 0.016), (0.30, 0)], prop="laptop")),
    ("prism", dict(name="laptop_bank", on="desk", at=(-0.04, -0.175), turn=180, width=0.14, profile=[(0, 0), (0.08, 0.016), (0.08, 0)])),
    ("prism", dict(name="gap_kicker", on="desk", at=(0.99, -0.19), turn=0, width=0.16, profile=[(0, 0), (0.155, 0.022), (0.155, 0)])),
    # --- desk to sill: the long ramp on the left, the big stairs with a handrail and a sloped ledge in the middle
    ("prism", dict(name="sill_ramp", on="desk", at=(-0.83, -0.08), turn=90, width=0.24, profile=[(0, 0), (0.38, 0.10), (0.38, 0)])),
    ("stairs", dict(name="big_stairs", on="desk", at=(0.42, -0.46), turn=270, width=0.26, steps=8, rise=0.0125, run=0.026)),
    ("rail", dict(name="big_handrail", on="desk", a=(0.42, -0.444), b=(0.42, -0.222), top_a=0.1157, top_b=0.012, surface="rail_a", posts=(0.023, 0.101, 0.205))),
    ("hubba", dict(name="big_ledge", on="desk", a=(0.558, -0.452), b=(0.558, -0.215), top_a=0.1180, top_b=0.013)),
    # --- sill, left to right: a ledge on its front edge, a keyboard to ride over, a taut cable to grind, the launch at the end
    ("curb", dict(name="sill_ledge", on="sill", a=(-0.60, -0.468), b=(0.14, -0.468), floor=0.0, height=0.013)),
    ("prism", dict(name="keyboard", on="sill", at=(-0.35, -0.70), turn=0, width=0.13, profile=[(0, 0), (0, 0.011), (0.34, 0.011), (0.34, 0)], prop="keyboard")),
    ("rail", dict(name="cable", on="sill", a=(0.62, -0.60), b=(0.94, -0.60), top_a=0.012, top_b=0.012, surface="cable", prop="cable")),
    ("prism", dict(name="launch", on="sill", at=(1.00, -0.73), turn=0, width=0.16, profile=[(0, 0), (0.145, 0.022), (0.145, 0)])),
    # --- desk to table: a hardboard ramp across the gap
    ("bridge", dict(name="bridge", a=(1.12, 0.45), b=(1.56, 0.45), width=0.15, ha=0.0705, hb=0.0005)),
    # --- table: a landing bank under the launch, two quarter pipes, a pad with a ruler on erasers beside it, a hip
    ("prism", dict(name="landing", on="table", at=(1.245, -0.71), turn=0, width=0.26, profile=[(0, 0), (0, 0.085), (0.04, 0.085), (0.36, 0.0)])),
    ("quarter", dict(name="quarter_table", on="table", at=(2.174, 0.16), turn=0, width=0.46)),
    ("quarter", dict(name="quarter_back", on="table", at=(2.02, -0.654), turn=90, width=0.50)),
    ("slab", dict(name="table_pyramid", on="table", at=(1.86, -0.24), low=(0.15, 0.13), high=(0.04, 0.035), h=0.034)),
    ("curb", dict(name="ruler", on="table", a=(1.92, 0.33), b=(1.62, 0.33), floor=0.0, height=0.0135, prop="ruler")),
    ("prism", dict(name="table_pad", on="table", at=(1.56, 0.08), turn=0, width=0.14, profile=[(0, 0), (0, 0.009), (0.34, 0.009), (0.34, 0)])),
    ("curb", dict(name="table_curb", on="table", a=(1.42, -0.30), b=(1.42, 0.02), floor=0.0, height=0.014)),
]

SPAWN = {"x": 0.84, "z": 0.20, "heading": math.pi / 2}

# Named gaps: leave the ground inside "from" and land inside "to" (x0, x1, z0, z1).
GAPS = [
    {"name": "Desk to Table", "points": 500, "from": (0.95, 1.16, -0.46, 0.36), "to": (1.22, 2.36, -0.84, 0.54)},
    {"name": "Window Drop", "points": 1000, "from": (0.95, 1.16, -0.84, -0.46), "to": (1.22, 2.36, -0.84, 0.54)},
    {"name": "Big Set", "points": 600, "from": (0.28, 0.56, -0.60, -0.44), "to": (0.20, 0.64, -0.37, 0.10)},
    {"name": "Four Stair", "points": 250, "from": (0.00, 0.14, 0.16, 0.36), "to": (-0.35, -0.065, 0.12, 0.40)},
    {"name": "Sill Drop", "points": 300, "from": (-0.60, 0.28, -0.60, -0.44), "to": (-0.70, 0.30, -0.45, 0.05)},
    {"name": "Over the Pyramid", "points": 300, "from": (-0.53, -0.30, 0.05, 0.35), "to": (-0.95, -0.545, 0.02, 0.38)},
    {"name": "Over the Pyramid", "points": 300, "from": (-0.70, -0.47, 0.05, 0.35), "to": (-0.455, -0.05, 0.02, 0.38)},
    {"name": "Laptop Gap", "points": 250, "from": (-0.16, 0.02, -0.29, -0.06), "to": (-0.75, -0.40, -0.32, -0.02)},
]
