from PIL import Image
import numpy as np
R=np.asarray(Image.open('reference.png').convert('RGB'))
def get(name):return np.asarray(Image.open('work/'+name+'.png').convert('RGB'))
B=get('b0');F=get('bFace');G=get('b180')
def med(A,x,y,w=2):
 x=round(x);y=round(y)
 return np.median(A[y-w:y+w+1,x-w:x+w+1],axis=(0,1))
def lab(A):
 c=np.asarray(A)/255; c=np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
 xyz=(c@np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.072175],[.0193339,.119192,.9503041]]).T)/[.95047,1,1.08883]
 x,y,z=np.where(xyz>(6/29)**3,np.cbrt(xyz),xyz/(3*(6/29)**2)+4/29).T
 return np.stack([116*y-16,500*(x-y),200*(y-z)],axis=1)
rows=[]
for n,x,y,x0,y0 in [('skin',1562,323,367,337),('hair',1673,135,461,147),('iris',1540,252,349,266),('neck',1592,502,407,507),('shirt',1607,661,414,712),('shoulder',1332,630,150,622)]:
 rows.append((n,med(R,x,y),med(F,x0,y0)))
for n,x,y,x0,y0 in [('trousers',207,409,207,409),('forearm',365,253,365,253),('jacket',201,199,201,199),('roll',350,220,350,220),('pouch',309,343,309,343),('reel',173,323,170,319),('boot',374,729,371,729),('sole',363,746,363,743),('belt',223,296,223,296),('cargo',173,446,169,449),('palm',406,332,409,330)]:
 rows.append((n,med(R,x,y),med(B,(x0-245+250)*1.55,(y0+15)*1.55,3)))
delta=lab([r[1] for r in rows])-lab([r[2] for r in rows]);delta-=np.median(delta,0)
for (n,ref,obs),v in zip(rows,delta):print('%12s'%n,ref,obs,round(np.linalg.norm(v),2))
for n,x,y,x1,y1,x2,y2,x3,y3 in [('base hair',1610,81,1684,168,415,90,488,187),('iris',1529,242,1549,256,338,256,357,269),('palm',392,317,416,343,617,517,651,557),('cargo',158,429,179,458,248,685,265,731),('line',164,309,184,350,253,506,279,548)]:
 k=F if n in ('base hair','iris') else B
 print(n,np.median(R[y:y1,x:x1],(0,1)),np.median(k[y2:y3,x2:x3],(0,1)))
