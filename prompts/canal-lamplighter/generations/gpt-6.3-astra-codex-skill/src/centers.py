from PIL import Image
import numpy as np
ref=Image.open('reference.png').convert('RGB')
for n,im,o in [('front','front',237),('back','back',1035)]:
 img=Image.open('check/'+im+'.png').convert('RGB');f=1240/822
 for k,x,y,s in ([('boot',307,686,9),('sleeve',141,259,9),('edge',205,563,4)] if o==237 else [('tail',1020,97,10)]):
  for X in [ref,img]:
   print(k,'ref' if X==ref else 'our',X.getpixel((x,y)) if X==ref else X.getpixel((round(380+(x-o)*f),round(620+(y-399)*f))))
   for u in range(y-s,y+s+1,max(1,s//3)):
    print(u,'  '+' '.join('%02x%02x%02x'%(X.getpixel((v,u)) if X==ref else X.getpixel((round(380+(v-o)*f),round(620+(u-399)*f)))) for v in range(x-s,x+s+1,max(1,s//3))))
