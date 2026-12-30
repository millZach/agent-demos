import sys,os,pickle
sys.dont_write_bytecode=True
sys.path.insert(0,'~/.agents/skills/blender-game-assets/hands')
import hands
import numpy as np
# converted to conventional z up units
for s,l in [(1,'L'),(-1,'R')]:
 H=hands.build(l,(s*148,-11,752-309),(s*.46,-.11,-.886),(s*.13,-1,.1),87,shape=.32,finger_length=1.035,finger_width=.997,elbow=(s*97,3,752-220),arm_to=1.05,arm_width=1.73)
 V=H['verts'];V[:,2]=752-V[:,2]
 print(l,V.min(0),V.max(0),len(H['faces']),H['arm_faces'],np.ptp(V[H['ring']],axis=0))
 for k,(a,b,d) in H['bones'].items():
  if l=='L':print(k,a,b)
 with open('work/'+l+'.pkl','wb') as file:pickle.dump(H,file)
col=(1.,195/255,153/255)
hands.paint('work/Hands.png',skin=col,look='flat',shade=(.77,.452,.325),nail=(1.,.84,.734),lines=6,light=(.55,-.35,.4))
hands.paint_arm('work/Arm.png',skin=col,look='flat',shade=(.79,.46,.34),sleeve=.875)
