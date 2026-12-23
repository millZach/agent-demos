"""python eye/grid.py <folder or glob> out.jpg [columns] [width]: pictures side by side, on the laptop"""
import glob, os, sys
from PIL import Image
a=sys.argv; f=sorted(glob.glob(a[1] if "*" in a[1] else a[1]+"/*.jpg")); n=int(a[3]) if len(a)>3 else 4; w=int(a[4]) if len(a)>4 else 600; im=[Image.open(x).convert("RGB") for x in f]; h=round(w*im[0].height/im[0].width); s=Image.new("RGB",(w*n,h*-(-len(im)//n)))
[s.paste(m.resize((w,h),3),(i%n*w,i//n*h)) for i,m in enumerate(im)]; s.save(a[2],quality=90); print(len(im)," ".join(os.path.basename(x)[:-4] for x in f))
