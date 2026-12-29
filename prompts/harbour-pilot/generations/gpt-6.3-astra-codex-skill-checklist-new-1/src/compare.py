import numpy as np
from PIL import Image
ref=Image.open("reference.png")
def read(name):return Image.open('checks/'+name+'.png')
def crop(x,y,w,h,rw,rh):
    return ref.crop((round(x-w/2),round(y-h/2),round(x+w/2),round(y+h/2))).resize((rw,rh),Image.Resampling.LANCZOS)
def sheet(out,images,cols):
    w=max(im.width for im in images);h=max(im.height for im in images);s=Image.new('RGB',(w*cols,h*((len(images)+cols-1)//cols)),(213,213,215))
    for i,a in enumerate(images):
        x=i%cols*w+(w-a.width)//2;y=i//cols*h+(h-a.height)//2
        s.paste(a,(x,y),a if a.mode=="RGBA" else None)
    s.save('checks/'+out+'.jpg',quality=95)
def fr(x,w):return ref.crop((x-w//2,0,x+w//2,846))
sheet('turn',[fr(232,464),read('Front'),fr(910,456),read('Back')],4)
sheet('angle',[fr(574,205),read('Left'),read('Right'),read('Angle'),read('Game')],5)
sheet('close',[crop(1485,218,468,452,476,460),read('Portrait'),read('Cheek'),crop(559,72,134,113,544,460),read('Profile'),read('Nape')],3)
sheet('clothes',[crop(232,183,198,186,495,465),read('Collar'),crop(232,321,241,241,572,572),read('Belt'),crop(232,546,302,205,596,405),read('Hem')],2)
sheet('digits',[crop(398,383,111,116,335,351),read('Palm1_0'),read('Palm-1_0'),crop(744,383,111,116,335,351),read('Palm1_180'),read('Palm-1_180')],3)
sheet('leather',[crop(302,731,108,210,236,460),crop(552,731,166,210,364,460),crop(840,731,108,210,236,460),read('Boot0'),read('Boot90'),read('Boot180')],3)
def lab(a):
    c=a/255
    rgb=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92)
    v=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])@rgb/[.95047,1,1.08883]
    a,b,c=np.where(v>.008856,v**(1/3),7.787*v+.137931)
    return np.array([116*b-16,500*(a-b),200*(b-c)])
def med(im,x,y,w,h):return np.median(np.array(im.crop((x-w,y-h,x+w,y+h))).reshape(-1,len(im.getbands()))[:,:3],axis=0)
data=[]
for region,x,y,w,h in [('cheek',245,71,4,4),('forehead',231,42,7,4),('hair',255,44,3,4),('roll',230,124,10,4),('scarf',259,194,6,24),('wool',231,250,10,17),('lapel',282,183,5,10),('belt',249,296,5,8),('coat',332,516,11,50),('sleeve',335,241,13,28),('cuff',369,331,11,7),('skin',391,370,11,10),('trousers',282,505,23,55),('ankle',302,728,14,16),('top',298,670,21,10),('brass',290,243,6,6),('rope',179,398,6,7),('tool',286,362,5,12),('rear',951,368,27,170),('bun',910,82,10,11)]:
    a=med(ref,x,y,w,h);b=med(read('Front' if x<500 else 'Back'),x+4 if x<500 else x-674,y,w,h)
    data.append((region,a,b,lab(b)-lab(a)))
shift=np.median([d[-1] for d in data],axis=0)
print('common',shift)
for n,a,b,d in data:print(n,tuple(map(int,a)),tuple(map(int,b)),np.round(d-shift,1),round(np.linalg.norm(d-shift),1))

