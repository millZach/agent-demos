"""Poses shared by the stills and the film. See pelican.STAND for the keys."""

from .pelican import STAND

# Sitting back on the restraint stool, legs still pedalling the air.
RESTRAINED = dict(
    STAND,
    body=(-0.02, 0.0, 0.545), pitch=0.52,
    head=(0.185, 0.012, 1.075), head_yaw=0.12, head_pitch=0.62, head_roll=-0.13,
    neck1=(0.248, -0.006, 0.815), neck2=(0.092, 0.0, 0.935), pouch=1.18,
    # pedalling under the belly: right foot coming over the top of the stroke, left foot at the bottom.
    # Both hocks stay well under the belly, or the feathered thigh is hidden and the leg looks stuck on.
    feet=((-0.010, 0.118, 0.092), (0.172, -0.108, 0.188)),
    foot_pitch=(0.62, -0.22), foot_yaw=(0.22, -0.24),
    tarsus=((-0.044, 0.0, 0.114), (-0.076, 0.0, 0.094)),
)

# Standing in the corridor, head dropped, looking out from under the brow.
LOITER = dict(
    STAND,
    head=(0.235, 0.0, 0.935), head_yaw=0.0, head_pitch=0.66, head_roll=0.10,
    neck1=(0.300, 0.0, 0.655), neck2=(0.130, 0.0, 0.810),
    feet=((0.000, 0.092, 0.022), (-0.065, -0.088, 0.022)), foot_yaw=(0.20, -0.12),
)
