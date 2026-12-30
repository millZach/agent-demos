import os,sys
os.chdir('/path/to/kite');sys.path.insert(0,os.path.abspath('src'))
import bpy,numpy as np
from math import *
bpy.ops.wm.open_mainfile(filepath='/path/to/kite/final/kite.blend')
a=bpy.data.objects['Kite'];p=a.pose.bones
def get(n):return np.array(p[n].head)/.00252*[1,1,-1]+[0,0,752]
def unit(x):return x/np.linalg.norm(x)
def ang(x,y):return degrees(acos(np.clip(unit(x)@unit(y),-1,1)))
d0=0
for i in range(25):
 bpy.context.scene.frame_set(i+1);bpy.context.view_layer.update()
 h,k,f=[get(n+'.L') for n in ['Thigh','Shin','Foot']]
 a,b,c=[get(n+'.L') for n in ['UpperArm','Forearm','Hand']]
 w=get('Head')-get('Hips')
 n=ang(k-h,f-k)
 d=(np.linalg.norm(k-h)+np.linalg.norm(f-k))-sqrt(sum((h-f)**2))
 print(i,round(n,1),round(d,1),np.rint(h),np.rint(k),np.rint(f),'elbow',round(ang(b-a,c-b),1),'torso tilt',round(atan(w[1]/w[2])*180/pi,1))
