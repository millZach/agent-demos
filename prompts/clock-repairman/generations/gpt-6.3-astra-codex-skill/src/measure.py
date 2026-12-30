from PIL import Image
import numpy as np
ref=np.array(Image.open('reference.png').convert('RGB'))
def srgb_lab(rgb):
 a=np.array(rgb)/255;z=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
 x=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])@z/[.95047,1,1.08883]
 x=np.where(x>.008856,x**(1/3),x*7.787+16/116)
 return np.array([116*x[1]-16,500*(x[0]-x[1]),200*(x[1]-x[2])])
def median(im,x,y,r):return np.median(im[y-r:y+r+1,x-r:x+r+1,:3].reshape(-1,3),0)
import sys
path='check/out/' if len(sys.argv)==1 else sys.argv[1]
f=np.array(Image.open(path+'front.png').convert('RGB'));back=np.array(Image.open(path+'back.png').convert('RGB'));bust=np.array(Image.open(path+'bust.png').convert('RGB'))
tests=[]
for label,x,y,r in [('Vest',247,232,5),('linen',191,165,4),('belt',242,315,2),('leather',222,179,2),('arm',136,275,4),('hand',69,355,6),('thigh',233,412,8),('knee',203,498,7),('ankle',192,631,3),('shoe',198,704,3),('sole',168,736,2),('brass',171,724,3),('pouch',313,337,4),('wrench',215,363,2),('rope',1088,353,2),('back',1095,222,4)]:
 if x>1000:target=back;cx=1111
 else:target=f;cx=267
 c=median(ref,x,y,r);v=median(target,round(target.shape[1]/2+(x-cx)/774*1060),round(530+(y-380)/774*1060),round(1.37*r));tests.append((label,c,v))
for label,x,y,r in [('face',1698,277,6),('iris',1672,252,2),('brow',1690,236,2),('hair',1721,53,4),('lens',1782,109,7),('rim',1780,81,2),('shirt',1668,571,7),('neck',1755,456,5)]:
 c=median(ref,x,y,r);s=bust.shape[0]/202;v=median(bust,round(bust.shape[1]/2+(x-1722)/3.82*s),round(bust.shape[0]/2+((y-248)/3.82-27)*s),r)
 tests.append((label,c,v))
delta=np.array([srgb_lab(v)-srgb_lab(c) for _,c,v in tests]);bias=np.median(delta,0)
for (label,c,v),d in zip(tests,np.linalg.norm(delta-bias,axis=1)):
 print(label,c.astype(int),v.astype(int),round(d,1))
