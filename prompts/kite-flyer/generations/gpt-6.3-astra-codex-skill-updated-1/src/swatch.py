from compare import *
# Same painted region in each view. Coordinates follow the gear when it shifts.
p=r['p']
fr=view(p,(0,0,386),450,1516,900,aa=2)
img=np.array(fr)
colors={'hair':(256,44,2),'cheek':(250,82,3),'neck':(237,116,2),'coat':(287,185,7),'backcloth':(281,236,5),'sleeve':(335,169,9),'cuff':(349,221,5),'arm':(364,263,4),'palm':(410,340,3,403,339),'tee':(240,185,5),'belt':(267,296,4),'pouch':(310,340,5,318,339),'reel':(179,321,3,158,319),'wood':(192,339,3,177,338),'leg':(292,423,7),'pocket':(321,442,5,327,442),'shin':(301,537,4,301,537),'boot':(366,730,3),'sole':(363,745,3)}
def color(image,x,y,r):return np.median(image[y-r:y+r+1,x-r:x+r+1],axis=(0,1))
def lab(a):
 a=np.array(a)/255;rgb=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
 xyz=rgb@np.array([[.412456,.21267,.01933],[.357576,.71515,.11919],[.180437,.072175,.950304]])/[.95047,1,1.08883]
 x,y,z=np.where(xyz>.008856,xyz**(1/3),7.787*xyz+16/116).T
 return np.stack([116*y-16,500*(x-y),200*(y-z)],axis=1)
first=[];second=[]
for k,(x,y,d,*xy) in colors.items():
 first.append(color(A,x,y,d))
 if xy:x,y=xy
 second.append(color(img,2*(x-246+225),2*(y-7),2*d))
dif=lab(second)-lab(first);shift=np.median(dif,axis=0)
for k,a,b,d in zip(colors,first,second,dif):print(k,a.astype(int),b.astype(int),'dE',round(float(np.linalg.norm(d-shift)),2))
