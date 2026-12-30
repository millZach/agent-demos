from review import *
from PIL import ImageDraw
from subprocess import Popen,PIPE
import os
Walk=pose('Walk');Hands=pose('Hands')
x=np.abs(r['p'][f,0].mean(axis=1));v=r['p'][f,2].mean(axis=1);handtri=(x>117)|((x>94)&(v<296))
handfaces=f[handtri].copy();handuv=uv[handtri].copy();handflag=flag[handtri].copy()
def frame(i):
 p=Walk[i%24];h=Hands[min(i%72,66)];a=2*pi*i/144
 im=Image.new('RGB',(1328,864),(245,243,240))
 im.paste(view(p,[0,0,383],510,864,568,24+360*i/144,5+5*(1-cos(a)),2),(0,0))
 im.paste(view(r['p'],[0,0,81],237,456,756,-58*sin(a),0,2),(572,0))
 for j,k in enumerate([-1,1] if i<72 else [1,-1]):
  # original clip, palms on the first pass and the backs on the second
  im.paste(screen(None,(h,handfaces,handuv,handflag),[k*167,-18,336],116,404,376,0 if i<72 else 180,0,2,tex),(572+j*380,460))
 return im
if __name__=='__main__':
 if 'render' in sys.argv:
  proc=Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1328x864','-r','24','-i','-','-an','-threads','3','-vcodec','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','checks/preview.mp4'],stdin=PIPE)
  for i in range(144):
   proc.stdin.write(frame(i).tobytes())
  proc.stdin.close();assert proc.wait()==0
 else:
  sheet('contact',[frame(i).resize((570,371)) for i in [0,21,40,60,83,133]],2)
