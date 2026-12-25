import sys,glob,os
from PIL import Image,ImageDraw
d,out,cols,w=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); sel=sys.argv[5:] 
f=sorted(glob.glob(d+'/*.png')); f=[x for x in f if len(os.path.basename(x))==9]
if sel: f=[x for x in f if os.path.basename(x)[:5].lstrip('0') in sel]
im=[Image.open(x).convert('RGB') for x in f]; h=int(w*im[0].height/im[0].width); S=Image.new('RGB',(cols*w,((len(im)+cols-1)//cols)*h))
for i,(x,p) in enumerate(zip(im,f)):
    x=x.resize((w,h),Image.LANCZOS); n=int(os.path.basename(p)[:5]); ImageDraw.Draw(x).text((6,4),f'{n} {n/24:.2f}s',fill=(255,255,255)); S.paste(x,((i%cols)*w,(i//cols)*h))
S.save(out,quality=88)
