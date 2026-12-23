"""python air/sheet.py c 3   puts look/air/c*.jpg on one sheet, 3 across (on the laptop)"""
import glob, sys
from PIL import Image
f=sorted(glob.glob(f"look/air/{sys.argv[1]}[0-9]*.jpg")); n=int(sys.argv[2]); im=[Image.open(x).convert("RGB") for x in f]; w=1920//n; h=int(w*im[0].height/im[0].width)
S=Image.new("RGB",(w*n,h*((len(f)+n-1)//n)))
for i,x in enumerate(im): S.paste(x.resize((w,h),Image.LANCZOS),((i%n)*w,(i//n)*h))
S.save("look/air/sheet.jpg",quality=90); print(f)
