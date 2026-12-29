from PIL import Image
import sys
n=int(sys.argv[1]);images=[Image.open("checks/"+s+".png").convert("RGBA") for s in sys.argv[3:]]
w,h=images[0].size;r=Image.new("RGB",(n*w,h*((len(images)+n-1)//n)),(213,213,215))
for i,im in enumerate(images):r.paste(im,(i%n*w,i//n*h),im)
r.save("checks/"+sys.argv[2]+".jpg",quality=95)
