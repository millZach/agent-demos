from PIL import Image
import numpy as np
R=np.array(Image.open('reference.png'))[:,:,:3]
def lab(rgb):
 x=(rgb/255.)
 lin=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
 v=(np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.072175],[.0193339,.119192,.9503041]])@lin)/np.array([.95047,1.,1.08883])
 x,y,z=np.where(v>.008856,np.cbrt(v),7.787*v+.137931)
 return np.array([116*y-16,500*(x-y),200*(y-z)])
results=[]
def spot(name,box,view='0',shift=None):
 pic=np.array(Image.open('checks/glb'+view+'.png'))[:,:,:3]
 x,y,w,h=box
 dx,dy=shift or {'0':(-1,2),'180':(-678,2),'90':(-346,2),'Face':(-1194,22)}[view]
 a=np.median(R[y:y+h,x:x+w],axis=(0,1))
 b=np.median(pic[y+dy:y+h+dy,x+dx:x+w+dx],axis=(0,1))
 results.append((name,a,b,lab(b)-lab(a)))
for args in [('coat front',(145,428,17,98)),('sleeve',(119,236,24,34)),('cuff',(82,318,25,19)),('lapel',(173,175,24,21)),('jeans',(184,465,25,65)),('boots',(150,704,22,56)),('tread',(132,810,40,9)),('sweater',(217,312,32,32)),('belt',(219,287,34,15)),('rope',(196,338,10,62)),('scarf',(194,177,20,56)),('brass',(170,238,13,12)),('flesh',(52,355,27,27)),('finger',(44,399,5,10)),('back',(854,252,104,181),'180'),('bun',(901,74,19,17),'180'),('hair',(1442,39,78,24),'Face'),('forehead',(1456,87,69,32),'Face'),('cheek',(1414,187,40,34),'Face'),('mouth',(1451,269,70,16),'Face'),('eyelid',(1428,161,26,17),'Face'),('jaw',(1449,304,68,24),'Face'),('ear',(1377,228,17,23),'Face'),('chin',(1463,327,47,14),'Face')]:spot(*args)
common=np.median(np.array([x[-1] for x in results]),axis=0)
print('Lab shift',common)
for name,a,b,d in results:
 print('%-12s'%name,a.astype(int),b.astype(int),np.round(d-common,2),'dE',round(np.linalg.norm(d-common),1))

