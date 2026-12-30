from PIL import Image
from view import sheet
ref=Image.open('reference.png').convert('RGB')
get=lambda n:Image.open('work/'+n+'.png').convert('RGB')
def cut(im,x,y,w,h):return im.crop((x-w//2,y-h//2,x+(w+1)//2,y+(h+1)//2))
pairs=[]
for file,x,y,w,h in [('b0',245,380,452,780),('b90',607,380,230,780),('b180',1000,380,452,780)]:
 a=cut(ref,x,y,w,h)
 b=cut(get(file).resize((500,790),Image.Resampling.LANCZOS),250,395,w,h)
 pairs.extend((a,b))
z=Image.new('RGB',(sum(i.width for i in pairs),780));x=0
for q in pairs:z.paste(q,(x,0));x+=q.width
z.save('work/finalcompare.png')
img=get('bFace');sheet('portraitcompare',[cut(ref,1590,361,768,706),cut(img,396,376,768,706)],2)
sheet('animchecks',[get('tests'+str(i)).resize((345,614),Image.Resampling.LANCZOS) for i in [2,3,4,5,7]],5)
