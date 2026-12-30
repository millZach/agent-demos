import sys
sys.dont_write_bytecode=True
sys.path.append('~/.agents/skills/blender-game-assets/hands')
import hands
import numpy as np
hands.ARM_LINES=[[(.22,.81),(.23,.75),(.246,.64)],[(.738,.816),(.747,.72),(.76,.636)]]
hands.paint_arm("art/arm.png",skin=np.array([255,211,185])/255,look="flat",shade=(.929,.642,.51),sleeve=.807)
