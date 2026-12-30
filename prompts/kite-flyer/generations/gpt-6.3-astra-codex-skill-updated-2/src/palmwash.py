import bpy, sys, os, numpy as np, pickle
sys.dont_write_bytecode=True
sys.path.insert(0, '~/.agents/skills/blender-game-assets/hands')
import hands
os.chdir('/path/to/kite')
for name,fn,opts in [('palm',hands.paint,dict(nail=(1,.819,.71),lines=5.9,size=1024,light=(.78,-.45,.52))),('arm',hands.paint_arm,dict(sleeve=.82,size=512))]:
 col,rough=fn(skin=(.988,.766,.61),look='flat',shade=(.75,.456,.35),**opts)
 np.save('work/'+name+'.npy',np.uint8(np.clip(col[::-1]*255+.5,0,255)))
