import gear,kit,sys
import numpy as np
from view import render,sheet
from PIL import Image
import pickle
tex=np.array(Image.open("work/Kite.png"))
M=pickle.load(open("work/mesh","rb"))
def triangles(meshes):
 tri=[]
 for name,(V,F,U,W,co) in meshes.items():
  for f,u,c in zip(F,U,co):
   a=np.column_stack((V[f],u))
   if a[:,2].min()>386 or a[:,2].max()<240:continue
   for j in range(2,len(f)):tri.append(a[[0,j-1,j]])
 return np.array(tri)
prev=triangles({k:v for k,v in M.items() if not k.startswith('11')})
import head,hair,outfit
head.head();hair.hair();outfit.makebody()
kit.palette("160f16")
mp=kit.atlas()[1]
ims=[]
for coords in ['58,-27,301),radians(55),44,59,24.2,.18','62,-24,301),radians(52),45,59,30,.16','62,-21,301),radians(56),48,59,31,.19','63,-22,301),radians(50),46,59,34,.14','60,-21,301),radians(60),48,59,32,.19']:
 ns={};exec(open('gear.py').read().replace('58,-27,301),radians(55),44,59,24.2,.18',coords),ns)
 ns['belt']()
 g=kit.parts['11  •  Belt pouch'];g.outline();inc=triangles({'11':g.export(mp)})
 mesh=np.vstack([prev,inc])
 for yaw,el in [(0,0),(90,0),(180,0),(145,10),(10,70)]:
  ims.append(render(mesh,tex,None,yaw,el,c=(55,-10,328),sz=(126,102),zoom=2.35,ss=2))
sheet('bagchecks',ims,5)
