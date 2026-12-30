from PIL import Image
import numpy as np
from pathlib import Path
def cmp(tiles,path,shape=None):
 # inputs are [image filename, crop, width] in paired columns
 rows=[]
 for row in tiles:
  pieces=[]
  for name,crop,w in row:
   piece=Image.open(name if name=='reference.png' else 'views/'+name+'.png')
   if crop:piece=piece.crop(crop)
   if w:piece=piece.resize((w,round(w*piece.height/piece.width)),Image.Resampling.LANCZOS)
   pieces.append(piece)
  out=Image.new('RGB',(sum(p.width for p in pieces),max(p.height for p in pieces)),(211,211,211))
  x=0
  for p in pieces:out.paste(p,(x,0));x+=p.width
  rows.append(out)
 out=Image.new('RGB',(max(p.width for p in rows),sum(p.height for p in rows)),(211,211,211))
 y=0
 for p in rows:out.paste(p,(0,y));y+=p.height
 out.save('views/'+path+'.png')
ref='reference.png'
cmp([[(ref,(13,0,479,793),None),('ref0',None,None),(ref,(516,0,715,793),None),('ref1',(134,0,333,793),None)]],'match1')
cmp([[(ref,(766,0,1232,793),None),('ref2',None,None),('ref3',(126,0,340,793),None),('ref4',None,None)]],'match2')
cmp([[(ref,(1208,0,1972,740),None),('face0',(0,57,764,797),None)]],'match3')
cmp([[(ref,(536,9,686,146),510),('face90',(59,86,716,686),510),('face-45',None,492)]],'match4')
def lab(c):
 q=np.array(c)/255;v=np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4);xyz=(np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])@v)/[.95047,1,1.08883];x,y,z=np.where(xyz>.008856,xyz**(1/3),7.787*xyz+16/116);return np.array([116*y-16,500*(x-y),200*(y-z)])
def median(f,x,y,r=4):
 q=np.array(Image.open(f))[y-r:y+r+1,x-r:x+r+1,:3];return np.median(q,axis=(0,1))
samples={'skin':(243,79,2),'hair':(256,47,3),'orange':(197,149,5),'jacket rear':(969,147,6),'tee':(242,174,7),'khaki':(207,376,4),'pocket':(170,436,5),'gear':(310,318,4),'leather':(227,296,3),'boots':(128,731,3),'skin arm':(119,254,4),'cuff':(137,223,3),'wood':(193,338,2),'rope':(168,322,3)}
cols={}
for name,(x,y,r) in samples.items():
 dx=13 if x<600 else 766
 c=median(ref,x,y,r)
 d=median('views/ref'+str(0 if x<600 else 2)+'.png',x-dx-({'wood':16,'rope':12}.get(name,0)),y,r)
 cols[name]=(c,d,lab(d)-lab(c))
shift=np.median([p[2] for p in cols.values()],axis=0)
for k,(c,d,a) in cols.items():print('%12s'%k,c.astype(int),d.astype(int),round(float(np.linalg.norm(a-shift)),2))
cmp([[(ref,(97,275,395,491),860),('belt0',(32,35,891,657),860)],[(ref,(521,275,700,491),335),('belt90',(202,35,719,657),335),('belt-90',(202,35,719,657),335),('belt41',None,522)]],'match5')
cmp([[(ref,(75,573,420,760),650),('boot0',None,575)],[(ref,(528,573,700,760),327),('boot-90',(202,0,726,572),327),('boot180',None,600)]],'match6')
cmp([[(ref,(24,280,120,405),255),('hand-1-0',None,246),('hand-1-180',None,246),(ref,(365,280,461,405),255),('hand1-0',None,246),('hand1-180',None,246)],[(ref,(758,280,854,405),260),(ref,(1142,280,1238,405),260),('pose20-1-0',None,247),('pose20-1-180',None,247),('pose40--1-0',None,247),('pose60-1-0',None,247)]],'match7')
cmp([[('pose%d-1-%d'%(f,az),None,276) for f in [0,20,40,60]] for az in [0,180,76]],'grips')
cmp([[('step%d-%d'%(a,f),None,225) for f in range(0,24,3)] for a in [90,0]],'steps')
cmp([[('player%d'%f,None,356) for f in [2,7,13,20]]],'players')
cmp([[(ref,(71,90,421,295),865),('trim0',None,880)],[(ref,(824,90,1174,295),865),('trim180',None,880)]],'match8')
