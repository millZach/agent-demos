import numpy as np
from PIL import Image
from comp import sheet,match
def lab(px):
 a=px/255
 lin=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
 xyz=lin@np.array([[.412456,.212673,.019334],[.357576,.715152,.119192],[.180438,.072175,.950304]])/np.array([.95047,1,1.08883])
 x,y,z=np.where(xyz>.008856,xyz**(1/3),xyz*7.787+16/116)
 return np.array([116*y-16,500*(x-y),200*(y-z)])
ref=Image.open('reference.png').convert("RGB")
front=Image.open('check/front.png').convert("RGB")
back=Image.open('check/back.png').convert("RGB")
def median(im,x,y,r):return np.median(np.asarray(im.crop((round(x-r),round(y-r),round(x+r),round(y+r)))),axis=(0,1))
rows={}
for n,x,y,r in [('cheek',245,115,4),('hair',236,72,4),('bangs',262,63,5),('coat',238,202,14),('sleeve',159,232,8),('cuff',141,259,6),('forearm',360,306,6),('sash',230,303,7),('knot',273,366,6),('lamp',171,382,5),('edge',204,564,1.25),('trousers',164,604,9),('boot',322,686,4),('flap',237,539,13),('shade',208,229,6),('tail',1020,97,7),('case',994,329,7)]:
 im=back if x>700 else front;o=1035 if x>700 else 237;f=1240/822
 a=median(ref,x,y,r);b=median(im,380+(x-o)*f,620+(y-399)*f,r*f)
 rows[n]=[a,b,lab(b)-lab(a)]
offset=np.median([q[2] for q in rows.values()],axis=0)
for n,(a,b,d) in rows.items():print('%11s'%n,a.astype(int),b.astype(int),round(np.linalg.norm(d-offset),1))
match()
def panel(frames,name,w,h,n):sheet(frames.split(),name,(w,h),n)
panel("belt case gear sash","kit",650,500,2)
panel("boots bootprofile bootback bootthree","foot",650,490,2)
panel("coat coat3 coatBack","lapel",535,456,3)
panel("hem hem3 hemBack","skirt",486,452,3)
panel("fullthree threerev viewB","angles",468,780,3)
panel("game1 game7 game13 game19","game",387,494,4)
panel('head faceL faceR tail','portraits',461,461,2)
panel('expression5 expression6','emotes',450,450,2)
sheet(['stress'+str(i)+str(j) for j in [0,1] for i in range(5)],'stress',(309,453),5)
for n in ['wf','ws','wb']:sheet([n+str(f) for f in range(1,25,3)],n+'strip',(302,574),4)
for side in ['L','R']:sheet([k+side+str(f) for k in ['p','d','s'] for f in [1,21,41,61]],'poses'+side,(356,356),4)
