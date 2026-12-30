from PIL import Image
import numpy as np
ref=np.array(Image.open('reference.png'))[:778,17:477,:3].astype('f')
rnd=np.array(Image.open('test/turn0_0.png'))[:,:,:3].astype('f')
samples={
'cheek':(239,78,5),'forearm':(123,248,7),'palm':(79,334,6),'hair':(256,34,4),'shirt':(245,173,8),'shell':(203,186,9),'roll':(134,219,6),'belt':(225,296,3),'pouch':(309,340,5),'line':(172,322,5),'rim':(185,350,3),'trousers':(193,450,6),'boot':(150,696,3),'laces':(135,655,2),'sole':(120,745,4)}
def lab(x):
 x=x/255.
 x=np.where(x>.04045,((x+.055)/1.055)**2.4,x/12.92)
 t=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.072175],[.0193339,.119192,.9503041]])@x/[.95047,1.,1.08883]
 a,b,c=np.where(t>.008856,np.cbrt(t),7.787*t+16/116)
 return np.array([116*b-16,500*(a-b),200*(b-c)])
shifts={}
for k,(x,y,r) in samples.items():
 x-=17
 orig=np.median(ref[y-r:y+r,x-r:x+r],axis=(0,1))
 test=np.median(rnd[y-r:y+r,x-r:x+r],axis=(0,1))
 shifts[k]=lab(test)-lab(orig)
 print('%12s '%k,orig.astype(int),test.astype(int),'delta %.1f'%np.linalg.norm(shifts[k]))
common=np.median(list(shifts.values()),axis=0)
print('common',common,'residuals',[(k,round(float(np.linalg.norm(v-common)),1))for k,v in shifts.items()])
