import bpy,sys,os
sys.dont_write_bytecode=True
sys.path.insert(0,'~/.agents/skills/blender-game-assets/hands')
import hands
print(bpy.app.version,os.getcwd())
print(hands.D['bones'])
H=hands.build("L",(0,0,0),(0,0,-1),(0,-1,0),76,shape=.08,finger_width=.96,finger_length=1.04,smooth=True,elbow=(0,0,122))
print(H['bones'])
import numpy as np
v=H['verts']
for z in range(-75,122,5):
 q=v[abs(v[:,2]-z)<3]
 if len(q): print(z,np.round(q.min(0),2),np.round(q.max(0),2))
hands.paint("art/palm.png",skin=np.array([255,211,185])/255,look="flat",shade=(.89,.56,.43),nail=(1,.89,.80),lines=5)
hands.paint_arm("art/arm.png",skin=np.array([255,211,185])/255,look="flat",shade=(.89,.56,.43),sleeve=.87)
