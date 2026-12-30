import numpy as np
from PIL import Image
def lab(rgb):
 a=np.array(rgb,dtype='float32').reshape(1,-1,3)/255
 a=np.where(a>.04045,((a+.055)/1.055)**2.4,a/12.92)
 xyz=a.reshape(-1,3)@np.array([[.4124564,.2126729,.0193339],[.3575761,.7151522,.1191920],[.1804375,.072175,.9503041]])/np.array([.95047,1,1.08883])
 x,y,z=np.where(xyz>.008856,np.cbrt(xyz),7.787*xyz+16/116).T
 return np.column_stack((116*y-16,500*(x-y),200*(y-z)))
ref=Image.open('reference.png');model=Image.open('check/full0.png')
def med(im,x,y,w,h):
 return np.median(np.asarray(im.crop((x-w,y-h,x+w,y+h)))[:,:,:3].reshape((-1,3)),axis=0)
pts=[("Face",238,78,3,3),("Arm",118,255,6,7),("LeftHand",405,338,5,4),("Neck",245,121,4,4),("Hair",259,42,8,4),("Coat",207,187,6,13),("Top",247,170,11,13),("Roll",349,224,7,5),("Pants",202,417,10,15),("Pocket",164,446,7,13),("Pouch",305,343,9,8),("Belt",225,296,4,4),("Thread",172,323,5,7),("Boot",331,699,4,8),("Sole",367,743,12,3)]
orig=[];fin=[]
for label,x,y,w,h in pts:
 orig.append(med(ref,x,y,w,h))
 if label=='Thread':x,y=159,319
 if label=='Pouch':x,y=316,343
 fin.append(med(model,430+2*(x-245),790+2*(y-384),w*2,h*2))
D=lab(fin)-lab(orig);errors=np.linalg.norm(D-np.median(D,axis=0),axis=1)
for pt,a,b,e in zip(pts,orig,fin,errors):print(pt[0],a.astype(int),b.astype(int),round(float(e),2))
