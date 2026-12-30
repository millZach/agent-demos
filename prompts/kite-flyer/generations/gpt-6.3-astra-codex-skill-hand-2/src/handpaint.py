import sys,os
sys.dont_write_bytecode=True
sys.path.append('~/.agents/skills/blender-game-assets/hands')
import hands
hands.paint('/path/to/kite/src/Thumbprint.png',skin=(254/255,197/255,158/255),shade=(.814,.506,.382),nail=(1,.839,.72),lines=4.4,look='flat',age=.12)
