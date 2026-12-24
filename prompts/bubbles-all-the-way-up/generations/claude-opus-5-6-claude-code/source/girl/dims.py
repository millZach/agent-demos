"""A few measures of her head that Blender scripts need too (no numba here). 1 unit = SCALE mm"""
SCALE = .96
EX = 28.2                     # half the distance between the eyes
KE = 1.07                     # everything that belongs to the eye (ball, lids, lashes, wet line) is written for an eye of 24 mm and stands KE times as large round its middle
GAZE = (.003, .004, .016)     # where both eyes look (metres, world): into the bubble, 4 cm in front of the ring. On its front the lines of sight meet as well, but in the picture she then seemed to look past us
LZ, LY = -54.0, 30.6          # middle of the lips: height, how far forward their crest stands
# ---- her body, in world metres. The neck in shape.py, the grey body in body.py, the arms in grip.py and the wool in knit.py all start from these places
NECK_A, NECK_B, NECK_R = (-.0106, .1630, .0165), (-.0200, .2260, -.0880), (.0455, .0510)      # middle of the neck under the skull and at its base, half its width there. It leans forward: she stretches her chin towards the wire
NOTCH = (-.0195, .1870, -.1080)                                                               # the small hollow between the collar bones
SHOULDER = dict(L=(.1040, .2390, -.1080), R=(-.1450, .2320, -.1120))                          # the joints; 33.5 cm over both shoulders with the flesh on them
NAPE, BONE = (.001, .010, .046), (.002, .013)                                                 # the muscle that carries the head starts here (from NECK_B) and ends on the bone on top of the shoulder (from the joint: back, up)
UPPER, FORE, LEAN = .250, .200, 12.                                                           # upper arm, forearm (m), how far the trunk leans forward (degrees)
