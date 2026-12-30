import os,numpy as np
from PIL import Image
from colors import a
def lab(c):
    c=c/255.
    x=np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
    f=x@np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.072175],[.0193339,.119192,.9503041]]).T/[.95047,1,1.08883]
    p=np.where(f>.008856,f**(1/3),7.787*f+16/116)
    x,y,z=np.moveaxis(p,-1,0);return np.stack([116*y-16,500*(x-y),200*(y-z)],-1)
def med(i,x,y,w,h):
    t=i[y:y+h,x:x+w,:3].reshape(-1,3)
    return np.median(t,0)
names=[];r=[];m=[]
for view,c,patches in [
('body',254,[('forehead',244,45,18,7),('cheek',261,70,12,9),('hair',260,25,15,7),('neck',242,110,27,10),('shirt',223,145,24,24),('sleeve',322,167,21,37),('strap',210,139,9,30),('bib',223,183,64,13),('pocket',225,214,60,39),('arm',112,277,22,16),('palm',63,370,20,16),('belt',270,296,30,10),('leather',317,360,23,32),('chisels',318,320,14,14),('mallet',160,310,35,19),('apron',205,332,43,152),('pants',172,541,37,121)]),
('body_90',604,[('boot',601,710,28,45),('heel',610,772,20,7)]),
('body_180',940,[('back',923,225,26,33),('braces',920,219,14,24),('skirt',882,342,110,165),('braid',940,109,11,41)])]:
    img=np.array(Image.open(os.getenv('SAMPLES_DIR','checks/')+view+'.png'))
    for k,x,y,w,h in patches:
        names.append(k);r.append(med(a,x,y,w,h));m.append(med(img,x-c+253,y,w,h))
r,m=np.array(r),np.array(m)
shift=lab(m)-lab(r);common=np.median(shift,0)
print('shared shift',common)
for k,a,b,d in zip(names,r,m,shift-common):print('%10s'%k,a.astype(int),b.astype(int),d.round(1),round(np.linalg.norm(d),1))
