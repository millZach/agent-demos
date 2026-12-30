import bpy, sys, os, numpy as np, pickle
sys.dont_write_bytecode=True
sys.path.insert(0, '~/.agents/skills/blender-game-assets/hands')
import hands
os.chdir('/path/to/kite')
S=np.array([1.,1.,-1.])
both={}
for s,side in [(1,'L'),(-1,'R')]:
 wrist=np.array([151*s,-12,310])
 elbow=np.array([101*s,6,209])
 hand=hands.build(side,wrist*S,(.495*s,-.14,-.86),(.14*s,-1,0),90.4,shape=.43, finger_width=.98, finger_length=1.025,elbow=elbow*S,arm_to=.95,arm_width=1.71)
 hand['verts']*=S
 hand['bones']={b:(h*S,t*S,z*S) for b,(h,t,z) in hand['bones'].items()}
 both[side]=hand
 print('hand',side, hand['verts'].min(0),hand['verts'].max(0),hand['bones']['Thumb1'],len(hand['faces']),hand['arm_faces'])
pickle.dump(both,open('work/armdata','wb'))
for name,fn,opts in [('palm',hands.paint,dict(nail=(1,.819,.71),lines=5.4,size=1024,light=(.95,-.55,.25))),('arm',hands.paint_arm,dict(sleeve=.82,size=512))]:
 col,rough=fn(skin=(.988,.766,.61),look='flat',shade=(.75,.456,.35),**opts)
 np.save('work/'+name+'.npy',np.uint8(np.clip(col[::-1]*255+.5,0,255)))
