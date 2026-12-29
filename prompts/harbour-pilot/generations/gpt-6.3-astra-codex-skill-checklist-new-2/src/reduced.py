from PIL import Image,ImageFilter
import os
for name,size in [('paint',2048),('finish',1024),('relief',1024)]:
 im=Image.open('work/'+name+'.png')
 im=im.resize((size,size),Image.Resampling.LANCZOS)
 if name=='paint':im=im.filter(ImageFilter.UnsharpMask(radius=.85,percent=61,threshold=3))
 im.save("work/"+name+"Lite.png",compress_level=5)
 print(name,os.path.getsize("work/"+name+".png"),os.path.getsize("work/"+name+"Lite.png"))

